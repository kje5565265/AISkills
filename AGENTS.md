# AGENTS.md

## AGENTS.local.md

프로젝트 루트에 `AGENTS.local.md`가 있으면 Codex는 `AGENTS.md`를 로드할 때 이 로컬 파일도 반드시 함께 로드한다. `AGENTS.local.md`는 개인 PC 전용 Codex 룰 파일이다.

이 파일은 Codex가 이 저장소에서 작업할 때 참고하는 가이드입니다.

Codex는 본 프로젝트에서 주로 **구현 전용 에이전트**로 사용합니다. Claude Code에서 작성한 사양서와 개발 플랜을 바탕으로, Codex는 구현 전 한 번 더 코드/데이터/사양 정합성을 검증한 뒤 실제 코드 수정과 빌드 검증을 수행합니다.

## 프로젝트 개요

Proto_NAVI는 Unreal Engine 5.7 기반 3인칭 액션 게임(세키로 스타일 전투)으로, Steam/PC/콘솔 출시를 목표로 합니다. MetaHuman 캐릭터, Gameplay Ability System (GAS), Motion Matching 애니메이션, 커스텀 가중 충돌/넉백 시스템을 사용합니다.

단일 C++ 모듈: `Proto_NAVI` (서브모듈 없음). 로컬 플러그인: **KawaiiPhysics**, **HitReactionPro**

## 빌드

주요 모듈 의존성 (`Proto_NAVI.Build.cs`): EnhancedInput, Mover, PoseSearch, MotionWarping, Niagara, GameplayAbilities, GameplayTags, GameplayTasks, LevelSequence, MovieScene.

## C++ 코딩 규칙 (엄격 준수)

- **중괄호 스타일**: Allman (`{`는 항상 개행하여 시작)
- **들여쓰기**: 반드시 탭(Tab) 사용, 스페이스 금지
- **주석**: 모든 코드 주석은 반드시 한국어로 작성
- **변수 네이밍**:
  - 블루프린트 노출 멤버 변수 (`UPROPERTY`에 `EditAnywhere`, `BlueprintReadWrite`, `BlueprintReadOnly`, `EditDefaultsOnly`, `VisibleAnywhere`, `VisibleDefaultsOnly` 사용): **PascalCase**
  - 블루프린트 미노출 private/protected 멤버 변수: **`_camelCase`** (언더스코어 접두사)
  - 로컬 변수: **camelCase**
  - 함수 파라미터: **PascalCase**
- **헤더 Include 순서**: `.generated.h`는 반드시 include 목록의 맨 마지막에 위치
- **UObject 멤버 포인터**: 반드시 `TObjectPtr<>` 사용. 시리얼라이즈 불필요한 임시 멤버는 `UPROPERTY(Transient)` 명기
- **비소유 참조** (락온 대상 등): `TWeakObjectPtr<>` 사용, 접근 전 반드시 `IsValid()` 체크
- **함수 파라미터/반환값/로컬 변수**: `TObjectPtr<>`가 아닌 직접 포인터 사용 (예: `AActor*`)
- **if 문 스타일**: if 문에서 실행부는 항상 block 안에 넣을 것 (one-line if 금지)
- **불필요한 Include 즉시 제거**: 코드 수정 후 사용하지 않게 된 `#include`는 발견 즉시 제거할 것. 불필요한 Include는 컴파일 시간 증가 + 의존성 오염을 유발한다
  - 단, "본인 수정으로 인해 사용하지 않게 된 `#include`"만 해당. 무관한 다른 위치의 미사용 include 발견은 사용자에게 보고만 하고 명시 요청 시에만 제거 (외과적 변경 룰 정합)
- **임시 코드**: 테스트용/임시로 넣는 코드에는 반드시 `// TODO:` 주석을 남길 것 (제거 시점/조건 포함)
  - **디버그 로그 작성 시**: 단일 검색 키워드(`[XXXDEBUG]` 등)로 통일 + `// TODO: 디버그 로그 — 제거 예정` 주석 필수 (사용자가 출력 로그 필터링용 + 수정 완료 후 일괄 제거)
