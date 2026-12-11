# User guide: z tracking in the 2D tracker

For lab members using the tracker (MicroRoboScopeFinal, `z-tracking` branch) with z. No coding needed.
Setup / install: [../integration/README.md](../integration/README.md).

## Before you start
- **One program per camera.** SpinView and the tracker can't both have the camera open.
- **z is in focus-knob units** and is measured from wherever you call zero, so finding true focus matters.
- Calibrate **every session**, and again if you touch the condenser, aperture, field stop, lamp or exposure.

## 1. Set the exposure (SpinView)
The tracker's Exposure box doesn't change the camera, so set it in SpinView first:
- Exposure Auto **Off**, Gain Auto **Off**.
- Adjust Exposure Time until the empty background is light gray, **about 150-180 of 255** (histogram peak
  ~60-70% of the way right). Spheres dark, nothing clipped to white.
- Keep the background well above 128: the tracker treats pixels darker than 128 as "robot".
- **Close SpinView.**

## 2. Start the tracker
- Laptop: double-click **Start tracker** on the desktop (or `Lab/Start tracker.bat`). Keep the black window open;
  closing it closes the tracker.
- Press **Start**. Set **Objective** to the objective you use (5 on our Axiovert), or the tracker's µm values
  are off.
- Let the dish settle (coils off, covered): drifting or sinking spheres ruin calibration frames.

## 3. Find true focus (zero)
1. Robot mode: click one single sphere, away from others.
2. Turn the focus knob slowly through focus in small steps (~2-5 units) and watch the **Blur** box (a sharpness
   score, smoothed over 1 s). It rises, peaks, falls.
3. The peak is true focus. Check it once or twice, ideally on a second sphere, then **zero the knob readout there**.

Do this before loading a calibration: once z is on, the Blur box shows z instead.

## 4. Shoot the calibration frames
Choose a field with **several single spheres, not touching** (clumps and pairs are skipped; 5+ usable spheres is
good). Then **don't move the stage in XY** until you're done.
Press **Save z frame** at each knob position and type the name exactly:
- at focus: `zero`
- above: `z_plus_10`, `z_plus_20`, `z_plus_50`, `z_plus_75`, `z_plus_150`
- back to 0, below: `z_minus_10`, `z_minus_20`, `z_minus_50`, `z_minus_75`, `z_minus_150`

Frames go to `Documents/Microrobots/Tracking Data/z_calibration/<date>/` (the log shows the path).
Only one side shot (e.g. only plus)? That works too: you get offset mode (step 6).

## 5. Calibrate
1. Type the sphere **diameter in µm** into the **sphere size (um)** box (it starts empty on purpose).
2. Press **Calibrate z**, accept today's folder.
3. Watch the log: number of spheres found, blur per z, 3 models trained per side, "saved". A few minutes with a GPU
   (longer without one); the camera keeps running. Press Calibrate z again to cancel.
4. It loads itself when done: the Blur box becomes **z**, the button above says `z: calib_<size>um_plus`.

The calibration is saved next to the frames as `calib_<size>um_plus` / `calib_<size>um_minus`. To reuse one later
(same day, same optics), press **Load z calib** and pick the `_plus` folder.

## 6. Track
- Click robots as usual. z shows in the z box for the most recent robot and goes into the Excel output
  (**Save Data**) as "Z (focus units)" plus "Z Frame" (the frame it was measured on). Empty cell = no z yet.
- z updates a few times per second (not every frame) and is the median of the last 3 readings.
- **Two-sided** (both sides calibrated): z can be above or below focus, decided per sphere. Only works for spheres
  that were in place during calibration; others are shown as above focus.
- **Offset mode** (one side; Load z calib -> No): every robot is assumed to be on that side of focus. Use this for
  moving robots: focus a bit past them so they never cross focus.
- Turn z off: press the `z: ...` button -> Yes.

## Troubleshooting
| Symptom | Cause / fix |
|---|---|
| "no camera is available" | camera unplugged, or SpinView still open. Close it, restart the tracker. |
| Calibrate z says to type the sphere size | the size box is empty. |
| "no single spheres of that size in the zero frame" | wrong size typed, wrong objective, or only clumps in view. |
| Warning that the calibration was made for another size | the size box doesn't match the loaded calibration. |
| z stuck near 0 close to focus | known dead zone (|z| < ~15). |
| z jumps between + and - | two-sided mode on a sphere that wasn't calibrated or moved: use offset mode. |
| Everything off by a constant | zero wasn't at true focus: redo step 3 and recalibrate. |
| Black window shows an error and "Take a photo" | send the photo to whoever maintains this. |
