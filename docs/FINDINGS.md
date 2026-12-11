# What we found

The research behind the tool, in the order we learned it (Oct-Dec 2026). Errors are in **focus-knob units**
(probably µm), the target is `z_rel` = knob reading minus that sphere's true focus. The detailed running log,
including dataset quirks, is in [../CLAUDE.md](../CLAUDE.md); scripts are in [../research/](../research/README.md),
outputs in [../results/](../results/README.md).

**Setup:** Zeiss Axiovert 200, 5x objective, brightfield, FLIR Blackfly color 2448x2048 (100 µm ≈ 152 px).
Spheres of 100 µm (some magnetic) and later 45 µm in a thin water layer.

## 1. Distance from focus is easy, the sign is hard (Oct 2026)
Datasets v1-v3 ([../data/processed/](../data/processed/)): focus sweeps of 9, then 17 individual 100 µm spheres
over 8 sessions, ±200 in steps of 5-15. Evaluated leave-one-sphere-out and (stricter) leave-one-session-out,
since spheres from the same session share lighting.
- **|z| (how far from focus): MAE ~7**, for both a hand-made feature baseline (radial profile + sharpness, random
  forest) and a small CNN. See `results/REPORT.md`, `results/baseline/`, `results/cnn/`.
- **The sign (above vs below) is the real problem.** Errors aren't noisy, whole stretches get mirrored. The sign cue
  the CNN learns works under high-contrast lighting and **reverses under low-contrast lighting** (S4-S6). There is
  sign information in the images, but it varies more between spheres and lamp settings than the cue itself.
- Matching against a stored calibration stack (no training, GDPT-style) did no better on the sign
  (`results/calib/`).

## 2. Workarounds for the sign
- **Offset mode** (lab partner's idea): focus so robots never cross focus. Then z = side × |z| and the sign never
  comes from the image. |z| session-out MAE 6-7 one-sided vs 15-22 for the signed model.
- **Two-sided with per-sphere calibration**: decide the side by comparing each sphere with *its own* calibration
  frames on each side, blurred to the predicted |z| (`defocus_z/side.py`). Works when spheres stay put.

## 3. Simulating the blur (Nov 2026)
A defocused sphere looks like its in-focus image blurred by a disk whose radius grows with |z| (R² 0.98-1.00).
The blur rate differs between days and lighting (0.16-0.22 px per unit), which explains much of the day-to-day
error. A |z| network trained **only on simulated sweeps** made from one in-focus photo per sphere scored
session-out MAE 12.6 (vs 6.6 trained on real sweeps); with that day's blur rate, Sphere_8 went from 16.3 to 8.1,
leaving mostly a constant offset, which the correction in section 5 removes (`results/sim/`).

## 4. Other sphere sizes
- A size formula (shrink the image to 100 µm scale, scale z back) works on synthetic resized spheres but
  saturates on a real 45 µm sweep (`results/size_scaling/`, `results/size_check/`).
- Blur rate turned out ~size-independent on the same day (45 µm 0.218 vs 100 µm 0.222).

## 5. Calibrate at zeroing (the method the tool uses)
Shoot the in-focus frame plus a few frames at known offsets at the start of each session; from them: measure the
blur curve, simulate full sweeps, train the |z| CNN on the simulations, and fit a correction from its output to the
real z (`defocus_z/calibration.py`).
- 45 µm held-out frames: **MAE 4.4**; same-day 100 µm: 4.8 (`results/sim_size/`).
- On every old 100 µm session, each calibrated from its own frames nearest 0, ±10, ±20, ±50, +75, ±150:
  **|z| MAE 1.4-3.2 in every session, high and low contrast alike; side right 99.3% (high) / 97.6% (low)**
  (`results/calib_sessions/`). Per-session calibration removes the lighting problem from section 1.
- **Blind test** (45 µm, 21 spheres, 12 frames whose z was hidden from us, calibrated on 9 frames):
  **MAE 3.3 per frame, median 1.5, side right on every frame** (`results/blind_test_45um2_scored.csv`).
  Per sphere: |z| MAE 4.2, side right 84.5% (100% for 15 ≤ |z| ≤ 60; weakest at +5/+15 and at +170, past the
  last calibration frame).
- Weak spot: |z| < ~15. The network output barely changes near focus, so +5/+10 read ~0.

## 6. In the 2D tracker (Nov-Dec 2026)
- z runs in a background thread; the tracker's z is identical to running the tool directly on the same frames
  (max difference 0.00 over 72 robot-frames). Tracker frame rate 5.9 → 5.0 fps with z on; z ~2.4 updates/s
  ([../integration/README.md](../integration/README.md)).
- First live test (2026-11-30, 45 µm, 5x): live z matched the knob readout well by eye; not yet scored.
  True focus was 22 units from where the knob had been zeroed, which is why finding true focus matters.
- Calibration now runs from inside the tracker (sphere size typed by the user, Calibrate z button).

## Open questions
- Confirm z units (µm?) and µm/px with a stage micrometer.
- Score live tracking against known knob positions (Save Data at known z).
- Smaller robots than 45 µm; non-spherical robots.
- Moving robots in two-sided mode (sphere identity across calibration and tracking).
