# ============================================================
#  Proto_NAVI - Build Package Script (PowerShell)
#  Temporarily disables MetaHumanAnimator for packaging only
#  .uproject is restored after build - no impact on editor
# ============================================================

param(
    [string]$BuildConfig = "Development",
    [string]$UProjectPath = "",
    [string]$EngineRoot = "",
    [string]$OutputDir = "",
    [string]$LogDir = "",
    [string]$GitRepo = "",
    [switch]$NoPull,
    [switch]$NotifySlack,
    # 결과물 폴더는 빌드마다 새로 만들고(덮어쓰기 없음), 최근 N개만 남기고 자동 삭제한다.
    # 대시보드의 Clean Output 토글을 켜면 app.py 가 1 을 넘겨 "이번 빌드만" 남긴다.
    [int]$KeepBuilds = 5
)

$ErrorActionPreference = "Stop"

# --- Path Setup ---
$ScriptDir = $PSScriptRoot
$BuildCIRoot = Split-Path $ScriptDir -Parent

# Use parameters if provided, otherwise derive from BuildCI location
if (-not $UProjectPath) {
    Write-Host "[ERROR] UProjectPath is required. Set it in the dashboard Settings."
    exit 1
}
# UProjectPath must be a .uproject FILE, not a folder.
# (A directory here causes an access-denied error in the patch step.)
if (-not (Test-Path -LiteralPath $UProjectPath -PathType Leaf) -or ($UProjectPath -notlike "*.uproject")) {
    Write-Host "[ERROR] UProjectPath is not a .uproject file: '$UProjectPath'"
    Write-Host "        Point to the full .uproject file path, not the folder (e.g. ...\Proto_NAVI\Proto_NAVI.uproject)."
    exit 1
}
if (-not $EngineRoot) {
    Write-Host "[ERROR] EngineRoot is required. Set it in the dashboard Settings."
    exit 1
}
if (-not $OutputDir) { $OutputDir = Join-Path $BuildCIRoot "WindowBuildResult" }
if (-not $LogDir) { $LogDir = Join-Path $ScriptDir "logs" }
if (-not $GitRepo) { $GitRepo = Split-Path $UProjectPath -Parent }

# $OutputDir 은 결과물들이 모이는 '루트'. 실제 이번 빌드 결과는 그 아래 빌드별 폴더에 들어간다.
$OutputRoot = $OutputDir

# --- Configuration ---
$ProjectName = "Proto_NAVI"
$UAT = Join-Path $EngineRoot "Engine\Build\BatchFiles\RunUAT.bat"

# Slack Webhook 은 시크릿이라 git 에 올리지 않는다 — configs\local_config.json 에서 읽는다.
# 값이 없으면 아래 알림 전송이 통째로 skip 되므로 빌드 자체에는 영향이 없다.
$SlackWebhook = ""
$LocalConfigPath = Join-Path $ScriptDir "configs\local_config.json"
if (Test-Path -LiteralPath $LocalConfigPath) {
    try {
        $SlackWebhook = (Get-Content -LiteralPath $LocalConfigPath -Raw | ConvertFrom-Json).slack_webhook
    } catch {
        $SlackWebhook = ""
    }
}

# --- Timestamp ---
$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$BuildLog = Join-Path $LogDir "build_$Timestamp.log"
$BackupUProject = "$UProjectPath.backup"

# --- Create directories ---
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null

# 빌드 결과물 폴더 이름 = <브랜치>_<설정>_<날짜_시간>  (예: develop_Development_20260715_1030)
# 폴더명에 못 쓰는 문자(/ \ : * ? " < > |)는 '-' 로 치환한다 (feature/foo 같은 브랜치 대비).
function Get-BuildFolderName {
    param([string]$Branch, [string]$Config)
    if (-not $Branch) { $Branch = "unknown" }
    $safeBranch = ($Branch -replace '[\\/:*?"<>|]', '-').Trim()
    if (-not $safeBranch) { $safeBranch = "unknown" }
    return "{0}_{1}_{2}" -f $safeBranch, $Config, (Get-Date -Format "yyyyMMdd_HHmm")
}

