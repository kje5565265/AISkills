# Proto_NAVI 프로젝트 컨텍스트 (Game Developer용)

> 이 문서는 Game Developer 스킬이 Proto_NAVI 프로젝트에서 작업할 때 참조하는 프로젝트 고유 컨텍스트다.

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
  Character/              # NaviCharacter, NaviPlayableCharacter, Abilities/
  Component/              # LockOn, CombatDirector, Attacker/Victim/Weight 이동 컴포넌트
  Data/Generated/         # NaviTableImporter 자동 생성 Row 구조체
  Hero/                   # NaviHero (메인 플레이어블 캐릭터)
  Input/                  # NaviInputConfigData
  Public/                 # NaviCommonTypes, NaviGameplayTags, NaviLockOnConfig, DataAsset, Settings
  Utility/                # NaviGameplayStatics, NaviCharacterUtils
```

## NaviTableImporter 데이터 파이프라인

게임 데이터는 **xlsx**로 관리되며 자동화 파이프라인을 통해 엔진에 반영된다.

**파이프라인 흐름**:
```
xlsx (기획자 편집) → Python(openpyxl) → CSV + Meta JSON → NaviTableImporter(에디터) → Row 구조체 자동생성 + UDataTable .uasset
```

**폴더 구조**:
```
../GameDataTable/                    # 프로젝트 외부 (git 별도 관리)
  Used/                              # 활성 xlsx 소스
    Character.xlsx                   # 캐릭터 기본 스탯
    DT_Katana_AttackInfo.xlsx        # 카타나 공격 데이터
    CG_Katana_NodeTable.xlsx         # 콤보 그래프 노드
    CG_Katana_ComboTable.xlsx        # 콤보 시퀀스
    ExecutionCondition.xlsx          # 처형 조건
    ExecutionVariation.xlsx          # 처형 연출 변형
    _EnumType.xlsx                   # 공용 Enum 정의
  ResultCSV/                         # Python 변환 결과 (CSV)
  Tool/                              # 변환 스크립트
  import_tables.bat                  # 일괄 임포트 배치
```

**자동 생성물 (C++ 측)**:
```
Source/Proto_NAVI/Data/Generated/
  FNaviCharacterRow.h                # 10필드: CharacterTier, HP, MaxPosture, LifeCount 등
  FNaviDTKatanaAttackInfoRow.h       # 10필드: 공격별 데미지, 히트 등급
  FNaviCGKatanaNodeTableRow.h        # 콤보 노드 데이터
  FNaviCGKatanaComboTableRow.h       # 콤보 시퀀스 데이터
  FNaviExecutionConditionRow.h       # 3필드: Tier, SizeClass, bRequireFinishable
  FNaviExecutionVariationRow.h       # 8필드: 처형 연출 변형
```

**런타임 접근 API**: `NaviData::{TableName}` 네임스페이스. 캐시된 데이터 접근. `NaviTableSubsystem`이 GameInstance 수명 동안 유지.

**코딩 규칙**:
- 테이블 검색 함수는 Row 헤더의 `[커스텀 선언 시작/끝]` 마커 안에 구현
- 일반 코드에서 `GetAll()`로 직접 순회 금지 → 검색 함수 호출
- 테이블에서 읽어와 런타임 세팅하는 값은 BP에 노출하지 않음 (내부 전용)

**에디터 임포트**: DontCry 메뉴 > 데이터 > 테이블 임포트

## 핵심 기술 스택

- **GAS**: GA/ASC/AttributeSet/GameplayTag 기반 전투
- **ANS Universal Gate (25번 사양서)**: `IsInCombatAction()` 통합 헬퍼
- **데미지 파이프라인 (18번)**: 2-Tier 보정, HP/체간/넉백 3대 독립 값
- **콤보 시스템 (12번)**: Tree-Graph + DataTable 기반
- **처형/Groggy (07/13번)**: Score 누적 → 강제 처형
- **체간/그로기 (13번)**: 0=안정, MaxPosture 도달 시 붕괴→그로기. 3-Section 몽타주(Start→Loop→End). 그로기 진입 원인 3종: 일반 붕괴 / 가드 브레이크 / 리코일 붕괴(패링으로 인한 공격자 측 붕괴)

### 타격 연출 시스템 (Profile + Juice)

Proto1의 타격 연출은 **Profile + JuicePreset + PlayJuice()** 가 전담한다.

- **Profile 계층**: `UNaviHitProfile` / `UNaviGuardProfile` / `UNaviParryProfile` / `UNaviChainParryProfile` — 각각 공격자·방어자 양측에 `FReactionDetail`(Physical + Juice) 지정
- **JuicePreset** (`NaviReactionPresets.h`): 히트스톱(`FJuiceTimeDilationSettings`), 카메라 셰이크(`FJuiceCameraSettings`), 진동, SFX, VFX
- **실행**: `UNaviCombatDirectorComponent::PlayJuice()` 한 번 호출로 전체 연출 일괄 실행
- **DT_AttackInfo는 전투 수치(데미지, 체간, 넉백, 리액션 유형)만 담당**. 공격 등급별 차등 연출 = 다른 Profile을 할당하는 것으로 해결

### 입력 시스템 (Enhanced Input)

- **IMC→IA→GameplayTag→GAS Ability** 파이프라인
- **UNaviInputConfigData**: IA↔GameplayTag 매핑 DataAsset. NativeInputActions(이동/카메라)와 AbilityInputActions(전투) 분리
- **Tap/Hold 분기**: B/Shift(회피/스프린트)는 IMC Trigger로 분기. X/LMB 공격 분기는 `UInputPressTypeDetector` 모듈 필요 (Press 즉시 약공격→Hold 시 캔슬 전환)

## 현재 개발 단계: Proto1

- **목표**: 전투 코어 검증 (Boss_01 + Fodder + 단일 전투 스테이지)
- **Phase 0** (진행 차단 해결): 재피격 처리, ANS 게이트, ApplyRecoil, 넉백 RM, ProcessHit 통합
- **Phase 1** (핵심 구현): HitStop 에셋, 적 AI BT, 사망→리스폰, 콤보 잔여 수정
- **비코드 작업**: Juice 에셋 6종, 카메라 커브 7종, Profile 4종, 사운드 7종, HUD 5종 (병렬 진행)
- **확인된 이슈**: 그로기 몽타주 1회 재생 문제, 가드 브레이크 미연출, 그로기 중 체간 방향 반전 미구현

## 사양서 위치

```
docs/combat-specs/
  00~25: 전투 시스템 사양서 (25건)
  reviews/: 코드비교리포트 + FQA/TD 교차 리뷰
  references/: 레퍼런스 분석 + 아키텍처 제안서
  dev-plans/: 개발 계획 + 에셋 트래킹
    Proto1-종합요약.md           # Proto1 전체 로드맵
    fix-groggy-system-issues.md  # 그로기 시스템 3가지 버그 해결 방안
    input-mapping-rework-guide.md # 입력 매핑 전면 조정 가이드
```
