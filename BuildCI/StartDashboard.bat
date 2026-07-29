@echo off
title Proto_NAVI Build Dashboard - close this window to stop the server

cd /d "%~dp0BuildAutomation\dashboard"

rem === Detect Python (py launcher first, else python) ===
set "PYCMD=py"
where py >nul 2>&1 || set "PYCMD=python"

rem === Check deps, install on first run ===
%PYCMD% -c "import flask, googleapiclient" >nul 2>&1
if errorlevel 1 (
    echo [*] First run: installing Python packages, please wait...
    %PYCMD% -m pip install -q -r "%~dp0BuildAutomation\requirements.txt"
)

rem === Open browser once the server port is ready (background) ===
start "" /b powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){try{$c=New-Object Net.Sockets.TcpClient;$c.Connect('localhost',5000);$c.Close();Start-Process 'http://localhost:5000';break}catch{Start-Sleep -Milliseconds 500}}"

echo ============================================
echo   Proto_NAVI Build Dashboard
echo   http://localhost:5000
echo.
echo   * Browser opens automatically when ready.
echo   * Close this window to stop the server.
echo ============================================
echo.

rem === Run server in this window (closing the window stops it) ===
%PYCMD% app.py

echo.
echo [!] Server stopped. Press any key to close.
pause >nul
