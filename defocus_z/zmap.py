"""Per-session output map: map a model's raw |z| output onto the real z of calibration frames.

The calibration frames are shot while zeroing (e.g. z = 0, 20, 40, 80, 120). For each one we know the
true z (knob readout) and see what the model says; the map is piecewise linear through those points,
forced to increase, and extended past the last point along the last segment. Stored as plain lists, so
it saves to JSON.
"""
import numpy as np


def fit_map(z_true, z_raw):
    """z_true, z_raw: one value per calibration z (e.g. the median over spheres). Returns dict(raw, true)."""
    z_true, z_raw = np.asarray(z_true, float), np.asarray(z_raw, float)
    o = np.argsort(z_true)
    z_true, z_raw = z_true[o], np.maximum.accumulate(z_raw[o])   # model output must not go down with z
    keep = np.r_[True, np.diff(z_raw) > 1e-6]                      # drop flat steps (np.interp needs increasing x)
    return dict(raw=z_raw[keep].tolist(), true=z_true[keep].tolist())


def apply_map(m, z_raw):
    raw, true = np.asarray(m["raw"]), np.asarray(m["true"])
    z_raw = np.atleast_1d(np.asarray(z_raw, float))
    out = np.interp(z_raw, raw, true)
    if len(raw) >= 2:
        slope = (true[-1] - true[-2]) / (raw[-1] - raw[-2])
        hi = z_raw > raw[-1]
        out[hi] = true[-1] + slope * (z_raw[hi] - raw[-1])
    return out
