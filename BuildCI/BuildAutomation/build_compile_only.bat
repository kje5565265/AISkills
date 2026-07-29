@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM ============================================================
REM  Proto_NAVI - Compile Only (No Cook/Package)
REM  Uses local_config.json for per-PC UE paths
REM ============================================================

REM --- Path Setup ---
set "SCRIPT_DIR=%~dp0"
set "CONFIGS_DIR=%SCRIPT_DIR%configs"
set "LOCAL_CONFIG=%CONFIGS_DIR%\local_config.json"
set "LOG_DIR=%SCRIPT_DIR%logs"

REM --- Read local_config.json ---
if not exist "%LOCAL_CONFIG%" (
    echo [ERROR] local_config.json not found!
    echo Please configure UE paths in the dashboard Settings first.
    exit /b 1
)

for /f "tokens=2 delims=:," %%a in ('findstr "uproject_path" "%LOCAL_CONFIG%"') do (
    set "UPROJECT=%%~a"
    set "UPROJECT=!UPROJECT:"=!"
    set "UPROJECT=!UPROJECT: =!"
)
for /f "tokens=2 delims=:," %%a in ('findstr "engine_root" "%LOCAL_CONFIG%"') do (
    set "ENGINE_ROOT=%%~a"
    set "ENGINE_ROOT=!ENGINE_ROOT:"=!"
    set "ENGINE_ROOT=!ENGINE_ROOT: =!"
)

if "!UPROJECT!"=="" (
    echo [ERROR] uproject_path not set. Configure in dashboard Settings.
    exit /b 1
)
if "!ENGINE_ROOT!"=="" (
    echo [ERROR] engine_root not set. Configure in dashboard Settings.
    exit /b 1
)

set "PROJECT_NAME=Proto_NAVI"
set "UAT=!ENGINE_ROOT!\Engine\Build\BatchFiles\RunUAT.bat"

set "BUILD_CONFIG=Development"
if /i "%~1"=="--shipping" set "BUILD_CONFIG=Shipping"

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "TIMESTAMP=%dt:~0,4%-%dt:~4,2%-%dt:~6,2%_%dt:~8,2%-%dt:~10,2%-%dt:~12,2%"
set "BUILD_LOG=%LOG_DIR%\compile_%TIMESTAMP%.log"

echo ============================================================
echo  [Compile Only] %PROJECT_NAME% - %BUILD_CONFIG%
echo  Started: %date% %time%
echo  Project: !UPROJECT!
echo  Engine : !ENGINE_ROOT!
echo ============================================================

call "%UAT%" BuildCookRun ^
    -project="!UPROJECT!" ^
    -noP4 ^
    -platform=Win64 ^
    -clientconfig=%BUILD_CONFIG% ^
    -build ^
    -nocompileeditor ^
    -skipstage ^
    -utf8output ^
    >> "%BUILD_LOG%" 2>&1

if !ERRORLEVEL! NEQ 0 (
    echo [FAILED] Compile failed! Check: %BUILD_LOG%
    exit /b 1
)

echo [OK] Compile successful!
echo Finished: %date% %time%
exit /b 0
