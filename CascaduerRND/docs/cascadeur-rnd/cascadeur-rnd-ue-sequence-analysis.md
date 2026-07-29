# Cascadeur R&D — UE 시퀀스 노티파이 / ANS / 커브 분석

> **R&D 트랙: 공유 (A·B 공통)**. [트랙 구분](../cascadeur-rnd-tracks.md)

> 이 문서는 GASP 기반 로코모션 애니메이션 시퀀스에 어떤 노티파이(Notify) · 노티파이 스테이트(ANS) · 플로트 커브(Float Curve)가 붙어 있는지 전수 조사한 결과다.
> Cascadeur 자동화 R&D로 전투 로코모션 시퀀스를 제작한 뒤, 그 결과물에 **같은 종류의 노티파이/ANS/커브를 적절히 배치**하기 위한 사전 레퍼런스로 작성했다.
> 배경/방향은 [Cascadeur R&D 개요](../cascadeur-rnd-records/cascadeur-rnd-overview.md), 활성 방향은 [Cascadeur R&D Plan](./cascadeur-rnd-plan.md) 참조.

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-06-02 | 김재우 / Claude | 최초 작성 — Locomotion 폴더 1373개 시퀀스 노티파이/ANS 전수 집계 + 종류별 의미 정리 + 전투 로코모션 배치 가이드 |
| 2026-06-02 | 김재우 / Claude | 플로트 커브 전수 집계 추가 — 핵심 로코모션 커브(접지/속도/워핑/위상) + 스티어링/IK/워핑 세부 게이트 종류 정리 + 전투 로코모션 커브 배치 가이드 (§5) |
| 2026-06-02 | 김재우 / Claude | 중요도 메모 추가 — 모션매칭 ANS(§3.1, 동작 가부) · 핵심 커브(§5.1, 자연스러움)가 최우선 / 발소리(§3.2)는 사운드 전용으로 후순위 |
| 2026-06-02 | 김재우 / Claude | §6 신설 — 전투자세 자유이동 걷기 제작 리스트(최소/권장/풀세트) + 왜 89개가 아니라 약 30개로 시작하는지 근거(어색함 원인 순위 / 곱셈 문제 / 단계 전략). 스트레이프·8방향 루프는 후속 |
| 2026-06-02 | 김재우 / Claude | §7 신설 — 모션매칭 추저/PSD staging 구성. 라이브 추저 구조(Master→Guard/Combat_v2/Dense) / 가드 홀드→별도 스탠스 결정 / MMD/Cascadeur 폴더 정리 / Combat Idles 7행 PSD 복사·재연결 파일럿 완료 / 각 PSD 현재 애니 목록. Codex 공유용 |
| 2026-06-02 | 김재우 / Claude | §7 대기(Idle) 슬롯 정정 — `PSD_Cascadeur_Combat_Idle`(PSS_Navi_Combat_Default, 비-GASP) 폐기 → `PSD_Dense_Stand_Idles` 복사본(PSS_Idle)으로 전환. GASP 카테고리별 스키마(대기=PSS_Idle) 원칙 정합 |

---

## 1. 조사 목적

Proto_NAVI는 GASP 모션매칭 예제의 MetaHuman 로코모션 리소스를 비전투 기본 로코모션으로 사용 중이다. Cascadeur R&D의 목표는 이 위에 **전투자세(발도)·가드 유지 상태의 로코모션 세트**를 확장 제작하는 것이다.

새로 만들 전투 로코모션 시퀀스는 단순히 포즈만 맞아서는 모션매칭에서 제대로 동작하지 않는다. 기존 GASP 로코모션이 **모션매칭 검색 제어 / 발소리 / 발 동기화**를 노티파이·ANS로 어떻게 깔아 두었는지 그대로 미러링해야 한다. 그래서 제작 착수 전에 기존 시퀀스의 노티파이·ANS 종류를 먼저 파악했다.

## 2. 조사 범위와 방법

