# Defocus z-tracking of microrobots (Das lab, UD — independent study)

Goal: predict a sphere's z position from how defocused it looks in a single brightfield image.
Developing on ~100 µm spheres first, then scaling down to smaller bots.

## Hardware / acquisition
- Zeiss Axiovert 200, 10x objective, FLIR Blackfly color 2448x2048, captured via SpinView.
- A "sweep" = TIFFs named `z_minus_N / z_zero / z_plus_N`. z comes from the focus-knob readout
  (units not yet confirmed, probably µm). All reported errors are in these z units.

## Layout
- `data/processed/v1/` — the dataset: 328 crops (384x384 8-bit PNG) of 9 spheres + `labels.csv`, `qc.json`. Read its README.md.
- `data/raw/` — raw sweeps, gitignored; originals are `../Sphere_*.zip`.
- `tools/` — dataset building: `qc.py` (detect spheres, focus curves), `build_dataset.py` (crops + labels), `crop_spheres.py` (single sweep).
- `defocus/` — library: `data.py` (loading, contrast groups), `splits.py`, `features.py` (radial profile + sharpness), `evaluate.py` (metrics + plots), `cnn.py`.
- `experiments/` — runnable entry points; each writes to `results/<name>/`.
- `predict.py` — run the saved models on raw TIFFs/crops (same preprocessing as build_dataset.py).
- `models/` — saved weights from `experiments.train_final` (gitignored; retrain in ~3 min). `notebooks/` — scratch exploration.

## Running
Use the project venv: `.venv/Scripts/python` (Windows). Run experiments as modules from the repo root:
```
.venv/Scripts/python -m experiments.baseline
.venv/Scripts/python -u -m experiments.cnn --seeds 3
.venv/Scripts/python -m experiments.analyze
.venv/Scripts/python -m experiments.train_final     # all-sphere models for predict.py
.venv/Scripts/python predict.py <tiffs or folder> [--annotate DIR] [--out CSV]
```

## Data facts that matter
- **Target is `z_rel` = z_stage − focus_offset**, not z_stage. The nominal zeros were off by up to 25 (S1B's real focus is at +24).
- Frames are flat-field corrected: background = 128. Spheres are re-centered in every crop.
- Two illumination regimes: S4/S5/S6 (Sphere_4/5/6) are low-contrast gray; S1–S3/S7 are dark and crisp. `data.CONTRAST` maps session → regime.
- S1A/S1B share a session (Sphere_1), as do S7A/S7B (Sphere7).
- Uneven coverage: S3 stops at +135, S6 at +60. Steps are 15 for sweeps 1–4 and 5/10 for 5–7.
- S3 above about +100: the glass surface (scratches, debris) comes into focus in the background.
- S4 has a debris particle touching the sphere around −30..+60.

## Current findings (see results/REPORT.md)
- |z| is easy (MAE ~7 baseline and CNN); the above/below-focus **sign** is the real problem.
- Sign cue is illumination-dependent: CNN trained mostly on high-contrast flips the sign on low-contrast spheres.
- LOSO overestimates when a sibling sphere from the same session is in training; quote leave-one-session-out too.
- On this GPU (RTX 3050 Ti laptop) `channels_last` was 4x slower and AMP gave nothing, so both are off.

## Rules
- **Split by sphere, never randomly by frame.** Primary protocol is leave-one-sphere-out (`splits.loso`); also report leave-one-session-out (`splits.losesso`), which is stricter because sibling spheres share a session.
- Held-out evaluation must cover at least one low-contrast (S4–S6) and one high-contrast sphere (LOSO does this automatically).
- No hyperparameter or epoch selection on the held-out sphere. Inner CV on training spheres only, or a fixed schedule.
- Report MAE and RMSE in z units, plus predicted-vs-true plots per held-out sphere (`evaluate.plot_pred_vs_true`).
- Compare models on identical splits.

## Working style
Direct and casual. When something breaks, diagnose it and explain it before fixing. Ask before big restructuring.
