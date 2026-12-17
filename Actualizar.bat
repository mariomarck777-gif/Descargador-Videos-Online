@echo off
title Actualizar descargador de videos
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
python -m pip install -U -r requirements.txt
pause
