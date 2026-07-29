# UE LLM Toolkit 작업 함정 사례

본 문서는 UE LLM Toolkit 사용 중 반복 발견된 함정과 회피 절차를 누적 기록한다. 신규 함정 발견 시 본 파일에 섹션 1개 추가. 매 toolkit 작업 진입 전 본 문서 가드 룰 적용 의무.

## 호출 표기 룰 (중요)

UE LLM Toolkit 은 **dynamic registration** 방식 MCP 도구 — Node.js mcp-bridge 가 Claude Code 세션 startup 시 `fetchUnrealTools()` 로 에디터를 query 해서 38+ 도구를 `unreal_<toolname>` MCP 도구로 등록한다. 동시에 같은 도구들이 HTTP REST API (localhost:3000) 로도 노출되며 `Scripts/ue-tool.sh` CLI 래퍼로 호출 가능. **두 경로 모두 정당**:

- **MCP 도구 경로 (우선, 본 문서 표기)**: `mcp__ue-llm-toolkit__unreal_<toolname>` (예: `mcp__ue-llm-toolkit__unreal_blueprint_modify`)
  - 단, 세션 startup 시점에 에디터가 켜져 있어야 dynamic 등록 성공 (disk cache fallback 도 있음)
  - 에디터 off 상태로 세션 시작 → `unreal_status` 1개만 등록 → MCP 경로 사용 불가
- **CLI 경로 (대안, 항상 사용 가능)**: `PYTHONIOENCODING=utf-8 bash Scripts/ue-tool.sh call <tool> '<json>'`
  - 도구명에 `unreal_` prefix 없음 (예: `blueprint_modify`)
  - MCP 등록 실패 케이스에서도 작동
- 도구명/파라미터 확인: `bash Scripts/ue-tool.sh list` + `bash Scripts/ue-tool.sh help <tool>`
- 단일 출처: `Plugins/UELLMToolkit/Resources/mcp-bridge/README.md` (도구 카탈로그) + `Plugins/UELLMToolkit/Instruction.md` (CLI 사용법)
- **연결 대상 인스턴스 판별**: `unreal_status` 응답의 `project_path` (프로젝트 루트 풀 경로) 로 현재 연결된 엔진이 어느 체크아웃 폴더의 것인지 확인할 것. 같은 origin 을 여러 폴더에 체크아웃해 쓰는 환경에서는 `project` (이름) 만으로 인스턴스 구분 불가 ([DH:ue-toolkit-status-project-path](../../../docs/ai-infra/dev-history/2026-07-03-ue-toolkit-status-project-path.md)). **2026-07-06 부터 CLI/브릿지가 자동 신원 가드로 오연결을 차단한다 — `ue-tool.sh` 실행 시 `--port` 를 지정하지 말 것(자동 해석에 맡김). 상세 §8**

---

## 1. PIE 1차 실패 시 즉시 로그 + 콜스택 (추측 수정 금지)

**룰**: PIE에서 의도와 다른 동작이 처음 발견되는 순간 **추측으로 코드 수정 → 빌드 → PIE** 사이클에 들어가지 말 것. 즉시 다음 두 가지를 심고 한 번에 원인을 잡는다.

1. **`UE_LOG`로 호출 시점 + 핵심 변수 값** (단일 검색 키워드 + `// TODO: 디버그 로그 — 제거 예정` 주석)
2. **콜스택 dump** — 호출 경로 의심 시 `FDebug::DumpStackTraceToLog(TEXT("[키워드] callstack"), ELogVerbosity::Display);`

**도입 근거 (2026-05-11 보스 발도 작업)**:
1차 PIE 실패 → "AIController 자동 발도 가드 추가하면 되겠지" 추측 수정 → 빌드 → PIE → 또 실패 (CDO reset 함정) → 또 추측 수정 → 빌드 → PIE → 또 실패 (콜스택 line 382 표시). 결국 5번 PIE + 3번 빌드 후 디버그 로그 도입. 첫 실패에서 바로 로그 심었으면 1번 빌드 + 2번 PIE로 끝났을 작업.

**적용 절차**:
- 사용자가 PIE 결과 보고 "X가 안 돼" 보고 시 → **추측 코드 변경 금지**. 의심 함수에 즉시 `UE_LOG` + 호출 stack dump 심고 빌드
- 콜스택의 라인 번호는 인라인 최적화로 drift 가능 → `__FUNCTION__` 매크로 + 변수 값 출력으로 보강
- 진단 끝나면 단일 키워드로 일괄 제거 (CLAUDE.md 디버그 로그 룰 정합)
- 추측 수정 vs 진단 로그 선택 기준 = "원인 가설이 1개 + 95% 확신" 외에는 무조건 로그 우선

---

## 2. BP CDO 변경 시 set + save + 검증 3종 묶음

**룰**: C++ `UPROPERTY` 추가 후 빌드하면 기존 BP CDO가 **새 필드의 코드 기본값으로 reset**되는 함정이 있다. `set_cdo_default` 호출만으로는 메모리 변경. 디스크 저장 + 재조회 검증 없으면 다음 빌드 또는 PIE에서 또 reset 가능.

**3종 묶음 routine** (BP CDO 변경 시 매번 적용):

1. `mcp__ue-llm-toolkit__unreal_blueprint_modify operation=set_cdo_default` — 메모리 변경
2. Python `unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)` — 디스크 저장 강제
3. `mcp__ue-llm-toolkit__unreal_blueprint_query operation=get_defaults` — 디스크 저장 후 값 재조회 검증

PIE 직전에 한 번 더 (3)으로 재확인하여 reset 안 됐는지 검증.

**도입 근거 (2026-05-11)**:
`bUseUnsheathAnimation` UPROPERTY 추가 작업에서 빌드 직후 `set_cdo_default(true)` 호출했지만 다음 빌드 시 CDO `false`로 reset → PIE에서 instance도 false → 가드 통과 → 발도 안 됨. CDO save_asset 안 했던 게 원인. 첫 PIE 실패 후에야 발견해서 1.5사이클 낭비.

**적용 절차**:
- C++ UPROPERTY 신규 추가 작업 = 자동으로 3종 묶음 적용
- BP 자산 CDO 임의 변경 = 디스크 저장 + 재조회 의무
- 빌드 후 + PIE 직전 = 재조회로 값 유지 확인 (reset 가드)
- `set_property` toolkit 결과의 `compile_status=UpToDate`는 메모리 컴파일 의미. 디스크 저장과 별개. 신뢰 금지

---

## 3. BT 에디터 UI 에러 vs 데이터 에러 구분 진단 순서

**룰**: BT 에디터에 빨간 에러 박스 ("Class XXX not found, make sure it's saved" 등) 가 표시되면 **본능적으로 데코 삭제/재추가 같은 데이터 수정 들어가지 말 것**. UEdGraph (시각 그래프) 와 런타임 RootNode 는 별도 구조라 데이터 정상인데 UI 잔재만 남는 케이스가 흔하다.

**진단 순서 (의무)**:

1. `mcp__ue-llm-toolkit__unreal_behavior_tree operation=inspect` 로 데이터 본체 확인
   - 데코 클래스명 + flow_abort_mode + inverse_condition 모두 정상이면 **UI stale**
   - 데코 자체 누락 또는 클래스명 깨짐이면 **데이터 손상**
2. UI stale 판정 시:
   - BT 에디터에서 BT 자산 **닫고 다시 열기** 1차
   - 안 되면 **에디터 재시작** 2차
   - 안 되면 **Python으로 `unload_asset` + `load_asset` + `save_asset`** 3차
3. 데이터 손상 판정 시에만 데코 삭제 + 재추가

**도입 근거 (2026-05-11)**:
보스 BT 작업 중 라이브 코딩 후 `BTDecorator_NaviIsUnsheathed` "not found" 빨간 박스 발생. toolkit inspect는 정상이었는데 데이터 수정으로 오진 → 데코 삭제 + 재추가 → 사용자가 또 다른 데코 (HasValidTarget) 같이 삭제 → 재추가 작업 추가 → 1.5사이클 낭비. 사실 BT 닫고 재오픈 또는 에디터 재시작으로 끝났을 가능성 큼.

**적용 절차**:
- 빨간 에러 박스 발견 즉시 toolkit inspect 먼저
- 데이터 정상이면 UI 측면 해결 (닫기/재오픈/재시작) 시도 우선
- 데코 삭제는 inspect 결과 데이터 정상이 확인되기 전까지 금지
- 라이브 코딩 후 BT 에러 = 모듈 GUID 변화로 인한 UEdGraph stale 가능성 — 에디터 재시작이 정답인 경우가 잦음

---

## 4. BTDecorator_Blackboard toolkit 생성 시 SelectedKeyType 미해석 (Enum 키 침묵 실패) — 2026-05-12 플러그인 수정 완료