# 오래된 결과물 폴더 정리 — 이름 규칙에 맞는 폴더만 대상으로 하여 무관한 폴더는 건드리지 않는다.
function Remove-OldBuilds {
    param([string]$Root, [int]$Keep, [string]$CurrentPath)
    if ($Keep -lt 1) { $Keep = 1 }
    $pattern = '^.+_(Development|Shipping|DebugGame)_\d{8}_\d{4}$'
    $builds = Get-ChildItem -Path $Root -Directory -ErrorAction SilentlyContinue |
              Where-Object { $_.Name -match $pattern } |
              Sort-Object LastWriteTime -Descending
    if (-not $builds -or $builds.Count -le $Keep) { return }
    $builds | Select-Object -Skip $Keep | ForEach-Object {
        if ($_.FullName -eq $CurrentPath) { return }   # 방금 만든 빌드는 절대 삭제하지 않음
        try {
            Remove-Item -Path $_.FullName -Recurse -Force -ErrorAction Stop
            Write-Host "  [CLEAN] Removed old build: $($_.Name)"
        } catch {
            Write-Host "  [WARN] Could not remove $($_.Name): $_"
        }
    }
}

# --- Functions ---
function Send-SlackNotification {
    param([string]$Message)
    # -NotifySlack 스위치가 없으면(대시보드의 Slack 알림 옵션 off) 아무것도 보내지 않는다
    if (-not $NotifySlack) { return }
    if ($SlackWebhook) {
        try {
            $body = @{ text = $Message } | ConvertTo-Json -Compress
            Invoke-RestMethod -Uri $SlackWebhook -Method Post -ContentType "application/json; charset=utf-8" -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) | Out-Null
        } catch {
            Write-Host "[WARN] Slack notification failed: $_"
        }
    }
}

function Restore-UProject {
    if (Test-Path $BackupUProject) {
        Copy-Item -Path $BackupUProject -Destination $UProjectPath -Force
        Remove-Item -Path $BackupUProject -Force
        Write-Host "[OK] .uproject restored to original."
    }
}

function Get-EditorDllPath {
    return Join-Path (Split-Path $UProjectPath -Parent) "Binaries\Win64\UnrealEditor-$ProjectName.dll"
}

# 쿠킹용 에디터 바이너리도 함께 빌드하므로, 에디터가 켜져 있으면 DLL 을 덮어쓰지 못해 실패한다.
# '프로세스가 떠 있나'가 아니라 '이 프로젝트의 에디터 DLL 이 잠겼나'로 판정한다.
# (다른 프로젝트의 에디터를 켜둔 경우는 우리 빌드와 무관하므로 통과시킨다.)
function Test-EditorDllLocked {
    $editorDll = Get-EditorDllPath
    if (-not (Test-Path $editorDll)) { return $false }   # 아직 없으면 잠길 것도 없음
    try {
        $fs = [System.IO.File]::Open($editorDll, 'Open', 'ReadWrite', 'None')
        $fs.Close()
        return $false
    } catch {
        return $true
    }
}

