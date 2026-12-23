@echo off
title Rainy Day - downloading the library
cd /d "%~dp0"
echo This needs the internet. You can close this window and run it again later, it carries on where it stopped.
echo.
"%~dp0app\python\python.exe" "%~dp0app\download.py"
pause
