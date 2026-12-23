@echo off
title Get the books for Rainy Day
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0program\get-books.ps1" %*
echo.
pause
