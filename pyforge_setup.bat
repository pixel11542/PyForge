@echo off
setlocal
title PyForge Setup
set "URL=https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.14.11%%2B20261215-x86_64-pc-windows-msvc-install_only.tar.gz"
set "HASH=39653187e85c3a2adb2367e20129da5f8a643625ff2d4b39296d865d9ce088e9"
set "ARCHIVE=%TEMP%\pyforge-python.tar.gz"

if defined PYFORGE_PYTHON goto packages
set "PYFORGE_PYTHON=%PYFORGE_RUNTIME%\python\python.exe"
if exist "%PYFORGE_PYTHON%" goto packages

echo Downloading Python...
"%SystemRoot%\System32\curl.exe" -L --fail -o "%ARCHIVE%" "%URL%"
if errorlevel 1 goto failed
certutil -hashfile "%ARCHIVE%" SHA256 | findstr /i /x "%HASH%" >nul
if errorlevel 1 goto badhash
if not exist "%PYFORGE_RUNTIME%" mkdir "%PYFORGE_RUNTIME%"
echo Extracting Python...
"%SystemRoot%\System32\tar.exe" -xf "%ARCHIVE%" -C "%PYFORGE_RUNTIME%"
if errorlevel 1 goto failed
del "%ARCHIVE%"

:packages
echo Installing Ruff and PyInstaller...
"%PYFORGE_PYTHON%" -m pip install ruff pyinstaller
if errorlevel 1 goto failed
echo.
echo Setup finished.
pause
exit /b 0

:badhash
echo The download failed its security check and was not used.
del "%ARCHIVE%"
:failed
echo.
echo Setup did not finish. See the messages above.
pause
exit /b 1