# 에디터 빌드가 실제로 필요한지 판정한다.
# 기준: C++ 소스(.cpp/.h/.inl/.cs) 중 하나라도 에디터 DLL 보다 최신이면 필요.
# 판정을 틀리면 '옛 에디터가 구운 데이터를 새 게임이 읽는' 크래시로 직결되므로,
# 애매하면 무조건 '필요'로 답하는 보수적 방향으로 만든다(기본값 = 빌드함).
function Test-EditorBuildNeeded {
    $editorDll = Get-EditorDllPath
    if (-not (Test-Path $editorDll)) {
        Write-Host "  에디터 바이너리가 없음 -> 빌드 필요"
        return $true
    }
    $dllTime = (Get-Item $editorDll).LastWriteTime

    # 프로젝트 Source + 프로젝트 플러그인들의 Source 만 검사 (Content 는 제외 = 빠름)
    $projRoot = Split-Path $UProjectPath -Parent
    $srcDirs = @()
    $mainSrc = Join-Path $projRoot "Source"
    if (Test-Path $mainSrc) { $srcDirs += $mainSrc }
    Get-ChildItem -Path (Join-Path $projRoot "Plugins") -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        $ps = Join-Path $_.FullName "Source"
        if (Test-Path $ps) { $srcDirs += $ps }
    }
    if ($srcDirs.Count -eq 0) {
        Write-Host "  소스 폴더를 못 찾음 -> 안전하게 빌드 필요로 처리"
        return $true
    }

    foreach ($d in $srcDirs) {
        $newer = Get-ChildItem -Path $d -Recurse -File -ErrorAction SilentlyContinue |
                 Where-Object { $_.Extension -in '.cpp','.h','.inl','.cs' -and $_.LastWriteTime -gt $dllTime } |
                 Select-Object -First 1
        if ($newer) {
            Write-Host ("  C++ 변경 감지: {0} ({1:MM-dd HH:mm}) > 에디터 DLL ({2:MM-dd HH:mm})" -f $newer.Name, $newer.LastWriteTime, $dllTime)
            return $true
        }
    }
    return $false
}

# ============================================================
Write-Host "============================================================"
Write-Host "  [Proto_NAVI Build Automation]"
Write-Host "  Started : $(Get-Date)"
Write-Host "  Config  : $BuildConfig"
Write-Host "  Platform: Win64"
Write-Host "  Project : $UProjectPath"
Write-Host "  Engine  : $EngineRoot"
Write-Host "  Output  : $OutputDir"
Write-Host "============================================================"

# ============================================================
#  Pre-flight: 에디터 빌드가 필요한지 판정
# ============================================================
# 쿠킹은 에디터 바이너리로 수행되므로, 마지막 에디터 빌드 이후에 C++ 이 바뀌었다면
# 반드시 에디터를 다시 빌드해야 한다(안 그러면 "Bad import index" 로 실행 즉사).
# 반대로 C++ 변경이 없으면 에디터 빌드는 불필요하고, 에디터를 켜둔 채여도 문제없다.
Write-Host "`n[CHECK] 에디터 빌드 필요 여부 확인..."
$EditorBuildNeeded = Test-EditorBuildNeeded

if ($EditorBuildNeeded) {
    # 에디터가 켜져 있으면 DLL 을 덮어쓸 수 없다.
    # 10분 뒤 알 수 없는 링크 에러로 죽는 대신, 시작 전에 명확히 알린다.
    if (Test-EditorDllLocked) {
        $editorProcs = @(Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue)
        $pidText = if ($editorProcs.Count) { " (PID: " + (($editorProcs | ForEach-Object { $_.Id }) -join ", ") + ")" } else { "" }
        Write-Host ""
        Write-Host "[ERROR] C++ 변경이 있어 에디터를 다시 빌드해야 하는데, 에디터가 실행 중입니다$pidText."
        Write-Host "        에디터가 켜져 있으면 그 파일을 덮어쓸 수 없어 빌드가 실패합니다."
        Write-Host ""
        Write-Host "        >> 에디터를 완전히 닫고 다시 Build 를 눌러주세요."
        Write-Host ""
        exit 1
    }
    Write-Host "[OK] 에디터 빌드 필요 -> 쿠킹 전에 에디터를 최신 코드로 빌드합니다."
} else {
    Write-Host "[SKIP] 에디터 빌드 불필요 (마지막 에디터 빌드 이후 C++ 변경 없음)."
    Write-Host "       에디터를 켜둔 채로도 빌드할 수 있습니다."
}

$BuildStartTime = Get-Date

# ============================================================
#  STEP 1: Git Pull
# ============================================================
$GitCommit = "unknown"
$GitMsg = ""
$GitBranch = "unknown"

