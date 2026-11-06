"""Predict z (relative to focus) for every sphere in raw SpinView frames or in
already-processed crops, using the models from experiments.train_final.

    .venv/Scripts/python predict.py path/to/z_plus_60.tiff
    .venv/Scripts/python predict.py path/to/sweep_folder --out preds.csv --annotate annotated/
    .venv/Scripts/python predict.py data/processed/v1/S2/S2_z+90.png

Raw frames (.tif/.tiff) go through the same pipeline as tools/build_dataset.py:
Bayer->gray, flat-field (background = 128), detect dark blobs, re-center, 384 px crop.
384x384 .png files are assumed to be crops from that pipeline already.

Output per sphere: z_signed (signed model), z_abs (|z| model), the spread across
the seed ensemble, and the sphere's darkness. In CV, |z| was good to ~7 units;
the sign was only reliable for high-contrast (dark, crisp) spheres. See results/REPORT.md.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from qc_helpers import flat, gray, zof  # noqa: E402

from defocus import cnn, features  # noqa: E402

SIZE, H = 384, 192
LOW_CONTRAST_DEPTH = 0.55   # training spheres: low-contrast 0.41-0.46, high-contrast 0.65-0.88
MERGED_AREA = 1.6           # blob this many times the frame's typical area = touching spheres


def load_models(device):
    meta = json.load(open(ROOT / "models" / "cnn_config.json"))
    c = meta["config"]
    c["contrast"] = tuple(c["contrast"])
    cfg = cnn.Config(**c)
    models = {}
    for target in meta["targets"]:
        ms = []
        for s in range(meta["seeds"]):
            m = cnn.DefocusNet().to(device)
            m.load_state_dict(torch.load(ROOT / "models" / f"cnn_{target}_s{s}.pt", map_location=device))
            ms.append(m.eval())
        models[target] = ms
    return cfg, models


def find_spheres(F, min_area):
    """Dark blobs in the flat-fielded frame (same rule as tools/qc.py)."""
    lab, n = nd.label(cv2.GaussianBlur(F, (0, 0), 3) < 0.8)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) < min_area:
            continue
        w, h = np.ptp(xs) + 1, np.ptp(ys) + 1
        out.append(dict(cx=xs.mean(), cy=ys.mean(), area=len(ys), fill=len(ys) / (np.pi * w * h / 4)))
    if out:     # two touching spheres form one blob (fill can't tell: two circles nearly fill a 2:1 box)
        typical = np.median([s["area"] for s in out])
        for s in out:
            s["merged"] = s["area"] > MERGED_AREA * typical
    return out


def recenter_and_crop(F, cx, cy, others=()):
    """Same iterative darkness-weighted centroid as tools/build_dataset.py, ignoring
    pixels closer to another detected blob than to this one."""
    fz = cv2.GaussianBlur(F, (0, 0), 3)
    Hf, Wf = F.shape
    x_ref, y_ref = cx, cy
    for _ in range(3):
        x0, x1 = int(max(cx - 200, 0)), int(min(cx + 200, Wf))
        y0, y1 = int(max(cy - 200, 0)), int(min(cy + 200, Hf))
        w = np.clip(0.92 - fz[y0:y1, x0:x1], 0, None)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d_own = np.hypot(xx - x_ref, yy - y_ref)
        for ox, oy in others:
            if (ox, oy) != (x_ref, y_ref):
                w[np.hypot(xx - ox, yy - oy) < d_own] = 0
        if w.sum() == 0:
            break
        cx, cy = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    X, Y = int(round(cx)), int(round(cy))
    if X - H < 0 or Y - H < 0 or X + H > Wf or Y + H > Hf:
        return None, cx, cy
    return np.clip(F[Y - H:Y + H, X - H:X + H] * 128, 0, 255).astype(np.uint8), cx, cy


def collect(paths, min_area):
    """Yield (row_info, crop_uint8) for every sphere in every input."""
    files = []
    for p in map(Path, paths):
        files += sorted(q for q in p.iterdir() if q.suffix.lower() in (".tif", ".tiff", ".png")) if p.is_dir() else [p]
    for f in files:
        try:
            z_stage = zof(f.name)
        except TypeError:
            z_stage = np.nan
        if f.suffix.lower() == ".png":
            im = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)
            if im is None or im.shape != (SIZE, SIZE):
                print(f"skip {f.name}: expected a {SIZE}x{SIZE} processed crop")
                continue
            yield dict(file=f.name, path=str(f), sphere=0, cx=np.nan, cy=np.nan, z_stage=z_stage, note=""), im
            continue
        raw = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
        if raw is None:
            print(f"skip {f.name}: unreadable")
            continue
        if raw.dtype != np.uint8:      # build_dataset reads 8-bit; scale 16-bit frames down
            raw = cv2.convertScaleAbs(raw, alpha=255.0 / max(int(raw.max()), 1))
        if raw.ndim == 3:
            raw = cv2.cvtColor(raw, cv2.COLOR_BGR2GRAY)
        F = flat(gray(raw))
        found = find_spheres(F, min_area)
        if not found:
            print(f"{f.name}: no spheres found")
        seen = []
        centers = [(s["cx"], s["cy"]) for s in found]
        for s in sorted(found, key=lambda s: (s["cy"], s["cx"])):
            if s["merged"]:
                print(f"{f.name}: touching spheres at ({s['cx']:.0f},{s['cy']:.0f}) detected as one blob, skipped")
                continue
            crop, cx, cy = recenter_and_crop(F, s["cx"], s["cy"], centers)
            # two nearby blobs (e.g. a defocused halo split in two) can re-center onto the same sphere
            if any(np.hypot(cx - x, cy - y) < 50 for x, y in seen):
                continue
            i = len(seen)
            seen.append((cx, cy))
            info = dict(file=f.name, path=str(f), sphere=i, cx=round(cx, 1), cy=round(cy, 1), z_stage=z_stage, note="")
            if crop is None:
                print(f"{f.name} sphere {i} at ({cx:.0f},{cy:.0f}): too close to frame edge, skipped")
                continue
            if s["fill"] < 0.8:
                info["note"] = "odd shape (touching something?)"
            yield info, crop


def annotate(frame_path, rows, out_dir):
    raw = cv2.imread(str(frame_path), cv2.IMREAD_GRAYSCALE)
    img = cv2.cvtColor(raw, cv2.COLOR_GRAY2BGR)
    for r in rows:
        c = (int(r["cx"]), int(r["cy"]))
        cv2.circle(img, c, 90, (0, 200, 255), 3)
        txt = f"#{r['sphere']} z={r['z_signed']:+.0f}  |z|={r['z_abs']:.0f}"
        cv2.putText(img, txt, (c[0] - 120, c[1] - 105), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 200, 255), 3)
    out_dir.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_dir / (frame_path.stem + "_pred.jpg")), cv2.resize(img, None, fx=0.5, fy=0.5))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="TIFF frames, processed 384px PNG crops, or folders of them")
    ap.add_argument("--out", help="write results to this CSV")
    ap.add_argument("--annotate", help="folder for annotated copies of raw frames")
    ap.add_argument("--min-area", type=int, default=3000, help="min blob area in px (lower for smaller bots)")
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg, models = load_models(dev)
    items = list(collect(args.inputs, args.min_area))
    if not items:
        sys.exit("nothing to predict")
    infos, crops = zip(*items)
    X = cnn.prepare(np.stack(crops), cfg, dev)
    preds = {t: np.stack([cnn.predict(m, X, cfg) for m in ms]) for t, ms in models.items()}

    rows = []
    for i, (info, crop) in enumerate(zip(infos, crops)):
        r = dict(info)
        r["z_signed"] = round(float(preds["signed"][:, i].mean()), 1)
        r["z_signed_sd"] = round(float(preds["signed"][:, i].std()), 1)
        r["z_abs"] = round(float(preds["abs"][:, i].mean()), 1)
        depth = features.extract(crop)[2]["depth"]
        r["darkness"] = round(depth, 2)
        if depth < LOW_CONTRAST_DEPTH:
            r["note"] = (r["note"] + "; " if r["note"] else "") + "low contrast: sign unreliable"
        elif abs(abs(r["z_signed"]) - r["z_abs"]) > 25:
            r["note"] = (r["note"] + "; " if r["note"] else "") + "signed/|z| models disagree"
        rows.append(r)
    df = pd.DataFrame(rows)

    pd.set_option("display.width", 200)
    cols = ["file", "sphere", "cx", "cy", "z_stage", "z_signed", "z_signed_sd", "z_abs", "darkness", "note"]
    print(df[cols].to_string(index=False))
    print("\nz values are relative to best focus. z_stage (from the filename) is NOT focus-corrected.")
    multi = df.groupby("path").filter(lambda g: len(g) > 1)
    if len(multi):
        print("\nPer-frame median (spheres on the same surface should share about the same z):")
        print(multi.groupby("file", sort=False).agg(spheres=("z_abs", "size"), z_signed=("z_signed", "median"),
                                                    z_abs=("z_abs", "median"), z_abs_sd=("z_abs", "std")).round(1).to_string())
    if args.out:
        df.to_csv(args.out, index=False)
        print(f"wrote {args.out}")
    if args.annotate:
        for path, g in df.groupby("path"):      # by full path: sweeps reuse file names
            if Path(path).suffix.lower() in (".tif", ".tiff"):
                annotate(Path(path), g.to_dict("records"), Path(args.annotate) / Path(path).parent.name)
        print(f"annotated frames in {args.annotate}/")


if __name__ == "__main__":
    main()
