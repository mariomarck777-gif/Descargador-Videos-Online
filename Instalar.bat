@echo off
title Instalar descargador de videos
cd /d "%~dp0"
where python >nul 2>nul || winget install -e --id Python.Python.3.12
where ffmpeg >nul 2>nul || winget install -e --id Gyan.FFmpeg
where deno >nul 2>nul || winget install -e --id DenoLand.Deno
python -m pip install -U -r requirements.txt
if errorlevel 1 (
  echo.
  echo Si se acaba de instalar Python, cierra esta ventana y ejecuta Instalar.bat otra vez.
) else (
  echo.
  echo Listo. Cierra esta ventana y abre Iniciar.bat
)
pause
