@echo off
title Instalar descargador de videos
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
rem Windows trae un "python" falso que solo abre la tienda: se comprueba que funcione.
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul || winget install -e --id Python.Python.3.12
where ffmpeg >nul 2>nul || winget install -e --id Gyan.FFmpeg
where deno >nul 2>nul || winget install -e --id DenoLand.Deno
python -m pip install -U -r requirements.txt
if errorlevel 1 (
  echo.
  echo No se pudo terminar. Cierra esta ventana y ejecuta Instalar.bat otra vez.
) else (
  echo.
  echo Listo. Cierra esta ventana y abre Iniciar.bat
)
pause
