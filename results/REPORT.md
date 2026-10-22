# Defocus z-estimation: baseline vs CNN (dataset v1, 100 µm spheres)

2026-10-22. All errors are in z units (focus-knob readout, assumed µm). Target = `z_rel`.

## TL;DR
- **|z| (distance from focus) is basically solved on this data: MAE ~7** for both the
  hand-crafted baseline and the CNN, ~3–5 on the crisp S1/S2/S3 spheres, ~9–10 with whole sessions held out.
- **The sign (above vs. below focus) is the whole problem.** Signed MAE is 50–70 because
  whole stretches of some spheres get mirrored. It's never a "noisy" error; it's a flip.
- The CNN learns a sign cue that works for high-contrast spheres (4% sign flips) but **reverses
  under the low-contrast lamp/condenser setting** (60–85% flips; S5 comes out as pred ≈ −z).
- The sign info *is* in the images (a consistent ±z difference in center brightness for every sphere,
  plus the S5 zigzag below), but its absolute level varies sphere to sphere more than the cue itself.
  9 spheres spread over 2 illumination settings isn't enough to learn it.
- LOSO is optimistic when a sibling sphere from the same session is in training (S7A: MAE 6 under
  LOSO vs. 72 when Sphere7 is held out entirely). Treat leave-one-session-out as the honest number.

## Results

Signed `z_rel`, MAE / RMSE. Best baseline = random forest on raw radial profile + sharpness (`rf__raw`).

| model | LOSO (9 folds) | leave-one-session-out (7) | within-contrast LOSO | cross-contrast (high↔low) |
|---|---|---|---|---|
| baseline rf__raw | 65.2 / 100.8 | 68.2 / 103.2 | 46.8 / 73.5 | 100.6 / 139.8 |
| CNN (3-seed ensemble) | **49.9** / 101.1 | 68.5 / 111.4 | **38.8** / 74.8 | 102.8 / 145.8 |

|z| only (`|z_rel|` as target), MAE / RMSE:

| model | LOSO | leave-one-session-out |
|---|---|---|
| baseline hgb__raw | 7.6 / 10.8 | 10.5 / 14.5 |
| CNN | **7.2 / 9.6** | **9.0 / 11.9** |

Full grids: `results/baseline/comparison.json`, `results/cnn/*/summary.json`. Per-sphere pred-vs-true plots
are in each run folder (`pred_vs_true.png`).

### Per held-out sphere (LOSO, signed MAE)
| | S1A | S1B | S2 | S3 | S4 | S5 | S6 | S7A | S7B |
|---|---|---|---|---|---|---|---|---|---|
| contrast | high | high | high | high | low | low | low | high | high |
| baseline | 19 | 55 | 98 | 16 | 105 | 108 | 101 | 25 | 52 |
| CNN | 10 | 15 | 15 | 17 | 59 | **153** | 109 | 6 | 21 |
| CNN, \|z\| target | 3 | 4 | 3 | 5 | 16 | 8 | 6 | 7 | 11 |

## Where the errors are

**Sign flips, by contrast (|z| > 30):**

| | minus side | plus side |
|---|---|---|
| baseline, high contrast | 22% | 19% |
| baseline, low contrast | 51% | 72% |
| CNN, high contrast | **4%** | **4%** |
| CNN, low contrast | 85% | 60% |

**Near vs. far (CNN, high-contrast spheres, mean |err|):** near (≤30) 11–13, mid 15–17, far 10–16, i.e. flat.
For the low-contrast spheres error explodes with distance (far: ~200–240) because a flipped sign costs 2|z|.

**Near focus:** for |z| < ~15 the |z| prediction floors at ~10 (see `results/cnn/loso_abs/pred_vs_true.png`).
That's roughly the depth of field of a 10x objective (~λ/NA² ≈ 6–9 µm), where blur barely changes.
In the signed CNN this shows up as a flat shelf around z ≈ 0 on S1B/S2/S3/S7B spanning about ±40.

**Minus vs. plus:** no consistent asymmetry for high-contrast spheres. For low contrast the baseline is
worse on the plus side and the CNN on the minus side, i.e. it's the regime, not the side.

