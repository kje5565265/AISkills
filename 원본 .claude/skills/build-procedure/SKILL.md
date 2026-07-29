---
name: build-procedure
description: Proto_NAVI C++ 코드 수정 후 빌드/라이브 코딩/에디터 실행 절차의 단일 진실원. 트리거 — `.h`/`.cpp` 수정, C++ 클래스·컴포넌트·GA·BTNode 작성, UPROPERTY/UFUNCTION/UCLASS/USTRUCT 추가·삭제·변경, 멤버 변수 추가·삭제, 빌드, 라이브 코딩, `Scripts/build.bat`, `launch-editor.ps1`, `save-and-close-editor.ps1`, 엔진 종료, 빌드 후 에디터 실행을 언급하거나 수행할 때 자동 로드한다.
---

# 빌드 절차 (단일 진실원)

이 스킬은 Claude·Codex 양측이 **C++ 코드 수정 완료 후** 적용하는 빌드/라이브 코딩/에디터 실행 절차의 단일 출처다. `CLAUDE.md` / `AGENTS.md` 에는 "코드 수정 후 빌드 절차 진입은 필수" 라는 의무와 스킬 포인터만 남기고, 세부 절차는 본 스킬로 이관했다.

> **왜 스킬로 분리했나** — 빌드 절차는 C++ 코드를 만진 세션에서만 필요하다. 문서·기획·에셋 전용 세션에서는 한 번도 안 쓰이면서 약 100줄이 매 세션 컨텍스트에 상주했다. 코드 변경 트리거로 그 순간 재투입한다. 단, "빌드해야 한다"는 **의무 자체는 `CLAUDE.md`/`AGENTS.md` always-on 에 잔류** — 트리거 미스로 빌드를 건너뛰는 사고(미검증 코드를 "완료" 보고)를 막기 위함.

> **빌드 구성**: 표준은 `build.bat`(Development) + 에디터 실행도 Development. 개인 디버깅용 DebugGame(`build-debug.bat`)이 필요한 사람은 각자 memory override 로 처리하며, 팀 표준 절차는 Development 로 통일한다.

코드 수정 완료 후 묻지 말고 자동으로 아래 절차를 수행한다.

---

## 1. 이 프로젝트 에디터 실행 여부 확인

프로젝트 루트의 `.ue-llm-toolkit-status.json` 의 `pid` 가 살아 있고 그 프로세스 이름이 `UnrealEditor` 로 시작하는지로 판정. 이 status 파일은 UELLMToolkit 플러그인(C++)이 어떤 launch 경로(스크립트/IDE 디버그/수동)든 시작 시 작성한다. IDE 디버그 빌드는 `UnrealEditor-Win64-DebugGame.exe` 등 변형이 가능하므로 정확 일치 대신 prefix 매칭.

단순 `tasklist`/`grep -i UnrealEditor` 또는 `Get-Process UnrealEditor` 만으로 판단 금지 (다른 폴더에서 띄운 멀티 인스턴스가 있을 때 우리 프로젝트 인스턴스 여부를 오판함).

**체크 명령 단축 금지** — `cat .ue-llm-toolkit-status.json` 또는 `if [ -f ... ]; then cat` 등 파일 내용만 출력하는 명령으로 "엔진 켜져 있음" 을 판단하지 말 것. status 파일은 플러그인이 종료 시 정리하지 않아 stale 상태로 잔존하며, 파일 존재 자체는 엔진 가동 근거가 아니다. 종합 진단 명령에 묶을 때도 PID 살아있음 + ProcessName 매칭 검증을 별도 단계로 반드시 실행할 것. 이 단축이 광역 종료 스크립트와 결합해 다른 폴더 인스턴스를 잘못 종료시킨 사고 사례가 있다.

```powershell
$j = if (Test-Path .ue-llm-toolkit-status.json) { Get-Content .ue-llm-toolkit-status.json -Raw | ConvertFrom-Json } else { $null }
$ours = if ($j -and $j.pid) { Get-Process -Id $j.pid -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'UnrealEditor*' } }
# $ours 가 있으면 "엔진 켜져 있음" (이 프로젝트 인스턴스), 없으면 "엔진 꺼져 있음"
```

