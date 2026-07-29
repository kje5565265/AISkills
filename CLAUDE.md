# CLAUDE.md

이 파일은 Claude Code (claude.ai/code)가 이 저장소에서 작업할 때 참고하는 가이드입니다.

## 프로젝트 개요

Proto_NAVI는 Unreal Engine 5.7 기반 3인칭 액션 게임(세키로 스타일 전투)으로, Steam/PC/콘솔 출시를 목표로 합니다. MetaHuman 캐릭터, Gameplay Ability System (GAS), Motion Matching 애니메이션, 커스텀 가중 충돌/넉백 시스템을 사용합니다.

단일 C++ 모듈: `Proto_NAVI` (서브모듈 없음). 로컬 플러그인: **KawaiiPhysics**, **HitReactionPro**

**기본 모델**: Default — 특정 모델을 고정하지 않고 Claude Code 기본 설정 모델을 사용한다.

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
- **if 문 스타일**: if 문에서 실행부는 항상 block 안에 넣을 것.(one-line if 금지)
- **불필요한 Include 즉시 제거**: 코드 수정 후 사용하지 않게 된 `#include`는 발견 즉시 제거할 것. 불필요한 Include는 컴파일 시간 증가 + 의존성 오염을 유발한다
  - 단, "본인 수정으로 인해 사용하지 않게 된 `#include`"만 해당. 무관한 다른 위치의 미사용 include 발견은 사용자에게 보고만 하고 명시 요청 시에만 제거 (외과적 변경 룰 정합)
- **임시 코드**: 테스트용/임시로 넣는 코드에는 반드시 `// TODO:` 주석을 남길 것 (제거 시점/조건 포함)
  - **디버그 로그 작성 시**: 단일 검색 키워드(`[XXXDEBUG]` 등)로 통일 + `// TODO: 디버그 로그 — 제거 예정` 주석 필수 (유저가 출력 로그 필터링용 + 수정 완료 후 일괄 제거)
- **테이블 데이터 파생 변수**: 테이블(DataTable)에서 읽어와 런타임에 세팅하는 값은 블루프린트에 노출하지 않을 것 (`UPROPERTY()`에 `BlueprintReadWrite`, `EditAnywhere` 등 사용 금지). 내부 전용 변수로 유지
- **패키징/쿠킹 안전성 필수**: 코드를 작성할 때 에디터 내 PIE(Play In Editor) 뿐만 아니라 **실제 EXE를 빌드하는 패키징/쿠킹 단계에서도 정상 컴파일·실행되어야 한다.** 에디터에서는 잘 되지만 패키징에서 크래시나 에러가 나는 코드는 출시 파이프라인을 막으므로 절대 허용하지 않는다. 특히 다음을 주의:
  - **생성자에서 런타임 시스템 호출 금지**: UObject/UBTNode 등의 생성자에서 `FGameplayTag::RequestGameplayTag()`, `GEngine->...`, `UGameplayStatics::...`, 에셋 로드(`LoadObject`, `ConstructorHelpers`) 등 런타임 서브시스템에 의존하는 호출 금지. CDO 생성은 쿠킹 시 매우 이른 시점에 발생하며 해당 서브시스템이 미초기화 상태이므로 크래시/쿠킹 실패를 유발한다. 런타임에 필요한 값은 `BeginPlay`, `ExecuteTask`, `ActivateAbility` 등 실행 시점 함수에서 지연 초기화할 것
  - **에디터 전용 코드 분리**: `WITH_EDITOR` 매크로로 에디터 전용 코드를 감쌀 것. 패키징 빌드에서 에디터 전용 모듈/함수를 참조하면 링크 에러 발생
  - **디버그/치트 코드 빌드 가드**: 디버그 CVar·치트 커맨드·`DrawDebug*`·상주 디버그 로그의 빌드 구성별 `#if` 심볼 수명 규칙은 **`debug-cheat-define-rules` 스킬** 단일 진실원 — 해당 코드 작성·수정 시 자동 로드
  - **코드 작성 시 항상 "이 코드가 쿠킹/패키징에서도 안전한가?"를 자문할 것**

## 문서 작업

모든 문서 관련 룰 (위치 / 분류 / 네이밍 / 참조 순서 / 특수 폴더 / `DevelopHistory` 작성 / 도메인 언어) 은 **`document-rules` 스킬** 단일 진실원에 있다.

**필수 로드 룰**: 세션 시작 시 반드시 `document-rules` 스킬을 즉시 로드한다.

