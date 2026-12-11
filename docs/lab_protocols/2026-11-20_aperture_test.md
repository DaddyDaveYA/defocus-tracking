# Aperture test + blind test (45 µm spheres)

Goal: does calibrate-at-zeroing work at every condenser aperture, and how much does changing the
aperture *after* calibrating hurt? The test frames double as a new-day blind test.

## Before you start
- 45 µm spheres, one field with many single spheres (like sweep 2). **Same field for everything.** Cover the dish.
- SpinView: Mono8, exposure/gain auto **off**, gamma **off**. Save TIFF.
- Write down: date, lamp setting, field diaphragm, condenser height, sphere material, knob units.
- Focus knob: always approach a position **turning upward** (from more minus to more plus). If you overshoot,
  go back below it and come up again.

## For each aperture: narrow, middle, wide (write down the condenser aperture number)
1. Set the aperture. Don't touch the focus knob otherwise.
2. Set exposure so the background is ~150-170 on the histogram, nothing at 255. Write it down.
3. **Calibration frames** into `ap_<narrow|middle|wide>/calib/`, shot in this order going upward:
   `z_minus_150, z_minus_50, z_minus_20, z_minus_10, zero, z_plus_5, z_plus_10, z_plus_20, z_plus_50, z_plus_75, z_plus_150`
   (11 frames; zero = the same zero as before, don't re-focus between apertures)
4. **Test frames** into `ap_<...>/test/`: go back below -150, then come up through **6 z values you choose**
   (both sides, include one within 15 of focus and one beyond 100). Name them `test1..test6` in a
   **shuffled** order so the order doesn't give away z. Keep the true z values in a note; send after I report.

## Extra: brightness check (middle aperture only)
5. Lower the lamp (exposure unchanged), shoot 4 more test frames into `ap_middle_dim/test/`, note true z.
   Then put the lamp back.

## Last
6. A `zero_end.tiff` in the last folder (shows whether anything drifted).

About 3 x 17 + 4 + 1 = 56 frames. Zip the whole folder and send it.

## What I'll do with it
- Calibrate at each aperture (both sides), score its own test frames -> accuracy per aperture.
- Score every aperture's test frames with every other aperture's calibration -> which changes force a recalibration.
- Blur rate vs aperture; dim-lamp frames with the middle calibration -> brightness check on real frames.
