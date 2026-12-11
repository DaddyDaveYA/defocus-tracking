"""LEGACY (research only): the pre-calibration predict.py modes, kept so old experiments still run.

Uses the fixed models trained on all 100 µm v3 spheres (models/legacy_100um, experiments/train_final.py):
default (signed + |z| models), --side (offset mode with the |z| model), --diameter (size formula
z(D) = s * z_100(image shrunk by s)). All superseded by per-session calibration (calibrate.py, predict.py
at the repo root), which is more accurate and works for any size and illumination. Run from research/:

    ../.venv/Scripts/python legacy_predict.py <frames> [--side plus] [--diameter 45]
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch

from defocus import cnn, features   # research/defocus (puts the repo root on sys.path)
from defocus_z.imaging import (H, MERGED_AREA, REF_DIAMETER_UM, REF_RADIUS_PX, SIZE, find_spheres, flat,  # noqa: F401
                               gray, recenter_and_crop, reference_spheres, resize_to, smooth_frame, zof)

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models" / "legacy_100um"
LOW_CONTRAST_DEPTH = 0.55   # training spheres: low-contrast 0.41-0.46, high-contrast 0.65-0.88
NEAR_FOCUS = 10.0           # offset mode: |z| below this gets a note (about 1.5x the |z| CV error)
SIDES = {"plus": 1, "minus": -1}
BACKGROUND = 128


def normalize_size(crop, s):
    """Standard SIZE crop of a sphere s times the reference size -> SIZE crop with the sphere at
    reference size (central SIZE*s window resized; beyond the crop counts as background)."""
    if abs(s - 1) < 1e-6:
        return crop
    h = int(round(SIZE * s / 2))
    if h > SIZE // 2:
        p = h - SIZE // 2
        crop = cv2.copyMakeBorder(crop, p, p, p, p, cv2.BORDER_CONSTANT, value=BACKGROUND)
    c = crop.shape[0] // 2
    return resize_to(crop[c - h:c + h, c - h:c + h], SIZE)



def load_models(device):
    meta = json.load(open(MODELS / "cnn_config.json"))
    c = meta["config"]
    c["contrast"] = tuple(c["contrast"])
    cfg = cnn.Config(**c)
    models = {}
    for target in meta["targets"]:
        ms = []
        for s in range(meta["seeds"]):
            m = cnn.DefocusNet().to(device)
            m.load_state_dict(torch.load(MODELS / f"cnn_{target}_s{s}.pt", map_location=device))
            ms.append(m.eval())
        models[target] = ms
    return cfg, models


def collect(paths, min_area, s=1.0, dedupe_px=None):
    """Yield (row_info, crop_uint8) for every sphere in every input."""
    dedupe_px = 50 * s if dedupe_px is None else dedupe_px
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
            yield (dict(file=f.name, path=str(f), sphere=0, cx=np.nan, cy=np.nan, z_stage=z_stage, note=""),
                   normalize_size(im, s))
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
        centers = [(b["cx"], b["cy"]) for b in found]
        fz = smooth_frame(F)
        for b in sorted(found, key=lambda b: (b["cy"], b["cx"])):
            if b["merged"]:
                print(f"{f.name}: touching spheres at ({b['cx']:.0f},{b['cy']:.0f}) detected as one blob, skipped")
                continue
            crop, cx, cy = recenter_and_crop(F, b["cx"], b["cy"], centers, s, fz=fz)
            # two nearby blobs (e.g. a defocused halo split in two) can re-center onto the same sphere
            if any(np.hypot(cx - x, cy - y) < dedupe_px for x, y in seen):
                continue
            i = len(seen)
            seen.append((cx, cy))
            info = dict(file=f.name, path=str(f), sphere=i, cx=round(cx, 1), cy=round(cy, 1), z_stage=z_stage, note="")
            if crop is None:
                print(f"{f.name} sphere {i} at ({cx:.0f},{cy:.0f}): too close to frame edge, skipped")
                continue
            if b["fill"] < 0.8:
                info["note"] = "odd shape (touching something?)"
            yield info, crop


def annotate(frame_path, rows, out_dir):
    raw = cv2.imread(str(frame_path), cv2.IMREAD_GRAYSCALE)
    img = cv2.cvtColor(raw, cv2.COLOR_GRAY2BGR)
    for r in rows:
        c = (int(r["cx"]), int(r["cy"]))
        cv2.circle(img, c, 90, (0, 200, 255), 3)
        txt = (f"#{r['sphere']} z={r['z']:+.0f}" if "z" in r
               else f"#{r['sphere']} z={r['z_signed']:+.0f}  |z|={r['z_abs']:.0f}")
        cv2.putText(img, txt, (c[0] - 120, c[1] - 105), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 200, 255), 3)
    out_dir.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_dir / (frame_path.stem + "_pred.jpg")), cv2.resize(img, None, fx=0.5, fy=0.5))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="TIFF frames, processed 384px PNG crops, or folders of them")
    ap.add_argument("--out", help="write results to this CSV")
    ap.add_argument("--annotate", help="folder for annotated copies of raw frames")
    ap.add_argument("--min-area", type=int, help="min blob area in px (default 3000, scaled with --diameter)")
    ap.add_argument("--diameter", type=float, default=REF_DIAMETER_UM,
                    help=f"sphere diameter in µm (models trained on {REF_DIAMETER_UM:g}); z is scaled to match")
    ap.add_argument("--side", choices=list(SIDES),
                    help="offset mode: spheres are always on this side of focus; z = side x |z|")
    ap.add_argument("--near", type=float, default=NEAR_FOCUS,
                    help=f"offset mode: note spheres with |z| below this (default {NEAR_FOCUS:g})")
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg, models = load_models(dev)
    s = args.diameter / REF_DIAMETER_UM
    if args.min_area is None:
        args.min_area = int(3000 * s * s)
    items = list(collect(args.inputs, args.min_area, s))
    if not items:
        sys.exit("nothing to predict")
    infos, crops = zip(*items)
    X = cnn.prepare(np.stack(crops), cfg, dev)
    # models see every sphere at reference size; z scales back up by s (see docstring)
    preds = {t: s * np.stack([cnn.predict(m, X, cfg) for m in ms]) for t, ms in models.items()}
    near = args.near * s if args.near == NEAR_FOCUS else args.near
    if s != 1:
        print(f"diameter {args.diameter:g} µm: window scaled x{s:.2f}, z multiplied by {s:.2f}; "
              f"trained range about +-{200 * s:.0f}")

    rows = []
    for i, (info, crop) in enumerate(zip(infos, crops)):
        r = dict(info)
        r["z_signed"] = round(float(preds["signed"][:, i].mean()), 1)
        r["z_signed_sd"] = round(float(preds["signed"][:, i].std()), 1)
        r["z_abs"] = round(float(preds["abs"][:, i].mean()), 1)
        r["z_abs_sd"] = round(float(preds["abs"][:, i].std()), 1)
        depth = features.extract(crop)[2]["depth"]
        r["darkness"] = round(depth, 2)
        notes = [r["note"]] if r["note"] else []
        if args.side:
            side = SIDES[args.side]
            r["z"] = round(side * r["z_abs"], 1)
            if r["z_abs"] < near:
                notes.append("near focus: check it has not crossed")
            elif depth >= LOW_CONTRAST_DEPTH and r["z_signed"] * side < -30 * s:
                notes.append("signed model says other side: crossed focus, or wrong --side?")
        elif depth < LOW_CONTRAST_DEPTH:
            notes.append("low contrast: sign unreliable")
        elif abs(abs(r["z_signed"]) - r["z_abs"]) > 25 * s:
            notes.append("signed/|z| models disagree")
        r["note"] = "; ".join(notes)
        rows.append(r)
    df = pd.DataFrame(rows)

    pd.set_option("display.width", 200)
    if args.side:
        cols = ["file", "sphere", "cx", "cy", "z_stage", "z", "z_abs_sd", "z_signed", "darkness", "note"]
    else:
        cols = ["file", "sphere", "cx", "cy", "z_stage", "z_signed", "z_signed_sd", "z_abs", "darkness", "note"]
    print(df[cols].to_string(index=False))
    print("\nz values are relative to best focus. z_stage (from the filename) is NOT focus-corrected.")
    if args.side:
        print(f"Offset mode: z = {args.side} side x |z| model; z_signed is shown only as a cross-check.")
    multi = df.groupby("path").filter(lambda g: len(g) > 1)
    if len(multi):
        print("\nPer-frame median (spheres on the same surface should share about the same z):")
        agg = dict(spheres=("z_abs", "size"), z_signed=("z_signed", "median"),
                   z_abs=("z_abs", "median"), z_abs_spread=("z_abs", "std"))
        if args.side:
            agg = dict(spheres=("z", "size"), z=("z", "median"), z_spread=("z", "std"))
        print(multi.groupby("file", sort=False).agg(**agg).round(1).to_string())
    save_outputs(df, args)


def save_outputs(df, args):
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
