@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "PYEXE=%USERPROFILE%\anaconda3\python.exe"
if not exist "%PYEXE%" set "PYEXE=python"

echo Running syntax check...
"%PYEXE%" -m py_compile app.py
if errorlevel 1 (
    echo Syntax check failed.
    pause
    exit /b 1
)

echo Syntax check passed.
pause