**룰**: `BTDecorator_Blackboard` 의 `BlackboardKey` 를 MCP `set_property` 로 변경할 때 `BlackboardKey.SelectedKeyType` 이 BB 키 타입에 맞게 해석되지 않으면 Enum/Float/String 등 비-Object 키 비교가 침묵 실패한다 (조건이 항상 FALSE → BT 분기 미발생).

**증상** (수정 전):
- `inspect` / `get_node` 결과: BasicOperation, ArithmeticOperation, TextOperation, BlackboardKey, FlowAbortMode 모두 정상값으로 표시
- 에디터 디테일 패널에서 봐도 키 쿼리(Is Not Equal To 등) + 키 값(Enum 이름) 정상 노출
- 그런데 BT 런타임에서 데코가 조건 변화 관측 못 함 — 의도한 행동 분기 미발생
- Python 으로 직접 `BlackboardKey.selected_key_type` 조회 시 → `BlackboardKeyType_Object` (기본값, 실제 BB 키 타입과 불일치)

**도입 근거 (2026-05-12)**:
보스 BT v2 Stage 4 (Telegraph React 노드) — toolkit 으로 데코 add_decorator 후 `BlackboardKey=DefenseDecision` (Enum 키) 등 모든 필드 set_property 로 설정. PIE 테스트 시 Decision 21회 변경 동안 ExecuteTask 진입 0회. 사용자가 에디터 UI 로 데코 삭제 + 재추가 → 즉시 정상 작동. Python 진단으로 `selected_key_type=BlackboardKeyType_Object` 잔존 확인 — set_property 의 `Node->PostEditChange()` (인자 없음) 는 `UBTDecorator_BlackboardBase::PostEditChangeProperty` 의 BlackboardKey 분기를 트리거 못 함. 트리거하더라도 데코 outer 가 BT 까지 닿지 않아 `GetBlackboardAsset()` 가 null → `ResolveSelectedKey` skip.

**플러그인 수정 (commit 후)**:
`Plugins/UELLMToolkit/Source/UELLMToolkit/Private/MCP/Tools/MCPTool_BehaviorTree.cpp` `ExecuteSetProperty` 에 다음 추가:
1. `PostEditChange()` → `PostEditChangeProperty(FPropertyChangedEvent(Prop, EPropertyChangeType::ValueSet))` 로 교체
2. `UBTDecorator_BlackboardBase` + `BlackboardKey` 변경 케이스 한정: `BT->BlackboardAsset` 직접 참조하여 `BlackboardKey.ResolveSelectedKey(*BBAsset)` 호출 후 `PostEditChangeProperty` 재호출 (OperationType 자동 바인딩 작동)

검증: `BT_OnlyGuard` 의 Guard 노드에 `behavior_tree add_decorator` + `set_property BlackboardKey=DefenseDecision` → Python 으로 `selected_key_type` 조회 → `BlackboardKeyType_Enum` 확인.

**적용 절차** (수정 후):
- toolkit `set_property` 로 BlackboardKey 변경 → 정상 동작 (검증 완료)
- 그래도 작업 후 PIE 검증 권장 (구버전 플러그인이거나 다른 hidden 필드 함정 가능)
- 다른 데코 / 자산 측 hidden 필드 함정 발견 시 동일 패턴으로 PostEditChangeProperty 또는 직접 해석 호출 추가

---

## 5. BTDecorator_Blackboard toolkit set_property 시 Enum 비교값 (IntValue / StringValue) 손실

> **[2026-07-06 종결 — 재현 불가]** systematic-debugging Phase 1 실측(`BT_OnlyGuard`+`LastBlockResult` enum, `set 키 → set IntValue=2 → save → auto_arrange → 키 재설정 → 다른 프로퍼티` 전수)에서 **IntValue=2 일관 유지, -1 리셋 없음**. §4 수정(`ExecuteSetProperty` 의 `ResolveSelectedKey`+재-`PostEditChangeProperty`)으로 툴킷 컨텍스트 `GetBlackboardAsset()` 가 non-null 작동해 엔진 enum 동기화가 정상. 본 §5 는 "정밀 추적 안 함" imprecise 리포트였고 현재 정밀 시퀀스로도 미재현. 아래 원본 기록은 이력 보존. 잔여 저위험 caveat = 쿠킹 패키지에서 StringValue short-name `GetValueByName` 재계산(미검증). 상세 = [B1 종결](../../../docs/dev-plans/2026-07-06-ue-toolkit-bt-bb-ops.md) §3.

**룰**: toolkit `set_property` 로 `BTDecorator_Blackboard` 의 `BlackboardKey` 와 `IntValue` (또는 `StringValue`) 를 함께 설정하면, 어딘가의 PostEditChangeProperty / save / auto_arrange 캐스케이드 도중 `IntValue` 가 `-1` 로 리셋되어 에디터 UI 의 "키 값" 드롭다운이 빈 칸으로 표시되는 케이스 존재.

**증상**:
- `set_property BlackboardKey=LastBlockResult` → 정상
- `set_property IntValue=2` (Parry) → 정상 (직후 `get_node` 로 확인하면 2)
- 이후 같은 데코의 다른 프로퍼티 설정 / 저장 / auto_arrange 등 → `IntValue` 가 `-1` 로 복구됨
- 에디터 BT 자산 열어 "키 값" 드롭다운 확인 시 빈 칸 → 디자이너 / 사용자 입장에선 "값 미설정" 으로 오인
- 런타임에선 IntValue=-1 비교 → enum 매치 실패 → 데코 발동 안 됨

**도입 근거 (2026-05-13)**:
보스 BT v2 Stage 5 §6.2 패리 반격 작업에서 발생. `방어 성공 후 반격` Selector 의 `BTDecorator_Blackboard` (LastBlockResult==Parry) 를 toolkit 으로 만들면서 BlackboardKey + ArithmeticOperation + IntValue + StringValue + BasicOperation + NotifyObserver + FlowAbortMode 순차 설정. 직후 `get_node` 검증 시점엔 IntValue=2 였음. PIE 후 데코 미발동 → 에디터에서 확인하니 "키 값" 빈 칸. `get_node` 재확인 시 IntValue=-1 로 리셋되어 있었음. `set_property IntValue=2` 재호출 후엔 정상.

정확히 어느 단계에서 리셋됐는지는 정밀 추적 안 함. 가장 의심 후보: BlackboardKey 변경 시 UE 의 PostEditChangeProperty 가 "enum 비교값 초기화" 를 발동 / 또는 save_loaded_asset / auto_arrange 시 정합 검증 흐름.

**적용 절차**:
- toolkit 으로 BTDecorator_Blackboard 구성 후 **반드시 에디터에서 "키 값" 드롭다운 직접 확인** — 빈 칸이면 수동 선택 또는 `set_property IntValue=N` 재호출
- 자동화 스크립트 작성 시 BlackboardKey + 다른 모든 프로퍼티 설정 후 마지막에 IntValue 를 한 번 더 set_property 로 보장
- 플러그인 측 개선 후보: ExecuteSetProperty 가 BlackboardKey 변경 시 IntValue/StringValue 를 보존하도록 캐시 후 복원하거나, enum 비교값 직접 바인딩하는 별도 path 추가

---

## 6. cpp execute_script (라이브 코딩) 전면 봉인 — 타임아웃 → 에디터 크래시

**룰**: `execute_script script_type=cpp` 는 라이브 코딩을 트리거하는데, 본 환경에서 **라이브 코딩 컴파일 60초 타임아웃 → 직후 에디터 unhandled exception 크래시** 패턴이 재현된다 (2026-06-11 하루 2회). cpp 스크립트가 필요하면 **항상 엔진 종료 → `Scripts/build.bat` 정식 빌드 → 에디터 재실행** 사이클로 처리할 것. `Source/Proto_NAVI/Generated/UnrealClaude/` 의 cpp 는 정식 빌드가 모듈에 포함해 컴파일한다.

**부속 함정 2종**:
1. **스크립트 파일명 한글 → 컴파일 실패**. execute_script 의 description 이 파일명이 되므로 description 은 반드시 영문으로
2. **실패한 스크립트 .cpp 잔재가 다음 컴파일에 끼어 연쇄 실패**. 컴파일 실패 시 해당 .cpp 를 즉시 삭제할 것 — 잔재 누적 + 라이브 코딩 내부 상태 오염이 크래시의 직접 원인

**도입 근거 (2026-06-11 상체 오버레이 작업)**:
ABP 변수 추가 커맨드를 라이브 코딩으로 시도 → 한글 파일명 실패 → 잔재 파일이 다음 패치에 끼어 링크 에러 반복 → 에디터 크래시 (미저장 작업 유실). 같은 날 두 번째 시도에서도 타임아웃 → 크래시 재현. 같은 코드를 정식 빌드로 돌리니 9초 만에 깨끗하게 통과 — 코드 문제가 아니라 라이브 코딩 인프라 문제로 확정.

