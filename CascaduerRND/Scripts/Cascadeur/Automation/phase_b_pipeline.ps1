<#
.SYNOPSIS
GASP locomotion trajectory Phase B — end-to-end pipeline (build keys + copy to baseline + Cascadeur batch inject + auto verify + result report).

.DESCRIPTION
Single-command pipeline that runs the full Phase B sequence (신규 dev-plan
2026-05-05_gasp-locomotion-cascadeur-batch-injection-plan.md §4 ~ §5):

  Step 1. Run build_cascadeur_trajectory_keys.py inside UE5 → regenerate
          5 prototype baseline .cascadeur-keys.json (with yawKeys).
  Step 2. Copy 5 .cascadeur-keys.json to Local/trajectory-keys/.../baseline/.
  Step 3. Run inject_trajectory_keys.py BATCH mode inside Cascadeur →
          5 BasePose-derived .casc files in OutputDir.
  Step 4. Parse batch-inject-summary.json + auto verify (.casc count,
          failed ratio, yaw validation).
  Step 5. Write result report (Phase B pass/fail + next step prompt).

Failure isolation: every step gates the next. If Step 1 fails, Steps 2~5
skip with the failure recorded in the report. UE5 + Cascadeur invocations
are gated by Test-Path checks before launch.

.PARAMETER OutputDir
Cascadeur batch output directory. Default uses
.\Local\Working\inject\batch\<UTC ISO>\.

.PARAMETER InputCasc
BasePose .casc loaded for every asset. Default:
Input .casc path is required.

.PARAMETER UnrealEditorCmd
UnrealEditor-Cmd.exe path. Default UE 5.7.

.PARAMETER UnrealProject
.uproject path. Provided by NAVI_UNREAL_PROJECT or -UnrealProject.

.PARAMETER CascadeurExe
Path to cascadeur.exe.

.PARAMETER ProjectRoot
NAVI_PROJECT_ROOT.

.EXAMPLE
# Phase B end-to-end (5 prototype) with default settings
& ".\Scripts\Cascadeur\Automation\phase_b_pipeline.ps1"

.EXAMPLE
# Custom output dir
& "...\phase_b_pipeline.ps1" -OutputDir ".\Local\Working\inject\phase_b_2026-05-05\"

.NOTES
Designed for unattended execution. Both UE5 and Cascadeur invocations use
-unattended / --run-python-code so no GUI interaction is required. The
result report is written to Local/Reports/phase-b-pipeline-result.md and printed
to stdout. Subsequent yaw-unit-correction can be triggered automatically
by parsing yawValidation.unitCorrectionTriggered in the summary.
#>

param(
	[string]$OutputDir = "",

	[string]$InputCasc = "",

	[string]$UnrealEditorCmd = $env:NAVI_UNREAL_EDITOR_CMD,

	[string]$UnrealProject = $env:NAVI_UNREAL_PROJECT,

	[string]$CascadeurExe = $env:NAVI_CASCADEUR_EXE,

	[string]$ProjectRoot = "."
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($UnrealEditorCmd)) {
	throw "UnrealEditorCmd is required. Pass -UnrealEditorCmd or set NAVI_UNREAL_EDITOR_CMD."
}
if ([string]::IsNullOrWhiteSpace($UnrealProject)) {
	throw "UnrealProject is required. Pass -UnrealProject or set NAVI_UNREAL_PROJECT."
}
if ([string]::IsNullOrWhiteSpace($CascadeurExe)) {
	throw "CascadeurExe is required. Pass -CascadeurExe or set NAVI_CASCADEUR_EXE."
}
if ([string]::IsNullOrWhiteSpace($InputCasc)) {
	throw "InputCasc is required."
}

# ---------- Paths ----------

$buildScript = Join-Path $ProjectRoot "Content\Python\build_cascadeur_trajectory_keys.py"
$injectScript = Join-Path $ProjectRoot "Scripts\Cascadeur\Automation\inject_trajectory_keys.py"
$keysListFile = Join-Path $ProjectRoot "Local\trajectory-keys\baseline\prototype-keys-list.txt"
$keysSourceDir = Join-Path $ProjectRoot "Local\trajectory-keys\Actors\Heroes\00_Shared\Animations\Locomotion\Walk"
$keysBaselineDir = Join-Path $ProjectRoot "Local\trajectory-keys\baseline"
$reportPath = Join-Path $ProjectRoot "Local\Reports\phase-b-pipeline-result.md"

