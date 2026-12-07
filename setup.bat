@echo off
rem One-time setup: creates .venv, installs the speech model runtime and downloads the Kannada model (~250 MB).
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || py -m venv .venv
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
if not exist models\whisper-kannada-ct2\model.bin .venv\Scripts\python server.py --download
echo.
echo Setup finished. Double-click start.bat to run AMR LearnLab.
pause
