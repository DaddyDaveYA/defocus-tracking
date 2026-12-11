"""End-to-end test of z inside the real 2D tracker GUI (MicroRoboScopeFinal, branch z-tracking), headless.

Builds a lossless image-sequence "video" from still frames at known z (each frame repeated --repeat times), opens the tracker's
MainWindow offscreen, plays the video, clicks robots onto spheres (real mouse events through the tracker's own
click handler), loads the z calibration through the "Load z calib" handler (file dialogs answered
automatically), records Excel data with the tracker's "Save Data", and scores the Excel Z column against the
true z of each frame.

Run with the tracker's Python, from anywhere:
    ../.venv-tracker/Scripts/python integration/test_tracker_z.py --tracker ../external/MRSF \\
        --frames "data/raw/sweeps_45um_2/blind_test/test folder" --calib models/calib/45um2_plus \\
        --truth 45,-95,130,60,100,-35,5,15,-15,-140,-190,170
"""
import argparse
import os
import re
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]


def natural(p):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.name)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracker", required=True, help="MicroRoboScopeFinal checkout")
    ap.add_argument("--frames", required=True, help="folder of still frames, played in natural order")
    ap.add_argument("--truth", required=True, help="comma-separated true z of the frames, same order")
    ap.add_argument("--calib", required=True, help="calibration folder (a *_plus folder offers two-sided)")
    ap.add_argument("--one-sided", action="store_true", help="answer No to the two-sided question")
    ap.add_argument("--repeat", type=int, default=30, help="video frames per still frame")
    ap.add_argument("--robots", type=int, default=6)
    ap.add_argument("--crop-um", type=int, default=70, help="tracker robot crop length box (um)")
    ap.add_argument("--no-z", action="store_true", help="baseline: don't load a z calibration")
    ap.add_argument("--work", default=None, help="folder for the video and Excel (default: temp)")
    args = ap.parse_args()
    args.tracker = str(Path(args.tracker).resolve())

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import cv2
    work = Path(args.work or tempfile.mkdtemp(prefix="tracker_z_"))
    work.mkdir(parents=True, exist_ok=True)
    truth = [float(t) for t in args.truth.split(",")]
    files = sorted([p for p in Path(args.frames).iterdir() if p.suffix.lower() in (".tif", ".tiff", ".png")], key=natural)
    assert len(files) == len(truth), f"{len(files)} frames but {len(truth)} truth values"

    # ---- lossless "video": an image sequence of hard links to the stills (each repeated --repeat times), like a
    # camera watching a still scene for a while at each z. (A real video file is no good here: the tracker seeks
    # before every frame, and seeking in a lossless FFV1 video costs 1-4 s per frame.)
    seq = work / "seq"
    seq.mkdir(exist_ok=True)
    frames = [cv2.imread(str(f), cv2.IMREAD_COLOR) for f in files]
    h, w = frames[0].shape[:2]
    n = 0
    for f in files:
        for _ in range(args.repeat):
            dst = seq / f"f_{n:04d}{f.suffix}"
            if not dst.exists():
                os.link(f, dst)
            n += 1
    total = n
    video = seq / f"f_%04d{files[0].suffix}"
    print(f"image sequence {video} ({total} frames)")

    # ---- robots: spheres found in the first frame, well inside the image, spread out
    sys.path.insert(0, str(REPO))
    from defocus_z import ZEstimator
    calib = str((REPO / args.calib).resolve()) if not os.path.isabs(args.calib) else args.calib
    probe = ZEstimator(calib, tta=False)
    sph = [s for s in probe.estimate_frame(frames[0])
           if 250 < s["cx"] < w - 250 and 250 < s["cy"] < h - 250]
    picked = []
    for s in sph:
        if all(np.hypot(s["cx"] - p[0], s["cy"] - p[1]) > 300 for p in picked):
            picked.append((s["cx"], s["cy"]))
        if len(picked) == args.robots:
            break
    del probe
    print(f"robots at {[(round(x), round(y)) for x, y in picked]}")

    # ---- the tracker GUI
    sys.path.insert(0, str(Path(args.tracker).resolve()))
    os.chdir(args.tracker)
    from PyQt5 import QtCore, QtGui, QtWidgets
    # two lab-PC-only paths in the tracker (not z related), redirected for this test only:
    # the controller's RL model (absolute path on the lab PC; the file is in the repo) and the D: data folder
    import stable_baselines3
    lab = r"C:\Users\Das_Lab_Admin\Desktop\REPOS\MicroRoboScopeFinal"
    real_load = stable_baselines3.PPO.load
    stable_baselines3.PPO.load = staticmethod(
        lambda path, *a, **k: real_load(str(path).replace(lab, str(Path(args.tracker).resolve())), *a, **k))
    from classes import gui_functions as gf
    gf.expanduser = lambda p: str(work) if p == "D:" else os.path.expanduser(p)
    app = QtWidgets.QApplication(sys.argv)
    real_setfile = gf.MainWindow.setFile
    gf.MainWindow.setFile = lambda self: None          # don't open a camera / webcam at startup
    win = gf.MainWindow()
    gf.MainWindow.setFile = real_setfile
    win.new_dir_path = str(work)
    win.show()

    # automatic answers for the dialogs in load_z_calibration
    QtWidgets.QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: calib)
    yes, no = QtWidgets.QMessageBox.Yes, QtWidgets.QMessageBox.No
    QtWidgets.QMessageBox.question = staticmethod(lambda *a, **k: no if args.one_sided else yes)

    state = dict(phase="start", t0=None, rec_t=None, seen=0)
    log = []

    def click(x, y):
        pos = QtCore.QPointF(x * win.display_width / win.video_width, y * win.display_height / win.video_height)
        ev = QtGui.QMouseEvent(QtCore.QEvent.MouseButtonPress, pos, QtCore.Qt.LeftButton, QtCore.Qt.LeftButton,
                               QtCore.Qt.NoModifier)
        win.eventFilter(win.ui.VideoFeedLabel, ev)

    def tick():
        t = win.tracker
        if state["phase"] == "start":
            win.videopath = str(video)
            win.ui.videoNameLineEdit.setText("z_test")
            win.ui.startbutton.setChecked(True)
            win.start()
            state.update(phase="robots", t0=time.time())
        elif state["phase"] == "robots" and time.time() - state["t0"] > 1.0:
            win.ui.robotmask_radio.setChecked(True)
            win.ui.robotcroplengthbox.setValue(args.crop_um)
            if not args.no_z:
                win.load_z_calibration()
            for x, y in picked:
                click(x, y)
            state["phase"] = "settle"
        elif state["phase"] == "settle" and len(win.robots) == len(picked):
            win.ui.savedatabutton.setChecked(True)
            win.savedata()                                   # also restarts the video at frame 1
            state.update(phase="record", rec_t=time.perf_counter(), gui0=win.frame_number)
        elif state["phase"] == "record":
            state["seen"] = max(state["seen"], t.framenum)   # framenum wraps to 0 at the end of the video
            if state["seen"] >= total - 2 or time.perf_counter() - state["rec_t"] > 900:
                win.ui.savedatabutton.setChecked(False)
                win.savedata()
                state.update(phase="done", dur=time.perf_counter() - state["rec_t"], frames=win.frame_number - state["gui0"])
                log.append(dict(win.z_worker.stats) if win.z_worker else {})
                win.ui.startbutton.setChecked(False)
                win.start()
                if win.z_worker:
                    win.z_worker.stop()
                app.quit()

    import threading

    def monitor():                      # plain thread: still reports if the Qt event loop is starved
        last = (0, 0, time.perf_counter())
        while state["phase"] != "done":
            time.sleep(5)
            t = win.tracker
            if t is None:
                continue
            now = (t.framenum, win.frame_number, time.perf_counter())
            dt = now[2] - last[2]
            zs = win.z_worker.stats if win.z_worker else {}
            print(f"  [{state['phase']}] tracker frame {now[0]} ({(now[0] - last[0]) / dt:.1f}/s), GUI handled "
                  f"{(now[1] - last[1]) / dt:.1f}/s, z {zs}", flush=True)
            last = now
    threading.Thread(target=monitor, daemon=True).start()
    timer = QtCore.QTimer()
    timer.timeout.connect(tick)
    timer.start(50)
    QtCore.QTimer.singleShot(1_200_000, app.quit)
    app.exec_()
    print("tracker log:", win.ui.plainTextEdit.toPlainText().replace("\n", " | ")[-600:])
    if state["phase"] != "done":
        print("FAILED: stopped in phase", state["phase"])
        sys.exit(1)

    # ---- score the Excel the tracker wrote
    import pandas as pd
    xlsx = work / "z_test.xlsx"
    sheets = {k: v for k, v in pd.read_excel(xlsx, sheet_name=None).items() if k.startswith("Robot")}
    fps = state["frames"] / state["dur"]
    print(f"\n{xlsx}: {len(sheets)} robot sheets; tracker ran {state['frames']} frames in {state['dur']:.1f} s "
          f"({fps:.1f} fps); z worker {log[0]}")
    if args.no_z:
        return
    rows = []
    for name, df in sheets.items():
        df = df.dropna(subset=["Z (focus units)"])
        df = df[df["Z Frame"].notna()]
        df["block"] = (df["Z Frame"] // args.repeat).astype(int)
        for b, g in df.groupby("block"):
            zf = sorted(g["Z Frame"].unique())
            g = g[g["Z Frame"].isin(zf[2:])]                 # first 2 updates of a block may mix in the last z
            if len(g) and b < len(truth):
                rows.append(dict(robot=name, block=b, true=truth[b], z=float(g["Z (focus units)"].median()),
                                 updates=len(zf)))
    r = pd.DataFrame(rows)
    r["err"] = r.z - r.true
    per_frame = r.groupby("block").agg(true=("true", "first"), z=("z", "median"), robots=("z", "size"),
                                       updates=("updates", "median"))
    per_frame["err"] = per_frame.z - per_frame.true
    print(per_frame.round(1).to_string())
    side = (np.sign(r.z) == np.sign(r.true)) | (r.true.abs() < 10)
    print(f"\nper robot: MAE {r.err.abs().mean():.1f}, |z| MAE {(r.z.abs() - r.true.abs()).abs().mean():.1f}, "
          f"side right {side.mean() * 100:.0f}% ({len(r)} robot-frames)")
    print(f"per frame (median of robots): MAE {per_frame.err.abs().mean():.1f}, median {per_frame.err.abs().median():.1f}")
    print(f"z updates per still frame (median): {per_frame.updates.median():.0f} in {args.repeat / fps:.1f} s")
    r.to_csv(work / "z_test_scored.csv", index=False)


if __name__ == "__main__":
    main()