# Default OutputDir
if ([string]::IsNullOrWhiteSpace($OutputDir)) {
	$timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH-mm-ss")
	$OutputDir = Join-Path $ProjectRoot "Local\Working\inject\batch\$timestamp"
}

# 5 prototype 자산 목록
$prototypeAssets = @(
	"MH_M_Neutral_Walk_Loop_F",
	"MH_M_Neutral_Walk_Loop_FR",
	"MH_M_Neutral_Walk_Start_F_Rfoot",
	"MH_M_Neutral_Walk_Stop_F_Rfoot",
	"MH_M_Neutral_Walk_Turn_R_090_Rfoot"
)

# ---------- Preflight ----------

if (-not (Test-Path -LiteralPath $UnrealEditorCmd)) {
	throw "UnrealEditor-Cmd.exe not found: $UnrealEditorCmd"
}
if (-not (Test-Path -LiteralPath $UnrealProject)) {
	throw ".uproject not found: $UnrealProject"
}
if (-not (Test-Path -LiteralPath $CascadeurExe)) {
	throw "cascadeur.exe not found: $CascadeurExe"
}
if (-not (Test-Path -LiteralPath $InputCasc)) {
	throw "BasePose .casc not found: $InputCasc"
}
if (-not (Test-Path -LiteralPath $buildScript)) {
	throw "build_cascadeur_trajectory_keys.py not found: $buildScript"
}
if (-not (Test-Path -LiteralPath $injectScript)) {
	throw "inject_trajectory_keys.py not found: $injectScript"
}
if (-not (Test-Path -LiteralPath $keysListFile)) {
	throw "prototype-keys-list.txt not found: $keysListFile"
}

# Result tracking
$pipelineStart = Get-Date
$stepResults = [ordered]@{}

function Add-StepResult {
	param([string]$Step, [string]$Status, [string]$Message)
	$stepResults[$Step] = [PSCustomObject]@{
		Step = $Step
		Status = $Status
		Message = $Message
		Timestamp = (Get-Date).ToString("HH:mm:ss")
	}
}

# ---------- Banner ----------

Write-Host ""
Write-Host "===== Phase B end-to-end pipeline =====" -ForegroundColor Cyan
Write-Host "  ProjectRoot      : $ProjectRoot"
Write-Host "  BasePose         : $InputCasc"
Write-Host "  OutputDir        : $OutputDir"
Write-Host "  KeysListFile     : $keysListFile"
Write-Host "  ReportPath       : $reportPath"
Write-Host ""

# ============================================================
# Step 1. UE5: build_cascadeur_trajectory_keys.py 실행
# ============================================================

Write-Host "[Step 1/5] UE5 build_cascadeur_trajectory_keys.py ..." -ForegroundColor Cyan
$step1Start = Get-Date
try {
	& $UnrealEditorCmd $UnrealProject "-run=PythonScript" "-script=$buildScript" "-unattended" "-nosplash" 2>&1 | Out-Null
	if ($LASTEXITCODE -eq 0) {
		# yawKeys 필드 존재 확인 (5 자산)
		$verifyOk = $true
		foreach ($asset in $prototypeAssets) {
			$path = Join-Path $keysSourceDir "$asset.cascadeur-keys.json"
			if (-not (Test-Path -LiteralPath $path)) {
				$verifyOk = $false
				break
			}
			$content = Get-Content -LiteralPath $path -Raw
			if ($content -notmatch '"yawKeys"') {
				$verifyOk = $false
				break
			}
		}
		if ($verifyOk) {
			$step1Elapsed = ((Get-Date) - $step1Start).TotalSeconds
			Write-Host "  Step 1 OK ($([math]::Round($step1Elapsed, 1))s) — 5 keys.json with yawKeys" -ForegroundColor Green
			Add-StepResult "Step 1 (UE5 build keys)" "OK" "5 keys.json regenerated with yawKeys field. elapsed=$([math]::Round($step1Elapsed, 1))s"
		}
		else {
			Add-StepResult "Step 1 (UE5 build keys)" "FAIL" "yawKeys field missing in some keys.json"
			throw "Step 1 verify failed: yawKeys missing"
		}
	}
	else {
		Add-StepResult "Step 1 (UE5 build keys)" "FAIL" "UE5 exit code $LASTEXITCODE"
		throw "Step 1 UE5 failed: exit $LASTEXITCODE"
	}
}
catch {
	Add-StepResult "Step 1 (UE5 build keys)" "FAIL" "Exception: $_"
	Write-Host "  Step 1 FAILED: $_" -ForegroundColor Red
	# Skip remaining steps
	$skipRest = $true
}