## Git 워크플로우

- **메인 브랜치**: `master`
- **개발 브랜치**: `develop`
- 커밋 메시지는 한국어로 작성
**커밋 메시지 작성 규칙 / 커밋→푸시 절차의 단일 진실원은 `commit-message-rules` 스킬이다.** 컬럼 제한, 커밋→푸시 4단계, 외부 독자 친화 9룰, 본문 구조, 트레일러 정책 전부 해당 스킬에 있다.

**필수 로드 룰**: "커밋 / 푸시 / 올려줘 / 깃에 올리자 / 커밋하고 푸시 / `git commit` / 커밋 메시지" 신호 시 반드시 `commit-message-rules` 스킬을 즉시 로드한 뒤 커밋을 진행한다. 커밋은 항상 작업 맨 끝(컨텍스트가 가장 부푼 시점)에 일어나므로, 룰을 그 순간 재투입하기 위해 인라인 상주가 아닌 트리거 자동 로드 방식으로 둔다.

- 작업 완료해도 자동 커밋 금지 — 사용자 명시 지시까지 대기
- `git pull` 은 rebase 금지, merge commit 방식. 바이너리 (`.uasset` / `.umap`) 충돌은 AI 가 임의 처리 금지 — 항상 사용자 머지

## 행동 제약

변경 안전성 7개 사전 절차 — 매 코드/사양 변경 작업 시 항상 적용. 상세 절차·실패 사례·체크리스트는 **`code-architecture-rules` 스킬 Part B** 참조 (구 `change-safety` 흡수). 새 코드 작성 시 구조 룰 (SOLID + 책임 경계 + 다형성 + 인터페이스 분리) 은 같은 스킬 Part A 참조.

- **주석을 맹신하지 말고 코드를 분석할 것**: 주석은 과거 시점 작성이라 현재 구현과 어긋날 수 있음. 함수 본문 + 호출부 Grep 전수 추적으로 실제 동작 확인 후 판단. 주석과 어긋나면 주석을 수정하고 코드 변경 계획은 폐기.
- **외과적 변경 (Surgical Changes)**: 사용자 요청에 직결되는 라인만 변경. 인접 코드 정리/스타일 보정/자발적 리팩터링 금지. 자가 검증 — "바꾼 라인이 사용자 요청과 직결되는가? 한 줄이라도 No이면 폐기 또는 별도 turn 분리".
- **제네릭 레이어 책임 경계**: 재사용 ANS/Component/Interface 구현부/Base 클래스/공유 Subsystem/유틸리티 함수·Static Helper/공용 BTService·BTDecorator/공용 GameplayAbility·GameplayEffect 는 자기 책임 밖의 구체 캐릭터·AIController·Blackboard·Gameplay Ability System 내부 정책에 직접 접근하지 않는다. 도메인별 정책은 인터페이스, 전용 컴포넌트, 전용 Notify/Task/Ability 쪽으로 위임한다. 상세 — `docs/ai-infra/generic-layer-responsibility-guide.md`
- **외과적 변경은 최소 라인 수가 아님**: 외과적 변경의 기준은 "요청에 직접 필요한가" 와 "올바른 책임 경계 안에 있는가" 이다. 잘못된 파일에 몇 줄 끼워 넣는 것보다, 올바른 위치에 필요한 최소 구조를 추가하는 쪽이 더 외과적이다.
- **조건문 대칭성 체크 (보호/상쇄 로직 추가 시)**: 새 조건문으로 보호/상쇄 로직 감쌀 때 조건 false 분기 대상이 원래 문제를 여전히 받는지 확인. "원인 적용 범위 ⊇ 보호 적용 범위" 금지.
- **영향 분석 필수 (시스템 변경/도입 시)**: 구현 전에 변수/태그/콜백 참조 Grep 전수 + Hero/Enemy 양측 대조 + 상태 Add/Remove 생명주기 검증 + 인접 기능 회귀 테스트 체크리스트 작성. 전투에 한정되지 않고 테이블/리소스/AI/컴포넌트 인터페이스/GA 모든 시스템 변경 공통.
- **사양서 작성 시 "집행 정책"을 "구조"로 오인하지 말 것**: 데이터 구조(컬럼/필드/인터페이스의 표현력)와 집행 정책(Proto1 한정 매핑)을 사양서에서 별도 절로 분리. 정책 변경 시 구조까지 바꿔야 한다는 오해 방지.
- **사양서 갭 검사 (구현 착수 전 / 사양서 작성·검토 시)**: 스펙 문서로부터 구현하거나 사양서를 작성·검토할 때, 구현자 시점의 갭(미정의 룰·상태 진입/초기화·경계 케이스·다중 서술 접합부 등)을 사전 도출한다. 정상 흐름이 아니라 첫 진입/초기 상태/동시 발생/경계 입력을 추적하여, 추측해야 하는 지점 = 갭으로 외부화. 12개 갭 카테고리 + 추측 로그(implement-trace) 기법 + 피드백 루프 절차는 **`spec-gap-check` 스킬** 단일 진입점 (스킬이 단일 진실원 `docs/ai-infra/spec-quality/spec-gap-checklist.md` 를 로드). **필수 로드 룰**: 사양서 작성·검토 / 구현 착수 전 / "갭 검사"·"spec gap"·"추측 로그" 신호 시 `spec-gap-check` 스킬을 즉시 로드한다. (`/codex-cycle` 사양서 사이클은 기존대로 프롬프트 주입 경로를 그대로 유지 — 본 스킬과 별개 채널.)

