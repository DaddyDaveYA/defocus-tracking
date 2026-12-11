# Lab, 2026-12-11: calibrate z inside the tracker (sphere size box + Calibrate z)

Goal: run the whole z workflow in the tracker with no command line, before setting it up on the school computer.

## 1. Start
- Set exposure in SpinView, then **close SpinView** (the tracker's exposure box does nothing):
  - Exposure Auto **Off**, Gain Auto **Off** (auto would change brightness between frames).
  - Adjust Exposure Time until the empty background is light gray, **~150-180 of 255** (histogram peak about
    60-70% of the way right; 11-30 was ~162). Spheres dark, nothing clipped to white.
  - Background must stay well above 128: the tracker's robot mask takes pixels darker than 128 (Upper Thresh).
  - The exact µs doesn't matter (frames are flat-fielded); **don't change it** after shooting the calibration frames.
- Plug the Blackfly into USB 3. From `Lab`: `.venv-tracker/Scripts/python defocus-tracking/integration/run_tracker.py`
  -> **Start**. Set **Objective** to **5**.
- Let the dish settle (coils off, covered) before shooting.

## 2. Calibration frames (Save z frame, don't move XY)
`zero`, then `z_plus_10`, `z_plus_20`, `z_plus_50`, `z_plus_75`, `z_plus_150`, back to 0, then `z_minus_10`,
`z_minus_20`, `z_minus_50`, `z_minus_75`, `z_minus_150`, back to 0.
Pick a field with several single spheres, not touching (11-30 only had 5 usable ones).

## 3. Calibrate
- Type the sphere diameter into the **sphere size (um)** box (e.g. 45).
- **Calibrate z** -> today's folder is preselected -> OK. Watch the log: "N spheres of ~45 µm", blur radii,
  3 trained models per side, "saved ...". ~2 min on the laptop GPU.
- It loads by itself (two-sided). The Blur box becomes **z**.

## 4. Check
- Click 3-6 spheres (robot mode), move the knob to a few known values, wait ~2 s, compare z to the knob.
- **Save Data** while doing that for scored numbers (Excel "Z (focus units)").
- Try: press Calibrate z with the size box at 0 (should refuse); Load z calib with a wrong size typed (should warn).

## Note anything odd
Log errors, how long calibration took, how many spheres it found, whether z tracks the knob.
