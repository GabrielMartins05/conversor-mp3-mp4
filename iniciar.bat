@echo off
title Conversor MP3/MP4
cd /d "%~dp0"
echo Atualizando o yt-dlp (os sites mudam direto)...
python -m pip install --user -q -U yt-dlp
python server.py
pause
