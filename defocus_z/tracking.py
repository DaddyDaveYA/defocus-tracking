"""Sphere identities across frames (used by live.py when no 2D tracker supplies them)."""
from collections import deque

import numpy as np


class Tracker:
    """Nearest-neighbour linking of sphere positions between frames, with per-track median smoothing of z."""

    def __init__(self, max_jump, smooth=3, max_missing=5):
        self.max_jump, self.smooth, self.max_missing = max_jump, smooth, max_missing
        self.tracks = {}            # id -> dict(cx, cy, cal, z (deque), missing)
        self.next_id = 0

    def assign(self, spheres, match_calibration=lambda x, y: None):
        """spheres: list of dict cx, cy. Returns a track id per sphere (greedy, closest pairs first).
        New tracks get their calibration sphere from match_calibration(cx, cy)."""
        ids = [None] * len(spheres)
        pairs = sorted((np.hypot(t["cx"] - s["cx"], t["cy"] - s["cy"]), k, i)
                       for k, t in self.tracks.items() for i, s in enumerate(spheres))
        used_t, used_s = set(), set()
        for d, k, i in pairs:
            if d > self.max_jump:
                break
            if k in used_t or i in used_s:
                continue
            ids[i] = k
            used_t.add(k)
            used_s.add(i)
        for i, s in enumerate(spheres):
            if ids[i] is None:
                ids[i] = self.next_id
                self.tracks[self.next_id] = dict(cal=match_calibration(s["cx"], s["cy"]), z=deque(maxlen=self.smooth))
                self.next_id += 1
            self.tracks[ids[i]].update(cx=s["cx"], cy=s["cy"], missing=0)
        for k in list(self.tracks):
            if k not in ids:
                self.tracks[k]["missing"] = self.tracks[k].get("missing", 0) + 1
                if self.tracks[k]["missing"] > self.max_missing:
                    del self.tracks[k]
        return ids

    def add_z(self, k, z):
        """Add a reading to track k; returns the smoothed z (median of the last `smooth` readings)."""
        self.tracks[k]["z"].append(z)
        return float(np.median(self.tracks[k]["z"]))
