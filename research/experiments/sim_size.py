"""A |z| model for a new sphere size from in-focus photos only, tested on a real sweep of that size.

This is the "calibrate at zeroing" protocol:
  1. one reference sweep of any size, same day and settings  -> that day's blur rate (px per z unit)
  2. the in-focus frame of the new-size spheres                -> sharp images
  3. simulate a |z| sweep for every sphere (defocus.simulate) and train the |z| CNN on it
The real sweep of the new size is only used for testing. Spheres are split into --folds groups;
each fold trains on the simulated sweeps of the other groups and is tested on its own real frames.

    ../.venv/Scripts/python -u -m experiments.sim_size data/raw/sweeps_45um/45micronSphere \
        --diameter 45 --blur-rate 0.222 --side plus --name 45um_plus

Writes results/sim_size/<name>/{preds.csv,summary.txt,pred_vs_true.png}.
"""
import argparse
import glob
import os
import sys
import time

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from defocus import cnn, data, simulate  # noqa: E402

import legacy_predict as predict  # noqa: E402  (research/legacy_predict.py)
from experiments.size_check_real import reference_spheres  # noqa: E402
from defocus_z.imaging import flat, gray, zof  # noqa: E402

SIM = simulate.SimConfig()


def real_crops(files, ref, sign, all_centers):
    """Native-scale SIZE crops of every reference sphere in every frame on the chosen side."""
    rows, crops = [], []
    for f in files:
        z = zof(os.path.basename(f))
        if z is None or z * sign < 0:
            continue
        Fz = flat(gray(cv2.imread(f, 0)))
        for i, r in ref.iterrows():
            c, cx, cy = predict.recenter_and_crop(Fz, r.cx, r.cy, all_centers)
            if c is None or np.hypot(cx - r.cx, cy - r.cy) > 25:
                continue
            crops.append(c)
            rows.append(dict(ref=i, z_stage=z, cx=cx, cy=cy))
    return pd.DataFrame(rows), np.stack(crops)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--diameter", type=float, required=True)
    ap.add_argument("--blur-rate", type=float, default=None, help="px per z unit, from a same-day reference sweep")
    ap.add_argument("--calib-z", default=None,
                    help="e.g. 0,20,40,80,120: blur-radius curve measured on the new-size spheres' own frames at "
                         "these z (training-fold spheres only), as if shot while zeroing")
    ap.add_argument("--ref-curve", default=None, help="CSV with columns z,r: blur-radius curve from a reference sweep")
    ap.add_argument("--side", choices=list(predict.SIDES), default="plus")
    ap.add_argument("--focus-offset", type=float, default=0.0)
    ap.add_argument("--folds", type=int, default=2)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=cnn.Config.epochs)
    ap.add_argument("--z-max", type=float, default=210)
    ap.add_argument("--name", default=None)
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg = cnn.Config(epochs=args.epochs)
    sim = simulate.SimConfig(z_grid=tuple(range(0, int(args.z_max) + 1, 5)))
    s = args.diameter / predict.REF_DIAMETER_UM
    sign = predict.SIDES[args.side]
    out = data.ROOT / "results" / "sim_size" / (args.name or f"{int(args.diameter)}um_{args.side}")
    out.mkdir(parents=True, exist_ok=True)

    files = sorted(glob.glob(os.path.join(args.folder, "*.tif*")), key=lambda f: zof(os.path.basename(f)) or 0)
    zero = [f for f in files if zof(os.path.basename(f)) == 0][0]
    F0 = flat(gray(cv2.imread(zero, 0)))
    ref, _ = reference_spheres(F0, s, 0.35)
    import scipy.ndimage as nd
    lab, n = nd.label(cv2.GaussianBlur(F0, (0, 0), 2) < 0.85)
    centers = [tuple(np.array(np.nonzero(lab == i))[::-1].mean(1)) for i in range(1, n + 1)
               if (lab == i).sum() > 150]
    df, imgs = real_crops(files, ref, sign, centers)
    df["z_true"] = (df.z_stage - args.focus_offset).abs()
    print(f"{len(ref)} spheres, {len(df)} real test crops; blur rate {args.blur_rate}", flush=True)

    base = {i: imgs[np.flatnonzero((df.ref == i).values & (df.z_stage == 0).values)[0]]
            for i in ref.index if ((df.ref == i) & (df.z_stage == 0)).any()}
    rng = np.random.default_rng(0)
    ids = np.array(sorted(base))
    fold_of = dict(zip(ids, rng.permutation(len(ids)) % args.folds))
    df["fold"] = df.ref.map(fold_of)
    df["isolated"] = df.ref.map(ref.nn_px) > 2.5 * (2 * 76 * s)      # nearest blob > 2.5 diameters away
    U = cnn.prepare(imgs, cfg, dev)
    pred = np.full((args.seeds, len(df)), np.nan)
    t0 = time.time()
    for k in range(args.folds):
        tr = [i for i in ids if fold_of[i] != k]
        rfn, how = None, f"rate {args.blur_rate}"
        if args.calib_z:
            zc = [float(v) for v in args.calib_z.split(",")]
            meas = {z: [] for z in zc}
            for i in tr:
                for z in zc:
                    j = np.flatnonzero((df.ref == i).values & (df.z_stage * sign == z).values)
                    if len(j):
                        meas[z].append(simulate.fit_radius(simulate.to_float(base[i]),
                                                           simulate.to_float(imgs[j[0]]), sim)[0])
            zc = [z for z in zc if meas[z]]
            rc = [float(np.median(meas[z])) for z in zc]
            rfn = simulate.radius_curve(zc, rc)
            how = "own calib frames " + " ".join(f"{z:.0f}:{r:.1f}" for z, r in zip(zc, rc))
        elif args.ref_curve:
            c = pd.read_csv(args.ref_curve)
            rfn = simulate.radius_curve(c.z, c.r)
            how = f"reference curve {args.ref_curve}"
        sims = [simulate.simulate_sweep(base[i], args.blur_rate, sim, abs(args.focus_offset), radius_fn=rfn)
                for i in tr]
        Xs = cnn.prepare(np.concatenate([c for _, c in sims]), cfg, dev)
        ys = np.concatenate([z for z, _ in sims]).astype(np.float32)
        te = np.flatnonzero((df.fold == k).values)
        for sd in range(args.seeds):
            m = cnn.train(Xs, ys, cfg, seed=sd, device=dev)
            pred[sd, te] = cnn.predict(m, U[torch.as_tensor(te, device=dev)], cfg)
        print(f"fold {k}: blur from {how}")
        print(f"fold {k}: trained on {len(tr)} simulated sweeps ({len(ys)} imgs), tested on {len(te)} real crops "
              f"({time.time() - t0:.0f}s)", flush=True)
    df["pred_abs"] = pred.mean(0)
    df["z_pred"] = sign * df.pred_abs
    df["per_seed"] = [";".join(f"{v:.1f}" for v in col) for col in pred.T]
    df = df[df.pred_abs.notna()]          # spheres with no zero frame are in no fold
    df.to_csv(out / "preds.csv", index=False)

    lines = [f"{args.folder}: {args.diameter:g} µm, side {args.side}, blur rate {args.blur_rate}, "
             f"focus offset {args.focus_offset:g}, {args.folds} folds x {args.seeds} seeds", ""]
    for sub, g0 in (("all", df), ("isolated", df[df.isolated])):
        for zr, g in (("0..30", g0[g0.z_true <= 30]), ("30..120", g0[(g0.z_true > 30) & (g0.z_true <= 120)]),
                      ("120..200", g0[g0.z_true > 120]), ("0..90", g0[g0.z_true <= 90]), ("all", g0)):
            e = g.pred_abs - g.z_true
            lines.append(f"{sub:<9} {zr:<9} n={len(g):5d}  MAE {np.abs(e).mean():5.1f}  bias {e.mean():+5.1f}  "
                         f"slope {np.polyfit(g.z_true, g.pred_abs, 1)[0]:.2f}")
    med = df.groupby("z_true").pred_abs.median()
    lines += ["", "median prediction by true |z|:", " ".join(f"{z:.0f}:{p:.0f}" for z, p in med.items())]
    txt = "\n".join(lines)
    (out / "summary.txt").write_text(txt, encoding="utf-8")
    print(txt)

    fig, ax = plt.subplots(figsize=(6, 5))
    for _, g in df.groupby("ref"):
        g = g.sort_values("z_true")
        ax.plot(g.z_true, g.pred_abs, "-", lw=0.6, alpha=0.5)
    ax.plot(med.index, med.values, "k.-", lw=1.5, label="median over spheres")
    lim = df.z_true.max() * 1.05
    ax.plot([0, lim], [0, lim], "k--", lw=0.8)
    ax.set(xlabel="true |z|", ylabel="predicted |z|", title=f"{args.diameter:g} µm, trained on simulated sweeps only")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "pred_vs_true.png", dpi=110)


if __name__ == "__main__":
    main()
