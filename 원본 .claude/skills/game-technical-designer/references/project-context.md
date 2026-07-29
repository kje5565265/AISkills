# Proto_NAVI 프로젝트 컨텍스트 (Technical Designer용)

> 이 문서는 Technical Designer 스킬이 Proto_NAVI 프로젝트에서 작업할 때 참조하는 프로젝트 고유 컨텍스트다.
> 작업 시작 시 이 문서를 먼저 읽고, 프로젝트의 기존 아키텍처와 사양서를 존중하여 설계할 것.

## 프로젝트 개요

- **장르**: 세키로 스타일 3인칭 하드코어 액션 (1:1 / 소수 전투 중심)
- **엔진**: Unreal Engine 5.7
- **타겟**: Steam/PC/콘솔
- **단일 C++ 모듈**: `Proto_NAVI` (서브모듈 없음)
- **로컬 플러그인**: KawaiiPhysics, UltimateHitReactionPlugin

## 소스 구조

```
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
  _Legacy/                # 더 이상 사용하지 않는 코드
```

## 핵심 기술 스택

### GAS (Gameplay Ability System) 기반 전투
- `UNaviAbilitySystemComponent` — 캐릭터별 ASC
- `UNaviGameplayAbility` — 베이스 GA (공격, 가드, 회피, 점프 등)
- `UNaviAttributeSet` — HP, Posture, Stamina, Baek 등 전투 스탯
- **Gameplay Tags 기반 상태 관리**: `State_Blocked_*`, `State_Combat_*` 등

### ANS (Animation Notify State) 기반 전투 윈도우
- **ANS Universal Gate (25번 사양서)**: `IsInCombatAction()` 헬퍼로 전투 행동 중 판정 통합
- 공격 윈도우, 캔슬 윈도우, 무적 윈도우, 슈퍼아머 윈도우 등을 ANS로 제어
- 히트 판정, 가드 판정, 패리 판정 모두 ANS 기반

### 데미지 파이프라인 (18번 사양서)
- 2-Tier 보정 구조: 가산 보정 → 곱산 보정
- 3대 독립 값: HP / 체간(Posture) / 넉백(Knockback)
- 패링 양방향 체간 반사
- WeaponScale, BonusDamage 가산, Critical Hit 시스템

### 콤보 시스템 (03번 사양서)
- Tree-Graph 기반 콤보 구조 (v2)
- `DT_CGKatanaNode` 테이블 기반 노드 정의
- ANS_ComboWindow에서 입력 버퍼 소비 → 다음 노드 전이

### 처형/Groggy/Last Stand (07번, 13번 사양서)
- Groggy 조건: DT_GroggyCondition 테이블 기반
- Last Stand: HP=0 시 체간 페이즈 전환
- Score 누적 기반 강제 처형 이벤트
- ExecutionCondition: `bRequireGroggy` 단일 조건 스키마
- **그로기 3-Section 몽타주**: Start→Loop→End 구조. NextSection 설정으로 Loop 무한 반복, JumpToSection("End")로 탈출
- **그로기 진입 원인 3종**: 일반 체간 붕괴(Start), 가드 브레이크(GuardBreakStart), 리코일 붕괴(RecoilBreakStart — 패링으로 인한 공격자 측 붕괴)
- **Penalty Logic (§5.5.3)**: 그로기 중 피격 시 DamagePosture × GroggyPenaltyMultiplier(2.0) 만큼 체간 즉시 회복(감소). 강한 공격일수록 처형 기회 급감
- **그로기 중 체간 방향 반전**: DamagePosture를 증가가 아닌 감소로 적용 (NaviPostureAttributeSet::PostGameplayEffectExecute에서 State_Groggy 분기 필요)

### 타격 연출 시스템 (Profile + Juice)
- **Profile 계층**: `UNaviHitProfile` / `UNaviGuardProfile` / `UNaviParryProfile` / `UNaviChainParryProfile` — 공격자·방어자 양측에 `FReactionDetail`(Physical + Juice) 지정
- **JuicePreset** (`NaviReactionPresets.h`): 히트스톱, 카메라 셰이크, 진동, SFX, VFX — `PlayJuice()` 한 번 호출로 일괄 실행
- **경계 규칙**: DT_AttackInfo는 전투 수치(데미지, 체간, 넉백)만 담당. 공격 등급별 차등 연출 = 다른 Profile 할당으로 해결

