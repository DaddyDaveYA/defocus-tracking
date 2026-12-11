# research/

Everything that produced the findings in ../CLAUDE.md but is not part of the tool. Kept runnable.
Run from this folder (so `defocus` and `experiments` import), e.g.:
```
cd research
../.venv/Scripts/python -m pip install -r requirements.txt
../.venv/Scripts/python -u -m experiments.calib_sessions
```
Outputs still go to ../results/ and models to ../models/.

| | |
|---|---|
| `defocus/` | research library: data loading (`data.py`, dataset in ../data/processed/v3), CV splits, metrics/plots, hand-made features, calibration-stack matcher (`calib.py`). `cnn`, `simulate`, `zcal`, `sidecal` re-export the tool's code in ../defocus_z |
| `experiments/` | one script per study (baseline, CNN CV, analysis, matcher, simulated training, size scaling, real size checks, per-session calibration, lab tests, final 100 µm models) |
| `tools/` | dataset building from raw sweeps: `qc.py` (find spheres, focus curves), `build_dataset.py` (crops + labels) |
| `legacy_predict.py` | the pre-calibration predict modes (fixed 100 µm models in ../models/legacy_100um, size formula, signed model) |
| `reports/`, `notes/` | literature / dataset search |
