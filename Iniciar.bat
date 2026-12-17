@echo off
title Descargador de videos
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
python -c "import flask, yt_dlp" 2>nul
if errorlevel 1 (
  echo Falta instalar el programa. Ejecuta primero Instalar.bat
  pause
  exit /b 1
)
python app.py --abrir
pause
