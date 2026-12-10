@echo off
rem Portable launcher for the Windows package.
rem
rem Everything the game reads is relative to this file: run from this folder so
rem the data, mods, mods.ini and reVC.ini are found wherever it was unpacked.
rem No drive letter and no install path is assumed.
cd /d "%~dp0"

if not exist "reVC.exe" (
	echo reVC.exe is missing from "%~dp0"
	echo Copy this folder over a complete game install, or rebuild the package.
	pause
	exit /b 1
)

echo Starting reVC from "%CD%"...
echo The log is appended to reVC.log in this folder.
"reVC.exe" >> "reVC.log" 2>&1
if errorlevel 1 (
	echo.
	echo reVC exited with an error. See reVC.log in this folder.
	pause
)