- 파일 부재 또는 `pid` 가 죽었거나 그 PID 가 다른 프로세스로 재할당됐으면 → "엔진 꺼져 있음"
- 다른 프로젝트 UnrealEditor 가 떠 있어도 우리 `pid` 와 다르면 무시 — 그 인스턴스는 이번 빌드 산출물과 무관
- **보조 교차 검증 (MCP 연결 세션 한정)**: MCP `unreal_status` 가 사용 가능하면 응답의 `project_path` (프로젝트 루트 풀 경로) 가 현재 프로젝트 루트와 일치하는지로 "연결된 인스턴스 = 이 폴더" 를 교차 확인할 수 있다 — PID 재할당 엣지 케이스 보완 채널. 단 이는 보조 수단이며 본 절의 pid 판정을 대체하지 않는다 (MCP 미등록 세션에서도 pid 판정은 항상 동작)
- **동등 대안 (CLI)**: `bash Scripts/ue-tool.sh status` — 실행 중인 모든 UnrealEditor 인스턴스를 pid/포트/프로젝트 경로로 나열하고 이 폴더 인스턴스에 `(this checkout)` 마커 표시. 내부적으로 본 절과 같은 status 파일 pid 일치 검증을 수행하므로 위 스니펫 대신 사용 가능. `(this checkout)` 라인이 있으면 "엔진 켜져 있음". 멀티 인스턴스가 의심될 때 전체 조망용으로도 우선
- **사람용 육안 채널 (판정 대체 불가)**: 에디터 메인 윈도우 타이틀바에 체크아웃 절대경로가 표시된다 (예: `C:\Proto_NAVI\Proto_NAVI — Proto_NAVI [DebugGame] - Unreal Editor`, UELLMToolkit 플러그인이 기록 — `DH:ue-toolkit-checkout-title`). 사용자와 창을 특정해 대화할 때 쓰는 채널이며, **AI 의 엔진 on/off 판정은 여전히 본 절의 pid 검증만 사용** (타이틀 문자열 파싱 금지)

> 매 빌드 직전 엔진 실행 여부를 **새로** 확인할 것. 이전 확인 결과 재사용 금지 (상태가 바뀌었을 수 있음).

## 2. 변경 파일 확인

`git diff --name-only` 로 변경 파일 확인 (`.h` 포함 여부 체크 — 다음 분기 판단의 입력).

## 3. 빌드 vs 라이브 코딩 분기 판단

- **엔진 꺼져 있음** → 바로 `Scripts/build.bat` 실행 (묻지 말 것)
- **엔진 켜져 있음 + `.h` 변경** → 변경 내용에 따라 분기:
  - **엔진 종료 필수**: UPROPERTY/UFUNCTION/UCLASS/USTRUCT 추가·삭제·스펙 변경, 멤버 변수 추가·삭제 (메모리 레이아웃 변경)
  - **라이브 코딩 가능**: 기본값만 변경 (`= 1.0f` → `= 0.5f`), 인라인 함수 내부 로직 변경. 단, UPROPERTY 기본값은 CDO 캐시로 반영 안 될 수 있으니 안내할 것
- **엔진 켜져 있음 + `.cpp` 만 변경** → "라이브 코딩(Ctrl+Alt+F11)으로 반영해 주세요" 안내

## 4. 빌드 실행

`Scripts/build.bat` 은 반드시 `powershell.exe -Command` 로 실행:

```powershell
powershell.exe -Command .\Scripts\build.bat
```

### 4.1 멀티 체크아웃 라이브 코딩 뮤텍스 오탐 — `-NoHotReloadFromIDE`

`build.bat` / `build-debug.bat` 은 추가 인자를 UnrealBuildTool 에 그대로 전달한다 (`%*`).

- **증상**: 이 체크아웃 에디터가 꺼져 있는데도 빌드가 `Unable to build while Live Coding is active` 로 거부됨
- **원인**: 라이브 코딩 뮤텍스가 프로젝트가 아니라 **공용 엔진 실행 파일 경로 기준**(엔진 `HotReload.cs` — `Global\LiveCoding_<실행파일 경로>`)이라, 같은 엔진·같은 빌드 구성(Development/DebugGame)의 에디터가 **다른 체크아웃**에 떠 있으면 이쪽 빌드까지 막는다
- **처방**: **라이브 코딩을 안 쓰는 멀티 체크아웃 빌드일 때** 해당 옵션을 사용한다:

```powershell
powershell.exe -Command ".\Scripts\build.bat -NoHotReloadFromIDE"
powershell.exe -Command ".\Scripts\build-debug.bat -NoHotReloadFromIDE"
```