**적용 절차**:
- cpp 임시 커맨드 작성 시: Write 로 `Generated/UnrealClaude/` 에 직접 파일 작성 → 엔진 종료 → 빌드 → 재실행 → 콘솔 커맨드 실행
- 크래시 전조 신호 = MCP 호출이 "fetch failed" 로 끊김. 즉시 `Get-Process` 로 에디터 생존 확인
- 크래시 후 Restore Packages 다이얼로그 = **Skip Restore 가 기본 안전값** (의도 안 한 공용 에셋의 메모리 변경이 자동저장본에 섞여 들어올 위험. 필요분은 어차피 도구로 재적용이 빠름)
- 대형 그래프 조작(레이어 수술 등) 직후엔 즉시 `unreal.EditorAssetLibrary.save_asset` — 크래시 손실 반경 최소화

---

## 7. 커스텀 우회(임시 cpp) 전 도구 카탈로그 전수 확인 — LinkedAnimLayer 사례

**룰**: MCP 도구가 기능을 지원 안 한다고 판단하고 임시 cpp 우회를 만들기 전에, **반드시 도구 카탈로그(`bash Scripts/ue-tool.sh list` + `help <tool>` 또는 `mcp-bridge/README.md`)를 전수 확인**할 것. 필요한 기능이 이미 정확한 함정 처리까지 갖춰 구현돼 있을 수 있다.

**도입 근거 (2026-06-11)**:
UpperBlendLayer 그래프에 `LinkedAnimLayer` 노드 5개를 스폰하는 임시 cpp 를 작성하면서 `Node.Layer` 만 세팅 → 컴파일에서 "does not specify a layer" 에러. 원인은 `GetLayerName()` 이 `Node.Layer` 가 아니라 **`FunctionReference`(FMemberReference) 를 읽는** 엔진 구조 — `Node.Layer` 와 `FunctionReference.SetSelfMember()` 를 **동기 세팅**해야 한다. 그런데 사후 확인 결과 플러그인의 기존 `add_linked_layer_node` (`AnimLayerEditor.cpp::CreateLinkedLayerNode`) 가 이 처리를 이미 정확히 구현하고 있었음 — 도구 존재를 확인 안 하고 우회부터 만들어 같은 함정을 재발명한 사례.

**적용 절차**:
- LinkedAnimLayer 노드 생성 = `anim_blueprint_modify operation=add_linked_layer_node` 사용 (2026-06-11 확장: `target_graph` 로 레이어 그래프 내부 배치 지원)
- LinkedAnimLayer 를 코드로 직접 다룰 일이 있으면: `Node.Layer` + `FunctionReference` 동기 세팅 + `ReconstructNode()` 3종 세트 필수. `FMemberReference` 는 Python 미노출 — cpp 리플렉션만 가능
- 레이어 그래프 복제 시 추가 함정: **`Save cached pose` 캐시 이름은 ABP 전역 고유** — 복제 후 캐시 이름을 레이어별로 고유화하지 않으면 컴파일 충돌

**후속 반영 (2026-06-11)** — 본 사건에서 우회로 만들었던 기능 전부를 플러그인 정식 도구로 흡수 (스모크 테스트 통과). 이후 같은 작업은 임시 cpp 불필요:
- `anim_blueprint_modify add_anim_node` 타입 추가: `blend_by_enum` (enum_path + visible_entries, 표시명 허용) / `blend_by_bool` / `save_cached_pose` / `use_cached_pose` (cache_name)
- `anim_blueprint_modify duplicate_layer` 신설 (layer_name + new_layer_name, 캐시 이름 자동 고유화)
- `blueprint_modify add_variable` 확장: `TMap<Key, Value>` 컨테이너 + enum 타입 (이름/에셋 경로)
- `asset modify_enum` 신설 (UserDefinedEnum 생성/항목/표시명 + 저장)
- 주의: MCP 동적 등록 스키마는 세션 시작 시점 고정 — 새 파라미터(배열 등)가 스키마에 없으면 MCP 경로에서 문자열로 전달돼 실패할 수 있음. 이 경우 CLI 경로(`Scripts/ue-tool.sh call <tool> '<json>'`)가 정답

---

## 8. 멀티 인스턴스 오연결 — status 파일 BOM 파싱 실패 → env 폴백(3000) 침묵 라우팅 (2026-07-06 자동 신원 가드로 해소)

**해소 (2026-07-06) — CLI/브릿지 자동 신원 가드** ([DH:ue-tool-port-guard](../../../docs/ai-infra/dev-history/2026-07-06-ue-tool-port-guard.md)):

- `ue-tool.sh` 는 이 체크아웃의 status 파일에서 **포트를 자동 해석**하고, 매 플러그인 호출 전 `/mcp/status` 의 `projectDirectory` 를 이 체크아웃과 대조해 **다른 체크아웃이면 `exit 1` 차단**한다 (신원을 양성 확인하지 못하면 전부 차단하는 fail-closed). MCP 브릿지도 툴 호출을 에디터로 전달하기 직전 같은 신원 가드를 거친다.
- ⭐ **AI 에이전트 지침 — `ue-tool.sh` 실행 시 `--port` 를 지정하지 말 것**: 포트는 CLI 가 자동 해석하므로 에이전트가 명기할 필요가 없고, 명기하면 안 된다. 컨텍스트에서 주워온 포트(다른 체크아웃의 포트, 문서 예시의 3000 등)를 넣으면 오연결 위험만 생긴다(가드가 차단은 하나 무의미). 그냥 `bash Scripts/ue-tool.sh <command>` 로 실행 — **포트 미지정이 정답이자 가장 안전**. MCP 툴(`mcp__ue-llm-toolkit__*`)은 애초에 포트 인자가 없다(브릿지가 자동 해석·가드).
- **방어로 수동 확인은 유지**: 브릿지 변경은 **MCP 세션 재시작 후** 반영되므로, 재시작 전 세션의 MCP 툴은 아직 가드가 없다. 아래 수동 `project_path` 확인 절차는 그 경우 + 진단용으로 남긴다.

**룰 (배경 — 자동 가드 이전의 수동 회피 절차)**: 같은 프로젝트명을 다른 폴더에서 띄운 엔진이 공존할 수 있는 환경에서는, toolkit 작업 시작 시 `unreal_status` 의 `project_path` 가 **현재 프로젝트 루트와 일치하는지 확인**할 것. 브릿지의 멀티 인스턴스 라우팅(`.ue-llm-toolkit-status.json` → 포트 해석)이 어떤 이유로든 실패하면 env 폴백 URL(`localhost:3000`)로 **조용히** 넘어가며, 3000 에 다른 폴더 인스턴스가 떠 있으면 모든 MCP 호출이 엉뚱한 프로젝트를 조작한다.

**도입 근거 (2026-07-03 project_path 필드 검증 작업)**:
플러그인(C++)이 쓰는 `.ue-llm-toolkit-status.json` 이 UTF-8 BOM(U+FEFF) 포함으로 저장되어 브릿지 `resolveUnrealMcpUrl()` 의 `JSON.parse` 가 실패 → env 폴백 3000 → 다른 체크아웃 폴더의 인스턴스에 접속. `project_path` 가 다른 폴더 경로를 반환해 첫 검증에서 즉시 적발됐다. 브릿지에 BOM 스트립을 추가해 근본 수정 완료 ([DH:ue-toolkit-status-project-path](../../../docs/ai-infra/dev-history/2026-07-03-ue-toolkit-status-project-path.md) §5). 라우팅 인프라(2026-05-08)가 BOM 환경에서 그동안 사실상 무력화되어 있었던 사례.

**적용 절차**:
- toolkit 작업 첫 호출 = `unreal_status` → `connected` + **`project_path` 일치** 둘 다 확인 (이름 `project` 만으로 판단 금지)
- CLI 대안 = `bash Scripts/ue-tool.sh status` — 실행 중인 모든 에디터 인스턴스를 pid/포트/프로젝트 경로와 함께 나열하고 `(this checkout)` 마커로 내 인스턴스 표시 ([DH:ue-tool-status-instances](../../../docs/ai-infra/dev-history/2026-07-03-ue-tool-status-instances.md)). 멀티 인스턴스 전체 조망이 필요할 때 우선
- `project_path` 불일치 발견 시 = 라우팅 실패 신호. 브릿지 stderr 로그에서 `parse failed → env URL fallback` / `absent → env URL fallback` 검색 → status 파일 상태(존재/BOM/포트) 진단
- 구버전 브릿지(BOM 스트립 없음) 체크아웃에서는 status 파일에 BOM 이 있으면 이 함정이 그대로 재현됨 — 브릿지 최신화 또는 status 파일 재생성(에디터 재시작)으로 해소
- C++ 측 BOM 없는 쓰기 정정은 후속 (다음 플러그인 빌드 편승, DH §4.3). 정정 후에도 브릿지 스트립은 방어 코드로 유지

