# Lab, 2026-11-30: first z test inside the 2D tracker (laptop + Blackfly)

Goal: calibrate **through the tracker** (same camera path it tracks with), then check z live and with a blind set.

## 0. Before the camera is plugged in (once)
- Download **spinnaker_python 4.4.0.246, Windows x64, Python 3.12 (cp312)** from the Teledyne FLIR Spinnaker
  download page (needs a free Teledyne account). It must match the SDK on this laptop (4.4.0.246).
- Put the zip in Downloads and tell Claude, or install it yourself:
  `Lab/.venv-tracker/Scripts/python -m pip install <path to the spinnaker_python-...-cp312-...whl>`
- Check: `Lab/.venv-tracker/Scripts/python defocus-tracking/integration/run_tracker.py --check` should say
  "PySpin ... found".

## 1. Start the tracker on the laptop
- Plug the Blackfly into a USB 3 (blue) port. **Close SpinView** (only one program can hold the camera).
- From `Lab`: `.venv-tracker/Scripts/python defocus-tracking/integration/run_tracker.py`, press **Start**.
- Microscope as usual (5x, same aperture/lamp); set the tracker's Objective box to 5. Set exposure once; then don't touch exposure, aperture or lamp
  for the rest of the session (recalibrate if you do).

## 2. Calibration frames (45 µm spheres, a field with many spheres, none touching)
Use **Save z frame** for each, name exactly as below. Files go to
`Documents/Microrobots/Tracking Data/z_calibration/2026-11-30/`.
1. Focus on the spheres -> `zero`
2. Knob to +10, +20, +50, +75, +150 -> `z_plus_10`, `z_plus_20`, `z_plus_50`, `z_plus_75`, `z_plus_150`
3. Back to 0, then -10, -20, -50, -150 -> `z_minus_10`, `z_minus_20`, `z_minus_50`, `z_minus_150`
4. Back to 0. **Don't move the slide/stage XY** (two-sided z needs the spheres where they were).
Tell Claude -> it runs the calibration on this laptop (~8 min for both sides).

## 3. While it calibrates: blind set, same field
Save z frame at 8-12 knob positions of your choice (mix of + / -, near and far, e.g. within ±190), names
`test1`, `test2`, ... Write the true values down yourself.

## 4. Live z
- **Load z calib** -> pick `defocus-tracking/models/calib/1130_plus` -> Yes for two-sided.
- Click 3-6 spheres (robot mode). The Blur box now shows z. **Save Data** to record; move the knob to a few known
  positions, wait ~2 s at each, note the knob value. Stop Save Data (Excel has a "Z (focus units)" column).
- If time: moving robots in offset mode (Load z calib -> "No" = plus side only; keep them above focus).

## 5. Also find out (for when others use it on the lab PC)
On the lab PC, in the Python the tracker runs with:
`python --version`, `python -c "import torch; print(torch.__version__, torch.cuda.is_available())"`, `nvidia-smi`
(photo of the output is fine). And: focus knob units (µm?), and whether there's a camera adapter (0.5x?) or a stage
micrometer to check the tracker's µm/pixel.
