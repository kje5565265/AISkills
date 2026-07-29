<#
로코모션 자동 생산 파이프라인 (통합 오케스트레이터, 2026-06-26).
기존 검증 인프라 + 신규 AutoPhysics 무인 드라이브(ap_drive)를 한 체인으로 결합.

체인 (자산 1건):
  전방 소스 .casc (Phase B inject 또는 검증 Ho_StepGen)
    → [방향별] create_direction_from_front_com.py  (COM 트래젝토리 회전 = 방향 변형)   [기존 검증]
    → ap_drive.ps1  (AutoPhysics Switch→Snap→모달 자동 Yes→save_current)            [신규, 이번 세션 해결]
    → (옵션) extract_subcycle_from_casc.py  (1 cycle 추출 = 루프)                     [기존 검증]
    → (옵션) run_cascadeur_to_ue_anim_pipeline.ps1  (FBX export + UE import)         [기존 검증]

빠졌던 단일 고리(AutoPhysics 무인 적용)가 이번 세션에 해결되어 전 체인이 사람 개입 없이 연결됨.
품질 수렴(느슨한 하네스)은 viewport 게이트(조남영)가 본질적 단계 — 본 오케스트레이터는 후보를 생산하고 viewport 판정에 건다.
#>
param(
  [Parameter(Mandatory=$true)][string]$FrontCasc,        # 전방(F) 소스
  [string[]]$Directions = @("F","FR","R","BR","B","BL","L","FL"),
  [string]$OutDir = "C:\UE5\AnimAuto\AnimAutomation\Local\Generated\pipeline",
  [switch]$DoAutoPhysics = $true,
  [switch]$DoExport = $true,                             # FBX export (Cascadeur joints)
  [switch]$DoSubcycle = $false,                          # 기본 off(검증 후 켜기)
  [string]$CascadeurExe = "C:\Program Files\Cascadeur\cascadeur.exe",
  [string]$ScriptsDir = "C:\UE5\AnimAuto\AnimAutomation\Scripts\Cascadeur\Automation",
  [string]$LocalScripts = "C:\UE5\AnimAuto\AnimAutomation\Scripts\Cascadeur\Automation"
)
$ErrorActionPreference="Stop"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$dirScript = Join-Path $ScriptsDir "create_direction_from_front_com.py"
$apDrive   = Join-Path $LocalScripts "ap_drive.ps1"
$results=@()

foreach($dir in $Directions){
  $name = ([IO.Path]::GetFileNameWithoutExtension($FrontCasc)) + "_" + $dir
  $dirCasc = Join-Path $OutDir "$name.casc"
  Write-Host "=== [$dir] 방향 변형 생성 ===" -ForegroundColor Cyan
  Get-Process cascadeur -EA SilentlyContinue | Stop-Process -Force; Start-Sleep 2
  $env:NAVI_CASCADEUR_INPUT_CASC=$FrontCasc
  $env:NAVI_CASCADEUR_OUTPUT_CASC=$dirCasc
  $env:NAVI_CASCADEUR_DIRECTION=$dir
  $env:NAVI_CASCADEUR_START_FRAME="0"; $env:NAVI_CASCADEUR_END_FRAME="51"
  $env:NAVI_CASCADEUR_LOG_PATH = Join-Path $OutDir "log_dir_$name.txt"
  $code="__file__=r'$dirScript'; exec(open(r'$dirScript', encoding='utf-8').read())"
  & $CascadeurExe --run-python-code $code | Out-Null
  $dl=(Get-Date).AddSeconds(120)
  while(-not(Test-Path $dirCasc) -and (Get-Date)-lt $dl){Start-Sleep 2}
  Get-Process cascadeur -EA SilentlyContinue | Stop-Process -Force
  if(-not(Test-Path $dirCasc)){ Write-Host "  [$dir] 방향 변형 실패" -ForegroundColor Red; $results+=[pscustomobject]@{dir=$dir;casc=$null;ap=$null;status="dir_fail"}; continue }

  $apOut=$dirCasc
  if($DoAutoPhysics){
    Write-Host "=== [$dir] AutoPhysics (ap_drive) ===" -ForegroundColor Cyan
    $apLog = & powershell -ExecutionPolicy Bypass -File $apDrive -InputCasc $dirCasc -OutDir $OutDir
    $apOut = ($apLog | Select-String "out=(.+)$").Matches.Groups[1].Value
    Write-Host "  ap_out=$apOut"
  }
  # FBX export (Cascadeur joints = UE AnimSequence 호환, UE 불필요) [stage 7 Cascadeur 측]
  $fbx=$null
  if($DoExport -and $apOut -and (Test-Path $apOut)){
    Write-Host "=== [$dir] FBX export ===" -ForegroundColor Cyan
    Get-Process cascadeur -EA SilentlyContinue | Stop-Process -Force; Start-Sleep 2
    $fbx = Join-Path $OutDir "$name.fbx"
    $exp = Join-Path $ScriptsDir "export_casc_to_fbx_joints.py"
    $env:NAVI_PROJECT_ROOT="C:\UE5\AnimAuto\AnimAutomation"
    $env:NAVI_CASCADEUR_INPUT_CASC=$apOut
    $env:NAVI_CASCADEUR_OUTPUT_FBX=$fbx
    $env:NAVI_CASCADEUR_LOG_PATH=Join-Path $OutDir "log_fbx_$name.txt"
    $ec="__file__=r'$exp'; exec(open(r'$exp', encoding='utf-8').read())"
    & $CascadeurExe --run-python-code $ec | Out-Null
    $dl=(Get-Date).AddSeconds(90); while(-not(Test-Path $fbx) -and (Get-Date)-lt $dl){Start-Sleep 2}
    Get-Process cascadeur -EA SilentlyContinue | Stop-Process -Force
    if(Test-Path $fbx){ Write-Host "  fbx=$fbx" }else{ Write-Host "  FBX export 실패" -ForegroundColor Yellow; $fbx=$null }
  }
  $st="ok_dir"; if($apOut){$st="ok_ap"}; if($fbx){$st="ok_fbx"}
  $results+=[pscustomobject]@{dir=$dir;casc=$dirCasc;ap=$apOut;fbx=$fbx;status=$st}
}
Write-Host "=== 파이프라인 결과 ===" -ForegroundColor Green
$results | Format-Table -AutoSize
$results | ConvertTo-Json | Out-File (Join-Path $OutDir "pipeline_result.json") -Encoding utf8
