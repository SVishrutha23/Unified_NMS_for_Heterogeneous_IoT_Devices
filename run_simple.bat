@echo off
echo Starting NMS System without Docker...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed. Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Install required packages
echo Installing required packages...
pip install -r requirements_simple.txt

REM Start the NMS simulator
echo Starting NMS Simulator...
python run_without_docker.py

pause