- **테이블 데이터 파생 변수**: 테이블(DataTable)에서 읽어와 런타임에 세팅하는 값은 블루프린트에 노출하지 않을 것 (`UPROPERTY()`에 `BlueprintReadWrite`, `EditAnywhere` 등 사용 금지). 내부 전용 변수로 유지
- **패키징/쿠킹 안전성 필수**: 코드를 작성할 때 에디터 내 PIE(Play In Editor) 뿐만 아니라 **실제 EXE를 빌드하는 패키징/쿠킹 단계에서도 정상 컴파일·실행되어야 한다.** 에디터에서는 잘 되지만 패키징에서 크래시나 에러가 나는 코드는 출시 파이프라인을 막으므로 절대 허용하지 않는다. 특히 다음을 주의
  - **생성자에서 런타임 시스템 호출 금지**: UObject/UBTNode 등의 생성자에서 `FGameplayTag::RequestGameplayTag()`, `GEngine->...`, `UGameplayStatics::...`, 에셋 로드(`LoadObject`, `ConstructorHelpers`) 등 런타임 서브시스템에 의존하는 호출 금지. CDO 생성은 쿠킹 시 매우 이른 시점에 발생하며 해당 서브시스템이 미초기화 상태이므로 크래시/쿠킹 실패를 유발한다. 런타임에 필요한 값은 `BeginPlay`, `ExecuteTask`, `ActivateAbility` 등 실행 시점 함수에서 지연 초기화할 것
  - **에디터 전용 코드 분리**: `WITH_EDITOR` 매크로로 에디터 전용 코드를 감쌀 것. 패키징 빌드에서 에디터 전용 모듈/함수를 참조하면 링크 에러 발생
  - **코드 작성 시 항상 "이 코드가 쿠킹/패키징에서도 안전한가?"를 자문할 것**

## 소스 구조

```text
Source/Proto_NAVI/
  AbilitySystem/          # ASC, AbilitySetData, 베이스 GameplayAbility, AttributeSet
  Actor/                  # NaviWeapon
  Animation/              # NaviAnimInstance, AnimationNotify/, AnimationNofityState/
  Character/              # NaviCharacter, NaviPlayableCharacter, NaviAnimationInterface, Abilities/
  Component/              # LockOn, CombatDirector, Attacker/Victim/Weight 이동 컴포넌트
  Hero/                   # NaviHero (메인 플레이어블 캐릭터)
  Input/                  # NaviInputConfigData
  Public/                 # NaviCommonTypes, NaviGameplayTags, NaviLockOnConfig, DataAsset, Settings
  Utility/                # NaviGameplayStatics, NaviCharacterUtils
  _Legacy/                # 더 이상 사용하지 않는 코드 (NaviCharacter_CMC)
```

## 문서 작업

모든 문서 관련 룰 (위치 / 분류 / 네이밍 / 참조 순서 / 특수 폴더 / `DevelopHistory` 작성 / 도메인 언어) 은 **`document-rules` 스킬** 단일 진실원에 있다. Codex는 슬래시 커맨드를 직접 실행하지 않으므로 `.claude/skills/document-rules/SKILL.md`를 문서로 읽고 그 절차를 적용한다.

**필수 로드 룰**: 세션 시작 시 `.claude/skills/document-rules/SKILL.md`를 먼저 읽는다.

프로젝트 관련 문서(`docs/`, `wiki/`)는 **프로젝트 루트 아래**에 위치한다. `.claude/` 폴더에는 Claude Code 툴링(커맨드, 스킬, 규칙, 스크립트, 빌드 배치 등)만 들어간다. `.claude/` 안에 프로젝트 문서를 새로 만들지 말 것.

```text
Proto_NAVI/
├── docs/                        # 프로젝트 문서 (모든 기획/개발 문서)
│   ├── combat-specs/            # 전투 사양서
│   ├── dev-plans/               # 개발 계획
│   ├── develop-history/         # 개발 이력
│   ├── bug-reports/             # 버그 리포트
│   ├── game-design/             # 게임 디자인 문서
│   ├── narrative/               # 스토리/세계관/캐릭터
│   ├── animation/               # 애니메이션 관련 문서
│   ├── art/                     # 아트 관련 문서
│   ├── analysis/                # 블루프린트/시스템 분석
│   ├── ai-infra/                # AI 인프라/툴링 사양 (dev-history/ 하위 포함)
│   ├── mailing/                 # 메일/회의록
│   ├── homepage/                # 홈페이지 프로젝트
│   └── references/              # 외부 기술 참조
├── wiki/                        # /wiki-compile 결과물
├── NaviLog/                     # 런타임/툴링 로그
├── Scripts/                     # 빌드/툴 스크립트
└── .claude/                     # Claude Code 툴링 전용
```

