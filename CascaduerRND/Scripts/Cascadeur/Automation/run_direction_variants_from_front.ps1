param(
	[string]$InputCasc,
	[string]$BaseName = "",
	[ValidateSet("root", "inplace")]
	[string]$Mode = "root",
	[string[]]$Directions = @("F", "FR", "R", "BR", "B", "BL", "L", "FL"),
	[string]$RotationKeyFrames = "20",
	[ValidateSet("Progressive", "Target")]
	[string]$RotationKeyMode = "Target",
	[string]$CascadeurAnimDir = ".",
	[string]$OutputFbxDir = ".\FBX_for_Cascader",
	[string]$DestPath = "/Game/_Test/Cascadeur/Ho",
	[string]$SkeletonPath = "/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final",
	# Compatibility parameter. Preview mesh changes are intentionally not handled in the child pipeline.
	[string]$PreviewMeshPath = "/Game/MetaHumans/Ho_20260406/SKM_Ho_Body_Final",
	[int]$StartFrame = 0,
	[int]$EndFrame = 60,
	[string]$ProjectRoot = ".",
	[string]$CascadeurExe = $env:NAVI_CASCADEUR_EXE,
	[string]$UeMcpUrl = "http://127.0.0.1:3000"
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($CascadeurExe)) {
	$CascadeurExe = "cascadeur.exe"
}

if ([string]::IsNullOrWhiteSpace($InputCasc)) {
	throw "InputCasc is required."
}

if (-not (Test-Path -LiteralPath $InputCasc)) {
	throw "InputCasc was not found: $InputCasc"
}

if ([string]::IsNullOrWhiteSpace($BaseName)) {
	$BaseName = [System.IO.Path]::GetFileNameWithoutExtension($InputCasc)
}

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$directionScript = Join-Path $scriptRoot "create_direction_from_front_com.py"
$pipelineScript = Join-Path $scriptRoot "run_cascadeur_to_ue_anim_pipeline.ps1"

New-Item -ItemType Directory -Force -Path $CascadeurAnimDir | Out-Null
New-Item -ItemType Directory -Force -Path $OutputFbxDir | Out-Null

function Invoke-CascadeurAndWaitForFile {
	param(
		[string]$ExePath,
		[string]$PythonScript,
		[string]$ExpectedPath,
		[int]$TimeoutSeconds = 120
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

function Invoke-CascadeurAndWaitForLog {
	param(
		[string]$ExePath,
		[string]$PythonScript,
		[string]$ExpectedPath,
		[string]$LogPath,
		[string]$DonePattern,
		[int]$TimeoutSeconds = 120
	)

	if (Test-Path -LiteralPath $ExpectedPath) {
		Remove-Item -LiteralPath $ExpectedPath -Force
	}

	if (Test-Path -LiteralPath $LogPath) {
		Remove-Item -LiteralPath $LogPath -Force
	}

	$beforeIds = @(Get-Process | Where-Object { $_.ProcessName -like "*cascadeur*" } | Select-Object -ExpandProperty Id)
	& $ExePath --run-python-code "exec(open(r'$PythonScript', encoding='utf-8').read())"
	$newIds = @(Get-Process | Where-Object { $_.ProcessName -like "*cascadeur*" -and $beforeIds -notcontains $_.Id } | Select-Object -ExpandProperty Id)
	$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
	while ($true) {
		if ((Test-Path -LiteralPath $LogPath) -and (Select-String -Path $LogPath -Pattern $DonePattern -Quiet)) {
			break
		}
		if ((Get-Date) -gt $deadline) {
			foreach ($processId in $newIds) {
				Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
			}
			throw "Expected log pattern was not found: $DonePattern in $LogPath"
		}
		Start-Sleep -Milliseconds 500
	}

	if (-not (Test-Path -LiteralPath $ExpectedPath)) {
		foreach ($processId in $newIds) {
			Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
		}
		throw "Expected file was not created: $ExpectedPath"
	}

	Start-Sleep -Milliseconds 500
	foreach ($processId in $newIds) {
		Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
	}
}

$created = @()

foreach ($direction in $Directions) {
	$outputName = "${BaseName}_${Mode}_${direction}"
	$outputCasc = Join-Path $CascadeurAnimDir "$outputName.casc"
	$outputFbx = Join-Path $OutputFbxDir "$outputName.fbx"

	Write-Host "[DirectionVariants] Create CASC: $outputName"
	$env:NAVI_CASCADEUR_INPUT_CASC = $InputCasc
	$env:NAVI_CASCADEUR_OUTPUT_CASC = $outputCasc
	$env:NAVI_CASCADEUR_DIRECTION = $direction
	$env:NAVI_CASCADEUR_START_FRAME = [string]$StartFrame
	$env:NAVI_CASCADEUR_END_FRAME = [string]$EndFrame
	$env:NAVI_CASCADEUR_ROTATION_KEY_FRAMES = $RotationKeyFrames
	$env:NAVI_CASCADEUR_ROTATION_KEY_MODE = $RotationKeyMode
	$env:NAVI_PROJECT_ROOT = $ProjectRoot
	$env:NAVI_CASCADEUR_LOG_PATH = Join-Path $ProjectRoot "Local\Logs\cascadeur_create_${outputName}.txt"

	Invoke-CascadeurAndWaitForLog -ExePath $CascadeurExe -PythonScript $directionScript -ExpectedPath $outputCasc -LogPath $env:NAVI_CASCADEUR_LOG_PATH -DonePattern "\[ComDirection\] saved" -TimeoutSeconds 120

	Write-Host "[DirectionVariants] Export FBX and import UE AnimSequence: $outputName"
	if ($Mode -eq "root") {
		& $pipelineScript `
			-InputCasc $outputCasc `
			-OutputName $outputName `
			-DestPath $DestPath `
			-SkeletonPath $SkeletonPath `
			-PreviewMeshPath $PreviewMeshPath `
			-MotionSourceName "Center of mass" `
			-StartFrame $StartFrame `
			-EndFrame $EndFrame `
			-BakePathMode PathAware `
			-EnableRootMotion $true `
			-OutputFbxDir $OutputFbxDir `
			-ProjectRoot $ProjectRoot `
			-CascadeurExe $CascadeurExe `
			-UeMcpUrl $UeMcpUrl
	} else {
		throw "Mode 'inplace' naming is reserved, but in-place export is not implemented yet."
	}

	if (-not (Test-Path -LiteralPath $outputFbx)) {
		throw "FBX was not created: $outputFbx"
	}

	$created += [pscustomobject]@{
		Direction = $direction
		Casc = $outputCasc
		Fbx = $outputFbx
		AnimSequence = "$DestPath/$outputName"
	}
}

Write-Host "[DirectionVariants] Done"
$created | Format-Table -AutoSize
