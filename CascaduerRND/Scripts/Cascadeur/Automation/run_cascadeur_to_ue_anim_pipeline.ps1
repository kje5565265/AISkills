param(
	[string]$InputCasc = ".\Ho_BasePose_Final_002_new.casc",
	[string]$OutputName = "Ho_BasePose_Final_002_new_rootmotion_baked",
	[string]$DestPath = "/Game/_Test/Cascadeur/Ho",
	[string]$SkeletonPath = "/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final",
	# Compatibility parameter. Preview mesh changes are intentionally not handled in post-processing.
	[string]$PreviewMeshPath = "/Game/MetaHumans/Ho_20260406/SKM_Ho_Body_Final",
	[string]$MotionSourceName = "pelvis",
	[int]$StartFrame = 0,
	[int]$EndFrame = 60,
	[bool]$IncludeZ = $false,
	[bool]$IncludeLateralSway = $false,
	[ValidateSet("Projected", "FullPath", "SmoothCurve", "KeySpline", "PathAware")]
	[string]$BakePathMode = "PathAware",
	[bool]$KeepPelvisWorld = $false,
	[double]$SmoothCurveStrength = 1.0,
	[string]$PathKeyFrames = "",
	[bool]$EnableRootMotion = $false,
	[bool]$ForceRootLock = $false,
	[string]$OutputFbxDir = ".\FBX_for_Cascader",
	[string]$ProjectRoot = ".",
	[string]$CascadeurExe = $env:NAVI_CASCADEUR_EXE,
	[string]$UeMcpUrl = "http://127.0.0.1:3000"
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($CascadeurExe)) {
	$CascadeurExe = "cascadeur.exe"
}

if ([string]::IsNullOrWhiteSpace($OutputFbxDir)) {
	$OutputFbxDir = ".\FBX_for_Cascader"
}

if (-not (Test-Path -LiteralPath $OutputFbxDir)) {
	New-Item -ItemType Directory -Path $OutputFbxDir | Out-Null
}

$outputFbx = Join-Path $OutputFbxDir "$OutputName.fbx"
$logPath = Join-Path $ProjectRoot "Local\Logs\cascadeur_$OutputName.txt"
$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$bakeScript = Join-Path $scriptRoot "bake_root_motion_from_pelvis.py"
$finalizeScript = Join-Path $scriptRoot "finalize_imported_anim_sequence.py"
$animPath = "$DestPath/$OutputName"

function Invoke-CascadeurAndWaitForFile {
	param(
		[string]$ExePath,
		[string]$PythonScript,
		[string]$ExpectedPath,
		[int]$TimeoutSeconds = 180
	)

	if (Test-Path -LiteralPath $ExpectedPath) {
		Remove-Item -LiteralPath $ExpectedPath -Force
	}

	$beforeIds = @(Get-Process | Where-Object { $_.ProcessName -like "*cascadeur*" } | Select-Object -ExpandProperty Id)
	& $ExePath --run-python-code "exec(open(r'$PythonScript', encoding='utf-8').read())"
	$newIds = @(Get-Process | Where-Object { $_.ProcessName -like "*cascadeur*" -and $beforeIds -notcontains $_.Id } | Select-Object -ExpandProperty Id)
	$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
	while (-not (Test-Path -LiteralPath $ExpectedPath)) {
		if ((Get-Date) -gt $deadline) {
			foreach ($processId in $newIds) {
				Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
			}
			throw "Expected file was not created: $ExpectedPath"
		}
		Start-Sleep -Milliseconds 500
	}

	Start-Sleep -Milliseconds 500
	foreach ($processId in $newIds) {
		Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
	}
}

try {
	Invoke-WebRequest -Uri "$UeMcpUrl/mcp/tools" -UseBasicParsing -TimeoutSec 3 | Out-Null
} catch {
	throw "UE MCP Toolkit is not reachable at $UeMcpUrl. Open Unreal Editor with the toolkit enabled, then run this script again."
}