### 입력 시스템 (Enhanced Input)
- **파이프라인**: IMC→IA→GameplayTag→GAS Ability
- **UNaviInputConfigData**: NativeInputActions(이동/카메라) + AbilityInputActions(전투) 분리
- **Tap/Hold 분기**: B/Shift는 IMC Trigger(Tap/Hold)로 분기 가능. X/LMB 공격 분기(약공격→강공격 전환)는 `UInputPressTypeDetector` 모듈 필요 (Proto1 필수)

### 락온 시스템 (05번 사양서)
- 8방향 스냅, 오클루전, 우선순위 처리
- 소프트락 / 하드락 구분
- `TWeakObjectPtr<>` 기반 타겟 참조

### NaviTableImporter 데이터 파이프라인

게임 데이터는 기획자가 **xlsx**로 관리하며, 자동화 파이프라인을 통해 엔진에 반영된다.

**파이프라인 흐름**:
```
xlsx (기획자 편집) → Python(openpyxl) → CSV + Meta JSON → NaviTableImporter(에디터) → Row 구조체 자동생성 + UDataTable .uasset
```

**폴더 구조**:
```
../GameDataTable/                    # 프로젝트 외부 (git 별도 관리)
  Used/                              # 활성 xlsx 소스
    Character.xlsx                   # 캐릭터 기본 스탯 (HP, Posture, Baek 등)
    DT_Katana_AttackInfo.xlsx        # 카타나 공격별 데이터 (데미지, 히트 등급 등)
    CG_Katana_NodeTable.xlsx         # 콤보 그래프 노드 정의
    CG_Katana_ComboTable.xlsx        # 콤보 시퀀스 정의
    ExecutionCondition.xlsx          # 처형 진입 조건 (Tier/SizeClass별)
    ExecutionVariation.xlsx          # 처형 연출 변형
    _EnumType.xlsx                   # 공용 Enum 정의
  ResultCSV/                         # Python 변환 결과 (CSV)
  Tool/                              # 변환 스크립트
  import_tables.bat                  # 일괄 임포트 배치
```

**자동 생성물 (C++ 측)**:
```
Source/Proto_NAVI/Data/Generated/
  FNaviCharacterRow.h                # Character.xlsx → Row 구조체
  FNaviDTKatanaAttackInfoRow.h       # DT_Katana_AttackInfo.xlsx → Row 구조체
  FNaviCGKatanaNodeTableRow.h        # CG_Katana_NodeTable.xlsx → Row 구조체
  FNaviCGKatanaComboTableRow.h       # CG_Katana_ComboTable.xlsx → Row 구조체
  FNaviExecutionConditionRow.h       # ExecutionCondition.xlsx → Row 구조체
  FNaviExecutionVariationRow.h       # ExecutionVariation.xlsx → Row 구조체
```

**런타임 접근 API**: `NaviData::{TableName}` 네임스페이스에서 캐시된 데이터 접근. 검색 함수는 Row 헤더의 `[커스텀 선언 시작/끝]` 마커 안에 구현.

**에디터 임포트**: DontCry 메뉴 > 데이터 > 테이블 임포트 (또는 에디터 툴바 버튼)

**현재 테이블 6종 요약**:
| 테이블 | Row 구조체 | 주요 필드 | 용도 |
|--------|-----------|----------|------|
| Character | FNaviCharacterRow (10필드) | CharacterTier, HP, MaxPosture, LifeCount 등 | 캐릭터 기본 스탯 |
| DT_Katana_AttackInfo | FNaviDTKatanaAttackInfoRow (10필드) | 공격별 데미지, 히트 등급, 넉백 등 | 무기 공격 데이터 |
| CG_Katana_NodeTable | FNaviCGKatanaNodeTableRow | NodeID, 몽타주, 입력 조건 등 | 콤보 그래프 노드 |
| CG_Katana_ComboTable | FNaviCGKatanaComboTableRow | ComboID, 시퀀스, 전이 규칙 등 | 콤보 시퀀스 |
| ExecutionCondition | FNaviExecutionConditionRow (3필드) | Tier, SizeClass, bRequireFinishable | 처형 조건 |
| ExecutionVariation | FNaviExecutionVariationRow (8필드) | 처형 연출 변형 데이터 | 처형 연출 |

