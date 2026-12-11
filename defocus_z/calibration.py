"""Per-session calibration from a handful of frames shot while zeroing (any sphere size).

Frames in one folder, named by knob z: zero.tiff, z_plus_10.tiff, ..., z_minus_50.tiff (or zero_plus_10,
"plus 10"). For one side of focus:
  1. find single spheres of the given size in the zero frame, crop them in every frame
  2. measure how the blur grows with z today: blur radius per calibration frame (median over spheres)
  3. simulate a full |z| sweep for every sphere from its in-focus crop + that curve, train the |z| CNN
     on the simulated sweeps only (a few minutes on a GPU)
  4. run the new model on the calibration frames and fit a map from its raw output to the real z
Saved to <out_dir>/ as calib.json + cnn_s*.pt and loaded by defocus_z.ZEstimator.

Recalibrate whenever the illumination optics change (condenser aperture, condenser height, field stop):
they set how fast the blur grows. Lamp brightness / exposure don't matter (frames are flat-fielded).
"""
import datetime
import json
import os
import time
from pathlib import Path

import numpy as np
import torch

from . import cnn, simulate, zmap
from .imaging import REF_DIAMETER_UM, list_frames, prepare_frame, read_frame, recenter_and_crop, \
    reference_spheres, smooth_frame, zof

SIDES = {"plus": 1, "minus": -1}
MAX_DRIFT_PX = 30        # a sphere that moved more than this from its zero-frame spot is skipped in that frame
DEFAULT_DIR = Path(__file__).resolve().parents[1] / "models" / "calib"


MAX_TRAIN_SPHERES = 20   # training time grows with spheres (59 spheres: ~7 min per model); 20 is plenty of variety


def calibrate(folder, diameter_um, side, out_dir, use_z=None, z_max=210, seeds=3, epochs=cnn.Config.epochs,
              area_tol=0.35, device=None, log=print, max_train_spheres=MAX_TRAIN_SPHERES):
    """Calibrate one side of focus from the frames in `folder`. Returns the saved calib.json contents.
    use_z: only frames at these |z| (default: every frame on that side).
    max_train_spheres: the CNN trains on simulated sweeps of at most this many spheres (spread over the list);
    the blur curve and the output map still use every sphere, and so does the two-sided side test later."""
    t0 = time.time()
    dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
    sign = SIDES[side]
    s = diameter_um / REF_DIAMETER_UM
    use = None if use_z is None else {float(v) for v in use_z}
    frames = {}
    for f in list_frames([folder]):
        z = zof(f)
        if z is None or z * sign < 0 or (use is not None and abs(z) not in use):
            continue
        frames[abs(z)] = f
    if 0 not in frames or len(frames) < 3:
        raise ValueError(f"need zero.tiff and at least 2 calibration frames on the {side} side; "
                         f"found |z| = {sorted(frames)}")
    log(f"[{side}] calibration frames (|z|): {sorted(frames)}")

    # 1. spheres in the zero frame, crops in every frame
    F = {z: prepare_frame(read_frame(f)) for z, f in frames.items()}
    ref, _, centers = reference_spheres(F[0], s, area_tol)
    if len(ref) == 0:
        raise ValueError("no single spheres of that size in the zero frame (check the diameter)")
    crops = {}                           # (sphere, |z|) -> uint8 crop
    for z, Fz in F.items():
        fz = smooth_frame(Fz)
        for i, r in ref.iterrows():
            c, cx, cy = recenter_and_crop(Fz, r.cx, r.cy, centers, fz=fz)
            if c is not None and np.hypot(cx - r.cx, cy - r.cy) <= MAX_DRIFT_PX:
                crops[i, z] = c
    spheres = sorted({i for i, z in crops if z == 0})
    log(f"[{side}] {len(spheres)} spheres of ~{diameter_um:g} µm "
        f"(median diameter {2 * np.sqrt(ref.area.median() / np.pi):.0f} px)")

    # 2. blur radius curve
    sim = simulate.SimConfig(z_grid=tuple(range(0, int(z_max) + 1, 5)))
    zs_cal = sorted(z for z in frames if z > 0)
    radii = {z: [simulate.fit_radius(simulate.to_float(crops[i, 0]), simulate.to_float(crops[i, z]), sim)[0]
                 for i in spheres if (i, z) in crops] for z in zs_cal}
    curve_z = [0.0] + [z for z in zs_cal if radii[z]]
    curve_r = [0.0] + [float(np.median(radii[z])) for z in zs_cal if radii[z]]
    rfn = simulate.radius_curve(curve_z, curve_r)
    log(f"[{side}] blur radius (px) by |z|: " + "  ".join(f"{z:g}:{r:.1f}" for z, r in zip(curve_z, curve_r)))

    # 3. simulated sweeps -> |z| CNN
    cfg = cnn.Config(epochs=epochs)
    train = spheres
    if max_train_spheres and len(spheres) > max_train_spheres:
        pick = np.unique(np.linspace(0, len(spheres) - 1, max_train_spheres).round().astype(int))
        train = [spheres[k] for k in pick]
        log(f"[{side}] training on {len(train)} of {len(spheres)} spheres (max_train_spheres)")
    sims = [simulate.simulate_sweep(crops[i, 0], None, sim, radius_fn=rfn) for i in train]
    Xs = cnn.prepare(np.concatenate([c for _, c in sims]), cfg, dev)
    ys = np.concatenate([z for z, _ in sims]).astype(np.float32)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    models = []
    for sd in range(seeds):
        m = cnn.train(Xs, ys, cfg, seed=sd, device=dev)
        torch.save(m.state_dict(), out / f"cnn_s{sd}.pt")
        models.append(m)
        log(f"[{side}] trained model {sd + 1}/{seeds} on {len(ys)} simulated images ({time.time() - t0:.0f}s)")

    # 4. map raw output -> real z on the calibration frames
    keys = [k for k in crops if k[0] in spheres]
    X = cnn.prepare(np.stack([crops[k] for k in keys]), cfg, dev)
    raw = np.mean([cnn.predict(m, X, cfg) for m in models], 0)
    by_z = {z: [p for (i, zz), p in zip(keys, raw) if zz == z] for z in frames}
    zt = sorted(by_z)
    zr = [float(np.median(by_z[z])) for z in zt]
    omap = zmap.fit_map(zt, zr)
    log(f"[{side}] model output -> real |z|: " + "  ".join(f"{r:.0f}->{z:g}" for z, r in zip(zt, zr)))

    meta = dict(name=out.name, created=datetime.datetime.now().isoformat(timespec="seconds"),
                folder=str(Path(folder).resolve()), files={str(z): os.path.basename(f) for z, f in frames.items()},
                diameter_um=diameter_um, side=side, n_spheres=len(spheres), n_train_spheres=len(train), seeds=seeds,
                z_max=z_max, radius_curve=dict(z=curve_z, r=curve_r), output_map=omap,
                raw_by_z={str(z): r for z, r in zip(zt, zr)},
                cnn_config={k: (list(v) if isinstance(v, tuple) else v) for k, v in vars(cfg).items()})
    with open(out / "calib.json", "w") as f:
        json.dump(meta, f, indent=1)
    log(f"[{side}] saved {out}  ({time.time() - t0:.0f}s)")
    return meta


