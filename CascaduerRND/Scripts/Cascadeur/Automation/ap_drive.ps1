# AutoPhysics 무인 드라이브 (확정 솔루션 2026-06-26). S02 3단계 = Claude 실행.
# 입력 .casc -> GUI 인스턴스 로드 -> turn_off+Switch(ghost) -> Snap -> UIAutomation 모달 자동 Yes(2개) -> save_current.
# 사용: powershell -File ap_drive.ps1 -Input "<src.casc>" [-OutDir "<dir>"]
param(
  [Parameter(Mandatory=$true)][string]$InputCasc,
  [string]$OutDir = "C:\UE5\AnimAuto\AnimAutomation\Local\Generated"
)
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$exe="C:\Program Files\Cascadeur\cascadeur.exe"
$log="$env:LOCALAPPDATA\Nekki Limited\Cascadeur\logs\cascadeur_log.log"
$S="C:\UE5\AnimAuto\AnimAutomation\Scripts\Cascadeur\Automation"
$root=[System.Windows.Automation.AutomationElement]::RootElement
$yesCond=New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty,"Yes")
function Inj($f){ $c="exec(open(r'"+$f+"',encoding='utf-8').read())"; Start-Job {param($e,$cc)& $e --run-python-code $cc} -ArgumentList $exe,$c }
function WaitLog($pat,$secs){ $d=(Get-Date).AddSeconds($secs); while((Get-Date)-lt $d){Start-Sleep 3; if(Get-Content $log -Tail 25|Select-String $pat){return $true}}; $false }
function ClickAllYes { $bs=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$yesCond); $n=0; foreach($b in $bs){ try{ $b.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); $n++ }catch{} }; $n }

# 1) 넘버드 출력 복사(오버라이트 다이얼로그 회피) + GUI 로드
$base=[IO.Path]::GetFileNameWithoutExtension($InputCasc)
$i=1; do{ $work=Join-Path $OutDir ("{0}_AP_{1:000}.casc" -f $base,$i); $i++ } while(Test-Path $work)
Get-Process cascadeur -EA SilentlyContinue|Stop-Process -Force; Start-Sleep 2
Copy-Item $InputCasc $work -Force
Start-Process -FilePath $exe -ArgumentList "`"$work`""
[void](WaitLog "Launch time" 45); Start-Sleep 6
# 2) turn_off + Switch -> ghost
$j=Inj "$S\ap_inject_switch.py"; [void](WaitLog "Autophysics core finished" 70); Remove-Job $j -Force -EA SilentlyContinue
Start-Sleep 4
# 3) Snap + 모달 자동 Yes (2개 순차, ~45s 폴링)
$j=Inj "$S\ap_inject_snap_only.py"
$clicks=0; $dl=(Get-Date).AddSeconds(45)
while((Get-Date)-lt $dl){ $c=ClickAllYes; if($c){$clicks+=$c}; Start-Sleep 2 }
Remove-Job $j -Force -EA SilentlyContinue
[void](WaitLog "Autophysics core finished" 30)   # snap 후 솔버 완료
Start-Sleep 5
# 4) save_current (비대화형) + 종료
$j=Inj "$S\ap_inject_save_current.py"; Start-Sleep 10; Remove-Job $j -Force -EA SilentlyContinue
Get-Process cascadeur -EA SilentlyContinue|Stop-Process -Force
Write-Output ("AP_DONE yes_clicks={0} out={1}" -f $clicks,$work)
