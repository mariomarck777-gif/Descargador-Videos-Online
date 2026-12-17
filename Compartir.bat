@echo off
title Compartir descargador de videos
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
python -c "import flask, yt_dlp, waitress" 2>nul
if errorlevel 1 (
  echo Falta instalar el programa. Ejecuta primero Instalar.bat
  pause
  exit /b 1
)
where cloudflared >nul 2>nul && goto abrir
if exist "C:\Program Files (x86)\cloudflared\cloudflared.exe" goto abrir
if exist "C:\Program Files\cloudflared\cloudflared.exe" goto abrir
echo Se instalara cloudflared, el programa gratuito de Cloudflare que crea el enlace.
winget install -e --id Cloudflare.cloudflared
:abrir
python compartir.py --abrir
pause