def sides_available(folder):
    """Which sides of focus `folder` has enough frames for (zero + >= 2 on that side)."""
    zs = [z for z in (zof(f) for f in list_frames([folder])) if z is not None]
    if 0 not in zs:
        return []
    return [side for side, sign in SIDES.items() if sum(1 for z in zs if z * sign > 0) >= 2]


def main(argv=None):
    """python -m defocus_z.calibration FOLDER --diameter UM --out DIR [--side plus|minus|both]
    Used by the 2D tracker's "Calibrate z" button (runs in its own process). Writes DIR_plus and/or DIR_minus;
    default side: every side the folder has frames for."""
    import argparse
    import sys
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--diameter", type=float, required=True, help="sphere diameter in µm")
    ap.add_argument("--out", required=True, help="output folder (gets _plus / _minus for both sides)")
    ap.add_argument("--side", choices=["plus", "minus", "both", "auto"], default="auto")
    ap.add_argument("--max-spheres", type=int, default=MAX_TRAIN_SPHERES, help="train on at most this many spheres")
    a = ap.parse_args(argv)
    sides = sides_available(a.folder) if a.side == "auto" else (list(SIDES) if a.side == "both" else [a.side])
    if not sides:
        sys.exit("need zero.tiff and at least 2 frames on one side (z_plus_N / z_minus_N) in " + a.folder)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"calibrating {', '.join(sides)} side(s) for {a.diameter:g} µm spheres on {dev}"
          + ("" if dev == "cuda" else " (no GPU: expect this to take a while)"), flush=True)
    for side in sides:
        out = f"{a.out}_{side}"
        try:
            calibrate(a.folder, a.diameter, side, out, log=lambda m: print(m, flush=True),
                      max_train_spheres=a.max_spheres)
        except ValueError as e:
            sys.exit(f"[{side}] {e}")
    print("DONE", flush=True)


def load_calibration(path, device):
    """Saved calibration -> (meta dict, cnn.Config, list of |z| models in eval mode)."""
    path = Path(path)
    with open(path / "calib.json") as f:
        meta = json.load(f)
    c = dict(meta["cnn_config"])
    c["contrast"] = tuple(c["contrast"])
    cfg = cnn.Config(**c)
    models = []
    for s in range(meta["seeds"]):
        m = cnn.DefocusNet().to(device)
        m.load_state_dict(torch.load(path / f"cnn_s{s}.pt", map_location=device))
        models.append(m.eval())
    return meta, cfg, models


if __name__ == "__main__":
    main()
