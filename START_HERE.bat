@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================
echo Macro DataHub OneClick
echo ============================================================
echo This launcher uses NO pip, NO uvicorn, NO FastAPI.
echo It only needs a working Python executable.
echo.

set "PYEXE="

if exist "%USERPROFILE%\anaconda3\python.exe" (
    set "PYEXE=%USERPROFILE%\anaconda3\python.exe"
)

if not defined PYEXE if exist "%USERPROFILE%\miniconda3\python.exe" (
    set "PYEXE=%USERPROFILE%\miniconda3\python.exe"
)

if not defined PYEXE (
    for /f "delims=" %%P in ('where python 2^>nul') do (
        echo %%P | findstr /I "WindowsApps" >nul
        if errorlevel 1 (
            if not defined PYEXE set "PYEXE=%%P"
        )
    )
)

if not defined PYEXE (
    echo ERROR: Python was not found.
    echo.
    echo Your WindowsApps python.exe is only a Microsoft Store placeholder.
    echo Install Python 3.10/3.11 or install Anaconda.
    echo.
    pause
    exit /b 1
)

echo Using Python:
echo "%PYEXE%"
echo.
"%PYEXE%" --version
echo.
echo Starting Macro DataHub...
echo Browser will open automatically.
echo.

"%PYEXE%" "%~dp0app.py"

echo.
echo Server stopped.
pause
