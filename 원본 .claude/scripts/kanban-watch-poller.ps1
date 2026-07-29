# Kanban 정밀 트리아지 — Background polling loop
# 사양서 = docs/ai-infra/google-apps-script-kanban/kanban-claude-code-triage-spec.md §4.8
# /kanban-watch 가 Bash run_in_background 으로 spawn

param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = 'Continue'

# .env 자동 load — 슬래시 본문 §5는 Bash run_in_background spawn 이라 부모 sub-shell .env 미상속
# (2026-05-09 신설, smoke test 에서 ERROR:env-missing 노출 후 보정)
$envFile = Join-Path $ProjectRoot ".claude/scripts/kanban-watch.env"
if (Test-Path $envFile)
{
    Get-Content $envFile | ForEach-Object {
        if ($_ -match '^([^=#]+)=(.*)$')
        {
            Set-Item -Path "Env:$($matches[1].Trim())" -Value $matches[2].Trim()
        }
    }
}

$webAppUrl = $env:KANBAN_TRIAGE_QUEUE_WEB_APP_URL
$authToken = $env:KANBAN_TRIAGE_QUEUE_AUTH_TOKEN
$controlFile = Join-Path $ProjectRoot ".navi-codex-cycle/kanban-watch-control.json"

if (-not $webAppUrl -or -not $authToken)
{
    Write-Output "ERROR:env-missing (WEB_APP_URL or AUTH_TOKEN)"
    exit 1
}

$consecutiveFailures = 0
$lastInterval = 60
$pausedAnnounced = $false
$lastControlWriteTimeUtc = $null

function Read-ControlState
{
    if (-not (Test-Path $controlFile))
    {
        return @{
            pollingIntervalSec = 60
            dispatchPaused = $false
            reason = "normal"
        }
    }

    try
    {
        $control = Get-Content $controlFile -Raw | ConvertFrom-Json
        $interval = [int]$control.pollingIntervalSec
        if ($interval -lt 5)
        {
            $interval = 60
        }

        # round H 정합 (2026-05-08) — reason enum fallback. enum 외 어휘는 normal 처리
        $reason = [string]$control.reason
        $validReasons = @('normal', 'quota-exceeded', 'network-down')
        if ($validReasons -notcontains $reason)
        {
            $reason = 'normal'
        }

        return @{
            pollingIntervalSec = $interval
            dispatchPaused = [bool]$control.dispatchPaused
            reason = $reason
        }
    }
    catch
    {
        # 통제 파일 부분 write / 손상 감지 시 안전하게 마지막 정상 상태 유지
        return @{
            pollingIntervalSec = $script:lastInterval
            dispatchPaused = $script:pausedAnnounced
            reason = "last-known-good"
        }
    }
}

function Start-SleepWithControlWake([int]$Seconds)
{
    $remaining = $Seconds
    while ($remaining -gt 0)
    {
        $chunk = [Math]::Min(15, $remaining)
        Start-Sleep -Seconds $chunk
        $remaining -= $chunk

        if (Test-Path $controlFile)
        {
            try
            {
                $currentWriteTimeUtc = (Get-Item $controlFile).LastWriteTimeUtc
                if ($script:lastControlWriteTimeUtc -ne $null -and $currentWriteTimeUtc -gt $script:lastControlWriteTimeUtc)
                {
                    break
                }
            }
            catch
            {
                # ignore
            }
        }
    }
}

while ($true)
{
    # (1) 통제 파일 read — polling 간격 / dispatch pause 동적 변경
    $controlState = Read-ControlState
    $intervalSec = [int]$controlState.pollingIntervalSec
    $dispatchPaused = [bool]$controlState.dispatchPaused

    if (Test-Path $controlFile)
    {
        try
        {
            $lastControlWriteTimeUtc = (Get-Item $controlFile).LastWriteTimeUtc
        }
        catch
        {
            # ignore
        }
    }

    # PAUSE / RESUME 라인 출력 (간격 변동 시 1회만)
    if ($dispatchPaused -and -not $pausedAnnounced)
    {
        Write-Output "PAUSE:quota-exceeded interval=${intervalSec}s"
        $pausedAnnounced = $true
    }
    elseif (-not $dispatchPaused -and $pausedAnnounced)
    {
        Write-Output "RESUME:polling normal interval=${intervalSec}s"
        $pausedAnnounced = $false
    }
    $lastInterval = $intervalSec

    # (2) 큐 polling — 정상 모드 + PAUSE 모드 모두 polling 진행 (round H 자동 RESUME 정합 2026-05-08)
    # 정상 모드 (dispatchPaused=false): 큐 항목 전부 emit
    # PAUSE 모드 (dispatchPaused=true): 큐 첫 1건만 emit — watcher Claude 가 1건 dispatch 시도 → 성공 시 RESUME / 실패 시 PAUSE 유지 (slash §6-A 정합)
    # 주의: PowerShell 5.1 의 인라인 string interpolation `"$webAppUrl?action=...&token=$authToken"` 은
    # `Invoke-RestMethod -Uri` 호출 시 UriFormatException ("호스트 이름을 분석할 수 없습니다") 을 유발한다.
    # callUrl 변수로 분리하고 concat operator 로 만들 것 (2026-05-07 진단 확정)
    try
    {
        $callUrl = $webAppUrl + "?action=queueGet&token=" + $authToken
        $response = Invoke-RestMethod -Uri $callUrl -Method GET -TimeoutSec 30
        if ($response.status -and [int]$response.status -ne 200)
        {
            Write-Output ("ERROR:queue-endpoint-status-" + $response.status)
            Start-SleepWithControlWake $intervalSec
            continue
        }
        $consecutiveFailures = 0

        if ($response.queue -and $response.queue.Count -gt 0)
        {
            $emittedCount = 0
            foreach ($item in $response.queue)
            {
                # 사양 정합 (kanban-claude-code-triage-spec.md cycle 4 결정 2026-05-07):
                # TRIGGER:{issueId}:{eventType}:{priority}:{r11Trigger}:{dedupeFingerprint}:{retryCount}
                # r11Trigger 는 lowercase 'true' / 'false' 로 직렬화 (PowerShell boolean 기본 출력 'True'/'False' 와 분리)
                $r11Trigger = if ($item.r11Trigger) { "true" } else { "false" }
                $line = "TRIGGER:" + $item.issueId + ":" + $item.eventType + ":" + $item.priority + ":" + $r11Trigger + ":" + $item.dedupeFingerprint + ":" + $item.retryCount
                Write-Output $line
                $emittedCount++

                # round H 자동 RESUME 정책 (2026-05-08): PAUSE 모드 = 첫 1건만 emit + break
                if ($dispatchPaused)
                {
                    break
                }
            }
        }
    }
    catch
    {
        $consecutiveFailures++
        if ($consecutiveFailures -eq 5)
        {
            Write-Output "ERROR:network-down (failures=$consecutiveFailures)"
        }
        # 네트워크 끊김 시에도 loop 계속 — 다음 iteration 에서 재시도
    }

    Start-SleepWithControlWake $intervalSec
}
