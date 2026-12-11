# Defocus z-tracking of microrobots (Das lab, UD — independent study)

Goal: predict a sphere's z position from how defocused it looks in a single brightfield image.
Developing on ~100 µm spheres first, then scaling down to smaller bots.

## Hardware / acquisition
- Zeiss Axiovert 200, **5x objective** (user, 2026-11-30; fits 100 µm spheres = ~152 px -> 0.66 µm/px = 3.45 µm
  pixels / 5.2x), FLIR Blackfly color 2448x2048, captured via SpinView. Tracker's Objective box defaults to 10: set it to 5.
- A "sweep" = TIFFs named `z_minus_N / z_zero / z_plus_N`. z comes from the focus-knob readout
  (units not yet confirmed, probably µm). All reported errors are in these z units.

## Layout (cleaned 2026-11-20; pre-cleanup copy in ../defocus-tracking_backup_2026-11-20/)
- `defocus_z/` — **the tool** (only torch, numpy, scipy, pandas, opencv): `imaging.py` (frames -> flat-field ->
  spheres -> 384 px crops), `cnn.py`, `simulate.py` (disk-blur model, radius curve), `zmap.py` (output map),
  `side.py` (above/below from a sphere's own calibration frames), `calibration.py` (calibrate / load),
  `estimator.py` (`ZEstimator`: `estimate_frame`, `estimate_at(frame, positions, ids)` for the 2D tracker,
  `predict_crops`), `tracking.py` (nearest-neighbour tracks for live.py), `worker.py` (`ZWorker`: non-blocking
  background z thread for the 2D tracker). `pyproject.toml` makes it `pip install -e`-able. **A copy ships in the
  tracker branch as `../external/MRSF/ztracking/defocus_z/`: keep the two identical** (copy changes across, check with
  `diff -r -x __pycache__`).
- `calibrate.py`, `predict.py`, `live.py` — thin CLIs over defocus_z (calibrated mode only).
- `models/calib/<name>/` — saved calibrations (calib.json + cnn_s*.pt). `models/legacy_100um/` — the old fixed
  100 µm models (v3; `v1/` = v1), used only by research.
- `integration/` — development record of the tracker integration: README.md (what changed, measurements, lab
  checks), `simulate_tracker.py` (20 fps stand-in, no GUI), `test_tracker_z.py` (the real tracker GUI headless on the
  blind-test stills, scores the Excel Z column).
- **Tracker side** (user decision 2026-12-11: labmates should need only one repo): `../external/MRSF`, branch
  `z-tracking`, on the fork github.com/DaddyDaveYA/MicroRoboScope. It is self-contained: `ztracking/` holds
  `defocus_z/` (copy), `run_tracker.py` + `start_tracker.bat` (launcher), `requirements.txt`, README and
  docs/ (SETUP, USER_GUIDE, FINDINGS). `classes/gui_functions.py` puts `ztracking/` on sys.path and on the
  Calibrate z subprocess's PYTHONPATH, so nothing is pip-installed. Laptop: `../.venv-tracker` (Python 3.12),
  started via `../Start tracker.bat`; this repo is no longer pip-installed there.
  In the tracker the user types the sphere size (µm box, no default; user's decision 2026-12-11, never auto-measure)
  and presses Calibrate z, which runs `python -m defocus_z.calibration` in its own process and loads the result.
- `docs/lab_protocols/` — lab checklists.
- `research/` — everything else, kept runnable from `research/` (`../.venv/Scripts/python -m experiments.X`):
  `defocus/` (data, splits, evaluate, features, calib = GDPT-style matcher; cnn/simulate/zcal/sidecal re-export
  defocus_z), `experiments/`, `tools/` (qc.py, build_dataset.py), `legacy_predict.py` (old default/--side/--diameter
  modes), `reports/`, `notes/` (dataset search). See research/README.md.
- `data/processed/v3/` — 100 µm dataset (710 crops, 17 spheres; `DEFOCUS_DATA=v1|v2` for older). `data/raw/` — raw
  sweeps incl. 2026-11-11 45 µm / 100 µm (gitignored). `results/` — experiment outputs.
- External (not ours, read-only): `../external/MRSF` = MicroRoboScopeFinal (the lab's 2D tracker, target for
  integration), `../external/MMMS` = its older version. Never push to their upstream (MaxSokolich); our tracker work goes to the fork.

## Running
`.venv/Scripts/python` (Windows) from the repo root:
```
.venv/Scripts/python calibrate.py <zero + calib frames> --diameter UM --side both --name NAME   # ~4 min per side
.venv/Scripts/python predict.py <frames> --calib models/calib/NAME_plus --calib-minus models/calib/NAME_minus [--out CSV]
.venv/Scripts/python live.py --watch|--replay|--video ... --calib ... [--calib-minus ...] [--show] [--out CSV]
```
Research (from research/): `../.venv/Scripts/python -u -m experiments.calib_sessions` etc.

## Data facts that matter
- **Target is `z_rel` = z_stage − focus_offset**, not z_stage. The nominal zeros were off by up to 25 (S1B's real focus is at +24).
- Frames are flat-field corrected: background = 128. Spheres are re-centered in every crop.
- Two illumination regimes: S4/S5/S6 (Sphere_4/5/6) are low-contrast gray; S1–S3/S7 are dark and crisp. `data.CONTRAST` maps session → regime.
- S1A/S1B share a session (Sphere_1), as do S7A/S7B (Sphere7).
- Uneven coverage: S3 stops at +135, S6 at +60. Steps are 15 for sweeps 1–4 and 5/10 for 5–7.
- S3 above about +100: the glass surface (scratches, debris) comes into focus in the background.
- S4 has a debris particle touching the sphere around −30..+60.
- Sphere_8 (2026-11-06) was shot with locked SpinView settings (background ~159) and is high-contrast.
  S8B/S8C are a close pair that drifted together mid-sweep (magnetic); only their pre-drift frames are kept.
  S8G/S8H are a close but stable pair. `research/tools/qc.py` masks neighbours now; before that, close pairs shared one focus curve.
- Spheres closer than ~250 px center-to-center break `features.refine_center` (it gets pulled to the neighbour).
- `models/legacy_100um/` is trained on v3; `models/legacy_100um/v1/` on v1 (research only now).

## Current findings (see results/REPORT.md; v2 baseline numbers in results/v2_baseline.md)
- |z| is easy (MAE ~7 baseline and CNN); the above/below-focus **sign** is the real problem.
- Sign cue is illumination-dependent: CNN trained mostly on high-contrast flips the sign on low-contrast spheres.
- LOSO overestimates when a sibling sphere from the same session is in training; quote leave-one-session-out too.
- Calibration-stack matching (v3, session-out): |z| MAE ~15, wrong side 31–34% overall vs CNN 17%. Even with only
  low-contrast references it gets low-contrast signs right only ~50% of the time, so plain matching finds no
  consistent sign cue there either. Useful as a no-training check, e.g. one sweep of a new sphere size.
- Simulated sweeps (`defocus_z/simulate.py`, `research/experiments/sim_train.py`): defocused frame ≈ in-focus frame blurred by a disk
  of radius blur_rate·|z| (R² 0.98–1.00). blur_rate is 0.18–0.19 px/unit for Sphere_1–3 and 0.16 for Sphere7/8 (camera
  moved), 0.17–0.22 low contrast. A |z| CNN trained only on simulated sweeps scores session-out MAE 12.6 vs 6.6 real;
  Sphere_8 goes 16.3 → 8.1 when the blur rate comes from that day, leaving mostly a constant −7.5 offset. No sign.
- Offset focus (lab partner's idea; was `predict.py --side`, now one-sided calibration): if spheres never cross focus (focus on the dish floor or
  past a resting sphere), z = side x |z| model and the sign never comes from the image. Existing session-out |z|
  results restricted to one side: MAE 6.3 (plus) / 7.4 (minus), low contrast ~8-9, vs signed model 14.5 / 21.6 with
  9-27% wrong side. Frames with |z| < 10 get a "near focus" note.
- Size formula (was `predict.py --diameter`, now `research/legacy_predict.py`): geometric optics has no length scale, so z(D) = s * z_100(image shrunk
  by s), s = D/100 µm. Tested only on synthetic resized spheres so far (`research/experiments/size_scaling.py`, session-out,
  2 seeds): MAE 5.4 / 8.2 / 10.9 / 14.0 / 17.0 at 50 / 75 / 100 / 125 / 150 µm, i.e. error / s ~11 at every size,
  slope 0.95-0.98. Without the formula: 14.2 / 14.3 / 10.9 / 17.6 / 38.8 (slope 0.52 at 150). The 10.9 at 100 µm
  (vs 6.6 on real frames) is the real-trained model scored on simulated images. Next: a real 45 µm sweep plus a
  same-day 100 µm sweep, to check that the blur rate is size-independent and that diffraction doesn't break it.
- First real 45 µm sweep (2026-11-11, `data/raw/sweeps_45um/`, `research/experiments/size_check_real.py`, results/size_check/45um_plus):
  spheres measure 68 px (= 0.45 x the 100 µm calibration). Spheres rearranged between -5 and 0 and at -35, so only
  0..+200 is used. Formula: MAE 11.9 over 0..90 but not linear: reads ~20 from 0 to 25 (an enlarged 45 µm sphere
  looks softer than a 100 µm one in focus), slope ~0.8 from 35 to 120, and saturates at ~94 (= 0.45 x training max)
  beyond 130. Naive model: MAE 14.8, bias +15. Signed model wrong side 27% -> use offset mode. Blur rate 0.218
  (R2 0.91) vs 0.16-0.19 for 100 µm, but on a different day; needs the same-day 100 µm sweep to compare.
- Same-day 100 µm sweep (2026-11-11, `data/raw/sweeps_100um_1111/`, plus files named `zero_plus_N`; `imaging.zof`
  reads both): 6 spheres, 3 roll on the floor (tracked frame to frame), focus +1..+5. Through-origin blur rate
  0.222 vs 0.218 for 45 µm, so blur is ~size-independent; but today's rate is 0.22 vs 0.165 on the training days,
  and the saved models read today's 100 µm spheres +19 too high (|z| MAE 20). Blur is not one rate: radius vs |z|
  has a near-focus dead zone and 45 µm grows slower far out (0.19 vs 0.24 px/unit).
- **Best protocol so far: calibrate at zeroing** (`research/experiments/sim_size.py`, results/sim_size/). In-focus frame of
  each sphere + 5 frames at z = 0,20,40,80,120: (1) blur-radius curve from those frames (`defocus_z.simulate.radius_curve`),
  (2) |z| CNN trained only on simulated sweeps, (3) monotone map from the model's output to z, fit on the same 5
  frames. Held-out frames (calibration z excluded): 45 µm MAE 4.4 (2.7 for 30-120, 6.5 for 120-200), today's 100 µm
  4.8; map fit on half the spheres and tested on the other half: 4.7. Without the map the sim models read 15-20 low.
  The size formula + same map: 14.6 (saturates past ~130 at 45 µm), so simulation beats the formula.
- End-to-end check of `calibrate.py` + `predict.py --calib` (models/calib/test45_1111, frames 0,20,40,80,120 only,
  35 spheres, ~7 min): held-out plus-side frames MAE 4.4 (0-30: 6.3, 30-120: 2.2, 120-200: 7.1). Weak spot: +5..+15
  read 0-3 because the raw output barely moves near focus and the map has no point between 0 and 20; adding
  calibration frames at +10 (and +160 for the far end) should help.
- Two-sided calibration (`predict.py --calib PLUS --calib-minus MINUS`, `defocus_z/side.py`): one calibrate.py run
  per side on the same frames; the side is chosen per sphere by NCC between the test crop and that sphere's own
  calibration frame on each side, blurred on to the predicted |z|. Needs the spheres to stay put (matched by
  position). 100 µm 11-11 (true |z|): 100% minus / 90% plus, wrong only beyond +157 (calibration ended at +75).
  45 µm sweep 2 calibration frames, leave-one-frame-out: 99.4% (167/168), margins only ~0.005 NCC; gradient or
  Laplacian NCC did worse (64-93%). Sweep-2 plus model is flat near focus (raw 4/3/5 at 0/10/20), so +10 reads 0.
- **Blind test (2026-11-11, 45 µm sweep 2, `data/raw/sweeps_45um_2/blind_test/`, user held the answers; scored in
  results/blind_test_45um2_scored.csv):** 12 frames at 45,-95,130,60,100,-35,5,15,-15,-140,-190,170, calibrated on
  9 frames (0,+10..+75,-10..-50). Per frame (median of 21 spheres, side by majority): MAE 3.3, median 1.5, every
  side right; worst +170 -> +158 and +5 -> 0/-3. Per sphere: |z| MAE 4.2, side right 84.5% (100% for 15 <= |z| <= 60
  and -190; 90-95% at 95-140; 62% at +170; 24-52% at +5/+15). Extrapolation past the calibration frames held up
  (-190 -> -193, -140 -> -140).
- **Calibrate-at-zeroing on every old 100 µm session** (2026-11-20, `research/experiments/calib_sessions.py`, results/
  calib_sessions/): each session calibrated only from its own frames nearest 0, +-10, +-20, +-50, +75, +-150
  (both sides, sidecal for the side), scored on its other frames. |z| MAE 1.4-3.2 in every session, high and low
  contrast alike (low: 2.1, high: 2.2); signed z MAE 2.6 high / 8.5 low; side right 99.3% high, 97.6% low (5 wrong
  of 519 frames with |z|>15, two of them in Sphere_5 at |z| 100-150 -> its z MAE 15). Old session-out CNN on the
  same frames: |z| 1.6-18.8, side right 22-29% on Sphere_5/6. So per-session calibration handles the different
  lamp/condenser settings; z_rel used, i.e. an accurate zero.
- Cross-field, same day (45 µm, offset mode, plus side): sweep-1 calibration on sweep-2 frames frame MAE 5.1, sweep-2
  calibration on sweep-1 frames 4.1 (vs 3.3-4.4 on their own field); near focus (+5/+15) off by 5-9.
- Cleanup (2026-11-20): tool split into defocus_z/, research moved to research/. Verified: blind test via
  the new predict.py identical to before (252 rows, z / side_conf diff 0); estimate_at == estimate_frame even with
  +-8 px position noise; legacy modes identical to the old predict.py; all experiments import.
- Speed (2026-11-13): find/crop was 18 s/frame on a crowded 45 µm frame (full-frame label loop per blob, GaussianBlur
  per sphere, hypot maps per neighbour). Now bounding-box labelling, one blur per frame, half-plane neighbour test on
  dark pixels only: byte-identical crops (verified vs the old code on 140 + 109 spheres), ~0.3 s. live.py: median
  0.45 s/frame for 21 spheres (offset or two-sided), first frame ~1 s. Live default skips the 8-flip averaging:
  blind test frame MAE 3.8 (vs 3.3), per-sphere |z| 4.7 (vs 4.2); `--accurate` turns it back on.
- Sizes: `diameter_um` (labels.csv column, or `data.DIAMETER_UM` per session, default 100). `CalibConfig.size_tol`
  (research matcher) restricts matching to similar sizes. All v1–v3 spheres measure 73–79 px radius in focus.
- On this GPU (RTX 3050 Ti laptop) `channels_last` was 4x slower and AMP gave nothing, so both are off.
- **First live test in the tracker (2026-11-30, 45 µm, 5x):** z shown live on the tracker's z LCD matched the
  microscope's focus readout well (user's judgement, screen video recorded; no scored numbers yet). True focus was
  +22 on the old knob zero (edge-sharpness peak, symmetric falloff), knob re-zeroed there. Calibration frames
  (SpinView, BGR8, background ~162) in `data/raw/calib_45um_1130/` (0, ±10, ±20, ±50, ±75, ±150) -> models/calib/
  1130_plus / 1130_minus, two-sided. Only 5 calibration spheres (crowded field, many clumps; marked in
  results/calib_1130_spheres.png); in two-sided mode only those get a side, others show as plus. Near focus the
  model can't tell 0 from 10 (raw 5 vs 6). Lab notes: start the tracker on the laptop only via
  the launcher, now `ztracking/run_tracker.py` on the tracker branch (plain `main.py` fails: PyQt imported before torch -> c10.dll WinError 1114, and the
  lab-PC model path); the GUI's exposure box does nothing (set exposure in SpinView, then close it); let the dish
  settle (coils off, covered) before shooting, sinking/drifting spheres showed as dark halos.

## Rules
- **Split by sphere, never randomly by frame.** Primary protocol is leave-one-sphere-out (`splits.loso`); also report leave-one-session-out (`splits.losesso`), which is stricter because sibling spheres share a session.
- Held-out evaluation must cover at least one low-contrast (S4–S6) and one high-contrast sphere (LOSO does this automatically).
- No hyperparameter or epoch selection on the held-out sphere. Inner CV on training spheres only, or a fixed schedule.
- Report MAE and RMSE in z units, plus predicted-vs-true plots per held-out sphere (`evaluate.plot_pred_vs_true`).
- Compare models on identical splits.

## Working style
No git commits until the user has tested things. Never push to the tracker's upstream repo (other people's work); tracker changes go to the fork DaddyDaveYA/MicroRoboScope. This repo is public on github.com/DaddyDaveYA/defocus-tracking; commit with the GitHub noreply email, never the personal one.

Direct and casual. When something breaks, diagnose it and explain it before fixing. Ask before big restructuring.
