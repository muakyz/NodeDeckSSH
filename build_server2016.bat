@echo off
setlocal
cd /d "%~dp0"
py -3.11 build_server2016.py
if errorlevel 1 (
 echo Build failed. See the error above.
 pause
 exit /b 1
)
echo Setup: installer\NodeDeckSSH-Server2016-Setup.exe
pause
