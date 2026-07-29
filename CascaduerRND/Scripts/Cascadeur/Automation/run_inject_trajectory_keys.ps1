<#
.SYNOPSIS
GASP locomotion trajectory Phase 5 - run inject_trajectory_keys.py inside Cascadeur.

.DESCRIPTION
PowerShell wrapper that avoids markdown auto-link / wildcard / argument parsing
collisions when copying commands from chat. Sets environment variables, kills
zombie cascadeur processes, invokes cascadeur.exe --run-python-code, then runs
post-execution diagnostics (process state + log file tail + FBX file check).

Three modes are supported:
  - Discover : dump entry points / property names dynamically (Step 1)
  - Inject   : push frame keys into the Cascadeur scene (Step 2 sanity check, no FBX export)
  - Export   : Inject + FBX export (Step 3 round-trip integrity check)

.PARAMETER Mode
One of Discover / Inject / Export. Default: Discover.

.PARAMETER TrajectoryKeysJson
Absolute path to a .cascadeur-keys.json. Required for Inject / Export modes.

.PARAMETER OutputFbx
FBX export path. Required for Export mode.

.PARAMETER InputCasc
Path to the source .casc scene. Required.

.PARAMETER PositionPropertyOverride
Override for NAVI_TRANSFORM_POSITION_PROPERTY (used after Discovery confirms the property).

.PARAMETER CascadeurExe
Path to cascadeur.exe.

.PARAMETER ProjectRoot
NAVI_PROJECT_ROOT.

.EXAMPLE
# Step 1 - Discovery (one-shot)
& ".\Scripts\Cascadeur\Automation\run_inject_trajectory_keys.ps1" -Mode Discover -InputCasc ".\private_defaultFiles\BasePose.casc"

.EXAMPLE
# Step 2 - Sanity check Inject (Loop_FR)
& "...\run_inject_trajectory_keys.ps1" -Mode Inject -TrajectoryKeysJson ".\Local\trajectory-keys\MH_M_Neutral_Walk_Loop_FR.cascadeur-keys.json"

.EXAMPLE
# Step 3 - Inject + FBX export
& "...\run_inject_trajectory_keys.ps1" -Mode Export -TrajectoryKeysJson "...\MH_M_Neutral_Walk_Loop_FR.cascadeur-keys.json" -OutputFbx ".\FBX_for_Cascader\MH_M_Neutral_Walk_Loop_FR_injected.fbx"

.NOTES
All comments and Write-Host messages are kept ASCII / English so that Windows
PowerShell 5.1 (which reads .ps1 as cp949 on Korean Windows when no BOM is
present) parses the file without UnicodeEncodeError.
#>

param(
	[ValidateSet("Discover", "Inject", "Export")]
	[string]$Mode = "Discover",

	[string]$TrajectoryKeysJson = "",

	[string]$OutputFbx = "",

	[string]$InputCasc = "",

	[string]$PositionPropertyOverride = "",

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
	throw "input .casc not found: $InputCasc"
}

$scriptPath = Join-Path $ProjectRoot "Scripts\Cascadeur\Automation\inject_trajectory_keys.py"
if (-not (Test-Path -LiteralPath $scriptPath)) {
	throw "inject_trajectory_keys.py not found: $scriptPath"
}

# Mode-specific argument validation
switch ($Mode) {
	"Discover" {
		# no extra arguments required
	}
	"Inject" {
		if ([string]::IsNullOrWhiteSpace($TrajectoryKeysJson)) {
			throw "Inject mode requires -TrajectoryKeysJson"
		}
		if (-not (Test-Path -LiteralPath $TrajectoryKeysJson)) {
			throw "trajectory keys JSON not found: $TrajectoryKeysJson"
		}
	}
	"Export" {
		if ([string]::IsNullOrWhiteSpace($TrajectoryKeysJson)) {
			throw "Export mode requires -TrajectoryKeysJson"
		}
		if (-not (Test-Path -LiteralPath $TrajectoryKeysJson)) {
			throw "trajectory keys JSON not found: $TrajectoryKeysJson"
		}
		if ([string]::IsNullOrWhiteSpace($OutputFbx)) {
			throw "Export mode requires -OutputFbx"
		}
		# Ensure output directory exists
		$outputDir = Split-Path -Parent $OutputFbx
		if (-not [string]::IsNullOrWhiteSpace($outputDir) -and -not (Test-Path -LiteralPath $outputDir)) {
			New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
		}
	}
}

# ---------- Kill zombie cascadeur processes ----------

$beforeProcs = Get-Process -Name "*cascadeur*" -ErrorAction SilentlyContinue
if ($beforeProcs) {
	Write-Host "[run_inject] killing $($beforeProcs.Count) zombie cascadeur process(es)..." -ForegroundColor Yellow
	$beforeProcs | Stop-Process -Force
	Start-Sleep -Seconds 1
}

# ---------- Environment variables ----------

$env:NAVI_PROJECT_ROOT = $ProjectRoot
$env:NAVI_CASCADEUR_INPUT_CASC = $InputCasc
$env:NAVI_CASCADEUR_LOG_PATH = Join-Path $ProjectRoot "Local\Logs\cascadeur_inject_trajectory_keys.txt"