## Codex와 Claude Code 역할 분리

- Claude Code는 주로 사양 정리, 계획 수립, 검토, 장기 문맥 관리에 사용한다
- Codex는 주로 Claude가 정리한 플랜과 사양서를 바탕으로 구현, 코드 검증, 빌드, 데이터 정합성 검증에 사용한다
- Codex는 구현 요청을 받으면 코드/데이터/사양을 한 번 더 검증한 뒤 실행한다
- 질문, 검토, 브레인스토밍 요청에는 답변만 제공하고 코드 수정은 시작하지 않는다
- 명시적 구현 요청("수정해줘", "반영해줘", "만들어줘", "구현해줘")은 Codex가 자율적으로 구현과 검증까지 진행한다
- 큰 구조 변경, 대량 에셋/테이블 변경, 위험한 리팩터링은 먼저 접근 방식과 리스크를 짧게 제시하고 확인을 받는다

## `.claude/skills` 참조 규칙

`.claude/skills`는 Claude Code용 스킬 저장소이지만, Codex도 **참조 가능한 프로젝트 로컬 스킬**로 읽을 수 있다.

- 작업을 시작하기 전 `.claude/skills/*/SKILL.md`의 frontmatter `description`과 아래 매핑을 기준으로 관련 스킬이 있는지 확인한다
- 관련 스킬이 있으면 해당 `SKILL.md`만 먼저 읽고, 참조 파일은 필요한 것만 선별해 읽는다
- Codex 시스템 스킬보다 우선하지 않으며, 시스템/개발자 지침과 충돌하면 상위 지침을 따른다
- 모든 스킬을 한 번에 읽지 말 것
- Claude slash command는 Codex에서 직접 실행되지 않는다. 예: `/ue-toolkit` 대신 `.claude/skills/ue-toolkit/SKILL.md`를 문서로 참고한다
- Claude의 명시 호출 방식(`/ue-toolkit`, `document-rules` 등)은 Codex에서는 "해당 `SKILL.md`를 읽고 절차를 적용"으로 해석한다
- 스킬이 없거나 파일을 읽을 수 없으면 그 사실을 짧게 말하고, `AGENTS.md`와 코드/문서 직접 검증으로 대체한다

### Codex용 프로젝트 로컬 스킬 트리거

아래 트리거에 해당하면 Codex도 해당 스킬을 먼저 참조한다.

