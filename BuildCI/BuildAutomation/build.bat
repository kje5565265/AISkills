@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM ============================================================
REM  Proto_NAVI - Unreal Engine Build Automation Script
REM  Uses local_config.json for per-PC UE paths
REM ============================================================

REM --- Path Setup (relative to this script) ---
set "SCRIPT_DIR=%~dp0"
set "BUILDCI_ROOT=%SCRIPT_DIR%.."
set "CONFIGS_DIR=%SCRIPT_DIR%configs"
set "LOCAL_CONFIG=%CONFIGS_DIR%\local_config.json"

REM --- Read local_config.json ---
if not exist "%LOCAL_CONFIG%" (
    echo [ERROR] local_config.json not found!
    echo Please configure UE paths in the dashboard Settings first.
    echo Expected: %LOCAL_CONFIG%
    exit /b 1
)

REM Parse uproject_path from local_config.json
for /f "tokens=2 delims=:," %%a in ('findstr "uproject_path" "%LOCAL_CONFIG%"') do (
    set "UPROJECT=%%~a"
    set "UPROJECT=!UPROJECT:"=!"
    set "UPROJECT=!UPROJECT: =!"
)
REM Parse engine_root from local_config.json
for /f "tokens=2 delims=:," %%a in ('findstr "engine_root" "%LOCAL_CONFIG%"') do (
    set "ENGINE_ROOT=%%~a"
    set "ENGINE_ROOT=!ENGINE_ROOT:"=!"
    set "ENGINE_ROOT=!ENGINE_ROOT: =!"
)
REM Parse git_repo from local_config.json
for /f "tokens=2 delims=:," %%a in ('findstr "git_repo" "%LOCAL_CONFIG%"') do (
    set "GIT_REPO=%%~a"
    set "GIT_REPO=!GIT_REPO:"=!"
    set "GIT_REPO=!GIT_REPO: =!"
)

if "!UPROJECT!"=="" (
    echo [ERROR] uproject_path not set in local_config.json
    echo Please configure it in the dashboard Settings.
    exit /b 1
)
if "!ENGINE_ROOT!"=="" (
    echo [ERROR] engine_root not set in local_config.json
    echo Please configure it in the dashboard Settings.
    exit /b 1
)

REM --- Configuration ---
set "PROJECT_NAME=Proto_NAVI"
set "UAT=!ENGINE_ROOT!\Engine\Build\BatchFiles\RunUAT.bat"
set "OUTPUT_DIR=%BUILDCI_ROOT%\WindowBuildResult"
set "LOG_DIR=%SCRIPT_DIR%logs"

REM Slack Webhook 은 시크릿이라 git 에 올리지 않고 local_config.json 에서 읽는다.
REM URL 에 ':' 와 ',' 가 들어있어 위쪽 findstr 파싱은 쓸 수 없으므로 PowerShell 로 읽는다.
REM 값이 없으면 아래 알림 전송이 skip 되므로 빌드 자체에는 영향이 없다.
set "SLACK_WEBHOOK="
for /f "usebackq delims=" %%a in (`powershell -NoProfile -Command "(Get-Content -LiteralPath '%LOCAL_CONFIG%' -Raw ^| ConvertFrom-Json).slack_webhook"`) do set "SLACK_WEBHOOK=%%a"

REM --- Build Configuration (can be overridden via arguments) ---
set "BUILD_CONFIG=Development"
set "PLATFORM=Win64"
set "CLEAN_BUILD=0"
set "SKIP_COOK=0"
set "GIT_PULL=1"

REM --- Parse Arguments ---
:parse_args
if "%~1"=="" goto :start
if /i "%~1"=="--config" set "BUILD_CONFIG=%~2" & shift & shift & goto :parse_args
if /i "%~1"=="--clean" set "CLEAN_BUILD=1" & shift & goto :parse_args
if /i "%~1"=="--skip-cook" set "SKIP_COOK=1" & shift & goto :parse_args
if /i "%~1"=="--no-pull" set "GIT_PULL=0" & shift & goto :parse_args
if /i "%~1"=="--shipping" set "BUILD_CONFIG=Shipping" & shift & goto :parse_args
shift
goto :parse_args

:start
REM --- Timestamp ---
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "TIMESTAMP=%dt:~0,4%-%dt:~4,2%-%dt:~6,2%_%dt:~8,2%-%dt:~10,2%-%dt:~12,2%"
set "BUILD_LOG=%LOG_DIR%\build_%TIMESTAMP%.log"
set "BUILD_START=%time%"