if ($Mode -eq "Discover") {
	$env:NAVI_TRAJECTORY_DISCOVER = "1"
	# Discover mode does not need keys json / fbx
	Remove-Item env:NAVI_TRAJECTORY_KEYS_JSON -ErrorAction SilentlyContinue
	Remove-Item env:NAVI_CASCADEUR_OUTPUT_FBX -ErrorAction SilentlyContinue
}
else {
	$env:NAVI_TRAJECTORY_DISCOVER = "0"
	$env:NAVI_TRAJECTORY_KEYS_JSON = $TrajectoryKeysJson

	if ($Mode -eq "Export") {
		$env:NAVI_CASCADEUR_OUTPUT_FBX = $OutputFbx
	}
	else {
		Remove-Item env:NAVI_CASCADEUR_OUTPUT_FBX -ErrorAction SilentlyContinue
	}
}

if (-not [string]::IsNullOrWhiteSpace($PositionPropertyOverride)) {
	$env:NAVI_TRANSFORM_POSITION_PROPERTY = $PositionPropertyOverride
}
else {
	Remove-Item env:NAVI_TRANSFORM_POSITION_PROPERTY -ErrorAction SilentlyContinue
}

# Reset prior log (the Python script also clears it on first _log(), but
# resetting here keeps the post-run tail clean even if the Python entry fails).
if (Test-Path -LiteralPath $env:NAVI_CASCADEUR_LOG_PATH) {
	Remove-Item -LiteralPath $env:NAVI_CASCADEUR_LOG_PATH -Force
}

# ---------- Print run banner ----------

Write-Host ""
Write-Host "=== run_inject_trajectory_keys ===" -ForegroundColor Cyan
Write-Host "  Mode             : $Mode"
Write-Host "  ProjectRoot      : $ProjectRoot"
Write-Host "  CascadeurExe     : $CascadeurExe"
Write-Host "  InputCasc        : $InputCasc"
Write-Host "  scriptPath       : $scriptPath"
if ($Mode -ne "Discover") {
	Write-Host "  TrajectoryKeys   : $TrajectoryKeysJson"
}
if ($Mode -eq "Export") {
	Write-Host "  OutputFbx        : $OutputFbx"
}
Write-Host "  LogPath          : $env:NAVI_CASCADEUR_LOG_PATH"
if (-not [string]::IsNullOrWhiteSpace($PositionPropertyOverride)) {
	Write-Host "  PropertyOverride : $PositionPropertyOverride"
}
Write-Host ""

# ---------- Invoke cascadeur.exe ----------

# --run-python-code + exec(open(...).read()) pattern (validated by
# run_cascadeur_to_ue_anim_pipeline.ps1:63).
$pythonCode = "exec(open(r'$scriptPath', encoding='utf-8').read())"
Write-Host "[run_inject] invoking cascadeur.exe..." -ForegroundColor Cyan
& $CascadeurExe --run-python-code $pythonCode

# ---------- Post-run diagnostics ----------

# Cascadeur runs detached and stdout is not piped back; wait briefly,
# then inspect process state + log file.
Start-Sleep -Seconds 3

$afterProcs = Get-Process -Name "*cascadeur*" -ErrorAction SilentlyContinue
Write-Host ""
Write-Host "[run_inject] post-run diagnostics" -ForegroundColor Cyan
if ($afterProcs) {
	Write-Host "  cascadeur running: $($afterProcs.Count) process(es) (PID: $($afterProcs.Id -join ', '))" -ForegroundColor Green
}
else {
	Write-Host "  cascadeur not running - already exited or option not recognized" -ForegroundColor Yellow
}

if (Test-Path -LiteralPath $env:NAVI_CASCADEUR_LOG_PATH) {
	$logSize = (Get-Item -LiteralPath $env:NAVI_CASCADEUR_LOG_PATH).Length
	Write-Host "  log file written ($logSize bytes): $env:NAVI_CASCADEUR_LOG_PATH" -ForegroundColor Green
	Write-Host ""
	Write-Host "--- log tail (last 50 lines) ---" -ForegroundColor Cyan
	Get-Content -LiteralPath $env:NAVI_CASCADEUR_LOG_PATH -Tail 50
}
else {
	Write-Host "  log file missing - Python entry likely failed" -ForegroundColor Yellow
	Write-Host "  (if Cascadeur GUI is up, check its Python console output)"
}

if ($Mode -eq "Export") {
	Start-Sleep -Seconds 2
	if (Test-Path -LiteralPath $OutputFbx) {
		$fbxSize = (Get-Item -LiteralPath $OutputFbx).Length
		Write-Host ""
		Write-Host "  FBX written ($fbxSize bytes): $OutputFbx" -ForegroundColor Green
	}
	else {
		Write-Host ""
		Write-Host "  FBX missing - Cascadeur may still be processing (re-check shortly)" -ForegroundColor Yellow
	}
}

Write-Host ""
Write-Host "[run_inject] done" -ForegroundColor Cyan