- 코드/시스템 변경, 리팩터링, 변수·태그·플래그 추가삭제, 조건문 보호 로직, 인터페이스/컴포넌트/Ability/BT 노드 변경, 새 클래스/컴포넌트 작성, 공용 부모 클래스 작업, SOLID·책임 경계 검토: `.claude/skills/code-architecture-rules/SKILL.md` (Part A = SOLID 구조 룰 / Part B = 변경 안전 절차, 구 `change-safety` 흡수)
- 디버그 CVar(`CVarDebug*`/`TAutoConsoleVariable`)·치트 커맨드(`FAutoConsoleCommand`)·`DrawDebug*`·상주 디버그 로그 작성·수정, `ENABLE_DRAW_DEBUG`/`UE_BUILD_SHIPPING`/`UE_BUILD_TEST` 가드 선택·검토, 쉬핑·Test 빌드 심볼 수명: `.claude/skills/debug-cheat-define-rules/SKILL.md`
- 커밋, 푸시, "올려줘", "깃에 올리자", 커밋 메시지 작성/검토, git 커밋·푸시 절차: `.claude/skills/commit-message-rules/SKILL.md`
- 문서 작성/수정/정리, 문서 위치 결정, dev-plan, 사양서, DevelopHistory, 핸드오프 문서 수명(이관·제거), 도메인 용어/항목명/패턴명 결정: `.claude/skills/document-rules/SKILL.md`
- 몽타주 종료·인터럽트 감시 코드(`Montage_SetEndDelegate`/`OnMontageEnded`/`UNaviAbilityTask_WaitMontage`/`UNaviMontageInstanceWatcher`/`UAbilityTask_PlayMontageAndWait`) 작성·수정: `.claude/skills/montage-lifecycle-rules/SKILL.md`
- BT 노드(BTTask/BTDecorator/BTService) 작성·수정·검토, 기존 노드로 가능/불가능·신규 노드 필요 여부 판단: `.claude/skills/bt-node-reference/SKILL.md`
- 사양서 작성·검토, 구현 착수 전 갭 검사, "갭 검사"/"spec gap"/"추측 로그" 신호: `.claude/skills/spec-gap-check/SKILL.md`
- Unreal Engine 일반 기능, Blueprint, 게임 프레임워크, Niagara, World Partition 등 엔진 기능 판단: `.claude/skills/unreal-engine/SKILL.md`
- UE C++ 구현, UObject/GC/Soft Reference, 성능, 에디터 C++ 확장: `.claude/skills/unreal-engine-cpp-pro/SKILL.md`
- UE LLM Toolkit, 에셋/Blueprint/BT/AnimBP/MCP 조작, 에디터 자동화 함정: `.claude/skills/ue-toolkit/SKILL.md`
- UE5 에디터 Python 자동화, 에셋 일괄 처리, FBX/DataTable 임포트, 레벨 자동화: `.claude/skills/ue5-python-editor-scripting/SKILL.md`
- Gameplay Ability System, Ability/ASC/AttributeSet, GameplayTag, Ability 태그/상태 태그/차단·캔슬 로직: `.claude/skills/gas-rules/SKILL.md`
- 테이블/xlsx/CSV/DataTable/Row/NaviData 캐시/FindByXXXID/ResultCSV/멀티시트 작업: `.claude/skills/table-system/SKILL.md`
- 런타임 에셋 로드, NaviResourceSubsystem, LoadMontage/LoadCAS/LoadSequence, SoftObjectPath, ResourceCategory: `.claude/skills/resource-subsystem/SKILL.md`
- Wiki 컴파일 규칙을 직접 다루거나 `/wiki-compile` 결과물 구조를 수정할 때: `.claude/skills/wiki-compiler/SKILL.md`
- 셰이더, 머티리얼, 렌더링 파이프라인, HLSL/USF/USH, RDG, GlobalShader 작업: `.claude/skills/ue5-shader-rendering/SKILL.md`
- UE 프로젝트 버전 관리, Git LFS, Perforce, uasset 충돌/잠금, typemap 작업: `.claude/skills/ue5-version-control/SKILL.md`
- 게임 시스템 아키텍처, GAS/GameplayTag 기반 설계, AI·성능·컴포넌트 구조 논의: `.claude/skills/game-developer/SKILL.md`
- 기술 기획, 디자이너 요구를 UE5 구현 명세로 변환, BT/전투 패턴/기능 실현 가능성 검토: `.claude/skills/game-technical-designer/SKILL.md`
- 재미 품질 검토, 전투/레벨/컨텐츠 플레이 경험 리뷰: `.claude/skills/game-fun-qa/SKILL.md`
- 시나리오, 내러티브, 세계관, 퀘스트, 컨텐츠/레벨 디자인 파이프라인: `game-scenario-writer`, `game-narrative-design`, `game-content-designer`, `game-level-designer`, `game-director-pipeline` 스킬 중 해당 `SKILL.md`

### Codex 스킬 참조 절차

1. 사용자의 요청에서 도메인과 작업 유형을 먼저 분류한다
2. 위 트리거와 `.claude/skills/*/SKILL.md` frontmatter `description`을 기준으로 1~3개 관련 스킬만 고른다
3. 선택한 스킬의 `SKILL.md`를 읽고, 그 안에서 직접 지시한 참조 파일만 필요한 만큼 추가로 읽는다
4. 스킬 내용은 실행 지침으로 사용하되, 실제 사실 판단은 현재 코드/문서/로그/에셋을 직접 확인해서 검증한다
5. 스킬 지침과 `AGENTS.md`, 시스템/개발자 지침이 충돌하면 상위 지침을 우선한다

## Git 워크플로우

- **메인 브랜치**: `master`
- **개발 브랜치**: `develop`
- 커밋 메시지는 한국어로 작성
**커밋 메시지 작성 규칙 / 커밋→푸시 절차의 단일 진실원은 `.claude/skills/commit-message-rules/SKILL.md` 다.** 컬럼 제한, 커밋→푸시 4단계, 외부 독자 친화 9룰, 본문 구조(단순 vs 다주제 번호 그룹핑), 트레일러·Jira 정책 전부 해당 스킬에 있다. Codex 는 슬래시 커맨드를 직접 실행하지 않으므로 커밋 작업 신호 시 해당 `SKILL.md` 를 문서로 읽고 그 규칙을 적용한다.

