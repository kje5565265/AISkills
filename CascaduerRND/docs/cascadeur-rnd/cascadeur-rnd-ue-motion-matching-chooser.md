# Cascadeur R&D UE Motion Matching Chooser Analysis

> **R&D 트랙: 공유 (A·B 공통)**. [트랙 구분](../cascadeur-rnd-tracks.md)

작성일: 2026-06-04

## 목적

이 문서는 Hero가 실제 런타임에서 사용하는 Motion Matching Chooser 경로를 기준으로, Cascadeur 기반 Pose Search Database로 교체할 때 어떤 Chooser 행을 유지하고 어떤 행을 교체해야 하는지 기록한다.

성공 사례 자체는 `../cascadeur-rnd-records/cascadeur-rnd-success-notes.md`에 기록하고, Chooser 구조 분석과 교체 기준은 이 문서에서 관리한다.

## 실제 Hero Motion Matching 진입 경로

현재 플레이 기본 Pawn과 AnimBP 연결은 다음과 같다.

```text
GM_Dev
-> /Game/Actors/Heroes/Ho/BP_Hero_Ho
-> CharacterMesh0.AnimClass
-> /Game/Actors/Heroes/ABP_Hero_Base
```

`ABP_Hero_Base`의 `Update_MotionMatching` 실행 흐름은 다음과 같다.

```text
Update_MotionMatching
-> Evaluate Chooser: CHT_Hero_Master
-> Set ValidDatabases
-> MotionMatchingAnimNodeLibrary::SetDatabasesToSearch()
```

즉, Hero Motion Matching의 1차 진입점은 아래 Chooser다.

```text
/Game/Actors/Heroes/00_Shared/Animations/MMD/CHT_Hero_Master
```

`CHT_Hero_Master`는 조건에 따라 Combat, Guard, Neutral 계열 하위 Chooser 또는 Pose Search Database 묶음을 반환한다. Cascadeur 전용 실험은 기존 Master를 직접 훼손하기보다 Cascadeur 전용 하위 Chooser를 준비한 뒤, 테스트 Master 또는 기존 Master의 분기만 교체하는 방식이 안전하다.

## Cascadeur 전용 Chooser 전략

사용자가 수동 생성한 Cascadeur 전용 Chooser는 다음 두 개다.

```text
/Game/Actors/Heroes/00_Shared/Animations/MMD/CHT_Hero_Cascadeur_Combat
/Game/Actors/Heroes/00_Shared/Animations/MMD/CHT_Hero_Cascadeur_Guard
```

기본 전략:

```text
CHT_Hero_Master
├─ Combat 조건 -> CHT_Hero_Cascadeur_Combat
└─ Guard 조건   -> CHT_Hero_Cascadeur_Guard
```

단, 현재 작업 범위에서는 `CHT_Hero_Cascadeur_Combat`부터 분석하고 교체한다. `CHT_Hero_Cascadeur_Guard`는 우선 에셋만 만들어두고 이후 Guard 전용 애니메이션 정리 단계에서 연결한다.

## CHT_Hero_Cascadeur_Combat 상위 행 유지/교체 기준

`CHT_Hero_Cascadeur_Combat`의 상위 행 중 아래 3개는 당장 수정하지 않는다.

| 행 | 유지 사유 |
|----|----------|
| `Combat InAir` | 공중 상태는 기존 GASP/로코모션 데이터를 계속 사용한다. |
| `Crouch Idle` | 쭈그린 자세는 현재 Cascadeur 전투 걷기 실험 범위 밖이다. |
| `Crouch Moving` | 쭈그린 이동도 기존 로코모션을 유지한다. |

우선 교체 분석 대상은 아래 4개다.

| 행 | 목적 |
|----|------|
| `Combat Idles` | Idle, Turn in Place, Stop, Land 후보 선택 |
| `Combat Walks` | Walk loop/start/stop/pivot 후보 선택 |
| `Combat Runs` | Run loop/start/stop/pivot 후보 선택 |
| `Combat Sprint` | Sprint loop/start/stop/pivot 후보 선택 |

## Combat Idles 하위 Chooser 분석