- **대상 폴더**: `Content/Actors/Heroes/00_Shared/Animations/Locomotion/` (하위 전체 재귀)
- **대상 자산**: 애니메이션 시퀀스 1,373개 — 그중 **1,217개에 노티파이가 존재**
- **방법**: 에디터 Python으로 전수 순회. 시퀀스의 노티파이는 이 빌드에서 일반 프로퍼티 접근(`get_editor_property("notifies")`)이 막혀 있어, **`unreal.AnimationLibrary.get_animation_notify_events()`** 로 이벤트 배열을 받은 뒤 각 이벤트의 즉발 노티파이(`notify`) / 노티파이 스테이트(`notify_state_class`)를 실제 클래스명(`get_class().get_name()`)으로 식별해 집계했다.

> 참고: 이벤트에서 ANS는 이름과 달리 `notify_state_class` 필드에 인스턴스로 들어 있고, 즉발 노티파이는 `notify` 필드에 들어 있다. 단순 이름만 있는 스켈레톤 노티파이는 둘 다 비어 있고 `notify_name`만 존재한다.

### 2.1 하위 폴더별 시퀀스 수

| 하위 폴더 | 시퀀스 수 |
|-----------|-----------|
| Walk | 348 |
| Run | 346 |
| Crouch | 215 |
| Jump | 142 |
| Traversal | 78 |
| Sprint | 58 |
| Idle | 44 |
| AimOffset | 42 |
| Slide | 40 |
| Poses | 34 |
| Interactions | 14 |
| Avoidance | 12 |
| **합계** | **1,373** |

## 3. 노티파이 / ANS 종류

크게 세 부류로 나뉜다. **전투 로코모션 제작 시 직접 배치 대상은 3.1(모션매칭 제어)과 3.2(발소리)** 다.

### 3.1 모션매칭 검색 제어 ANS — 최우선 배치 대상

모션매칭이 "어느 구간을 후보로 삼고, 언제 전환을 막고, 비용을 어떻게 매길지"를 제어하는 노티파이 스테이트. 전투 로코모션을 모션매칭 데이터베이스에 제대로 편입시키려면 이 그룹이 핵심이다.

> **중요도 — "동작이 되냐 안 되냐"를 좌우.** 이 ANS가 빠지면 새로 만든 전투 로코모션이 모션매칭에서 **아예 안 뽑히거나, 엉뚱한 타이밍에 튀어나오거나, 전환 도중 끊긴다.** 발소리(§3.2)는 동작에 영향이 없지만 이 그룹은 기능 자체를 좌우하므로 **최우선**으로 배치한다.

| 의미 | 클래스 ID | 개수 | 역할 |
|------|-----------|------|------|
| 검색 후보 포함 | `AnimNotifyState_PoseSearchBranchIn` | 640 | 이 구간을 모션매칭이 뽑을 수 있는 후보로 등록. 루프/아이들의 진입 지점 |
| 검색 후보 제외 | `AnimNotifyState_PoseSearchExcludeFromDatabase` | 679 | 이 구간은 후보에서 제외. 전환/착지처럼 갑자기 뽑히면 안 되는 구간 |
| 전환 차단 윈도우 | `AnimNotifyState_PoseSearchBlockTransition` | 374 | 이 구간 동안 다른 애니로 전환 금지. 전환 모션 중간이 끊기지 않게 |
| 유지 포즈 비용 보정 | `AnimNotifyState_PoseSearchOverrideContinuingPoseCostBias` | 63 | 현재 재생 중인 포즈를 계속 유지할지/바꿀지의 비용을 보정 |
| 검색 비용 수정 | `AnimNotifyState_PoseSearchModifyCost` | 22 | 특정 구간의 매칭 비용 가중치 조정 |
| 조기 전환 허용 | `BP_NotifyState_EarlyTransition` | 23 | 평소보다 일찍 전환을 허용하는 윈도우 (Run/Slide 박스 전환류) |

### 3.2 발소리 / 접지 사운드 (Foley) — 즉발 노티파이

발/손이 바닥에 닿는 타이밍에 표면 재질에 맞는 사운드를 울리는 즉발 노티파이. 좌/우(`_L`/`_R`)로 분리되어 있다.

> **중요도 — 낮음 (사운드 전용).** 이 노티파이는 게임 동작에 영향이 없고 표면 사운드만 담당한다. 전투 로코모션 제작 시 §3.1(모션매칭 ANS)·§5(커브)를 먼저 정착시킨 뒤, 발 접지 타이밍에 맞춰 **나중에 얹어도 되는** 부가 작업이다.

