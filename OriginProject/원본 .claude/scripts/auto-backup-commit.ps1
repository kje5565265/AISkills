# [자동 백업] Content/_Klaudy/ 폴더 변경분 자동 커밋
# 2시간마다 Windows 작업 스케줄러에 의해 실행됨

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001 | Out-Null

$repoRoot = "D:\Dev\Git\Proto_NAVI"
$targetPath = "Proto_NAVI/Content/_Klaudy/"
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
    Write-Log "현재 브랜치가 develop이 아님 ($branch) - 스킵"
    exit 0
}

# 대상 폴더 스테이징
git add $targetPath 2>&1

# 변경 확인
git diff --cached --quiet 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Log "변경사항 없음 - 스킵"
    exit 0
}

# 커밋
$commitMsg = "[자동 백업] 이명운 아트워크 $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
$result = git commit -m $commitMsg 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Log "커밋 실패: $result"
    Show-Notification "[Proto_NAVI] 자동 백업 커밋 실패" "커밋 중 오류가 발생했습니다. 로그를 확인해주세요."
    exit 1
}
Write-Log "커밋 완료: $commitMsg"
Show-Notification "[Proto_NAVI] 아트워크 백업 커밋 완료" "$commitMsg" "Info"
