"""Calibrate z tracking for one session (any sphere size) from a handful of frames shot while zeroing.

Set up the microscope first (aperture, lamp, exposure), then shoot into one folder, without touching the
optics afterwards:
    zero.tiff                                   focus on the spheres (sharpest)
    z_plus_10, z_plus_20, z_plus_50, z_plus_75, z_plus_150 (.tiff)      plus side
    z_minus_10, z_minus_20, z_minus_50, z_minus_150 (.tiff)             minus side (for --side both)
Then:
    .venv/Scripts/python calibrate.py calib_folder --diameter 45 --side both --name 45um_1120
    .venv/Scripts/python predict.py frames --calib models/calib/45um_1120_plus --calib-minus models/calib/45um_1120_minus

--side plus|minus: offset mode (spheres kept on one side of focus during the experiment).
--side both: one calibration per side (<name>_plus, <name>_minus); the side is then decided per sphere.
Takes ~4 min per side on the laptop GPU. Recalibrate whenever the illumination optics change.
"""
import argparse
import sys

from defocus_z.calibration import DEFAULT_DIR, MAX_TRAIN_SPHERES, calibrate
from defocus_z.cnn import Config


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="folder with zero.tiff and the calibration frames")
    ap.add_argument("--diameter", type=float, required=True, help="sphere diameter in µm")
    ap.add_argument("--side", choices=["plus", "minus", "both"], default="plus")
    ap.add_argument("--name", required=True, help="saved to models/calib/<name>/ (<name>_plus and _minus for both)")
    ap.add_argument("--use-z", default=None, help="only use frames at these |z|, e.g. 0,20,40,80,120")
    ap.add_argument("--z-max", type=float, default=210, help="simulate out to this |z|")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=Config.epochs)
    ap.add_argument("--area-tol", type=float, default=0.35, help="accepted sphere area mismatch (fraction)")
    ap.add_argument("--max-spheres", type=int, default=MAX_TRAIN_SPHERES, help="train the CNN on at most this many spheres")
    args = ap.parse_args()

    use = None if args.use_z is None else [float(v) for v in args.use_z.split(",")]
    sides = ["plus", "minus"] if args.side == "both" else [args.side]
    outs = []
    for side in sides:
        name = f"{args.name}_{side}" if args.side == "both" else args.name
        try:
            calibrate(args.folder, args.diameter, side, DEFAULT_DIR / name, use_z=use, z_max=args.z_max,
                      seeds=args.seeds, epochs=args.epochs, area_tol=args.area_tol,
                      max_train_spheres=args.max_spheres)
        except ValueError as e:
            sys.exit(f"[{side}] {e}")
        outs.append(f"models/calib/{name}")
    use_line = f"--calib {outs[0]}" + (f" --calib-minus {outs[1]}" if len(outs) == 2 else "")
    print(f"\nUse:  predict.py <frames> {use_line}\n      live.py --watch <folder> {use_line}")


if __name__ == "__main__":
    main()