| 의미 | 클래스 ID | 개수 | 주 사용처 |
|------|-----------|------|-----------|
| 걷기 발접지 (좌) | `BP_AnimNotify_FoleyEvent_Walk_L_C` | 2,876 | 거의 전 카테고리 |
| 걷기 발접지 (우) | `BP_AnimNotify_FoleyEvent_Walk_R_C` | 2,558 | 거의 전 카테고리 |
| 달리기 발접지 (좌) | `BP_AnimNotify_FoleyEvent_Run_L_C` | 2,180 | Run/Sprint/Jump/Traversal |
| 달리기 발접지 (우) | `BP_AnimNotify_FoleyEvent_Run_R_C` | 2,119 | Run/Sprint/Jump/Traversal |
| 발 끄는 소리 (좌) | `BP_AnimNotify_FoleyEvent_Scuff_L_C` | 97 | 방향전환/피벗 |
| 발 끄는 소리 (우) | `BP_AnimNotify_FoleyEvent_Scuff_R_C` | 13 | 방향전환/피벗 |
| 손짚기 (좌) | `BP_AnimNotify_FoleyEvent_Handplant_L_C` | 40 | Traversal (허들/맨틀/볼트) |
| 손짚기 (우) | `BP_AnimNotify_FoleyEvent_Handplant_R_C` | 24 | Traversal/Slide |
| 착지 | `BP_AnimNotify_FoleyEvent_Land_C` | 39 | Jump |
| 도약 | `BP_AnimNotify_FoleyEvent_Jump_C` | 25 | Jump/Traversal |
| 구르기 (이름만) | `FoleyEvent: Tumble` | 1 | Jump 착지 롤 |
| 착지 (이름만) | `FoleyEvent: Land` | 1 | Jump 착지 롤 |

> 마지막 두 개는 노티파이 오브젝트 없이 이름만 있는 스켈레톤 노티파이다(ABP에서 이름으로 받아 처리하는 형태).

### 3.3 발 동기화 마커 (Sync Marker)

루프끼리 블렌딩할 때 좌/우 발 위상을 맞춰 발 미끄러짐(foot sliding)을 막는 마커. 총 13개로 적은데, GASP는 주로 모션매칭 궤적으로 정합을 맞추므로 마커는 일부 루프에만 들어가 있다.

| 마커 | 개수 |
|------|------|
| `L` (왼발) | 7 |
| `R` (오른발) | 6 |

## 4. 전투 로코모션 제작 시 배치 가이드

Cascadeur R&D 결과물(전투자세·가드 로코모션)이 나오면 위 3.1·3.2를 다음 기준으로 미러링한다.

### 4.1 루프 계열 — 전투 아이들 / 걷기 / 달리기 / 스트레이프

- **검색 후보 포함**(`PoseSearchBranchIn`)을 루프 구간에 배치 — 모션매칭이 이 전투 로코모션을 뽑을 수 있게.
- **발 접지마다 발소리**(`FoleyEvent_Walk_L/R` 또는 `Run_L/R`)를 좌/우 타이밍에.
- 필요 시 **발 동기화 마커**(`L`/`R`)를 발 접지 프레임에.

### 4.2 전환 계열 — 시작(Start) / 정지(Stop) / 피벗(Pivot) / 전환

- **검색 후보 제외**(`PoseSearchExcludeFromDatabase`)로 전환 구간이 직접 뽑히지 않게.
- **전환 차단 윈도우**(`PoseSearchBlockTransition`)로 전환 도중 끊김 방지.
- 빠른 응답이 필요하면 **조기 전환 허용**(`BP_NotifyState_EarlyTransition`) 윈도우 추가.
- 피벗/방향전환에는 **발 끄는 소리**(`Scuff_L/R`), 일반 접지에는 걷기/달리기 발소리.

### 4.3 비용 보정 (선택)

전환이 너무 자주/드물게 일어나면 **유지 포즈 비용 보정**(`PoseSearchOverrideContinuingPoseCostBias`)·**검색 비용 수정**(`PoseSearchModifyCost`)으로 미세 튜닝. 기본 제작 단계에서는 4.1·4.2 먼저 정착시키고, 매칭 품질 이슈가 보일 때 도입.