# ============================================================
# Step 2. Copy 5 keys.json to baseline folder
# ============================================================

if (-not $skipRest) {
	Write-Host ""
	Write-Host "[Step 2/5] Copy 5 keys.json to baseline ..." -ForegroundColor Cyan
	$step2Start = Get-Date
	try {
		if (-not (Test-Path -LiteralPath $keysBaselineDir)) {
			New-Item -ItemType Directory -Path $keysBaselineDir -Force | Out-Null
		}
		$copiedCount = 0
		foreach ($asset in $prototypeAssets) {
			$src = Join-Path $keysSourceDir "$asset.cascadeur-keys.json"
			$dst = Join-Path $keysBaselineDir "$asset.cascadeur-keys.json"
			Copy-Item -LiteralPath $src -Destination $dst -Force
			$copiedCount++
		}
		$step2Elapsed = ((Get-Date) - $step2Start).TotalSeconds
		Write-Host "  Step 2 OK — copied $copiedCount/5 keys.json" -ForegroundColor Green
		Add-StepResult "Step 2 (Copy to baseline)" "OK" "$copiedCount keys.json copied. elapsed=$([math]::Round($step2Elapsed, 1))s"
	}
	catch {
		Add-StepResult "Step 2 (Copy to baseline)" "FAIL" "Exception: $_"
		Write-Host "  Step 2 FAILED: $_" -ForegroundColor Red
		$skipRest = $true
	}
}

# ============================================================
# Step 3. Cascadeur: batch inject (5 prototypes)
# ============================================================

if (-not $skipRest) {
	Write-Host ""
	Write-Host "[Step 3/5] Cascadeur batch inject (5 prototypes) ..." -ForegroundColor Cyan
	$step3Start = Get-Date

	# Kill zombies
	$zombies = Get-Process -Name "*cascadeur*" -ErrorAction SilentlyContinue
	if ($zombies) {
		$zombies | Stop-Process -Force
		Start-Sleep -Seconds 1
	}

	# Output dir
	if (-not (Test-Path -LiteralPath $OutputDir)) {
		New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
	}

	# Env vars (BATCH mode)
	$logPath = Join-Path $ProjectRoot "Local\Logs\cascadeur_inject_trajectory_keys.txt"
	$env:NAVI_PROJECT_ROOT = $ProjectRoot
	$env:NAVI_CASCADEUR_INPUT_CASC = $InputCasc
	$env:NAVI_CASCADEUR_BATCH_MODE = "1"
	$env:NAVI_TRAJECTORY_BATCH_KEYS_LIST = $keysListFile
	$env:NAVI_CASCADEUR_BATCH_OUTPUT_DIR = $OutputDir
	$env:NAVI_TRAJECTORY_DISCOVER = "0"
	$env:NAVI_CASCADEUR_LOG_PATH = $logPath
	Remove-Item env:NAVI_TRAJECTORY_KEYS_JSON -ErrorAction SilentlyContinue
	Remove-Item env:NAVI_CASCADEUR_OUTPUT_FBX -ErrorAction SilentlyContinue
	Remove-Item env:NAVI_CASCADEUR_WORKING_CASC -ErrorAction SilentlyContinue
	if (Test-Path -LiteralPath $logPath) {
		Remove-Item -LiteralPath $logPath -Force
	}

	# Invoke
	try {
		$pythonCode = "exec(open(r'$injectScript', encoding='utf-8').read())"
		& $CascadeurExe --run-python-code $pythonCode

		# Wait for completion (5 prototype = ~30s, polling summary file)
		$summaryPath = Join-Path $OutputDir "batch-inject-summary.json"
		$pollDeadline = (Get-Date).AddSeconds(120)
		Write-Host "  waiting for summary ..." -NoNewline
		while ((Get-Date) -lt $pollDeadline) {
			if (Test-Path -LiteralPath $summaryPath) {
				Start-Sleep -Seconds 2  # ensure write completes
				break
			}
			Start-Sleep -Seconds 3
			Write-Host "." -NoNewline
		}
		Write-Host ""

		if (-not (Test-Path -LiteralPath $summaryPath)) {
			throw "summary not generated within 120s"
		}

		$step3Elapsed = ((Get-Date) - $step3Start).TotalSeconds
		Write-Host "  Step 3 OK ($([math]::Round($step3Elapsed, 1))s) — summary written" -ForegroundColor Green
		Add-StepResult "Step 3 (Cascadeur batch)" "OK" "summary written. elapsed=$([math]::Round($step3Elapsed, 1))s"
	}
	catch {
		Add-StepResult "Step 3 (Cascadeur batch)" "FAIL" "Exception: $_"
		Write-Host "  Step 3 FAILED: $_" -ForegroundColor Red
		$skipRest = $true
	}
}

