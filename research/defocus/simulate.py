"""Research shim: the tool's simulate module (defocus_z.simulate) plus research-only helpers
(fit_blur_rate, pick_base, simulate_dataset) used by the experiments."""
import numpy as np
import pandas as pd

from defocus_z.simulate import *  # noqa: F401,F403
from defocus_z.simulate import SimConfig, blur, fit_radius, simulate_sweep, to_float  # noqa: F401


def pick_base(g, cfg):
    """Row position (within g) of the in-focus frame used as the sharp image, or None."""
    a = g["z_rel"].abs().values
    if a.min() > cfg.base_max_abs_z:
        return None
    return int(np.argmin(a))


def fit_blur_rate(df, imgs, cfg=None, key="sphere"):
    """Per-sphere blur rate (px per z unit) from real sweeps. Returns a DataFrame with one row per
    sphere: blur_rate, r2 (median fit quality), n frames used, plus session/contrast/diameter."""
    cfg = cfg or SimConfig()
    rows = []
    for name, g in df.groupby(key):
        pos = np.flatnonzero((df[key] == name).values)
        g = df.iloc[pos]
        b = pick_base(g, cfg)
        if b is None:
            continue
        base = to_float(imgs[pos[b]])
        z, r, q = [], [], []
        for p, zr in zip(pos, g["z_rel"].values):
            if abs(zr) < cfg.fit_min_abs_z:
                continue
            ri, r2 = fit_radius(base, to_float(imgs[p]), cfg)
            z.append(abs(zr) - abs(g["z_rel"].values[b]))
            r.append(ri)
            q.append(r2)
        z, r = np.array(z), np.array(r)
        k = float((z * r).sum() / (z * z).sum())      # line through the origin
        row = dict(sphere=name, blur_rate=k, r2=float(np.median(q)), n=len(z))
        for c in ("session", "contrast", "diameter_um"):
            if c in g:
                row[c] = g[c].iloc[0]
        rows.append(row)
    return pd.DataFrame(rows)


def simulate_dataset(df, imgs, cfg, blur_rate, key="sphere"):
    """One simulated |z| sweep per sphere in df, each from that sphere's in-focus frame only.
    Returns (df_sim with z_rel = |z| and the sphere's metadata, uint8 crops)."""
    rows, crops = [], []
    meta_cols = [c for c in ("session", "contrast", "diameter_um") if c in df]
    for name in sorted(df[key].unique()):
        pos = np.flatnonzero((df[key] == name).values)
        g = df.iloc[pos]
        b = pick_base(g, cfg)
        if b is None:
            continue
        zs, c = simulate_sweep(imgs[pos[b]], blur_rate, cfg, abs(g["z_rel"].values[b]))
        crops.append(c)
        meta = g.iloc[b][meta_cols].to_dict()
        rows += [dict(sphere=name, z_rel=z, source="simulated", **meta) for z in zs]
    return pd.DataFrame(rows), np.concatenate(crops)