if (-not $NoPull) {
    Write-Host "`n[STEP 1/5] Git - Pulling latest changes..."
    Push-Location $GitRepo

    # git 은 정상 동작할 때도 stderr 에 출력한다("From https://...").
    # PS 5.1 에서 $ErrorActionPreference='Stop' + 네이티브 명령 2>&1 조합은 그 정상 출력마저
    # NativeCommandError 예외로 바꿔버려서, 성공한 pull 을 실패로 오인한다.
    # 따라서 예외가 아니라 '종료 코드'로 성공/실패를 판정한다.
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $pullOutput = & git pull origin 2>&1 | Out-String
    $pullExit = $LASTEXITCODE
    $ErrorActionPreference = $prevEAP

    if ($pullOutput.Trim()) {
        Write-Host $pullOutput.TrimEnd()
        Add-Content -Path $BuildLog -Value $pullOutput
    }

    if ($pullExit -ne 0) {
        Write-Host "[ERROR] Git pull failed (exit code: $pullExit)"
        Write-Host "        로컬 변경이 원격과 충돌했을 수 있습니다. 깃 클라이언트에서 직접 확인해주세요."
        Send-SlackNotification "[FAILED] Proto_NAVI Build - Git pull failed"
        Pop-Location
        exit 1
    }

    $GitCommit = (git rev-parse --short HEAD).Trim()
    $GitMsg = (git log -1 --pretty=format:"%s").Trim()
    $GitBranch = (git rev-parse --abbrev-ref HEAD 2>$null).Trim()
    Write-Host "[OK] Git pull successful. Commit: $GitCommit - $GitMsg"
    Pop-Location
} else {
    Write-Host "`n[STEP 1/5] Git pull skipped (--NoPull)"
    Push-Location $GitRepo
    $GitCommit = (git rev-parse --short HEAD 2>$null).Trim()
    $GitBranch = (git rev-parse --abbrev-ref HEAD 2>$null).Trim()
    Pop-Location
}

# ============================================================
#  STEP 2: Prepare build output folder (new folder per build)
# ============================================================
# 덮어쓰지 않고 빌드마다 새 폴더를 만든다 -> 이전 빌드의 잔재 파일이 섞일 수 없다.
$BuildFolderName = Get-BuildFolderName -Branch $GitBranch -Config $BuildConfig
$BuildOutputDir = Join-Path $OutputRoot $BuildFolderName
New-Item -ItemType Directory -Force -Path $BuildOutputDir | Out-Null

Write-Host "`n[STEP 2/5] Build output folder: $BuildFolderName"
if ($KeepBuilds -le 1) {
    Write-Host "  (Clean Output ON - 이번 빌드만 남기고 이전 결과물은 삭제됩니다)"
} else {
    Write-Host "  (최근 $KeepBuilds 개 유지, 그보다 오래된 결과물은 자동 삭제됩니다)"
}

# ============================================================
#  STEP 3: Patch .uproject (disable editor-only MetaHuman tools for build)
# ============================================================
Write-Host "`n[STEP 3/5] Patching .uproject for build..."

# Backup original
Copy-Item -Path $UProjectPath -Destination $BackupUProject -Force
Write-Host "[OK] Original .uproject backed up."

