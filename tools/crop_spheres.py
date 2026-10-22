"""Crop individual spheres out of a z-sweep for defocus ML training.

Usage:
    python crop_spheres.py <sweep_folder> <out_folder> --spheres "A:1165,800" "B:1607,935" [--size 384]

- Input frames named z_minus_10.tiff / z_zero.tiff / z_plus_10.tiff
- Raw Bayer (RGGB) frames are converted to grayscale; Mono8 frames pass through.
- Each sphere is re-centered per frame (intensity-weighted centroid) so small
  xy drift between frames doesn't shift it inside the crop.
- Writes <out>/<sphere>/<sphere>_z<+/-z>.png and <out>/labels.csv
"""
import argparse, csv, glob, os, re
import cv2
import numpy as np


def z_of(path):
    b = os.path.basename(path)
    if "zero" in b:
        return 0
    m = re.match(r"z_(plus|minus)_(\d+(?:\.\d+)?)", b)
    if not m:
        raise ValueError(f"can't parse z from {b}")
    return (1 if m[1] == "plus" else -1) * float(m[2])


def to_gray(a):
    if a.ndim == 3:
        return cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    # Detect Bayer: one 2x2 phase much darker than the others (blue under halogen)
    ph = [a[i::2, j::2].mean() for i in (0, 1) for j in (0, 1)]
    if min(ph) < 0.95 * max(ph):
        return cv2.cvtColor(a, cv2.COLOR_BayerBG2GRAY)  # OpenCV's name for an RGGB sensor
    return a


def recenter(g, cx, cy, win=200, iters=3):
    h, w = g.shape
    s = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 4)
    bg = float(np.median(s))
    for _ in range(iters):
        x0, x1 = max(int(cx) - win, 0), min(int(cx) + win, w)
        y0, y1 = max(int(cy) - win, 0), min(int(cy) + win, h)
        wgt = np.clip(bg * 0.92 - s[y0:y1, x0:x1], 0, None)
        if wgt.sum() == 0:
            break
        ys, xs = np.mgrid[y0:y1, x0:x1]
        cx, cy = (wgt * xs).sum() / wgt.sum(), (wgt * ys).sum() / wgt.sum()
    return cx, cy, bg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--spheres", nargs="+", required=True, help='e.g. "A:1165,800"')
    ap.add_argument("--size", type=int, default=384)
    args = ap.parse_args()

    spheres = {}
    for s in args.spheres:
        name, xy = s.split(":")
        x, y = map(float, xy.split(","))
        spheres[name] = (x, y)

    files = sorted(glob.glob(os.path.join(args.src, "*.tif*")), key=z_of)
    os.makedirs(args.out, exist_ok=True)
    half = args.size // 2
    rows = []
    for f in files:
        z = z_of(f)
        g = to_gray(cv2.imread(f, cv2.IMREAD_UNCHANGED))
        h, w = g.shape
        for name, (gx, gy) in spheres.items():
            cx, cy, bg = recenter(g, gx, gy)
            x0, y0 = int(round(cx)) - half, int(round(cy)) - half
            if x0 < 0 or y0 < 0 or x0 + args.size > w or y0 + args.size > h:
                print(f"skip {name} z={z}: crop leaves the frame")
                continue
            crop = g[y0:y0 + args.size, x0:x0 + args.size]
            d = os.path.join(args.out, name)
            os.makedirs(d, exist_ok=True)
            zs = f"{'+' if z > 0 else ''}{z:g}"
            fn = f"{name}_z{zs}.png"
            cv2.imwrite(os.path.join(d, fn), crop)
            rows.append(dict(file=f"{name}/{fn}", sphere=name, z=z, cx=round(cx, 1),
                             cy=round(cy, 1), frame_bg=round(bg, 1), source=os.path.basename(f)))
    with open(os.path.join(args.out, "labels.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print(f"wrote {len(rows)} crops to {args.out}")


if __name__ == "__main__":
    main()
