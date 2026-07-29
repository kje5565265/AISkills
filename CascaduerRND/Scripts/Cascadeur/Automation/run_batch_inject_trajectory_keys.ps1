<#
.SYNOPSIS
GASP locomotion trajectory Phase 5 batch - run inject_trajectory_keys.py in BATCH mode
inside Cascadeur. Injects N assets sequentially in a single Cascadeur boot.

.DESCRIPTION
PowerShell wrapper that sets BATCH-mode environment variables and invokes
cascadeur.exe --run-python-code on inject_trajectory_keys.py. Each asset:
  1. Loads BasePose .casc
  2. Injects position + yaw keys from <asset>.cascadeur-keys.json
  3. Saves working .casc to OutputDir/<asset>.casc
  4. Continues to next asset (failures isolated, batch keeps going)

Failure isolation policy = operations plan §5.5 (5% threshold warning).

.PARAMETER KeysListFile
Text file with one .cascadeur-keys.json absolute path per line. Lines starting
with # are comments. Required.

.PARAMETER OutputDir
Directory to save N working .casc files. Default:
.\Local\Working\inject\batch\<UTC ISO timestamp>\

.PARAMETER InputCasc
BasePose .casc loaded for every asset. Required.

.PARAMETER CascadeurExe
Path to cascadeur.exe.

.PARAMETER ProjectRoot
NAVI_PROJECT_ROOT.

.EXAMPLE
# 5 prototype batch
& ".\Scripts\Cascadeur\Automation\run_batch_inject_trajectory_keys.ps1" -KeysListFile ".\Local\trajectory-keys\prototype-keys-list.txt" -InputCasc ".\private_defaultFiles\BasePose.casc"

.EXAMPLE
# 555 asset batch with explicit output dir
& "...\run_batch_inject_trajectory_keys.ps1" -KeysListFile "...\555-keys-list.txt" -OutputDir ".\Local\Working\inject\batch_555_2026-05-15\"

.NOTES
Reads inject_trajectory_keys.py BATCH branch (NAVI_CASCADEUR_BATCH_MODE=1).
The script does not validate keys.json schema before invocation - validation
happens inside Cascadeur (per-asset), failures isolated to failed list.
#>