## 5. 플로트 커브 종류

시퀀스에 붙은 플로트 커브는 노티파이와 별개로 모션매칭·워핑·IK·풋싱크가 런타임에 참조하는 **연속/플래그 데이터 트랙**이다. 1,373개 중 **1,260개에 커브가 존재**한다. 커브 이름은 `unreal.AnimationLibrary.get_animation_curve_names(seq, RCT_FLOAT)` 로 전수 집계했다.

> 커브 키 값(타임라인 단위)은 이 빌드의 Python에서 직접 읽기가 막혀 있어, 아래 값 성격은 **에디터 커브 에디터에서 본 그래프 형태 + GASP 표준 의미** 기준이다. 정확한 키 값은 제작 시 원본 시퀀스를 직접 열어 확인한다.

### 5.1 핵심 로코모션 커브 — 전투 로코모션 필수

거의 모든 로코모션 시퀀스에 깔리는 핵심 4~5종. 전투 로코모션 제작 시 반드시 동일하게 작성해야 한다.

> **중요도 — "동작이 자연스러우냐"를 좌우.** 이 커브가 빠지거나 틀리면 동작은 나오더라도 **발이 미끄러지고(풋슬라이드), 속도에 안 맞고, 방향 워핑이 깨진다.** 모션매칭 ANS(§3.1)와 함께 **최우선**으로 원본 GASP 로코모션과 동일하게 미러링한다.

| 의미 | 커브명 | 개수 | 값 성격 (커브 에디터 관찰 + GASP 표준) |
|------|--------|------|------|
| 왼발 접지 | `contact_l` | 1,193 | 0↔1 박스형 플래그 — 발이 바닥에 닿음=1 / 들림=0. 오른발과 위상 교대. 풋락 IK·풋싱크·발소리 정합에 사용 |
| 오른발 접지 | `contact_r` | 1,193 | 0↔1 박스형 플래그 — `contact_l` 와 교대 |
| 이동 속도 메타 | `movedata_speed` | 1,031 | 연속값(이동 속도, cm/s 추정). 사이클 내 완만히 변동. 모션매칭·속도 워핑이 "이 클립의 의도 속도"를 아는 기준 |
| 워핑 활성 게이트 | `enable_warping` | 932 | 1↔0 게이트 — 대부분 1(워핑 허용), 특정 구간만 0으로 떨어져 일시 비활성. 스트라이드/방향 워핑 전체 on/off |
| 로코모션 위상 | `phase` | 608 | 0~1 위상값 — 보행 사이클 내 현재 위치. 루프 블렌딩/풋싱크 정합 |

### 5.2 스티어링 / 회전 제어

방향 전환·제자리 회전의 회전 보간을 제어.

| 의미 | 커브명 | 개수 |
|------|--------|------|
| 스티어링 목표 시간 | `steeringtargettime` | 176 |
| 제자리 회전 스티어링 on/off | `enable_turninplacesteering` | 34 |
| 스티어링 활성 플래그 | `enable_steering` | 1 |
| 피벗 플래그 | `pivoting` | 1 |

### 5.3 워핑 세부 게이트

`enable_warping`(전체 게이트) 아래에서 워핑 종류별로 켜고 끄는 세부 플래그.

| 의미 | 커브명 | 개수 |
|------|--------|------|
| 스트레이프 워핑 on/off | `enable_strafewarping` | 22 |
| 동적 재생속도 상한 | `maxdynamicplayrate` | 17 |
| 방향 워핑 비활성 | `disable_orientationwarping` | 4 |
| 보조 워핑 게이트 | `enable_warping_2` | 2 |
| 방향 워핑 활성 | `enable_orientationwarping` | 1 |

### 5.4 발 / 골반 IK 제어 (주로 점프·트래버설)

발이 바닥과 떨어지는 공중·트래버설 구간에서 IK 보정을 끄는 플래그. 일반 전투 루프에는 불필요.

| 의미 | 커브명 | 개수 |
|------|--------|------|
| 왼발 IK 비활성 | `disableleftfootik` | 86 |
| 오른발 IK 비활성 | `disablerightfootik` | 86 |
| 골반 보정 비활성 | `disablepelvisadjustment` | 86 |