# ============================================================
# Step 4. Parse summary + auto verify
# ============================================================

$summaryData = $null
if (-not $skipRest) {
	Write-Host ""
	Write-Host "[Step 4/5] Parse summary + auto verify ..." -ForegroundColor Cyan
	try {
		$summaryPath = Join-Path $OutputDir "batch-inject-summary.json"
		$summaryData = Get-Content -LiteralPath $summaryPath -Raw | ConvertFrom-Json

		$verifyMessages = @()
		$verifyOk = $true

		# .casc 5/5 산출 확인
		$cascCount = (Get-ChildItem -LiteralPath $OutputDir -Filter "*.casc" -ErrorAction SilentlyContinue).Count
		if ($cascCount -ne 5) {
			$verifyOk = $false
			$verifyMessages += ".casc count: $cascCount/5 (FAIL)"
		}
		else {
			$verifyMessages += ".casc count: 5/5 (OK)"
		}

		# successCount = 5 / failedCount = 0
		if ($summaryData.successCount -ne 5) {
			$verifyOk = $false
			$verifyMessages += "successCount: $($summaryData.successCount)/5 (FAIL)"
		}
		else {
			$verifyMessages += "successCount: 5/5 (OK)"
		}
		if ($summaryData.failedCount -gt 0) {
			$verifyOk = $false
			$verifyMessages += "failedCount: $($summaryData.failedCount) (FAIL)"
		}

		# yaw validation
		$yawPassed = $summaryData.yawValidation.passedCount
		$yawMaxDiff = $summaryData.yawValidation.maxDiffDeg
		$unitCorrection = $summaryData.yawValidation.unitCorrectionTriggered
		if ($unitCorrection) {
			$verifyOk = $false
			$verifyMessages += "yaw unit correction triggered: maxDiff=$yawMaxDiff deg (FAIL — radians ↔ degrees mismatch suspected)"
		}
		elseif ($yawPassed -lt 5) {
			$verifyOk = $false
			$verifyMessages += "yaw validation: $yawPassed/5 passed, maxDiff=$yawMaxDiff (PARTIAL FAIL)"
		}
		else {
			$verifyMessages += "yaw validation: 5/5 passed (max diff=$yawMaxDiff deg, threshold=1.0 deg) (OK)"
		}

		if ($verifyOk) {
			Write-Host "  Step 4 OK — all checks passed" -ForegroundColor Green
			foreach ($msg in $verifyMessages) {
				Write-Host "    - $msg" -ForegroundColor Green
			}
			Add-StepResult "Step 4 (Auto verify)" "OK" ($verifyMessages -join " / ")
		}
		else {
			Write-Host "  Step 4 FAIL — checks:" -ForegroundColor Yellow
			foreach ($msg in $verifyMessages) {
				Write-Host "    - $msg" -ForegroundColor Yellow
			}
			Add-StepResult "Step 4 (Auto verify)" "FAIL" ($verifyMessages -join " / ")
		}
	}
	catch {
		Add-StepResult "Step 4 (Auto verify)" "FAIL" "Exception: $_"
		Write-Host "  Step 4 FAILED: $_" -ForegroundColor Red
	}
}

