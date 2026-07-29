@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM ============================================================
REM  Slack Notification Script
REM  Usage: notify_slack.bat <webhook_url> <status> <message>
REM ============================================================

set "WEBHOOK_URL=%~1"
set "STATUS=%~2"
set "MESSAGE=%~3"

if "%WEBHOOK_URL%"=="" (
    echo [SKIP] No Slack webhook URL configured.
    exit /b 0
)

if "%STATUS%"=="SUCCESS" (
    set "EMOJI=:white_check_mark:"
    set "COLOR=#36a64f"
) else (
    set "EMOJI=:x:"
    set "COLOR=#ff0000"
)

curl -s -X POST -H "Content-type: application/json" ^
    --data "{\"blocks\":[{\"type\":\"section\",\"text\":{\"type\":\"mrkdwn\",\"text\":\"%EMOJI% *Proto_NAVI Build %STATUS%*\n%MESSAGE%\"}}]}" ^
    "%WEBHOOK_URL%"

echo [OK] Slack notification sent.
exit /b 0
