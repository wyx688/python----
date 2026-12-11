@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if not errorlevel 1 (
    python main.py
    if errorlevel 1 pause
    exit /b
)

where py >nul 2>nul
if not errorlevel 1 (
    py -3 main.py
    if errorlevel 1 pause
    exit /b
)

echo Python 3 was not found. Install Python 3.10 or newer, then try again.
echo Make sure Tcl/Tk is included when installing Python.
pause