# ============================================================
# Step 5. Result report
# ============================================================

Write-Host ""
Write-Host "[Step 5/5] Result report ..." -ForegroundColor Cyan
$pipelineElapsed = ((Get-Date) - $pipelineStart).TotalSeconds

$reportLines = @()
$reportLines += "# Phase B end-to-end pipeline result"
$reportLines += ""
$reportLines += "- timestamp: $((Get-Date).ToString('o'))"
$reportLines += "- elapsed: $([math]::Round($pipelineElapsed, 1))s"
$reportLines += "- BasePose: $InputCasc"
$reportLines += "- OutputDir: $OutputDir"
$reportLines += "- KeysList: $keysListFile"
$reportLines += ""
$reportLines += "## Step results"
$reportLines += ""
$reportLines += "| Step | Status | Message |"
$reportLines += "|------|--------|---------|"
foreach ($step in $stepResults.Values) {
	$reportLines += "| $($step.Step) | $($step.Status) | $($step.Message) |"
}
$reportLines += ""

# Phase B 통과 판정
$allOk = ($stepResults.Values | Where-Object { $_.Status -ne "OK" }).Count -eq 0
if ($allOk) {
	$reportLines += "## Phase B 통과 — Phase C (555 자산 batch) 진입 가능"
}
else {
	$reportLines += "## Phase B 미통과 — 실패 단계 검토 후 재실행 필요"
}

if ($summaryData) {
	$reportLines += ""
	$reportLines += "## Cascadeur batch summary"
	$reportLines += ""
	$reportLines += "- successCount: $($summaryData.successCount)/$($summaryData.totalAssets)"
	$reportLines += "- failedCount: $($summaryData.failedCount)"
	$reportLines += "- failedRatio: $($summaryData.failedRatio)"
	$reportLines += "- elapsedSec: $($summaryData.elapsedSec)s"
	$reportLines += "- avgSecPerAsset: $($summaryData.avgSecPerAsset)s"
	$reportLines += ""
	$reportLines += "### yaw validation"
	$reportLines += ""
	$reportLines += "- passedCount: $($summaryData.yawValidation.passedCount)/$($summaryData.successCount)"
	$reportLines += "- maxDiffDeg: $($summaryData.yawValidation.maxDiffDeg) (threshold 1.0 deg)"
	$reportLines += "- unitCorrectionTriggered: $($summaryData.yawValidation.unitCorrectionTriggered)"

	if ($summaryData.success) {
		$reportLines += ""
		$reportLines += "### Per-asset yaw"
		$reportLines += ""
		$reportLines += "| Asset | keyCount | yawKeyCount | yaw expected | yaw actual | yaw diff |"
		$reportLines += "|-------|----------|-------------|--------------|------------|----------|"
		foreach ($s in $summaryData.success) {
			$assetName = ($s.asset -split "/")[-1]
			$yawV = $s.yawValidation
			if ($yawV) {
				$reportLines += "| $assetName | $($s.keyCount) | $($s.yawKeyCount) | $($yawV.expectedDeg) deg | $($yawV.actualDeg) deg | $($yawV.diffDeg) deg |"
			}
			else {
				$reportLines += "| $assetName | $($s.keyCount) | $($s.yawKeyCount) | (no yaw validation) | - | - |"
			}
		}
	}
}

$reportContent = $reportLines -join "`n"
$reportDir = Split-Path -Parent $reportPath
if (-not (Test-Path -LiteralPath $reportDir)) {
	New-Item -ItemType Directory -Path $reportDir -Force | Out-Null
}
$reportContent | Out-File -LiteralPath $reportPath -Encoding utf8 -Force

Write-Host "  Report: $reportPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "===== pipeline complete (elapsed $([math]::Round($pipelineElapsed, 1))s) =====" -ForegroundColor Cyan
Write-Host ""
Write-Host "--- report ---" -ForegroundColor Cyan
Write-Host $reportContent
