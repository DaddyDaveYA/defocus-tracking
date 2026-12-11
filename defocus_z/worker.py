"""Background z worker for a live 2D tracker (no Qt dependency, so it can be tested on its own).

The tracker's frame loop must not wait ~0.1-0.3 s per frame for z. So the tracker hands the worker its newest
frame and robot positions (non-blocking; an unprocessed older frame is simply replaced), the worker computes z
in its own thread, and the tracker reads the latest z per robot id whenever it likes.

    from defocus_z import ZEstimator, ZWorker

    worker = ZWorker(ZEstimator("models/calib/45um_plus", tta=False))
    worker.start()
    ...  # in the tracker loop, every frame:
    worker.submit(frame, {robot_id: (x, y), ...}, frame_num)       # returns immediately
    z = worker.latest(robot_id)          # dict(z, z_abs, note, frame, age_s) or None
    ...
    worker.stop()

Results keep the frame number they were computed on, so the tracker can log "z measured on frame N".
"""
import threading
import time


class ZWorker:
    def __init__(self, estimator, smooth=3):
        self.est = estimator
        self.smooth = smooth
        self._lock = threading.Lock()
        self._pending = None            # (frame, ids, positions, frame_num), newest only
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._results = {}              # robot id -> latest result dict
        self._history = {}              # robot id -> last `smooth` z values (median-smoothed)
        self._thread = None
        self.stats = dict(processed=0, dropped=0, last_seconds=0.0)

    def start(self):
        self._thread = threading.Thread(target=self._run, name="ZWorker", daemon=True)
        self._thread.start()
        return self

    def stop(self, timeout=5.0):
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout)

    def submit(self, frame, positions, frame_num=None):
        """frame: raw camera frame (BGR or gray). positions: {robot_id: (x, y)} in frame pixels.
        Never blocks; replaces a frame the worker has not started on yet."""
        ids = list(positions)
        with self._lock:
            if self._pending is not None:
                self.stats["dropped"] += 1
            self._pending = (frame.copy(), ids, [positions[i] for i in ids], frame_num)
        self._wake.set()

    def latest(self, robot_id):
        with self._lock:
            r = self._results.get(robot_id)
            if r is None:
                return None
            return dict(r, age_s=round(time.time() - r["t"], 3))

    def forget(self, robot_id):
        """Call when the tracker drops a robot."""
        with self._lock:
            self._results.pop(robot_id, None)
            self._history.pop(robot_id, None)
            getattr(self.est, "_cal_of_id", {}).pop(robot_id, None)

    def forget_all(self):
        with self._lock:
            self._pending = None
            self._results.clear()
            self._history.clear()
            getattr(self.est, "_cal_of_id", {}).clear()

    def _run(self):
        while not self._stop.is_set():
            self._wake.wait(0.5)
            self._wake.clear()
            with self._lock:
                job, self._pending = self._pending, None
            if job is None:
                continue
            frame, ids, positions, frame_num = job
            t0 = time.perf_counter()
            try:
                rows = self.est.estimate_at(frame, positions, ids=ids)
            except Exception as e:          # keep the worker alive; report on every robot
                rows = [dict(z=float("nan"), z_abs=float("nan"), note=f"error: {e!r}")] * len(ids)
            now = time.time()
            with self._lock:
                for rid, r in zip(ids, rows):
                    if r is None:
                        continue
                    h = self._history.setdefault(rid, [])
                    h.append(r["z"])
                    del h[:-self.smooth]
                    self._results[rid] = dict(r, z_smooth=float(sorted(h)[len(h) // 2]), frame=frame_num, t=now)
                self.stats["processed"] += 1
                self.stats["last_seconds"] = round(time.perf_counter() - t0, 3)