- 작업 완료해도 자동 커밋 금지 — 사용자 명시 지시까지 대기. AI 가 절차를 진행할 때는 먼저 "이 절차 진행할까요?" 확인 후 실행
- `git pull` 은 rebase 금지, merge commit 방식. 바이너리 (`.uasset` / `.umap`) 충돌은 AI 가 임의 처리 금지 — 항상 사용자 머지

## 행동 제약

변경 안전성 7개 사전 절차 — 매 코드/사양 변경 작업 시 항상 적용. 상세 절차·실패 사례·체크리스트는 **`code-architecture-rules` 스킬 Part B** 참조 (구 `change-safety` 흡수). 새 코드 작성 시 구조 룰 (SOLID + 책임 경계 + 다형성 + 인터페이스 분리) 은 같은 스킬 Part A 참조.

- **주석을 맹신하지 말고 코드를 분석할 것**: 주석은 과거 시점 작성이라 현재 구현과 어긋날 수 있음. 함수 본문 + 호출부 `rg` 전수 추적으로 실제 동작 확인 후 판단. 주석과 어긋나면 주석을 수정하고 코드 변경 계획은 폐기
- **외과적 변경 (Surgical Changes)**: 사용자 요청에 직결되는 라인만 변경. 인접 코드 정리/스타일 보정/자발적 리팩터링 금지. 자가 검증 — "바꾼 라인이 사용자 요청과 직결되는가? 한 줄이라도 No이면 폐기 또는 별도 turn 분리"
- **제네릭 레이어 책임 경계**: 재사용 ANS/Component/Interface 구현부/Base 클래스/공유 Subsystem/유틸리티 함수·Static Helper/공용 BTService·BTDecorator/공용 GameplayAbility·GameplayEffect 는 자기 책임 밖의 구체 캐릭터·AIController·Blackboard·Gameplay Ability System 내부 정책에 직접 접근하지 않는다. 도메인별 정책은 인터페이스, 전용 컴포넌트, 전용 Notify/Task/Ability 쪽으로 위임한다. 상세 — `docs/ai-infra/generic-layer-responsibility-guide.md`
- **외과적 변경은 최소 라인 수가 아님**: 외과적 변경의 기준은 "요청에 직접 필요한가" 와 "올바른 책임 경계 안에 있는가" 이다. 잘못된 파일에 몇 줄 끼워 넣는 것보다, 올바른 위치에 필요한 최소 구조를 추가하는 쪽이 더 외과적이다
- **조건문 대칭성 체크 (보호/상쇄 로직 추가 시)**: 새 조건문으로 보호/상쇄 로직 감쌀 때 조건 false 분기 대상이 원래 문제를 여전히 받는지 확인. "원인 적용 범위 ⊇ 보호 적용 범위" 금지
- **영향 분석 필수 (시스템 변경/도입 시)**: 구현 전에 변수/태그/콜백 참조 `rg` 전수 + Hero/Enemy 양측 대조 + 상태 Add/Remove 생명주기 검증 + 인접 기능 회귀 테스트 체크리스트 작성. 전투에 한정되지 않고 테이블/리소스/AI/컴포넌트 인터페이스/GA 모든 시스템 변경 공통
- **사양서 작성 시 "집행 정책"을 "구조"로 오인하지 말 것**: 데이터 구조(컬럼/필드/인터페이스의 표현력)와 집행 정책(Proto1 한정 매핑)을 사양서에서 별도 절로 분리. 정책 변경 시 구조까지 바꿔야 한다는 오해 방지
- **리뷰 문서 자동 열람 금지**: `docs/combat-specs/reviews/`에는 코드비교리포트 등 리뷰 문서가 보관되어 있으므로 코딩 작업 시 자동으로 읽지 않는다. 사용자가 명시적으로 리뷰 문서를 참조하라고 요청할 때만 열람한다
- **외부 참조 자동 열람 금지**: `docs/references/`에는 외부 기술 참조 문서(GASP, KawaiiPhysics, UHR 등)가 보관되어 있으므로 사용자가 명시적으로 참조를 요청할 때만 열람한다
- **develop-history는 기본 읽기 전용**: `docs/develop-history/`는 프로그래머 담당자들의 개발 내역 히스토리이므로 참조 용도로만 사용한다. 사용자가 명시적으로 수정을 요청할 때만 편집 가능하며, 삭제 금지
- **위키 1차 진입점은 `.claude/rules/wiki-index.md`**: 전 토픽/컨셉 압축 인덱스 — 한 줄당 슬러그 + 트리거 키워드 + 소스 수 + 상태. 본 compact index 에서 매칭 슬러그 식별 후 `wiki/topics/{slug}.md` 본문을 읽는다. 전체 표 (`wiki/INDEX.md`) 직접 skim 금지 — compact index 우선
- 새 시스템/기술 선택 시 최종 목표(세키로류 하드코어 액션) 기준으로 판단하고, 선택지 비교가 필요한 경우 먼저 제시한다
- **질문에는 답변만 제공** — 코드 수정 시작 금지. 명시적 작업 요청("수정해줘", "만들어줘" 등)이 있을 때만 구현
- **답변 시 후속 작업 포함** — 설명할 때 "해야 할 것" 전체 목록(코드 수정 + 에디터 작업)을 한번에 정리해서 전달
- 사용자가 명시적으로 이전 주제로 이어가자고 한 경우에만 이전 주제로 복귀한다
- **PowerShell 명령 체인 최소화**: 위에 명시된 필수 확인 명령 외에는 PowerShell 명령 체인과 파이프를 최소화한다. 권한 요청이나 샌드박스 판정이 꼬이면 명령을 개별 호출로 분리한다 (Claude Code의 Bash `&&` 체인 최소화 룰과 동일한 사유 — 퍼미션 패턴 매칭이 체인을 제대로 처리하지 못해 불필요한 권한 요청이 발생할 수 있음)

