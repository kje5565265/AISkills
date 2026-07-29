# Cascadeur 로코모션 대량생산 가설 레지스트리 + 검증 방안 (조남영 트랙)

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../../cascadeur-rnd-tracks.md)

> Record type: hypothesis registry and falsifiable verification plan.
>
> **트랙 소속: 조남영 트랙(B) — AutoPhysics + AI Inbetweening 물리 생성 / 로코모션 대량생산.**
> 이 문서와 이 문서가 작성된 세션의 작업은 전부 조남영 트랙(B) R&D다.
> 김재우 트랙(A, PoseDatabase 색인 — `docs/cascadeur-rnd/` 및 `docs/cascadeur-rnd-records/`의 활성 문서, `cascadeur-rnd-overview.md`의 Active/Deferred/Legacy 거버넌스)의 **활성 제작 규칙으로 적용하지 않는다.**
> A 트랙 문서(harvest-plan, success-notes, mistake-guard 등)는 **근거 인용으로만** 사용하며, 두 트랙을 하나의 제작 규칙으로 섞지 않는다. 충돌 위험이 있으므로 트랙 경계를 유지한다.
> B 트랙 본체: [./2026-06-12-gasp-combat-locomotion-mass-production.md](./2026-06-12-gasp-combat-locomotion-mass-production.md), [./2026-06-10-cascadeur-autophysics-ai-locomotion-pipeline.md](./2026-06-10-cascadeur-autophysics-ai-locomotion-pipeline.md)
>
> 목적: 조남영 트랙 대량생산 계획에 깔린 가설을 명시적으로 정식화하고, 각 가설을 최소 비용으로 반증 가능하게 검증하는 순서와 기준을 정한다.

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-06-24 | 사용자 / Claude | 신설. 13개 가설 + 검증 방안 V0~V4 + Phase 재배치 권고 + Codex 비판적 검토 의뢰 (당시 위치: `docs/cascadeur-rnd/`) |
| 2026-06-24 | 사용자 / Claude | v2. Codex 검토 반영 + 검증 철학 교정(Cascadeur 뷰포트 = 90% 1차 오라클, UE/PIE = 지연된 10% 통합). H6 분리, H11 약화, H13 재정의, H14~H17 신설, V-plan 재설계 |
| 2026-06-24 | 사용자 / Claude | v3. **조남영 트랙(B)으로 명시 + `docs/cascadeur-rnd-records/external/`로 이관** (김재우 트랙 A와 충돌 방지) |

## 0. 배경

조남영 트랙 대량생산 플랜([./2026-06-12-gasp-combat-locomotion-mass-production.md](./2026-06-12-gasp-combat-locomotion-mass-production.md))과 기반 파이프라인([./2026-06-10-cascadeur-autophysics-ai-locomotion-pipeline.md](./2026-06-10-cascadeur-autophysics-ai-locomotion-pipeline.md))은 정교한 의존성 하이어라키를 갖지만 두 가지가 미해결이다.

1. **검증 오라클 문제**: 자동 게이트가 "보행으로 읽히는가"(육안 품질)를 신뢰성 있게 예측하지 못한다(strafe v8, arc guide v3에서 수치 통과/육안 실패).
2. **우선순위 구분 결함**: Phase 그룹화가 플랜 자신의 의존성 랭크와 충돌한다(Phase 2가 랭크 2 Loop와 랭크 4 전환을 묶고, 랭크 3 Start/Stop을 뒤로 둠).

> 트랙 내부 출처 주의: 위 두 문서의 실증 상당수는 외부 머신(`D:\CascadeurTest\Production`)에서 수행됐고, 각 문서가 *"현재 AnimAutomation 세션의 직접 성공/실패가 아니다"*라고 명시한다(각 문서 §External record). 따라서 그 실증은 이 저장소 기준 `검증`이 아니라 `[외부]`(조남영 트랙 외부 머신 실증, 이 저장소 미검증)로 취급한다.

## 0.5 검증 철학 (2026-06-24 사용자 교정 — 이 문서의 최상위 원칙)

이 절은 V-plan 전체를 지배한다. 충돌 시 이 절이 우선한다.