param(
	[Parameter(Mandatory=$true)]
	[string]$KeysListFile,

	[string]$OutputDir = "",

	[string]$InputCasc = "",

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

# ---------- Preflight checks ----------

if (-not (Test-Path -LiteralPath $CascadeurExe)) {
	throw "cascadeur.exe not found: $CascadeurExe"
}

if (-not (Test-Path -LiteralPath $InputCasc)) {
	throw "BasePose .casc not found: $InputCasc"
}

if (-not (Test-Path -LiteralPath $KeysListFile)) {
	throw "KeysListFile not found: $KeysListFile"
}

$scriptPath = Join-Path $ProjectRoot "Scripts\Cascadeur\Automation\inject_trajectory_keys.py"
if (-not (Test-Path -LiteralPath $scriptPath)) {
	throw "inject_trajectory_keys.py not found: $scriptPath"
}

# Default OutputDir = .\Local\Working\inject\batch\<UTC ISO timestamp>\
if ([string]::IsNullOrWhiteSpace($OutputDir)) {
	$timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH-mm-ss")
	$OutputDir = Join-Path $ProjectRoot "Local\Working\inject\batch\$timestamp"
}
if (-not (Test-Path -LiteralPath $OutputDir)) {
	New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
}

# ---------- Kill zombie cascadeur processes ----------

$beforeProcs = Get-Process -Name "*cascadeur*" -ErrorAction SilentlyContinue
if ($beforeProcs) {
	Write-Host "[run_batch_inject] killing $($beforeProcs.Count) zombie cascadeur process(es)..." -ForegroundColor Yellow
	$beforeProcs | Stop-Process -Force
	Start-Sleep -Seconds 1
}

# ---------- Environment variables (BATCH mode) ----------

$env:NAVI_PROJECT_ROOT = $ProjectRoot
$env:NAVI_CASCADEUR_INPUT_CASC = $InputCasc
$env:NAVI_CASCADEUR_BATCH_MODE = "1"
$env:NAVI_TRAJECTORY_BATCH_KEYS_LIST = $KeysListFile
$env:NAVI_CASCADEUR_BATCH_OUTPUT_DIR = $OutputDir
$env:NAVI_TRAJECTORY_DISCOVER = "0"

# Single-mode envs cleared
Remove-Item env:NAVI_TRAJECTORY_KEYS_JSON -ErrorAction SilentlyContinue
Remove-Item env:NAVI_CASCADEUR_OUTPUT_FBX -ErrorAction SilentlyContinue
Remove-Item env:NAVI_CASCADEUR_WORKING_CASC -ErrorAction SilentlyContinue
Remove-Item env:NAVI_TRANSFORM_POSITION_PROPERTY -ErrorAction SilentlyContinue

$logPath = Join-Path $ProjectRoot "Local\Logs\cascadeur_inject_trajectory_keys.txt"
$env:NAVI_CASCADEUR_LOG_PATH = $logPath
if (Test-Path -LiteralPath $logPath) {
	Remove-Item -LiteralPath $logPath -Force
}

# ---------- Print run banner ----------

$assetCount = (Get-Content -LiteralPath $KeysListFile | Where-Object { $_.Trim() -and -not $_.Trim().StartsWith("#") }).Count

Write-Host ""
Write-Host "=== run_batch_inject_trajectory_keys ===" -ForegroundColor Cyan
Write-Host "  ProjectRoot      : $ProjectRoot"
Write-Host "  CascadeurExe     : $CascadeurExe"
Write-Host "  BasePose         : $InputCasc"
Write-Host "  KeysListFile     : $KeysListFile"
Write-Host "  AssetCount       : $assetCount"
Write-Host "  OutputDir        : $OutputDir"
Write-Host "  scriptPath       : $scriptPath"
Write-Host "  LogPath          : $logPath"
Write-Host ""

# Estimated time: ~10s boot + ~12s/asset
$estimatedMinutes = [math]::Round((10 + 12 * $assetCount) / 60, 1)
Write-Host "  Estimated time   : ~$estimatedMinutes minutes" -ForegroundColor Green
Write-Host ""

# ---------- Invoke cascadeur.exe ----------

$pythonCode = "exec(open(r'$scriptPath', encoding='utf-8').read())"
Write-Host "[run_batch_inject] invoking cascadeur.exe..." -ForegroundColor Cyan
& $CascadeurExe --run-python-code $pythonCode

# ---------- Post-run diagnostics ----------

# Wait for batch completion. Estimated time + 30s safety margin.
$waitSec = [math]::Max(60, 12 * $assetCount + 30)
Write-Host "[run_batch_inject] waiting ${waitSec}s for batch execution..."
Start-Sleep -Seconds $waitSec

$afterProcs = Get-Process -Name "*cascadeur*" -ErrorAction SilentlyContinue
Write-Host ""
Write-Host "[run_batch_inject] post-run diagnostics" -ForegroundColor Cyan
if ($afterProcs) {
	Write-Host "  cascadeur still running: $($afterProcs.Count) process(es) (PID: $($afterProcs.Id -join ', '))" -ForegroundColor Yellow
	Write-Host "  (batch may still be processing — re-check log/summary later)"
}
else {
	Write-Host "  cascadeur exited" -ForegroundColor Green
}

# Summary file check
$summaryPath = Join-Path $OutputDir "batch-inject-summary.json"
if (Test-Path -LiteralPath $summaryPath) {
	$summarySize = (Get-Item -LiteralPath $summaryPath).Length
	Write-Host "  summary written ($summarySize bytes): $summaryPath" -ForegroundColor Green
	Write-Host ""
	Write-Host "--- summary content ---" -ForegroundColor Cyan
	Get-Content -LiteralPath $summaryPath | Select-Object -First 25
}
else {
	Write-Host "  summary missing — batch may have failed early or still running" -ForegroundColor Yellow
}

# Output dir listing
$outputCascCount = (Get-ChildItem -LiteralPath $OutputDir -Filter "*.casc" -ErrorAction SilentlyContinue).Count
Write-Host ""
Write-Host "  output .casc count: $outputCascCount / $assetCount" -ForegroundColor Cyan

if (Test-Path -LiteralPath $logPath) {
	$logSize = (Get-Item -LiteralPath $logPath).Length
	Write-Host "  log file ($logSize bytes): $logPath" -ForegroundColor Cyan
	Write-Host ""
	Write-Host "--- log tail (last 60 lines) ---" -ForegroundColor Cyan
	Get-Content -LiteralPath $logPath -Tail 60
}

Write-Host ""
Write-Host "[run_batch_inject] done" -ForegroundColor Cyan