### 사양서 23→25 재번호
- 원래 23번이었던 "ANS 전투 게이트" 사양서가 25번으로 이동
- 22(인카운터/스폰), 23(체크포인트/세이브), 24(비전투AI/색적/패트롤)은 원래 로드맵 번호 유지

### 현재 개발 단계: Proto1
- **목표**: 전투 코어 검증 (Boss_01 + Fodder + 단일 전투 스테이지)
- **확인된 이슈**: 그로기 몽타주 1회 재생 문제, 가드 브레이크 미연출, 그로기 중 체간 방향 반전 미구현
- **dev-plans**: `fix-groggy-system-issues.md` (해결 방안), `input-mapping-rework-guide.md` (입력 매핑 전면 조정)

## 사양서 체계

### 문서 위치
```
docs/combat-specs/
  00-combat-design-philosophy.md       # 전투 설계 철학
  01~16: 핵심 전투 시스템 사양서       # 구현 진행 중
  17-combat-stat-system.md             # HP/Posture/Stamina/Baek (v1.6)
  18-damage-pipeline-system.md         # 데미지 계산 파이프라인 (v1.1)
  19-enemy-archetype-pattern-system.md # 적 아키타입 4-Tier (v1.3)
  20-combat-camera-presentation.md     # 전투 카메라/프레젠테이션 (v1.1)
  21-combat-hud-ui-system.md           # 전투 HUD/UI (v1.2)
  22-encounter-spawn-system.md         # 인카운터/스폰 (placeholder)
  23-checkpoint-save-system.md         # 체크포인트/세이브 (placeholder)
  24-stealth-patrol-traversal-system.md # 비전투 AI (placeholder)
  25-combat-ans-universal-gate.md      # ANS 유니버설 게이트 (v1.0)
  reviews/                             # 코드비교리포트 + FQA/TD 교차 리뷰
  dev-plans/                           # Proto1 종합요약, 에셋 트래킹
```

### 코드비교리포트 형식
사양서와 실제 C++ 코드를 대조하여 갭을 분석하는 리뷰 문서. `reviews/` 폴더에 16건+α 보관.
- A 유형: 사양서 ≠ 코드 (불일치)
- B 유형: 설계 결정 필요
- C 유형: 미구현

### FQA + Technical Designer 교차 검증
사양서 완성 시 FQA와 Technical Designer가 각각 독립 리뷰 → 교차 대조.
리뷰 문서 예: `FQA-LD-review-17-18-v1.md`, `td-20-camera-presentation-review.md`

## C++ 코딩 규칙 (기술 명세 작성 시 준수)

- **중괄호**: Allman 스타일
- **들여쓰기**: Tab
- **주석**: 한국어
- **네이밍**:
  - BP 노출 멤버: PascalCase
  - private/protected 멤버: `_camelCase`
  - 로컬: camelCase
  - 함수 파라미터: PascalCase
- **UObject 포인터**: 멤버는 `TObjectPtr<>`, 파라미터/로컬은 raw pointer
- **비소유 참조**: `TWeakObjectPtr<>` + `IsValid()` 체크
- **if-return**: 반드시 블록 `{}` 안에

## 기술 설계 시 체크리스트 (Proto_NAVI 전용)

1. 해당 시스템의 사양서 번호를 확인하고, 최신 버전을 읽었는가?
2. 기존 사양서와의 의존 관계(Cross-Reference)를 파악했는가?
3. GAS 기반인가, 독립 컴포넌트인가? ASC 통합 필요 여부 확인
4. DataTable 연동이 필요한가? NaviTableImporter 파이프라인 활용 가능 여부 확인
5. ANS 윈도우가 필요한가? 25번 사양서의 Universal Gate 규칙 준수
6. Hero ↔ Enemy 양측 영향 분석을 수행했는가?
7. Gameplay Tags 추가 시 기존 태그 체계(`NaviGameplayTags`)와 일관성 확인
