@echo off
chcp 65001 >nul
cd /d "%~dp0"
python run_agent.py --loop
if errorlevel 1 pause