### 5.5 추가 모션 / 에임오프셋 제어

| 의미 | 커브명 | 개수 |
|------|--------|------|
| 추가 기울임(lean) 비활성 | `disable_additiveleans` | 16 |
| 에임오프셋 비활성 (아이들 브레이크) | `disable_ao` | 8 |

### 5.6 트래버설 전용 / 기타 (전투 로코모션 비대상)

| 의미 | 커브명 | 개수 |
|------|--------|------|
| 손 리타겟 소스 블렌드 (좌/우) | `retarget_hand_l_blendtosource` / `retarget_hand_r_blendtosource` | 49 / 50 |
| 난간까지 거리 | `distance_from_ledge` | 35 |
| 발 속도 (좌/우) | `footspeed_l` / `footspeed_r` | 2 / 2 |
| 루트 Y 이동 보정 | `root_translation_y` | 1 |
| 스프린트 가중치 | `sprintweight` | 1 |

### 5.7 전투 로코모션 커브 배치 가이드

- **루프 계열**(전투 아이들/걷기/달리기/스트레이프): `contact_l`·`contact_r`(발 접지 타이밍) + `movedata_speed`(해당 클립 속도) + `enable_warping`(1 유지) + `phase`(사이클 위상). 이 4종이 기본 세트.
- **회전/제자리돌기**: `steeringtargettime` + `enable_turninplacesteering`.
- **시작/정지/피벗**: `enable_warping` 게이트를 구간별로 조정, 필요 시 `enable_strafewarping`·방향 워핑 플래그 추가.
- **발 IK 비활성 계열**(`disable*footik` / `disablepelvisadjustment`)은 공중/트래버설 전용 — 발이 항상 바닥에 닿는 전투 루프에는 넣지 않는다.

## 6. 전투자세 자유이동 걷기 제작 리스트 + 단계 제작 근거

케스케이더 자동화로 만들 **전투자세(발도 상태) 자유이동 걷기** 세트의 제작 리스트와, 왜 풀세트(약 89개)가 아니라 약 30개(권장)부터 시작하는지의 근거를 정리한다.

### 6.1 범위 — 자유이동 vs 스트레이프 경계

- **자유이동 걷기** = 진행 방향을 보고 걷기. 출발·정지·회전·피벗이 여기 포함. **지금 제작 대상.**
- **스트레이프**(타겟 보고 옆걸음)는 포즈 미확보 상태라 **별도 후속.**
- **8방향 루프**(뒤/옆/대각 걷기 루프)는 사실상 스트레이프에서 쓰는 것이므로 자유이동에서는 제외한다. 자유이동은 **전진 루프 + 회전/피벗**으로 방향을 만든다.
- **좌/우발 짝(Lfoot/Rfoot)**: 출발·정지·회전·피벗은 좌발 선행 / 우발 선행 두 벌이 필요하다. 모션매칭이 현재 발 위상에 맞춰 골라 발 꼬임을 막기 위함이다.

### 6.2 제작 리스트

| 분류 | 내용 | Proto 최소 | 권장 | 풀세트(GASP 동급) |
|------|------|:---:|:---:|:---:|
| 루프 | 전진 걷기 루프 (+완만한 좌/우 커브 ±20°) | 전진 1 | 3 | 3 |
| 출발 (Idle→걷기) | 정지에서 방향 잡고 첫 발 | F·B·L·R 단발 4 | F·B·L·R × 좌/우발 8 | 8방향 × 2발 20 |
| 정지 (걷기→Idle) | 멈춰서기 | 전진 좌/우발 2 | F·L·R × 좌/우발 6 | 8방향 × 2발 20 |
| 회전 (걸으며 돌기) | 걷는 중 좌/우 선회 | L/R 90·180 단발 4 | L/R × 90·180 × 좌/우발 8 | L/R × 45·90·135·180 × 2발 16 |
| 급반전 피벗 | 진행 중 반대로 꺾기 | 앞↔뒤 2 | 앞↔뒤·좌↔우 × 좌/우발 6 | 10방향 × 2발 20 |
| 제자리 몸틀기 출발 (Reface) | 서서 뒤/옆 향해 틀며 출발 | — | L/R 180 = 2 | 90·180 = 10 |
| **합계** | | **약 15** | **약 30** | **약 89** |

