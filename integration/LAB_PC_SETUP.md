# Setting up the tracker with z on the lab PC

Status: **draft, being worked through on the lab PC (2026-12-11).** Steps not yet confirmed there are marked *(not yet run)*.

The lab PC (Windows 10, account `DasLab`) gets its own Python 3.10 environment and a copy of both repos, all in one
folder, `C:\Users\DasLab\ztracker`. Nothing else on the PC is changed: not the system Python, not SpinView, not any
existing tracker install.

```
C:\Users\DasLab\ztracker\
    venv\                  Python 3.10 environment for the tracker
    defocus-tracking\      this repo (defocus_z, run_tracker.py, the .bat)
    external\MRSF\         MicroRoboScopeFinal, branch z-tracking
```
`run_tracker.py` finds the tracker at `..\..\external\MRSF` from itself. Elsewhere, set the env var `MRSF=<tracker folder>`.

Two things to know about this PC:
- Plain `python` is a Chocolatey Python 2.7 (`C:\ProgramData\chocolatey\bin\python.exe`). **Never type plain `python`
  or `pip`.** Every command below calls the venv's python by its full path.
- Python 3.10 is at `C:\Users\DasLab\AppData\Local\Programs\Python\Python310\python.exe`, reachable as `py -3.10`.
  It has no scipy and no conda.

Every command below works in both cmd and PowerShell. Run them one at a time.

## 1. Environment
```
py -3.10 -m venv C:\Users\DasLab\ztracker\venv
```
```
C:\Users\DasLab\ztracker\venv\Scripts\python.exe -m pip install --upgrade pip
```
torch, with an NVIDIA GPU (`nvidia-smi` lists one):
```
C:\Users\DasLab\ztracker\venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu126
```
or without one (CPU only; Calibrate z is then much slower):
```
C:\Users\DasLab\ztracker\venv\Scripts\python.exe -m pip install torch
```
The tracker's imports plus ours:
```
C:\Users\DasLab\ztracker\venv\Scripts\python.exe -m pip install numpy scipy pandas opencv-python PyQt5 pyqtgraph matplotlib openpyxl pyserial pySerialTransfer pygame scikit-learn joblib imageio gymnasium stable_baselines3 gurobipy EasyPySpin
```
- Don't use the tracker's `requirements.txt` as is: it was frozen on a Mac (`PyQt5-Qt5==5.15.17` has no Windows
  build) and misses `pyqtgraph` and `stable_baselines3`.
- Done on the lab PC 2026-12-11: GPU is an RTX 2060 (8 GB, driver 617.24). Got torch 2.14.1+cu126 (CUDA works),
  numpy 2.2.6, scipy 1.15.3, pandas 2.3.3, opencv-python 5.1.0.95, PyQt5 5.15.11 (Qt 5.15.2), stable_baselines3 2.9.2,
  gymnasium 1.4.0, gurobipy 13.0.3, EasyPySpin 2.0.1, pyqtgraph 0.14.0. git 2.55 is installed.
  Check torch + GPU:
  ```
  C:\Users\DasLab\ztracker\venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"
  ```
- On Python 3.10 pip picks older numpy/scipy/pandas than the laptop has (numpy 2.2, scipy 1.15, pandas 2.3). That's
  fine: they're the versions the tracker's own requirements name.

## 2. Camera library (PySpin) *(not yet run)*
EasyPySpin needs FLIR's PySpin, which isn't on PyPI. Find the Spinnaker SDK version installed on the PC
(SpinView > Help > About), then download the matching **Python** package for **Python 3.10, Windows 64-bit** from
Teledyne FLIR's Spinnaker download page (free account). It's a zip with a `spinnaker_python-<version>-cp310-cp310-win_amd64.whl`
inside: unzip it, then:
```
C:\Users\DasLab\ztracker\venv\Scripts\python.exe -m pip install C:\Users\DasLab\Downloads\<unzipped folder>\spinnaker_python-<version>-cp310-cp310-win_amd64.whl
```
Without PySpin the tracker still opens, but falls back to the webcam (`cv2.VideoCapture(0)`); video files still work.

## 3. Code *(not yet run)*
Until both repos are on GitHub, copy them by USB. On the laptop, from the `Lab` folder (USB stick as `E:`; robocopy
exit codes 0-7 mean success):
```
robocopy defocus-tracking E:\ztracker\defocus-tracking /E /XD .venv data __pycache__ defocus_z.egg-info
```
```
robocopy external\MRSF E:\ztracker\external\MRSF /E /XD __pycache__
```
On the lab PC:
```
robocopy E:\ztracker C:\Users\DasLab\ztracker /E
```
`data\` (raw sweeps, ~770 MB) isn't needed to run the tracker. `models\calib\` comes along, so the existing
calibrations can be loaded with "Load z calib" to test the button before shooting new ones.

Once the repos are on GitHub, `git clone` them into the same layout instead (MRSF on branch `z-tracking`).

Then install our package into the venv (`--no-deps`: the dependencies are already there, and pip must not swap torch):
```
C:\Users\DasLab\ztracker\venv\Scripts\python.exe -m pip install -e C:\Users\DasLab\ztracker\defocus-tracking --no-deps
```

## 4. Setup check *(not yet run)*
No camera needed; no window opens:
```
C:\Users\DasLab\ztracker\venv\Scripts\python.exe C:\Users\DasLab\ztracker\defocus-tracking\integration\run_tracker.py --check
```
It should print: PySpin found (FLIR camera will be used, BGR8), the data folder if there is no D: drive,
"tracker window OK", where `defocus_z` was loaded from, the torch version and the GPU (or "none (CPU)").

## 5. Start it *(not yet run)*
Close SpinView first: only one program can have the camera. Then double-click
`C:\Users\DasLab\ztracker\defocus-tracking\integration\start_tracker_lab_pc.bat`.
For a desktop shortcut: right-click the .bat > Send to > Desktop (create shortcut).

Keep the black window open while tracking: it shows the tracker's messages, closing it closes the tracker, and if
the tracker crashes it stays open with the error.

**Start it with `run_tracker.py` (or the .bat), not `main.py`.** `run_tracker.py`, without editing the tracker:
- imports torch before PyQt5 (the other way round, torch fails to load: `c10.dll`, WinError 1114),
- redirects the RL model path hardcoded to `C:\Users\Das_Lab_Admin\Desktop\REPOS\...` to this checkout
  (MainWindow crashes otherwise on any other account),
- saves data to `Documents\Microrobots\Tracking Data` when there is no D: drive (with D:, `D:\Microrobots` as usual),
- sets the FLIR camera to BGR8 (step 7 of the tracker README, which otherwise means editing EasyPySpin),
- shrinks the window to fit a small or high-DPI screen (override with `QT_SCALE_FACTOR=<x>`).

## In the tracker
- Set exposure in SpinView, then close it: the tracker's exposure box does nothing.
- Objective box: set it to **5** (it defaults to 10; the µm positions/velocities/sizes come out 2x off otherwise).
- z: type the sphere size (µm), shoot calibration frames with **Save z frame**, then **Calibrate z** (see
  [README.md](README.md) for what each button does). Or **Load z calib** for an existing calibration.

## Problems hit on the lab PC and fixes
(none yet)