1. **Cascadeur 뷰포트 육안이 1차 오라클이다.** 로코모션 품질의 ~90%(발 접지/미끄러짐/침투, 포즈 실루엣, 무게 이동, 좌우 교대, loop seam, 무기·상체 흐름)는 Cascadeur 화면만으로 판정 가능하다. 가장 싸고 즉시적이며 이미 모든 실험의 마지막 단계로 들어가 있다.
2. **자동 게이트는 육안 "대체"가 아니라 뷰포트 전 "사전 필터"다.** 역할 = 명백한 실패를 싸게 걸러 사람이 뷰포트로 볼 후보 수를 줄이는 것. 따라서 게이트는 UE 거동이 아니라 **Cascadeur 뷰포트 라벨에 캘리브레이션**한다. 실패 누락(false negative)을 최소화하는 high-recall 트리아지가 목표지, 완벽한 단독 판정기가 아니다.
3. **UE/PIE는 검증 스파인이 아니다.** 잔여 ~10%(Motion Matching 선택·블렌딩, retarget, 런타임 root motion)만 담당하는 **최종 통합 검증**이며, 클립 풀이 쌓인 뒤 **패밀리 단위로 1회** 수행한다.
4. **안티패턴: 데이터를 매 이터레이션마다 UE로 빨리 올려 검증하려는 것.** 근거 — (a) MM 거동은 클립 **풀에서 emergent**라 단일 조기 클립을 PIE에 올려도 얻는 정보가 거의 없다. (b) UE import / root bake 경로는 이미 기계적으로 검증됨([../cascadeur-rnd-success-notes.md](../cascadeur-rnd-success-notes.md) §UE import 검증 기준, `cascadeur-generation-mistake-guard.md` §1 Arc_F_Wide_L v7→UE 성공). 따라서 UE 조기 투입은 비용 대비 정보가 적다.

> v1 대비 변경: v1과 Codex 검토의 "PIE 1세트를 앞으로 당겨라(V1/V1a)" 권고는 위 4번 근거로 폐기한다. UE는 지연된 패밀리 단위 통합(아래 V-UE)으로만 둔다.

## 1. 가설 레지스트리

상태: `검증`(뷰포트+수치 통과) / `부분`(일부 방향·구간) / `미검증` / `반증`(반례 존재) / `[외부]`(조남영 트랙 외부 머신 주장, 이 저장소 미검증) / `전제`(사용자 도메인 지식으로 채택).

### A. 의존성 하이어라키 가설 (생산 부트스트랩)

| ID | 가설 | 출처 | 상태 | 선행 |
|----|------|------|------|------|
| H1 | 한걸음 소스(랭크1)에서 채취한 리드 콘택트 1종으로 직진 워크 루프(랭크2)를 생성(반대발 무키 자가 생성). | plan §2, Phase1 측면 | 부분 (측면만 근거 / 전방 harvest 미승격) `[외부]` | — |
| H2 | Loop steady 콘택트 포즈가 하위 패밀리에 재사용되는 "기축 통화"다. | plan §2 | 미검증 (Start/Stop·전환·Pivot별로 분해 필요) | H1 |
| H3 | Start/Stop(랭크3)은 별도 문법 없이 루프 빌드 수확 창 전환만으로 생산된다. | plan Phase3 | 미검증 (제안뿐; harvest-plan §4 "Start/End 포즈 contact anchor 금지"와 충돌 점검 필요) | H1, H2 |
| H4 | 전환 3종은 from·전환·to 콘택트 + 부분재정렬 문법으로 생산. 모드(strafe/회전형)는 클립별. | plan Phase0 정정 | 혼합 (모드 클립별 = 측정확인 / 생성 문법 = 미검증) | H2 |
| H5 | Pivot(랭크5) 반전 콘택트는 랭크4 산출 소비 또는 자급. | plan §2 | 미검증 (Pivot k=0 순수 반전으로 리스크 하향 기록 있음) | H4(약) |
| H6 | Turn-in-place(제자리 회전, 랭크6)는 클라우드 yaw 회전 배치로 생산. | plan Phase4.2 | 미검증 | H2 |

### B. 생성 방법 가설 (파이프라인)

| ID | 가설 | 출처 | 상태 | 선행 |
|----|------|------|------|------|
| H7 | 정확한 sparse full-body 접지 anchor + COM/facing 조건에서 AI Inbetweening + AutoPhysics가 반대발·체중이동·스윙을 일부 생성(평균 키 간격 ≥30f). | dev-plan §3a | 부분 | — |
| H8 | 무키 갭 문법(양끝 가이드 + 중간 무키 ≤2 cycle)이 steady 콘택트를 자가 생성. | plan Phase1 | 부분 (wide/회전/BR 방향 실패 존재) `[외부]` | H7 |
| H9 | 목표 속도는 격자 강제가 아니라 소스/포즈 차원에서 수렴(닫힌 루프). | plan §2 | 부분 `[외부]` | H7 |

### C. 검증 오라클 가설 (크리티컬 블록)

| ID | 가설 | 출처 | 상태 | 선행 |
|----|------|------|------|------|
| H10 | 자동 게이트가 Cascadeur 뷰포트 육안 품질을 신뢰성 있게 예측한다. | success-notes, plan §평가 | 반증 다수 (numeric pass / visual fail) | — |
| H11 | 이음매/지지발 속도 연속성 측정값이 **다수** 육안 실패와 상관한다. | issue-brief §3 | 미검증 (단, "모든 실패"는 과장 — strafe-intent 실패는 facing 문제로 별개) | — |

