"""Simulated defocus sweeps from a single in-focus image.

Image formation (bioimagebook, "Blur & the PSF"): image = sharp object convolved with the microscope's
blur pattern, and that blur belongs to the microscope, not the object. On our spheres a defocused frame
is reproduced by blurring the in-focus frame with a uniform disk whose radius grows with |z|
(R^2 0.98-1.00). So one in-focus photo of a sphere (any size) gives a whole |z| sweep.

How fast the blur grows depends on the illumination optics (condenser aperture etc.) and changes between
days, so it is measured each session from a few calibration frames (fit_radius -> radius_curve).
The disk is the same above and below focus: this models distance from focus, never the side.
"""
from dataclasses import dataclass, field

import cv2
import numpy as np
from scipy.optimize import minimize_scalar


@dataclass
class SimConfig:
    kernel: str = "disk"          # "disk" (geometric defocus) or "gauss" (sigma = 0.53 * radius)
    z_grid: tuple = tuple(range(0, 211, 5))   # |z| values to synthesize per sphere
    supersample: int = 4          # anti-aliasing of the disk edge, so small radii grow smoothly
    fit_window: int = 256         # central window (px) compared when fitting blur radii
    base_max_abs_z: float = 8.0   # (research) use the sharpest frame with |z| <= this as the in-focus image
    fit_min_abs_z: float = 40.0   # (research) frames closer to focus than this are skipped by fit_blur_rate
    extra: dict = field(default_factory=dict)


def disk_kernel(r, ss=4):
    """Normalised uniform disk of radius r px (sub-pixel radius via supersampling)."""
    if r < 0.25:
        return np.ones((1, 1), np.float32)
    n = int(np.ceil(r))
    g = (np.arange(-n * ss, (n + 1) * ss) + 0.5) / ss - 0.5
    yy, xx = np.meshgrid(g, g, indexing="ij")
    inside = (np.hypot(yy, xx) <= r).astype(np.float32)
    k = inside.reshape(2 * n + 1, ss, 2 * n + 1, ss).mean((1, 3))
    return k / k.sum()


def kernel(r, cfg):
    if cfg.kernel == "disk":
        return disk_kernel(r, cfg.supersample)
    if cfg.kernel == "gauss":
        s = 0.53 * r                                   # matched to the disk fits on our data
        if s < 0.2:
            return np.ones((1, 1), np.float32)
        h = int(4 * s) + 1
        g = cv2.getGaussianKernel(2 * h + 1, s).astype(np.float32)
        return g @ g.T
    raise ValueError(f"unknown kernel {cfg.kernel!r}")


def blur(base_f, r, cfg):
    """base_f: float crop with background 0. Returns the blurred float crop."""
    return cv2.filter2D(base_f, -1, kernel(r, cfg), borderType=cv2.BORDER_REFLECT)


def to_float(img):
    """uint8 crop (background 128) -> float, background 0."""
    return (img.astype(np.float32) - 128.0) / 128.0


def to_uint8(f):
    return np.clip(f * 128.0 + 128.0, 0, 255).round().astype(np.uint8)


def fit_radius(base_f, target_f, cfg, r_max=80.0):
    """Disk radius that best turns base into target (least squares on the central window). Returns (r, R^2)."""
    H = base_f.shape[0]
    a = (H - cfg.fit_window) // 2
    w = slice(a, a + cfg.fit_window)
    t = target_f[w, w]
    res = minimize_scalar(lambda r: float(((blur(base_f, r, cfg)[w, w] - t) ** 2).sum()),
                          bounds=(0.0, r_max), method="bounded", options={"xatol": 0.1})
    ss = float(((t - t.mean()) ** 2).sum())
    return float(res.x), 1.0 - float(res.fun) / ss


def radius_curve(z_cal, r_cal):
    """Blur radius as a function of |z| from calibration points (e.g. a few frames shot while zeroing):
    piecewise linear through the points, extended past the last one along the last segment."""
    z_cal, r_cal = np.asarray(z_cal, float), np.asarray(r_cal, float)
    o = np.argsort(z_cal)
    z_cal, r_cal = z_cal[o], r_cal[o]
    slope = (r_cal[-1] - r_cal[-2]) / (z_cal[-1] - z_cal[-2])

    def fn(z):
        z = abs(z)
        if z <= z_cal[-1]:
            return float(np.interp(z, z_cal, r_cal))
        return float(r_cal[-1] + slope * (z - z_cal[-1]))
    return fn


def simulate_sweep(base_img, blur_rate, cfg, base_abs_z=0.0, radius_fn=None):
    """uint8 in-focus crop -> (|z| array, uint8 crops), one per cfg.z_grid value.
    Blur radius = radius_fn(|z|) if given (measured curve), else blur_rate * (|z| - base_abs_z)."""
    base = to_float(base_img)
    zs, out = [], []
    for z in cfg.z_grid:
        r = radius_fn(z) if radius_fn else blur_rate * max(z - base_abs_z, 0.0)
        out.append(to_uint8(blur(base, r, cfg)))
        zs.append(float(z))
    return np.array(zs), np.stack(out)