---

## 9. behavior_tree add/remove 의 node_index = "현재 전체 깊이 tree_index" (매 변경 재번호)

**룰**: `behavior_tree` MCP 도구의 `add_decorator`/`add_service`/`add_task`/`remove_*` 의 `node_index` 는 `inspect` 의 **`max_depth` 에 무관한 전체 깊이 traversal `tree_index`** 를 쓴다. `inspect` 를 `max_depth=1` 등으로 제한해 얻은 `tree_index` 를 그대로 넘기면 **다른 노드에 붙는다**. 또 add/remove 한 번마다 전체 `tree_index` 가 재번호되므로, 매 변경 후 **전체 깊이(기본 `max_depth`)로 재-inspect → 대상 노드의 현재 인덱스 재확인 → 작업 → 부착 위치 inspect 검증** 순서를 지킨다.

**증상**: `add_decorator node_index=N` 이 의도한 노드가 아니라, 전체 traversal 에서 N 번째인 엉뚱한 노드(예: 깊은 서브트리의 `Counter Light Parry`)에 부착. 반환 `target_node` 가 의도와 다름.

**도입 근거 (2026-07-06 잡몹 제자리 경계 배선)**: `inspect max_depth=1` 로 얻은 새 `Wait` 의 `tree_index`(11) 를 `add_decorator` 에 넘겼더니 전체 깊이 기준 11 번(`Counter Light Parry`)에 붙음. `remove_decorator`(`node_name` + `insert_position`)로 제거 후, 전체 깊이 재-inspect 로 새 `Wait` 의 실제 인덱스(16) 확인 → 재부착 → 검증으로 해소. 핸드오프가 "이 도구 신뢰 불가" 로 적었던 함정의 정확한 메커니즘 규명.

**적용 절차**:
- `inspect` 는 **전체 깊이(기본 `max_depth=50`)** 로 하고 그 `tree_index` 를 addressing 에 사용. depth 제한 inspect 의 인덱스를 add/remove 에 넘기지 말 것
- 매 add/remove 후 재-inspect(인덱스 재번호) → 다음 작업 대상 인덱스 재계산
- add 직후 반드시 inspect 로 **부착된 노드가 맞는지 검증**. 틀리면 remove 후 재시도
- 유니크한 `node_name` 이 있으면 remove/target 에 `node_name` 우선 (인덱스 드리프트 회피). 단 `add_decorator`/`add_service` 의 대상 지정은 `node_index` 라 유니크 인덱스 확보가 핵심
- `add_task`(자식 추가, `node_index`=부모 composite + `child_index`)와 `remove_child` 는 원래 안정적

---

## 10. 스켈레탈 컴포넌트 메시 교체 시 `SkinnedAsset` 단독 설정 = 재기동 롤백 (구형 `SkeletalMeshAsset` 이 로드 시 우선)

**룰**: BP 의 SkeletalMeshComponent 메시를 `blueprint_modify set_component_default` 로 교체할 때 `SkinnedAsset` 프로퍼티만 설정하면 **에디터 세션 안에서는 적용된 것처럼 보이지만, 재시작 후 로드 시 구형 `SkeletalMeshAsset` 프로퍼티(USkeletalMeshComponent 소유)가 `SkinnedAsset`(USkinnedMeshComponent 소유)을 덮어써 이전 메시로 되돌아간다.** 교체 후 반드시 python 으로 SCS 템플릿(`{BP}_C:{컴포넌트명}_GEN_VARIABLE`)을 로드해 `skeletal_mesh_asset` 을 함께 설정하고, `get_components` 조회에서 `SkeletalMesh=`(구형) 와 `SkinnedAsset=`(신형) 두 값이 **동일**한지 확인한다.

**증상**: 메시 교체 + 컴파일 + 저장까지 성공 로그가 찍히고 그 세션의 스폰/렌더도 정상인데, 에디터 재시작 후 스폰하면 이전 메시로 롤백. 신규 메시에만 있는 소켓이 해석되지 않아 부착물이 컴포넌트 원점으로 떨어지는 2차 증상 유발.

**도입 근거 (2026-07-14 Enemy001 조립 BP)**: Body 를 Boss01 바디 → DNA 바디로 `SkinnedAsset` 교체 후 저장했으나 크래시-재기동 뒤 fresh spawn 이 Boss01 바디로 되돌아옴. `get_components` 조회에서 `SkeletalMesh=Boss01 / SkinnedAsset=DNA바디` 로 이중 값 분열 확인. 템플릿 오브젝트(`BP_MH_Enemy001_001_C:Body_GEN_VARIABLE`)에 `set_editor_property("skeletal_mesh_asset", mesh)` 직접 설정으로 해소 (get_skinned_asset 도 자동 동기화됨). 이 잔존이 leader-pose 파츠를 다른 비례의 바디가 구동해 "머리/팔 어긋남" 시각 결함 + 신규 소켓 미해석("헤드 사라짐")의 근본 원인이었음.

**적용 절차**:
- 스켈레탈 컴포넌트 메시 교체 = ① `set_component_default` `SkinnedAsset` ② python 템플릿 `skeletal_mesh_asset` 설정 ③ 컴파일 + 저장 ④ `get_components` 로 두 프로퍼티 값 일치 확인 ⑤ **fresh spawn** 으로 실제 메시 검증 (기존 레벨 인스턴스는 인스턴스 오버라이드가 있을 수 있어 검증 대상 부적합)
- 레벨에 저장된 구 프리뷰 인스턴스는 템플릿 수정을 가리므로 검증 전 정리

---

## 11. 스켈레탈 메시 Skeleton 지정 — Python read-only 지만 `asset set_asset_property` 로 가능 / SkeletonFactory 생성은 손가락 본 root 붕괴

**룰 (2건)**:
1. `USkeletalMesh.Skeleton` 은 Python `set_editor_property` 에서 read-only 지만, **툴킷 `asset set_asset_property` (C++ FProperty 직접 세터) 로 지정 가능**. Boss02 시절 "GUI Assign Skeleton 필수" 제약은 이 경로로 해소됨 — GUI 대기 없이 스크립트 파이프라인에 편입 가능.
2. **SkeletonFactory("메시에서 스켈레톤 생성") 산출물 사용 금지** — MHC 어셈블리 바디 메시에서 스켈레톤을 자체 생성하면 **손가락 본 rest 가 root(원점)로 붕괴**한 스켈레톤이 나온다 (2회 재현, v1/v2 모두). 크로스 스켈레톤 애니 재생 시 translation retargeting 이 이 rest 를 참조해 손가락 정점이 원점으로 스트레치. 대안 = **검증된 기존 스켈레톤 복제** (예: `SK_MH_Boss01_Proto_Body` — 무기 소켓/확장 본/호환 등록까지 상속) 또는 레거시 FBX 임포터 자동 생성 스켈레톤.

**도입 근거 (2026-07-14 Enemy001 v2 재조립)**: From DNA 어셈블리 바디가 스켈레톤 None 으로 생성 → 사용자 GUI 없이 `asset set_asset_property Skeleton` 으로 지정 성공. 스켈레톤 자체는 Boss01 복제로 확보 (SkeletonFactory 손가락 결함 회피, 사용자 결정).

**적용 절차**:
- 메시 스켈레톤 지정 = `ue-tool.sh call asset '{"operation":"set_asset_property","asset_path":"<SKM>","property":"Skeleton","value":"<스켈레톤 오브젝트 경로>"}'` + `save_asset`
- 새 캐릭터 전용 스켈레톤이 필요하면 SkeletonFactory 대신 기존 전투 스켈레톤 복제(`asset duplicate`) — 소켓·호환·확장 본이 함께 상속됨. 복제 후 `compatible_skeletons` 에 원본 스켈레톤 추가(원본 소속 애니 재생용)
- ⚠ 크로스 스켈레톤(호환 등록) 애니 재생은 translation retargeting 으로 비례 왜곡 가능 — 프리뷰 판정은 ref pose 로, 실사용은 리타겟 정본 애니로

---

## 12. Volume 계열 액터를 `spawn_actor`/python 스폰으로 생성하면 브러시가 비어 무기능 — `BRUSH ADDVOLUME` exec 사용

**룰 (2건)**:
1. `NavMeshBoundsVolume` 등 **AVolume 파생 액터를 툴킷 `spawn_actor` 또는 python `spawn_actor_from_class` 로 생성 금지** — 둘 다 plain `SpawnActor` 경로라 브러시 지오메트리가 생성되지 않는다 (`get_actor_bounds` extent = (0,0,0)). 액터는 존재하고 `RecastNavMesh-Default` 까지 자동 생성되지만 **네비 타일은 깔리지 않는 침묵 무기능 상태**가 된다. `UBrushBuilder::Build` 는 스크립트 미노출이라 python 사후 보정도 불가.
2. **정규 경로 = 콘솔 exec `BRUSH MOVETO` → `BRUSH ADDVOLUME CLASS=<볼륨 클래스>`** — 빌더 브러시 지오메트리를 볼륨으로 복사하는 에디터 정규 메커니즘 (`EditorServer.cpp` `Exec_Brush`, UE 5.7 실측). 생성 후 `move_actor` 로 액터 스케일 조정 → `RebuildNavigation`.

