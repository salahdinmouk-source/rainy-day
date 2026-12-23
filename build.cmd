@echo off
rem Makes the finished program in dist\Rainy Day. Copy what is in there next to the "library" folder on the drive.
cd /d "%~dp0"
tools\python\python.exe tools\make_icon.py || exit /b 1
tools\python\python.exe -m PyInstaller --noconfirm --log-level ERROR --distpath dist --workpath build tools\rainy-day.spec || exit /b 1
echo Done: dist\Rainy Day
