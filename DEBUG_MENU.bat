@echo off
chcp 65001 >nul
cd /d "%~dp0"
python offline_tool.py interactive
pause
