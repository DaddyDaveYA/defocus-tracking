"""Frames -> spheres -> crops. Everything before the model sees an image.

Pipeline for one frame:
    gray8 = to_gray8(raw)                 # any camera frame (mono, BGR, 16-bit) -> 8-bit grayscale
    F = flat(gray(gray8))                 # Bayer -> gray if needed; divide by the smooth background (background = 1.0)
    blobs = find_spheres(F, min_area)     # dark blobs = spheres (touching pairs flagged as merged)
    crop, cx, cy = recenter_and_crop(F, x, y, others, fz=smooth_frame(F))   # 384 px crop, background = 128
"""
import os
import re

import cv2
import numpy as np
import pandas as pd
from scipy import ndimage as nd

SIZE, H = 384, 192          # crop size the model was built for, and its half
REF_DIAMETER_UM = 100.0     # sphere size the pixel scale below refers to
REF_RADIUS_PX = 76.0        # in-focus radius of a 100 µm sphere on our camera (5x objective, FLIR Blackfly 2448x2048; 73-79 px)
MERGED_AREA = 1.6           # blob this many times the frame's typical blob area = touching spheres
FRAME_EXTS = (".tif", ".tiff", ".png")


# ------------------------------------------------------------------------------------------- frames
def zof(name):
    """Knob z from a sweep file name: z_plus_10, zero_plus_10, "plus 10" -> 10; minus -> negative;
    zero.tiff -> 0; anything else -> None."""
    b = os.path.basename(name)
    m = re.search(r"(plus|minus)[ _]?(\d+)", b, re.I)
    if m:
        return (1 if m[1].lower() == "plus" else -1) * int(m[2])
    if "zero" in b.lower():
        return 0
    return None


def to_gray8(raw):
    """Any frame array (8/16-bit, mono or BGR) -> 8-bit single channel."""
    if raw.dtype != np.uint8:
        raw = cv2.convertScaleAbs(raw, alpha=255.0 / max(int(raw.max()), 1))
    if raw.ndim == 3:
        raw = cv2.cvtColor(raw, cv2.COLOR_BGR2GRAY)
    return raw


def read_frame(path):
    """Image file -> 8-bit grayscale, or None if unreadable."""
    raw = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    return None if raw is None else to_gray8(raw)


def gray(a):
    """Undo a raw Bayer pattern if the 2x2 pixel phases differ (some sweeps were saved as raw Bayer)."""
    ph = [a[i::2, j::2].mean() for i in (0, 1) for j in (0, 1)]
    return cv2.cvtColor(a, cv2.COLOR_BayerBG2GRAY) if min(ph) < 0.95 * max(ph) else a