**Scale mismatch between sessions:** in the |z| model, per-sphere slope of pred vs. true is
0.90–0.94 for Sphere7, 1.05–1.09 for S5/S6, ~1.0 for Sphere_1/2/3. Either the focus readout doesn't
mean the same physical distance in every session (units/calibration, medium/coverslip), or sphere size/optics
differ. Worth pinning down because it's a floor on |z| accuracy (~10 at |z|=200).

**Specific spheres:** S4 has a +15 |z| bias across the whole sweep (debris particle stuck to it).
S2's minus side gets called plus by the baseline (bias +97).

**Learning curve** (baseline, signed, held-out MAE vs. number of training spheres): 81 → 79 → 71 → 72 → 64 → 66 → 64
for k = 2..8. Still drifting down with large spread (sd ~35), so more spheres help, but slowly. That's
expected if the limiting factor is the sign cue's sphere-to-sphere variability.

## Why the sign is hard (physics)
Brightfield defocus of a transparent sphere is nearly symmetric about focus. The asymmetric cues are second-order:
the sphere acting as a ball lens (center brighter on the −z side for all 9 spheres, `results/analysis/sign_cue.png`),
plus small changes in apparent radius and fringe structure. Their strength *and sometimes their direction*
depend on condenser NA / lamp setting (illumination coherence), and their baseline level varies per sphere.
So a model trained on one illumination setting doesn't transfer to another (cross-contrast: 50% flips = chance).

## What to collect next (priority order)
1. **Decide how you'll get the sign. This matters more than any model change.**
   - *Cheapest:* run with a **one-sided working range**: put the focal plane ~30–50 beyond one end of the range
     the bot can occupy, so it's always on the same side of focus. Then the |z| model applies directly
     (MAE ~5–10 today). Collect sweeps that extend further on that side (to ~300–400) to see where |z| resolution
     degrades. The focus curves flatten past ~150–200.
   - *Hardware:* a weak **cylindrical lens** in the camera path (astigmatic PSF) is the standard 3D particle-tracking
     trick. Sign becomes x-vs-y elongation, unambiguous and contrast-independent.
   - *Tracking:* temporal continuity can resolve flips for a moving bot except when it crosses focus.
   - If you need both sides from a single image without hardware changes, you need many more spheres
     under one fixed illumination (next point).
2. **Lock one illumination setting and log it** (lamp voltage, condenser aperture/position, field stop, exposure, gain)
   with every sweep. Mixing the two regimes actively hurts the sign; within-contrast training already improves
   signed MAE (CNN 50 → 39) despite the low-contrast folds having only 2 training spheres.
3. **More spheres, more sessions, fewer per session.** Aim for ~15–20 spheres across ≥5 slides/days under the locked
   setting. Sibling spheres in one session look alike (the LOSO vs. session-out gap), so new sessions are worth more
   than more spheres in one field of view.
4. **Full, symmetric, fine sweeps:** ±250 (or your one-sided range) in 5-unit steps everywhere, denser (2–3) within ±30.
   S3 (stops at +135) and S6 (stops at +60) currently can't test the plus side.
5. **Calibrate z.** Confirm units, and measure the knob against something of known thickness (e.g., focus on the top and
   bottom of a coverslip of known thickness). Note the medium (dry vs. water), since focusing through water scales real z
   by roughly n. Do one up-then-down repeat sweep to measure backlash. That sets the label-noise floor, and
   S1/S2 at 3–4 MAE may already be close to it.
6. **Clean samples:** avoid spheres touching debris (S4) and keep the far-side glass surface out of the depth range (S3 > +100).

## Smaller notes / caveats
- "Best baseline" was picked by LOSO MAE across 9 configs, a mild selection effect. The CNN used a single fixed config
  and schedule (no early stopping, no test peeking), so the CNN-vs-baseline comparison slightly favors the baseline.
- CNN seed spread is small on LOSO (per-seed MAE 49–51) and larger on session-out (62–75).
- Normalizing the profile by depth (`norm` features) did not help cross-contrast transfer. The problem is the sign
  cue changing, not just overall contrast.
