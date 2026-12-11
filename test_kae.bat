@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
set KAE_DRY_RUN=1
python -m unittest discover -s tests -v
pause
