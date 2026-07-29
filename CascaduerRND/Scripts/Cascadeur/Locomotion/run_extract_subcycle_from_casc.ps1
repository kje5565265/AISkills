<#
.SYNOPSIS
Cascadeur 안에서 extract_subcycle_from_casc.py 를 실행한다.

.DESCRIPTION
Cascadeur .casc scene 에서 Phase 3 locomotion sub-cycle bank JSON 파일을
생성하기 위한 wrapper 다. 이 wrapper 는 환경변수 설정만 담당하며,
실제 추출 로직은 extract_subcycle_from_casc.py 에 둔다.

.EXAMPLE
& ".\Scripts\Cascadeur\Locomotion\run_extract_subcycle_from_casc.ps1" `
  -InputCasc ".\Cascadeur_Animater\Example.casc" `
  -SubcycleId "walk_straight_stride07_turn0" `
  -Category walk `
  -FrameCount 30 `
  -StrideM 0.7
#>

param(
	[string]$InputCasc = "",

	[string]$SubcycleId = "walk_straight_stride07_turn0",

	[ValidateSet("walk", "run")]
	[string]$Category = "walk",

	[string]$OutputJson = "",

	[int]$StartFrame = 0,

	[int]$EndFrame = -1,

	[int]$FrameCount = 0,

	[double]$StrideM = 0.0,

	[string]$CurvatureBucket = "straight",

	[string]$CurvatureRadiusM = "",

	[string]$TurnBucket = "turn0",

	[double]$TurnAngleDeg = 0.0,

	[double]$SwingContactRatio = 0.4,

	[string]$SourceAsset = "",

	[string]$SourceCommit = "e77d628c3",

	[string]$PhasesJson = "",

	[string]$CascadeurExe = $env:NAVI_CASCADEUR_EXE,

	[string]$ProjectRoot = "."
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($CascadeurExe)) {
	throw "CascadeurExe is required. Pass -CascadeurExe or set NAVI_CASCADEUR_EXE."
}
if ([string]::IsNullOrWhiteSpace($InputCasc)) {
	throw "InputCasc is required."
}

if (-not (Test-Path -LiteralPath $CascadeurExe)) {
	throw "cascadeur.exe not found: $CascadeurExe"
}

if (-not (Test-Path -LiteralPath $InputCasc)) {
	throw "input .casc not found: $InputCasc"
}

$scriptPath = Join-Path $ProjectRoot "Scripts\Cascadeur\Locomotion\extract_subcycle_from_casc.py"
if (-not (Test-Path -LiteralPath $scriptPath)) {
	throw "extract_subcycle_from_casc.py not found: $scriptPath"
}

if ([string]::IsNullOrWhiteSpace($OutputJson)) {
	$OutputJson = Join-Path $ProjectRoot "docs\animation\locomotion-sub-cycle-bank\$SubcycleId.json"
}

$outputDir = Split-Path -Parent $OutputJson
if (-not [string]::IsNullOrWhiteSpace($outputDir) -and -not (Test-Path -LiteralPath $outputDir)) {
	New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
}

if ($StrideM -le 0.0) {
	if ($Category -eq "run") {
		$StrideM = 1.5
	}
	else {
		$StrideM = 0.7
	}
}

if ($FrameCount -le 0 -and $EndFrame -lt $StartFrame) {
	if ($Category -eq "run") {
		$FrameCount = 25
	}
	else {
		$FrameCount = 30
	}
}

$beforeProcs = Get-Process -Name "*cascadeur*" -ErrorAction SilentlyContinue
if ($beforeProcs) {
	Write-Host "[run_extract_subcycle] killing $($beforeProcs.Count) zombie cascadeur process(es)..." -ForegroundColor Yellow
	$beforeProcs | Stop-Process -Force
	Start-Sleep -Seconds 1
}

$env:NAVI_PROJECT_ROOT = $ProjectRoot
$env:NAVI_CASCADEUR_INPUT_CASC = $InputCasc
$env:NAVI_SUBCYCLE_OUTPUT_JSON = $OutputJson
$env:NAVI_SUBCYCLE_ID = $SubcycleId
$env:NAVI_SUBCYCLE_CATEGORY = $Category
$env:NAVI_SUBCYCLE_START_FRAME = [string]$StartFrame
$env:NAVI_SUBCYCLE_END_FRAME = [string]$EndFrame
$env:NAVI_SUBCYCLE_FRAME_COUNT = [string]$FrameCount
$env:NAVI_SUBCYCLE_STRIDE_M = [string]$StrideM
$env:NAVI_SUBCYCLE_CURVATURE_BUCKET = $CurvatureBucket
$env:NAVI_SUBCYCLE_CURVATURE_RADIUS_M = $CurvatureRadiusM
$env:NAVI_SUBCYCLE_TURN_BUCKET = $TurnBucket
$env:NAVI_SUBCYCLE_TURN_ANGLE_DEG = [string]$TurnAngleDeg
$env:NAVI_SUBCYCLE_SWING_CONTACT_RATIO = [string]$SwingContactRatio
$env:NAVI_SUBCYCLE_SOURCE_ASSET = $SourceAsset
$env:NAVI_SUBCYCLE_SOURCE_COMMIT = $SourceCommit
$env:NAVI_SUBCYCLE_PHASES_JSON = $PhasesJson
$env:NAVI_SUBCYCLE_LOG_PATH = Join-Path $ProjectRoot "Local\Logs\cascadeur_extract_subcycle.txt"

if (Test-Path -LiteralPath $env:NAVI_SUBCYCLE_LOG_PATH) {
	Remove-Item -LiteralPath $env:NAVI_SUBCYCLE_LOG_PATH -Force
}

Write-Host ""
Write-Host "=== run_extract_subcycle_from_casc ===" -ForegroundColor Cyan
Write-Host "  ProjectRoot     : $ProjectRoot"
Write-Host "  CascadeurExe    : $CascadeurExe"
Write-Host "  InputCasc       : $InputCasc"
Write-Host "  scriptPath      : $scriptPath"
Write-Host "  OutputJson      : $OutputJson"
Write-Host "  SubcycleId      : $SubcycleId"
Write-Host "  Category        : $Category"
Write-Host "  Frames          : $StartFrame..$EndFrame (count=$FrameCount)"
Write-Host "  StrideM         : $StrideM"
Write-Host "  CurvatureBucket : $CurvatureBucket"
Write-Host "  TurnBucket      : $TurnBucket"
Write-Host "  LogPath         : $env:NAVI_SUBCYCLE_LOG_PATH"
Write-Host ""

$pythonCode = "exec(open(r'$scriptPath', encoding='utf-8').read())"
Write-Host "[run_extract_subcycle] invoking cascadeur.exe..." -ForegroundColor Cyan
& $CascadeurExe --run-python-code $pythonCode

Write-Host "[run_extract_subcycle] waiting 30s for Cascadeur extraction..."
Start-Sleep -Seconds 30

Write-Host ""
Write-Host "[run_extract_subcycle] post-run diagnostics" -ForegroundColor Cyan
if (Test-Path -LiteralPath $OutputJson) {
	$jsonSize = (Get-Item -LiteralPath $OutputJson).Length
	Write-Host "  output JSON written ($jsonSize bytes): $OutputJson" -ForegroundColor Green
}
else {
	Write-Host "  output JSON missing - check Cascadeur Python console/log" -ForegroundColor Yellow
}

if (Test-Path -LiteralPath $env:NAVI_SUBCYCLE_LOG_PATH) {
	$logSize = (Get-Item -LiteralPath $env:NAVI_SUBCYCLE_LOG_PATH).Length
	Write-Host "  log file written ($logSize bytes): $env:NAVI_SUBCYCLE_LOG_PATH" -ForegroundColor Green
	Write-Host ""
	Write-Host "--- log tail (last 50 lines) ---" -ForegroundColor Cyan
	Get-Content -LiteralPath $env:NAVI_SUBCYCLE_LOG_PATH -Tail 50
}
else {
	Write-Host "  log file missing - Python entry likely failed" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[run_extract_subcycle] done" -ForegroundColor Cyan