- **빌드 절차** — **C++ 코드(`.h`/`.cpp`)를 수정했으면 빌드 절차 진입은 필수** (묻지 말고 자동 수행). 매 빌드/라이브 코딩 분기 직전 엔진 실행 여부를 **새로** 확인할 것 (이전 결과 재사용 금지). 엔진 on/off × `.h`/`.cpp` 분기 판단, 빌드 스크립트 실행, 빌드 후 에디터 실행(`launch-editor.ps1`/`save-and-close-editor.ps1` 종료 코드·인자 규약), 에셋 hand-off 등 세부 절차는 **`build-procedure` 스킬** 단일 진실원에 있다. 코드 수정·빌드·라이브 코딩·에디터 실행 신호 시 즉시 로드. (이 의무를 always-on 에 남기는 이유 — 트리거 미스로 빌드를 건너뛰면 미검증 코드가 "완료" 로 보고되는 사고가 더 위험하므로.)
- 역할 범위는 코드 생성, 파일 수정, 빌드까지.
- **코드 수정 전 지식 참조 순서 / 특수 폴더 룰**: `document-rules` 스킬 참조 (위키 → develop-history 폴백, `docs/combat-specs/reviews/`·`docs/references/` 명시 요청 시만 열람, `docs/develop-history/` 기본 읽기 전용). **위키 1차 진입점은 `.claude/rules/wiki-index.md`** (전 토픽/컨셉 압축 인덱스 — 한 줄당 슬러그 + 트리거 키워드 + 소스 수 + 상태). 본 compact index 에서 매칭 슬러그 식별 후 `wiki/topics/{slug}.md` 본문 Read. 65 라인 표 (`wiki/INDEX.md`) 직접 skim 금지 — compact index 우선.
- **핸드오프 재개** — 새 세션에서 이전 작업을 핸드오프로 이어갈 때는, 작업에 손대기 전에 ① 대상 핸드오프(`MEMORY.md` 의 `*-handoff` 항목) 전문 Read → ② 관련 필수 위키 문서 파악(핸드오프에 `**관련 위키**: slug…` 명시가 있으면 그 `wiki/topics/{slug}.md`, 없으면 `.claude/rules/wiki-index.md` 자동 매칭 폴백) → ③ 파악 요약 1~2줄 남기고 재개(소프트 게이트)의 정규 절차를 따른다. 세부·핸드오프 작성 시 위키 슬러그 명시 컨벤션은 **`handoff-resume` 스킬** 단일 진실원. **필수 로드 룰**: "핸드오프"·"이어가자"·"이어서 (작업/하자)"·"재개"·"resume"·"지난 세션"·"어제 하던 거" 신호 또는 `*-handoff` 지칭 시 `handoff-resume` 스킬을 즉시 로드한다.
- 새 시스템/기술 선택 시 반드시 최종 목표(세키로류 하드코어 액션) 기준으로 판단하고, 선택지 비교를 사용자에게 먼저 제시할 것.
- **질문에는 답변만 제공** — 코드 수정 시작 금지. 명시적 작업 요청("수정해줘", "만들어줘" 등)이 있을 때만 구현.
- **답변 시 후속 작업 포함** — 설명할 때 "해야 할 것" 전체 목록(코드 수정 + 에디터 작업)을 한번에 정리해서 전달.
- **Bash 명령어 `&&` 체인 최소화**: 퍼미션 패턴 매칭이 `&&` 체인을 제대로 처리하지 못해 불필요한 권한 요청이 발생할 수 있으므로, 가능하면 명령어를 개별 Bash 호출로 분리할 것. 단, 순서 의존성이 있고 효율이 중요한 경우(빌드 스크립트 등)에는 체인 허용