# Read and modify
try {
    $uprojectContent = Get-Content -Path $UProjectPath -Raw | ConvertFrom-Json

    # ⚠️ 여기에 MetaHuman / MetaHumanCharacter / MetaHumanCoreTech 를 다시 넣지 말 것!
    #
    # 히어로·잡몹 에셋이 MetaHumanCharacter 플러그인의 콘텐츠(/MetaHumanCharacter/... 공용 스켈레톤,
    # 얼굴 아키타입)에 실제로 의존한다. 이걸 끄고 구우면 쿠커가 그 참조를 조용히 버리고(로그 레벨이
    # Display 라 빌드는 '성공'으로 통과) 참조표가 깨진 패키지가 나온다.
    #   -> 실행 시 "Bad import index" 로 즉시 크래시 (2026-07-15 실발생)
    #
    # 의존성상 아래 3개는 반드시 켜둬야 한다 (엔진 .uplugin 확인):
    #   MetaHumanCharacter -> MetaHuman, MetaHumanSDK, ChaosClothAsset ... 을 의존
    #   MetaHuman          -> MetaHumanCoreTech, MetaHumanSDK ... 를 의존
    # 참고: 엔진에 'MetaHumanAnimator' 라는 이름의 플러그인은 없다.
    #       MetaHuman Animator 의 실제 플러그인 이름이 'MetaHuman' 이다(MetaHumanAnimator 폴더).
    #
    # 따라서 끄는 대상은 '아무도 의존하지 않는 에디터 전용 도구' 로 한정한다.
    $pluginsToDisable = @("MetaHumanCalibrationDiagnostics", "MetaHumanCalibrationProcessing", "MetaHumanLiveLink")

    foreach ($plugin in $uprojectContent.Plugins) {
        if ($pluginsToDisable -contains $plugin.Name) {
            $plugin.Enabled = $false
            Write-Host "  [PATCH] Disabled plugin: $($plugin.Name)"
        }
    }

    # (제거됨) 예전엔 여기서 'MetaHumanAnimator' 항목을 추가해 껐지만, 엔진에 그런 이름의 플러그인은
    # 없어서 실제로는 아무 효과가 없었다. MetaHuman Animator 의 실제 플러그인 이름은 'MetaHuman' 이며,
    # 그건 MetaHumanCharacter 가 의존하므로 끄면 안 된다(위 주석 참고).

    # Save patched version
    $uprojectContent | ConvertTo-Json -Depth 10 | Set-Content -Path $UProjectPath -Encoding UTF8
    Write-Host "[OK] .uproject patched for build."
} catch {
    Write-Host "[ERROR] Failed to patch .uproject: $_"
    Restore-UProject
    exit 1
}

# ============================================================
#  STEP 4: Build + Cook + Package
# ============================================================
Write-Host "`n[STEP 4/5] Building $ProjectName ($BuildConfig)..."
Write-Host "  This may take a while..."

$buildArgs = @(
    "BuildCookRun",
    "-project=`"$UProjectPath`"",
    "-noP4",
    "-platform=Win64",
    "-clientconfig=$BuildConfig",
    "-build",
    "-cook",
    "-stage",
    "-package",
    "-archive",
    "-archivedirectory=`"$BuildOutputDir`"",
    "-pak",
    "-prereqs",
    "-nodebuginfo",
    "-utf8output"
)
# ⚠️ -nocompileeditor / -skipbuildeditor 를 '무조건' 넣지 말 것!
# 쿠킹은 '에디터 바이너리'로 수행되는데, 저 플래그들은 에디터를 다시 빌드하지 않게 만든다.
# 그러면 게임 exe 는 최신 C++ 로 빌드되는데 쿠킹은 옛 에디터 DLL 로 도는 모순이 생기고,
# 마지막 에디터 빌드 이후에 들어온 C++(예: 캐릭터에 새 컴포넌트 추가)이 있으면
# 쿠킹된 데이터 구조와 게임 exe 가 기대하는 구조가 어긋나
#   -> 실행 시 "Bad import index" 로 즉사한다. (2026-07-15 실발생: 10:16 에디터 DLL 로
#      구운 히어로를 11:46 게임 exe 가 읽다가 크래시. 신규 NaviCombatAudioComponent 가 원인)
#
# 그래서 위 Pre-flight 에서 'C++ 이 에디터 DLL 보다 최신인가' 를 검사해,
# 정말 변경이 없을 때만 건너뛴다. 판정이 애매하면 항상 '빌드함' 쪽으로 기운다.
if (-not $EditorBuildNeeded) {
    $buildArgs += "-nocompileeditor"
    $buildArgs += "-skipbuildeditor"
    Write-Host "  [SKIP] 에디터 빌드 건너뜀 (C++ 변경 없음)"
}

$process = Start-Process -FilePath $UAT -ArgumentList $buildArgs -NoNewWindow -Wait -PassThru -RedirectStandardOutput "$BuildLog.stdout" -RedirectStandardError "$BuildLog.stderr"