> 각 클립에는 §3.1(모션매칭 검색 제어 ANS)·§5.1(핵심 커브: 접지/속도/위상)·§3.2(발소리)를 §4·§5.7 배치 가이드대로 깔아야 데이터베이스에 정상 색인된다.

### 6.3 왜 89개가 아니라 약 30개로 시작하는가

**(1) 어색함의 원인은 89개 전체가 아니라 정해진 주범들이다.**

| 어색함 원인 | 영향 | 약 30개 세트 포함 여부 |
|------|:---:|------|
| 좌/우발 짝 누락 → 발 위상 안 맞는 출발/정지/회전 선택 → 발 꼬임·끊김 | **가장 큼** | **포함** (핵심부 좌/우발 2벌) |
| 회전 각도 부족(45/135 없음) → 중간 각도 선회가 스냅돼 둔탁 | 중간 | 90·180만 (45/135는 후속) |
| 출발/정지 대각 방향 부족 → 그 방향 워핑으로 억지 변형 | 중간 | 4방향만 (대각은 후속) |
| Reface(제자리 몸틀기) 부재 | 가장 작음 | 제외 (사족) |

즉 약 30개 권장 세트는 **가장 큰 어색함 주범(좌/우발 짝)은 유지**하고, 영향이 작은 각도·대각·Reface만 줄인 구성이다. "적은 수로 최대 자연스러움"을 노린 절충선이다.

**(2) 곱셈 문제 — 걷기는 하나일 뿐이다.**

이 세트는 곱해진다: 전투 자유이동(걷기 + **뛰기 + 스프린트**) + **가드** 자유이동(걷기) + 나중에 **스트레이프**(전투/가드 × 걷기/뛰기/스프린트). 걷기를 89로 잡으면 전투 자유이동만 200~250개, 가드·스트레이프까지 더하면 수백 개가 된다. 케스케이더 자동화가 있어도 클립마다 검수가 들어가므로 89을 맹목 반복하면 감당이 어렵다.

**(3) 단계 전략.**

1. 전투 **걷기**를 권장(약 30개)으로 한 벌 제작
2. 모션매칭에 물려 **느낌 검증** (좌/우발·회전·피벗이 자연스러운지)
3. 검증된 구성을 케스케이더 자동화로 **뛰기/스프린트/가드에 복제**
4. 검증 중 특정 구간이 어색하면 그 분류만 풀세트(45/135 각도·대각 방향·Reface) 방향으로 **선택적 보강**

> 결론: 약 30개 = "어색함 안 나는 최소 구성"을 먼저 확정하는 단계. 89은 이후 검증 결과에 따라 분류별로 채워 올린다. 처음부터 89 × (걷기·뛰기·스프린트 × 전투·가드) 를 만들지 않는다.

## 7. 모션매칭 추저/PSD staging 구성 (Cascadeur)

케스케이더 자동화로 만든 전투 로코모션을 모션매칭에 붙이기 위한 추저(Chooser)·데이터베이스(PSD) staging 작업 기록. **Codex 공유용** — 이 절만 봐도 현재 구조와 진행 상태를 알 수 있게 정리한다.

### 7.1 라이브 추저 구조 (현행)

```
ABP_Hero_Base → CHT_Hero_Master:
  행0  Is Defending == 참   → CHT_Hero_Guard       (가드 로코모션)
  행1  Is Combat Mode == 참 → CHT_Hero_Combat_v2   (전투 로코모션)
  행2  Is Combat Mode == 거짓 → CHT_Hero_PoseSearchDatabases_Dense (비전투)
```

- 추저는 **위에서부터 첫 매칭**. 마스터 0번 행이 `Is Defending` 이라, **가드 중이면 `Is Combat Mode`도 참이지만 0번 행에서 먼저 Guard 추저로 빠진다** → 가드는 별도 추저(`CHT_Hero_Guard`)가 전담.
- MMD 폴더에 기획자 실험 잔재 추저가 다수 존재(`CHT_Hero_Combat`, `_Master_v2`, `_NaviCombat`, `_Guard_Legacy` 등). 라이브에서 실제 선택되는 건 **Master / Combat_v2 / Guard / Dense** 4개뿐.

