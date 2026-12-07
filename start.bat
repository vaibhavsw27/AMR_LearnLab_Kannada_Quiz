@echo off
rem Starts AMR LearnLab with the on-device Kannada speech model and opens it in the browser.
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python server.py %*
) else (
  echo The speech model is not set up yet ^(run setup.bat once^). Starting with browser speech only...
  python server.py %*
)
pause
