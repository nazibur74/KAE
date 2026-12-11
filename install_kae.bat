@echo off
setlocal
cd /d "%~dp0"
title KAE - Install
echo ==============================================
echo   KAE installer  (needs internet ONE time)
echo ==============================================

set PY=
for %%V in (3.13 3.12 3.11 3.10) do (
  if not defined PY (
    py -%%V --version >nul 2>nul && set PY=py -%%V
  )
)
if not defined PY (
  python --version >nul 2>nul && set PY=python
)
if not defined PY (
  echo [ERROR] Python not found. Install Python 3.11 - 3.13 64-bit from python.org
  echo         and tick "Add Python to PATH" during setup. Then run this again.
  pause & exit /b 1
)
echo Using: %PY%
%PY% --version

if not exist venv (
  echo Creating virtual environment...
  %PY% -m venv venv || (echo [ERROR] venv failed & pause & exit /b 1)
)
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || (echo [ERROR] pip install failed - see message above & pause & exit /b 1)

echo.
echo Downloading offline speech models (about 75 MB + 150 MB)...
python -c "from faster_whisper import WhisperModel; WhisperModel('tiny.en',device='cpu',compute_type='int8'); WhisperModel('base.en',device='cpu',compute_type='int8'); print('Speech models ready')"

echo.
echo ==============================================
echo   Install finished.  Next:
echo     1) double-click setup_ollama.bat  (local AI brain)
echo     2) double-click run_kae.bat       (start KAE)
echo ==============================================
pause
