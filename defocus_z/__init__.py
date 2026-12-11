"""defocus_z: z position of microspheres / microrobots from brightfield defocus, one image at a time.

    from defocus_z import calibrate, ZEstimator

    # once per session, after setting up the microscope (zero.tiff + a few frames at known z in one folder)
    calibrate("calib_frames", diameter_um=45, side="plus", out_dir="models/calib/45um_plus")

    est = ZEstimator("models/calib/45um_plus")                    # offset mode (spheres stay on one side)
    rows = est.estimate_frame(frame)                               # every sphere in a camera frame
    rows = est.estimate_at(frame, [(x, y), ...], ids=[...])        # at positions from a 2D tracker

    worker = ZWorker(ZEstimator(..., tta=False)).start()          # background thread for a live tracker

Modules: imaging (frames -> spheres -> crops), cnn (model), simulate (blur simulation), zmap (output map),
side (above/below focus), calibration, estimator, tracking, worker.
"""
from .calibration import SIDES, calibrate, load_calibration
from .estimator import ZEstimator
from .worker import ZWorker

__all__ = ["calibrate", "load_calibration", "ZEstimator", "ZWorker", "SIDES"]