def flat(g):
    """Flat-field: divide by the smooth background (median of an 8x downsampled frame), so the background
    is 1.0 whatever the lamp brightness or exposure."""
    small = cv2.resize(g, (g.shape[1] // 8, g.shape[0] // 8), interpolation=cv2.INTER_AREA)
    bg = cv2.resize(cv2.medianBlur(small, 61), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_LINEAR)
    return g.astype(np.float32) / np.maximum(bg.astype(np.float32), 1)


def prepare_frame(raw):
    """Camera frame -> flat-fielded float frame (F) used by everything below."""
    return flat(gray(to_gray8(raw)))


# ------------------------------------------------------------------------------------------ spheres
def _blobs(mask, min_area):
    """(ys, xs) pixel coordinates of each connected blob with >= min_area pixels, in label order.
    Works inside each blob's bounding box, so cost doesn't grow with (number of blobs x frame size)."""
    lab, n = nd.label(mask)
    sizes = np.bincount(lab.ravel(), minlength=n + 1)
    for i, sl in enumerate(nd.find_objects(lab), start=1):
        if sl is None or sizes[i] < min_area:
            continue
        ys, xs = np.nonzero(lab[sl] == i)
        yield ys + sl[0].start, xs + sl[1].start


def find_spheres(F, min_area):
    """Dark blobs in a flat-fielded frame: list of dict cx, cy, area, fill, merged."""
    out = []
    for ys, xs in _blobs(cv2.GaussianBlur(F, (0, 0), 3) < 0.8, min_area):
        w, h = np.ptp(xs) + 1, np.ptp(ys) + 1
        out.append(dict(cx=xs.mean(), cy=ys.mean(), area=len(ys), fill=len(ys) / (np.pi * w * h / 4)))
    if out:     # two touching spheres form one blob (fill can't tell: two circles nearly fill a 2:1 box)
        typical = np.median([s["area"] for s in out])
        for s in out:
            s["merged"] = s["area"] > MERGED_AREA * typical
    return out


def reference_spheres(F0, s, area_tol=0.35):
    """Single, in-frame spheres of relative size s (diameter / 100 µm) in a flat-fielded in-focus frame.
    Returns (DataFrame cx, cy, area, fill, nn_px, expected area, all blob centers). Blobs whose area is off by
    more than area_tol (touching pairs, other sizes) or that are near the frame edge are left out."""
    expect = np.pi * (REF_RADIUS_PX * s) ** 2
    allb = []
    for ys, xs in _blobs(cv2.GaussianBlur(F0, (0, 0), 2) < 0.85, 150):
        w, h = np.ptp(xs) + 1, np.ptp(ys) + 1
        allb.append(dict(cx=xs.mean(), cy=ys.mean(), area=len(ys), fill=len(ys) / (np.pi * w * h / 4)))
    keep = []
    margin = H * s + 5
    for b in allb:
        others = [np.hypot(o["cx"] - b["cx"], o["cy"] - b["cy"]) for o in allb if o is not b]
        b["nn_px"] = min(others) if others else np.inf
        if (abs(b["area"] / expect - 1) <= area_tol and b["fill"] > 0.85
                and margin < b["cx"] < F0.shape[1] - margin and margin < b["cy"] < F0.shape[0] - margin):
            keep.append(b)
    centers = [(b["cx"], b["cy"]) for b in allb]
    return pd.DataFrame(keep).reset_index(drop=True), expect, centers


# -------------------------------------------------------------------------------------------- crops
def resize_to(img, size):
    interp = cv2.INTER_AREA if img.shape[0] > size else cv2.INTER_LINEAR
    return cv2.resize(img, (size, size), interpolation=interp)


def smooth_frame(F):
    """The blurred frame recenter_and_crop weighs pixels with. Compute once per frame and pass it as fz."""
    return cv2.GaussianBlur(F, (0, 0), 3)


def recenter_and_crop(F, cx, cy, others=(), s=1.0, fz=None):
    """Darkness-weighted centroid around (cx, cy), 3 iterations, ignoring pixels closer to another blob
    center (in `others`) than to (cx, cy); then the SIZE crop around it, background = 128.
    Returns (crop or None if too close to the frame edge, cx, cy).
    s: window scale (only the old size-formula mode used s != 1). fz: smooth_frame(F), once per frame."""
    if fz is None:
        fz = smooth_frame(F)
    Hf, Wf = F.shape
    x_ref, y_ref = cx, cy
    R = 200 * s
    # a window pixel can only be closer to a neighbour than to (x_ref, y_ref) if that neighbour is within
    # ~2*sqrt(2)*R of it (plus the few px the window moves while re-centering); ignore the rest
    reach = 2 * (np.sqrt(2) * R + 60)
    others = [(ox, oy) for ox, oy in others
              if abs(ox - x_ref) < reach and abs(oy - y_ref) < reach and (ox, oy) != (x_ref, y_ref)]
    for _ in range(3):
        x0, x1 = int(max(cx - R, 0)), int(min(cx + R, Wf))
        y0, y1 = int(max(cy - R, 0)), int(min(cy + R, Hf))
        w = np.clip(0.92 - fz[y0:y1, x0:x1], 0, None)
        iy, ix = np.nonzero(w)                      # only dark pixels carry weight
        wv = w[iy, ix]
        py, px = iy + float(y0), ix + float(x0)
        for ox, oy in others:
            # pixel p is closer to (ox, oy) than to (x_ref, y_ref)  <=>  (p - midpoint) . (o - ref) > 0
            ux, uy = ox - x_ref, oy - y_ref
            mx, my = (ox + x_ref) / 2, (oy + y_ref) / 2
            wv = np.where((py - my) * uy + (px - mx) * ux > 0, 0.0, wv)
        tot = wv.sum()
        if tot == 0:
            break
        cx, cy = (wv * px).sum() / tot, (wv * py).sum() / tot
    X, Y = int(round(cx)), int(round(cy))
    h = int(round(H * s))
    if X - h < 0 or Y - h < 0 or X + h > Wf or Y + h > Hf:
        return None, cx, cy
    win = np.clip(F[Y - h:Y + h, X - h:X + h] * 128, 0, 255).astype(np.uint8)
    return (win if h == H else resize_to(win, SIZE)), cx, cy


def sphere_crops(F, min_area, dedupe_px=50.0):
    """Every single (not merged, not at the edge) sphere in a flat-fielded frame, sorted top to bottom:
    (list of dict sphere (index, counting edge spheres too), cx, cy, fill, note; list of SIZE crops)."""
    found = find_spheres(F, min_area)
    centers = [(b["cx"], b["cy"]) for b in found]
    fz = smooth_frame(F)
    out, crops, seen = [], [], []
    for b in sorted(found, key=lambda b: (b["cy"], b["cx"])):
        if b["merged"]:
            continue
        c, cx, cy = recenter_and_crop(F, b["cx"], b["cy"], centers, fz=fz)
        # two nearby blobs (e.g. a defocused halo split in two) can re-center onto the same sphere
        if any(np.hypot(cx - x, cy - y) < dedupe_px for x, y in seen):
            continue
        i = len(seen)
        seen.append((cx, cy))
        if c is None:           # too close to the frame edge for a full crop
            continue
        out.append(dict(sphere=i, cx=round(cx, 1), cy=round(cy, 1), fill=b["fill"],
                        note="odd shape (touching something?)" if b["fill"] < 0.8 else ""))
        crops.append(c)
    return out, crops


def list_frames(paths):
    """Files and folders -> sorted list of frame files."""
    files = []
    for p in map(str, paths):
        if os.path.isdir(p):
            files += sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith(FRAME_EXTS))
        else:
            files.append(p)
    return files
