"""Does calibrate-at-zeroing work under every illumination setting we have? (old 100 µm sessions)

The 8 sessions in data/processed/v3 were shot on different days with different lamp/condenser settings,
including the three low-contrast sessions (Sphere_4/5/6). For each session separately, exactly as
calibrate.py + predict.py --calib --calib-minus would do it:
  calibration frames = each sphere's frames nearest to z = 0, +-10, +-20, +-50, +75, +-150 (within +-8)
  -> blur-radius curve per side -> |z| CNN per side trained on simulated sweeps -> output map per side
  -> side decided per frame from the sphere's own calibration frames (defocus.sidecal)
and score every other frame of that session. z is z_rel (focus-corrected), i.e. an accurate zero.
Compared with the old session-out CNNs (results/cnn/losesso_abs_v3, losesso_v3), which never saw the session.

    ../.venv/Scripts/python -u -m experiments.calib_sessions [--seeds 3] [--sessions Sphere_4 Sphere_8]
Writes results/calib_sessions/{preds.csv,summary.csv}.
"""
import argparse
import time

import numpy as np
import pandas as pd
import torch

from defocus import cnn, data, sidecal, simulate, zcal

OUT = data.ROOT / "results" / "calib_sessions"
TARGETS = {1: [10, 20, 50, 75, 150], -1: [10, 20, 50, 150]}
TOL = 8.0
RADIUS_PX = 76.0