echo ============================================================
echo  [Proto_NAVI Build Automation]
echo  Started: %date% %time%
echo  Config : %BUILD_CONFIG%
echo  Platform: %PLATFORM%
echo  Project: !UPROJECT!
echo  Engine : !ENGINE_ROOT!
echo  Output : %OUTPUT_DIR%
echo  Log    : %BUILD_LOG%
echo ============================================================

REM --- Create directories ---
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

REM --- Write log header ---
(
    echo ============================================================
    echo  Build Started: %date% %time%
    echo  Project: %PROJECT_NAME%
    echo  Config: %BUILD_CONFIG%
    echo  Platform: %PLATFORM%
    echo ============================================================
) > "%BUILD_LOG%"

REM ============================================================
REM  STEP 1: Git Pull (optional)
REM ============================================================
if "%GIT_PULL%"=="1" (
    echo.
    echo [STEP 1/5] Git - Pulling latest changes...
    echo [STEP 1/5] Git Pull >> "%BUILD_LOG%"

    pushd "!GIT_REPO!"
    git status >> "%BUILD_LOG%" 2>&1
    git pull origin >> "%BUILD_LOG%" 2>&1
    if !ERRORLEVEL! NEQ 0 (
        echo [ERROR] Git pull failed! Check log for details.
        echo [ERROR] Git pull failed >> "%BUILD_LOG%"
        goto :build_failed
    )
    echo [OK] Git pull successful.
    echo [OK] Git pull successful >> "%BUILD_LOG%"

    REM Save commit info
    for /f "delims=" %%i in ('git rev-parse --short HEAD') do set "GIT_COMMIT=%%i"
    for /f "delims=" %%i in ('git log -1 --pretty^=format:"%%s"') do set "GIT_MSG=%%i"
    echo  Commit: !GIT_COMMIT! - !GIT_MSG!
    echo  Commit: !GIT_COMMIT! - !GIT_MSG! >> "%BUILD_LOG%"
    popd
) else (
    echo [STEP 1/5] Git pull skipped (--no-pull)
)

REM ============================================================
REM  STEP 2: Clean (optional)
REM ============================================================
if "%CLEAN_BUILD%"=="1" (
    echo.
    echo [STEP 2/5] Cleaning previous build...
    echo [STEP 2/5] Clean Build >> "%BUILD_LOG%"

    if exist "%OUTPUT_DIR%\*" (
        rmdir /s /q "%OUTPUT_DIR%" 2>nul
        mkdir "%OUTPUT_DIR%"
    )
    echo [OK] Clean complete.
) else (
    echo [STEP 2/5] Clean skipped (incremental build)
)

REM ============================================================
REM  STEP 3: Compile (Build)
REM ============================================================
echo.
echo [STEP 3/5] Compiling %PROJECT_NAME% (%BUILD_CONFIG%)...
echo [STEP 3/5] Compile Start: %time% >> "%BUILD_LOG%"

call "%UAT%" BuildCookRun ^
    -project="!UPROJECT!" ^
    -noP4 ^
    -platform=%PLATFORM% ^
    -clientconfig=%BUILD_CONFIG% ^
    -build ^
    -cook ^
    -stage ^
    -package ^
    -archive ^
    -archivedirectory="%OUTPUT_DIR%" ^
    -pak ^
    -prereqs ^
    -nodebuginfo ^
    -utf8output ^
    >> "%BUILD_LOG%" 2>&1

set "BUILD_EXIT_CODE=!ERRORLEVEL!"
echo [STEP 3/5] Compile End: %time% (ExitCode: %BUILD_EXIT_CODE%) >> "%BUILD_LOG%"

if !BUILD_EXIT_CODE! NEQ 0 (
    echo [ERROR] Build FAILED with exit code: !BUILD_EXIT_CODE!
    goto :build_failed
)

echo [OK] Build + Cook + Package successful!

REM ============================================================
REM  STEP 4: Verify Build Output
REM ============================================================
echo.
echo [STEP 4/5] Verifying build output...