**도입 근거 (2026-07-16 EmptyLevel 네비 메시 추가)**: `spawn_actor` 로 만든 `NavMeshBoundsVolume` 이 extent (0,0,0) — RecastNavMesh 액터 생성만 보고 성공 판정할 뻔함. `ProjectPointToNavigation` 3지점 투영으로 타일 부재를 검출 → `BRUSH ADDVOLUME` 재생성으로 해소 (extent 1000×1000×100 정상).

**적용 절차**:
- `BRUSH MOVETO X= Y= Z=` (빌더 브러시 위치) → `BRUSH ADDVOLUME CLASS=NavMeshBoundsVolume` → `move_actor` 스케일 → `RebuildNavigation`
- **검증은 액터 존재가 아니라 실효 데이터로** — ① 볼륨 `get_actor_bounds` extent ≠ 0 ② `unreal.NavigationSystemV1.project_point_to_navigation(world, pt, None, None, extent)` 바닥 지점 투영 성공 (인자 5개 명시 — `nav_data`/`filter_class` 생략 시 TypeError)

---

## 13. blueprint_modify 노드 배선 함정 모음 — enum 리터럴 침묵 실패 / 풀패스 요구 / 그래프명 정확 일치

**룰 (5건, EventGraph/함수 그래프 노드 배선 시)**:
1. **`EqualEqual_ByteByte` 의 raw byte 핀에는 enum 리터럴이 안 들어간다 (침묵 실패)** — `set_pin_value` 가 성공 메시지를 반환하지만 값은 0 유지. enum 비교 노드가 필요하면 에디터 수동 배치, 툴로는 오브젝트 동일성 비교(`EqualEqual_ObjectObject`) 등으로 우회
2. **와일드카드 핀은 타입 해소 후에 값 설정** — `Map_Find` 의 `Key` 핀은 `TargetMap` 을 먼저 연결해 타입이 해소된 뒤에는 enum 리터럴이 정상 적용된다. 배선 순서 = 컨테이너 연결 → 값 설정 → 재조회 검증
3. **엔진 함수 라이브러리는 풀패스 필수** — `target_class: "/Script/Engine.BlueprintMapLibrary"` (짧은 이름 `BlueprintMapLibrary` 는 "not found"). 프로젝트 C++ self 함수는 `"/Script/Proto_NAVI.NaviAnimInstance"` 형식
4. **`add_nodes` 배치 스펙 필드명은 `{"type": ..., "params": ...}`** — 단건 `add_node` 의 `node_type`/`node_params` 와 다르다
5. **그래프명은 저장된 실명과 정확 일치해야 한다 (끝 공백 포함)** — 함수 그래프명에 공백이 섞여 있을 수 있음 (실사례: `ABP_Hero_Base` 의 `Update_UpperBodyOverlay ` 끝 공백 1개 — 해당 에셋은 2026-07-16 사용자가 공백 제거로 개명해 현재는 정상이나, 룰 자체는 유효). `get_graph_summary` 로 실명을 먼저 조회해 그대로 사용

**증상**: (1) enum 비교 분기가 항상 기본값(0)과 비교되어 오동작 — 호출 결과만 보면 성공. (3)(5) "not found" 에러. (4) 파라미터 무시된 기본 노드 생성.

**도입 근거 (2026-07-15 상체 오버레이 위상 동기화 ABP 배선)**:
`ABP_Hero_Base` 의 `Update_UpperBodyOverlay `(당시 끝 공백 — 이후 개명됨) 함수에 상태 라인(Map_Find → getter → VariableSet) 4세트를 배선하며 전부 실측. `EqualEqual_ByteByte` enum 리터럴 침묵 실패는 set_pin_value 성공 메시지 때문에 PIE 전까지 발견이 늦어질 수 있는 최상급 함정 — 반면 Map_Find Key 는 TargetMap 연결 후 정상 적용됐다 (와일드카드 해소 여부가 갈랐음).

**적용 절차**:
- enum 값이 걸리는 핀은 설정 후 **반드시 `get_node` 로 재조회해 default_value 를 눈으로 확인** (성공 메시지 신뢰 금지)
- 와일드카드 핀(컨테이너 Key/Value 등)은 타입을 해소하는 연결부터 배선
- 함수 호출 노드 생성 전 target_class 풀패스 확정, 그래프 대상 작업 전 `get_graph_summary` 로 그래프 실명 확인
- 배선 완료 후 `get_exec_chain` + `compile` (0 errors) 로 체인 전체 검증

---

## 14. `niagara spawn_system` 레벨 스폰 = 아웃라이너/액터 열거 불가시 배치 — 사용자 레벨 테스트 스폰 금지

**룰 (4건)**:
1. **`niagara spawn_system` 으로 레벨에 VFX 배치 절대 금지 (사용자 지시, 2026-07-16).** 스폰 산출물은 `EditorActorSubsystem.get_all_level_actors()` / NiagaraActor 클래스 필터 / 아웃라이너 어디에도 안 잡히는 유령 액터로 생성되며 (라벨 조회 실패 + 다중 스폰 시 라벨이 마지막 것으로 동일 부여 + `destroy_actor()` 무반응 결함까지 확인), 사용자와 Claude 양쪽 모두 GUI/표준 API 로 제거할 수 없다.
2. **레벨 배치가 필요하면 반드시 정규 액터 방식** — `EditorActorSubsystem.spawn_actor_from_object(NiagaraSystem 에셋, 위치)` (python) 로 NiagaraActor 를 스폰. 아웃라이너에 표시되고 사용자가 Del 키로 지울 수 있는 배치만 허용. 스폰 후 라벨 명시 부여 + 좌표 기록.
3. **시각 검증은 PIE 실측(사용자 플레이) 우선.** 레벨 스폰은 ① 사용자 사전 고지+동의 ② 라벨·좌표 기록 ③ **제거 경로를 스폰 전에 검증** (스폰→즉시 제거 시험 1회) 후에만.
4. **사용자 에디터 작업 중 `asset save_all` / 뷰포트 카메라 조작 금지** — save_all 은 사용자의 미저장 작업(레벨/시퀀스)을 함께 저장해 버리고 (실사고: 작업 중이던 `LS_Execution_01.umap` 에 테스트 액터가 구워짐), 카메라 조작은 작업 흐름을 끊는다. 저장은 대상 에셋 개별 저장(`save_asset`)으로 한정.

**도입 근거 (2026-07-16 B63 스케일 검증)**: `NS_Hit_Slash_Direction_Navi` 스케일 비교용 2개 스폰 (0,±200,150) → 라벨 매칭 제거 실패 + NiagaraActor 열거 0건 + 아웃라이너 부재로 사용자가 레벨 시퀀스 작업 중 제거 불가 보고. ObjectIterator 로 owner 추적해서야 제거 성공 (owner 라벨이 둘 다 `ScaleTest_3x` — 첫 스폰 라벨 소실 결함). **이전 세션에서도 동일 함정 발생 이력** (사용자 증언) — 세션 간 기억 소실로 재발한 케이스라 본 파일에 영구 기록.

**적용 절차 (비상 제거)**:
- `unreal.ObjectIterator(unreal.NiagaraComponent)` 순회 → `get_asset().get_name()` 대상 에셋 매칭 + 스폰 좌표 반경 + 라벨 prefix 3조건 스코프 → **`comp.destroy_component(comp)`** (렌더링 즉사 — 실증 경로). `owner.destroy_actor()` / `EditorActorSubsystem.destroy_actor()` 는 이 유령 액터에 무반응 (False 반환) — 액터 껍데기는 레벨 리로드로 정리
- 무차별 파괴 금지 — 반드시 자기 세션이 기록한 좌표/라벨/에셋으로 한정
- 오염된 맵이 저장까지 됐으면: 컴포넌트 파괴 후 사용자 판단 하에 맵 재저장 또는 리로드 (NS 에셋 참조가 맵에 안 남았으면 리로드 후 재렌더링 없음)

---

## 15. `execute_script` 파이썬에서 Interchange 임포트 = TaskGraph RecursionGuard 어설트 → 에디터 즉사

