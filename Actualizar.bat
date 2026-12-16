@echo off
title Actualizar descargador de videos
cd /d "%~dp0"
python -m pip install -U -r requirements.txt
pause
