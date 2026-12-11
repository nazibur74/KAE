@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo First run: installing KAE...
  call install_kae.bat
)
call venv\Scripts\activate.bat
python main.py
if errorlevel 1 (
  echo.
  echo KAE closed with an error. Copy the message above if you need help.
  pause
)