**룰**: `execute_script`(python) 안에서 `unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks()` 를 **factory 미지정**으로 호출하지 말 것. UE 5.7 기본 임포터인 Interchange 가 태스크 그래프 대기를 재진입시켜 `Assertion failed: ++Queue(QueueIndex).RecursionGuard == 1 (TaskGraph.cpp:689)` 로 에디터가 즉사한다. 콜스택 = PythonScriptPlugin → AssetTools → InterchangeEngine → TaskGraph. 툴킷 MCP 태스크 큐(게임 스레드) 내부 실행이라 재진입 조건이 항상 성립.

**회피**: `AssetImportTask.factory` 에 **레거시 팩토리를 명시 지정**해 Interchange 를 우회한다 — 텍스처는 `t.set_editor_property('factory', unreal.TextureFactory())`. (FBX 계열은 툴킷 전용 도구 `asset_import`/`retarget import_fbx` 사용 — 크래시 이력 없음.)

**도입 근거 (2026-07-16)**: Peril `!!` 텍스처 2장 in-place 교체 임포트 중 실사고 — 사용자 레벨 시퀀스 작업 세션의 에디터가 통째로 크래시. 디스크 기록 전 어설트라 에셋 손상은 없었음.

---

## 16. `execute_script` 파이썬에서 `load_level`(맵 전환) = 액터 카운팅 이터레이터 stale World 크래시 → 에디터 즉사

**룰**: `execute_script`(python) 안에서 `LevelEditorSubsystem.load_level()` / `EditorLoadingAndSavingUtils.load_map()` 등 **현재 월드를 교체하는 호출을 하지 말 것**. 툴킷이 모든 파이썬 스크립트 전후로 액터 수를 세는데(`actors created: N`), 맵 전환으로 구 월드가 파괴된 상태에서 그 카운팅이 `TActorIterator` 를 stale World 에 돌려 `EXCEPTION_ACCESS_VIOLATION reading 0xffffffffffffffff` (`FActorIteratorState::FActorIteratorState`, EngineUtils.h:205) 로 에디터가 즉사한다. v1.1.1 stale World 수정과 같은 계열의 별도 경로.

**회피**: 맵 전환은 MCP 로 하지 않는다 — ① 사용자에게 GUI(File > Open Level)로 열어 달라고 요청, 또는 ② 에디터 실행 시 커맨드라인 인자로 맵 경로 지정. 전환 후의 액터 조회/수정은 안전.

**도입 근거 (2026-07-18)**: 포토리얼 설정 재적용 작업 중 `load_level("/Game/Level/P_Navi_ProtoBuild_05")` 실행 직후 크래시 실사고 (crash `UECC-Windows-662FB0C0...`). 더티 패키지 0 상태라 에셋 손상 없음.

---

## 17. `niagara set_module_parameter` 이미터 이름 조회가 복제 시스템에서 침묵 실패 → `emitter_index` 사용

**룰**: `asset duplicate` 로 복제한 NiagaraSystem 에 `set_module_parameter` 를 쓸 때 `emitter_name` 매칭이 "Emitter 'X' not found" 로 실패할 수 있다 (같은 이름이 `inspect`/`get_module_parameters` 에서는 정상 열거·조회됨 — 읽기/쓰기 경로의 이미터 해석이 다름). 이때 **`emitter_index`(inspect 열거 순서) 로 지정하면 전 이미터 정상 동작**.

**회피**: 복제 시스템 대상 쓰기 작업은 처음부터 `emitter_index` 루프로 수행 (`inspect` 로 개수 확인 → 0..N-1). 이름 방식이 1건이라도 "not found" 를 내면 이름 재시도 대신 즉시 인덱스로 전환.

**도입 근거 (2026-07-20)**: RealisticBlood `_Navi` 5종 → `_Dark` 복제 후 컬러 일괄 세팅에서 이름 방식이 시스템마다 1개 이미터만 성공(나머지 not found, 2회 재현). 인덱스 방식 전환으로 23/23 전부 성공. 참고 — 같은 세션에서 연속 세팅+저장 직후 나이아가라 컴파일로 플러그인이 수십 초 무응답이 될 수 있음 (크래시 아님 — status 재확인 후 속행).
---

## 18. `set_cdo_default` 맵/열거형 값은 "표시 순서 인덱스" 로 해석 — 내부명 문자열은 침묵 오염

**룰 (3건, UserDefinedEnum 값을 갖는 BP 프로퍼티를 툴로 설정할 때)**:
1. **값은 표시 순서 인덱스(정수)로 전달** — `TMap<*, E_UserEnum>` 류를 `set_cdo_default`(CLI JSON 오브젝트)로 설정할 때, 값 숫자는 내부 `NewEnumeratorN` 번호가 아니라 **에디터 표시 순서 인덱스**로 해석된다. 표시 순서는 `asset modify_enum` 응답의 `entries[].index` 가 권위 (내부 번호와 다를 수 있음 — 실사례: `E_UpperBodyState` 는 Default(NewEnumerator6) 가 표시 0번)
2. **내부명 문자열(`NewEnumeratorN`) 전달 금지 — 침묵 오염** — 성공 메시지가 뜨지만 모든 값이 표시 인덱스 0(예: Default)으로 들어간다. 표시명 문자열("Walk" 등)도 동일하게 침묵 실패했다
3. **python 직접 세팅도 불가** — CDO 의 해당 TMap 에 dict/int 를 `set_editor_property` 로 넣으면 `NativizeProperty: Cannot nativize 'int' (ByteProperty)` — UserDefinedEnum byte 값은 python 에서 생성 불가. 단 **typed `unreal.Map` 을 CDO 에서 받아 구조체 값(맵 값이 USTRUCT 인 경우)을 제자리 수정하는 것은 정상** (`UpperBodyOverlaySyncMetaMap` 실증)

**증상**: 맵 설정 성공 메시지 후 `get_defaults` 재조회 시 모든 값이 같은 엔트리(표시 0번)로 통일돼 있음. 런타임에선 상태 판정이 전부 한 상태로 뭉개짐.

**도입 근거 (2026-07-16 Crouch 상체 블렌드 확장)**:
`UpperBodyPoseMap`(포즈→`E_UpperBodyState`) 에 Crouch 행을 추가하며 내부명 문자열로 설정 → 7행 전부 `NewEnumerator6`(Default) 오염. §2 의 set→save→재조회 3종 묶음 검증이 즉시 적발. 표시명 문자열 재시도도 동일 실패, **표시 인덱스 정수** 전달로 해소 (Idle=1, Walk=2, … 표시 순서 기준). 같은 세션에서 맵 값이 USTRUCT 인 `UpperBodyOverlaySyncMetaMap` 은 python typed Map 제자리 수정으로 정상 처리됨.

**적용 절차**:
- enum 값 설정 전 `asset modify_enum`(무변경 호출도 가능)으로 **표시 순서 ↔ 내부명 대응표 확보** → 표시 인덱스 정수로 값 전달
- 설정 후 **반드시 `get_defaults` 재조회로 값 분포 확인** (전부 동일 값 = 오염 신호) — §2 3종 묶음 정합
- 맵 값이 구조체면 python typed `unreal.Map` 제자리 수정 경로 사용, enum 이면 CLI 표시 인덱스 경로 사용

---

## 19. `behavior_tree add_decorator` 두 번째 데코 = 런타임 트리 침묵 미반영 + 그래프 잔재 (-1 인덱스) — 데코 다중 부착은 GUI

**룰**: 이미 데코레이터가 1개 이상 붙은 노드에 `add_decorator` 를 호출하면 **런타임 트리에 반영되지 않고**(노드 카운트 가드가 `expected N+1, got N` 으로 차단) 그래프에는 인덱스 `-1` 로 표시되는 잔재 서브노드가 남는다. 이 잔재는 `cleanup_orphans` 로 검출되지 않으며(데코는 독립 UEdGraphNode 가 아니라 컴포지트 그래프 노드의 서브노드), **GUI 로 잔재를 삭제하면 같은 노드의 정상 데코까지 함께 삭제**된다. 한 노드에 데코 2개 이상이 필요하면 **부착은 전부 GUI 로, 설정은 toolkit `set_property`(비구조 연산 — 안전) 로** 분담한다.

**증상**:
- `add_decorator` 가 가드 에러 반환 (`node_count_before=N, node_count_after=N, node_count_expected=N+1`)
- inspect 에 신규 데코 부재, 전체 노드 수 불변 (다른 서브트리 소실도 없음 — 가드 메시지의 "dropped unrelated subtree" 는 최악 가정)
- BT 에디터 그래프에 해당 데코가 **인덱스 -1** 로 표시 (컴파일 제외 상태)
- 잔재를 GUI 삭제 시 이웃 정상 데코 동반 소실 (2026-07-20 `b1275f724` / 2026-07-21 재배선에서 각 1회 실증)