$env:NAVI_PROJECT_ROOT = $ProjectRoot
$env:NAVI_CASCADEUR_INPUT_CASC = $InputCasc
$env:NAVI_CASCADEUR_OUTPUT_FBX = $outputFbx
$env:NAVI_CASCADEUR_LOG_PATH = $logPath
$env:NAVI_CASCADEUR_MOTION_SOURCE_NAME = $MotionSourceName
$env:NAVI_CASCADEUR_START_FRAME = [string]$StartFrame
$env:NAVI_CASCADEUR_END_FRAME = [string]$EndFrame
$env:NAVI_CASCADEUR_INCLUDE_Z = $(if ($IncludeZ) { "1" } else { "0" })
$env:NAVI_CASCADEUR_INCLUDE_LATERAL_SWAY = $(if ($IncludeLateralSway) { "1" } else { "0" })
$env:NAVI_CASCADEUR_BAKE_PATH_MODE = $BakePathMode
$env:NAVI_CASCADEUR_KEEP_PELVIS_WORLD = $(if ($KeepPelvisWorld) { "1" } else { "0" })
$env:NAVI_CASCADEUR_SMOOTH_CURVE_STRENGTH = [string]$SmoothCurveStrength
$env:NAVI_CASCADEUR_PATH_KEY_FRAMES = $PathKeyFrames

Write-Host "[CascadeurPipeline] Bake root motion in Cascadeur"
Invoke-CascadeurAndWaitForFile -ExePath $CascadeurExe -PythonScript $bakeScript -ExpectedPath $outputFbx -TimeoutSeconds 180

Write-Host "[CascadeurPipeline] Import FBX to UE: $animPath"
$importBody = @{
	operation = "import"
	fbx_path = $outputFbx.Replace("\", "/")
	dest_path = $DestPath
	mesh_type = "animation"
	skeleton_path = $SkeletonPath
	import_animations = $true
	import_materials = $false
	import_textures = $false
} | ConvertTo-Json

Invoke-WebRequest -Uri "$UeMcpUrl/mcp/tool/asset_import" -Method Post -ContentType "application/json" -Body $importBody -UseBasicParsing | Out-Null

Write-Host "[CascadeurPipeline] Finalize UE AnimSequence"
$script = Get-Content -Path $finalizeScript -Raw
$prefix = @"
# @UnrealClaude Script
# @Description: Finalize Cascadeur imported animation sequence
import os
os.environ["NAVI_UE_ANIM_PATH"] = "$animPath"
os.environ["NAVI_UE_ENABLE_ROOT_MOTION"] = "$(if ($EnableRootMotion) { "1" } else { "0" })"
os.environ["NAVI_UE_FORCE_ROOT_LOCK"] = "$(if ($ForceRootLock) { "1" } else { "0" })"
os.environ["NAVI_UE_LOG_PREFIX"] = "CascadeurPipelineFinalize"
"@

$executeBody = @{
	script_type = "python"
	script_content = $prefix + "`n" + $script
	description = "Finalize Cascadeur imported animation sequence"
} | ConvertTo-Json -Depth 4

$executeResult = Invoke-WebRequest -Uri "$UeMcpUrl/mcp/tool/execute_script" -Method Post -ContentType "application/json" -Body $executeBody -UseBasicParsing | ConvertFrom-Json
$taskId = $executeResult.data.task_id

while ($true) {
	Start-Sleep -Milliseconds 500
	$statusBody = @{ task_id = $taskId } | ConvertTo-Json
	$status = Invoke-WebRequest -Uri "$UeMcpUrl/mcp/tool/task_status" -Method Post -ContentType "application/json" -Body $statusBody -UseBasicParsing | ConvertFrom-Json
	if ($status.data.status -eq "completed") {
		break
	}
	if ($status.data.status -eq "failed") {
		throw "Finalize task failed: $taskId"
	}
}

$resultBody = @{ task_id = $taskId } | ConvertTo-Json
$result = Invoke-WebRequest -Uri "$UeMcpUrl/mcp/tool/task_result" -Method Post -ContentType "application/json" -Body $resultBody -UseBasicParsing | ConvertFrom-Json
Write-Host $result.data.data.output
Write-Host "[CascadeurPipeline] Done: $animPath"
Write-Host "[CascadeurPipeline] Unreal Editor remains open for review."
