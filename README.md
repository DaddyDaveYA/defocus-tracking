# defocus-tracking

Single-image z estimation for microrobots from brightfield defocus (Das lab, UD).
Current stage: 100 µm spheres, 10x objective.

## Setup
```
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu126
```

## Run
```
.venv/Scripts/python -m experiments.baseline   # radial profile + sharpness -> ridge / RF / GBM
.venv/Scripts/python -m experiments.cnn        # small CNN, same splits
.venv/Scripts/python -m experiments.analyze    # error breakdown + transfer / learning-curve checks
```
Outputs go to `results/`. See `CLAUDE.md` for data notes and evaluation rules, and
`results/REPORT.md` for the latest findings.

## Try the model on new frames
```
.venv/Scripts/python -m experiments.train_final            # ~3 min, writes models/ (gitignored)
.venv/Scripts/python predict.py path/to/sweep_folder --annotate annotated --out preds.csv
```
`predict.py` takes raw SpinView TIFFs (or folders of them, or 384px processed crops), finds the
spheres, and prints `z_signed` (signed model) and `z_abs` (|z| model) relative to best focus.
Trust `z_abs` (~7 units in CV). Trust the sign only for dark, crisp spheres under the
high-contrast lamp setting; low-contrast spheres get flagged.