**도입 근거 (2026-07-21 역방향 처형 배선 재적용)**:
develop 머지로 소실된 보스 BT 처형 분기 재구축 중 Sequence 에 두 번째 데코(`Execution Range Set`) 부착이 2회 연속 같은 가드 실패로 재현. 첫 부착(빈 노드)은 인라인 프로퍼티 포함 정상 작동. 2026-07-20 최초 배선 세션의 "고아 데코 노드 GUI 삭제 + 재부착" 사건과 동일 결함으로 확정 — 당시는 가드 부재로 저장 후 fresh load 에서야 발견됐고, 현재는 노드 카운트 가드(2026-07-21)가 호출 시점에 차단한다.

**적용 절차**:
- 노드당 데코 1개까지는 toolkit `add_decorator` 허용 (인라인 프로퍼티는 `BlackboardKey` 구조체 문법 `(SelectedKeyName=\"키\")` 사용)
- 데코 2개 이상 필요 시: 사용자 GUI 로 빈 `Blackboard` 데코를 필요 개수만큼 부착 → toolkit `set_property` 로 NodeName/BlackboardKey/연산/FlowAbortMode 설정 → `get_node` 재조회 검증 → 저장 → fresh load 검증
- 가드 에러 발생 시: 저장 금지 → 패키지 리로드(`EditorLoadingAndSavingUtils.reload_packages`, 미저장 편집 전체 폐기 주의) → 재시도하지 말고 GUI 경로로 전환
- float 키 데코는 `ArithmeticOperation` 기본값이 `Equal` 이므로 `> 0` 의도면 `Greater` 명시 설정 필수 (bt-node-reference §1.9 함정과 동일 계열)

---

## 20. CurveFloat CSV in-place 재임포트 — 라이브 참조 세션에서 에디터 크래시 + 저장 유실

**룰**: `execute_python_code` 에서 `CSVImportFactory` + `replace_existing` 으로 **기존 CurveFloat 를 같은 경로에 재임포트**하는 것은 "에디터 부팅 직후 + PIE 실행 전 + 해당 에셋 에디터 미오픈" 안전 창에서만 수행할 것. PIE 를 이미 돌린 세션(프리셋/월드가 커브 객체를 로드·참조 중)이나 관련 에디터 창이 열린 상태에서 실행하면 구 객체 파괴 → stale 참조로 에디터 크래시(즉사 또는 종료 시 teardown 크래시). 또한 크래시가 얽힌 세션에서는 `save_asset` 이 `True` 를 반환해도 **디스크에 구 데이터가 남는 저장 유실**이 발생할 수 있다.

**회피**:
- 재임포트 전 `AssetEditorSubsystem.close_all_editors_for_asset()` 선행 (필요조건이지 충분조건 아님)
- PIE 를 이미 돌린 세션에서 커브 수정이 필요하면 **에디터 재시작 후 부팅 직후에 수행**
- 반영 검증은 메모리 샘플링(`get_float_value`)만 믿지 말고 **디스크 기준**(`git status`/`diff` 로 M 확인, untracked 신규면 mtime+재기동 후 재샘플링)으로 확정
- 배경: `CurveFloat.FloatCurve` 는 protected UPROPERTY 라 python `set_editor_property` / toolkit `asset set_asset_property` 모두 불가("Unsupported property type") → CSV 재임포트가 유일한 무인 편집 경로. 신규 커브 생성(fresh import)은 크래시 이력 없음 — 위험은 in-place 교체에 한정.

**도입 근거 (2026-07-22, 패리 슬로모 커브 튜닝 중 실사고 2건)**:
1. `Curve_ParrySlowmo` 재임포트+저장(SAVED: True) 후 에디터 종료 시 AnimationEditor teardown 에서 액세스 바이올레이션 + **저장본이 구 데이터로 잔존** (git clean 상태로 발견 — 재시도에서 git M 검증으로 확정)
2. PIE 테스트를 돌린 세션에서 `Curve_ParrySlowmo_Casual` 재임포트 실행 중 에디터 즉사 (같은 코드가 부팅 직후 세션에서는 2회 정상 동작)

---

## 21. 마스터 리컴파일 직후 MI 재부모 — 렌더 프록시 살아있으면 UniformExpressionCache assert 즉사

**룰**: `set_material_instance_parent()` 로 MI 를 **막 리컴파일한 마스터**로 재부모하는 작업은, 그 MI(또는 자식 MI)를 그리는 렌더 프록시가 살아있는 상태(해당 프랍이 배치된 레벨 로드 중)에서 실행하지 말 것. `UniformExpressionCache.CachedUniformExpressionShaderMap == Material.GetRenderingThreadShaderMap()` assert 로 에디터 즉사한다.

**회피**:
- 재부모가 필요한 세션은 `launch-editor.ps1 -MapPath /Game/Levels/DefaultLevel` 로 **해당 프랍이 없는 빈 맵에서 기동** 후 수행 (§16 맵 전환 함정의 정규 우회로와 동일 채널)
- 순서도 안전하게: **재부모 먼저**(양쪽 다 안정 컴파일 상태) → 그 다음 마스터 그래프 수정+리컴파일 (마스터 리컴파일 자체는 자식 프록시 살아있어도 안전 — M_Asset 전례)
- 크래시로 유실되기 쉬운 다단계 머티리얼 수술은 단계별 `save_asset` 즉시 저장 (사용자 사전 허용 받고)

**도입 근거 (2026-07-24, Field_Props 마스터 분리 중 실사고)**: `M_FieldProp`(Basic_MM 복제본) 변위 체인 저작+리컴파일 직후 `Armors_MM_Inst` 재부모 실행 → 스타트업 맵(AITestLevel)의 `Pillar_Stone_MM_Inst_Inst` 프록시가 살아있어 assert 즉사. 빈 맵(DefaultLevel) 재기동 후 같은 재부모가 정상 동작.

**확장 (같은 날 2차 실사고)**: 재부모뿐 아니라 **`set_expression_property`(샘플러 타입 등 표현식 프로퍼티 수정)도 같은 크래시 부류** — MI 퍼뮤테이션이 컴파일 에러(체커 폴백) 상태로 메인 레벨에 그려지는 중에 실행하자 에디터 즉사. 라이브 프록시가 있는 세션에서의 머티리얼 그래프/프로퍼티 수술 전반을 빈 맵 세션으로 우회할 것.

**부속 footgun — MNS enum 값 표기**: `set_expression_property(..., "SamplerType", "SAMPLERTYPE_LINEAR_GRAYSCALE")` 은 **True 를 반환하면서 침묵 무시**된다. 정답 표기 = getter 가 돌려주는 형식 그대로 (`SAMPLERTYPE_LinearGrayscale`). 설정 후 반드시 `get_expression_property` 재조회로 반영 확인 (미반영 샘플러/텍스처 미스매치 = MI 컴파일 에러 = 체커 폴백, DH:graphics-settings-menu §4 계열).

---

## 22. SceneCapture2D 는 Nanite Tessellation 변위 강도 판정 채널로 부적합 — 실뷰포트/PIE 보다 약하게 렌더

**룰**: 변위(displacement) 강도·깊이의 시각 판정을 SceneCapture2D 캡처로 하지 말 것. 캡처에는 변위가 실제 뷰포트/PIE 보다 훨씬 약하게 나타나 "부족해 보임 → 증폭" 오판을 유도한다. 변위 유무(가동 여부) 확인 채널로만 쓰고, **강도 튜닝의 유일 게이트 = 사용자 육안 (에디터 뷰포트/PIE)**.

**도입 근거 (2026-07-24, 석판 변위 튜닝 실사고)**: SceneCapture 기준으로 문양 릴리프가 약해 보여 height 대비·Contrast 노브를 연속 상향 → 사용자가 PIE 에서 확인하니 과도한 요철로 어색. SLW 물 판정 부적합(§4 보강, DH:graphics-settings-menu)과 같은 "관측 도구가 거짓말한다" 부류 — SceneCapture 는 메인 뷰와 렌더 경로 충실도가 다르다.

---

## 23. 텍스처 "삭제→재임포트" 교체 사이클이 마스터 노드 기본값을 NULL 로 끊음 — PIE 한정 체커 폴백

**룰**: 텍스처를 갱신할 때 쓰는 "MI 임시 재지정 → force delete → 재임포트 → MI 재지정" 사이클은 **MI 오버라이드만 복구하고, 그 텍스처를 기본값으로 물고 있던 마스터 샘플러 노드의 참조는 NULL 로 남긴다**. 마스터 기본값이 NULL 이면 에디터 뷰포트는 정상인데 **게임 경로 MI 컴파일이 `Param2D> Found NULL` 로 실패 → PIE 에서만 기본 체커 폴백** (품질 절환/재시작과 무관하게 지속).

**회피**:
- 마스터 텍스처 파라미터의 노드 기본값에는 **교체 사이클을 타는 텍스처를 물리지 말 것** — 중립/불변 에셋(예: `T_DisplacementNeutral_H`)만 기본값으로 사용. 교체 대상 텍스처는 MI 오버라이드로만 참조
- 증상 진단 채널: "에디터는 정상 + PIE 만 체커" 패턴이면 출력 로그에서 `Failed to compile Material Instance` + `Found NULL` grep → `get_material_default_texture_parameter_value` 전수 덤프로 NULL 파라미터 특정

