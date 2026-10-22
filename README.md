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
