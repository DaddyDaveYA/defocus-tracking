"""Stand-in for the 2D tracker's frame loop, to test ZWorker without the GUI or the camera.

Replays frames at a fixed camera rate (default 20 fps), "tracks" each robot by its true position plus a few px
of noise, submits every frame to the ZWorker and reads back the latest z, like the tracker would. Reports
whether the frame loop was ever slowed, how many frames got a z, and how stale z is.

    .venv/Scripts/python integration/simulate_tracker.py --frames "data/raw/sweeps_45um_2/blind_test/test folder" \
        --calib models/calib/45um2_plus --calib-minus models/calib/45um2_minus
"""
import argparse
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from defocus_z import ZEstimator, ZWorker  # noqa: E402
from defocus_z.imaging import list_frames, read_frame  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", required=True)
    ap.add_argument("--calib", required=True)
    ap.add_argument("--calib-minus")
    ap.add_argument("--fps", type=float, default=20)
    ap.add_argument("--repeat", type=int, default=8, help="camera frames per file (a still scene for a while)")
    ap.add_argument("--robots", type=int, default=5, help="robots the user selected in the tracker")
    args = ap.parse_args()

    est = ZEstimator(args.calib, args.calib_minus, tta=False)
    frames = [read_frame(f) for f in list_frames([args.frames])]
    # robot positions = the first N spheres of the first frame (the tracker would supply these)
    robots = {k: (r["cx"], r["cy"]) for k, r in enumerate(est.estimate_frame(frames[0])[:args.robots])}
    est.estimate_at(frames[0], list(robots.values()))      # warm-up (CUDA init) before timing
    worker = ZWorker(est).start()
    rng = np.random.default_rng(0)
    loop_times, got, ages = [], 0, []
    period = 1.0 / args.fps
    n = 0
    t_next = time.perf_counter()
    for fr in frames:
        for _ in range(args.repeat):
            t0 = time.perf_counter()
            pos = {k: (x + rng.normal(0, 2), y + rng.normal(0, 2)) for k, (x, y) in robots.items()}
            worker.submit(fr, pos, n)
            res = [worker.latest(k) for k in robots]
            loop_times.append(time.perf_counter() - t0)
            if all(r is not None for r in res):
                got += 1
                ages.append(max(n - r["frame"] for r in res))
            n += 1
            t_next += period
            time.sleep(max(0.0, t_next - time.perf_counter()))
    time.sleep(1.0)
    worker.stop()
    lt = np.array(loop_times) * 1000
    print(f"{n} camera frames at {args.fps:g} fps, {len(robots)} robots, mode {est.mode}")
    print(f"tracker loop cost of submit+read: median {np.median(lt):.2f} ms, max {lt.max():.1f} ms")
    print(f"z computed on {worker.stats['processed']} frames ({worker.stats['dropped']} skipped as stale), "
          f"last {worker.stats['last_seconds']:.2f} s each -> ~{1 / max(worker.stats['last_seconds'], 1e-3):.1f} z updates/s")
    print(f"frames with z for every robot: {got}/{n}; z lag behind the camera: median {np.median(ages):.0f} frames, "
          f"max {max(ages)} ({np.median(ages) * period:.2f} s / {max(ages) * period:.2f} s)")
    print("last z per robot:", {k: worker.latest(k)["z"] for k in robots})


if __name__ == "__main__":
    main()
