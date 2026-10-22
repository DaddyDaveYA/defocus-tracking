"""Hand-crafted features for the baseline: radial intensity profile + sharpness.

Crops are flat-fielded so background = 128. We work in "contrast units"
c = (I - 128) / 128, so background = 0 and the dark sphere is negative.
"""
import cv2
import numpy as np

R_MAX = 160      # px; sphere radius is ~77 px, blur halo extends to ~130 at |z|=200
R_STEP = 2


def refine_center(img, n_iter=3, win=150):
    """Darkness-weighted centroid, starting from the crop center."""
    c = 128.0 - cv2.GaussianBlur(img.astype(np.float32), (0, 0), 3)
    h, w = img.shape
    cy, cx = h / 2, w / 2
    for _ in range(n_iter):
        y0, y1 = int(max(cy - win, 0)), int(min(cy + win, h))
        x0, x1 = int(max(cx - win, 0)), int(min(cx + win, w))
        wgt = np.clip(c[y0:y1, x0:x1] - 5, 0, None)
        if wgt.sum() == 0:
            break
        yy, xx = np.mgrid[y0:y1, x0:x1]
        cy, cx = (wgt * yy).sum() / wgt.sum(), (wgt * xx).sum() / wgt.sum()
    return cy, cx


def radial_profile(a, cy, cx, r_max=R_MAX, step=R_STEP):
    """Mean of `a` in annuli of width `step` around (cy, cx). Returns (r_centers, prof)."""
    yy, xx = np.indices(a.shape)
    r = np.hypot(yy - cy, xx - cx)
    bins = (r / step).astype(int)
    n = r_max // step
    m = bins < n
    sums = np.bincount(bins[m], weights=a[m], minlength=n)
    cnts = np.bincount(bins[m], minlength=n)
    return (np.arange(n) + 0.5) * step, sums / np.maximum(cnts, 1)


def _crossing(r, p, level, start):
    """First radius >= r[start] where p rises through `level` (linear interp)."""
    for i in range(start, len(p) - 1):
        if p[i] <= level < p[i + 1]:
            return r[i] + (level - p[i]) / (p[i + 1] - p[i]) * (r[i + 1] - r[i])
    return r[-1]


def sharpness_features(img, prof, r):
    """Scalar focus/blur measures. Raw ones scale with contrast; *_n ones are
    divided by the profile depth so they're comparable across lamp settings."""
    f = (img.astype(np.float32) - 128) / 128
    h, w = f.shape
    core = f[h // 2 - 110:h // 2 + 110, w // 2 - 110:w // 2 + 110]
    gx, gy = cv2.Sobel(core, cv2.CV_32F, 1, 0), cv2.Sobel(core, cv2.CV_32F, 0, 1)
    ten = float((gx ** 2 + gy ** 2).mean())
    lap = float(cv2.Laplacian(core, cv2.CV_32F).var())
    nvar = float(core.var())

    imin = int(np.argmin(prof))
    depth = float(-prof[imin])                     # how dark the darkest annulus is
    d = max(depth, 1e-3)
    dp = np.diff(prof) / R_STEP
    edge_slope = float(dp[imin:].max()) if imin < len(dp) else 0.0
    r20 = _crossing(r, prof, -0.8 * depth, imin)   # 20% of the way back to background
    r50 = _crossing(r, prof, -0.5 * depth, imin)
    r80 = _crossing(r, prof, -0.2 * depth, imin)
    outer = prof[r > r50 + 4]
    halo = float(outer.max()) if outer.size else 0.0   # bright fringe outside edge
    center = float(prof[:4].mean())                    # lens-like bright spot inside

    return {
        "tenengrad": ten, "lap_var": lap, "norm_var": nvar, "depth": depth,
        "edge_slope": edge_slope, "center": center, "halo": halo,
        "tenengrad_n": ten / d ** 2, "lap_var_n": lap / d ** 2, "norm_var_n": nvar / d ** 2,
        "edge_slope_n": edge_slope / d, "center_n": center / d, "halo_n": halo / d,
        "edge_width": float(r80 - r20), "r50": float(r50), "r_min": float(r[imin]),
    }


def extract(img):
    cy, cx = refine_center(img)
    f = (img.astype(np.float32) - 128) / 128
    r, prof = radial_profile(f, cy, cx)
    sharp = sharpness_features(img, prof, r)
    prof_n = prof / max(sharp["depth"], 1e-3)
    return prof, prof_n, sharp


RAW_SHARP = ["tenengrad", "lap_var", "norm_var", "depth", "edge_slope", "center", "halo"]
NORM_SHARP = ["tenengrad_n", "lap_var_n", "norm_var_n", "edge_slope_n", "center_n", "halo_n"]
GEOM = ["edge_width", "r50", "r_min"]


def build_feature_table(imgs):
    """Returns dict of named feature matrices (rows aligned with imgs) + column names."""
    profs, profs_n, sharps = zip(*(extract(im) for im in imgs))
    profs, profs_n = np.array(profs), np.array(profs_n)
    S = {k: np.array([s[k] for s in sharps]) for k in sharps[0]}
    nb = profs.shape[1]
    pcols = [f"p{int((i + .5) * R_STEP)}" for i in range(nb)]
    pncols = [f"pn{int((i + .5) * R_STEP)}" for i in range(nb)]
    raw = np.column_stack([profs] + [S[k] for k in RAW_SHARP + GEOM])
    norm = np.column_stack([profs_n] + [S[k] for k in NORM_SHARP + GEOM])
    return {
        # raw intensities: carries contrast level (and so leaks "which lamp setting")
        "raw": (raw, pcols + RAW_SHARP + GEOM),
        # depth-normalised: shape only, should transfer better across lamp settings
        "norm": (norm, pncols + NORM_SHARP + GEOM),
        "both": (np.column_stack([raw, norm[:, :nb + len(NORM_SHARP)]]),
                 pcols + RAW_SHARP + GEOM + pncols + NORM_SHARP),
        "_profiles": (profs, pcols),
        "_sharp": S,
    }