### D. 우선순위 / UE 통합 가설

| ID | 가설 | 출처 | 상태 | 선행 |
|----|------|------|------|------|
| H12 | Phase 그룹화가 의존성 랭크 순서와 충돌하지 않는다. | plan §3, §6 | 반증 (Phase2=랭크2+4, Start/Stop=랭크3 뒤) | — |
| H13 | UE/PIE는 양산 루프의 게이트가 아니라 **풀 단위 최종 10% 통합 검증**이며, UE 조기 투입은 비용 대비 정보가 적다. | 사용자 교정 2026-06-24 | 전제 (채택) — 구 "게이트가 잡으니 미뤄도 안전" 프레이밍은 폐기 | §0.5 |

### E. v2 신설 가설 (Codex 검토 + 사용자 교정)

| ID | 가설 | 출처 | 상태 | 선행 |
|----|------|------|------|------|
| H14 | Arc/Reface(곡선·재정렬 진행형)는 cloud yaw가 아니라 COM trajectory + facing contract로 생산된다(Turn-in-place와 다른 문법). | mistake-guard §3~§4, §9 | 부분 (Arc_F_Wide_L v7 뷰포트 성공) | H7 |
| H15 | 좌표계 정책은 원본 UE preview 재현 시 `ue_world_xy` 기본, `initial_facing_relative`는 상대 재정렬 전용. | mistake-guard §3.2~3.4 | 검증 (v7) | — |
| H16 | Cascadeur 뷰포트 육안이 로코모션 품질의 ~90%를 판정 가능하다. | 사용자 교정 2026-06-24 | 전제 (채택) — §0.5 | — |
| H17 | CASC에서 뷰포트 90%-good여도 UE MM/PoseSearch 정상 선택·전환은 보장 안 됨(잔여 10%). 이 갭은 FBX·root bake·curve/notify·DB schema·chooser·좌표 변환을 묶어 숨긴다. | Codex 검토(가장 위험한 숨은 가정) | 미검증 — **풀 단위 V-UE에서만 검증 가능** | H16 |

## 2. 검증 방안

설계 원칙(§0.5 종속): 성공 판정은 **Cascadeur 뷰포트 육안**이 1차. 자동 게이트는 사전 필터로만 쓰고 뷰포트 라벨에 캘리브레이션한다. UE는 V-UE(지연)로만.

### V0 — 게이트를 Cascadeur 뷰포트에 캘리브레이션 (H10, H11, H16) · 0순위

- 목적: "어떤 측정값이 **뷰포트 육안** 보행 판정과 상관하는가"를 데이터로 확정. UE 아님.
- 라벨셋: **family별로 분리**(전방걷기 / 측면 strafe / arc / redirect)하고, good/fail을 단일 이진이 아니라 **다중 라벨**(intent·foot contact·trajectory·seam·upper-body)로 쪼갠다. `v4`는 "성공 확정 아님"이므로(harvest-plan §11) 경계 사례로만 사용.
- 측정: 기존 G1~G5 + 신규 이음매/지지발 속도 연속성 지표(접지 구간별 stance drift, 주요 본 2차 차분, seam 델타).
- 성공 기준: 뷰포트 라벨을 분리하는 게이트(조합) + 임계가 **hold-out**에서도 유지되고, **혼동행렬/AUC**로 false-negative(실패 누락)가 충분히 낮다.
- 반증: 어떤 측정도 뷰포트 라벨과 상관 안 됨 → H11 폐기, 측정 차원 재설계.
- 산출: `이음매 속도 연속성 게이트 스펙` + 임계표 + 라벨 프로토콜(라벨러 다수/기준 명문화).

### V1 — Cascadeur 뷰포트 90%-good steady 루프 + 기축 통화 수확 (H7, H2, H1) · 1순위 스파인

- 목적: 전방 Walk steady 루프 1개를 **뷰포트에서 90% 품질**로 만들고, 거기서 기축 통화 콘택트 포즈를 수확. **UE 없음.**
- 성공 기준: 뷰포트 육안 = 지지발 고정·스윙발 전진·COM 통과·좌우 교대·loop seam 자연 + V0 게이트 통과.
- 반증: 뷰포트 90%가 반복 재현 안 됨 → H7/H1 범위 재정의(현재 정면 harvest가 미승격인 실제 블록).

### V2 — Start/Stop 독립 반증 (H3) · V1 이후 (부산물 아님)

- 목적: 루프 빌드에서 Start/Stop 수확이 **별도 문법 없이** 되는지 독립 검증.
- 성공 기준: 별도 키 추가 0 + Start 끝 포즈 ↔ Loop 시작 포즈 거리 ≤ seam 임계 + 뷰포트 자연도. harvest-plan §4 contact-anchor 금지와 충돌하지 않는지 확인.
- 반증: 수확만으로 품질 미달 → H3 폐기, Start/Stop 별도 문법 필요.

