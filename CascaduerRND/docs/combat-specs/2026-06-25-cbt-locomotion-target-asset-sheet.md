# Cbt 로코모션 목표 에셋 시트 (생산 타깃 카탈로그)

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../cascadeur-rnd-tracks.md)

> Record type: production target catalog = **역산 파이프라인의 루트**. 우리가 목표 공정으로 생산해야 하는 산출물 전수.
>
> 상태 표기: `[확정]` 조남영 확인(2026-06-25, 구조·게이트·네이밍·축) / `[GASP 확정]` per-clip 정확 행·메타데이터 = `gasp_catalog_dump.csv` 실데이터에서 결정론적으로 도출(완료).
>
> **권위 원본 위치(2026-06-25 갱신):** `gasp_catalog_dump.csv`는 off-machine 추정이었으나 이 머신 **`D:/Github/Proto_NAVI_UE58/NaviLog/gasp_catalog_dump.csv`(926행)** 에 실재 확인. per-clip 타깃 행은 이 dump에서 생성 완료.
> **기록 시트(권위본) = `2026-06-25-cbt-locomotion-production-matrix.xlsx`**(본 폴더; Targets 725행 + Summary 시트, `status`·`folder`·`posture` 컬럼·필터·L0 강조). 동일 데이터 CSV 동반본 = `2026-06-25-cbt-locomotion-targets.csv`(grep/diff용). **둘 다 생성기 `Local/Scripts/analyze_gasp_for_target_sheet.py`에서 결정론적으로 생성** — 단일 진실원은 생성기, 두 파일은 산출물이라 드리프트 없음. 스코프 = **폴더 기반**(Walk/Run/Sprint/Idle).
>
> 출처: `../cascadeur-rnd-records/external/2026-06-12-gasp-combat-locomotion-mass-production.md` §1, Phase 0 실증.

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-06-25 | 조남영 / Claude | 신설. 확정 구조에서 타깃 프레임워크·수량·네이밍 기록 |
| 2026-06-25 | Claude | GASP dump(D: 실재) 확보 → per-clip 결정론 생성. 수량 `[추정]`→`[GASP 확정]`. 의존성 레이어(L0/L1) + 우선순위 추가. 신규 패밀리 식별, Jump·PoseHold 제외 |
| 2026-06-25 | 조남영 / Claude | **스코프를 gait 이름 → 폴더 기반 재도출**(이름 스코핑이 Slide 서브시스템 분절). Proto1 = Walk/Run/Sprint/**Idle**(필수). Slide·AimOffset Proto1 제외(Slide 향후 필수). Idle 패밀리(IdleLoop/IdleBreak/TurnInPlace) 추가. Neutral 505 + Guard 224 = **729**, 우선순위 미정 0. dump가 Relaxed 누락(불완전) 기록 |
| 2026-06-26 | Codex 교차검토 / Claude | Guard 게이트 전환 4행 제거(소스 gait Loop 없어 생산 불가 모순) → Guard 220, 합 **725**. 우선순위 판단 = "1슬라이스 일반화"가 아니라 변종 클래스별 게이트 사다리임을 정정(registry 반영) |

## 1. 확정 프레임워크 `[확정]`

- **게이트(gait)**: Walk → Run → Sprint (생산 우선순위 순)
- **스탠스(상체 자세) = 미러 피봇 (모션 분류 체계상의 꼭지점)** `[확정]`: "미러 피봇"의 **'피봇' = 모션 분류 개념상의 꼭지점**(classification vertex)이다. ⚠️ **로코모션 `Pivot` 패밀리(이동 중 방향 반전)와 무관** — 같은 단어, 다른 개념. 상체 스탠스 {**Sheathed**(납도), **Guard**(가드), **Combat**(발도), …}가 모션 분류의 **최상위 꼭지점**이고, **Proto1 시점 = Sheathed + Guard**. repo 근거 = `Cascadeur_Animater/AS_M_Neutral_*_Combat-Upper.casc` · `*_Guard-Upper.casc` · `*_Unarm.casc`.
  - **생산 구조 `[확정 2026-06-25 조남영]`**: **GASP의 역할 = 생산할 모션의 "목록 + 카테고라이즈(분류·네이밍)" 참고, 그뿐.** GASP/Neutral 클립을 변형·합성해 스탠스를 만드는 게 **아니다**(스탠스 간 데이터 파생 엣지 없음). 각 스탠스는 **자기 베이스 포즈에서 S02 파이프라인으로 독립 생산(별도 생산)**, GASP 카탈로그는 "무엇을 어떤 분류로 만들지"의 레퍼런스일 뿐.
    - **Neutral = 생산 타깃, full 어휘(폴더 기준 505).** Guard = **Walk 폴더(이동)만, 게이트 전환 제외 = 220** 별도 생산(Run/Sprint 제외). Sheathed/Combat = Proto 후속. **Sheathed ≠ Neutral (확정 2026-06-26):** 기존에 Sheathed를 Neutral로 *임시* 동작시켰을 뿐(Guard-Upper 오버레이와 같은 임시 조치). **대량 생산 가능 시점에 Sheathed를 별도 스탠스로 새로 생산**한다. 즉 현재 Neutral 생산물은 Sheathed의 임시 대체이며 영구 Sheathed 아님.
    - ⚠️ 애니메이터 소스의 상체 오버레이 구조(`AS_M_Neutral_*_Guard-Upper.casc`)는 **로코모션 자동화 부재 동안의 임시 조치**일 뿐 설계 모델이 아니다 — 범위·구조 근거로 쓰지 않는다.
- **네이밍**: `{Stance}_{Gait}_{Family}_{Dir}_{Foot}` (스탠스 토큰 반영 — Sheathed/Guard. 기존 `Cbt_`=발도 가정은 스탠스 축 미반영이라 정정 대상) — 단, 전환 패밀리(Box/Diamond/Hourglass/Pivot)는 Phase 0 기준 `{from}_{to}_{시작발}` 구조: `Cbt_{Gait}_{Family}_{From}_{To}_{Foot}`
- **방향(8-way)**: F, B, LL, LR, RL, RR, FL, FR, BL, BR (측면은 좌·우 × 발 lane 4변형 — Phase 0) + Loop 사선 `F_L_20`/`F_R_20`
- **발위상(Foot)**: `Lfoot`, `Rfoot` (Start/Stop/전환/Turn에 적용; Loop는 발 lane으로 흡수)
- **Turn 각도**: 45 / 90 / 135 / 180
- **모드**: strafe(페이싱 고정) / 회전형(몸이 진행방향) — **클립별 실측값**(Phase 0: 핵심 666건 = 방향유지 373 + 회전 수반 293)
- **GASP 속도 비율**(세트 블렌딩 정합): 전방계 1.0 / 순측면 Walk 0.9·Run 0.7 / 후방계 Walk 0.75·Run 0.6 (Sprint 8방향 없음)
- **공통 주기**(세트 정합): Walk 30f / Run 19f / Sprint 15f
- 출력 폴더(UE): `Content/Actors/Heroes/00_Shared/Animations/CombatLocomotion/Generated/`

## 2. 패밀리별 목표 수량 `[GASP 확정 — 2026-06-25, 폴더 기반]`

**스코프 기준 = UE `package` 폴더(서브시스템)**, gait 이름 토큰 아님(이름 스코핑은 서브시스템 누수·분절 → 폐기). **Proto1 폴더 = `Walk·Run·Sprint·Idle`**(조남영 확정). Idle 필수 포함.

**스탠스별 생산 타깃** (스탠스 = Neutral 참고 분류로 **별도 생산**):

| 스탠스 | 범위(폴더) | Walk | Run | Sprint | Idle | 합 |
|---|---|---:|---:|---:|---:|---:|
| **Neutral** | full (Walk+Run+Sprint+Idle) | 224 | 221 | 37 | 23 | **505** |
| **Guard** | Walk 폴더(이동)만, 게이트 전환 제외 | 220 | 0 | 0 | 0 | **220** |
| Sheathed / Combat | `[확인 필요]` Proto 후속 | | | | | TBD |
| **생산 타깃 합(Neutral+Guard)** | | 444 | 221 | 37 | 23 | **725** |

(Guard에서 게이트 전환 4행 제외 — Run/Sprint→Walk 전환은 소스 gait Loop를 요구하나 Guard 범위엔 Walk만 있어 생산 불가였음. `[확인 필요]` Guard idle 포함 여부 — "Walk 이동만"이라 현재 미포함.)
per-clip 행 = `2026-06-25-cbt-locomotion-production-matrix.xlsx` / `...-targets.csv`(725행, `stance`·`folder`·`posture` 컬럼). **전 행 의존 레이어 확정 = 우선순위 판단 불가 0.**

| 패밀리(Neutral 어휘) | 의미 | Walk | Run | Sprint | Idle | 합 | 레이어 |
|---|---|---:|---:|---:|---:|---:|---|
| Diamond | 대각 인접 전환 `{From}_{To}` | 32 | 32 | 4 | 0 | 68 | L1 |
| Box | 직교 방향 전환 `{From}_{To}` | 32 | 32 | 0 | 0 | 64 | L1 |
| Hourglass | 교차 전환 `{From}_{To}` | 32 | 32 | 0 | 0 | 64 | L1 |
| Start | 정지→이동 `{Dir}_{Foot}` | 20 | 20 | 6 | 0 | 46 | L1 |
| Stop | 이동→정지 `{Dir}_{Foot}` | 20 | 20 | 6 | 0 | 46 | L1 |
| Turn | 이동 회전 `{L/R}_{각}` | 16 | 16 | 8 | 0 | 40 | L1 |
| Pivot | 이동 중 반전 `{From}_{To}` | 20 | 20 | 0 | 0 | 40 | L1 |
| **Loop** | **직진 순환 루프 `{Dir}`** | **14** | **16** | **5** | 0 | **35** | **L0** |
| Reface | 재정렬 개시(회전형 Start) | 10 | 8 | 4 | 0 | 22 | L1 |
| Prism | 대각 오프셋 전환 | 8 | 8 | 0 | 0 | 16 | L1 |
| Transition | **게이트 전환** W↔R↔S | 4 | 4 | 4 | 0 | 12 | L1x |
| Arc | 곡선 보행(연속 호) | 6 | 6 | 0 | 0 | 12 | L1 |
| IdleBreak | 대기 피젯(variety) | 0 | 0 | 0 | 11 | 11 | L1 |
| Shuffle | 발 lane 시프트 | 6 | 4 | 0 | 0 | 10 | L1 |
| TurnInPlace | 제자리 회전(idle) | 0 | 0 | 0 | 10 | 10 | L1 |
| CircleStrafe | 제자리 원형 strafe | 2 | 2 | 0 | 0 | 4 | L1 |
| Spin | 180 스핀 전환 | 2 | 1 | 0 | 0 | 3 | L1 |
| **IdleLoop** | **대기 정지 루프(베이스 근접)** | 0 | 0 | 0 | 2 | 2 | **L0** |
| **합계(Neutral)** | | **224** | **221** | **37** | **23** | **505** | |

**제외 폴더(Proto1):**

| 폴더 | 행 | 처리 |
|---|---:|---|
| **Slide** | 16 | **★ 향후 필수** — 서브시스템(Into→Loop→Out) 통째 + `MH_M_Relaxed_Slide_*`. Proto1만 제외. |
| Crouch | 213 | 미결정(Walk→Run→Sprint 우선 밖) |
| Jump | 79 | 제외 |
| Traversal | 44 | 제외 |
| AimOffset | 42 | 제외 — 가산 조준 포즈(별도 방법, 멜리 우선 낮음) |
| Poses | 15 | 가산 authoring(비물리) |
| Avoidance | 12 | 미결정 |

⚠️ **dump 불완전:** 현 dump는 100% `MH_M_Neutral`(926행), **Relaxed 0행**. 실제 프로젝트엔 `MH_M_Relaxed_*`(예: Slide Relaxed ~24) 존재 → 완전 재덤프(`dump_gasp_catalog.py`) 시 Slide/Relaxed 등 추가 확정.

**[추정] 대비 교정점:** ① 폴더 기반 Neutral 505(이름 토큰 스코핑의 547/486은 폐기 — Slide 등 분절. §2 폴더 기준이 권위) ② 신규 패밀리 6종(Reface/Prism/Arc/Spin/CircleStrafe/Slide) — 원 [추정] 시트엔 없던 GASP 실존 패밀리 ③ **Transition = 방향 아닌 게이트 전환**(W↔R↔S; cross-gait 의존) ④ PoseHold 15 = f5~10 가산 lean 포즈 = **물리 생성 대상 아님**(authoring) ⑤ Slide 4 = 의존 클래스 미확정(`?`).

## 3. Walk 게이트 enumeration (네이밍 템플릿) `[구조 — 정확 토큰/수량은 GASP 확정]`

우선순위 1번 게이트(Walk)의 생성 규칙. Run/Sprint는 동일 규칙 + 속도 비율(§1), Sprint는 측면/후방 제외.

**Loop** (방향, 발 lane 흡수):
`Cbt_Walk_Loop_{F, B, LL, LR, RL, RR}` + `Cbt_Walk_Loop_F_L_20` + `Cbt_Walk_Loop_F_R_20` → 8

**Box / Diamond / Hourglass** (전환, `{from}_{to}_{foot}`):
패턴 `Cbt_Walk_{Box|Diamond|Hourglass}_{From}_{To}_{Lfoot|Rfoot}`. 정확한 from→to 페어 집합은 GASP dump의 전환 클립 목록으로 확정 (Box=직교 90/180, Diamond=대각 45 인접, Hourglass=교차).

**Start / Stop** (idle↔방향, `{dir}_{foot}`):
`Cbt_Walk_{Start|Stop}_{F,B,LL,LR,RL,RR,FL,FR,BL,BR}_{Lfoot|Rfoot}` → 방향 × 발위상

**Pivot** (180° 반전 페어):
패턴 `Cbt_Walk_Pivot_{From}_{To}_{foot}` (예 `F_B`, `FL_BR`, `LL_RL`). 정반대 페어 집합 GASP 확정.

**Turn-in-Place** (각도 × 발위상):
`Cbt_Walk_Turn_{L,R}_{045,090,135,180}_{Lfoot|Rfoot}`

## 4. 행 확정 절차 `[GASP 확정 — 완료 2026-06-25]`

1. ✅ `gasp_catalog_dump.csv` 확보 — `D:/Github/Proto_NAVI_UE58/NaviLog/gasp_catalog_dump.csv`(926행).
2. ✅ **폴더 스코프**(Walk/Run/Sprint/Idle) → Neutral 505. (gait 이름 스코핑 폐기 — Slide 등 서브시스템 분절.)
3. ✅ 각 GASP 행 → `Cbt_*` 1:1 미러(접두어 교체로 충돌불가). from·to·dir·foot·frames·root_dx/dy/dyaw·mode·의존레이어 채움 → `2026-06-25-cbt-locomotion-production-matrix.xlsx`(+CSV 동반본).
4. ◻ `[생산 상태]`(미생산/생산중/검증/완료) 컬럼 = 생산 진입 시 per-(clip×stance) 추가. `[의존성]`은 CSV `dep_layer`/`dep_consumes`로 1차 기재(아래 §5) — **수확 재사용 엣지(어떤 콘택트를 소비)는 생산 시 GASP 메타로 사실 확정**(추정 금지).

## 5. 의존성 그래프 + 우선순위 (역산) `[설계 — registry 단일 진실원]`

전체 기준은 `cascadeur-solved-solutions-registry.md` "우선순위 = 역산 의존성 그래프 위에서 결정"에 있다. 요지:

**엣지 두 종류:** (b-1) 데이터/수확 — 산출물 소비 / (b-2) 검증/진단 — 공유 입력(베이스 포즈) 검증, 게이트 통과 전 fan-out 금지.

**의존 레이어(CSV `dep_layer`):**
- **L0 = Loop(35)** — 의존성 = 베이스 포즈 + 트래젝토리뿐. 다른 모든 패밀리의 수확원.
- **L1 = 나머지 전부** — Loop 콘택트 포즈를 수확·소비. Start/Reface(→To Loop), Stop(From Loop), Box/Diamond/Hourglass/Pivot/Prism/Spin(From+To Loop), Turn(F Loop 회전), Shuffle(동일방향 Loop), Arc/CircleStrafe(Loop+곡선 트래젝토리).
- **L1x = Transition(12)** — cross-gait: 소스·타깃 **두 게이트의 Loop**가 모두 있어야 함(Walk↔Run↔Sprint).

**우선순위(위상정렬은 제약, 우선순위 아님):**
1. **1순위 = 전방 Walk Loop(`Cbt_Walk_Loop_F`) = 베이스 포즈 검증 게이트.** 한 스탠스 rank-1 소스 전부가 단일 베이스 포즈를 공유하고 그 적절함은 미검증 가정 → 전진 사이클이 도는지가 베이스 포즈 판단 기준. S02 5단계 전체 통과 → 베이스 포즈를 검증된 사실로.
2. **viewport 통과(조남영) 전까지 같은 스탠스의 다른 방향/게이트 양산 금지**(나쁜 씨앗 양산 차단). 실패 시 베이스 포즈 수정→재검증.
3. 통과 후 L0 나머지(8방향 Loop) → L1(전환/Start/Stop/Turn 등) → L1x(게이트 Transition, 두 게이트 Loop 완료 후).
4. **스탠스 = 별도 생산 축**(2026-06-25 확정): 위 의존 그래프를 **스탠스마다 독립 복제**, 각 스탠스가 자기 베이스 포즈에서 자기 전방 Walk Loop 게이트를 1순위로 가짐. ⚠️ **스탠스 간 데이터 의존 엣지 없음** — GASP/Neutral 클립을 변형해 다른 스탠스를 만드는 게 아니다(GASP = 목록·분류 참고만). 범위: Neutral = full 505, Guard = Walk 220(게이트 전환 제외). 카탈로그(xlsx/CSV)는 `stance` 컬럼으로 스탠스별 행을 직접 열거(`Cbt_{Stance}_{suffix}`).
5. **외생 우선순위 축**(역산 산물 아님): 게이트 `Walk→Run→Sprint`, 스탠스 `Proto1=Sheathed+Guard`.

## 관련

- 생산 공정 명세 + 우선순위 기준: `../cascadeur-rnd-records/cascadeur-solved-solutions-registry.md` (S02 + 역산 설계 + 우선순위)
- per-clip 타깃 카탈로그(기록 시트): `2026-06-25-cbt-locomotion-production-matrix.xlsx` (+ `2026-06-25-cbt-locomotion-targets.csv` 동반본). 생성기 `Local/Scripts/analyze_gasp_for_target_sheet.py`
- 원 플랜: `../cascadeur-rnd-records/external/2026-06-12-gasp-combat-locomotion-mass-production.md`
