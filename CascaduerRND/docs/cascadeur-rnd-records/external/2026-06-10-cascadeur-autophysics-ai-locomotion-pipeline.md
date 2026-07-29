# 2026-06-10: Cascadeur AutoPhysics/AI 생성 중심 Locomotion 대량생산 파이프라인 dev-plan

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../../cascadeur-rnd-tracks.md)

> External record:
> 이 문서는 별도 트랙에서 작성된 참고 실험/개발 기록이다.
> 현재 AnimAutomation 세션에서 직접 성공/실패로 확정한 기록은 아니며, 실행 규칙으로 채택한 내용은 [../../cascadeur-rnd/cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md](../../cascadeur-rnd/cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md)에 따로 정리한다.

## 0. 변경 이력

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-06-10 | 조남영(Claude) | 신설. 포즈 DB 패치워크/합성 트랙 → Cascadeur AI 물리 생성(AutoPhysics + AI 인비트위닝) 중심 피벗. 오프라인 조사 결과 + Probe A/B 계획 정의 |
| 2026-06-10 | 조남영(Claude) | §6 위험 대응 신설 — 가감속/궤적 이탈 (사용자 실경험) 원인 3종 + 대응 4단 사다리 (구속→설정→게이트→보정). P-B 메트릭에 게이트 3종 포함 |
| 2026-06-10 | 조남영(Claude) | **§7 Probe A 완결** — `call_action` silent no-op + 로그 오라클 방법론 발견. 유효 액션 ID 11종 확정 (`AutoPhysicsTool.Snap to Auto Physics` 포함, "fucrum" 오타 ID). tool editor 직접 통로 얇음 확정 (41 tool 전수). AI 보간 통로 = InbetweeningTool/ml.editable_animation 별도 실재. Pro 라이선스 활성 확인 |
| 2026-06-10 | 조남영 / Claude | **§3a 산출 자산 스펙 목표 신설 (사용자 지시 "목표 문서에 적어 둬")** — 우선순위 (d)→(b)→(c) + **P0 = 파라미터 자유 생산 능력 (포즈×거리×속도 → Walk/Run), 산출 단위 = 정규화된(등속) 속도의 연속 3 cycle 이동 모션 (필수 조건)**. 입력 파라미터 정의 (독립 2개 + 포즈 형식 미정 2건) + 공통 기술 규격 + 정량 게이트 G1~G6 (제안값) + 육안 판정 객관화 (게이트 강화 루프). 4곳 분산 기록 통합 |
| 2026-06-12 | 이호범 / Claude | **§7 노트북 환경 v1.1 재구축 절 신설** — dev-plan 기록만으로 파이프라인 재현 성공 (신규 소스 포즈 2개, 반대발 보폭 자가 대칭 62.0/60.4). 신규 룰 2건 (발자국 기준 정렬 / 레이어 이름 기준 분류) + AI 골반 회전 채널 단발 불연속 실측 (−17.7°/1f) → 골반 회전 연속성 게이트 신설 결정 + 환경 차이 6건. 스크립트 공유 위치 정착 (`Scripts/AnimationPipeline/Cascadeur/Automation/{날짜}-{주제}/`, README 단일 출처) |

## 1. 배경 — 피벗 사유 (사용자 결정, 2026-06-10)

- 김재우님 **포즈 DB 중심 패치워크 방식** 모션 생성 연구가 퀄리티 측면 한계에 봉착한 것으로 판단.
  - 지나치게 많은 수작업 관여 + 물리적인 움직임에서 멀어지는 방향.
- 당초 목표 재확인: **Cascadeur의 inbetweening / 루트모션 AI 생성 방식으로, 최대한 자연스러운 물리적 움직임을 최소한의 수동만으로 대량생산**.
- 우리 측 X-track(dense 키잉/변위-리샘플, [2026-05-29 dev-plan](./2026-05-29_locomotion-steady-cycle-loop-stitching-plan.md))도 같은 비판에 해당 — 매 프레임 키를 프로그램으로 박는 방식은 Cascadeur AI가 일할 공간을 없애는 합성 경로.
- **핵심 재발견**: 이전 라운드에서 AI 보간(`ml.editable_animation.run`)을 "section 폭증"으로 금지하고 BEZIER 우회 → 그 우회가 덜그럭(BEZIER 오버슈트)과 합성 경로 고착의 원인. AI 보간 회피 사유는 품질이 아니라 **API 제어 문제**였음. AutoPhysics는 파이프라인에 한 번도 투입된 적 없음.

## 2. 기존 트랙 처분 (사용자 결정, 2026-06-10)

| 트랙 | 처분 | 사유 |
|------|------|------|
| 김재우님 포즈 DB 패치워크 (`cascadeur-rnd-pose-database.md` 계열) | **보류 (폴백 보존)** | 퀄리티 한계 + 수작업 과다. 코드·문서 보존, 신규 트랙 실패 시 복귀 가능 |
| 우리 X-track (dense 키잉/변위-리샘플, X1~X4) | **보류 (폴백 보존)** | X1까지 실행·측정 완료 상태로 동결. 같은 "합성" 비판 해당. [2026-05-29 dev-plan](./2026-05-29_locomotion-steady-cycle-loop-stitching-plan.md) 참조 |

## 3. 목표 파이프라인 (가설)

> 아래는 추정 단계 구분이며, Probe 결과에 따라 갱신한다.

```
접지 핵심 키포즈 소수(사이클당 4~8개) 배치
→ Fulcrum Point 설정
→ AI 인비트위닝 (AutoPosing / ml interpolation)
→ AutoPhysics ghost 생성
→ Snap to AutoPhysics 베이크
→ 루트모션 export (UE5)
```

자동화 수준 분기:

- **트랙 1 (완전 자동)**: 전 단계 Python API 헤드리스. 관건 = AutoPhysics 적용 + Snap의 스크립트 호출 가능성.
- **트랙 2 (반자동 폴백)**: 키포즈 배치·Fulcrum 설정·export 자동화, AutoPhysics 적용 + Snap만 GUI 수동(모션당 클릭 1~2회).

## 3a. 산출 자산 스펙 목표 (v0.1 초안 — 사용자 수치 교정 대기)

기존 4곳 분산 기록 (05-29 dev-plan §4 / 팀 파이프라인 §7 / 사양서 26 / 본 dev-plan §6) 통합 + 구멍 3종 (정량 임계치 / 자산 매트릭스 / 육안 기준 객관화) 채움. **숫자는 제안값 — `(제안)` 표기는 사용자 교정 대상.**

### 양산 우선순위 (사용자 결정, 2026-06-10)

| 순위 | 범위 | 비고 |
|------|------|------|
| P0 | **파라미터 자유 생산 능력 (사용자 재정의 2026-06-10)** — 입력 (포즈, 거리, 속도) 를 받아 임의 Walk/Run 을 생산하는 생성기. **산출 단위 = 정규화된(등속) 속도의 연속 3 cycle 이동 모션** (사용자 필수 조건 2026-06-10 — Pose Search DB 등록 요구와 정합). 수직 관통 (생성 → 게이트 → UE 임포트 → DB 등록 → PIE) 은 1세트로 증명 후, **파라미터 변주 2~3종 (보폭 변경 / 속도 변경 / 포즈 변경) 재현으로 "자유 생산" 입증** | "1종 제작" 아님 — 생산 *능력* 이 목표. 등속 검증 = G1 게이트 |
| P1 | (b) Combat locomotion 세트 — 사양서 26 §3.3 Motion Database 매핑 기준 (Combat Walk/Run 8방향 strafe + Sprint + Start/Stop/Turn) | 구체 행 목록 = 26 §3.3 표 기준 산출 |
| P2 | (c) 가드 세트 (Walk8 + Start/End/SprintStart + Turn8) | 외주 발주 57행과 중복 — 자동 생성 성공 시 보완/백업 위치, 발주 대체 여부는 별도 결정 |
| 제외 | (a) Neutral 세트 | GASP 기존 자산 충당 |

### P0 생성기 입력 파라미터 정의 (v0.1 초안)

| 파라미터 | 의미 | 형식 (제안) |
|----------|------|------|
| 포즈 | 모션의 스타일을 결정하는 기준 자세 (예: 전투 자세, 가드 자세, 경계 자세) | 1프레임 포즈 `.casc` 또는 PoseDatabase 추출 포즈 (김재우님 트랙 자산 재활용 가능 — 보류 트랙의 재사용 접점) |
| 거리 | 보폭 (stride, cm) | cycle 당 이동 변위 |
| 속도 | 이동 속도 (cm/s) 또는 cycle 프레임 수 | 30fps 기준 — 속도 = 보폭 ÷ cycle 시간 으로 **셋 중 2개만 독립** (나머지 1개 파생) |

- **[미정 — 사용자 결정 대기]** ① 독립 입력 2개 선택 (보폭+속도 → cycle 길이 파생 권장) ② 포즈 입력 형식 — 대기 포즈 1개에서 좌/우 접지 포즈 자동 유도 vs 접지 키포즈 2개 (좌착지/우착지) 수동 제공
- 생성 흐름 가설 **[추론, B3 검증 대상]**: 기준 포즈를 보폭 간격으로 접지 키포즈 배치 → AutoPhysics/AI 인비트위닝이 사이를 물리로 채움 → 게이트 → export

### 키 예산 제약 (사용자 필수 조건, 2026-06-10)

> **120프레임 내외 궤적 1개 = 키 5개 이하. 60프레임 로코모션 = 키 3개 이하.** 초과 = 설계 결함.

- **본질 = 개수가 아니라 키 간격(밀도)** (사용자 교정 2026-06-10): "30f 타임라인에 3키 = 사실 촘촘한 키". 두 수치의 일관 규칙 = **평균 키 간격 ≥ 30프레임**. 키 개수는 파생값. "3개로 생성" 같은 개수 헤드라인 금지 — 의미 있는 측정 = **AI/물리가 키 없이 스스로 만들어낸 구간의 길이와 품질**.
- 콘택트 포즈만 키 허용 (걸음당 1키 수준). 패싱 포즈·stance 핀·중간 포즈는 키 금지 — 스윙/체중이동/패싱 전부 AI 인비트위닝 + AutoPhysics 생성 영역.
- 키 과다 = 보간/구속 잔재가 모션 지배 = 패치워크화 (v0.3 의 cycle당 12키×3=34키 → 덜덜 떨림 = 본 제약 위반의 실증 사례).
- 생성기 게이트에 **G7 키 밀도** 추가: 평균/최소 키 간격 보고, 평균 <30f 면 설계 회귀 판정. **생성력 입증 실험 (차후)**: 간격을 40~60f 로 벌려도 품질 유지되는가 — 간격이 생성력의 측정 단위.

### 공통 기술 규격 (UE 임포트 게이트)

- 스켈레톤: MetaHuman 26본 (COM 컨트롤러는 Cascadeur 내부 전용, export 제외)
- 30fps
- 루트모션: 루트 본 베이크 (검증된 PathAware bake 경로), ForceRootLock 호환. 루트 본 translation 은 OffsetRootBone MaxTranslationError 30cm 이하 (사양서 26 부록 실측 제약 — APose Turn 사고 재발 방지)
- loop 자산: **연속 3 cycle 이상** (Pose Search DB 등록 요구, 05-29 dev-plan §1.1) + seamless loop

### 정량 게이트 G1~G6 (자동 합격/불합격 — §6 사다리 3단의 구체화)

| # | 게이트 | 임계 | 근거 |
|---|------|------|------|
| G1 | COM 진행 속도 균일성 | cycle 내 frame간 진행축 변위가 평균 대비 **±10% 이내 (제안)** | 원본 결함 실측 ±25% / 등속화 달성치 ~0% — 중간값 제안 |
| G2 | 발 접지 drift | stance 구간 접지 발 수평 이동 **≤1.0cm (제안)** | X1 실측 0.3cm 달성 / codex 권고 1~2cm |
| G3 | 방향/궤적 이탈 | 의도 진행 방향 대비 COM 수평 궤적 이탈 각 **≤2° (제안 — 측정 전례 없음)** | §6 원인 2 대응. 곡선 궤적 자산은 목표 곡선 대비 수직 오차로 대체 |
| G4 | loop seam 연속성 | seam 에서 pelvis delta **<1.0cm**, foot delta **≤0.5cm (제안)**, frame간 변위가 인접 평균의 2배 이내 | 05-29 §4 (pelvis <1.0cm) + X1 실측 seam 역점프 20~27cm = 불합격 사례 |
| G5 | 덜그럭 (jerk) | 발 frame간 변위 최대 **≤15cm/frame (제안)** + 2차 차분 (가속) **≤8cm/frame² (제안)** | 스윙 정상 실측 10~13cm/frame / BEZIER 폭주 실측 50~80 = 불합격 사례 |
| G6 | 물리 정합 (객관 대용 지표) | Snap 산출물을 AutoPhysics 에 재투입 시 잔여 보정 **≤0.5cm (제안)** + solver `CONVERGENCE` 종료 | **[추론]** "물리적으로 자연스러움" 의 자동 판정 대용 — 더 고칠 게 없으면 물리 정합. B3 에서 검증 예정 |

### 육안 판정 객관화 (게이트 통과분만 사용자 뷰포트)

- 체크리스트 4항목 PASS/FAIL: ① 덜그럭 ② 발 미끄러짐 ③ 뻣뻣함 (dense 키 부작용) ④ 무게감/관성 (물리감)
- 육안 FAIL 발생 시 **"어느 게이트가 못 잡았는가" 를 역기록** → 게이트 임계 강화 루프 (대량생산에서 육안 전수 검사 불가 — 게이트가 육안을 점진 대체하는 구조)

## 4. 오프라인 조사 결과 (2026-06-10)

