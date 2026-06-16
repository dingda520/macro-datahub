@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "PYEXE=%USERPROFILE%\anaconda3\python.exe"

echo ============================================================
echo Macro DataHub OneClick - Anaconda launcher
echo ============================================================
echo Expected Python:
echo "%PYEXE%"
echo.

if not exist "%PYEXE%" (
    echo ERROR: Anaconda Python not found at:
    echo "%PYEXE%"
    echo.
    echo Use START_HERE.bat instead, or install Anaconda.
    pause
    exit /b 1
)

"%PYEXE%" --version
echo.
echo Starting Macro DataHub...
"%PYEXE%" "%~dp0app.py"

echo.
echo Server stopped.
pause