set "EXE_PATH=%OUTPUT_DIR%\Windows\%PROJECT_NAME%.exe"
if exist "%EXE_PATH%" (
    echo [OK] Executable found: %EXE_PATH%
    echo [OK] Executable verified >> "%BUILD_LOG%"
) else (
    REM Try alternate path
    set "EXE_PATH=%OUTPUT_DIR%\WindowsNoEditor\%PROJECT_NAME%.exe"
    if exist "!EXE_PATH!" (
        echo [OK] Executable found: !EXE_PATH!
    ) else (
        echo [WARN] Executable not found at expected path.
        echo [WARN] Checking output directory...
        dir /s /b "%OUTPUT_DIR%\*.exe" 2>nul
        dir /s /b "%OUTPUT_DIR%\*.exe" >> "%BUILD_LOG%" 2>&1
    )
)

REM --- Calculate build size ---
set "TOTAL_SIZE=0"
for /f "tokens=3" %%a in ('dir /s "%OUTPUT_DIR%" 2^>nul ^| findstr "File(s)"') do set "TOTAL_SIZE=%%a"
echo  Build size: %TOTAL_SIZE% bytes
echo  Build size: %TOTAL_SIZE% bytes >> "%BUILD_LOG%"

REM ============================================================
REM  STEP 5: Build Summary
REM ============================================================
echo.
echo ============================================================
echo  BUILD SUCCESSFUL!
echo ============================================================
echo  Project  : %PROJECT_NAME%
echo  Config   : %BUILD_CONFIG%
echo  Platform : %PLATFORM%
echo  Commit   : %GIT_COMMIT%
echo  Output   : %OUTPUT_DIR%
echo  Log      : %BUILD_LOG%
echo  Finished : %date% %time%
echo ============================================================

(
    echo.
    echo ============================================================
    echo  BUILD SUCCESSFUL
    echo  Finished: %date% %time%
    echo ============================================================
) >> "%BUILD_LOG%"

REM --- Create build info file ---
(
    echo {
    echo   "status": "SUCCESS",
    echo   "project": "%PROJECT_NAME%",
    echo   "config": "%BUILD_CONFIG%",
    echo   "platform": "%PLATFORM%",
    echo   "commit": "%GIT_COMMIT%",
    echo   "commit_message": "%GIT_MSG%",
    echo   "timestamp": "%TIMESTAMP%",
    echo   "output_dir": "%OUTPUT_DIR%",
    echo   "log_file": "%BUILD_LOG%"
    echo }
) > "%LOG_DIR%\build_result_%TIMESTAMP%.json"

REM --- Slack Notification (SUCCESS) ---
if not "%SLACK_WEBHOOK%"=="" (
    curl -s -X POST -H "Content-type: application/json" --data "{\"blocks\":[{\"type\":\"section\",\"text\":{\"type\":\"mrkdwn\",\"text\":\":white_check_mark: *Proto_NAVI Build SUCCESS*\n*Config:* %BUILD_CONFIG%\n*Commit:* %GIT_COMMIT%\n*Time:* %date% %time%\"}}]}" "%SLACK_WEBHOOK%" >nul 2>&1
)

exit /b 0

:build_failed
echo.
echo ============================================================
echo  BUILD FAILED!
echo ============================================================
echo  Check log: %BUILD_LOG%
echo  Finished : %date% %time%
echo ============================================================

(
    echo.
    echo ============================================================
    echo  BUILD FAILED
    echo  Finished: %date% %time%
    echo ============================================================
) >> "%BUILD_LOG%"

REM --- Create failure info ---
(
    echo {
    echo   "status": "FAILED",
    echo   "project": "%PROJECT_NAME%",
    echo   "config": "%BUILD_CONFIG%",
    echo   "platform": "%PLATFORM%",
    echo   "exit_code": "%BUILD_EXIT_CODE%",
    echo   "timestamp": "%TIMESTAMP%",
    echo   "log_file": "%BUILD_LOG%"
    echo }
) > "%LOG_DIR%\build_result_%TIMESTAMP%.json"

REM --- Slack Notification (FAILED) ---
if not "%SLACK_WEBHOOK%"=="" (
    curl -s -X POST -H "Content-type: application/json" --data "{\"blocks\":[{\"type\":\"section\",\"text\":{\"type\":\"mrkdwn\",\"text\":\":x: *Proto_NAVI Build FAILED*\n*Config:* %BUILD_CONFIG%\n*Exit Code:* %BUILD_EXIT_CODE%\n*Time:* %date% %time%\n*Log:* %BUILD_LOG%\"}}]}" "%SLACK_WEBHOOK%" >nul 2>&1
)

exit /b 1