- **사용 전 확인 의무**: `bash Scripts/ue-tool.sh status` 로 라이브 코딩 주체가 **다른 체크아웃 인스턴스**임을 확인한 뒤에만 사용. 이 체크아웃 에디터가 실제 라이브 코딩 중이면 사용 금지 — 라이브 코딩이 로드 중인 DLL 을 빌드가 덮어써 세션이 깨질 수 있다 (가드 무력화)

## 5. 빌드 에러 처리

빌드 에러 발생 시 직접 수정하고 다시 빌드까지 완료.

## 6. 빌드 성공 후 에디터 실행 (1번에서 "엔진 꺼져 있음" 으로 판단된 경우 한정)

### 6.1 일반 실행 (단순 실행 — 빌드 직후 산출물 반영 보장 불필요)

빌드 결과 반영 보장이나 MCP status 대기가 필요 없는 단순 실행이면 직접 실행을 우선 사용:

```powershell
powershell.exe -File Scripts\launch-editor.ps1 -NoWait
```

- `-NoWait` 는 MCP status 대기 없이 프로세스만 띄우고 즉시 종료한다. 사용자가 에디터 창을 쓰기만 하는 단순 실행 용도
- **엔진 설치 경로를 직접 쓰지 말 것** — 머신마다 설치 위치가 다르다. 경로 해석은 `launch-editor.ps1` 이 레지스트리(`HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.7` → `InstalledDirectory`)에서 담당하는 단일 진실원이다. 문서/호출부에 `Start-Process` 로 경로를 복제하지 않는다
- 다른 구성은 `-Configuration DebugGame` 등으로 지정 (기본 Development)
- stdout: exit 0 시 `PID=N` / `REUSED=true|false` 2줄. **`-NoWait` 모드에는 `MCP_PORT`/`STATUS_URL` 이 없다** (포트 미확정)
- 후속 MCP 자동화가 필요하면 `-NoWait` 를 쓰지 말고 6.2 를 사용한다

### 6.2 자동화 실행 (빌드 결과 반영 보장 / MCP status 대기 / 포트 출력 필요)

이 경우 사용자에게 에디터 실행 여부를 먼저 물을 것 (자동 실행 금지). 사용자가 요청한 경우에만 **`Scripts/launch-editor.ps1 -FailOnReuse`** 를 `powershell.exe -File` 로 실행:

- 스크립트가 UnrealEditor.exe 백그라운드 실행 + UELLMToolkit MCP status 응답까지 대기 후 종료
- `-FailOnReuse`: 빌드 직후 호출이므로 같은 폴더 인스턴스 발견 시 즉시 exit 4 반환 (그 인스턴스는 빌드 이전 메모리 상태이므로 새 산출물 미반영)
- **호출 전 별도의 `tasklist`/프로세스 사전 검사 금지** — 스크립트가 `.uproject` 절대경로 매칭으로 같은 프로젝트 인스턴스 감지 / 다른 폴더 인스턴스 무시 / 포트 자동 결정까지 일임. 사전 검사로 분기 결정하지 말고 바로 호출 후 결과로 판단
- 종료 코드: 0 = 준비 완료 / 2 = 타임아웃(기본 600초) / 3 = 에디터 비정상 종료 / 4 = REUSED 감지(빌드 결과 미반영) / 1 = 경로 등 실행 실패
- **stdout 정형 라인** — exit 0 시 `[launch-editor] PID=N` / `MCP_PORT=N` / `STATUS_URL=...` / `REUSED=true|false` 4줄 출력. 동일 정보가 `.ue-llm-toolkit-status.json` 에도 있다(`.gitignore` 등재, 머신마다 다름). 후속 MCP 호출은 출력된 `STATUS_URL`/`MCP_PORT` 를 그대로 사용 (포트 3000 하드코딩 금지)
- **exit 4 처리**: stderr 에서 기존 PID 추출 → 사용자에게 "기존 인스턴스(PID=N)를 종료해야 새 빌드 결과가 반영됩니다. 종료 후 재실행할까요?" 확인. OK 시 `Stop-Process` 후 `launch-editor.ps1 -FailOnReuse` 재호출. 거부 시 작업 정지하고 안내
- exit 0 이면 다음 작업(MCP 호출 / 사용자 테스트 안내 등) 진행. 0/4 외 코드는 사용자에게 보고 후 정지
- 라이브 코딩으로 끝낸 경우(엔진 켜져 있던 경우)에는 호출하지 말 것

