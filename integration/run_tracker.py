"""Start the 2D tracker (MicroRoboScopeFinal, branch z-tracking) on a computer other than the lab PC.

Doesn't edit the tracker. At startup it:
  1. points the controller's RL model at this checkout (the tracker loads it from a fixed path on the lab PC),
  2. uses Documents/Microrobots for data when there is no D: drive (the lab PC saves to D:\\Microrobots),
  3. sets the FLIR camera to BGR8 when EasyPySpin opens it (step 7 of the tracker README, which otherwise
     means hand-editing EasyPySpin/videocapture.py).

    cd "Lab"
    .venv-tracker/Scripts/python defocus-tracking/integration/run_tracker.py           # start the tracker
    .venv-tracker/Scripts/python defocus-tracking/integration/run_tracker.py --check   # setup check, no GUI

Tracker location: ../../external/MRSF from this file, or set MRSF=<path>.
"""
import os
import sys
from pathlib import Path

TRACKER = Path(os.environ.get("MRSF", Path(__file__).resolve().parents[2] / "external" / "MRSF")).resolve()
DATA_HOME = Path.home() / "Documents"           # -> Documents/Microrobots/Tracking Data
LAB_PATH = r"C:\Users\Das_Lab_Admin\Desktop\REPOS\MicroRoboScopeFinal"


def patch():
    sys.path.insert(0, str(TRACKER))
    os.chdir(TRACKER)
    notes = []

    import stable_baselines3
    real_load = stable_baselines3.PPO.load
    stable_baselines3.PPO.load = staticmethod(
        lambda path, *a, **k: real_load(str(path).replace(LAB_PATH, str(TRACKER)), *a, **k))

    try:
        import EasyPySpin
        import PySpin
        real_open = EasyPySpin.VideoCapture.open

        def open_bgr8(self, index):
            ok = real_open(self, index)
            if ok:
                try:
                    self.cam.PixelFormat.SetValue(PySpin.PixelFormat_BGR8)
                except Exception as e:      # camera keeps its own format; the tracker then can't threshold
                    print("Could not set the camera to BGR8:", e)
            return ok
        EasyPySpin.VideoCapture.open = open_bgr8
        notes.append(f"PySpin {PySpin.__version__ if hasattr(PySpin, '__version__') else ''} found: FLIR camera "
                     f"will be used (BGR8)")
    except ImportError as e:
        notes.append(f"No PySpin ({e}): the FLIR camera can't be used; the tracker falls back to the webcam, "
                     f"video files still work")

    from classes import gui_functions as gf
    if not os.path.exists("D:\\"):
        gf.expanduser = lambda p: str(DATA_HOME) if p == "D:" else os.path.expanduser(p)
        notes.append(f"No D: drive: data goes to {DATA_HOME / 'Microrobots' / 'Tracking Data'}")
    return gf, notes


DESIGN_W, DESIGN_H = 1815, 1145   # the tracker window's real size incl. frame (docks make it > gui_widgets' 1717x1027)


def scale_to_screen(notes):
    """The tracker's layout is in fixed pixels for a ~1920x1080 screen at 100% Windows scaling. On a high-DPI
    laptop (e.g. 250%) Qt 5 scales the fonts but not the boxes, so text gets clipped. Turn on Qt's high-DPI
    scaling (everything scales together) and shrink it so the window fits the screen. Must run before QApplication.
    Set QT_SCALE_FACTOR yourself to override."""
    from PyQt5 import QtCore, QtWidgets
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(
        QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)       # 250% stays 2.5, not rounded to 3
    if "QT_SCALE_FACTOR" in os.environ or sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes
        rect = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0)   # work area (no taskbar)
        dpi = ctypes.windll.user32.GetDpiForSystem()     # 96 if this process is DPI-unaware: rect is logical then
        w, h = (rect.right - rect.left) * 96 / dpi, (rect.bottom - rect.top) * 96 / dpi
    except Exception:
        return
    f = min(1.0, w / DESIGN_W, h / DESIGN_H)
    if f < 0.99:
        os.environ["QT_SCALE_FACTOR"] = f"{f:.3f}"
        notes.append(f"Screen {w:.0f}x{h:.0f} (at 100%) is smaller than the tracker layout: scaled to {f:.2f}")


def main():
    check = "--check" in sys.argv
    if check:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    gf, notes = patch()
    scale_to_screen(notes)
    from PyQt5 import QtWidgets
    app = QtWidgets.QApplication([a for a in sys.argv if a != "--check"])
    if check:
        import torch
        import defocus_z
        gf.MainWindow.setFile = lambda self: None      # don't open a camera for a setup check
        w = gf.MainWindow()
        notes.append(f"tracker window OK, branch files from {TRACKER}")
        notes.append(f"defocus_z from {Path(defocus_z.__file__).parent}; torch {torch.__version__}, "
                     f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none (CPU)'}")
        print("\n".join(notes))
        w.close()
        return
    print("\n".join(notes))
    w = gf.MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
