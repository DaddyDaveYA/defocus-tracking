# results/

Outputs of the experiments in `../research/experiments/` (and of the tool's CLIs), roughly in the order they
were made. Errors are in focus-knob units. The story they tell: [../docs/FINDINGS.md](../docs/FINDINGS.md).
Shareable overview: **`accuracy_summary_2026-12-04.pdf`** and the figures in `summary/`.
`.log` files are the console output of the run named in them.

## Start here
| | |
|---|---|
| `accuracy_summary_2026-12-04.pdf` | one-document accuracy summary (made by `research/reports/accuracy_summary.py`) |
| `summary/` | summary figures: blind test, per-session calibration, distance and direction accuracy |
| `blind_test_45um2_scored.csv` | **the blind test** (45 µm, 12 hidden-z frames, 21 spheres): per sphere and frame; `blind_test_45um2.csv/.log` = raw predictions |
| `calib_sessions/`, `calib_sessions.log` | calibrate-at-zeroing on every old 100 µm session (`experiments.calib_sessions`) |

## Early models on the 100 µm datasets (Oct-Nov 2026)
| | |
|---|---|
| `REPORT.md` | first full report: baseline vs CNN on dataset v1, why the sign is hard (2026-10-22) |
| `v2_baseline.md` | baseline re-run on dataset v2, incl. the new Sphere_8 session |
| `baseline/` | hand-made features + regressors (`experiments.baseline`): per split, `features.csv` |
| `cnn/`, `cnn_*.log` | CNN cross-validation (`experiments.cnn`): `loso` / `losesso` (leave-one-sphere / session-out), `_abs` = |z| target, `_v3` = dataset v3, `contrast`, `within` = contrast-group splits |
| `analysis/`, `analyze.log` | where the errors are: error vs z, sign cue, learning curve (`experiments.analyze`) |
| `calib/` | calibration-stack matching baseline (`experiments.calib_match`) |
| `train_final*.log` | training the deployable 100 µm models on all spheres (`experiments.train_final`) |
| `lab_test_2026-10-26/`, `lab_test2_2026-10-26/` | first blind lab tests (one sphere each); `NOTES.md` inside |
| `lab_test3_2026-11-06/` | dense-field test frames scored for every model, PDF scorecard (`experiments.lab_test3`) |
| `v3/` | the old lab tests re-scored with the v3 models |

## Simulation, sizes, calibration (Nov 2026)
| | |
|---|---|
| `sim/`, `sim_train_losesso.log` | blur model fits (`blur_rates.csv`) and |z| models trained on simulated sweeps (`experiments.sim_train`) |
| `size_scaling/`, `size_scaling.log` | size formula on synthetic resized spheres (`experiments.size_scaling`) |
| `size_check/` | size formula and offset mode on real 45 µm and same-day 100 µm sweeps (`experiments.size_check_real`) |
| `sim_size/`, `sim_size_45*.log` | calibrate-at-zeroing prototype on 45 µm / 100 µm (`experiments.sim_size`) |
| `calibrate_*.log`, `predict_calib45.log` | `calibrate.py` / `predict.py` runs for the 45 µm calibrations and their check |
| `calib_1130_spheres.png` | the 5 spheres the 2026-11-30 calibration used (crowded field) |
