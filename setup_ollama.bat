@echo off
title KAE - Local AI setup
where ollama >nul 2>nul || (
  echo Ollama is not installed. Opening the download page...
  start https://ollama.com/download/windows
  echo Install it, then run this file again.
  pause & exit /b 1
)
echo Downloading the small AI model (about 1 GB, one time)...
ollama pull qwen2.5:1.5b
echo.
echo Done. If KAE answers slowly, try the even smaller model:  ollama pull llama3.2:1b
echo and set "Ollama model" in KAE Settings.
pause