`CHT_Hero_Cascadeur_Combat > Combat Idles`는 현재 Idle 계열 상태에서 어떤 Pose Search Database를 검색할지 선택하는 하위 Chooser다.

스크린샷 기준 행과 실제 Pose Search Database 의존성 분석 결과는 다음과 같다.

| 행 | 조건 요약 | 반환 PSD | 실제 포함 애니메이션 |
|----|----------|----------|----------------------|
| Guard Turn | `ShouldTurnInPlace=True`, `IsDefending=True` | `PSD_Guard_Turn` | Guard 전용 제자리 회전 45/90/135/180도 L/R |
| Combat Turn | `ShouldTurnInPlace=True`, `IsDefending=False` | `PSD_Dense_Stand_TurnInPlace` | 일반 Stand 제자리 회전 45/90/135/180도 L/R |
| Guard Walk Stop | `Speed2D >= 20`, `IsDefending=True` | `PSD_Guard_WalkStop` | Guard Walk Stop, F/B/L/R/대각 + 좌우 발 버전 |
| Sprint Stop | `Speed2D >= 550`, `IsDefending=False` | `PSD_Dense_Stand_Sprint_Stops` | Sprint Stop, F/FL/FR + 좌우 발 |
| Run Stop | `Speed2D >= 100`, `IsDefending=False` | `PSD_Dense_Stand_Run_Stops` | Run Stop, F/B/L/R/대각 + 좌우 발 |
| Walk Stop | `Speed2D >= 20`, `IsDefending=False` | `PSD_Dense_Stand_Walk_Stops` | Walk Stop, F/B/L/R/대각 + 일부 Stand Turn 90/135/180 포함 |
| Light Land | `JustLanded_Light=True` | `PSD_Dense_Stand_Idle_Lands_Light` | Light Landing, F/B/L/R + 좌우 발 |
| Heavy Land | `JustLanded_Heavy=True` | `PSD_Dense_Stand_Idle_Lands_Heavy` | Heavy Landing, F/B/L/R + 좌우 발 |
| Guard Idle | `Speed2D <= 20`, `ShouldTurnInPlace=False`, `IsDefending=True` | `PSD_Guard_Idle` | `AS_Ho_GuardIdle_Loop` |
| Combat Idle | `Speed2D <= 20`, `ShouldTurnInPlace=False`, `IsDefending=False` | `PSD_Combat_Idle` | `MH_GhostSamurai_APose_Idle` |

## Combat Idles 교체 우선순위

현재 Cascadeur 전투 로코모션 실험에서 우선 교체할 가능성이 높은 PSD는 다음이다.

```text
PSD_Combat_Idle
PSD_Dense_Stand_TurnInPlace
PSD_Dense_Stand_Walk_Stops
PSD_Dense_Stand_Run_Stops
PSD_Dense_Stand_Sprint_Stops
```

아래 PSD는 현재 단계에서는 유지 후보로 둔다.

```text
PSD_Guard_Turn
PSD_Guard_WalkStop
PSD_Guard_Idle
PSD_Dense_Stand_Idle_Lands_Light
PSD_Dense_Stand_Idle_Lands_Heavy
```

유지 이유:

- Guard 계열은 `CHT_Hero_Cascadeur_Guard` 작업에서 별도로 다룬다.
- Landing 계열은 Cascadeur 전투 걷기/전환 실험과 직접 관련이 낮다.
- 공중과 Crouch 계열은 기존 GASP 로코모션을 유지하기로 했다.

## 주의 사항

`CHT_Hero_Cascadeur_Combat`은 생성 직후 에셋 검색에는 잡혔지만 dependency 조회에서 0개가 반환된 적이 있다. 복사 직후 저장 또는 Asset Registry 갱신 타이밍 문제일 수 있으므로, 실제 교체 전에는 에디터에서 해당 Chooser를 저장한 뒤 다시 의존성을 확인한다.

Chooser Table은 프로그래밍 방식 생성/수정 시 직렬화 문제가 생긴 이력이 있다. 따라서 Chooser 행 구조 자체는 에디터 UI에서 수동 조정하고, Codex는 조건/PSD/애니메이션 의존성 분석과 교체 대상 기준표를 제공하는 방식이 안전하다.
