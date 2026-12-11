# Integration with the 2D tracker (MicroRoboScopeFinal)

Status: **tested in the lab, published on a fork** (2026-12-11). The tracker changes live on branch `z-tracking`
of [DaddyDaveYA/MicroRoboScopeFinal](https://github.com/DaddyDaveYA/MicroRoboScopeFinal/tree/z-tracking), a fork
of the lab's [MaxSokolich/MicroRoboScopeFinal](https://github.com/MaxSokolich/MicroRoboScopeFinal) (based on its
commit 49ec9ff; its `main` is untouched). To get it:
```
git clone -b z-tracking https://github.com/DaddyDaveYA/MicroRoboScopeFinal.git external/MRSF
```
next to this repo (`run_tracker.py` looks for `../external/MRSF`, or set `MRSF=<path>`). Merging into the lab's
`main` would be a pull request to the original repo, for its maintainer to decide.

## Setup on this laptop (Windows, RTX 3050 Ti)
The tracker gets its own environment, `Lab/.venv-tracker` (Python 3.12), outside both repos:
```
py -3.12 -m venv .venv-tracker
.venv-tracker/Scripts/python -m pip install -r <tracker requirements.txt, PyQt5-Qt5 unpinned> stable_baselines3 pyqtgraph "torch==2.14.1+cu126" --extra-index-url https://download.pytorch.org/whl/cu126
.venv-tracker/Scripts/python -m pip install -e defocus-tracking --no-deps
```
- The tracker's `requirements.txt` was frozen on a Mac: `PyQt5-Qt5==5.15.17` has no Windows build (use 5.15.2),
  and it misses `stable_baselines3` (imported at startup, pulls in torch anyway), so torch is not a new dependency.
- Camera: EasyPySpin needs FLIR's PySpin (`spinnaker_python` wheel from Teledyne FLIR, matching the installed
  Spinnaker SDK and Python 3.12); installed here (spinnaker_python 4.4.0.246). Without it the tracker falls back
  to `cv2.VideoCapture(0)` (the webcam), and video files work.
- Run on this laptop: double-click `Lab/Start tracker.bat` (desktop shortcut "Start tracker"), or
  `.venv-tracker/Scripts/python defocus-tracking/integration/run_tracker.py` (from `Lab`; `--check` = setup check). It works around the lab-PC-only paths and sets the camera to BGR8 at startup,
  without editing the tracker. It also turns on Qt high-DPI scaling, shrunk to fit the screen: the tracker's
  layout is fixed pixels for ~1920x1080 at 100%, and on this laptop (3456x2160 at 250%) Qt 5 otherwise scales
  only the fonts, so every label and button was clipped. Override with `QT_SCALE_FACTOR=<x>`. On the lab PC: see [LAB_PC_SETUP.md](LAB_PC_SETUP.md) (own venv, `start_tracker_lab_pc.bat`).

## What changed in the tracker (4 files, +253/-4 lines, all additive)
- `classes/Tracking/robot_class.py`: `Robot.uid` (stable id; robots are deleted from `robot_list` by index),
  `z_list`, `z_frame_list`, `add_z`, "Z"/"Z Frame" in `as_dict`. `blur_list` unchanged.
- `classes/Tracking/tracker_class.py` (`VideoThread`): after `track_robot()`, `submit_z(frame)` hands the raw frame
  and robot positions to the background worker (non-blocking, newest frame wins); next to `add_blur`,
  `add_z(*latest_z(bot))` stores the latest smoothed z and the frame it was measured on (NaN when no calibration,
  not found yet, or older than 2 s). Keeps `last_raw_frame` for "Save z frame".