### V3 — 전환 문법 + 클립별 모드 (H4) · V1 이후

- 목적: 부분재정렬 전환 1종(F→FL) 생성 + 모드를 클립별 실측 분류.
- 성공 기준: from·전환·to 콘택트 + 부분재정렬 키 생산 + 클립별 모드가 페이싱 추세와 일치 + 뷰포트.
- 비고: "패밀리 단일 문법 불가"는 반증이 아니라 H4의 **전제**다(Phase0 결론). 반증은 "클립별 모드 사양으로도 생성 문법이 안 선다"는 경우.

### V4 — Pivot / Turn 격리 R&D (H5, H6, H14) · 병렬

- 목적: Pivot, Turn-in-place(H6), Arc/Reface(H14)를 **각각** 1종 프로토타입으로 문법 성립만 선검증.
- 성공 기준: 반전점 위상 연속(Pivot) / 발 교차 없음(Turn) / 원본 trajectory·facing 일치(Arc) + 뷰포트.
- 반증: 해당 문법 미성립 → 폴백 분기(단, Arc의 폴백은 cloud yaw가 아니라 trajectory+facing contract 강화).

### V-UE — 지연된 풀 단위 통합 검증 (H17) · 패밀리가 뷰포트-good 된 뒤 1회

- 목적: 잔여 10%. 한 패밀리가 뷰포트 기준 통과해 **클립 풀**을 이룬 뒤, FBX export·root bake·curve/notify·PoseSearch schema·chooser를 **오프라인 감사**한 다음 **PIE 1회**로 MM 선택·블렌딩·retarget 확인.
- 원칙: 이터레이션 게이트가 아니다. 단일 조기 클립 PIE 금지(§0.5-4).
- 반증: 뷰포트-good인데 PIE에서 MM 거동 실패 → H17 구체화, 어느 단계(export/schema/coord)가 원인인지 역기록.

## 3. Phase 재배치 권고 (H12)

| 현재 | 문제 | 권고 |
|------|------|------|
| Phase 2 = Loop + Box/Diamond/Hourglass | 랭크 2와 랭크 4 묶음, 모드 클립별인데 패밀리로 묶음 | `2a` Loop만 먼저(V1) → `2b` 전환(클립별 모드 분해, V3) |
| Phase 3 = Start/Stop | 랭크 3(최저비용)이 랭크 4보다 뒤 | Start/Stop을 전환보다 앞으로(V2) |
| Phase 5 = PIE 통합 | — | 유지(지연 정당). 단 "게이트가 잡아서"가 아니라 "뷰포트가 90% 잡고 UE는 풀 단위 10%"라서(§0.5). 오케스트레이터는 1회 구축, 통과 게이트만 `Loop→Start/Stop→전환` 순으로 잠금 |

## 4. Codex 검토 반영 요약 (2026-06-24)

수용: H6 분리(H14 신설), H11 약화, 좌표계 가설 신설(H15), UE 번들 가정 노출(H17), V0 다중라벨+hold-out+혼동행렬, 외부 실증 `[외부]` 태깅, H3↔harvest-plan §4 충돌 명시, V3 반증조건 교정.

기각/수정: Codex의 "PIE를 V1/V1a로 앞당겨라" 및 "UE 번들이 최상위 리스크"는 **사용자 교정(§0.5)으로 기각** — UE는 풀 단위 지연 통합(V-UE). 단 오프라인 export/schema 감사는 V-UE prep으로 보존. "H13 first to kill"도 H13 재정의로 무효(H13은 이제 '폐기'가 아니라 채택된 검증 철학).

부분 보류: Codex의 H7/H8·H10/H11·H12/H13 "중복" 지적 — H10(일반 예측)과 H11(특정 속도 지표 상관)은 별개로 유지하되 결합도는 인정.

## 5. 다음 비판적 검토 의뢰 (선택)

v3을 다시 검토할 때 반증 관점에서 확인할 점:

1. §0.5 "뷰포트 90%" 전제(H16)의 경계 — 뷰포트에서 **안 보이는** 실패(예: 특정 속도에서만 드러나는 미끄러짐, retarget 비례 문제)가 10%보다 크지 않은가?
2. V0가 게이트를 뷰포트에 맞추는데, 뷰포트 라벨 자체의 라벨러 편향/재현성은 어떻게 통제하나?
3. V-UE를 "패밀리 1회"로 미루면, 패밀리 전체가 같은 숨은 결함(H17)을 공유할 때 한 번에 대량 반려되는 위험은? 패밀리 내 조기 1클립 감사로 그 위험만 분리할 가치가 있나?