- **[측정확인] GUI 액션 호출 통로 존재**: `csc.app.get_application().get_action_manager().call_action("<이름>")`. 내장 export 커맨드가 실사용 — `C:\Program Files\Cascadeur\resources\scripts\python\commands\custom_export\export_inplace_animation.py:198` (`call_action("Scene.Undo")`), `export_to_roblox.py:188`, `expotr_to_daz.py:167`. API 문서 = `samples/api_document.py:712-723` (`csc.app.ActionManager.call_action(str)`).
- **[측정확인] 액션 이름 목록 오프라인 미발견**: `cascadeur.exe`/DLL strings(ASCII+UTF-16), 설치 `resources/settings.json`, 사용자 `AppData/Local/Nekki Limited/Cascadeur/settings.json` 전부 미수록 → 런타임 dump 필요.
- **[측정확인] `csc.tools.AutoPhysicTool` 문서화 표면 얇음**: `turn_off()` / `turn_off_all_fulcrum_points()` 만 (프로젝트 사본 `docs/references/cascadeur/api/tools.md:164-170`). `AutoPosingTool`은 `add/update/activate/deactivate` 존재 (동 문서 :200-207). `AnimationPointsTypes.get_fulcrum_points()` 로 프레임별 fulcrum 측정 가능 (:182).
- **[측정확인] 설치 폴더 `ml/` AI 보간 모듈 실재**: `resources/scripts/python/ml/editable_animation.py` + `functions.py`.
- **[추론]** Snap to AutoPhysics / AutoPhysics 토글은 ActionManager 액션으로 노출되어 있을 것 (GUI 단축키 존재 + `turn_off`만 있는 툴 표면과의 비대칭). 후보 이름은 런타임 dump로 확정.
- **[추론]** `ml.editable_animation` section 폭증(fail-notes 2026-05-12 항목)은 전체 scene 대상 무차별 `run(scene)` 호출 방식 문제일 가능성 — 선택 오브젝트/구간 한정 호출이면 다를 수 있음. **조건부 재검토** (AutoPhysics 검증 후, fail-notes 항목 갱신 전 재실험 필수).

## 5. Probe 계획 (Walk 한 걸음, 변인 통제)

| # | 작업 | 검증 |
|---|------|------|
| P-A | 런타임 API 표면 dump — 헤드리스로 ActionManager/ToolsManager `dir()` dump + AutoPhysicTool·AutoPosingTool 획득 + 액션 이름 enumeration 시도 | 로그에 메서드/액션 목록 출력 + 크래시 0 |
| P-B | AutoPhysics 적용 실험 — `Ho_FrontWalk.casc` 사본에 fulcrum 측정(`get_fulcrum_points`) → 후보 액션 `call_action` → 별도 출력 저장 | 출력 mtime 전진 + `diagnose_loop_file.py` 측정으로 원본 대비 본 궤적 변화 감지 |
| P-C | 사용자 뷰포트 검증 → 트랙 1/2 분기 판정 | 사용자 육안 판정 |

- 실행 환경: 헤드리스 `cascadeur.exe --run-python-code` (검증된 규약 — 인자 공백 금지 / 로그 폴링 / **single-instance kill → 프로세스 0 확인 → 실행 → 출력 mtime 확인** 필수, [2026-05-29 dev-plan](./2026-05-29_locomotion-steady-cycle-loop-stitching-plan.md) §실증(2026-06-03) 참조).
- 라이선스: Monthly Pro 갱신 확정 (사용자, 2026-06-10).

## 6. 위험 대응 — 의도치 않은 가감속 / 궤적 이탈 (사용자 실경험 기반, 2026-06-10)

사용자가 Cascadeur 실사용에서 다수 경험한 문제: 각 방향·궤적별 모션 생성 시 의도와 달리 가감속이 걸리거나 궤적에서 벗어남. AutoPhysics 의 본질적 트레이드오프 (물리적 자연스러움 ↔ 궤적 제어권) 로 보고 정면 대응 계획을 둔다.

### 원인 분류 (메커니즘 3종)

1. **Fulcrum 오판**: 접지가 fulcrum 미인식 → 해당 구간 점프(탄도 비행) 판정 → COM 포물선 강제 보정. (매뉴얼 확인 함정 — in-place 걷기 Max Speed 낮으면 점프 판정, [03-autophysics](../references/cascadeur/03-autophysics.md) §2)
2. **COM 물리 곡선 재분배**: 키 사이 COM 을 물리 곡선으로 재계산 → 의도한 등속·직선과 다른 속도 분배 (X-track 실측 "cycle 내 dz ±25% 가감속"과 같은 류).
3. **Snap 보조 필터 6종**: Snap to AutoPhysics 시 Compensation/Smooth Trajectory/Smooth Rotation 등 동시 적용 → 키 자체 이동 → 키 배치 이탈.

### 대응 4단 사다리 (구속 → 설정 → 게이트 → 보정)

| 단 | 대응 | 비고 |
|----|------|------|
| 1 | **사전 구속 강화** — 이탈 구간 접지 키포즈 추가 (키 = 구속 조건, AI 는 키 사이만 채움) + fulcrum Enforce/Max Speed 스크립트 일괄 설정 (원인 1 차단) | 자동 설정이므로 "최소 수동" 원칙 유지 |
| 2 | **적용 범위·필터 제어** — AutoPhysics 구간 한정 적용 + Snap 보조 필터 선택 적용 (Smooth Trajectory off 등) | 스크립트 노출 범위 = Probe A/B 확인 항목 |
| 3 | **측정 게이트** — 산출물 전수 자동 측정: COM 속도 균일성(dz 편차) / 방향 벡터 이탈 각 / 발 접지 drift 3종 임계치 자동 합격·불합격. 불합격 → 사람 검토 전 반려 + 1단 회귀 | 대량생산 핵심. 없으면 이탈 모션이 UE 로 유입 |
| 4 | **하이브리드 최종 보정** — 잔존 미세 가감속만 검증 완료 COM 등속화 (`NAVI_COM_Z_LINEAR`, dz 3.67 균일 실측) 로 루트/COM 궤적만 재정렬. 사지 모션은 AI 산출 유지 | X-track 자산의 역할 전환: 폴백 → 마감 보정 도구 |

- **설계 원칙**: 4단을 처음부터 쓰지 않는다 (합성 트랙 회귀 방지). 1→2→3 순서로 막고 4는 최후 미세 보정만. 산출물마다 "어느 단계에서 잡혔는지" 기록 — 단계별 발동 빈도 = 파이프라인 건강 지표.
- (보조) UE 측 흡수 여지: Motion Matching 은 trajectory 매칭이라 미세 오차 흡수 + 필요 시 distance matching/warping.
- §5 P-B 검증 메트릭에 본 절 게이트 3종 (COM dz 편차 / 방향 이탈 각 / 접지 drift) 을 포함한다.

## 7. 실증 진행 현황 (2026-06-10) — Probe A 완결: AutoPhysics Snap 스크립트 호출 통로 확보

헤드리스 5회 실행 (`probe_autophysics_api.py` ~ `api5.py`, `Scripts/AnimationPipeline/Cascadeur/Automation/Local/`, gitignore). 입력 `Ho_FrontWalk.casc` 읽기 전용 — scene 저장 0.

### [측정확인] 핵심 확정