## 대화/표현 규칙

- **약어 사용 금지**: 누구나 아는 단어(AI, PC, NPC, UE5, UI 등) 외엔 줄여 쓰지 말 것. 예: "VS" → "Vertical Slice", "TC" → "테스트 케이스", "GD" → "게임 디자인"
- **중단된 주제 복귀**: 유저가 "알겠어" 등으로 마무리하면 이전 주제/제안을 다시 이어 물을 것. 대화 끊기지 않도록 이전 맥락 이어갈 것
- **"오늘"의 의미**: 유저가 "오늘"이라고 하면 이전 세션 포함 해당 날짜 전체 작업 의미
- **구현 전 플랜 필수**: 개발 요청 받으면 바로 구현하지 말고 검토 후 사전 질문 → 플랜 제시 → 사용자 OK 후 구현. 잘못된 전제 위 플랜은 OK 후에도 폐기 가능성 큼.
  - **질문 우선 — 추측 ≥1건이면 질문, 0건이면 면제**: 사용자 미명시 가정이 플랜에 들어가는 항목은 질문으로 분리. 1줄 수정/typo/로그 추가/명시 컴파일 에러 수정 등 자명 작업은 질문 면제. 답을 알면서 OK 받으려는 안전빵 질문(defensive questioning) 금지
  - **플랜 형식 (다단계 코드 작업)**: `1. [작업] → 검증: [확인 명령/기준]` 형식. 각 단계 검증 방법 명시. 사양서/DevHistory/R&D 계획 등 문서 작업은 자유 서술. 비싼 검증(패키징 빌드 30분+, 풀 PIE 5분+)은 마지막 단계에 통합 검증으로 묶기 (예: "GA_Dodge 캔슬 게이트 추가" → 검증: "PIE에서 캔슬 윈도우 안/밖 시점에 회피 → 윈도우 밖에서 차단 로그 확인")

## 버그 디버깅 (Log-First)

버그/이슈 리포트 시 **추측 수정 금지**. 의심 경로 분기점에 디버그 로그(`UE_LOG`) 먼저 심어 빌드 후 유저 테스트 요청 → 로그 분석으로 실제 실행 경로 식별 → 원인 특정 후 수정 → 수정 완료 후 로그 제거. 한 번 추측 수정 실패하면 즉시 로그 방식으로 전환. 상세 절차는 `systematic-debugging` 스킬 참조.

## 적 테스트 세팅 (개발용)

적(보스/잡몹)을 방어/공격 테스트 구성으로 바꾸는 절차는 **`/enemy-test-setup` 커맨드** 단일 진실원에 있다 (콘솔 cvar 만 세팅 — 에셋 무변경). 콘솔 치트 전체 목록·자연어 사용 예시·한계는 `docs/testing/enemy-test-setup-guide.md`.

**필수 로드 룰**: "적 테스트 세팅 / 방어모드·공격모드 세팅(만들어줘/세팅해줘) / 콤보 테스트 / 강제 패링·가드·회피 세팅 / 체간 고정·안 쌓임 / 히어로 공격 등급 강제 / `ForceEnemyBT`·`ForceComboID`·`ForceComboHits`·`ForceComboDuration`·`ForceDefenseDecision`·`NoPostureBuildup`·`ForceHeroAttackGrade`·`ForceParry` 등 디버그 cvar" 신호 시 `/enemy-test-setup` 커맨드를 즉시 로드해 절차대로 세팅한다. 실행 전제 — 이 체크아웃 에디터 연결(+PIE) 필요, BT/콤보 cvar 는 다음 스폰 반영(이미 스폰된 적은 재스폰/PIE 재시작).

## GAS 규칙

GAS(태그 관리, 매크로, Blocking 분류, LooseGameplayTag 충돌)는 **`gas-rules` 스킬**에 분리되어 있다. GameplayAbility/GA_*/ASC/AttributeSet/AssetTags/ActivationOwnedTags/ActivationBlockedTags/`UE_DEFINE_GAMEPLAY_TAG`/`NaviGameplayTags::*`/State_*·Ability_* 태그/어빌리티 활성·캔슬·블락 작업 시 자동 로드.

