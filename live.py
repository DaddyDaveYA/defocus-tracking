"""Live z tracking without the 2D tracker: z for every sphere in every new frame, identities kept across frames.

Needs a session calibration from calibrate.py (the focus and optics stay as they were during calibration).

    # SpinView records an image sequence (TIFF, uncompressed) into a folder; follow it as frames arrive:
    .venv/Scripts/python live.py --watch D:/spinview_out --calib models/calib/45um_plus --show --out z_live.csv

    # recorded video (uncompressed AVI) or an existing folder of frames, e.g. to test or re-run:
    .venv/Scripts/python live.py --video run1.avi --calib models/calib/45um_plus --every 5
    .venv/Scripts/python live.py --replay frames_folder --calib ..._plus --calib-minus ..._minus

Per frame: flat-field, find spheres, crop, |z| model + calibration map, side, then link each sphere to the
nearest track from the previous frame (within --max-jump px) and smooth z over the last --smooth readings.
~0.45 s per frame for 21 spheres on the laptop GPU. Offset mode (one calibration, spheres kept on one side of
focus) is the robust choice for moving spheres; two-sided needs spheres that were there at calibration
(a track keeps the calibration sphere it started on).
"""
import argparse
import glob
import os
import sys
import time

import cv2

from defocus_z import SIDES, ZEstimator
from defocus_z.imaging import FRAME_EXTS, prepare_frame, sphere_crops, to_gray8
from defocus_z.tracking import Tracker


def frames_from_folder(folder, follow, poll=0.2, settle=0.15):
    """Yield (name, raw) for frames in name order; with follow=True keep waiting for new ones."""
    done = set()
    while True:
        files = sorted(f for f in glob.glob(os.path.join(folder, "*")) if f.lower().endswith(FRAME_EXTS)
                       and f not in done)
        for f in files:
            if follow:          # wait until the writer has finished the file
                size = -1
                while size != os.path.getsize(f):
                    size = os.path.getsize(f)
                    time.sleep(settle)
            raw = cv2.imread(f, cv2.IMREAD_UNCHANGED)
            done.add(f)
            if raw is not None:
                yield os.path.basename(f), raw
        if not follow:
            return
        time.sleep(poll)


def frames_from_video(path, every):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        sys.exit(f"cannot open video {path}")
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            return
        if i % every == 0:
            yield f"frame{i:06d}", frame
        i += 1


def show(gray8, spheres, ids, zs, fps_text):
    img = cv2.cvtColor(gray8, cv2.COLOR_GRAY2BGR)
    for s, k, z in zip(spheres, ids, zs):
        c = (int(s["cx"]), int(s["cy"]))
        cv2.circle(img, c, 45, (0, 200, 255), 2)
        cv2.putText(img, f"#{k} {z:+.0f}", (c[0] - 50, c[1] - 55), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 200, 255), 2)
    cv2.putText(img, fps_text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 0), 3)
    cv2.imshow("z tracking (q to quit)", cv2.resize(img, None, fx=0.45, fy=0.45))
    return (cv2.waitKey(1) & 0xFF) != ord("q")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--watch", help="folder SpinView is writing frames into; follow new frames")
    src.add_argument("--replay", help="folder of existing frames, processed in name order")
    src.add_argument("--video", help="video file (uncompressed AVI recommended)")
    ap.add_argument("--calib", required=True, help="models/calib/<name> from calibrate.py")
    ap.add_argument("--calib-minus", help="minus-side calibration: decide the side per sphere (two-sided)")
    ap.add_argument("--side", choices=list(SIDES), help="override the calibration's side (offset mode)")
    ap.add_argument("--every", type=int, default=1, help="video: use every Nth frame")
    ap.add_argument("--max-jump", type=float, default=None, help="px a sphere may move between frames (default 1 diameter)")
    ap.add_argument("--smooth", type=int, default=3, help="median of the last N readings per sphere")
    ap.add_argument("--accurate", action="store_true", help="8-flip test-time averaging (slower, slightly steadier)")
    ap.add_argument("--out", help="CSV, one row per sphere per frame (written as it goes)")
    ap.add_argument("--show", action="store_true", help="window with the annotated frame")
    args = ap.parse_args()

    est = ZEstimator(args.calib, args.calib_minus, side=args.side, tta=args.accurate)
    tracker = Tracker(args.max_jump or est.diameter_px, args.smooth)
    print(f"calibration {est.meta['name']}: {est.meta['diameter_um']:g} µm, {est.mode}; device {est.device}")
    if args.watch:
        source = frames_from_folder(args.watch, follow=True)
        print(f"watching {args.watch} for new frames (Ctrl+C to stop)")
    elif args.replay:
        source = frames_from_folder(args.replay, follow=False)
    else:
        source = frames_from_video(args.video, args.every)

    out_f = None
    if args.out:
        new = not os.path.exists(args.out)
        out_f = open(args.out, "a", encoding="utf-8")
        if new:
            out_f.write("time,frame,track,cx,cy,z,z_smooth,z_abs_raw,side_conf,note\n")
    t_start = time.time()
    try:
        for name, raw in source:
            t0 = time.perf_counter()
            gray8 = to_gray8(raw)
            F = prepare_frame(gray8)
            t1 = time.perf_counter()
            spheres, crops = sphere_crops(F, est.min_area, dedupe_px=50 * est.s)
            t2 = time.perf_counter()
            ids = tracker.assign(spheres, est.match_calibration)
            preds = est.predict_crops(crops, [tracker.tracks[k]["cal"] for k in ids])
            t3 = time.perf_counter()
            zs = [tracker.add_z(k, p["z"]) for k, p in zip(ids, preds)]
            dt = t3 - t0
            line = "  ".join(f"#{k}:{z:+.0f}" for k, z in sorted(zip(ids, zs))[:12])
            more = f" (+{len(ids) - 12} more)" if len(ids) > 12 else ""
            print(f"{name}  {len(ids)} spheres  {dt:.2f}s [prep {t1 - t0:.2f} find {t2 - t1:.2f} "
                  f"z {t3 - t2:.2f}]  {line}{more}", flush=True)
            if out_f:
                ts = time.time() - t_start
                for s, k, z, p in zip(spheres, ids, zs, preds):
                    note = "; ".join(x for x in (s["note"], p["note"]) if x).replace(",", ";")
                    out_f.write(f"{ts:.3f},{name},{k},{s['cx']},{s['cy']},{p['z']},{z:.1f},{p['z_abs_raw']},"
                                f"{p['side_conf']},{note}\n")
                out_f.flush()
            if args.show and not show(gray8, spheres, ids, zs, f"{1 / max(dt, 1e-3):.1f} frames/s"):
                break
    except KeyboardInterrupt:
        pass
    finally:
        if out_f:
            out_f.close()
        if args.show:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
