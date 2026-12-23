@echo off
title Rainy Day
cd /d "%~dp0"
"%~dp0app\python\python.exe" "%~dp0app\server.py"
if errorlevel 1 pause