# Merge logs
if (Test-Path "$BuildLog.stdout") { Get-Content "$BuildLog.stdout" | Add-Content $BuildLog }
if (Test-Path "$BuildLog.stderr") { Get-Content "$BuildLog.stderr" | Add-Content $BuildLog }
Remove-Item "$BuildLog.stdout", "$BuildLog.stderr" -Force -ErrorAction SilentlyContinue

$BuildExitCode = $process.ExitCode

# ============================================================
#  Restore .uproject (ALWAYS)
# ============================================================
Restore-UProject

# ============================================================
#  STEP 5: Result
# ============================================================
$BuildEndTime = Get-Date
$BuildDuration = $BuildEndTime - $BuildStartTime
$DurationStr = "{0:hh\:mm\:ss}" -f $BuildDuration

if ($BuildExitCode -ne 0) {
    Write-Host "`n============================================================"
    Write-Host "  BUILD FAILED! (Exit Code: $BuildExitCode)"
    Write-Host "  Duration: $DurationStr"
    Write-Host "  Log: $BuildLog"
    Write-Host "============================================================"

    # Save result
    @{
        status = "FAILED"
        project = $ProjectName
        config = $BuildConfig
        exit_code = $BuildExitCode
        commit = $GitCommit
        duration = $DurationStr
        timestamp = $Timestamp
        log_file = $BuildLog
    } | ConvertTo-Json | Set-Content "$LogDir\build_result_$Timestamp.json"

    Send-SlackNotification "[FAILED] Proto_NAVI Build FAILED | Config: $BuildConfig | Commit: $GitCommit | Duration: $DurationStr | Check log for details"
    exit 1
}

# --- Verify output ---
$exeFound = Get-ChildItem -Path $BuildOutputDir -Filter "*.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
if ($exeFound) {
    Write-Host "[OK] Executable found: $($exeFound.FullName)"
} else {
    Write-Host "[WARN] No .exe found in output directory"
}

$buildSize = (Get-ChildItem -Path $BuildOutputDir -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
$buildSizeMB = [math]::Round($buildSize / 1MB, 2)

Write-Host "`n============================================================"
Write-Host "  BUILD SUCCESSFUL!"
Write-Host "============================================================"
Write-Host "  Project  : $ProjectName"
Write-Host "  Config   : $BuildConfig"
Write-Host "  Commit   : $GitCommit"
Write-Host "  Duration : $DurationStr"
Write-Host "  Size     : $buildSizeMB MB"
Write-Host "  Output   : $BuildOutputDir"
Write-Host "  Log      : $BuildLog"
Write-Host "============================================================"

# Save result
@{
    status = "SUCCESS"
    project = $ProjectName
    config = $BuildConfig
    commit = $GitCommit
    commit_message = $GitMsg
    duration = $DurationStr
    size_mb = $buildSizeMB
    timestamp = $Timestamp
    output_dir = $BuildOutputDir
    log_file = $BuildLog
} | ConvertTo-Json | Set-Content "$LogDir\build_result_$Timestamp.json"

# (성공 Slack 알림은 대시보드 app.py 가 담당 — 여기서 중복 전송하지 않는다)
# NaviBuild.zip 압축 단계는 제거됨 — 각자 로컬에서 빌드하므로 zip/배포 불필요.
# 구글 드라이브 업로드(대시보드 Upload Only)는 코드로 남아있으나 zip 이 없으면 안내 후 중단된다.

# --- 오래된 결과물 정리 (빌드 성공 시에만) ---
# 실패한 빌드에서 지우면 멀쩡한 이전 결과물만 날아가므로 성공 경로에서만 수행한다.
Write-Host "`n[STEP 5/5] Cleaning old builds (keep $KeepBuilds)..."
Remove-OldBuilds -Root $OutputRoot -Keep $KeepBuilds -CurrentPath $BuildOutputDir

Write-Host "`n[OK] Build complete!"
exit 0
