"""z for spheres in a frame, from a session calibration (calibration.py).

    from defocus_z import ZEstimator
    est = ZEstimator("models/calib/45um_plus")                     # offset mode: one side of focus
    est = ZEstimator("models/calib/45um_plus", "models/calib/45um_minus")   # side decided per sphere

    rows = est.estimate_frame(frame)              # find every sphere itself -> list of dicts (cx, cy, z, ...)
    zs = est.estimate_at(frame, [(x1, y1), ...], ids=[robot_id, ...])      # 2D tracker gives positions

z is relative to the calibration session's zero, in focus-knob units. Each result also has z_abs (distance
from focus), side_conf (two-sided: NCC margin, ~0 = unsure) and note.
"""
from pathlib import Path

import numpy as np
import torch

from . import cnn, side as sidecal, simulate, zmap
from .calibration import SIDES, load_calibration
from .imaging import (REF_DIAMETER_UM, REF_RADIUS_PX, find_spheres, prepare_frame, read_frame,
                      recenter_and_crop, reference_spheres, smooth_frame, sphere_crops, zof)

NEAR_FOCUS = 10.0           # |z| below this gets a "near focus" note


class ZEstimator:
    def __init__(self, calib, calib_minus=None, side=None, device=None, tta=True):
        """calib: calibration folder (its own side, or `side` to override). calib_minus: the minus-side
        calibration of the same frames -> two-sided (side decided per sphere). tta=False: ~2x faster,
        slightly less accurate (blind test frame MAE 3.8 vs 3.3)."""
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        first = load_calibration(calib, self.device)
        if calib_minus:
            self.sides = {1: first, -1: load_calibration(calib_minus, self.device)}
        else:
            self.sides = {SIDES[side or first[0]["side"]]: first}
        for _, cfg, _ in self.sides.values():
            cfg.tta = tta
        self.meta = first[0]
        self.s = self.meta["diameter_um"] / REF_DIAMETER_UM
        self.min_area = int(3000 * self.s * self.s)
        self.diameter_px = 2 * REF_RADIUS_PX * self.s
        self.two_sided = len(self.sides) == 2
        self.cal_ref, self.cal_crops, self.cal_z = None, {}, []
        self._cal_of_id = {}            # tracker id -> calibration sphere (two-sided, for moving spheres)
        if self.two_sided:
            self.curves = {sg: simulate.radius_curve(m[0]["radius_curve"]["z"], m[0]["radius_curve"]["r"])
                           for sg, m in self.sides.items()}
            self._load_calibration_frames(Path(self.meta["folder"]))

    @property
    def mode(self):
        if self.two_sided:
            return "two-sided"
        return f"{'plus' if next(iter(self.sides)) > 0 else 'minus'} side (offset mode)"

    # ------------------------------------------------------------------------------ calibration spheres
    def _load_calibration_frames(self, cal_dir):
        files = {zof(f.name): f for f in cal_dir.iterdir() if f.suffix.lower() in (".tif", ".tiff")}
        CF = {z: prepare_frame(read_frame(f)) for z, f in files.items() if z is not None}
        ref, _, centers = reference_spheres(CF[0], self.s)
        for z, Fz in CF.items():
            fz = smooth_frame(Fz)
            for i, r in ref.iterrows():
                c, cx, cy = recenter_and_crop(Fz, r.cx, r.cy, centers, fz=fz)
                if c is not None and np.hypot(cx - r.cx, cy - r.cy) <= 30:
                    self.cal_crops.setdefault(i, {})[z] = c
        self.cal_crops = {i: fr for i, fr in self.cal_crops.items() if 0 in fr}
        self.cal_ref = ref
        self.cal_z = sorted(CF)

    def match_calibration(self, cx, cy, max_px=30):
        """Id of the calibration sphere at this position, or None."""
        if self.cal_ref is None or not len(self.cal_ref) or not np.isfinite(cx):
            return None
        d = np.hypot(self.cal_ref.cx - cx, self.cal_ref.cy - cy)
        j = int(d.idxmin())
        return j if d.min() < max_px and j in self.cal_crops else None

    # -------------------------------------------------------------------------------------- predicting
    def predict_crops(self, crops, cal_ids=None, near=NEAR_FOCUS):
        """crops: native-scale uint8 crops. cal_ids: calibration sphere per crop (two-sided only; None =
        unknown). Returns one dict per crop: z, z_abs, z_abs_raw, z_abs_sd, side_conf, note."""
        if not len(crops):
            return []
        raw, z_abs = {}, {}
        for sg, (m_meta, cfg, models) in self.sides.items():
            X = cnn.prepare(np.stack(crops), cfg, self.device)
            raw[sg] = np.stack([cnn.predict(m, X, cfg) for m in models])
            z_abs[sg] = zmap.apply_map(m_meta["output_map"], raw[sg].mean(0))
        cal_ids = cal_ids if cal_ids is not None else [None] * len(crops)
        rows = []
        for i, c in enumerate(crops):
            notes, conf = [], np.nan
            if self.two_sided:
                j = cal_ids[i]
                if j is None:
                    sg = 1
                    notes.append("not matched to a calibration sphere: side unknown, shown as plus")
                else:
                    sc = sidecal.side_scores(c, self.cal_crops[j], {1: z_abs[1][i], -1: z_abs[-1][i]},
                                             self.curves, REF_RADIUS_PX * self.s)
                    sg = 1 if sc[1] >= sc[-1] else -1
                    conf = sc[1] - sc[-1]
                    if abs(conf) < 0.01:
                        notes.append("side uncertain")
            else:
                sg = next(iter(self.sides))
            m_meta = self.sides[sg][0]
            r = dict(z_abs_raw=round(float(raw[sg][:, i].mean()), 1), z_abs_sd=round(float(raw[sg][:, i].std()), 1),
                     z_abs=round(float(z_abs[sg][i]), 1), side_conf=round(float(conf), 3))
            r["z"] = round(sg * r["z_abs"], 1)
            if r["z_abs"] < near:
                notes.append("near focus")
            if r["z_abs"] > m_meta["z_max"]:
                notes.append("beyond the simulated range")
            elif r["z_abs"] > 1.1 * max(m_meta["output_map"]["true"]):
                notes.append("beyond the calibration frames (extrapolated)")
            r["note"] = "; ".join(notes)
            rows.append(r)
        return rows

    def estimate_frame(self, frame, near=NEAR_FOCUS):
        """Raw camera frame -> one dict per sphere found: sphere, cx, cy, z, z_abs, ..., note."""
        F = prepare_frame(frame)
        spheres, crops = sphere_crops(F, self.min_area, dedupe_px=50 * self.s)
        cal_ids = [self.match_calibration(d["cx"], d["cy"]) for d in spheres]
        out = []
        for d, j, p in zip(spheres, cal_ids, self.predict_crops(crops, cal_ids, near)):
            note = "; ".join(x for x in (d["note"], p.pop("note")) if x)
            out.append(dict(sphere=d["sphere"], cx=d["cx"], cy=d["cy"], cal_sphere=j, **p, note=note))
        return out

    def estimate_at(self, frame, positions, ids=None, near=NEAR_FOCUS, snap_px=None):
        """For a 2D tracker: z at given (x, y) positions in a raw camera frame.
        Each position is snapped to the nearest dark blob within snap_px (default: one sphere diameter),
        then re-centered and cropped like everywhere else. ids: the tracker's robot ids; in two-sided mode a
        robot keeps the calibration sphere it was first matched to, even after it moves.
        Returns one dict per position (None where no sphere was found or it is too close to the edge)."""
        F = prepare_frame(frame)
        blobs = find_spheres(F, int(0.4 * self.min_area))
        centers = [(b["cx"], b["cy"]) for b in blobs]
        snap = snap_px or self.diameter_px
        fz = smooth_frame(F)
        crops, idx, info = [], [], []
        for k, (x, y) in enumerate(positions):
            d = [np.hypot(cx - x, cy - y) for cx, cy in centers]
            if not d or min(d) > snap or blobs[int(np.argmin(d))].get("merged"):
                continue
            bx, by = centers[int(np.argmin(d))]
            c, cx, cy = recenter_and_crop(F, bx, by, centers, fz=fz)
            if c is None:
                continue
            j = None
            if self.two_sided:
                key = ids[k] if ids is not None else None
                if key is not None and key in self._cal_of_id:
                    j = self._cal_of_id[key]
                else:
                    j = self.match_calibration(cx, cy)
                    if key is not None and j is not None:
                        self._cal_of_id[key] = j
            crops.append(c)
            idx.append(k)
            info.append((cx, cy, j))
        out = [None] * len(positions)
        for k, (cx, cy, j), p in zip(idx, info, self.predict_crops(crops, [i[2] for i in info], near)):
            out[k] = dict(cx=round(cx, 1), cy=round(cy, 1), cal_sphere=j, **p)
        return out
