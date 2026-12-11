# Integration with the 2D tracker (MicroRoboScope)

**To use z in the tracker, you only need the tracker:** branch `z-tracking` of
[DaddyDaveYA/MicroRoboScope](https://github.com/DaddyDaveYA/MicroRoboScope/tree/z-tracking), a fork of the lab's
[MaxSokolich/MicroRoboScope](https://github.com/MaxSokolich/MicroRoboScope) (based on its commit 49ec9ff; its
`main` is untouched). That branch carries its own copy of `defocus_z`, the launcher (`ztracking/start_tracker.bat`,
`ztracking/run_tracker.py`), the Windows requirements and the docs (`ztracking/docs/SETUP.md`, `USER_GUIDE.md`).
Start at its [ztracking/README.md](https://github.com/DaddyDaveYA/MicroRoboScope/blob/z-tracking/ztracking/README.md).
Merging into the lab's `main` would be a pull request to the original repo, for its maintainer to decide.

This folder keeps the development record: the tests below and what was measured.

**Keep the two copies of `defocus_z` the same.** A change to `defocus_z/` here should be copied to
`ztracking/defocus_z/` on the tracker branch (and the other way round); check with
`diff -r -x __pycache__ defocus_z ../external/MRSF/ztracking/defocus_z`.

## Setup on this laptop (Windows, RTX 3050 Ti)
The tracker checkout is `../external/MRSF` (branch `z-tracking`) with its own environment, `Lab/.venv-tracker`
(Python 3.12, packages from `ztracking/requirements.txt`, spinnaker_python 4.4.0.246). Start it with
`Lab/Start tracker.bat` (desktop shortcut "Start tracker"), which runs `external/MRSF/ztracking/run_tracker.py`.
The tracker imports its bundled `defocus_z`; this repo is no longer `pip install`ed into it (removed 2026-12-11).

## What changed in the tracker (all additive; the branch's ztracking/README.md has the current list)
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

The z code itself is `defocus_z` (`ZEstimator.estimate_at` + `ZWorker` in `defocus_z/worker.py`). Until 2026-12-11 it was installed into
the tracker's Python with `pip install -e`; since then the branch ships a copy in `ztracking/defocus_z/`.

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
