@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting NeuroRadio 24/7...
python app.py
pause