## 빌드 절차

**C++ 코드(`.h`/`.cpp`)를 수정했으면 빌드 절차 진입은 필수** (코드 수정 완료 후 묻지 말고 자동 수행). 매 빌드/라이브 코딩 분기 직전 엔진 실행 여부를 **새로** 확인할 것 (이전 결과 재사용 금지).

세부 절차의 단일 진실원은 **`.claude/skills/build-procedure/SKILL.md`** 다 — 엔진 실행 여부 확인(`.ue-llm-toolkit-status.json` pid 매칭 + 체크 단축 금지), 엔진 on/off × `.h`/`.cpp` 분기(빌드 vs 라이브 코딩 vs 엔진 종료 필수), `Scripts/build.bat` 실행(`powershell.exe -Command`), 빌드 후 에디터 실행(`launch-editor.ps1 -FailOnReuse` 종료 코드 0/2/3/4/1, `save-and-close-editor.ps1 -TargetPid` 필수·exit 5), 에셋 hand-off(`ue-toolkit` 위임)까지 포함. Codex 는 슬래시 커맨드를 직접 실행하지 않으므로 코드 빌드 작업 신호 시 해당 `SKILL.md` 를 문서로 읽고 절차를 적용한다.

- 빌드 구성 표준은 `build.bat`(Development) + 에디터 실행도 Development. 개인 디버깅용 DebugGame 은 각자 처리하며 팀 표준 절차에는 반영하지 않는다.
- AI 의 역할 범위는 코드 생성 / 파일 수정 / 빌드까지.

## 코드 수정 전 지식 참조 순서

1. **`.claude/rules/wiki-index.md`** (전 토픽/컨셉 압축 인덱스) 를 먼저 읽어 관련 슬러그를 식별한 뒤 `wiki/topics/{slug}.md` 또는 `wiki/concepts/{slug}.md` 본문을 추가로 읽는다. 전체 표 (`wiki/INDEX.md`) 직접 skim 금지 — compact index 우선
2. 위키 아티클의 coverage 가 부족하거나 필요한 세부 사항이 없으면 `docs/develop-history/` 원본 파일을 추가 참조한다
3. 현재 진행 중인 계획/크런치 이슈가 있으면 `docs/dev-plans/`를 우선 확인한다
4. 사용자가 특정 사양서를 지목하면 `docs/combat-specs/`의 해당 문서를 우선한다
5. 위키 컴파일(`/wiki-compile`)은 자동 실행하지 않는다. stale 경고가 뜨더라도 직접 컴파일하지 않고, 위키 내용이 부족하면 develop-history 원본을 직접 참조하여 작업한다

## 개발 이력 작성 규칙

- 히스토리에는 구현 완료 항목뿐 아니라, 사양서에 있지만 현재 개발에서 제외한 항목과 그 사유를 함께 기록한다
- 제외 사유에는 "왜 지금 안 하는지"와 "어떤 조건이 충족되면 구현할지"를 포함한다
- 모든 DevelopHistory 문서 상단에 변경 이력 테이블을 유지한다
- **작성자 칸은 현재 git 사용자 이름 사용**: 세션 시작 시 system context에 표시되는 `Git user: ...` 값을 그대로 적는다. 예시의 `kimjaewoo`/`김재우`를 무조건 따라 쓰지 말 것. context에 없으면 `git config user.name`으로 확인 후 기재한다