### 7.2 목표

신규 staging 추저 **`CHT_Hero_Cascadeur_Combat`** / **`CHT_Hero_Cascadeur_Guard`** 로 라이브의 `Combat_v2` / `Guard` 를 **나중에 교체**한다. 마스터 라우팅(가드→Guard, 전투→Combat)은 그대로 유지.

### 7.3 가드 처리 결정 (홀드 → 별도 스탠스)

가드는 **홀드 방어**(누르는 동안만)다. 그래서 가드를 전투 추저 안의 플래그가 아니라 **별도 추저(`Cascadeur_Guard`)** 로 분리한다(라이브 마스터 구조와 동일). 마스터가 가드를 먼저 Guard 로 빼주므로 **`Cascadeur_Combat`은 "방어 중 아닐 때만" 진입** → 그 안의 `Is Defending=참` 가드 행(PSD_Guard_*)은 죽은 행이라 **제거 완료**.

### 7.4 폴더 정리

기획자 실험 잔재와 섞이지 않게 케스케이더 전용 폴더로 모음:
- `MMD/Cascadeur/` — 추저 (`CHT_Hero_Cascadeur_Combat` / `_Guard` 이동 완료)
- `MMD/Cascadeur/PSD/` — staging PSD 복사본

### 7.5 PSD 준비 방식

- **기존 PSD를 복사**해서 `PSD_Cascadeur_Combat_*` 새 이름으로 생성. 복사라 **스키마·샘플링·추저 선택 룰은 GASP 기본 그대로 유지**되고, 이후 **각 PSD 안의 애니메이션만** 케스케이더 결과물로 교체한다.
- 라이브와 공유되는 `PSD_Combat_*` / `PSD_Dense_*` 원본은 **건드리지 않는다**(마스터 교체 순간까지 라이브 안전).
- **추저 행 편집은 Python 자동화 불가**(`ResultsStructs`/`NestedObjects` 미노출) → 추저 에디터에서 **수동**. PSD 생성·복사·애니 교체는 자동 가능.

### 7.6 진행 상태 — Combat Idles 파일럿 (완료)

`Cascadeur_Combat`의 **"Combat Idles" 하위 추저** 7행을 새 복사본으로 교체 완료. (나머지 Combat Walks/Runs/Sprint/InAir/Crouch 및 Cascadeur_Guard 는 미진행.)

| 추저 행 (조건) | 새 PSD (복사본) | 복사 원본 |
|------|------|------|
| 제자리 회전 (ShouldTurnInPlace) | PSD_Cascadeur_Combat_Dense_Stand_TurnInPlace | PSD_Dense_Stand_TurnInPlace |
| 스프린트 정지 (속도≥550) | PSD_Cascadeur_Combat_Dense_Stand_Sprint_Stops | PSD_Dense_Stand_Sprint_Stops |
| 달리기 정지 (속도≥100) | PSD_Cascadeur_Combat_Dense_Stand_Run_Stops | PSD_Dense_Stand_Run_Stops |
| 걷기 정지 (저속) | PSD_Cascadeur_Combat_Dense_Stand_Walk_Stops | PSD_Dense_Stand_Walk_Stops |
| 가벼운 착지 (JustLanded_Light) | PSD_Cascadeur_Combat_Dense_Stand_Idle_Lands_Light | PSD_Dense_Stand_Idle_Lands_Light |
| 무거운 착지 (JustLanded_Heavy) | PSD_Cascadeur_Combat_Dense_Stand_Idle_Lands_Heavy | PSD_Dense_Stand_Idle_Lands_Heavy |
| 대기 (속도≤20) | PSD_Cascadeur_Combat_Dense_Stand_Idles ※ | PSD_Dense_Stand_Idles |

