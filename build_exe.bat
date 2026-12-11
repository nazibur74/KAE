@echo off
rem Builds a standalone KAE.exe (optional, Phase 6). Takes 5-10 minutes.
cd /d "%~dp0"
call venv\Scripts\activate.bat
pip install pyinstaller
pyinstaller --noconfirm --noconsole --name KAE ^
  --collect-all faster_whisper --collect-all ctranslate2 --collect-all av ^
  --collect-all pycaw --collect-all comtypes ^
  --hidden-import pyttsx3.drivers --hidden-import pyttsx3.drivers.sapi5 ^
  main.py
echo.
echo Done. Your app is in dist\KAE\KAE.exe
echo (Speech models are downloaded to your user cache on first run, so keep internet on once.)
pause
