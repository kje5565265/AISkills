# [자동 백업] 오늘 쌓인 백업 커밋을 origin/develop에 Push
# 매일 오후 7시 Windows 작업 스케줄러에 의해 실행됨

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001 | Out-Null

$repoRoot = "D:\Dev\Git\Proto_NAVI"
$logFile = "$repoRoot\Proto_NAVI\.claude\scripts\auto-backup.log"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    [System.IO.File]::AppendAllText($logFile, "$timestamp | $Message`r`n", [System.Text.Encoding]::UTF8)
}

function Show-Notification {
    param([string]$Title, [string]$Message, [string]$Icon = "Error")
    Add-Type -AssemblyName System.Windows.Forms
    $notify = New-Object System.Windows.Forms.NotifyIcon
    if ($Icon -eq "Info") {
        $notify.Icon = [System.Drawing.SystemIcons]::Information
        $notify.BalloonTipIcon = "Info"
    } else {
        $notify.Icon = [System.Drawing.SystemIcons]::Warning
        $notify.BalloonTipIcon = "Error"
    }
    $notify.BalloonTipTitle = $Title
    $notify.BalloonTipText = $Message
    $notify.Visible = $true
    $notify.ShowBalloonTip(10000)
    Start-Sleep -Seconds 5
    $notify.Dispose()
}

Set-Location $repoRoot

# 현재 브랜치 확인
$branch = git rev-parse --abbrev-ref HEAD 2>&1
if ($branch -ne "develop") {
    Write-Log "PUSH: 현재 브랜치가 develop이 아님 ($branch) - 스킵"
    exit 0
}

# 오늘 백업 커밋 확인
$today = Get-Date -Format "yyyy-MM-dd"
$backupCommits = git log --oneline --since="$today 00:00" --grep="자동 백업" 2>&1
if ([string]::IsNullOrWhiteSpace($backupCommits)) {
    Write-Log "PUSH: 오늘 백업 커밋 없음 - 스킵"
    exit 0
}

# Push 전 리모트 변경사항 Pull (fetch first 거부 방지)
# unstaged 변경이 있으면 stash 후 pull
$hasUnstaged = $false
git diff --quiet 2>&1
if ($LASTEXITCODE -ne 0) {
    $hasUnstaged = $true
    Write-Log "PUSH: unstaged 변경 감지 - stash 처리"
    git stash 2>&1 | Out-Null
}

$pullResult = git pull --rebase origin develop 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Log "PUSH: pull --rebase 실패 - $pullResult"
    Show-Notification "[Proto_NAVI] 백업 Push 실패!" "pull 단계에서 실패했습니다. 충돌이 발생했을 수 있습니다. 로그를 확인해주세요."
    git rebase --abort 2>&1 | Out-Null
    if ($hasUnstaged) { git stash pop 2>&1 | Out-Null }
    exit 1
}

# stash 복원
if ($hasUnstaged) {
    $stashResult = git stash pop 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Log "PUSH: stash pop 실패 - $stashResult"
    }
}

# Push
$result = git push origin develop 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Log "PUSH: 성공 - origin/develop"
    Show-Notification "[Proto_NAVI] 아트워크 백업 Push 완료" "오늘의 백업 커밋이 origin/develop에 push되었습니다." "Info"
} else {
    Write-Log "PUSH: 실패 - $result"
    Show-Notification "[Proto_NAVI] 백업 Push 실패!" "인증 오류 또는 네트워크 문제일 수 있습니다. 로그를 확인해주세요."
}