> **※ 대기(Idle) 슬롯 정정 (2026-06-02)** — 처음엔 `PSD_Combat_Idle` 복사본(`PSD_Cascadeur_Combat_Idle`)을 썼으나 폐기한다. 이유: 그 PSD는 스키마가 **`PSS_Navi_Combat_Default`(비-GASP 커스텀)** 라 "GASP 기본 룰 따라간다"는 원칙과 다른 카테고리다. GASP는 대기를 **`PSS_Idle`** 전용 스키마로 둔다(`PSD_Dense_Stand_Idles`). 따라서 대기도 **`PSD_Dense_Stand_Idles` 복사본**(`PSD_Cascadeur_Combat_Dense_Stand_Idles`, PSS_Idle)을 쓰고, 거기에 전투 Idle 애니를 넣는다. `PSD_Cascadeur_Combat_Idle`은 삭제. (복사본 생성 + 대기 행 재연결은 진행 예정.)

### 7.7 각 PSD 가 현재 쓰는 애니메이션 시퀀스 (교체 전 = 복사 원본 그대로)

> 아래는 **교체 전 현재 상태**(복사 원본의 스톡 애니). 케스케이더 전투 애니가 나오면 각 PSD 안에서 이걸 교체한다.

**PSD_Cascadeur_Combat_Dense_Stand_TurnInPlace** (8) — 제자리 회전:
`MH_M_Neutral_Stand_Turn_{045/090/135/180}_{L/R}`

**PSD_Cascadeur_Combat_Dense_Stand_Sprint_Stops** (6):
`MH_M_Neutral_Sprint_Stop_{F/FL/FR}_{Lfoot/Rfoot}`

**PSD_Cascadeur_Combat_Dense_Stand_Run_Stops** (20):
`MH_M_Neutral_Run_Stop_{F/FL/FR/B/BL/BR/LL/LR/RL/RR}_{Lfoot/Rfoot}`

**PSD_Cascadeur_Combat_Dense_Stand_Walk_Stops** (26):
`MH_M_Neutral_Walk_Stop_{F/FL/FR/B/BL/BR/LL/LR/RL/RR}_{Lfoot/Rfoot}` (20) + `MH_M_Neutral_Stand_Turn_{090/135/180}_{L/R}` (6)

**PSD_Cascadeur_Combat_Dense_Stand_Idle_Lands_Light** (8):
`MH_M_Neutral_Jump_{B/F/LL/RL}_Land_Stand_Light_{Lfoot/Rfoot}`

**PSD_Cascadeur_Combat_Dense_Stand_Idle_Lands_Heavy** (8):
`MH_M_Neutral_Jump_{B/F/LL/RL}_Land_Stand_Heavy_{Lfoot/Rfoot}`

**PSD_Cascadeur_Combat_Dense_Stand_Idles** (대기 — Dense_Stand_Idles 복사, PSS_Idle) [생성 예정]:
`MH_M_Neutral_Stand_Idle_Loop` + `MH_M_Neutral_Transition_Crouch_to_Stand` → 전투 Idle 애니로 교체 (Idle 루프만 넣고 크라우치 전환은 빼도 됨)

> ~~PSD_Cascadeur_Combat_Idle (GhostSamurai_APose_Idle)~~ — **폐기** (비-GASP 스키마). 위 ※ 참조.

> 메모: 착지(Idle_Lands)는 점프 영역이라 전투 걷기 범위 밖 — 당장은 스톡 유지 가능. 대기(Idle)는 GASP `PSS_Idle` 스키마의 `Dense_Stand_Idles` 복사본을 쓰며, 전투 Idle 애니 교체 우선순위 높음.

## 8. 비고 / 후속

- 본 집계는 클래스 종류·개수·대표 자산 수준이다. **특정 시퀀스가 정확히 어느 프레임에 무엇을 갖는지**(타임라인 단위)는 제작 시 해당 원본 시퀀스를 에디터에서 직접 열어 대조하는 것이 정확하다.
- AimOffset / Poses 카테고리는 에임 오프셋·additive 포즈 자산이라 위 로코모션 노티파이와는 성격이 다르다(전투 로코모션 배치 대상 아님).
- Traversal / Interactions의 손짚기·착지·구르기 계열 발소리는 트래버설/상호작용 전용이며 일반 전투 루프에는 해당 없음.
- 조사 시점: 2026-06-02. 이후 GASP 리소스가 갱신되면 재집계 필요.