- `classes/Tracking/tracking_panel_class.py`: new robots start with z NaN; middle-click clear also clears z.
- `classes/gui_functions.py` (`MainWindow`): owns `z_worker` (survives Start/Stop). Two buttons under the cropped
  view: **Load z calib** (folder picker for `models/calib/<name>`; for a `_plus` folder with a `_minus` sibling it
  asks two-sided vs offset mode; click again to turn z off) and **Save z frame** (writes the current raw frame as
  `<data dir>/z_calibration/<date>/<name>.tiff` for calibrate.py). Below them (added 2026-12-11, user: the sphere
  size must be typed in by the user, never guessed): a **sphere size (µm)** box (starts empty) and **Calibrate z**:
  pick the folder of z frames (defaults to today's), it runs `python -m defocus_z.calibration <folder> --diameter
  <size> --out <folder>/calib_<size>um` in its own process (QProcess; the tracker keeps running, progress in the
  log, click again to cancel), writes `calib_<size>um_plus` / `_minus` next to the frames and loads the result
  (two-sided when both sides were shot). Refuses without a size; Load z calib fills an empty size box from the
  calibration and warns if the box disagrees with it. With z on, the Blur LCD shows z. Excel robot
  sheets get "Z (focus units)" and "Z Frame" columns before Path X/Y (empty cell when no z). Clear tracking
  and closing the window clean up the worker.

The z code itself is `defocus_z` (`ZEstimator.estimate_at` + `ZWorker` in `defocus_z/worker.py`), installed into
the tracker's Python with `pip install -e`, so the tracker has no copy of it.

## Tests
- `simulate_tracker.py`: stand-in tracker loop at 20 fps (no GUI). 5 robots, two-sided: 1.6 ms per frame for
  submit+read, ~4.3 z updates/s, z ~0.3 s behind the camera.
- `test_tracker_z.py`: the real tracker GUI, headless, on a lossless video of the blind-test stills, robots placed by
  real clicks, z calibration loaded through the button handler, data recorded with "Save Data", Excel Z scored
  against the true z. Results: see "Measured" below.

## Measured (2026-11-21, test_tracker_z.py, this laptop, 45 µm blind-test stills, 6 robots, two-sided, 30 frames per still)
- **Tracker z == direct `ZEstimator.estimate_at`** on the same frames and positions: max difference 0.00 over 72
  robot-frames. So the integration adds no error; accuracy is the tool's (tta off).
- Tracker frame rate: 5.9 fps without z, 5.0 fps with z (z thread competes for Python's GIL, ~15% slower). z: ~2.4
  updates/s (0.3-0.45 s each), the rest of the frames dropped as stale by design.
- Per frame (median of the 6 robots): MAE 18.6, but 4.4 without +170. +170 is read -5 because 3 of these 6 spheres
  get the side wrong there (the original blind test had 8 of 21 wrong at +170, past the +75 calibration end; its
  21-sphere majority still came out +158). +15 reads 0 (known near-focus dead zone). Per robot |z| MAE 5.1, side
  right 86%.
- Testing notes: a lossless FFV1 video is unusable here (the tracker seeks before every frame; 1-4 s per seek), so
  the test plays an image sequence. A run left overnight measured hours per frame: the laptop slept.

## Not z related, found while testing (lab-PC-only paths in the tracker; the test works around them)
Decision (user, 2026-11-30): leave these alone; the z-tracking branch stays z-only.
- `classes/Control/multi_agent_algorithm.py:38` loads the RL model from `C:\Users\Das_Lab_Admin\Desktop\REPOS\...`
  (the file is in the repo, `classes/Control/mlp/toMax/best_model.zip`). Crashes MainWindow on any other PC.
- `classes/gui_functions.py` creates the data folder on `D:\Microrobots\Tracking Data`; this laptop has no D:.
- `requirements.txt` misses `pyqtgraph` and `stable_baselines3`; `PyQt5-Qt5==5.15.17` has no Windows build;
  pip picks CPU-only torch from PyPI unless pinned to `torch==2.14.1+cu126`.

## Things to check in the lab before relying on it
- **Same image path for calibration and tracking.** Calibrations so far came from SpinView TIFFs; the tracker gets
  BGR8 from EasyPySpin with auto white balance on. Shoot the calibration frames with "Save z frame" in the tracker.
- **Moving robots**: offset mode (one-sided calibration, keep robots on one side of focus) is the robust choice.
  Two-sided needs each robot to have been in place during calibration.
- The tracker's recorder writes MP4 (`mp4v`, lossy). For re-running z on recordings, record uncompressed.
- Units: z is in focus-knob units until confirmed (µm?). The tracker's `pixel2um = 3.45 / objective`; our 100 µm
  spheres measure ~152 px across (≈0.66 µm/px), which matches the **5x objective** we actually use (user,
  2026-11-30), no adapter needed. The tracker's Objective box defaults to 10 -> set it to 5, or its µm
  positions/velocities/sizes come out ~2x too small. A stage micrometer would still confirm it.
