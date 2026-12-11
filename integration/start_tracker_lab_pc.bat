@echo off
rem Double-click to start the 2D tracker with z (MicroRoboScopeFinal, branch z-tracking) on the lab PC.
rem Expects the layout from LAB_PC_SETUP.md:  <folder>\venv, <folder>\defocus-tracking, <folder>\external\MRSF
rem (this file is <folder>\defocus-tracking\integration\start_tracker_lab_pc.bat).
rem Close SpinView first (only one program can use the camera). Keep this black window open while tracking:
rem it shows the tracker's messages, and closing it closes the tracker.
rem Setup check without the camera: run this file with --check from a terminal.
cd /d "%~dp0..\.."
set PYTHONIOENCODING=utf-8
"venv\Scripts\python.exe" "defocus-tracking\integration\run_tracker.py" %*
if errorlevel 1 (
    echo.
    echo The tracker stopped with an error ^(see above^). Take a photo of this window for Claude.
    pause
)