### 6.3 에디터 정상 종료 (예: 3번 '엔진 종료 필수' 분기, 에셋 작업 후 정리)

`Scripts/save-and-close-editor.ps1` 을 `powershell.exe -File` 로 실행. **`-TargetPid <PID>` 인자 필수** — `.ue-llm-toolkit-status.json` 의 `pid` 값을 그대로 전달. 누락 시 스크립트가 exit 5 로 즉시 거부함 (광역 종료 방지 — 다른 폴더 인스턴스를 잘못 종료시킨 사고가 있어 PID 한정으로 강제).

- MCP `execute_script` 로 파이썬 `unreal.SystemLibrary.quit_editor()` 호출 → 실패 시 `Process.CloseMainWindow()`(`WM_CLOSE`) → `-Force` 옵션 명시 시에만 마지막에 `Stop-Process -Force` fallback
- **알려진 종료 크래시 (엔진 측, 무해)**: 애니메이션 에셋 에디터 탭(AM_/AS_ 등)이 열린 채 종료하면 엔진 teardown(`FAnimationEditor` 소멸자 델리게이트 정리)에서 액세스 위반 크래시가 날 수 있다 (2026-07-23 실측, UE 5.7 측 결함 — 크래시 스택에 프로젝트/플러그인 코드 무관). 더티 패키지 저장은 크래시 전에 완료되므로 데이터 유실 없음. 재발 시 재조사 불필요. 완화 옵션 = 종료 파이썬에 `unreal.AssetEditorSubsystem` 에셋 에디터 전체 닫기를 quit 직전 추가 (미적용, 필요 시)
- `-McpPort <포트>` 로 `.ue-llm-toolkit-status.json` 의 포트 전달 (기본값 3000 하드코딩 금지)
- 종료 코드: 0 = 정상 종료 / 2 = 타임아웃(살아있음) / 3 = Force 로도 잔존 / 5 = `-TargetPid` 미지정
- **사용자 확인 후에만 실행** (미저장 데이터 / 진행 중 PIE 가능성)

## 7. 빌드 후 에셋 수정으로 넘어가는 경우 (hand-off)

빌드 성공 후 UE LLM Toolkit 으로 처리 가능한 에셋(블루프린트, 애니메이션, 머티리얼, 레벨 액터, Niagara 등) 작업이 필요하면:

1. 사용자에게 **어떤 에셋을 어떻게 수정할 계획인지 + 에디터 실행이 필요함** 을 알리고 진행 확인을 받을 것
2. OK 후 6.2 절차로 `launch-editor.ps1` 실행 → exit 0 받으면 에셋 수정 진행
3. 에셋 조작의 구체 절차(MCP 도구 경로 vs `ue-tool.sh` CLI, dynamic registration 제약, 도구 카탈로그)는 본 스킬이 다루지 않는다 — **`ue-toolkit` 스킬** 로 위임. 단일 출처: `.claude/skills/ue-toolkit/`, `Plugins/UELLMToolkit/Resources/mcp-bridge/README.md`(도구 카탈로그) + `Plugins/UELLMToolkit/Instruction.md`(CLI)
4. 사용자가 거절하면 에셋 수정은 중단하고 수동 처리 안내 후 정지

> **테이블 재임포트 예외 (GUI 불필요)**: 테이블(xlsx/CSV) 구조·데이터 변경 후 DataTable `.uasset` 재임포트는 위 에디터 실행/종료 절차와 무관하게 처리할 수 있다. 엔진이 **꺼져 있으면 헤드리스 커맨드릿**(`UnrealEditor-Cmd ... -run=NaviImportTables -unattended`), 엔진이 **이미 켜져 있으면 닫지 말고 in-editor UFUNCTION**(`execute_script` python → `unreal.NaviTableTools.import_tables()`)으로 무인 임포트한다. 두 경로·caveat(로딩 페이즈·최초 참조 테이블 2회 실행·`bShowDialogs`)은 **`table-system` 스킬 §헤드리스 임포트 / §엔진 기동 중 in-editor 임포트** 참조.

---

## 관련

- 완료 게이트: 코드 변경 후 빌드 검증을 완료 선언 전에 수행하는 룰은 `verification-before-completion` 스킬과 정합.
- 역할 범위: AI 의 역할 범위는 코드 생성 / 파일 수정 / 빌드까지.
