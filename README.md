# defocus-tracking

Find how far a microsphere or microrobot is **above or below the focal plane (z)** from how blurred it looks in
a single brightfield image. No z-stage scanning, no special optics: one camera frame in, one z per sphere out.

Built in the Das lab (University of Delaware) as an independent study, to add a z axis to the lab's 2D
microrobot tracker ([MicroRoboScope](https://github.com/MaxSokolich/MicroRoboScope), checked out as "MicroRoboScopeFinal").

**How well it works:** after a few-minute calibration at the start of a session, a blind test on 45 µm spheres
came out at **3.3 z units mean error per frame, with the above/below side right on every frame** (12 frames
from -190 to +170). See [docs/FINDINGS.md](docs/FINDINGS.md).

## How it works (one paragraph)
At the start of a session you photograph the spheres in focus and at a few known focus-knob offsets
(e.g. ±10, 20, 50, 75, 150). From those frames the software measures how fast spheres blur with distance *today*
(this depends on the condenser/aperture settings), simulates a full focus sweep for every sphere, trains a small
neural network on the simulated images to read distance from focus, and corrects it against the real frames.
Above vs below focus is decided per sphere by comparing it with its own calibration frames on each side.
Calibrating per session is what makes it work across lighting settings and sphere sizes.

## Use it in the 2D tracker (the normal way)
**Lab members: you don't need this repo.** Get the tracker's `z-tracking` branch,
[DaddyDaveYA/MicroRoboScope](https://github.com/DaddyDaveYA/MicroRoboScope/tree/z-tracking): it has everything (its own copy of the z code, a double-click launcher,
setup and user guides). Start at its [ztracking/README.md](https://github.com/DaddyDaveYA/MicroRoboScope/blob/z-tracking/ztracking/README.md). In short: set exposure, find focus,
press **Save z frame** at each knob position, type the **sphere size**, press **Calibrate z**, click robots.
z appears live in the tracker and in its Excel output.

This repo is the research behind it: experiments, datasets, results, and command-line tools for running z on
folders of images or a live camera folder without the tracker.

## Use it on its own (command line)
Setup (Windows, Python 3.12; CPU-only works but calibration is much slower):
```
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu126
```
Shoot calibration frames into one folder: `zero.tiff` (in focus), `z_plus_10.tiff`, `z_plus_20.tiff`, ...,
`z_minus_10.tiff`, ... Then:
```
.venv/Scripts/python calibrate.py calib_folder --diameter 45 --side both --name 45um_1120
.venv/Scripts/python predict.py frames --calib models/calib/45um_1120_plus --calib-minus models/calib/45um_1120_minus --out z.csv
.venv/Scripts/python live.py --watch spinview_folder --calib models/calib/45um_1120_plus --calib-minus models/calib/45um_1120_minus --show
```
`--side plus` (one side only, "offset mode") is the most robust choice for moving robots: keep them on that side
of focus and the sign never has to come from the image.

From Python (this is what the tracker calls):
```python
from defocus_z import ZEstimator
est = ZEstimator("models/calib/45um_1120_plus", "models/calib/45um_1120_minus")
zs = est.estimate_at(frame, [(x1, y1), (x2, y2)], ids=[1, 2])   # one dict per robot: z, z_abs, side_conf, note
```

## Limitations (know these before trusting a number)
- **z units = focus-knob units** (probably µm, not yet confirmed with a reference).
- **Recalibrate whenever the illumination optics change** (condenser aperture/height, field stop). Lamp brightness
  and exposure matter less (frames are flat-fielded), but keep them fixed within a session.
- **Near focus (|z| < ~15) is a dead zone:** 0 and 10 look almost the same, so small z reads ~0.
- **Two-sided mode needs each sphere to have been in place during calibration** (it compares a sphere with its
  own calibration frames). Spheres it can't match are shown as above focus. For moving robots use offset mode.
- **The sphere size in µm is turned into pixels with a fixed scale for our setup** (Zeiss Axiovert 200, 5x,
  FLIR Blackfly 2448x2048: 100 µm ≈ 152 px). Another objective or camera needs `REF_RADIUS_PX` in
  `defocus_z/imaging.py` changed.
- Tested on 45 and 100 µm spheres (some magnetic) in a thin water layer, brightfield.

## What's in here
| | |
|---|---|
| `defocus_z/` | **the tool** (needs only torch, numpy, scipy, pandas, opencv). `imaging` frames → spheres → crops, `simulate` blur model, `cnn` network, `zmap` output correction, `side` above/below, `calibration`, `estimator` (`ZEstimator`), `worker` (background z thread for the tracker), `tracking` (for live.py) |
| `calibrate.py`, `predict.py`, `live.py` | command-line front ends |
| `integration/` | development record of the tracker integration: tests and measurements (the integration itself lives on the tracker branch) |
| `docs/` | [FINDINGS.md](docs/FINDINGS.md) (what we learned), `lab_protocols/` (dated session checklists). The user guide is on the [tracker branch](https://github.com/DaddyDaveYA/MicroRoboScope/blob/z-tracking/ztracking/docs/USER_GUIDE.md) |
| `research/` | the experiments behind the findings, dataset tools, literature notes ([research/README.md](research/README.md)) |
| `data/processed/` | the 100 µm training/evaluation datasets v1-v3 (384 px crops + labels; each has a README) |
| `data/raw/` | raw sweeps, **not in git** (~900 MB), see [data/raw/README.md](data/raw/README.md) |
| `results/` | experiment outputs, indexed in [results/README.md](results/README.md) |
| `models/` | calibrations and trained weights, **not in git** (made locally by calibrate.py) |
| `CLAUDE.md` | running research log and project rules (also read by the Claude Code assistant used to build this) |

## License
MIT, see [LICENSE](LICENSE). This covers this repository only; MicroRoboScopeFinal (the 2D tracker) is a separate
project of the Das lab.
