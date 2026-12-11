"""z for every sphere in saved frames, using a session calibration from calibrate.py.

    .venv/Scripts/python predict.py frames_folder --calib models/calib/45um_plus --out z.csv
    .venv/Scripts/python predict.py frames_folder --calib models/calib/45um_1120_plus \
        --calib-minus models/calib/45um_1120_minus --annotate annotated/

One calibration: offset mode, z = (calibrated side) x distance from focus. Both calibrations: the side is
decided per sphere from its own calibration frames (spheres must still be where they were).
z is relative to the calibration's zero, in focus-knob units. Frames: TIFF/PNG files or folders.
Per sphere: z, z_abs (distance), z_abs_raw (model output before the calibration map), z_abs_sd (spread over
the model ensemble), side_conf (two-sided), note.
"""
import argparse
import sys
from pathlib import Path

import cv2
import pandas as pd

from defocus_z import SIDES, ZEstimator
from defocus_z.estimator import NEAR_FOCUS
from defocus_z.imaging import list_frames, read_frame, zof


def annotate(frame_path, rows, out_dir):
    img = cv2.cvtColor(read_frame(frame_path), cv2.COLOR_GRAY2BGR)
    for r in rows:
        c = (int(r["cx"]), int(r["cy"]))
        cv2.circle(img, c, 90, (0, 200, 255), 3)
        cv2.putText(img, f"#{r['sphere']} z={r['z']:+.0f}", (c[0] - 120, c[1] - 105),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 200, 255), 3)
    out_dir.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_dir / (Path(frame_path).stem + "_pred.jpg")), cv2.resize(img, None, fx=0.5, fy=0.5))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="TIFF/PNG frames or folders of them")
    ap.add_argument("--calib", required=True, help="calibration folder from calibrate.py (models/calib/<name>)")
    ap.add_argument("--calib-minus", help="minus-side calibration of the same frames: decide the side per sphere")
    ap.add_argument("--side", choices=list(SIDES), help="override the calibration's side (offset mode)")
    ap.add_argument("--near", type=float, default=NEAR_FOCUS, help="note spheres with |z| below this")
    ap.add_argument("--out", help="write results to this CSV")
    ap.add_argument("--annotate", help="folder for annotated copies of the frames")
    args = ap.parse_args()

    est = ZEstimator(args.calib, args.calib_minus, side=args.side)
    if est.two_sided:
        print(f"side decision: {len(est.cal_crops)} calibration spheres with frames at z = {est.cal_z}")
    rows = []
    for f in list_frames(args.inputs):
        frame = read_frame(f)
        if frame is None:
            print(f"skip {f}: unreadable")
            continue
        found = est.estimate_frame(frame, near=args.near)
        if not found:
            print(f"{Path(f).name}: no spheres found")
        for r in found:
            rows.append(dict(file=Path(f).name, path=str(f), z_stage=zof(f), **r))
    if not rows:
        sys.exit("nothing to predict")
    df = pd.DataFrame(rows)

    pd.set_option("display.width", 200)
    cols = ["file", "sphere", "cx", "cy", "z_stage", "z", "z_abs_raw", "z_abs_sd"]
    cols += ["side_conf"] if est.two_sided else []
    print(df[cols + ["note"]].to_string(index=False))
    m = est.meta
    print(f"\nCalibration {m['name']} ({m['diameter_um']:g} µm, {m['n_spheres']} spheres, {m['created']}): "
          f"{est.mode}; z relative to that session's zero.")
    multi = df.groupby("path").filter(lambda g: len(g) > 1)
    if len(multi):
        print("\nPer-frame median:")
        print(multi.groupby("file", sort=False).agg(spheres=("z", "size"), z=("z", "median"),
                                                    z_spread=("z", "std")).round(1).to_string())
    if args.out:
        df.to_csv(args.out, index=False)
        print(f"wrote {args.out}")
    if args.annotate:
        for path, g in df.groupby("path"):      # by full path: sweeps reuse file names
            annotate(path, g.to_dict("records"), Path(args.annotate) / Path(path).parent.name)
        print(f"annotated frames in {args.annotate}/")


if __name__ == "__main__":
    main()