**도입 근거 (2026-07-25, 석판 러프니스 v2 교체 실사고)**: `Roughness HQ` 노드 기본값이 v1 텍스처였는데 v2 교체의 force delete 가 참조를 끊음 → 사용자 PIE 에서 지속 체커. 에디터 A/B 는 정상이라 "온디맨드 컴파일 일시 현상" 으로 오판할 뻔함 — 로그 grep 으로 확정.

---

## 24. MaterialNodeService 연결 제약 — ComponentMask 입력 불가 / StaticSwitch 출력 거부

**룰**: `MaterialNodeService.connect_expressions` 로 다음 두 조합은 **소스 무관하게 실패**한다 (에러 없이 `False` 반환).

| 조합 | 증상 |
|------|------|
| 임의 노드 → **ComponentMask 의 Input** | 항상 False. 텍스처 샘플러(타입 명확)로 시도해도 실패 |
| StaticSwitch/QualitySwitch 출력 → ComponentMask Input | 위와 동일 |

**회피 — 채널 핀 직접 사용**: 마스크 노드를 만들지 말고 **텍스처 샘플러의 `R`/`G`/`B` 개별 출력 핀**을 쓴다. 채널 분기가 필요하면 채널별로 스위치를 만들고 `AppendVector` 로 재조립한다.

```
QS_R(Default=HQ.R, Low=ORG.R) ┐
QS_G(...)                     ├→ Append1 → Multiply(N_int) ┐
QS_B(...) ────────────────────┴──────────────────────────  ├→ Append2 → Normal 출력
```

**부속 룰 — 파라미터 스위치 3개는 같은 이름으로**: 채널별 `StaticSwitchParameter` 를 **동일 이름**(예: `Enable HQ Normal`)으로 만들면 UE 가 단일 파라미터로 취급해 노브가 하나로 합쳐진다. `MaterialExpressionStaticSwitch`(비파라미터)는 Value 입력 배선이 따로 필요하므로 쓰지 말 것.

**부속 룰 — 기존 노드 재배선보다 새 체인 + `connect_to_output`**: 기존 노드의 입력 재배선(`disconnect_input` 후 재연결)은 실패율이 높다. 새 노드로 체인을 구성해 `connect_to_output` 으로 머티리얼 출력에 직접 물리는 편이 확실하다 (기존 체인은 orphan 으로 남아도 컴파일에서 자연 제외).

**도입 근거 (2026-07-26, 석판 HQ 노멀 분기 신설)**: 노멀 채널 분리를 ComponentMask 로 시도해 6회 연속 실패 → 채널 핀 방식으로 전환해 1회 성공.

---

## 25. AnimSequence 데이터 모델 외부 변경 = Persona 프리뷰 스테일 (애셋은 정상) + `load_asset` 은 재로드가 아님

**룰 — 두 가지를 분리해서 기억할 것**

1. **`AnimationDataController` 로 시퀀스를 변경하면, 그 애셋을 열어둔 Persona 탭은 갱신되지 않는다.** 뷰포트가 레퍼런스 포즈(직립)를 보여줘 "모션이 통째로 날아간 것처럼" 보인다. 애셋은 멀쩡하다. **탭을 닫고 다시 열면(또는 콘텐츠 브라우저 우클릭 → 리로드) 정상 표시된다.**
2. **`unreal.load_asset()` 은 디스크 재로드가 아니다.** 이미 로드된 동일 in-memory 객체를 돌려준다. 저장 직후 `load_asset` 으로 다시 읽고 "디스크 검증 완료" 라고 판단하면 **자기 자신을 검증한 것**이 된다.

**검증은 프레임 단위 원시 + 압축 양쪽으로**: 시간 기반 `get_bone_pose_for_time` 만으로는 부족하다. 아래 4개를 같이 본다.

| 확인 항목 | API | 의미 |
|---|---|---|
| 재생 길이 | `get_sequence_length` | 몽타주 길이의 원천 |
| 원시 프레임/키 | `get_num_frames` / `get_num_keys` | 소스 데이터 모델 |
| **압축 데이터** | `get_editor_property("number_of_sampled_frames" / "number_of_sampled_keys")` | **실제 재생이 쓰는 쪽** |
| 본 트랙 수 | `get_animation_track_names` | 트랙 유실 여부 |

`number_of_sampled_*` 가 변경 후 값과 일치하면 압축까지 재빌드된 것이다. 여기까지 확인하고도 화면이 다르면 프리뷰 스테일을 의심한다 — **원본 애셋을 나란히 열어 대조**하면 애셋 문제인지 프리뷰 문제인지 1회에 갈린다.

**tail 트림 절차 (노티/커브 0 인 클립 한정)**

`unreal.AnimationLibrary.trim_animation_sequence` 는 **존재하지 않는다**. 컨트롤러를 쓰되 인자는 `int` 가 아니라 `FrameNumber` 구조체여야 한다.

```python
def FN(v):
    f = unreal.FrameNumber(); f.value = v; return f

ctrl = anim_seq.controller
try:
    ctrl.open_bracket("NaviTrimTail", False)
    ctrl.resize_in_frames(FN(keep), FN(keep), FN(total))   # [keep, total] 구간 제거
finally:
    ctrl.close_bracket(False)          # 예외 시 브래킷 미닫힘 방지 — finally 필수
unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
```

노티/커브가 있는 클립은 이 방식 대신 툴킷 `anim_edit`(CLI `ue-tool.sh`) 를 쓴다 — 노티 절대시간 보존 로직이 들어 있다.

**도입 근거 (2026-07-27, Stagger 리액션 tail 트림 4종)**: 정지 tail 을 잘라낸 뒤 원시 포즈 조회로 "타이밍 전 구간 원본 일치" 를 확인하고 정상 판정했으나, 사용자가 Persona 에서 열어보니 모션이 전혀 없었다. 재조사 결과 원시·압축·본 트랙 모두 정상이었고 실제 원인은 프리뷰 스테일 — **리로드로 해결**. 같은 세션에서 `load_asset` 재호출을 "디스크 재로드 검증" 으로 착각한 오판, 그리고 범위 밖 샘플이 identity(0.0) 를 반환하는 것을 "데이터 잔존" 으로 뒤집어 라벨링한 오판이 함께 있었다.

---

## 23. 소프트 참조 배열이 많은 컴포넌트 CDO 를 Python 으로 덤프 = 대량 동기 로드로 에디터 무응답·크래시

**룰**: BP CDO 에서 `get_component_by_class(...)` 로 컴포넌트를 얻은 뒤, **`TSoftObjectPtr` 배열 프로퍼티를 순회하며 `.get()` / `get_path_name()` 으로 해석하지 말 것.** 미로드 소프트 참조는 접근 순간 **동기 로드**되며, 배열이 여러 개·수십 항목이면 MCP 게임스레드 태스크가 수 분~무한 무응답에 빠지고 에디터가 죽는다.

**증상**: `execute_python_code` 가 응답 없이 백그라운드로 밀린 뒤 1800초 타임아웃, 그 사이 에디터는 크래시하거나 응답 불가. 스크립트 자체에는 오류가 없어 원인이 안 보인다.

**회피**:
- 배선 확인은 **C++ 소스 / `.uasset` 바이너리 grep 으로 오프라인 조사** (`grep -aoE "/Game/[A-Za-z0-9_/]+"`). 에디터를 켤 필요조차 없다
- 굳이 런타임 조회가 필요하면 **개수만** 읽거나(`len(arr)`), 해석 없이 소프트 경로 문자열만 취한다. 항목 해석은 절대 배열 전체에 걸지 말 것
- 사운드·나이아가라·몽타주처럼 **에셋 참조를 대량 보유한 컴포넌트**가 특히 위험

**도입 근거 (2026-07-27, 가드 SFX 배선 조사)**: `UNaviCombatAudioComponent`(사운드 배열 14종, 총 ~150 참조) CDO 를 두 번 조회해 **두 번 다 에디터가 죽었다**. 결국 C++ 소스를 직접 읽어 배선을 파악했고, 그 과정에서 오히려 진짜 원인(BeginPlay 하드코딩이 UPROPERTY 를 무시)을 찾았다 — **오프라인 조사가 더 빠르고 더 정확했던 사례**.

---

## 누적 정책

- 신규 함정 발견 시 본 파일에 섹션 1개 추가 (번호 증가)
- 각 섹션은 **룰 / 도입 근거 / 적용 절차** 3 sub-section 유지
- 절차 변경 시 해당 섹션만 수정. 다른 섹션 영향 없음
- git 커밋 시 본 파일도 같이 — 팀 공유 자산