```markdown
| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-02-23 | kimjaewoo | 최초 작성 |
| 2026-04-08 | 김재우 | Phase 6 사양서 갭 해소 + ANS 캔슬 통합 |
```

## 언어/표현 규칙

- **약어 사용 금지**: 누구나 아는 단어(AI, PC, NPC, UE5, UI 등) 외엔 줄여 쓰지 말 것. 예: "VS" → "Vertical Slice", "TC" → "테스트 케이스", "GD" → "게임 디자인"
- **중단된 주제 복귀**: 사용자가 "알겠어" 등으로 마무리하면 이전 주제/제안을 다시 이어 물을 것. 대화 끊기지 않도록 이전 맥락 이어갈 것
- **"오늘"의 의미**: 사용자가 "오늘"이라고 하면 이전 세션 포함 해당 날짜 전체 작업 의미
- 반드시 존댓말 사용. 반말 금지
- 이모티콘(ㅋㅋ, ㅇㅇ 등) 사용 금지
- **구현 전 플랜 필수**: 개발 요청 받으면 바로 구현하지 말고 검토 후 사전 질문 → 플랜 제시 → 사용자 OK 후 구현. 잘못된 전제 위 플랜은 OK 후에도 폐기 가능성 큼
  - **질문 우선 — 추측 ≥1건이면 질문, 0건이면 면제**: 사용자 미명시 가정이 플랜에 들어가는 항목은 질문으로 분리. 1줄 수정/typo/로그 추가/명시 컴파일 에러 수정 등 자명 작업은 질문 면제. 답을 알면서 OK 받으려는 안전빵 질문(defensive questioning) 금지
  - **플랜 형식 (다단계 코드 작업)**: `1. [작업] → 검증: [확인 명령/기준]` 형식. 각 단계 검증 방법 명시. 사양서/DevHistory/R&D 계획 등 문서 작업은 자유 서술. 비싼 검증(패키징 빌드 30분+, 풀 PIE 5분+)은 마지막 단계에 통합 검증으로 묶기 (예: "GA_Dodge 캔슬 게이트 추가" → 검증: "PIE에서 캔슬 윈도우 안/밖 시점에 회피 → 윈도우 밖에서 차단 로그 확인")

## 버그 디버깅 (Log-First)

버그/이슈 리포트 시 **추측 수정 금지**. 의심 경로 분기점에 디버그 로그(`UE_LOG`) 먼저 심어 빌드 후 사용자 테스트 요청 → 로그 분석으로 실제 실행 경로 식별 → 원인 특정 후 수정 → 수정 완료 후 로그 제거. 한 번 추측 수정 실패하면 즉시 로그 방식으로 전환. 단, 사용자가 이미 충분한 로그와 재현 근거를 제공했거나 원인이 코드상 명확히 증명되면 바로 수정할 수 있다.

## 적 테스트 세팅 (개발용)

적(보스/잡몹)을 방어/공격 테스트 구성으로 바꾸는 절차·콘솔 치트 목록은 **`docs/testing/enemy-test-setup-guide.md`** 단일 진실원에 있다 (콘솔 cvar 만 세팅 — 에셋 무변경). 절차 상세는 `.claude/commands/enemy-test-setup.md` 참조.

**트리거**: "적 테스트 세팅 / 방어모드·공격모드 세팅 / 콤보 테스트 / 강제 패링·가드·회피 세팅 / 체간 고정·안 쌓임 / 히어로 공격 등급 강제 / `ForceEnemyBT`·`ForceComboID`·`ForceComboHits`·`ForceComboDuration`·`ForceDefenseDecision`·`NoPostureBuildup`·`ForceHeroAttackGrade`·`ForceParry` 등 디버그 cvar" 신호 시 위 두 문서를 먼저 읽고 콘솔 cvar 절차를 적용한다. **Codex 는 `/enemy-test-setup` 슬래시를 직접 실행하지 않고**(Claude Code 전용) 문서의 cvar 명령을 콘솔로 세팅한다. 실행 전제 — 에디터 연결(+PIE), BT/콤보 cvar 는 다음 스폰 반영.

## GAS 규칙

