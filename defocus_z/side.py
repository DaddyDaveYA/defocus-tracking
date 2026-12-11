"""Which side of focus? Decided per sphere from that sphere's own calibration frames.

Simulation can't give the sign (blur looks the same above and below focus), but a sphere's real frames
above and below focus do differ (darker rings, the ball-lens spot). Given a test crop, its predicted |z|,
and the same sphere's calibration frames on both sides:
  for each side, take the calibration frame on that side closest to |z| from below (or the zero frame),
  blur it further so its blur matches |z| (radius curve of that side), and score the match with the test
  crop by normalised cross-correlation. The side that matches better wins; the gap is the confidence.
Needs the spheres to stay where they were during calibration (matched by position).
"""
import numpy as np

from . import simulate


def ncc(a, b):
    a = a - a.mean()
    b = b - b.mean()
    return float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))


def central(x, win):
    c = x.shape[0] // 2
    h = win // 2
    return x[c - h:c + h, c - h:c + h]


def side_scores(test_crop, frames, z_abs, curves, radius_px, cfg=None):
    """test_crop: uint8 native crop. frames: {signed z: uint8 crop} of the same sphere (must include 0).
    z_abs: predicted |z|, or {+1: |z| if above, -1: |z| if below} when each side has its own model.
    curves: {+1: fn(|z|)->blur radius px, -1: ...}. radius_px: sphere radius in focus.
    Returns {+1: score, -1: score}."""
    cfg = cfg or simulate.SimConfig()
    t = simulate.to_float(test_crop)
    za = z_abs if isinstance(z_abs, dict) else {1: z_abs, -1: z_abs}
    out = {}
    for sgn in (1, -1):
        z_abs = za[sgn]
        zs = [z for z in frames if z * sgn > 0 and abs(z) <= z_abs] or [0]
        zf = max(zs, key=abs)
        r_t, r_f = curves[sgn](z_abs), curves[sgn](abs(zf))
        extra = float(np.sqrt(max(r_t ** 2 - r_f ** 2, 0.0)))
        win = int(min(t.shape[0], 2 * (radius_px + r_t) + 40)) // 2 * 2
        # blur only the compared window plus a margin of the kernel size (same centre values, much faster)
        pad = int(min(t.shape[0], win + 2 * (int(np.ceil(extra)) + 2))) // 2 * 2
        cand = simulate.blur(central(simulate.to_float(frames[zf]), pad), extra, cfg)
        out[sgn] = ncc(central(cand, win), central(t, win))
    return out