1. **라이선스 Pro 활성**: `application.is_pro_features_available() == True` (갱신 확인).
2. **`call_action` 은 무효 이름 silent no-op** — 예외 없음. 대신 Cascadeur 로그(`AppData/Local/Nekki Limited/Cascadeur/logs/cascadeur_log.log`)에 `Action manager does not contain id: <이름>` ERROR 기록 → **로그 = 액션 이름 유효성 오라클** (본 round 핵심 방법론 발견).
3. **유효 액션 ID 11종 확정** (공식 문서 [category/301](https://cascadeur.com/help/category/301) 후보 → 로그 오라클 실검증):
   - `AutoPhysicsTool.Switch Auto Physics` / `AutoPhysicsTool.Switch Frozen Auto Physics` / **`AutoPhysicsTool.Snap to Auto Physics`** / `AutoPhysicsTool.Set priority frame` / `AutoPhysicsTool.Show all fucrum points` (**공식 ID 자체가 "fucrum" 오타 — 보정판 "fulcrum" 은 무효**)
   - `BallisticTrajectoryTool.Add ballistic trajectory` / `.Switch ballistic ghosts` / `.Snap centers of mass to selected trajectory` / `.Set fixation frame for free rotation`
   - `GhostTool.Keyframe ghosts` / `GhostTool.Neighbor frame ghosts`
4. **무효 판명 (WebFetch 요약 오염 또는 버전 차이)**: `Scene.Inbetween interpolation switcher` / `Timeline.Bezier.Bezier on current frame` / `Timeline.Linear.Linear on current frame` / 추정 이름 21종 전부 (`Physics.*`/`AutoPhysics.*` 등). 유일 유효 일반 액션 = `Scene.Undo`/`Scene.Redo`.
5. **tool editor 직접 통로는 얇음**: 41개 tool 전수 enumeration (`ToolsManager.tools()`) — `GhostTool`/`FixFootTool`/`ShowFulcrumPointsTool`/`FixCollisionsTool`/`MocapTool` editor = `SceneTool` 0 members (GUI 전용). `AutoPhysicsTool` editor = `turn_off`/`turn_off_all_fulcrum_points` 만. → **AutoPhysics 적용/Snap 의 유일 스크립트 통로 = `call_action`**.
6. **AI 보간 통로 별도 실재**: `InbetweeningTool` editor `get/set_update_parameter` + `ml.editable_animation.run(scene)` (선택 레이어 + frames_interval 한정 동작, fulcrum-aware — 설치 소스 `ml/editable_animation.py:856-915` 확인). `csc.tools.attractor.attract(args)` 모듈 함수 + `GSPhysicsType.FrameRelax/InterpolationRelax` 도 물리 relax 후보.
7. 미문서 측정 API: `AnimationPointsTypes.get_fulcrum_points()/get_collision_points()/get_touch_points()` — fulcrum 상태 frame별 측정 가능 (§6 게이트 측정에 활용 예정).

### [추론] (Probe B 검증 대상)

- `call_action("AutoPhysicsTool.Snap to Auto Physics")` 가 헤드리스에서도 실제 물리 계산 + 베이크를 수행하는가 — 호출은 무에러였으나 **효과는 미측정**. AutoPhysics ON 선행 + 선택 상태 + ghost 계산 대기가 필요할 수 있음.
- 인비트위닝 전용 액션 ID 는 별도 존재할 것 — category/301 하위 페이지 전수 수집로 확보 예정.

### Probe B1 — 헤드리스 Switch→Snap 효과 미발생 (2026-06-10)

`probe_autophysics_snap.py`: `Ho_FrontWalk.casc` 사본 → baseline 측정 → `Switch Auto Physics` → `Snap to Auto Physics` → after 측정 → 저장 (`Ho_FrontWalk_AutoPhysB1.casc`).

- **[측정확인] Snap 효과 미발생**: before/after diff = hand 0.01~0.02 (노이즈 수준), pelvis/foot/COM 변화 0. fulcrum 측정 (`FulcrumCollisionInfo`) 도 0 프레임 반환.
- **[측정확인] Cascadeur 로그 backtrace**: `bad function call` @ `presenter::AnimationBoundary::visibleFramesInterval` (presenter_lib) + `c10::ivalue::Future::waitAndThrow` (tools = libtorch). 물리/Snap 경로가 **타임라인 presenter (GUI 컴포넌트) 의 visible frames interval 을 조회**하다 헤드리스에서 실패.
- **[추론] 헤드리스 한계 가설**: AutoPhysics Switch/Snap 액션은 GUI presenter 초기화를 전제 — 헤드리스 `--run-python-code` 에서는 동작 불가 가능성 높음. AutoPhysics 연산은 libtorch Future (비동기) 구조 → GUI 에서도 Switch 직후 즉시 Snap 은 ghost 미계산 상태일 수 있음 (step 분리 필요 근거).
- Python 측 `animation_boundary()` 는 getter 만 존재 (`ml/editable_animation.py:881`) — presenter 초기화 우회 통로 미발견.

### Probe B2 — GUI 내 2단계 실행 (사용자 협업, 대기 중)

GUI Python Console 에서 실행하는 2 스크립트 (`probe_autophysics_gui_step1.py` / `step2.py`):

1. step1 = 사본 (`Ho_FrontWalk_AutoPhysB2.casc`) 로드 + baseline JSON 저장 + Switch ON → **사용자 ghost 생성 육안 확인** (초록=물리 적합 / 빨강=해결 불가 / 회색 줄무늬=미적용)
2. step2 = Snap → after 측정 → baseline diff 로그 (`NaviLog/cascadeur_probe_b2.txt`) → 저장
3. 판정: diff 가 pelvis/foot/COM 에서 유의미하게 발생하면 Snap 스크립트 호출 성립 → 트랙 분기 = "GUI 세션 안 배치 스크립트" (GUI 1회 오픈 + 스크립트가 다수 파일 순회 = 최소 수동 충족 가능). 효과 없으면 선행 조건 (선택 상태 / 적용 구간) 추가 수색.

### Probe B2 결과 (2026-06-10, GUI 실행 + 사용자 육안)

- **[측정확인] GUI 에서 Snap 파이프라인 동작 확정**: Cascadeur 로그 `AutoPhysics status: Iterations: 2797, Termination: CONVERGENCE, Time: 2.198 sec` + `Physics corrector solved` + `Command: Snap to autophysics`. B1 헤드리스와 결정적 차이.
- **[측정확인] `call_action` 은 비동기 큐잉**: step2 의 after 측정 (11:42:21) 이 실제 Snap 실행 (11:42:26) **이전**에 돌았음 — 측정 타이밍 결함. step3 재측정으로 보정 (이후 모든 액션 호출 스크립트는 호출 step 과 측정 step 분리 필수).
- **[측정확인] Snap 실효 + 보정량 미미**: step3 본별 최대 delta = COM 0.17cm (f20~30) / foot_r 0.04 / pelvis·foot_l 0.00. 사용자 육안 차이 없음과 정합 — **원본 한 걸음이 이미 물리 정합이라 보정할 것이 거의 없음**. 입력이 가치 증명에 부적합한 것이지 파이프라인 실패 아님.
- **[측정확인] GUI 모드 `save_current_scene()` 은 저장 다이얼로그 표시** (헤드리스는 무 UI 저장). + 같은 파일 2탭 오픈 시 "already opened in another tab" 저장 실패. → 무인 저장은 `save_scene_as` 또는 탭 정리 선행 필요.
- **트랙 판정 중간 결론**: 트랙 1(완전 헤드리스) 불가 추정 유지, **"GUI 세션 안 배치 스크립트" 트랙 성립 증거 확보** — GUI 1회 오픈 + 콘솔 스크립트로 Switch/Snap/측정/저장 전부 무인 진행 가능.

### Probe B3 — 본 실험: sparse 키 → AutoPhysics 생성 (대기)

목표: 61f 걷기에서 키 5개 (0/15/30/45/60) 만 남기고 삭제 → Switch → Snap → **원본 dense 걷기 = 정답지(ground truth) 와 frame별 비교**. "최소 키포즈 → AI 물리 생성" 직접 검증.

- 변인 통제: B3 = sparse + 기본 보간 + AutoPhysics 만. (AI 인비트위닝 `InbetweeningTool`/`ml.editable_animation` 결합은 B4 별도 변인)
- 키 삭제 메커니즘 = 기존 검증 코드 재사용 (`sparse_walk_ai_interpolation.py` 의 `unset_section` 경로)
- 측정 = §6 게이트 3종 (COM 속도 균일성 / 궤적 이탈 / 발 접지 drift) + 원본 대비 per-frame 위치 오차
- 스크립트 3단 분리 (비동기 교훈): step1 = sparsify+Switch / step2 = Snap 만 / step3 = 측정+저장
- **B3 1차 결과 [측정확인 + 사용자 육안]**: 5키 (0/15/30/45/60 등간격) → **깡총 점프 발생**. 진단 = §6 원인 1 (fulcrum 오판 → 탄도 비행 판정) 그대로 발현. 3중 원인: ① 키 선정이 보행 위상 무시 (등간격 — 접지/양발지지 정보 없음) ② BEZIER 보간이 접지 발을 띄움 ③ 보간 중 발 속도 Max Speed 초과. (타임라인 주황 줄무늬 확인은 미실시 — v0 로 통합 이행)

### 통합 생성기 v0 진입 (2026-06-10, 사용자 결정 — probe 단계 종료)

사용자 질의 "사소한 시도 반복 이유" → probe 지도 완성 판정 → **개별 probe 폐기, 통합 생성기 v0 직행** (실패 시에만 분해). 사용자 우려 "BEZIER 의존 = 물리 느낌 약화" 반영 — BEZIER 는 시드일 뿐, AI 인비트위닝 시도 내장 (실패 시 폴백 + 기록).

- 구성 (`gen_walk_v0_step1/2/3.py`, GUI Python Console 실행):
  - step1 = 보행 위상 키 (15/22/30/37/45 — 기존 측정 기반) sparse 배치 × 3 cycle + loop close + **COM 등속 dense (z 선형 + x/y 원본 주기 — P0 "정규화된 속도" 담당)** + 기존 키 전체 제거 + BEZIER 시드 + **AI 인비트위닝 시도** (`ml.editable_animation.run`, 실패 시 BEZIER 폴백 + `[Failed확정 후보]` 기록) + fulcrum behaviour 통로 dump + AutoPhysics ON
  - step2 = Snap 만 (비동기 큐잉 분리)
  - step3 = **게이트 자동 판정**: G1 (COM 등속 ±10%) / G2 (stance drift ≤1.0cm, 접지 = 높이 최저+2cm 폭) / G4 (seam — COM 상대좌표 비교) / G5 (발 frame간 ≤15cm) / G3 대용 (COM x 편차) + `save_scene_as` 무 UI 저장
- B3 와의 차이: 키 = 위상 기반 + COM 등속 dense 추가 (B3 의 깡총 원인 ①을 정면 해소, ②③은 AutoPhysics/AI 가 흡수하는지 측정)

### v0 1차 실행 + 단계 분리 진단 (2026-06-10 오후) — 구조 버그 발견·수정 + AI 보간 실효 확정

v0 1차 (GUI): 전 게이트 FAIL + 사용자 육안 "사용 불가 수준 덜그럭". 단계 분리 (헤드리스, GUI 닫고 자율 반복 — 사용자 옵션 A 결정):

1. **[측정확인] 덜그럭은 물리 이전 발생** — pre-physics G5 = 80~82cm/f (물리 후 70~73). 보간 단계가 진원.
2. **[측정확인] `ml.editable_animation` = "Editable animation" (unbaking) 커맨드** — dense 베이크 → sparse 키 역변환 도구. sparse 입력엔 no-op. "AI 인비트위닝 성공" 로그는 무의미했음. **AI fill 용도 사용 금지** (fail-notes 등재).
3. **[측정확인] `csc.layers.layer.Interpolation.AI` enum 실존** — `['AI', 'BEZIER', 'CLAMPED_BEZIER', 'FIXED', 'LINEAR', 'LOW_AMPLITUDE_BEZIER', 'NONE', 'STEP']` + `Interval.description_for_ai_interpolation` 필드. **과거 기록 "Interpolation.AI 는 개념 명칭, enum 실값은 BEZIER" 는 오류** — 정정.
4. **[측정확인] 구조 버그 — 전 layer 일괄 키잉 동결**: `apply_pose`/COM dense 루프가 매 frame 전 layer 에 `set_fixed_interpolation_or_key_if_need` → 본 전체가 매 frame FIXED 키로 동결 → 보간 모드 무의미 (AI==BEZIER 소수점 동일 측정으로 발각). **수정 = owner layer 한정** (`lv.layer_id_by_obj_id(obj.unwrap())` — pycsc PyObject 는 ObjectId 래퍼).
5. **[측정확인] 수정 후 G5 격감**: 82 → AI 12.6~15.0 / BEZIER 11.4~12.5 cm/f (정상 스윙 범위). **AI ≠ BEZIER 수치 프로파일 상이 = AI 보간 실효 확정**.
6. **[측정확인] `call_action("AutoPosingTool.AutoPosing")` 은 헤드리스 hard-kill** (예외 없이 프로세스 즉사). 추측 인비트위닝 액션 11종 전부 무효 (오라클). 단 `AutoPosingTool editor.update(session)` 은 헤드리스 성공.
7. **pre-physics 게이트 종합 (AI 변형, 측정창 보정 후)**: G1 98.7% FAIL (측정 COM = 본 질량중심 재계산 — 키한 컨트롤러와 별개, Snap 후 본판정) / G2 8.8~9.4cm FAIL (접지 고정은 fulcrum 의 일) / G4 8.43cm FAIL / **G5 12.6~15.0 사실상 PASS**. → **잔여 결함 3종은 전부 물리 단계 (fulcrum + Snap) 가 본질 해결자** — 다음 = GUI 물리 검증.
8. 산출물: `Ho_GenWalk_v0ai4.casc` (AI 변형) / `Ho_GenWalk_v0bz3.casc` (BEZIER 대조) — GUI Snap + 육안 비교 대기.
9. 라이선스 주의: 로그 실측 `License end data: 2026-06-12 02:26:19` — 갱신 예정이라 했으나 아직 미반영. **내일 모레 새벽 만료**. (사용자: 본인이 관리 — 추가 언급 불요)

### v0 GUI 물리 단계 결과 (2026-06-10) + v0.2 계획

- Snap 후 게이트 (ai4): G1 98.7%→**61.3%** (물리가 등속 쪽으로 개선, FAIL) / G2 6.5~8.4cm FAIL / G4 pelvis 11.78cm 악화 / **G5 foot_l 12.56 PASS · foot_r 15.24 FAIL — 좌우 비대칭**.
- **사용자 육안 (정밀)**: 연속성 개선 분명. 그러나 물리적 자연스러움 부족 + **오른다리만 절뚝 — 딛은 오른발이 걸어 나갈 때 뒤로 미끄러짐, 왼발은 미끄러짐 없음**. G2/G5 수치와 정확히 일치.
- **진단 [추론, 근거 강]**: ① 소스 = "idle→한 걸음→idle" 단발이라 cycle 키 포즈가 좌우 위상 대칭 아님 ② 키 15/30/45 가 왼발 stance 시작·끝은 잡지만 **오른발 stance 는 키 사이에 걸쳐 고정점 없음** → 등속 COM 전진 ↔ 발 타이밍 불일치 (codex foot-slip 트레이드오프) 가 오른발에서만 발현.
- **GUI 운영 학습**: AutoPhysics 적용 시 frame 91 키 누락 다이얼로그 (Yes = 자동 키 추가, 무해 — 차기 버전에서 마지막 frame 전 layer 키 보장으로 예방) / Snap 후 보조 필터 4종 1회성 안내 (Yes = snap 후 off, 반복 Snap 워크플로우에서 이중 적용 방지).
- **v0.2 계획**: ① 접지 실측 (발 높이/속도) 기반 키 자동 검출 — **stance 는 발마다 최소 2키 (접지 시작+끝) 고정** ② 왼발 반 cycle 키 포즈 → `MirrorTool` (`set_plane`+`mirror_frame`) 미러링으로 오른발 반 cycle 합성 = 구조적 좌우 대칭 cycle ③ 동일 파이프라인 + 게이트에 fulcrum 실측 (`get_fulcrum_points`) 추가. 차후 옵션 = 입력 포즈를 PoseDatabase (정면걷기 36) 로 교체 (§3a 포즈 입력 정합, 보류 트랙 자산 재활용).

### v0.2 사전 측정 + Mirror probe 결과 (2026-06-10 오후 2)

- **[측정확인] 소스 접지 구조** (`probe_contact_detect.py` → `cascadeur_contact_profile.json`): foot_l stance (1,8)+(47,60) / foot_r stance (1,10)+(32,60). **왼발 지지 구간은 ball_l 로 접지** (f12~29 ball y −1.3~0.5, z drift <1.5cm — 힐업 푸시오프 롤). cycle [15,45] = 대칭 1 cycle 아님 — 절뚝임은 키 선정 이전에 소스 위상 구조 문제.
- **[측정확인] 깨끗한 반 cycle = [32,47]** (오른발 평탄 접지 z 105.5~107.3 + 왼발 스윙→착지, COM 47.97cm/15f, 변위 거의 등속).
- **[측정확인] 변위 리타이밍 맵** (사용자 제안 "거리/프레임 조절" 정식화): src f32/36/40/44/47 → 등속 out 0/4.5/8.6/12.4/15.
- **[Failed확정 후보] `MirrorTool.core().mirror_frame()` 헤드리스 3변형 모두 무효과**: ① 전체 573 transforms ② edit 세션 안 호출 (이후 read 세션 크래시, after 측정 실패) ③ main_points 49개 한정 + 저장→재로드 측정 — 전부 위치 불변. 선택(take_selector/Tool_object_id) 기반 전제 추정. GUI 검증 미실시.
- **[측정확인] quasi-cycle 후보 [8,47]**: 양끝 모두 "양발 지지 + 왼발 앞" 동일 토폴로지 (f8 시작 더블서포트 / f47 왼발 착지 직후), COM 130.1cm. 단 **seam 상대 발 위치 갭 L 21cm / R 17cm** (idle 출발 vs 보행 중 차이) — AI+물리 흡수 여부 미검증.
- **다음 수 옵션**: (A) v0.3 = quasi-cycle [8,47] + 변위 리타이밍 + stance 2키 — 자율 즉시 가능, seam 갭 흡수를 게이트로 판정 / (B) GUI 에서 Mirror 수동 1회 검증 후 동작하면 스크립트 통로 재수색 / (C) 수치 미러 (quaternion 컨벤션 자동 탐색) — 구현 리스크 중.

### v0.3 pre-physics 결과 (2026-06-10, 옵션 A 실행)

`gen_walk_v03_pre.py` — quasi-cycle [8,47] / src 키 12개 (stance 핀 포함) / 변위 리타이밍 (out 0,2,5,9,13,18,22,25,29,31,34) / cyc 36f / speed 3.614cm/f / AI 보간 / COM 등속 dense (x/y 변위 역매핑). 산출 `Ho_GenWalk_v03.casc` (109f + close).

- **[측정확인] stance 핀 효과 입증**: ball_l drift 9.4→**1.16cm** (왼발 볼 접지 사실상 고정 — G2 사실상 합격선). G2 의 foot(발목) 지표는 stance 중 힐롤(자연 회전) 을 drift 로 오집계 — **G2 기준점을 ball 로 교정 필요** (게이트 정의 개선 항목).
- 잔존 (물리 단계 흡수 검증 대상): G5 foot_l 21cm/f @f67 1곳 (A→B seam 브리지 압축 점프) / G4 seam 9.97cm / G1 87.3% (pre 측정 한계 — COM = 질량중심 재계산).
- ball_r 22.55cm 는 스윙 경계 오탐 의심 — 게이트 stance 판정 폭 재검토.
- 다음 = GUI 라운드: `gui_load`(v03 대상 갱신) → Snap → `step3_gates`(cyc 36 갱신) + 사용자 육안 (절뚝임 해소 여부가 핵심 판정).

### v0.3 GUI Snap 결과 (2026-06-10) — 사용자 "덜덜 떨림 + 패치워크 느낌" 지적 = 구조 결함 확정

- 게이트: G1 87.3→**315.4% 악화** / G2 foot_r 8.96→17.59 악화 / G4 7.7~10.5 / G5 21.85 잔존. 사용자 육안 = 지속 진동(덜덜) + "물리 생성이 아니라 패치워크" — **정당한 지적으로 인정**.
- **[측정확인+추론] 진동 원인 = 권위 충돌**: 매 frame COM 등속 dense 키 ↔ AutoPhysics 보정이 프레임 단위로 서로 되돌림 (Snap 후 G1 악화가 증거). dense COM 구속 = §6 사다리 "4단을 처음부터 쓰지 않는다" 원칙 위반 — 등속을 생성 전 구속으로 강제해 AI/물리 작업 공간 질식 = 패치워크화.
- **v0.4 설계 (구속 제거)**: 키 12개 (변위 리타이밍 위치 = 위상 정보) + **COM 은 키 frame 만 sparse 앵커** (dense 제거) + 사이 전부 AI+AutoPhysics 생성 (fulcrum 접지) + 등속 미세 보정은 맨 끝 게이트 FAIL 시만 (4단 본래 위치 복귀).
- **v0.4 폐기 → v0.5 직행 (사용자 키 예산 제약 + "패치워크 결론 위반" 지적)**: v0.3 까지의 키 증식 (5→12키/cycle) = 패치워크 회귀 자인. **v0.5 = 키 3개 / 60f 1 cycle** (L콘택트 src f47 / R콘택트 src f31 / L콘택트 닫기, step 51.79cm, COM 3앵커만) + AI 보간 2구간 + AutoPhysics — **본질 판정 실험**: AI+물리가 30f 갭을 걸음으로 채우면 트랙 성립, 못 채우면 Cascadeur 인비트위닝 생성력 한계 확정 (접근 재검토). 스크립트 = `gen_walk_v05_gui.py` + `gen_walk_v05_gates.py` (GUI 세션 일괄).

### v0.5 pre-physics 결과 (2026-06-10) — 키 3개에서 AI fill 부드러움 최초 입증

- **[측정확인] G5 양발 최초 PASS** (foot_l 12.57 / foot_r 9.52 cm/f) — AI 인비트위닝이 30f 갭을 점프 없이 채움. 키 34개 v0.3 보다 우수 = **"키 축소 → 생성 품질 상승" 사용자 논지의 수치 입증**.
- G2 foot_r/ball_r ~16cm 미끄러짐 (의도된 미해결 — stance 핀 배제 설계, fulcrum+물리 몫) / G1 132% (pre 한계).
- 헤드리스 학습 [측정확인]: `print()` 의 비cp949 문자 (—) 가 log_catcher 에서 UnicodeEncodeError 크래시 — `_log` print try/except 가드 필수 (GUI 콘솔은 무관).
- 다음 = GUI 라운드 (gui_load v05 갱신) → Switch+Snap → v05_gates + 육안: **물리 전 재생 (AI fill 인상) 과 Snap 후를 분리 평가** 요청.

### v0.5/v0.6 GUI 판정 + 원인 확정 (2026-06-10 저녁) — 트랙 최초 "물리적으로 자연스럽다" + 결함 2종 수치 확정

- **사용자 육안 (v0.5)**: 시작 1~2f 뒤뚱 제외하면 **"물리적으로 자연스러워 보인다" — 트랙 최초 긍정 판정**. 단 반보 수준으로 짧아 판단 곤란 → v0.6 (3 cycle / 콘택트 7키 / 180f) 연장.
- **사용자 교정 (키 밀도)**: "30f 에 3키는 사실 촘촘한 키" — 본질 = 개수가 아니라 **간격** (§3a G7 재정의: 평균 ≥30f + 생성력 입증 = 간격 40~60f 확대 실험).
- **v0.6 결함 2종 [측정확인]** (사용자 관찰 "걷고-멈추고 3회 + 재출발 시 왼발 30cm+ 미끄러짐" → `diag_v06_profile.py` 3f 간격 전수 측정으로 확정):
  1. **포즈 기하 ↔ 보폭 불일치**: L콘택트 (foot_l rel +33.4 / foot_r −26.2), R콘택트 (foot_r +23.3 / foot_l −47.0) → 왼발 접지 유지에 L→R 구간 COM 전진 **80.4cm 필요** (R→L 은 49.5cm), 지급은 51.79cm → 왼발 −28.6cm 강제 후방 슬라이드 (관찰 30cm 와 일치). **두 소스 포즈가 비대칭이라 균일 보폭이 원리적으로 불가** — 단발 스텝 소스의 한계 재확인.
  2. **저속 카덴스의 물리 귀결**: 평균 1.7cm/f 지시 → 물리가 "빠른 2보 (순간 3.9cm/f) + 정지 (~0)" 해 선택 = stop-and-go. 물리가 아니라 입력 파라미터가 비자연.
- **사용자 결정**: 키 간격 30f 유지 + **"거리를 더 늘려"** (보폭 확대로 속도 상승 — 포즈 기하 요구 80.4cm 방향과 일치).
- **잔여 차단 = 대칭 콘택트 포즈 확보**: steady 소스 casc 부재 (PoseDb SCurve 200f 는 UE .uasset 만 잔존). → **수치 미러 컨벤션 자동 탐색** (MirrorTool 우회): L콘택트 포즈에 후보 부호 조합 (pos x 반전 × quat 성분 부호 4종 × L/R 본 swap) 적용 → 양발 월드 위치 좌우 swap 되는 조합 탐색. 오라클 = 측정 (발 swap 오차 최소). 탐색 스크립트 = `probe_numeric_mirror_search.py` (28 조합, 대기).

### v0.7 — 무미끄러짐 역산 성공 (2026-06-10 저녁 2, 사용자 지시 "역산해서 가장 매끄러운 모션")

- **설계**: 무미끄러짐 거리 = 포즈 기하 강제값 (L→R 80.41cm / R→L 49.49cm) + **시간을 거리 비례 배분** (49f/30f) → 속도 1.641 vs 1.650 cm/f (편차 0.5%, 이론 등속). 키 간격 30~49f (평균 39.5f — 밀도 기준 충족) / 콘택트 7키 / 237f 3 cycle. `gen_walk_v07_gui.py`.
- pre-physics: G5 양발 PASS (12.65/11.53cm/f). 키가 기하 무모순이라 물리가 접지 고정 시 충돌 대상 없음.
- **[측정확인+사용자 육안] "계산대로 발은 안 미끄러지게 되었어"** — 무미끄러짐 역산 실증. v0.6 의 30cm 슬라이드 해소.
- 잔존 한계 (고지됨): 보폭 80/49 좌우 비대칭 = 소스 포즈 비대칭 흔적 — 해소 = 수치 미러 (대칭 포즈 합성) 라운드.

### v0.7~v0.9 — stop-and-go 진범 확정 + 보간 레이어 분리 정답 구조 (2026-06-10 밤)

- v0.7 GUI: 무미끄러짐 성공 but **stop-and-go 완전 잔존** + 재출발 시 양다리 움찔 (포즈 재보정 프레임) — 사용자 육안. Snap 후 G1 129.8%.
- **[측정확인] 변인 분리 (v0.8 LINEAR 단일)**: COM 프로파일 1.39~1.76 연속 (정지 0, G1 19.2%) but **스윙 사망** (G5 2.7~4.3, 발이 안 들리는 모프) → **stop-and-go 진범 = AI 보간의 구간 ease (키에서 속도 0 수렴)** + 스윙 생성은 AI 만 가능 — 두 보간의 역할 상충 확정.
- **[측정확인] v0.9 = 레이어 분리 (`NAVI_INTERP_SPLIT`: COM 레이어 LINEAR + 본 레이어 AI)**: COM 0.94~2.71 연속 (정지 0) + G5 양발 PASS (스윙 생성) — **정답 구조**. 잔존 = 보행 중 속도 진동 ±40% (Snap 다듬기 영역) + G2 10~13cm (fulcrum 몫). 산출 `Ho_GenWalk_v09.casc`.
- 사용자 추측 동의 기록: 보폭 비대칭 (80/49) 은 stop-and-go 가 사라진 심리스 사이클에서 어색해질 것 — **수치 미러 라운드를 P0 경로 정식 단계로 승격**.

### v0.9 GUI 판정 → 가설 기각 + Kimodo 전환 결정 (2026-06-10 밤 2)

- **사용자 육안 (v0.9)**: "좀비보다 이상한 리듬" + 오른손(칼 손) 고정→끌림→이동→고정 반복. **"완전히 잘못된 방식"** 판정.
- **[Failed확정] 가설 기각**: "콘택트 키 + AI 인비트위닝 + AutoPhysics = 걸음 생성" — AI 보간은 범용 포즈 모핑 (ease 내장) 이지 gait 생성기가 아님. v0.5 판정 기준 ("못 채우면 생성력 한계 확정") 발동. 11개 변형 실측 근거.
- 오른손 거동 원인 후보 [추론, 미확정]: ① 키 생성 API = `set_fixed_interpolation_or_key_if_need` (FIXED 보간 키) ② 섹션 보간 변경 66/108 부분 실패 (7개 레이어 기본 보간 잔존 = hold→끌림) ③ 팔 섹션 IK 모드 (손끝 월드 보간 = 핀 현상). 레이어 통제 지식으로 가치 — Cascadeur 마감 도구 활용 시 필요.
- **전략 전환 (사용자 제안 채택)**: **Kimodo (Animatica) 생성 → Cascadeur 물리 보정** 2단 파이프라인. Kimodo = Blender 통합 텍스트→모션 AI, **입력 모델이 P0 와 일치** (키 포즈 hard constraint = 포즈 / Bézier root path = 거리·궤적 / 프롬프트 = 속도), 휴머노이드 클라우드 리타게팅, Apache-2.0 자가호스팅 가능, 30fps 편집 가능 키프레임. 출처: [Kimodo in Blender](https://www.animatica.ai/news/kimodo-in-blender).
- **재사용 자산**: 게이트 G1~G7 / 무미끄러짐 역산 (포즈 기하 검증용) / 헤드리스 측정 인프라 / 액션 ID·GUI 배치 Snap 파이프라인 — 전부 2단계 (Cascadeur 보정) 에 그대로 사용.
- 다음 라운드 = Kimodo 설치/검증 (Blender MCP 호스트 기존 구축 활용): 프롬프트 1건으로 walk 생성 → FBX → 게이트 측정 → Cascadeur Snap → 육안.

### [Failed확정 정정] + 역사 교정 + v1.0 라운드 헌법 (2026-06-11, 사용자)

- **공식 레시피 확인** (NotebookLM — "Using Constraints with AutoPhysics | Cascadeur 2026.1" 영상): **1 pose + 2 keys (같은 포즈, 위치만 차이) → 다리+골반 트랙만 Inbetweening + 상체/팔 Classic 보간+FK behavior + 무기손 Constraint → 마지막 키 위치 이동만으로 8방향 생성 → AutoPhysics (physics character/smooth trajectory/secondary motion) Snap**. Inbetweening 은 이동 거리·시간을 인식해 발걸음을 생성하는 gait 생성기가 맞음.
- **기각 판정 정정**: "AI 보간은 gait 창조 불가" 는 오판 — 우리 v0.5~v0.9 는 콘택트 포즈 교대 배치 (생성 공간 차단) + 전 레이어 일괄 보간 + 팔 FK 미통제 (오른손 핀의 원인) 로 공식 문법을 위반한 구성이었음. Kimodo 전환은 보류 (v1.0 결과 후 재판단).
- **역사 교정 (사용자 증언)**: 팀은 초기에 1pose 2keys 레시피를 **시도했었음** — 그때 절뚝/궤적 이상 결함이 발현 → **중간 키프레임 추가로 강제 보정 (반로직 처방) → 패치워크 오염의 기원**. 즉 결함의 뿌리 = 레시피 자체의 한계, 죄 = 키 추가 처방.
- **v1.0 라운드 헌법 (사용자 요청)**: **키 추가 금지. 레시피 결함은 Cascadeur 로직 내부 레버로만 해결** — ① 거리/시간 비율 역산 (실측 보폭 50~80cm 기반) ② fulcrum 설정 (Enforce/Max Speed) ③ AutoPhysics 필터 조합 ④ 시작 포즈 품질. 산출물 = "레시피 결함 → 로직 내 해법" 매핑 운영 가이드.
- **v1.0 재현 성공 (2026-06-11)**: 2키 (같은 포즈 f1/f61) + 하체 5레이어만 Inbetweening(AI) + 상체 Classic → **G5 스윙 14.5~16.0cm/f = Inbetweening 이 걸음 자가 생성** (기각 판정 뒤집힘 실증). 결함 재현 = foot_r drift 21.6cm. `interval.common = ['fixation', 'ik_fk']` — **상체 FK 설정 통로 확보**. 보간 7레이어 change_section 실패 (본 미보유 레이어 추정).
- **사용자 경험 법칙 (2026-06-11)**: 짧은 거리 "1걸음"은 과거에도 안정 생성. **붕괴는 2걸음+ (루프용 연장) 부터** — 과소결정 (지정 거리/시간 ↔ AI 선호 보폭 부정합 → 어중간한 걸음수를 미끄러짐으로 때움) [추론].
- **P0 달성 경로 확정안**: ① 1걸음 캘리브레이션 (AI 선호 보폭·카덴스 실측) → ② 긴 생성 (6~10걸음, 캘리브레이션 ×N) → ③ 중앙 수확 (steady 구간 위상 정렬 절단 1 cycle) → ④ **3× 기계 복제** (완전 주기성 = Pose Search 요구. X-track cycle 복제 기술 재사용 — 보정 키 추가 아님) → ⑤ AutoPhysics 마감 패스 → ⑥ 게이트 → UE. 수작업 = 포즈 1개 + 뷰포트 검수만.
- 다음 액션: GUI 인스턴스 주입 테스트 (`--run-python-code` 가 열린 인스턴스로 전달되는지 — 성공 시 사용자 수동 콘솔 입력 제거) → ① 캘리브레이션.

### Inbetweening 거동 법칙 실측 (2026-06-11 오전, 주입 자동화 라운드 E1~E6)

- **[측정확인] GUI 인스턴스 주입 성립**: GUI 실행 중 `--run-python-code` = **열린 인스턴스로 코드 전달** (`injected pid=GUI pid` 실증). env 는 주입 코드 안에서 `os.environ` 세팅으로 전달. 사용자 수동 콘솔 입력 불필요 — 전 단계 원격 자동화. (과거 "stale 사고" 의 정체 = 이 전달 동작)
- **[측정확인] Inbetweening 거동 법칙** (idle 포즈 양끝, 같은 포즈 2키): ① **"정지→전이 동작→정지" 문법 고정** — 타임라인 여유는 시작부 idle 패딩 (12~63f) 으로 소모, 천천히 걷기로 환산하지 않음 ② 개시 ~15-18f / 정지 ~8f 는 거의 상수 ③ **활동 구간 보행 종류는 거리·요구속도로 자동 선택** (70cm=빠른걷기 2보 / 200cm=조깅 / 400cm=달리기 / 400cm 단시간=전력질주) ④ **긴 거리에서 steady 달리기 plateau 실존** (long1: f78~108, 9.5±0.7cm/f, 약 3보 — **수확 가능**) ⑤ 짧은-중간 거리는 벨커브 (plateau 없음).
- **[측정확인] `description_for_ai_interpolation` = str 필드, 현 사용 방식으론 무효** (E6 "walking" 지정 → long1 과 바이트 동일). 별도 트리거/메타데이터 추정.
- **미해결**: 순수 "걷기" steady plateau 미달성 — 네트워크가 장거리에서 달리기를 선택. 걷기 후보 통로 = GUI Inbetweening 설정 / AutoPosing 프리셋 / 커뮤니티 워크플로우 조사.
- 실험 자산: `Ho_GenWalk_cal1/long1/e1/e2/e4/e5/e6.casc` + 프로파일 로그 `NaviLog/cascadeur_*_diag.txt`.

### E7~E8 — **연속 걷기 성공 (2026-06-11, P0 핵심 돌파)**

- E7 [측정확인]: 같은 평균속도(2.33cm/f)로 거리 2배 → **걸음 수 2보 고정, 보폭만 134cm로 확장** — 정적 키 2개 사이 전이 어휘 = "idle→약 2보→idle" 고정. 다보 연속 걷기는 어휘 밖.
- **E8 [측정확인] — 혼합 키 구성으로 6보 연속 걷기 달성**: `idle@0 → L콘택트@80cm(f31) → L콘택트@160cm(f61) → idle@240cm(f91)` (콘택트 간격 = 1 gait cycle, 80cm/30f). 결과 = **COM f6~f87 연속 이동 (2.2~4.1cm/f 자연 진동, 정지 0) + 6보 (보폭 60~80cm) + 중간 키 무정지 통과 + stance drift L 1.4 / R 0.5cm (무미끄러짐 수준)**. 생성기 = `gen_walk_v2_gui.py` (혼합 키 `NAVI_KEYS` JSON). 산출 `Ho_GenWalk_e8.casc`.
- **성공 문법**: 중간 키 = 보행 콘택트 포즈 (1 cycle 간격) → 각 구간이 네트워크 전이 어휘 안 + 키 자세가 "보행 중"이라 정지 이유 소멸. 키 간격 30f 예산 정확 준수. 임의 길이 확장 = 콘택트 키 반복 (`idle→C→C→...→C→idle`).
- 다음: 사용자 육안 → Snap+게이트 → **루프 수확 = 중간 구간 f31~61 (콘택트→콘택트 1 cycle) 3× 복제** = P0 산출 단위.

### E9~E13 — 중간 키 구성 스윕 (2026-06-11 오전~낮, 사용자 데스크탑 복귀 육안 + 원격 영상 채널 확보)

- **원격 검수 채널 [측정확인]**: `RenderToFile.take_image` (ToolsManager 직접, editor 아님) 프레임 루프 + OpenCV 조립 = mp4 전송 성립 (`e8_walk.mp4` 전송). **`play_to_video_file` 주입 = GUI hard-kill [Failed확정]** (인스턴스 사망, abnormal termination).
- **E8 육안 (사용자)**: 완전 멈춤 없음 (등속까진 아님) / 보폭 차 살짝 거슬림 / **물리 자연성은 최대 개선**. Snap 후 pelvis 수직 진폭 **5.1cm = 자연 보행 통계 (4~5cm) 정합** [측정확인].
- **E9 [Failed확정] 패싱 포즈 중간 키**: 디딤발 맥락 없는 미끄러짐 + 보폭 편차 3배 — **키 = 발자국 앵커가 본 문법의 본질**, 발자국 정보 없는 포즈 키는 네트워크 발자국 배치를 방임 → 패싱/스윙 포즈 중간 키 금지.
- **E10 [Failed확정] COM LINEAR**: 무미끄러짐 + 수평 등속 달성했으나 **pelvis 수직 등락 소멸 = 펜싱 글라이드** (사용자 물리 비판: 실보행 골반 진폭 4~5cm/걸음당 1회, double support 최저). 프레임 등속 추구 = 과교정 — **P0 "정규화 속도" = cycle 평균의 일정 (Pose Search 요구) 이지 프레임 등속 아님** 으로 해석 확정. E8 의 속도 진동 (2.2~4.1, 콘택트 최저) = 역진자 자연 서명.
- **E11 (E8+Snap) 육안**: 엉거주춤 잔존 — 손 높이 고정 (상체 Classic = 팔 동결) + 정지 직전 자세 (f47) 강제 통과가 원인 [추론].
- **E12 [Failed확정] 하체만 중간 키**: 키 프레임 포즈 자체 손상 (스크린샷) — **부분 키잉 = 리그/맥락 일관성 파괴** (하체 = 보행 자세, 상체 = 양끝 보간값의 이질 조합 + 팔 트랙 Inbetweening 이 다리와 분리 작동). **키는 전신으로** 확정.
- **E13 (대기)**: 전신 키 + 중간 포즈 f31 (보행 관통형, 정지 직전 f47 탈피) + 상체 Classic→**AI** (cycle 당 1회 같은 위상 키라 주기성 보존 + 키 사이 팔 스윙 생성 공간).

### E13~E18 — 3변수 방정식 완전해 도달 (2026-06-11 낮)

- E13/E14: f31 단일 포즈 (S=70.6) — **사용자 정식화 채택: "보폭·거리·시간 3변수는 하나 확정 후 나머지 역산"**. 대칭 조건 D=2S=141 인데 **숨은 제약 발견 [측정확인]: cycle 당 발 스윙 거리 = D ≤ 자연 한계 (~110-120cm)** 초과 시 네트워크가 키 계약 파기 (E8 D=78 은 수학 그대로 존중 59/19, E14 D=141 은 파기 28/113 — 2D 스윕 16점도 전 영역 파기 패턴으로 가설 지지). → f31 (2S=141) 로는 대칭 불가 확정.
- E15~E17 (f47, S=59.6, D=119.2): 거의 존중 영역이나 **보폭 72/44 고착** — 원인 [측정확인]: f47 의 R 발은 "토오프 직전 뒷발"이라 키 순간 항상 공중 → **L 체인만 핀, R 체인 자유** (네트워크 선호 ~40-47cm 착지). D1 보정 2회 무효 (자유 체인은 목표가 이동).
- **미러 포즈 시도**: `MirrorTool.Mirror on current frame`/`Planes.YZ` 등 4 액션 ID 유효 확인 (공식 문서+오라클) 하나 주입 호출 효과 0, GUI 수동도 **본체 미반영 (무기 프롭만 미러)** — 리그 좌우 페어링 문제 추정, 디버깅 보류. 상체 칼 그립 문제는 "미러 하체 + 원본 상체 + spine_01 보정식 (q' = inv(q_pelvis_mir)·q_pelvis_orig·q_spine_orig)" 합성안 설계됨 (미사용 보류).
- **E18 [측정확인] — 해법: 소스 양 콘택트 (f47 L / f31 R) 교대 키잉 = 양 체인 핀**: 무미끄러짐 역산 구간 전진 49.5/80.4cm + 시간 비례 19f/31f (등속 2.6cm/f). **실측 보폭 71.4/66.5/60.5/67.1/63.5 — 편차 28→±5cm (5.6배 개선), 예측 (70.3/59.6) 정합. 드리프트 전파 소멸.** 산출 `Ho_GenWalk_e18.casc` (162f). 잔존 비대칭 ~10cm = 두 소스 포즈의 S 차이 (59.6/70.6) — 완전 대칭은 미러 페어 확보 시.
- 다음: 사용자 육안 (E18) → Snap → **수확 = L콘택트→L콘택트 1 cycle (129.9cm/50f) 3× 복제** → P0 산출 단위 → UE 임포트.

### E18~E20 + 미러 종결 (2026-06-11 오후)

- **E18 [측정확인] 구간 전진 배정 오류 (사용자 발견)**: L→R/R→L 전진량을 서로 바꿔 배치 — 키 f50 왼발이 f31 대비 30.9cm 후퇴 배치 = 미끄럼/깡총의 직접 원인. 보폭 수치가 그럴듯했던 건 네트워크가 모순 키를 평균화한 허상.
- E19 (배정 교정): 수직 등락 5.3cm (물리 전, 자연 범위) ✓. 육안 = "굉장히 미묘한 절뚝" (보폭 70.3/59.6 = 10.7cm 차) + 첫 키 거리 과소.
- **E20 [Failed확정] f33 R콘택트 페어**: 종이 위 보폭 대칭 (60.6/59.6) 이지만 **f33 의 왼발 = 완전 공중 (ball_l y5.5) → 접지 앵커 상실** → 왼발 후퇴 + 깡총 악화. 교훈: **콘택트 키 포즈는 trailing 발 (ball 포함) 접지가 필수 조건** — f31 (ball_l y1.8) 이 소스 내 유일 건전 R콘택트.
- **깡총 인과 확정 (사용자 가설 채택)**: 보간 미끄럼 → fulcrum Max Speed 위반 → 공중 판정 → 탄도 해 = 깡총. FulcrumPoint behaviour API 접근 실패 (`get_behaviour_by_name(foot,'FulcrumPoint')` null).
- **[Failed확정] GUI 미러 — 3차 시도 전부 본체 무반응** (Point controller mode + Mirror Pelvis Position + Planes YZ 까지 교정 후에도). 공식 전제 (디폴트 포즈 대칭 T/A-pose + 시선 +Z) 중 리그 측 위반 추정. 미러 페어 확보는 리그 재검증 후속 라운드로 이관.
- **확정 결정**: E19 구성으로 수직 관통 진행 (Snap → L→L cycle 수확 → 3× 복제 → UE). 잔여 절뚝 10.7cm = v1.1 개선 backlog (미러 페어 or 포즈 미세 수정).

### E19 Snap 재발 + 사용자 핵심 통찰 2건 + E22 (2026-06-11 오후 2)

- E19+Snap: **노골적 stop-and-go 재발** (한 걸음-멈춤-오른발 깡총 반복). 깡총 = 보간 미끄럼 → fulcrum Max Speed 위반 → 탄도 판정 (사용자 가설 확정). 처방 후보 = 소스 파일에 fulcrum Max Speed 5→10 수동 설정 (영구 상속) — FulcrumPoint behaviour API 는 null (미노출).
- **[사용자 통찰 1] 보폭 산수의 주종 역전**: "무작정 교차 배치가 아니라 보폭을 계산해 배치하라" → 균등 보폭 Δ 로 발자국 체인을 먼저 설계하면 **각 콘택트 포즈가 자기 stance 만큼의 Δ 를 강제** (f47→59.6 vs f31→70.3 모순 노출). 포즈 키잉의 한계 공식화. 대안 = **v3 발자국 우선 생성기** (`gen_walk_v3_gui.py` — foot/ball MainPoint 를 계산된 발자국에 착지/이탈 2회 키잉 = stance 수학 핀, 보폭 자유 지정) 작성 — 1차 실행 무로그 침묵 실패 (디버깅 보류).
- **[측정확인] 골반 요 비대칭** (사용자 통찰 — 골반 회전도 보폭 계산에 포함): 힙라인 요 f0=45.0° / f31=13.1° / f47=41.2° — **콘택트 페어 간 28.1° 비대칭** (대칭 보행은 μ±θ 교대). 고관절 전진 기여 차 ~3.8cm + cycle 마다 28° 비틀림 운동 잠복. v3.1 에서 μ±θ 키잉 예정.
- **[사용자 통찰 2 — 결정적] Start/End 포즈 금지 룰**: f47 = 정지 직전 착지 = **제동용 무게중심** → 키로 넣으면 반드시 멈춤. R측 f31 (진행 중) 은 건전. **콘택트 키 포즈 자격 조건 확립**: ① trailing 발 (ball) 접지 ② **무게중심 진행 중 (Start/End 계열 금지)** ③ stance 스윙 한계 내 ④ 골반 요 대칭. = 차후 포즈 발주/미러 제작 체크리스트.
- **E22**: f45 (L 막 착지 + COM 진행 중, S=55.4) + f31 페어. 전진 81.6/44.1, 24f/24f 균등, 예측 보폭 70.3/55.4. 육안 대기.

### v3a — 발자국 우선 생성기 가동 + 세션 마감 (2026-06-11 오후 3)

- **사용자 룰 최종 강조 (하드 룰 승격)**: "왼발 앞 포즈를 Start/End 포즈로 키 잡으면 반드시 stop-and-go" — 엄격 적용 시 f45 (E22) 도 제동 초입이라 부적격. **이 소스에는 적격 L앞 포즈가 부재** → 포즈 키 접근 자체를 중단.
- **v3a 생성 성공** (`gen_walk_v3_gui.py`): 발 IK 포인트 (foot/ball MainPoint) 를 계산된 발자국에 착지·이탈 2점 키잉 (stance 수학 핀) + pelvis/COM 균등 sparse + 상체 양끝만 + AI 보간. **균등 보폭 65cm/20f, 콘택트 포즈 키 0개 = Start/End 오염 원천 배제.** 산출 = `Ho_GenWalk_v3a.casc` (149f). **사용자 육안 판정 대기** (세션 종료 시점).
- **[측정확인] 주입 환경 함정 — GUI os.environ 잔존**: 이전 주입의 `NAVI_LOG`/`NAVI_OUT` 이 다음 주입에 상속 → v3 1~3차 "침묵 실패" 의 정체 = e22 경로로 로그/출력이 들어간 것 (E22 산출물 덮어씀 — 재생성 가능). **룰: 주입마다 사용 env 전수 명시 설정.** + 모달 다이얼로그 열림 중엔 주입 실행 보류됨.
- 차기: v3a 판정 → (양호) v3.1 골반 요 ±θ 교대 키잉 (골반 박스 회전 probe 필요) + 소스 fulcrum Max Speed 5→10 수동 1회 (영구 상속) → Snap → cycle 수확 3× 복제 → 게이트 → UE / (미흡) 무릎 DirectionPoint 키잉 보강 검토.

### v3 정체 규명 — rig_not_a_dag 커밋 롤백 + 검증 가드 체계 (2026-06-11 오후 4)

- **v3a "61f 한걸음 사본" 의 정체 [측정확인]**: 저장 실패가 아니라 **edit 커밋 시 `RuntimeError: rig_not_a_dag` 로 편집 전체가 조용히 롤백** (편집 콜백 안에서는 size=150 정상 → 커밋 직후 61 회귀). 에러는 Python 측 완전 침묵 — **GUI event_log (`%LOCALAPPDATA%\Nekki Limited\Cascadeur\logs\cascadeur_log.log`) 가 단일 검출 채널**.
- **[측정확인] rig_not_a_dag 법칙 (이분 탐색 11회)**: **권위 채널 혼합 키잉 = 커밋 롤백** — 포인트 global + COM ✗ (foot+COM, pelvis+COM) / 포인트 global + 본 local ✗ (v3h, edit 도중 동기 발생) / **단일 채널은 안전** — 포인트끼리 ✓ (foot+ball, foot+pelvis, 전 51포인트) / 본끼리+COM ✓ (v2/E8 전례) / COM 단독 ✓.
- **검증 가드 3종 신설 (기준: "커밋 생존 ≠ 품질, 저장 호출 성공 ≠ 저장")**: ① 저장 검증 = copy 직후 해시 보관 → save 후 해시 불변이면 abort (**mtime 검증 무효** — 생성기 copy2 가 항상 갱신) ② anim_size 커밋 후 재측정 — 미확장 시 abort ③ rig_not_a_dag 는 GUI 로그 grep 으로 확정.
- **[Failed확정] v3 발자국-온리 트랙 폐기**: 콘택트에 발 4점+골반만 키 = **E12 "키는 전신으로" 위반의 코드 레벨 재현** — `set_fixed_interpolation_or_key_if_need` 는 **레이어 단위 키 생성이라 그 순간 레이어 내 전 오브젝트의 (무의미한 중간) 평가값이 키로 베이크**됨. 부분 키잉 = "발만 맞고 나머지는 쓰레기 스냅샷"인 전신 키. 사용자 발견 (키프레임 포즈 자체 붕괴) 로 확정.

### v4 — 미러 페어 전신 본 키 + 쿼터니언/권위 채널 학습 (2026-06-11 저녁)

- 수치 미러 탐색 가동 (`probe_numeric_mirror_search.py` f31 대상, 28 조합 + Quaternion ctor 순서 sanity: wxyz 재현 오차 0.05cm). 균일 부호 반전 (pos x반전 + quat (w,x) 반전) 채택 → **[Failed확정] 전후 미러 결함 (사용자 발견)**: 좌우가 아니라 **관절 앞뒤가 반전**. 원인 = 오라클이 사지 말단 "위치"만 채점 — 시상면 포즈는 전후 반전을 위치로 구분 불가 + MetaHuman L/R 본 로컬 프레임은 반사가 아닌 180° 회전 관계라 균일 부호 반전 부적합.
- FK 계층 합성 미러 (체인 합성 → root 프레임 반사 conjugation → local 역산, 규약 독립) 구현 → **예측은 정확 (knee swap +19.9/+2.5) 인데 씬 실측은 무릎 후방 꺾임** [측정확인] → **포인트 = Cascadeur 권위 채널 확정**: 본 local 키를 넣어도 autoposing 이 포인트에서 몸을 재구성 (v0.9 오른손 핀과 동근원). 무릎 방향 결정자 = `calf_MainPoint` 위치 (미키잉 = stale 힌트 → IK 가 반대 해 선택).
- **쿼터니언 반구 정렬 기준 신설**: q ≡ −q (동일 회전) — 시간순 키 배치 시 본마다 직전 키 quat 과 내적 음수면 부호 반전. 미반영 시 보간이 장축 (먼 길) 회전으로 코르크스크류 (v4a 키 사이 기괴 포즈 = f60 실측, 키 자체는 직립 정상).
- COM 키 + 본 키 동시 사용 시 계획 대비 COM 적자 선형 누적 (−3.6cm/스텝) — 두 권위의 절충 산물 [측정확인].

### v5 — 포인트 클라우드 전신 키 = 본 라운드 정답 구조 (2026-06-11 저녁~밤)

- **구조 기준 (왜 더 이상 안 무너지는가)**: 전체 포인트 클라우드 (49개) 를 매 키 frame 에 통째로 키잉 — ① **미러 = 위치 x반전 + L/R 이름 swap = 기하 자명, 전후 반전이 원천적으로 불가능** (쿼터니언/프레임 규약 무관) ② 무릎 방향 = `calf_MainPoint` 데이터로 직접 박힘 ③ 전신 키 (E12) — 부분 키잉의 쓰레기 베이크 없음 ④ 포인트 단일 채널 = rig_not_a_dag 안전 ⑤ COM/본 키 미사용 — 권위 충돌 없음.
- **v5a [측정확인]**: 발자국 계획-실측 오차 0.0~0.1cm / 플랜트 발 드리프트 0 / 무릎 굽힘 R콘택트 (L+2.5/R+19.9) ↔ L콘택트 (L+19.9/R+2.5) 정확 swap / 콘택트 포즈 높이 균일 (head 138.7/pelvis 84.6). **사용자 판정: "가능성이 보인다" — stop-and-go 소멸 + 발 무미끄럼 + pelvis 비강제 3박자 최초 동시 달성.** 잔존 = 좌우 뒤뚱 (힙 ±13.1° / 숄더 ±27.1° 같은 위상 풀스윙 — 풀미러의 구조적 산물, 사용자 진단).
- **v5b 토르소 HOLD [측정확인]**: 사용자 기준 — **"칼 든 보행 = 골반·상체가 일정 각도 회전된 상태를 기준점 (μ) 으로 고정하고, 그 위에서 블렌딩된 듯이 다리만 스윙"**. 구현 = 다리 (calf/foot/ball) 포인트만 미러, 골반·상체·팔·칼 포인트는 원본 스탠스 유지 → 요 스윙 숄더 54.2°→0° / 힙 26.2°→2.7°, 골반 x 고정. 발자국 오차 ≤0.5 / 드리프트 ≤1.3cm 유지.
- **v5c/v5d**: 속도 = 보폭 (80cm, 포즈 기하 강제값) 유지 + 스텝 시간 30→22→20f (2.67→4.0cm/f) / **팔 FK** = hand/lowerarm/upperarm/Weapon 포인트 레이어 섹션 `interval.common.ik_fk = IkFk.FK` (Classic+FK — 공식 레시피 "상체 Classic + FK behavior" 정합, 손이 월드 핀 대신 어깨를 따라 흐름). 사용자 판정 (v5c): "지적한 단점들이 개선되면서 이전 좋았던 점들 유지".

### 판정 기준 모음 (사용자 정립 — 본 라운드 개선이 누적된 원천)

문제가 재발하지 않고 차츰 개선된 것은 아래 기준들이 매 결정의 가드가 되었기 때문. 차기 라운드에서도 동일 적용.

1. **키프레임 자격**: 키에 들어가는 포즈는 반드시 **검증된 실제 전신 포즈**. 위치 몇 개만 찍고 나머지를 키 생성 부수효과에 맡기는 방식 금지 (E12 의 코드 레벨 확장).
2. **무게중심 4점 프로토콜**: 왼발·오른발·pelvis 3점 삼각형 중심 대비 COM 의 앞뒤 쏠림 판정 + 그 위 헤드 위치가 추가 변수. 골반 높이는 판단 입력값이되, 높이 등락 자체를 교정 대상으로 삼지 않는다.
3. **위상 맥락 판정**: 무게중심이 안정적일수록 정지에 가까운 포즈. 내딛기 = 앞쏠림 / **토오프 = 매우 뒤 COM 을 운동 에너지가 전방으로 밀어주는 순간 (뒤에 있어도 동적)** / 부적격은 "정지 평형으로 수렴하는 구성" 뿐 — 위치 스냅샷 단독 판정 금지.
4. **보폭이 설계의 주인**: 보폭·거리·시간 3변수는 하나 확정 후 역산. 발자국 체인 먼저 설계 + 플랜트 발 불변 앵커.
5. **출렁임 후처리 추적 금지**: 균등 보폭 + 균등 무게중심 전진이 키프레임 포즈에 내장되면 사이 구간은 AI/물리 몫. 골반 궤적을 직접 교정하려 들지 않는다.
6. **토르소 기준점 고정**: 한 손 무기 보행은 골반·상체 요를 μ 로 고정하고 다리만 교대 — 풀미러 (±θ 풀스윙) 금지.
7. **측정 선행 보고**: 커밋 생존/저장 성공 ≠ 품질. 매 생성 직후 발자국 정합·무릎 굽힘 부호·요 진폭·포즈 높이를 측정해 수치 첨부 없이 "수정됨/양호" 보고 금지.
8. **소스 포즈 품질 × 정합 간격 = 전체 품질 상한 (사용자 정립, 2026-06-11 밤)**: 키프레임의 원천인 소스 포즈 품질이 충분히 높고, 그 포즈에 **딱 맞는 간격 (보폭 = 포즈 실측 stance / 스텝 시간 = 소스 실측 스트라이크 간격)** 으로 궤적에 배치해야 전체 모션 품질이 높아진다. 보간/물리는 이를 증폭할 뿐 소스 결함을 교정하지 못함. 따름정리 — ① 포즈 안정성이 떨어지면 로코모션 품질도 동반 하락 (v8 사례) ② T_STEP 을 COM 속도로 역산하면 과대 산정 (COM 스텝 전진 ≠ 발 간격) — 반드시 실측 스트라이크 간격 사용.

### 운영 함정 추가분 (2026-06-11 오후~밤, 재발 방지 가드 포함)

- **[측정확인] f31 평가 세션 변동 (3회 재현)**: 같은 파일 같은 frame 의 포즈 평가가 GUI 세션 누적 상태 (물리 토글 잔존/탭 조작/직전 로드) 에 따라 변동 (102.9/22.8 ↔ 105.0/34.7). **가드 = 캡처 무결성 게이트** — 생성기가 canon (footR z=102.9 / footL z=22.8 / pelvis y=84.6, fresh 세션 2회 반복으로 확립) ±1cm 이탈 시 즉시 abort. 의심 시 GUI 재시작 후 재실행.
- **주입 유실 패턴**: GUI 재시작 직후·연속 배치 중 산발 드롭 — **로그 파일 미생성으로 식별** (스크립트 첫 줄이 로그 생성이므로), 단순 재주입으로 해소.
- **주입 코드에 큰따옴표 금지**: PowerShell 네이티브 인자 전달이 내부 `"` 를 벗겨냄 (`pts["head"]` → `pts[head]` NameError). 작은따옴표/변수 분리로 작성.
- **GUI 기동 인자로 물리 ON 저장 파일 열기 금지**: AutoPhysics 상태로 저장된 산출물을 시작 파일로 열면 세션 평가 오염 의심 (v4b Δ80.0 오측정 정황).
- pycsc `edit` 는 콜백 예외를 **전파하지 않음** — 콜백 내부 try/except + traceback 로깅 + state 플래그 패턴 필수 (v3 생성기 패턴).

### v7 — L키 생략 자동 생성 돌파 + 파이프라인 v1 확립 (2026-06-11 밤)

- **경위**: 수치 미러 L포즈의 본질 한계 (사용자: "오른발 내딛기 베이스 수치 계산이라 어떻게 해도 어색") → 물리 기반 L포즈 채취 시도 2종 실패 — ① 조건부 연속 생성 (idle→f31→idle): 디딤발 핀 부재로 stance 제어 불가 (1차 105cm 과대 / 2차 58.7cm 과소 + 디딤발 20cm 셔플) [측정확인] ② Snap 주입을 ghost 미준비 상태에서 호출 → **GUI 크래시** ("No working Autophysics" + c10 스택) [Failed확정 — Switch→수렴 대기→Snap 순서면 전자동 안전].
- **돌파 (사용자 제안)**: **L콘택트가 있어야 할 거리·키프레임을 의도적으로 비우고 자동 생성에 위임** — R콘택트 클라우드만 1 cycle 간격 키잉 (`NAVI_SKIP_L`). E8 성공 문법 (같은 쪽 콘택트 반복) 의 클라우드판.
- **[측정확인] v7a**: 두 갭 모두에서 L 내딛기 자가 생성 — 착지 타이밍 정확 (f41/f81), 착지 위치 −7.1/−7.4cm 일관 (= 네트워크 선호 stance ~73cm 실존), plant 드리프트 1.9cm, 디딤발 크리프 +5~6cm (양쪽 R 키가 구속), COM 연속. Snap 후: 늦은 미끄럼 의심 구간 = 토오프 (y=11.6) 로 흡수 확인, 골반 수직 등락 84.6↔92.0 (자연 진폭대). **사용자 판정: "키프레임 최소화로 생성이 더 자연스러워졌다" — 키 축소 → 생성 품질 상승 법칙의 구조 레벨 재입증 (L키 0개).**

### 파이프라인 v1 정리 (2026-06-11 — 사용자 "바라던 파이프라인에 근접" 시점 고정)

입력물 = 소스 casc 1개 (idle + 적격 R콘택트 포즈 1개). 단계:

0. **환경**: GUI 클린 기동 (물리 ON 저장 파일 기동 금지) / 주입 env 전수 명시 / 큰따옴표 금지 / 로그 미생성 = 주입 유실 → 재주입.
1. **포즈 자격**: 콘택트 4조건 (trailing ball 접지 / 무게중심 진행 중 — 4점 프로토콜 + 위상 맥락 / 스윙 한계 / 요 = μ 기준점) + 캡처 무결성 게이트 (canon ±1cm).
2. **발자국 산수**: Δ = 포즈 stance 실측, 플랜트 발 불변 앵커 역산, T 로 속도 (현행 80cm/20f).
3. **키 배치**: 포인트 클라우드 단일 채널 — idle → R 클라우드 (1 cycle 간격, **L 자리 생략**) → idle. 전신 49포인트 통째 / COM·본 키 금지 / 보간 = 하체 AI + 상체 Classic + 팔 Classic+FK / 저장·커밋 가드.
4. **생성+물리**: AI 가 갭에서 L 자가 생성 (양쪽 R 조건화) → Switch → 수렴 대기 (`Autophysics core finished`) → Snap → 저장.
5. **자동 측정**: 발자국 정합 / 드리프트 / COM 등속 / 무릎 부호 / 요 진폭 / 골반 등락 — 수치 없이 "양호" 보고 금지.
6. **사용자 육안 게이트**.
7. **수확→제품화 (잔여)**: R→R 1 cycle (f21~f61, 40f/160cm) → 3× 복제 → seam → 게이트 → FBX → UE PathAware.

기각 경로 (실측 사유): 본 local 키 (autoposing 재구성에 무력) / 부분 포인트 키 (쓰레기 베이크) / 수치 미러 L포즈 (전후 미러 + 리그 재솔브 + "수치 계산 = 어색" 본질) / 혼합 채널 (rig_not_a_dag). 퀄리티 잔여 = 그리드 80 vs 선호 stance ~73 조정 / Start-Loop-End 분리 / 수확~UE 자동화 / 8방향·속도 변형 양산 (공식 레시피).

산출물 현황: `Ho_GenWalk_v7a.casc` (Snap 적용, 126f) = 파이프라인 v1 1호 산출물. 생성기 = `gen_walk_v5_gui.py` (`NAVI_SKIP_L=1`).

### v8~v9 — 신규 소스 사이클 + 검증 로직 3종 완성 + FBX 확보 (2026-06-11 밤 ~ 06-12 새벽, 파이프라인 v1.1 확정)

- **소스 재생성 트랙**: 사용자 진단 "소스 포즈 안정성 = 로코모션 품질 상한" → 보폭 축소판 한걸음 재생성 스윕. [측정확인] **거리·시간 → 보폭 결합 법칙**: 네트워크 보폭 선택은 평균 속도를 따라 계단식 (D130/T65→62 / D130/T50→70 / D115/T50→57.7 / D119/T50→60.2). 프레임 예산 = 보폭·카덴스 비례 산정 (idle 패딩 상수 ~19f).
- **[측정확인] 팔 전방 서지의 정체와 해법**: 생성 모션의 양손이 idle 대비 +15~19cm 전방 돌출 (개시 가속 예비 어휘). 시간 스윕 (T42~58) 으로는 바닥 ~15cm — 제거 불가. **해법 = 소스 생성 단계 팔 FK 잠금** (`ik_fk=IkFk.FK`, hand/lowerarm/upperarm 레이어): 드리프트 16.4→8.8cm (−46%), 하체 생성 무영향. 잔여는 어깨 동반 이동 (자연 성분). 그래프트 (소스 팔 궤적 위치 이식) 는 [Failed확정] — 매 frame 절대 핀 = 꼭두각시 + 리샘플 스터터. **수치 짜깁기 < 네트워크 생성 + FK 구속.**
- **[측정확인] 템포 산정 오류 교정**: T_STEP 을 COM 속도로 역산하면 과대 (COM 스텝 전진 46cm ≠ 발 간격 57.7cm) → 30% 저속 강제 = 좀비 보행 재현 (v8b). **규칙: T_STEP = 소스 실측 스트라이크 간격.**
- **상반신 idle 이식**: R콘택트 키의 상체 포인트 31개를 start 포즈에서 pelvis 상대 좌표로 교체 (`NAVI_UPPER_FROM_IDLE`) — 칼 스탠스 기준점 (μ) 이 키에 직접 들어감. 하체·골반·thigh 는 콘택트 포즈 유지.
- **검증 로직 3종 정착 (사용자 지시 — 조정 시행착오를 로직으로 흡수)**:
  1. **보폭 페어링**: 갭 L착지 자동 검출 → `L보폭 = 2Δ − 포즈 롤 상수(57.5)` 관계식 실측 검증 (v9a +2.6 / v9b +5.8 / v9c +8.8 — 공식 오차 ≤0.3cm). 원하는 L/R 비율에서 Δ 역산 가능
  2. **타이밍 페어링**: R키→L착지→R키 frame 간격 측정 — 반사이클 대칭 판정. 그리드는 실측 L스텝 시간 기반
  3. **steady 수렴 게이트**: [측정확인] 개시 과도 ~3 cycle 후 완전 대칭 plateau (v9f: 16/12→15/13→**14/14, 14/14**, L착지 간격 균일 ±0.4cm). **생성 길이 = 과도 3 cycle + 수확 창 ≥2 cycle (N_STEPS≥9~11), 수확은 항상 후반 steady 구간**
- **v1.1 확정 파라미터** (사용자 "완벽" 판정, v9e/v9f): 소스 = `Ho_StepGen_D119_FK.casc` (D119/T50, 팔 FK 잠금, R콘택트 f31) / Δ=66 / T_STEP=14 / `UPPER_FROM_IDLE=1` / `ARM_FK=1` / `SKIP_L=1` / BACK_PLANT=15.8 / canon footR 77.1·footL 26.1. 산출 = `Ho_GenWalk_v9f.casc` (175f, 11스텝 ~7.8m, Snap 적용) + **FBX export 성공 검증** (`FbxSceneLoader.export_fbx_scene(scene_view, path)` — `Ho_GenWalk_v9f.fbx` 9.1MB).
- **8방향 일반화 설계 합의**: 발자국·클라우드 산수의 z-스칼라 → 방향 벡터 d̂(θ) 일반화 + 방향별 상수 (Δ_θ/T_θ/롤상수_θ) 재실측 + 측면 발교차 자격 항목 + 회전 전진은 원호 발자국. 차기 라운드.
- 운영 추가분: Snap 자동화 안전 시퀀스 = **Switch → GUI 로그 `Autophysics core finished` 수렴 확인 → Snap** (ghost 미준비 Snap 호출 = GUI 크래시 [Failed확정]) / 주입 위임 게이트 = pid probe (stale 파일 삭제 후) / 도구 카탈로그 확보 (`FixFootTool`·`TrajectoryTool` = 차후 디테일 라운드 자산, AutoPhysics 필터는 API 미노출 — GUI Physics settings 수동) / Cascadeur 라이선스 만료 2026-06-12 02:26 인지 하에 FBX 우선 확보.

### 측면 (DIR=90) — 비대칭 격자 확립 = 8방향 일반화 실증 1호 (2026-06-12)

8방향 설계 합의 ("방향별 상수 Δ_θ/T_θ/롤상수_θ 재실측") 의 첫 실증. 소스 = `Ho_StepGen_Side90.casc` (v2 생성기 idle 2키 D115/T50 DIR=90, R콘택트 f36 자격 PASS — trailing L ball 접지 + COM 진행 +4.6~5.1cm/f + 힙라인 μ_side=+54°).

- **[측정확인] 측면 = 리드-팔로우 비대칭 기하 (전방과 격자 문법이 다름)**: R콘택트 순간 trailing L 은 R−57.2 (stance) 인데, L 의 자연 착지는 **직전 R+37.4 (follow — 추월 크로스/오픈 스텝)**. 정합 사이클 = follow + stance = **94.6cm/cycle** — 전방의 "2×stance 균등 격자" 를 이식하면 R-to-R 이 114.4 로 20cm 과대.
- **[Failed확정] 측면 균등 격자 (side_v1)**: 균등 Δ=57.2 격자 = AI 가 매 갭에서 "키의 trailing −57.2 ↔ 자연 follow +37.4" 모순을 절충 → 연속 보행이 아니라 이산 스텝 (사용자: "걷는 게 아니라 스텝한다"). **격자 상수는 방향별 실측 필수 — 전방 상수 무변형 이식 금지.**
- **[Failed확정] 즉흥 처방 2건 (매뉴얼 미참조 사고, 재발 방지 기록)**: ① 장거리 idle 2키 소스 (D230/T100) — E7 어휘 함정 그대로 재발 (idle 패딩 ~54f + L발 228cm 크래밍, COM 등속 부재) ② SKIP_L=0 양 콘택트 키잉 — 기각된 미러 L 포즈 재주입 + 키 밀도 헌법 위반 (키 5→10개). **양산 라운드는 본 dev-plan 을 먼저 Read 후 설계** (memory `feedback_cascadeur-gasp-locomotion-manual-canon` 정착).
- **해법 = `NAVI_SPACING_PAIR` 비대칭 격자** (`gen_walk_v5_gui.py` 확장): 발자국 체인을 [L자리 = 직전 R + follow / R자리 = L + stance] 교대 전진으로 산수. 빈 값 = 균등 (전방 θ=0 회귀 무영향). 키 문법은 v1.1 그대로 (SKIP_L=1 / 전신 클라우드 / idle 양끝 / UPPER_FROM_IDLE / ARM_FK).
- **[측정확인] side_v3 게이트 (Snap 후)**: 보폭 페어링 5갭 전부 L−R = 37.2~37.5 vs 37.4 (오차 ≤0.2cm) / steady 수렴 L착지 간격 94.5~94.9 (±0.4cm 균일 — v9f 합격 기준 동일 충족, **즉시 수렴**) / COM mean 5.81 std 0.72 (CV 0.12, 정지 0f) / 발 점프(>40) 0 / 골반 진폭 5.5cm (자연 대역). 잔존 = R plant 드리프트 f73 9.1cm 1곳 (전방 1.9 대비 높음) + AI 의 L착지 타이밍 = R+10f (격자 가정 8f 대비 +2f — steady 균일하므로 무해, 격자 상수 반영 후보).
- **사용자 육안 판정: "start/end 노이즈는 있지만 loop 구간 아주 양호"** — 수확은 후반 steady 구간만 (기존 원칙) + start/end 노이즈는 Start/Stop 별도 에셋 라운드 과제.
- **방향별 소스→격자 상수 절차 (양산 표준)**: ① 방향별 한걸음 소스 생성 (v2, idle 2키) ② R콘택트 자격 4조건 검사 ③ **stance (R−L) / follow (L착지−R플랜트) / 스트라이크 간격 실측** ④ `SPACING_PAIR=[follow, stance]` + T_STEP=실측 간격으로 v5 빌드 ⑤ 페어링·steady 게이트 → 육안. 산출 = `Ho_GenWalk_side_v3.casc` (121f, 11스텝 ~5.6m, Snap 적용).

### 가이드 키 + 무키 갭 생성 — G7 생성력 실험 완료, 양산 문법 승격 (2026-06-12, 사용자 가설 실증)

사용자 가설: "사이클 반복 시퀀스에서 중간 반복 키 2~3개를 빼고 생성하면 중간 구간이 물리적으로 더 자연스럽지 않을까" — §3a G7 "간격 40~60f 확대 = 생성력 입증 실험" 의 실행이자, 키 축소→품질 상승 법칙 (v0.5 / v7 SKIP_L) 의 cycle 단위 확장.

- **설계 (side_v4, 한 변인)**: side_v3 전 파라미터 동일 + 중간 R키 2개 (f41/f57) 생략 (`NAVI_SKIP_MID`) → 무키 갭 f25→f73 = **48f (격자 3 cycle)**. 발자국 체인은 유지 (측정 기준선).
- **[측정확인] 네트워크의 발자국 재기획**: 격자 상정 5착지 (L215.5/R272.7/L310.1/R367.3/L404.7) 대신 **자체 3착지 (L248.4 / R319.3 / L404.0)** — 같은 COM 속도 (5.80cm/f) 를 보폭 94.6→**140~156cm / 24f cycle** 의 더 큰 걸음으로 재분배 (네트워크 선호 측면 stride 실측). **경계 재진입 −0.7cm** (다음 R키의 stance 구속을 한 걸음 전 자체 정렬) — 키 구간↔무키 구간 이음새 모순 없음.
- **[측정확인] 무키 착지가 키 핀보다 깨끗**: 갭 내 plateau 크리프 ≤0.3cm/f (10f+ 유지) vs 키 구간 R plant 드리프트 최대 9.1cm (v3 f73) — "키 강제 위치 ↔ 물리 선호 위치 충돌 = 드리프트 원인" 가설 지지. COM std 0.78 (v3 0.72 동급) / 점프 0 / 스윙 피크 17~18cm/f.
- **사용자 육안: "완전 성공"** — "start/end 즈음 앞뒤로 가이드 모션 + 중간 키 제거, 적정 거리·시간 간격 확보 → 포즈 컨셉 거의 유사 + 물리적으로 아주 자연스러운 움직임" (사용자 정식화). **키의 역할 재정의 = 가이드 (어디로/얼마나) / 보행 방법은 물리 몫.**
- **양산 문법 승격**: 행 표준 = **양끝 가이드 cycle (키) + 중간 무키 갭**. 키 밀도 측면 실측 — 6키/121f (평균 ~22f, 최대 갭 48f) vs v3 8키.
- **수확 함의 (잔여 검증)**: 갭 자체생성 cadence (24f) ≠ 키 구간 cadence (16f) — loop 수확은 **갭 중앙 자체 cycle 에서** 해야 하며 steady ≥2 cycle 확보엔 갭 추가 확장 (예: 5 cycle 갭) 필요. 또는 네트워크 선호 stride (~150/24f) 를 격자 상수로 역채택하는 방향 — 차기 결정. → **아래 v5/v6 에서 해소: "넓은 갭 1개" 기각, "선호 격자 위 적정 갭 반복" 채택.**

### 무키 갭 폭 상한 + 선호 격자 재격자 — 보정 완결 (2026-06-12, 사용자 지적 → v5/v6)

사용자 관찰: "선호 보폭으로 수차례 반복되다 보니 이동 거리 오차가 누적 — 마지막 연결 보폭 차가 커진다" — v4 실측 정합 (갭 283.8cm ≠ 선호 149.1 정수배 → 첫 연결 걸음 127.6 압축, 중간 155.6 대비 28cm 잔차).

- **[Failed확정] v5 — 넓은 갭 1개 (4 cycle / 96f) 재격자**: 갭 거리·시간을 선호 cycle 정수배 (4×149.1cm / 4×24f) 로 맞췄으나 **cadence 표류** — 갭 내 R stride 120→158→178→140 (랜덤워크), COM std 0.78→1.99, 골반 진폭 6.2→9.8. **무키 갭 폭 상한 실존: 2 cycle (48f) 은 선호 리듬 균일 유지, 4 cycle (96f) 은 중간 앵커 부재로 표류.** 누적 오차의 본체.
- **[측정확인+육안] v6 — 보정 최종형: "선호 격자 위 적정 갭 반복"**: 갭은 검증 폭 2 cycle (48f) 유지 + 중간 가이드 키를 선호 격자 (2×S_pref=298.2cm 간격) 위에 배치 → 오차가 누적될 길이 자체를 차단. 스케줄 = 시작 가이드 (f9/f25, 포즈 격자) → 무키 48f → R@f73@476.3 → 무키 48f → R@f121@774.5 → 끝 가이드 R@f137 (+94.6/16f) → idle. **사용자 판정: "이론대로 잘 동작한다. 중간 loop cycle 완성도가 더욱 높아졌어."**
- **양산 문법 최종형 (측면 기준, 8방향 일반화 대상)**: ⓪ 방향별 목표 속도 = 전진 실측 × GASP 속도 비율 (세트 정합 룰 — 단일 출처 = GASP 양산 plan §2, 소스 거리·시간부터 적용) ① 방향 소스 → 포즈 상수 (stance/follow/스트라이크) 실측 ② 1차 빌드 (포즈 격자, v3) → 무키 갭에서 **선호 cycle (S_pref/T_pref) 실측** ③ 2차 빌드 = 시작·끝 가이드 (포즈 격자) + 중간 가이드 키를 선호 격자 위에 + 무키 갭 2 cycle 반복 ④ Snap → 게이트 → 육안 ⑤ **속도 수렴 판정 — 산출 loop 실측 속도가 목표 대비 과속/과저속이면 ⓪~① (소스 D/T 재조절 → 포즈 재생성) 회귀, 수렴까지 이터레이션** (단일 출처 = GASP 양산 plan §2). **오케스트레이터의 행 표준 = 2-pass (실측 재격자) + 속도 수렴 닫힌 루프.** (측면 실증물 v3~v6 은 속도 비율 미적용 — 문법 검증용)
- 잔무: v6 Snap 적용 직전 GUI 종료 (12:20, exit 0) — 디스크 v6 = 생성+물리 ON 상태 (Snap 미베이크). 차기 세션에서 재기동 → 수렴 → Snap → 저장 1회 필요.

### 무키 갭 문법의 적용 영역 한정 + 키 매 사이클 앵커 (2026-06-12 오후, 측면 재캘리브레이션 라운드)

- **[측정확인] 회전 모드 영역 발견**: 와이드 측면 (보폭 142cm strafe) 의 무키 갭에서 네트워크가 몸을 이동 방향으로 돌리는 **회전 보행 모드**로 탈출 (힙라인 요 −30~−61° dip, 극단 330° 범위). 미세 파라미터 재롤 무효 — 확률 아닌 물리 선호 (사람도 측면 142cm 크로스는 몸을 돌리고 싶어지는 영역). **무키 갭 문법은 회전 선호 영역 밖 (전방 / 좁은 측면) 에서만 유효** — 영역 안에서는 **키 매 사이클 (페이싱 앵커)** 이 표준. 키 간격 = 1 cycle (34f) 이면 키 예산 (평균 ≥30f) 준수.
- **[Failed확정] 덜그럭 다듬기 시도 2종**: ① 물리 재정련 패스 (Snap 산출물 재Switch→재Snap) = 보정 0 (이미 물리 정합 — G6 의 실증) ② 중간 키 하체 전용 (상체 무키 흐름) = 상체 무앵커 폭주 (head 가속 6배). **전신 클라우드 키 유지** (E12 의 변형 우회까지 차단 확인). 정식 다듬기 채널 = GUI Snap 보조 필터 (Smooth Trajectory — API 미노출, 수동 1클릭).
- **[측정확인] 스케일 보간 재격자 레버**: 격자 강제 (왜곡) 산출물이라도 네트워크가 발명한 리듬을 "보폭 ×α / 템포 ×β" 로 스케일 재격자하면 수용됨 (보폭 189 거대걸음 → ×0.75/×1.33 → 보폭 142 정상 교대 보행) — 강제와 자연 사이 합의점 탐색의 일반 레버.
- 측면 Walk 행 확정 사양·이터레이션 전체 기록 = GASP 양산 plan §4 (단일 출처).

### 잔여 작업 (차기 라운드)

1. cycle 수확 자동화 (steady 구간 R→R 추출 → 3× 복제 → seam) — 라이선스 갱신 후
2. UE 임포트 + Pose Search 게이트 (FBX 확보분으로 라이선스 무관 진행 가능)
3. 8방향 확장 (생성기 방향 벡터 파라미터화)
4. 상체 디테일 라운드 (FixFootTool/TrajectoryTool/Physics settings 필터 활용 검토)
5. 실험 산출물 정리 (D:\CascadeurTest 의 v3~v9 실험 casc + bis/bi/c 계열 — v9f/소스/FBX 제외 일괄 삭제 대기)

### 노트북 환경 파이프라인 v1.1 재구축 + 신규 소스 검증 (2026-06-12)

데스크탑 검증 코드 부재 환경 (노트북, 스크립트는 gitignore 라 미공유) 에서 dev-plan 기록만으로 파이프라인 v1.1 을 재구축 — **설계 기록의 재현성 검증 라운드를 겸함**. 스크립트 16종+ 신규 작성, 단일 출처 = [Automation README](../../Scripts/AnimationPipeline/Cascadeur/Automation/2026-06-12-walkgen-rnd/README.md) (실행 규약 / 환경 차이 / 인덱스). 공유 위치 정착 — `Scripts/AnimationPipeline/Cascadeur/Automation/{날짜}-{주제}/` 서브폴더 규약 (R&D/작성자 단위 분리, 커밋 대상).

- **[측정확인] v1.1 신규 소스 재현 성공**: 외부 애님셋 (`AS_M_Combat_Walk_Loop_F`) 을 Ho 리그에 얹은 포즈 2개 (f0 R콘택트 + f10 idle) 로 생성 — 1차 산출부터 stop-and-go 0 / 접지 drift ≤1.0 / **반대발 (L, 키 0개) 보폭 자가 대칭 62.0/60.4 (목표 61.2)** / 리듬 30f 균일. SKIP 문법은 좌우 대칭 (L콘택트 소스 = R 생략) 으로도 성립 확인.
- **콘택트 자격 4조건 첫 실전 적용**: 1차 포즈 (출발 가속 구간 출신, 조건 ② 경계) 통과 / 2차 포즈 stance 104cm = 조건 ③ 위반 검출 → 사용자 수정 (앞발 후퇴, 61.2cm) 후 PASS — 체크리스트가 발주/수정 가이드로 동작함을 실증.
- **[측정확인] 신규 룰 — 발자국 기준 정렬**: 콘택트·idle 포즈의 월드 위치 차이 (57cm, 원본 루프의 다른 위상에서 수확) 가 "클라우드 원위치 + i×D" 배치에서 첫 스텝 187.7cm (3배 과대) = 출발 덜걱으로 발현. **첫 콘택트 키 뒷발 ball = idle 발 중심 + Δ** 정렬로 해소 (첫 스텝 62.0 정확) — 포즈 수확 위치 무관화. _001 은 두 포즈가 우연히 같은 자리라 잠복했던 결함.
- **[측정확인] 신규 함정 — 레이어 분류는 이름 기준 (포인트 prefix 금지)**: 본 리그는 Torso 레이어에 upperarm 포인트 동거 → prefix 분류가 Torso 전체 (쇄골·흉추·목 10포인트) 를 FK 로 오적용 → **FK/IK junction 에서 체간 +20cm/1f 점프** (f143). 레이어 이름 기준 (FK = Arm/Hand/Weapon 한정) 교정으로 증폭 해소 (+2.1°).
- **[측정확인] AI 보간 골반 회전 채널 단발 불연속**: 교정 후 잔존 점프의 근원 = pelvis_AdditionalPoint (골반 방향 표지) 의 y 가 1프레임에 −1.1cm = **골반 회전 −17.7°/1f @f143** — 211f 전 구간에서 유일, 키/섹션 경계 무관 (레이어 구조 전수 조회로 확인) = 네트워크 추론 단발 아티팩트. 대응 = 수확 창 회피 + **"골반 회전 연속성" 게이트 신설** (육안이 잡고 게이트가 못 잡은 항목의 역기록 — §3a 게이트 강화 루프 실사례). 부수 발견: 칼집 (pelvis 자식 + 긴 지렛대) 이 골반 회전 불연속의 민감한 육안 표시기.
- **캘리브레이션 신방법**: 소스 포즈가 기존 루프 출신이면 **T_STEP 을 원본 루프 실측 스트라이크 간격** (본 건 15f, 편차 ±1f) 으로 — 1걸음 캘리브레이션 생성 단계 대체. Δ 는 기존대로 포즈 ball 갭.
- **[측정확인] 환경 (머신/버전) 차이 6건** — 상세·우회는 README 단일 출처: ① 포인트 did 집합 `run_update` 불가 (flat_map 에러) — 키잉은 run_update 없이 성립 ② `dsm.save_scene_as` 완전 무동작 → **`scene_view.save(path)`** ③ **탭 닫기 (`remove_application_scene`) 주입 = GUI 프로세스 즉사 [Failed확정]** ④ modify 커밋 후 DataId 핸들 무효화 (재조회 필수) ⑤ 길이 확장 = `set_section(Section(), last, layer)` + `fit_animation_size_by_layers` ⑥ Point Transform 은 global_position 만 유효 (4월 "Point 접근 불가" 기록은 현 리그/버전에서 해소).
- **운영 함정 재발 1건 (자기 관찰)**: "주입 env 잔존" 함정 (기록 존재) 을 실제 재발 — 진단 프로브가 이전 주입의 `NAVI_TORSO_LOAD` 를 상속해 구버전 파일을 측정. 가드 = 매 주입 부트스트랩에서 env 명시 설정/클리어 의무화 (README 실행 규약 승격).
- 산출물: `Ho_GenWalk_NB_v2_06.casc` (211f, 발자국 정렬 + 레이어 분류 교정판) + `_05_snap` 계열. fail-notes/success-notes 등재 대상 표기 — ③ 은 [Failed확정], ②⑤ 및 발자국 정렬·레이어 이름 분류는 성공 패턴. **실제 등재는 데스크탑 미커밋 노트 파일과 합류 시** (본 머신에서 신규 생성 시 포크 위험).
- 잔여 (차기): v2_06 Snap → 골반 회전 연속성 게이트 구현 → steady 깨끗한 cycle 수확 (f143 cycle 회피) → 3× 복제 → seam → FBX → UE. 장기 잔여는 상단 "잔여 작업" 절과 동일.

## 8. 기록 원칙 (사용자 지시, 2026-06-10)

발견 사항은 등급을 붙여 **본 dev-plan + 시행착오 문서 양쪽**에 기록한다.

- 등급: `[측정확인]` (실측/파일·라인 근거) / `[추론]` (가설, 검증 전) / `[Failed확정]` (재현 조건과 원인이 확정된 실패).
- `[Failed확정]` → [cascadeur-rnd-fail-notes.md](../cascadeur-rnd-fail-notes.md) 에 증상/가설/최종 원인/재시도 금지 vs 조건부 재검토 명시.
- 확정 성공 패턴 → [cascadeur-rnd-success-notes.md](../cascadeur-rnd-success-notes.md).
- 본 dev-plan 은 round 진행에 따라 §실증 절을 누적 갱신한다.