GAS(태그 관리, 매크로, Blocking 분류, LooseGameplayTag 충돌)는 **`.claude/skills/gas-rules/SKILL.md`** 단일 진실원에 있다. GameplayAbility/GA_*/ASC/AttributeSet/AssetTags/ActivationOwnedTags/ActivationBlockedTags/`UE_DEFINE_GAMEPLAY_TAG`/`NaviGameplayTags::*`/State_*·Ability_* 태그/어빌리티 활성·캔슬·블락 작업 시 해당 SKILL.md를 먼저 읽고 절차를 적용한다.

핵심 원칙만 본 문서에 잔류: **모든 어빌리티 태그는 C++ 코드에서만 관리** — BP 태그 필드는 수정하지 않는다 (BP 저장값이 C++ 값을 덮어쓰는 문제 방지). 모든 네이티브 게임플레이 태그는 [NaviGameplayTags.h](Source/Proto_NAVI/Public/NaviGameplayTags.h) / [.cpp](Source/Proto_NAVI/Private/NaviGameplayTags.cpp)에 `UE_DECLARE_GAMEPLAY_TAG_EXTERN` / `UE_DEFINE_GAMEPLAY_TAG_COMMENT` 매크로로 정의한다.

## 테이블 시스템 (데이터 파이프라인)

테이블(xlsx → CSV → DataTable) 작업은 **`.claude/skills/table-system/SKILL.md`** 단일 진실원에 있다. 사용자가 테이블/Row 구조체/`NaviData::*` 캐시 API/`FindByXXXID`/`GetDataByKey`/멀티시트/xlsx·CSV/`AttackInfoID`·`NodeID` 등을 언급하거나 테이블 관련 코드를 작성/수정할 때 해당 SKILL.md를 먼저 읽고 절차를 적용한다.

핵심 원칙만 본 문서에 잔류:

- **파이프라인**: `xlsx → Python(openpyxl) → CSV + Meta JSON → NaviTableImporter → Row 구조체 자동생성 + UDataTable .uasset`
- **xlsx 소스 경로**: `../GameDataTable/` (프로젝트 외부)
- **테이블 데이터 확인 규칙**: `../GameDataTable/ResultCSV/`를 우선한다. `../GameDataTable/Used/*.xlsx`가 존재하는 경우 함께 확인. 최신성 의심이 있으면 `../GameDataTable/_backup_*`와 비교. 사용자가 테이블 내용을 물어보면 사용자에게 다시 묻지 말고 로컬 CSV/xlsx를 직접 읽어서 확인한다

## 리소스 관리 (NaviResourceSubsystem)

런타임 에셋 로드(NaviResourceSubsystem 카테고리 기반/전체경로/비동기 로드)는 **`.claude/skills/resource-subsystem/SKILL.md`** 단일 진실원에 있다. `NaviResourceSubsystem`/`EResourceCategory`/`LoadMontage`·`LoadCAS`·`LoadSequence`/`LoadAsset`·`LoadAssetAsync`/`LoadObject`·`TryLoad`·`LoadSynchronous`/`TSoftObjectPtr`/카테고리 헤드경로 작업 시 해당 SKILL.md를 먼저 읽고 절차를 적용한다.

핵심 원칙만 본 문서에 잔류: **모든 런타임 에셋 로드는 NaviResourceSubsystem을 경유한다. `LoadObject()`/`TryLoad()`/`LoadSynchronous()` 직접 호출 금지** (예외: `NaviTableSubsystem`의 DataTable 초기 로드처럼 서브시스템 초기화 순서 때문에 불가피한 경우). 서브시스템을 가져올 수 없는 극초기 시점에서는 폴백으로 직접 로드할 수 있으나 `// TODO:` 주석으로 마이그레이션 대상을 표시한다.

## UE LLM Toolkit

- **도메인 로드**: Claude Code에서는 `/ue-toolkit` 스킬 사용 (예: `/ue-toolkit code`, `/ue-toolkit all`, 파라미터 없으면 `all`). Codex에서는 slash command를 직접 실행하지 않고 `.claude/skills/ue-toolkit/SKILL.md`를 문서로 참고한다

## 완료 전 검증

Codex는 완료를 주장하기 전에 증거를 확보한다.

- 코드 수정 후 빌드 또는 적절한 검증 명령을 실행한다
- 실행하지 못한 검증은 명확히 말한다
- "될 것 같다", "아마 맞다" 식의 표현으로 완료를 주장하지 않는다
