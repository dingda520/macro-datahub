@echo off
setlocal EnableExtensions EnableDelayedExpansion

echo ============================================================
echo Python Diagnosis
echo ============================================================
echo USERPROFILE=%USERPROFILE%
echo.

echo [1] Check Anaconda:
if exist "%USERPROFILE%\anaconda3\python.exe" (
    echo FOUND: "%USERPROFILE%\anaconda3\python.exe"
    "%USERPROFILE%\anaconda3\python.exe" --version
) else (
    echo NOT FOUND: "%USERPROFILE%\anaconda3\python.exe"
)

echo.
echo [2] Check Miniconda:
if exist "%USERPROFILE%\miniconda3\python.exe" (
    echo FOUND: "%USERPROFILE%\miniconda3\python.exe"
    "%USERPROFILE%\miniconda3\python.exe" --version
) else (
    echo NOT FOUND: "%USERPROFILE%\miniconda3\python.exe"
)

echo.
echo [3] where python:
where python

echo.
echo [4] where py:
where py

echo.
echo Done.
pause