## 테이블 시스템 (데이터 파이프라인)

테이블(xlsx → CSV → DataTable) 작업은 **`table-system` 스킬**에 분리되어 있다. 사용자가 테이블/Row 구조체/`NaviData::*` 캐시 API/`FindByXXXID`/`GetDataByKey`/멀티시트/xlsx·CSV/`AttackInfoID`·`NodeID` 등을 언급하거나 테이블 관련 코드를 작성/수정할 때 자동 로드한다.

## 리소스 관리 (NaviResourceSubsystem)

런타임 에셋 로드(NaviResourceSubsystem 카테고리 기반/전체경로/비동기 로드)는 **`resource-subsystem` 스킬**에 분리되어 있다. `NaviResourceSubsystem`/`EResourceCategory`/`LoadMontage`·`LoadCAS`·`LoadSequence`/`LoadAsset`·`LoadAssetAsync`/`LoadObject`·`TryLoad`·`LoadSynchronous`/`TSoftObjectPtr`/카테고리 헤드경로 작업 시 자동 로드.

핵심 원칙만 CLAUDE.md에 잔류: **모든 런타임 에셋 로드는 NaviResourceSubsystem을 경유한다. `LoadObject()`/`TryLoad()`/`LoadSynchronous()` 직접 호출 금지** (예외: `NaviTableSubsystem` 초기 DataTable 로드).

## 몽타주 종료 감시 (Montage Lifecycle)

몽타주 종료·인터럽트 감시 코드는 **`montage-lifecycle-rules` 스킬**에 분리되어 있다. `Montage_SetEndDelegate`/`OnMontageEnded`/`OnMontageBlendingOut`/`bInterrupted`/`UNaviAbilityTask_WaitMontage`/`WaitMontage`/`UNaviMontageInstanceWatcher`/`UAbilityTask_PlayMontageAndWait`/`bAllowInterruptAfterBlendOut` 등을 언급하거나 몽타주 종료를 감시·대기하는 코드(어빌리티 태스크/컴포넌트/BTNode)를 작성·수정할 때 자동 로드.

핵심 원칙만 CLAUDE.md에 잔류: **raw `OnMontageEnded.AddDynamic`/`Montage_SetEndDelegate` 직접 바인딩 금지 — 재사용 클래스(`UNaviAbilityTask_WaitMontage`/`UNaviMontageInstanceWatcher`)를 쓰고, 재생+대기가 필요할 때만 엔진 `UAbilityTask_PlayMontageAndWait`를 `bAllowInterruptAfterBlendOut=true`로 사용** (자연 BlendOut 후 tail 인터럽트에서 종료 통지 누락 방지).

## Behavior Tree 노드 (적 AI BT)

BT 노드(BTTask/BTDecorator/BTService) 작업·검토·구상은 **`bt-node-reference` 스킬**에 분리되어 있다. `BTTask_Navi*`/`BTDecorator_Navi*`/`BTService_Navi*`/`Behavior Tree`/`BT 노드`/`BT_NaviEnemy`/`BB_NaviEnemy`/적 AI BT/잡몹(Fodder)·보스 BT/거리 분기/`AggressionTimer`/`TelegraphReact`/가드·패리 BT 분기/`behavior_tree`·`auto_arrange` 툴 등을 언급하거나, BT 노드 코드를 작성·수정·검토하거나, 기존 노드로 가능/불가능·신규 노드 필요 여부를 판단할 때 자동 로드.

핵심 원칙만 CLAUDE.md에 잔류: **BT 노드 작업 전 개별 노드 코드를 열기 전에 먼저 `docs/references/bt-node-reference.md`(전체 노드 인벤토리 + 횡단 개념 + 빠른 판단 가이드)를 펼쳐 1차 판단을 좁힌다. 단 중요 작업(수정/신규 노드/사양 확정) 전에는 반드시 해당 노드의 현재 `.h`/`.cpp`를 직접 재확인** (레퍼런스는 스냅샷, 단일 진실원은 코드). 노드 추가·수정 시 레퍼런스 표 + 변경 이력 갱신.

## UE LLM Toolkit

- **도메인 로드**: `/ue-toolkit` 스킬 사용 (예: `/ue-toolkit code`, `/ue-toolkit all`, 파라미터 없으면 `all`)
