"""Check the size formula and offset mode on a REAL sweep of spheres of another size.

    ../.venv/Scripts/python -m experiments.size_check_real data/raw/sweeps_45um/45micronSphere \
        --diameter 45 --side plus --name 45um_plus

Uses the saved all-sphere models (models/, trained on 100 µm spheres only, so every sphere here is
unseen). Steps:
  1. Find single spheres of the stated size in the zero frame (blob area within --area-tol of the
     expected size; clusters, other sizes and edge spheres are skipped). Record how isolated each is.
  2. Run predict.py's pipeline on every frame twice: with the size formula (--diameter) and naive
     (as if the spheres were 100 µm). Match detections back to the zero-frame spheres.
  3. Fit each sphere's blur rate (px per z unit) from native-scale crops (defocus.simulate), to
     compare with the 100 µm spheres: the formula assumes the blur rate doesn't depend on size.
z_true = z_stage - focus_offset (default 0: the nominal zero). Only frames on --side are scored.
Writes results/size_check/<name>/{preds.csv,spheres.csv,summary.txt,pred_vs_true.png}.
"""
import argparse
import glob
import os
import sys

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch
from scipy import ndimage as nd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from defocus import cnn, data, simulate  # noqa: E402

import legacy_predict as predict  # noqa: E402  (research/legacy_predict.py)
from defocus_z.imaging import flat, gray, zof  # noqa: E402

REF_RADIUS_PX = predict.REF_RADIUS_PX


def reference_spheres(F0, s, area_tol):
    ref, expect, _ = predict.reference_spheres(F0, s, area_tol)
    return ref, expect


def run_models(paths, s, min_area):
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg, models = predict.load_models(dev)
    items = list(predict.collect(paths, min_area, s))
    infos, crops = zip(*items)
    X = cnn.prepare(np.stack(crops), cfg, dev)
    z = {t: s * np.mean([cnn.predict(m, X, cfg) for m in ms], 0) for t, ms in models.items()}
    return pd.DataFrame(infos).assign(z_abs=z["abs"], z_signed=z["signed"])