def pick_calibration(g):
    """g: one sphere's rows. Returns {target signed z: row index} (zero frame under key 0)."""
    z = g.z_rel.values
    out = {}
    k = int(np.argmin(np.abs(z)))
    if abs(z[k]) > TOL:
        return None
    out[0] = g.index[k]
    for sg, ts in TARGETS.items():
        for t in ts:
            d = np.abs(z - sg * t)
            k = int(np.argmin(d))
            if d[k] <= TOL and g.index[k] not in out.values():
                out[sg * t] = g.index[k]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=cnn.Config.epochs)
    ap.add_argument("--sessions", nargs="*")
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg = cnn.Config(epochs=args.epochs)
    df, imgs = data.load()
    sim = simulate.SimConfig(z_grid=tuple(range(0, 211, 5)))
    OUT.mkdir(parents=True, exist_ok=True)
    rows, t0 = [], time.time()
    for sess, gs in df.groupby("session"):
        if args.sessions and sess not in args.sessions:
            continue
        cal = {sp: pick_calibration(g) for sp, g in gs.groupby("sphere")}
        cal = {sp: c for sp, c in cal.items() if c}
        if not cal:
            print(f"{sess}: no zero frame, skipped")
            continue
        models, maps, curves = {}, {}, {}
        for sg in (1, -1):
            # blur-radius curve: median over spheres per target
            pts = {}
            for sp, c in cal.items():
                base = simulate.to_float(imgs[c[0]])
                for t, i in c.items():
                    if t * sg > 0:
                        r = simulate.fit_radius(base, simulate.to_float(imgs[i]), sim)[0]
                        pts.setdefault(abs(t), []).append((abs(df.z_rel[i]), r))
            zc = [0.0] + [float(np.median([p[0] for p in pts[t]])) for t in sorted(pts)]
            rc = [0.0] + [float(np.median([p[1] for p in pts[t]])) for t in sorted(pts)]
            curves[sg] = simulate.radius_curve(zc, rc)
            sims = [simulate.simulate_sweep(imgs[c[0]], None, sim, radius_fn=curves[sg]) for c in cal.values()]
            Xs = cnn.prepare(np.concatenate([x for _, x in sims]), cfg, dev)
            ys = np.concatenate([z for z, _ in sims]).astype(np.float32)
            models[sg] = [cnn.train(Xs, ys, cfg, seed=s, device=dev) for s in range(args.seeds)]
            # output map from the calibration frames on this side (plus the zero frames)
            pairs = [(i, abs(t)) for c in cal.values() for t, i in c.items() if t * sg > 0 or t == 0]
            idx = [i for i, _ in pairs]
            X = cnn.prepare(imgs[idx], cfg, dev)
            raw = np.mean([cnn.predict(m, X, cfg) for m in models[sg]], 0)
            tab = pd.DataFrame(dict(t=[t for _, t in pairs], z=np.abs(df.z_rel.values[idx]), raw=raw)).groupby("t").median()
            maps[sg] = zcal.fit_map(tab.z.values, tab.raw.values)
            print(f"  {sess} side {sg:+d}: curve " + " ".join(f"{a:.0f}:{b:.1f}" for a, b in zip(zc, rc))
                  + f" | map raw->z " + " ".join(f"{a:.0f}->{b:.0f}" for a, b in zip(maps[sg]['raw'], maps[sg]['true'])),
                  flush=True)
        used = {i for c in cal.values() for i in c.values()}
        test = [i for i in gs.index if i not in used and gs.sphere[i] in cal]
        X = cnn.prepare(imgs[test], cfg, dev)
        za = {sg: zcal.apply_map(maps[sg], np.mean([cnn.predict(m, X, cfg) for m in models[sg]], 0)) for sg in (1, -1)}
        for k, i in enumerate(test):
            c = cal[df.sphere[i]]
            frames = {int(round(df.z_rel[j])) if t else 0: imgs[j] for t, j in c.items()}
            sc = sidecal.side_scores(imgs[i], frames, {1: za[1][k], -1: za[-1][k]}, curves, RADIUS_PX)
            sg = 1 if sc[1] >= sc[-1] else -1
            zt = df.z_rel[i]
            rows.append(dict(session=sess, sphere=df.sphere[i], contrast=df.contrast[i], z_true=zt,
                             z_abs_trueside=za[1 if zt >= 0 else -1][k], side=sg, side_conf=sc[1] - sc[-1],
                             z_pred=sg * za[sg][k], n_cal=len(c)))
        r = pd.DataFrame([x for x in rows if x["session"] == sess])
        far = r.z_true.abs() > 15
        print(f"{sess:<9} ({r.contrast.iloc[0]}) {len(cal)} sph, {len(r)} test frames: |z| MAE "
              f"{(r.z_abs_trueside - r.z_true.abs()).abs().mean():5.1f}  z MAE {(r.z_pred - r.z_true).abs().mean():5.1f}  "
              f"side right {(np.sign(r.z_pred[far]) == np.sign(r.z_true[far])).mean():.2f}  ({time.time() - t0:.0f}s)",
              flush=True)

    res = pd.DataFrame(rows)
    res.to_csv(OUT / "preds.csv", index=False)
    old_abs = pd.read_csv(data.ROOT / "results" / "cnn" / "losesso_abs_v3" / "preds.csv")
    old_sig = pd.read_csv(data.ROOT / "results" / "cnn" / "losesso_v3" / "preds.csv")
    summ = []
    for sess, r in res.groupby("session"):
        far = r.z_true.abs() > 15
        oa, osg = old_abs[old_abs.session == sess], old_sig[old_sig.session == sess]
        summ.append(dict(session=sess, contrast=r.contrast.iloc[0], test_frames=len(r),
                         calib_absz_MAE=(r.z_abs_trueside - r.z_true.abs()).abs().mean(),
                         calib_z_MAE=(r.z_pred - r.z_true).abs().mean(),
                         calib_side_right=(np.sign(r.z_pred[far]) == np.sign(r.z_true[far])).mean(),
                         old_absz_MAE=(oa.pred - oa.z_rel.abs()).abs().mean(),
                         old_z_MAE=(osg.pred - osg.z_rel).abs().mean(),
                         old_side_right=(np.sign(osg.pred[osg.z_rel.abs() > 15]) ==
                                         np.sign(osg.z_rel[osg.z_rel.abs() > 15])).mean()))
    summ = pd.DataFrame(summ)
    summ.round(3).to_csv(OUT / "summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(summ.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