def match(det, ref, max_px):
    det = det.copy()
    det["ref"] = -1
    for i, r in det.iterrows():
        d = np.hypot(ref.cx - r.cx, ref.cy - r.cy)
        if len(d) and d.min() < max_px:
            det.at[i, "ref"] = int(d.idxmin())
    return det[det.ref >= 0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--diameter", type=float, required=True)
    ap.add_argument("--side", choices=list(predict.SIDES), default="plus")
    ap.add_argument("--focus-offset", type=float, default=0.0)
    ap.add_argument("--area-tol", type=float, default=0.35)
    ap.add_argument("--name", default=None)
    args = ap.parse_args()

    s = args.diameter / predict.REF_DIAMETER_UM
    sign = predict.SIDES[args.side]
    files = sorted(glob.glob(os.path.join(args.folder, "*.tif*")), key=lambda f: zof(os.path.basename(f)))
    files = [f for f in files if zof(os.path.basename(f)) * sign >= 0]
    zero = [f for f in files if zof(os.path.basename(f)) == 0][0]
    out = data.ROOT / "results" / "size_check" / (args.name or f"{int(args.diameter)}um_{args.side}")
    out.mkdir(parents=True, exist_ok=True)

    F0 = flat(gray(cv2.imread(zero, 0)))
    ref, expect = reference_spheres(F0, s, args.area_tol)
    dia_px = 2 * np.sqrt(ref.area.median() / np.pi)
    print(f"{len(ref)} single {args.diameter:g} µm spheres (median diameter {dia_px:.0f} px; "
          f"expected {2 * REF_RADIUS_PX * s:.0f} px from the 100 µm calibration)")

    min_area = int(0.4 * expect)
    rows = []
    for mode, scale in (("formula", s), ("naive", 1.0)):
        det = match(run_models(files, scale, min_area), ref, 20)
        rows.append(det.assign(mode=mode))
    res = pd.concat(rows)
    res["z_true"] = (res.z_stage - args.focus_offset) * 1.0
    res["z_pred"] = sign * res.z_abs
    res["isolated"] = res.ref.map(ref.nn_px) > 2.5 * dia_px
    res.to_csv(out / "preds.csv", index=False)

    # blur rate per sphere from native-scale crops
    crops, lab = [], []
    for f in files:
        Fz = flat(gray(cv2.imread(f, 0)))
        for i, r in ref.iterrows():
            X, Y = int(round(r.cx)), int(round(r.cy))
            c = Fz[Y - predict.H:Y + predict.H, X - predict.H:X + predict.H]
            if c.shape == (predict.SIZE, predict.SIZE):
                crops.append(np.clip(c * 128, 0, 255).astype(np.uint8))
                lab.append(dict(sphere=f"s{i}", z_rel=zof(os.path.basename(f)) - args.focus_offset))
    rates = simulate.fit_blur_rate(pd.DataFrame(lab), np.stack(crops))
    ref["blur_rate"] = rates.set_index("sphere").blur_rate.reindex([f"s{i}" for i in ref.index]).values
    ref["blur_r2"] = rates.set_index("sphere").r2.reindex([f"s{i}" for i in ref.index]).values
    ref.to_csv(out / "spheres.csv", index=False)

    zmax = 200 * s
    lines = [f"{args.folder}  diameter {args.diameter:g} µm (s={s:.2f}), side {args.side}, "
             f"focus offset {args.focus_offset:g}",
             f"{len(ref)} spheres, {int(ref.nn_px.gt(2.5 * dia_px).sum())} isolated; diameter {dia_px:.0f} px",
             f"blur rate px/unit: median {np.nanmedian(ref.blur_rate):.3f} "
             f"(IQR {np.nanpercentile(ref.blur_rate, 25):.3f}-{np.nanpercentile(ref.blur_rate, 75):.3f}), "
             f"median fit R2 {np.nanmedian(ref.blur_r2):.2f}.  100 µm spheres: 0.16-0.19", ""]
    hdr = f"{'mode':<8} {'spheres':<9} {'z range':<12} {'n':>5} {'MAE':>6} {'bias':>6} {'slope':>6} {'wrong side':>10}"
    lines.append(hdr)
    for mode in ("formula", "naive"):
        for sub, g0 in (("all", res), ("isolated", res[res.isolated])):
            g0 = g0[g0["mode"] == mode]
            for zr, g in ((f"0..{zmax:.0f}", g0[g0.z_true.abs() <= zmax]), ("beyond", g0[g0.z_true.abs() > zmax]),
                          ("all", g0)):
                if len(g) < 3:
                    continue
                e = g.z_pred - g.z_true
                ws = (np.sign(g.z_signed) != sign)[g.z_true.abs() > 30 * s].mean()
                lines.append(f"{mode:<8} {sub:<9} {zr:<12} {len(g):5d} {np.abs(e).mean():6.1f} {e.mean():+6.1f} "
                             f"{np.polyfit(g.z_true, g.z_pred, 1)[0]:6.2f} {ws:10.2f}")
    txt = "\n".join(lines)
    (out / "summary.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print("(wrong side = signed model on the wrong side, |z| > 30*s; offset mode avoids it entirely)")

    fig, axs = plt.subplots(1, 2, figsize=(11, 5))
    for ax, mode in zip(axs, ("formula", "naive")):
        g = res[res["mode"] == mode]
        for _, gs in g.groupby("ref"):
            gs = gs.sort_values("z_true")
            ax.plot(gs.z_true, gs.z_pred, "-", lw=0.6, alpha=0.5)
        med = g.groupby("z_true").z_pred.median()
        ax.plot(med.index, med.values, "k.-", lw=1.5, label="median over spheres")
        lim = g.z_true.abs().max() * 1.1
        ax.plot([0, sign * lim], [0, sign * lim], "k--", lw=0.8)
        ax.axvline(sign * zmax, color="0.6", ls=":", label=f"formula range ({zmax:.0f})")
        ax.set(title=f"{mode}: {args.diameter:g} µm" + (" scaled by s" if mode == "formula" else " as if 100 µm"),
               xlabel="z_stage - focus offset", ylabel="predicted z")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "pred_vs_true.png", dpi=110)


if __name__ == "__main__":
    main()
