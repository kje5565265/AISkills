# Cascadeur 해결 솔루션 레지스트리 (재도출 금지)

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../cascadeur-rnd-tracks.md)

> Record type: append-only registry of SOLVED problems. 단일 진실원(index).
>
> **최종 목표: 산출물(FBX)이 아니라 "오차 없는 정확한 생산 공정" 자체다.** 이 레지스트리 + 스크립트 + 게이트가 그 공정의 단일 진실원이며, 공정의 모든 단계는 결정론적 · 검증된 사실 · 게이트 통과여야 한다(추정·guess-and-check 금지). FBX는 공정이 작동한다는 증거일 뿐.
>
> 원칙: 여기 등재된 문제는 **이미 해결됨**이다. 추측-확인(guess-and-check)으로 다시 도출하지 않는다.
> 작업(특히 모션 생성·Cascadeur 스크립팅) 시작 전 **반드시 이 문서를 먼저 확인**한다 — `CLAUDE.md` "솔루션 우선 / 재시도 금지" 참조.
> 새 문제를 해결하면 **즉시 1행 등재 + 실행 가능한 산출물 경로**를 남긴다(휘발성 스크립트로 두지 않는다).

## 등재 표준 (구체적 방법 필수)

각 항목은 **개념이 아니라 실행 가능한 구체적 방법**을 담는다: 정확한 명령 / API 호출 / action ID / 파라미터 / 프레임 / 스크립트 경로 / 실행 순서. "X가 필요하다" 같은 개념만 적은 항목은 `[개념만 — 방법 미추출]`로 표시하고, 그 구체적 방법을 추출하기 전까지 신뢰·사용하지 않는다. 개념만 기록하면 시행착오가 재발한다(2026-06-25 교훈).

| 날짜 | 작성자 | 내용 |
|---|---|---|
| 2026-06-25 | 사용자 / Claude | 신설. S01~S03 등재 (헤드리스 실행 / 전방 보행 생성 / 콘택트 수확). 생성기 유실·재도출 사고 재발 방지 |

## 파이프라인 설계 원칙 = 역산 (backward derivation)

각 랭크의 생산 파이프라인은 **최종 산출물에서 역산**해 설계한다. "이 산출물을 생산하려면 직전에 무엇이 있어야 하는가?"를 재귀적으로 물어, **유일한 인간 입력(애니메이터 베이스 정지 포즈)에 도달하면 종료.** 그 역순이 실행 파이프라인.

예 — 8방향 strafe loop:
1. strafe 루프 ← 이동 중 핵심 콘택트 포즈 (루프는 이걸로 빌드/정련)
2. 콘택트 포즈 ← 각 방향 이동 모션 생성 후 **수확** (제1원리: 정지 포즈로 직접 생산 불가)
3. 이동 모션 ← 베이스 정지 포즈를 **한걸음 거리(D) + 적정 속도 프레임(T)**에 배치 → 물리 생성
4. 베이스 정지 포즈 ← **인간 입력 (김용식 FBX → 조남영 지정)** = 재귀 종료, 유일한 수작업

불변식: ① **입력 에셋은 둘** — (A) 베이스 정지 포즈(애니메이터 김용식 FBX, 스타일 씨앗) + (B) **트래젝토리**(이동 의도: 방향·거리·속도·곡선; 입력 방식 = 데이터 주입 / 베지어 / 구두→Claude가 Cascadeur 입력). 그 외 전부 생성+수확. 트래젝토리는 **생성 단계의 방향·거리·속도 + 수렴 루프 목표값**을 공급(repo 통로: `inject_trajectory_keys.py` 데이터 / `create_follow_curve_hook_com_key.py` 베지어 / COM 키 직접; 데이터원 = `UE_Sequence_Trajectory/`·GASP). 긴장: 트래젝토리=원하는 속도(desired) ↔ 무미끄러짐 D=포즈 기하 강제(forced) → 수렴 루프가 "목표 속도를 내는 포즈 생성"으로 화해. ② 루프 포즈는 authoring 아님(제1원리) ③ 각 단계는 직전 산출물 소비(부트스트랩) ④ 각 단계는 결정론적·게이트·스크립트(오차 없는 공정). 새 랭크 작업 시작 = 이 역산으로 파이프라인부터 도출.

**빠진 디테일 채우기(필수):** 사용자가 적은 과정은 골격이며 생략된 디테일이 있다. **생성/선택 자유도가 있는 단계마다** (역산 결정론 앵커 → 시뮬 사전 게이트 → 육안 사후 검증 → 수렴 루프)를 붙여 시행착오 오차를 공정 안에서 체계적으로 줄인다. 이 빠진 디테일은 내가 역산으로 도출해 채운다(예: 2단계 반복 간격·이동 거리 수렴 → S02 참조). 현재 채워야 할 후보: 1단계 소스 D-T 캘리브레이션 범위 / 3단계 fulcrum·필터 파라미터 / 4단계 정련 키 제거 위치·갭 폭 / 5단계 수확 창 위상 정렬·복제 이음매.

**우선순위 = 역산 의존성 그래프 위에서 결정 (위상정렬은 제약, 우선순위 아님):** 역산 재귀는 두 곳에서 종료 — (a) 인간 입력(베이스 포즈 + 트래젝토리), (b) **이미 상위 우선순위에서 생산된 포즈**(수확 재사용). 전 산출물을 역산하면 의존성 그래프가 나온다. ⚠️ **위상정렬 자체는 "실행 가능 순서(precedence)"일 뿐 우선순위가 아니다** — "X의 입력이 있어야 X를 만든다"는 선행 제약이지 "X를 먼저 해야 한다"가 아니다(2026-06-25 조남영 교정). 위상정렬을 우선순위로 등치하면 두 결함: ① **부분순서** — 같은 깊이 노드를 정렬 못 함(8방향 × 게이트 × 스탠스 소스가 전부 의존성-0로 평평) ② **breadth-first 편향** — 층별로 다 만들고 다음 층, 이는 "전방 1줄 공정 먼저 완성"([[goal-is-the-exact-process-not-fbx]]) critical-path와 충돌.

**그래프 엣지는 두 종류 (둘째가 빠져 있었음 — 2026-06-25 추가):**
- **(b-1) 데이터/수확 엣지:** 산출물을 *소비*. 예) strafe 루프 ← 콘택트 포즈 수확.
- **(b-2) 검증/진단 엣지:** 공유 입력(베이스 포즈)을 *검증*. 소비는 안 하지만, 게이트 통과 전 fan-out 금지. **이 엣지가 진짜 1순위를 결정한다.**

**1순위 = 전방 전진(Forward Walk) = 베이스 포즈 검증 게이트:** 한 스탠스의 rank-1 소스 전부가 **단 하나의 입력(그 스탠스 베이스 포즈)을 공유**하는데, 베이스 포즈의 "적절함"은 **미검증 가정**이다(정지 상태로는 좋은 씨앗인지 알 수 없음). 나쁜 씨앗이면 거기서 생산한 8방향 × 게이트 전부가 결함을 상속한다. 전방 전진 사이클이 잘 도는지 = **베이스 포즈가 적절한지 판단하는 기준**이므로, 전방 전진은 공유 루트에 대한 **fail-fast 진단 게이트**다. 따라서: ① 1순위 = 전방 Walk 전진(Proto1 스탠스)에 S02 5단계 공정 전체 통과 → 베이스 포즈를 *가정 → 검증된 사실*로 전환 ② **viewport 통과(조남영, [[cascadeur-viewport-90pct-ue-deferred]]) 전까지 같은 스탠스의 다른 방향/게이트 양산 금지**(나쁜 씨앗 양산 차단) ③ 실패 = 베이스 포즈 수정 → 재검증 → 그 전엔 fan-out 안 함 ④ 통과 후 breadth fan-out. 스탠스별 별도 생산(2026-06-25 확정)이므로 **스탠스마다 자기 전방 전진 게이트가 1순위**.

**외생 우선순위 축 (역산 산물 아님 — 명시):** 위상정렬 제약 + 검증 게이트로도 안 정해지는 동치류는 **그래프 밖 기준**으로 정렬한다 — 게이트 순서 `Walk→Run→Sprint`(세트 블렌딩 정합), 스탠스 순서 `Proto1=Sheathed+Guard`. 이것들을 "역산이 도출했다"고 위장하지 않는다.

**부차 — 그래프 정확성 경고:** 위상정렬의 정확성은 (b-1) 수확 재사용 엣지가 옳다는 데 의존한다(어떤 타깃이 어떤 포즈를 소비하는지). 이 엣지는 타깃 행 확정 전까지 미검증이므로, 타깃 행 작업 시 **추정이 아니라 GASP 메타로 사실 확정**한다([[2026-06-25-cbt-locomotion-target-asset-sheet]] §4).

종합: 공정 설계와 우선순위는 한 과정이되, **위상정렬 = 합법 순서 집합(제약)** / **우선순위 = 그 안에서 (1순위) 공유 루트 검증 critical-path(전방 전진) → (이후) breadth, 외생 축(게이트·스탠스)이 동치류 정렬**. 단일 공정을 고립 설계하지 말고, 역산으로 그래프(두 엣지 타입)를 짜 우선순위와 각 공정을 동시에 도출한다.

## 파이프라인 확정 기준 (Claude 실행 전제 + Codex 교차검토, 2026-06-26)

**전제: 이 파이프라인은 Claude가 실행한다.** 기계적 5단계는 전부 Claude 도구(헤드리스 `--run-python-code` + 결정론 스크립트 + 열린 GUI 인스턴스 주입)로 실행 가능해야 하고, **유일한 인간 접점 = 조남영의 viewport 품질 판정 + GUI 인스턴스 1개 띄워두기**. 인간은 "작업"이 아니라 "판정"만.

**확정 ≠ 1슬라이스 통과, ≠ 729 전수** (Codex 교차검토 정정 — 전방 Walk 1슬라이스로 공정 일반화를 증명한다는 건 과신). 확정 = **공정 변종 클래스(family × gait-class × stance × 모드[yaw/curved/foot])마다 대표 1개를 게이트 통과 + 재실행 결정론.** 변종 내 나머지는 파라미터 반복.

**게이트 사다리 (근원 → 위):**
1. **[근원] 실행 프로브** — fresh 베이스에서 `ik_fk` 설정 + fulcrum 설정 + AutoPhysics 구동(GUI 주입)을 Claude가 통과. (로드·저장·구조덤프는 S01로 검증된 *신뢰 도구*라 재증명 안 함 — 프로브 미지수 = 이 3종 write/drive뿐.) **안 닫히면 하위 전부 "수동 실험".**
2. **스탠스별 베이스 게이트** — Neutral 전방Walk, Guard 전방Walk 각각 S02 5단계 + viewport. 전방 Walk = 베이스 포즈 fail-fast 1번. **Guard는 Neutral에서 검증 전이 안 됨**(별도 베이스·상체·무기·constraint).
3. **L0 breadth** — Neutral 14 Walk Loop + Run/Sprint Loop + IdleLoop, Guard Walk Loop.
4. **L1 family별 조립 게이트** — From/To 콘택트·foot·yaw·곡선·idle 의존 **행단위 확정**.
5. **L1x** — 소스·타깃 gait Loop 완료 후에만.
6. **batch fan-out**.

**★ 전 단계 관통 품질 메커니즘 = 느슨한 하네스([[quality-via-loose-harness-not-forcing]]):** 게이트·앵커는 강제가 아니라 **물리 자동생성(AI inbetweening)·자동보간(AutoPhysics) 자유도를 최대 보장하며 장력을 조였다 푸는** 것. hard 앵커 = 무미끄러짐 D·트래젝토리뿐. 레버 = 키밀도(적을수록 자유)·`ik_fk`/ARM_FK·fulcrum·필터. 수렴 = 키 추가(패치워크) 아니라 레버 조절, 방향 판정 viewport. 의심 시 더 푸는 쪽(자유 우선), 엉뚱할 때만 조인다. → 실행 프로브 ①②③의 진짜 성공 기준도 "한 값 설정"이 아니라 "**레버를 읽고/쓸 수 있어 수렴 루프가 조였다 풀 수 있다**".

## S01. 헤드리스 Cascadeur 실행 [해결됨]

- 호출: `cascadeur.exe --run-python-code "exec(open(r'<script>', encoding='utf-8').read())"`
- PowerShell 절차: 좀비 kill → `Start-Job { param($e,$c) & $e --run-python-code $c }`(비차단) → 출력/로그 파일 **mtime 폴링**.
- **금지**: `Start-Process -ArgumentList`로 코드 인자 전달 — 공백 때문에 인자가 쪼개져 **실행 자체가 안 됨**(이번 사고). 반드시 호출 연산자 `&`로 단일 문자열 인자 전달.
- 파일 정리는 파이썬 스크립트가 자체 수행(PowerShell `Remove-Item`은 "C:\Program" 경로 오탐으로 샌드박스 차단됨).
- 진단 오라클: `C:\Users\c\AppData\Local\Nekki Limited\Cascadeur\logs\cascadeur_log.log` tail.
- **AutoPhysics(Switch/Snap)는 GUI 전용** — 헤드리스 불가(presenter/visibleFramesInterval, Probe B1). 헤드리스는 키 배치/측정/수확만.
- 검증 산출물: `Local/Scripts/inspect_casc_structure.py`(구조 덤프), `Local/Scripts/gen_rank1_step_source.py`(키 배치).

## S02. 전방 한걸음 소스 + 전방 보행 = 해결됨 (추측 재구축 금지)

> **구체적 생산 방법** (2026-06-25, dev-plan v0~v1 실증 + AutoPhysics 매뉴얼 §2/§5/§8에서 추출. 공식 레시피 "Using Constraints with AutoPhysics" + 팀 실증 E8/E18/v1.0/정련. `작성자 조남영 확인 대기`.)
>
> **공정 제1원리 (불변):** 정지 포즈(idle/standing)로는 루프 사이클(보행) 콘택트 포즈를 **바로 생산할 수 없다.** 루프 콘택트는 연속 보행의 역학(속도 연속성·체중 이동·trailing ball 푸시오프·COM 통과)을 담는데 정지 포즈엔 그게 0이기 때문. 루프 콘택트는 정지 포즈를 *입력 씨앗*으로 한 **물리 생성 → 수확 → 정련**으로만 얻는다(부트스트랩). 정지 포즈를 보행 키로 직접 박는 것 = v1 실패의 근본 원인 = 김재우 트랙 "정지 포즈 색인+스티칭" 실패와 동일 병(이음매 속도 불연속).
>
> **1단계 — 1걸음 캘리브레이션(소스):** 같은 포즈를 frame 0·T에 2키, 위치만 전진 D 차이(idle→2보→idle 어휘). 레이어 분리 = 다리+골반 트랙 **Inbetweening(AI)** / 상체·팔 **Classic 보간 + FK behavior**(`interval.common`에 `'ik_fk'`) / 무기 손 **Constraint**. ← 이 FK가 ARM_FK(팔이 AI/IK로 안 풀려 휘청 방지). D를 바꿔 AI 선호 보폭·카덴스 실측.
>
> **2단계 — 연속 걷기(혼합 키, E8 성공 문법):** `idle@0 → 콘택트@D(f31) → 콘택트@2D(f61) → … → idle`, 중간 키 = **보행 콘택트 포즈, 1 gait cycle 간격(예 80cm/30f)**. 필수 가드: ① 키는 **전신**(부분 키잉=리그 붕괴 E12) ② **콘택트 키만, 패싱/스윙 중간 키 금지**(발자국 앵커 상실 E9) ③ 콘택트 포즈는 **trailing 발(ball 포함) 접지 필수**(공중이면 깡총 E20) ④ 양 콘택트(L/R) 교대 키=양 발 핀(보폭 편차 ±5cm E18) ⑤ **무미끄러짐 역산**(구간 전진=포즈 기하 강제값, 시간=거리 비례) ⑥ **키 추가로 결함 보정 금지**(패치워크 기원) — 결함은 로직 레버로만.
>   ‣ **반복 간격(`T_cycle`)·이동 거리(`D_cycle`) 수렴 sub-process(필수 — 퀄리티 민감, 빠지면 시행착오 지점):** `D_cycle` = 무미끄러짐 역산값(수확 포즈 기하 강제, 자유 아님) / `T_cycle` = 목표 속도 역산 + 세트 공통 주기 고정 → **시뮬 사전 게이트**(보폭 페어링·stance drift·steady 편차 ±5%·jerk, AutoPhysics 전 컷) → AutoPhysics+**육안**(viewport) → 실패 시 `(T,D)`/소스 D-T 재조절 재생성(속도 수렴 이터레이션). 추측 아님 — 앵커+시뮬+육안 수렴.
>
> **3단계 — AutoPhysics:** **fulcrum** 발 포인트 **Max Speed 5~10 또는 Enforce**(제자리 보행→미인식→점프 방지, 03-autophysics §2/§8 — **v1 실패 직접 원인**). 필터 = Physics Corrector + Smooth Trajectory + Secondary Motion(LB=40 / damping K=0.4 / 우팔 free — config `secmotion_cfg/damp_cfg/freearm_cfg.txt`). 적용 = `call_action("AutoPhysicsTool.Switch Auto Physics")` → 고스트 대기 → `…Snap to Auto Physics`. **GUI 인스턴스가 열려 있으면 `--run-python-code`가 그 인스턴스로 주입**됨(dev-plan 2026-06-11) → 헤드리스 AutoPhysics 제약 우회.
>
> **4단계 — 정련 패스(★ 퀄리티 결정, 2026-06-12. v9f엔 없어서 저품질):** ① 중간 키 1개 제거(무키 갭 2 cycle) → 물리가 steady 자연 콘택트 자가생성 ② 갭 중앙 콘택트를 접지 이벤트(자격 4조건)로 채취=정련 포즈 ③ 정련 포즈로 전 키 재빌드. 근거: 무키 착지 크리프 ≤0.3cm/f vs 키 핀 드리프트 9.1cm.
>
> **5단계 — 수확·복제·마감:** steady 1 cycle 위상 정렬 절단 → **3× 기계 복제**(Pose Search 주기성) → AutoPhysics 마감 → 게이트 → UE.
>   ‣ **Loop 출력 요건(조남영 2026-06-26):** Loop 에셋 = **거의 동일한 모션이 최소 3 cycle 반복되는 데이터**라야 Motion Matching이 Loop로 구동한다(MM이 주기성 이용). 따라서 1-step source(idle→2보→idle)나 단일 step은 **Loop이 아니다.** Loop 생산 = 연속 steady 걷기(2단계, 다중 cycle) → AutoPhysics → steady 1 cycle 추출(`extract_subcycle_from_casc.py` 위상 절단) → **3× 복제** → ~3 cycle 근동일 모션. 이 stage 2·5를 거치지 않으면 cycle=0이라 Loop 아님.
>   ‣ **★ 왜 5+ cycle을 만들어 "중간"을 수확하는가 (정규 프로세스 근거, 조남영 2026-06-28 — 빠져 있던 필수 디테일):** 연속 걷기의 **시작·끝 전환 cycle(1,2 가속 / 마지막 감속)은 관성 처리(AutoPhysics 물리 보정) 때문에 상체가 앞뒤로 흔들리는 게 일반적**이다(심하진 않아도 항상 발생 — 정상 물리, 고칠 결함 아님). 등속 steady에 도달한 **중간 cycle만 깨끗**하다. 그래서 공정은: **① 5+ cycle 연속 걷기 생성**(중간에 깨끗한 구간이 존재하도록 충분히 길게) → **② 가장 깨끗한 중간 cycle 구간 식별**(stride 균일·상체 흔들림 최소, 수치는 참고·**판정은 viewport**) → **③ 그 구간에만 정련**(stage 4) → **④ 정련 완벽 viewport 확인** → **⑤ 해당 구간 베이크** → **⑥ steady 1 cycle 추출 + 3× 복제**로 3+ cycle 근동일 Loop → **⑦ UE5 Pose Search DB(PSD)용 FBX export**. 전환 cycle을 고치려 하지 말고 **버리고 중간만 수확**하는 게 핵심(전환 흔들림은 모든 물리 보행에 내재). cycle 길이 식별 = `probe_cycle_uniformity.py`(footprint frame range·stride 균일도).
>   ‣ **★ 루프 빌더 = 해결됨 (2026-06-28, viewport 승인):** `Scripts/Cascadeur/Locomotion/build_loop_from_cycle.py`. 베이크된 연속걷기에서 **깨끗한 중간 1 cycle의 Point 클라우드(49개) global pos를 프레임 [C0,C0+PERIOD) 읽어 N× 복제**, 각 복제본 **전진 offset = (0,0,ADV×k)** (ADV=pelvis z(C0+PERIOD)−z(C0)) 더해 키잉 → 본이 autoposing으로 따라감(검증: pelvis z f0/f30/f60 = +ADV 누적, y 위상 동일). 꼬리 키 제거+`fit_animation_size_by_layers`로 N×PERIOD 프레임. 검증 산출 `D:\CascadeurTest\Ho_GenWalk_fwd_combat_loop3.casc`(3 cycle/90f, R<L 53:47). env: NAVI_LOOP_INPUT/OUTPUT/C0/PERIOD/NCYCLES. forward-F: C0=91, PERIOD=30, ADV≈191.5.
>   ‣ **★★ 루프 재베이크 금지 — 이중 베이크 = 다리 절뚝거림 (2026-06-28 viewport 실증):** 루프 소스 cycle을 **이미 AutoPhysics 베이크된 walk**에서 수확하면, 그 Point 위치가 **이미 물리 반영값**이라 **pre-bake 루프 자체가 1회-베이크 품질**이다. 거기에 ap_drive로 또 베이크하면 **물리 이중 적용 → 과보정 → 절뚝거림**(승인본은 안 절었는데 loop 재베이크본만 절음). → **루프는 재베이크 없이 그대로 export**(소스 베이크가 "AutoPhysics 반영"을 이미 포함). 별도 마감 베이크 불필요/유해.
>   ‣ **★ 이 로코모션은 SKIP_MID(키프레임 제거) 정련 부적합 (2026-06-28 조남영 viewport):** SKIP_MID로 중간 R키 제거 시 **자세가 아예 바뀌고**(무키 갭 물리 자가생성이 stance/포즈를 재구성), 갭 stride가 188→158/221로 출렁(품질 하락). 규칙 = **정련은 기본 필수, 단 품질 하락 시 생략**(조남영) → 이 walk는 키 제거 대신 **AutoPhysics 반영(1회 베이크)만**으로 마감. (RstanceDown은 비대칭이 포즈 보폭에 있어 SKIP_MID해도 R<L은 보존되나, 포즈 자체가 변형되어 부적합.)
>   ‣ **export = `Local/Scripts/run_export_loop3.py`**(direct joints, up_axis=Y, UE5 Pose Search DB용). 산출 `Local/Generated/forward_F_combat/Cbt_Walk_Loop_F_3cyc.fbx`. ⚠️ export 스크립트 nested-exec 무출력 이슈로 **핵심 로직 직접 인라인**(load→FbxSceneLoader.get_fbx_loader→export_joints). 마이너: size 91(90+1) — 끝 1프레임 정리 여지.
>
> **잔여 실행 갭 — 진행 (2026-06-26 프로브):**
> ★ **.casc = ZIP(zstd, method 93) — Cascadeur 없이 내부 config 직독 가능.** 읽기 도구 `Local/Scripts/dump_casc_json.py`·`grep_casc.py`(zstandard 필요). 엔트리: `tool/auto_physics.json`(AutoPhysics 전 설정), `scene/timeline/timeline.json`(레이어), `scene/scene.json`(31MB, 전 노드·키·속성).
> - **② fulcrum/AutoPhysics 설정 = [사실] 확정** (`Ho_StepGen_D119_FK` 의 `tool/auto_physics.json`): `PhysicsCorrectorSettings.max_force_normal=5.0`·`max_force_tangent=1.0`(= "fulcrum Max Speed 5~10" 정체 = 힘 상한 레버, 강제 아님)·`move_fulcrums_no_groups=true`·`with_rotation_pin=true`·`friction_coef=10`. MainSettings: physics 100 / 그 외 alpha 50, secondary `with_gravity=false`·`floor_collision=true`, ghost_offset {x:-150,z:150}. fulcrum 메커니즘 = `scene.json`의 `FulcrumPoint`(collision_radius·air_friction·animatable "Fulcrum State" int).
> - **① ik_fk/fixation = [위치 확정]** — `scene.json`의 **per-node 컨트롤러 속성**(`"property":"ik_fk"`/`"fixation"` → setting_function 연결). ARM_FK = 팔 컨트롤러 ik_fk. 무엇을 설정할지 확정, **정확 값(팔=FK) 추출 + 설정 API는 미완**.
> - **API 접근 경로 = [확정] (2026-06-26 헤드리스 프로브 v2):** 헤드리스 `sm.current_scene()` = `csc.view.Scene`(model_viewer 없음). **레시피의 전역 `scene` = `asc.domain_scene()`** — 여기에 `model_viewer()/behaviour_viewer()/data_viewer()/layers_viewer()/selector()/modify()/modify_update()`. → ① ik_fk 읽기·쓰기는 이 도메인 뷰어 + R05 패턴. ③ 구동 = **`app.get_action_manager().call_action("AutoPhysicsTool.<action>")`**(action_manager 단일 노출 = `call_action`; 액션명은 기지값 "Switch Auto Physics"/"Snap to Auto Physics"). ② 설정 = **`AutoPhysicsTool.editor(scene)` → `SceneTool`**(InbetweeningTool/FixFootTool/ShowFulcrumPointsTool 동일 `editor(scene)` 패턴) 또는 auto_physics.json 직접. 도구 객체 = `tm.tools()`에서 `AutoPhysicsTool`·`InbetweeningTool`·`FixFootTool`·`ShowFulcrumPointsTool`·`MirrorTool`·`TrajectoryTool` 확인됨.
> - **① ik_fk/ARM_FK = [사실 확정] (2026-06-26 read-only 검증, Codex 협업):** ik_fk는 behaviour 속성이 아니라 **layer section**에 있다. 경로 = `ds.layers_viewer()` → `layer.header.name`(분류는 **layer name 기준**, object prefix 아님 — Torso 오적용 전례) → `layer.section(pos).interval.common.ik_fk`(`csc.layers.layer.IkFk.{FK,GR,IK}`)·`.common.fixation`(`Fixation.{Free,…}`)·`.interval.interpolation`(`Interpolation.{AI,BEZIER,CLAMPED_BEZIER,STEP,…}`). **검증 파일 `Ho_StepGen_D119_FK` active section 맵:** Arm_L/R·Hand_L/R·Torso = **BEZIER+FK** / Leg_L/R·Foot_L/R·Pelvis = **AI+IK** / Head = BEZIER+IK / Fingers·Weapon·Track0 = STEP+IK. = S02 1단계 정합 + 느슨한 하네스(다리 자유 AI / 팔 바운드 FK). 쓰기 = `modify_update` 안에서 `layers_editor().change_section(pos, lid, fn)`로 `interval.common.ik_fk`/`interval.interpolation` 설정(실측 남음).
> - **① ik_fk 쓰기 = [사실 확정] (2026-06-26 라운드트립+디스크 영속 검증):** `ds.modify_update(name, fn)` → `fn(me=ModelEditor, ue=Update, su=SceneUpdater)` → `le = me.layers_editor()` → `le.change_section(pos, lid, chg)` where `chg(section): section.interval.common.ik_fk = csc.layers.layer.IkFk.FK`(또는 `.interpolation = Interpolation.BEZIER`). 저장 = `dsm.save_current_scene()`. 검증: Arm_L active section FK→IK 변경 후 저장·재로드 시 디스크에 IK 영속 확인. (layers_editor 추가 메서드: set_section/set_sections/normalize_sections/create_layer/insert_layer 등.) 검증 레시피 = `09-python-verified-recipes.md` R06.
> - **③ AutoPhysics GUI 주입 구동 = [실증 진행 — 모델 확정 2026-06-26]:** 헤드리스 call_action은 no-op(이벤트루프 없음). **GUI 인스턴스 주입 모델 작동 확인:** ⓐ `Start-Process cascadeur "<casc>"` 로 GUI 인스턴스 띄움 → ⓑ 별도 `cascadeur.exe --run-python-code` 호출이 **그 인스턴스에 주입**됨(proc 수 불변=새 인스턴스 아님, 마커가 로드 씬명 보고). ⓒ 주입 `am.call_action("AutoPhysicsTool.Switch Auto Physics")` → GUI 이벤트루프에서 ghost 계산(로그 `AutoPhysics status: … CONVERGENCE` → `Autophysics core finished`). ⓓ ghost 완료 후 `…Snap to Auto Physics` 주입(로그 `Command: Snap to autophysics`).
>   - **★ 저장 = `dsm.save_current_scene()` (비대화형, 로드 경로 in-place). `dsm.save_scene_as(scene, path)` 금지 — GUI에서 대화형 Save-As 파일 다이얼로그를 띄워 파이프라인을 블로킹(수동 대기)함(2026-06-26 사고).** 넘버드 출력은 **로드 전에** 소스를 미존재 넘버드 경로로 복사 → 그걸 로드 → save_current_scene in-place(다이얼로그·오버라이트 0).
>   - **주입은 비동기 큐**: 마커 즉시 기록돼도 save/AutoPhysics는 GUI 루프에서 지연 실행. Codex 경고: Snap 직후 측정 금지(로그 대기) / ghost 준비 전 Snap=크래시 / ik_fk는 section 구조 확정 후 / 정적 base 아닌 COM 이동·접지 키 source로 검증.
>   - **③ AutoPhysics 적용 = [해결됨 2026-06-26, Claude 무인 실행].** 블로커의 진짜 원인은 API가 아니라 **Snap이 띄우는 모달 2개**였음(viewport 관찰로 확정): ① "The layer is missing a keyframe for AutoPhysics on frame 51. Add automatically? [Yes/No]" ② "Secondary motion, rotation smoothness, compensation motion and separation motion are intended to be applied only once. Turn them off after snap? [Yes/No]". 이 모달이 입력 대기로 베이크를 막았고, 키 밀도·COM 불변은 그 결과였음.
>   - **확정 드라이브 시퀀스 (전부 Claude 실행):** ⓐ `Start-Process cascadeur "<numbered .casc>"` GUI 인스턴스 → ⓑ 주입 `editor(asc).turn_off()` + `call_action("AutoPhysicsTool.Switch Auto Physics")` → 로그 `Autophysics core finished` 대기 → ⓒ 주입 `call_action("AutoPhysicsTool.Snap to Auto Physics")` → ⓓ **UIAutomation으로 모달 자동 Yes**: 모달은 top-level "WARNING" 창이 **아니라** Cascadeur 메인윈도우 내부 QML 다이얼로그(class `BaseButtonsDialog_QMLTYPE_*`)이므로 **RootElement Descendants에서 `Name="Yes"` 버튼 FindAll → InvokePattern.Invoke**, ~40s 폴링으로 모달 2개 순차 처리(둘 다 Yes; ②=매뉴얼 권장) → ⓔ 주입 `dsm.save_current_scene()`. PowerShell: `Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes`. 검증 로그: `Command: Snap to autophysics` + 솔버 수렴 + `Autophysics core finished`.
>   - **검증 지표 주의:** `layer.is_key`(section 키)는 베이크 판정에 부적합. 적용 여부 = **COM 트래젝토리 변화**(inspect_casc_structure)로 확인. 양호한 소스는 보정 폭이 작을 수 있음 — 실제 보정 강도·품질은 viewport(조남영) 판정.
>   - **부적합 확인(재시도 금지):** prekey(전 오브젝트 경계프레임 키)는 모달 ① 미방지. QTimer 비차단(PySide6/2 import 실패). 결합/분리 주입 단독은 모달에 막힘. → 정답은 **UIAutomation 모달 자동 Yes**.

- 검증 한걸음 소스: `D:\CascadeurTest\Ho_StepGen_D119_FK.casc` — 2키 `[0,1,51,52]`, 끝키 = 시작 스탠스 포즈 + 전진 D119, **ARM_FK 잠금 + 발 fulcrum 필수**(둘 다 없으면 AutoPhysics가 걷기 대신 미끄러짐/점프).
- 연속 보행 과거 참조: `D:\CascadeurTest\Ho_GenWalk_v9f.casc` — 2026-06-11 "완벽" 라벨 + FBX export. ⚠️ 정련 이전 빌드(S04 경고). **Rank1 연속 steady 걷기 입력으로 쓰지 않는다(확정 2026-06-26) — Rank1 진입점은 새 정규 파이프라인으로 새로 생성**(1-step→AutoPhysics→콘택트 수확→연속 걷기 빌드). v9f는 과거 참조일 뿐.
- **연속 걷기 빌드(S02 2단계) 무인 스크립트 = [위치 복원 2026-06-27, 유실 교훈].** 위치 = **`D:\Github\Proto_NAVI_UE58\Scripts\AnimationPipeline\Cascadeur\Automation\Local\gen_walk_v5_gui.py`**(코어 v5) + runner `run_fwd_88pct.py`(forward 88% 톤) + 방향별 `run_{fl,fr,sideR,bl,back}_88pct.py`. ⚠️ **이 AnimAutomation 저장소엔 미이식이라 위치 유실→재도출 시도할 뻔**(조남영 교정: 성공 프로세스는 산출물뿐 아니라 스크립트 로직까지 기록). **이식 필요(repo 영속화).**
  - **★★ 핵심 원리 — Cascadeur 권위 채널 = Point 클라우드(`*_MainPoint` 등 "Point" 오브젝트), 본/COM/spine 키 아님.** autoposing이 포인트에서 몸 재구성(v0.9 손핀/v4 무릎반전 실측). → **본·COM·spine rotation 직접 주입은 무효**(2026-06-27 strafe 실험에서 root/COM/spine 주입 전부 실패한 근본 원인과 정합 = [[strafe-vs-moveforward-heading-course-slip]]). heading/facing도 포인트로 줘야 함.
  - **로직:** ① `get_scene_objects(Transform)` 중 이름에 "Point" → 전부 캡처 ② idle@IDLE_FRAME + R콘택트@SRC_FRAME global_pos **클라우드** ③ L콘택트 = `pelvis_MainPoint` x평면 미러 + `_l↔_r` swap (TORSO=HOLD: LEG_TOKENS(calf/foot/ball)만 미러, 상체/골반/팔/칼=원본 스탠스 유지 — 칼 든 보행 기준점) ④ 발자국 산수 = 플랜트 발 불변 앵커, 콘택트 뒷발이 직전 콘택트 앞발(또는 idle 플랜트) z에 오도록 클라우드 z평행이동(shift) 역산, spacing=stance delta 또는 DELTA_OVR ⑤ 키 스케줄 = idle@1 → 콘택트@(1+T_STEP·i) i=1..N_STEPS(R=cloud_r/L=cloud_l 교대, SKIP_L 시 L 비워 자동생성 위임) → idle@end ⑥ 키 배치 = 각 Point의 `global_pos_data.set_value(클라우드+shift, frame)` + `set_fixed_interpolation_or_key_if_need` ⑦ 보간 = 하체 Point(LOWER_TOKENS: foot/ball/calf/thigh/pelvis)=Interpolation.AI / 팔(hand/lowerarm/upperarm/Weapon)=BEZIER+IkFk.FK / 그 외 BEZIER, `change_section(fr, lid, mod)` ⑧ `call_action("AutoPhysicsTool.Switch Auto Physics")` + `save_current_scene()` ⑨ 캡처 무결성 게이트(CANON {Point:[axis,ref]} ±1cm = 세션 오염 검출) + 자체측정(발자국 정합·무릎 굽힘 부호·헤드 높이).
  - **forward(88% 톤) 파라미터(run_fwd_88pct):** INPUT=`Ho_StepGen_D119_FK`, SRC_FRAME=31, IDLE_FRAME=0, T_STEP=15, N_STEPS=11, DELTA=94.3(=70.7×1.333, cycle 188.6cm/30f=GASP 전방 214.3×0.88), BACK_PLANT=15.8, T_END=24, ARM_FK=1·ARM_AI=0, TORSO=HOLD, UPPER_FROM_IDLE=1, CANON={foot_MainPoint_r:[2,77.1], foot_MainPoint_l:[2,26.1]}.
- **★ 루트모션 = export 직전 bake 설계 (재도출 금지, 2026-06-27 확인).** 생성/AutoPhysics 작업 단계에서 `root`=(0,0,0)/yaw 고정은 **사고가 아니라 조남영 B 파이프라인 설계.** Cascadeur 작업은 COM 컨트롤러·Point 클라우드 기준(COM 컨트롤러는 export 제외), **루트모션은 마지막 export 직전 `bake_root_motion_from_pelvis`(PathAware bake, 루트 본 translation MaxTranslationError 30cm)로 생성.** 근거: dev-plan `external/2026-06-10-cascadeur-autophysics-ai-locomotion-pipeline.md`(루트모션 AI 생성을 명시 목표 line21 / 파이프라인 = AutoPhysics→Snap→루트모션 export line40-42 / "COM 컨트롤러 export 제외 + 루트 본 베이크" line85-87) + use-guide `05-upperpose-root-motion-import-case-study.md`(실제 이동 Walk/Run = root 트랙 필수·**0프레임 고정 금지**·pelvis→root bake 정규경로 / UpperPose·상체 오버레이만 bake 금지·direct joints export). **김재우 A 트랙 특성 아님**(gen_walk=조남영 B). **함의:** ① `extract_subcycle_from_casc`는 root frame0 상대 정규화 → 추출/export 전 **bake 선행 필요**(root=0이면 추출 cycle에 world 전진 stride 잔존 = 제자리 cycle 안 됨). ② forward=heading=course → root **translation만** bake로 충분(rotation 불필요) / strafe=heading≠course → root **rotation(heading)도** 필요(Point 클라우드 heading = 보류 난제 [[strafe-vs-moveforward-heading-course-slip]]). ③ pelvis→root bake는 원본 UE root track/검증 trajectory와 비교 권장(05).
- 8방향 소스/루프: `Ho_StepGen_{FL,FR,Side90,SideR,Back,BL,BR}_*_FK`, `Ho_GenWalk_*_30f`/`_pC` (D:\CascadeurTest). 트랙 구분은 [[cascadeur-rnd-two-tracks-jonamyoung-kimjaewoo]].
- **금지**: 생성기를 키프레임 모양만 복제하고 ARM_FK/fulcrum을 추측으로 비운 채 "AutoPhysics 돌려보고 판단"(이번 사고). 솔루션이 이미 있으므로, **작동 파일에서 ARM_FK·fulcrum·AutoPhysics 설정을 읽어 그대로 이식**하거나 검증 산출물을 직접 사용한다.

## S03. 콘택트 포즈 수확 = 해결됨

- 스크립트: `Scripts/Cascadeur/Automation/bake_pose_database_from_casc_frame.py` (검증). 소스 프레임 로컬 transform을 0프레임에 굽고 나머지 키 제거 + COM X/Z 정규화.
- 접지 프레임 선정 = **발 높이·속도 검출(접지 이벤트 기반)**. 시간 비례(중간 frame 등) 추출 금지.
- 검증 규칙 상세: `cascadeur-rnd-success-notes.md` §2026-05-11.

## S04. 저품질(stitched) vs 고품질(physics-baked) 빌드 판별 [해결됨 — 구체적 방법]

문제(2026-06-25 시행착오): 문서 라벨("완벽")과 파일 날짜로 품질을 **추정** → 정련 이전 빌드 `Ho_GenWalk_v9f`(2026-06-11)를 고품질본으로 오인해 패치워크(억지 이어붙임) 모션을 surfacing. 정련 패스(2026-06-12)가 그 stitched 상태를 제거하는 단계인데 그 *이전* 파일을 골랐다. 근본: viewport를 못 보는데 문서 라벨로 품질을 단정함.

구체적 방법 (추정 금지 — 아래 절차로만 판별):

1. **키프레임 밀도 덤프**: `cascadeur.exe --run-python-code "exec(open(r'Local\Scripts\inspect_casc_structure.py', encoding='utf-8').read())"` (env `NAVI_INSPECT_INPUT=<대상.casc>`, `NAVI_INSPECT_OUT=<out.json>`; 실행은 S01 절차). 출력 `all_keyframes` 판독:
   - 거의 전 프레임에 키(밀집) = AutoPhysics Snap 베이크됨 → 물리 적용 후보.
   - 소수 프레임만(`[0,1,51,52]` cloud 또는 contact 프레임만) = pre-physics/sparse → **stitched·저품질**. 이 위에 현황·계획·생성기 무엇도 쌓지 않는다.
2. **mtime 체크**: 파일 수정일 < 2026-06-12(정련 확립일)이면 pre-정련 의심 → 고품질본으로 쓰지 않는다.
3. **작성자 viewport 확인 필수**: 수치·문서로 "좋다" 판정 금지. 조남영(viewport 오라클) 육안 통과 전까지 어떤 파일도 "고품질 solved"로 단정·인용·축적하지 않는다.

## S05. 무미끄러짐 보폭 역산 로직 [확정 2026-06-28, Codex 적대검증]

문제: 생성 보행에서 발이 접지 중 전진(미끄러짐). 측정(fwd 88% 베이크): 콘택트 stance(앞발z−뒷발z)~33cm, ball roll~4cm, foot 접지중 전진(미끄러짐) 25~37cm, 실제 1 step COM 전진 94cm(cycle 188).

**핵심 원리 (Codex 검증으로 정정 — "stance+roll로 역산" 초안은 틀림):**
- step length = **stance**(1차, 도립진자 2ℓsinθ) + **η·roll**(η<1, 2차). "stance+roll"은 *상한*이지 등식 아님.
- **★ 미끄러짐은 보폭(stride) 부족이 아니라 발 핀 제약 부재.** AutoPhysics가 ground-lock을 안 함 → 발이 안 박힘. magic stance로 못 고치고 **제약(fulcrum ground-lock)으로 강제**해야 함. 순간 제약 위반을 운동 평균(stride) 튜닝으로 고치려는 게 최대 오류.
- **베이크 shrink(stance 키 51→베이크 33, g≈0.65) = 물리의 거부 신호 = feasibility 게이트.** 균형 불가한 split을 물리가 당긴 것. 더 넓히면 더 shrink → fixed point 없을 수 있음(나눠 없앨 상수 아님).
- **좌우 비대칭(R 미끄러짐 2×L)은 보폭 부족 진단을 반증** — budget 문제면 양발 균등. 비대칭 = 타이밍/위상/비대칭 콘택트.
- **속도 = step × cadence**(관계식 유효). 단 Codex의 "SL_max=2ℓsin28°≈80 → 94 walk초과/run전이" 결론은 **오류(조남영 반박 2026-06-28)**: 88%의 원형 100% = GASP 전방 **Walk**이므로 88%는 정의상 walk(보다 느림) — walk의 88%가 walk를 초과할 수 없음. GASP Walk step=107(cycle 214)이 실제 walk이니 **실 SL_max>107**(Codex의 ℓ/θ_max 가정이 과소였던 것). → **"속도 과대/walk→run" 결론 폐기.** 미끄러짐 원인은 속도가 아니라 **콘택트 stance(~51)가 GASP Walk 보폭(step 107×0.88≈94)을 안 담음**(D119 StepGen이 GASP 절반 보폭으로 생성됨) **+ 발 핀 부재.** 해결 = stance를 GASP Walk 보폭으로 넓힘(anatomical 가능 — GASP Walk가 실제 그 보폭) + fulcrum 발 핀.
- **장부 닫기 필수:** stance + η·roll + slip = COM step (cm, 좌우 각각). 현 62~74 vs 94 = **30cm 미설명**(누락 미끄러짐 채널/pelvis 비강체) → 역산 전 규명.

**확정 = 단일 공식 아니라 수렴 루프 (조남영 2026-06-28, 느슨한 하네스 "앵커+시뮬+육안 수렴").** 기하는 *초기 예측값*만 제공, 실제 상수(Δ·stance)는 시뮬-측정-재조절로 수렴:
- **[초기 예측]** D=GASP step×0.88(=94×2=188), cadence=GASP 30f/cycle, stance₀=step−η·roll, **Δ₀≈hip_width×sin(blade θ)**.
- **[생성]** 좌우 비대칭 배분: cycle 총량 D 보존, **L step=D/2+Δ, R step=D/2−Δ**(전투 stance pelvis 우측 blade라 R발이 덜 부담; Neutral 정면 걷기만 L=R 대칭). 콘택트 stance를 좌우로 반영.
- **[시뮬]** AutoPhysics + **발 핀(fulcrum ground-lock, 접지구간 발 z 고정)**.
- **[측정 게이트]** slide<2cm / 좌우 균형(blade 예측분 vs 잔여 artifact 분리) / 장부 닫힘(stance+η·roll+slip=COM step, cm) / Fr<0.5(walk) / **★ per-leg 과부담: max(L_step,R_step)≤SL_max** (조남영 2026-06-28 — cycle 총량=속도가 맞아도 Δ 배분으로 긴쪽 다리가 anatomical 상한 초과하면 그 다리만 과부담/미끄러짐. **Δ 상한 = SL_max − D/2**, 초과 시 Δ 완화 또는 cadence↑로 D/2 자체를 낮춤).
- **[재조절→수렴]** Δ·stance·(필요시 cadence) 보정 → 재시뮬. bake shrink(g) 지속되면 infeasible 게이트.

**Δ·stance·% 는 전부 가정 상수 → 시뮬로 검증·수렴** (예: Δ 10%=L103.4:R84.6 도 가정). Codex "비대칭=artifact"는 부분 정정 — **blade 비대칭은 필연(정상), SKIP_L/타이밍 비대칭만 artifact.** Codex "94 walk초과"도 폐기(GASP Walk step 107이 정의상 walk). 측정 도구 = `Local/Scripts/probe_stride_geometry.py`·`probe_cycle_uniformity.py`.

**★ 좌우 비중(전투 R<L) 실현 방법 = 해결됨 (2026-06-28, viewport 승인 "아주 이상적").** 비중은 키 강제·SPACING_PAIR가 아니라 **R 콘택트 포즈 보폭(stance)을 STANCE_SCALE로 축소 + SKIP_L=1(L 물리 자동생성)**으로 낸다. R 포즈 stance↓ → 자동 L이 더 길게 착지 → L>R. 검증 recipe = `Local/Scripts/run_fwd_combat_RstanceDown.py`(STANCE_SCALE 1.55, SKIP_L=1, SPACING_PAIR 미사용, DELTA 94.3, cycle 188 보존), 산출 `D:\CascadeurTest\Ho_GenWalk_fwd_combat_RstanceDown_AP_001.casc`(L:R 56:44). GASP Neutral 참조 비중 = ~50:50(`probe_gasp_lr_step.py`). 전투 골반 blade = +16.3°(convention-free hipline, `probe_pelvis_blade_cycle.py`).
- **★ 게이트 정정 — slip 수치로 판정 금지:** `probe_stride_geometry`의 접지중 z_advance("slip")는 **자연 발 구름(heel→toe roll)·체중이동 전진을 같이 세 과대계상**(자연 모션을 28~46cm "슬립"으로 오판). 이 숫자로 fulcrum/fixation 삽질에 빠진 게 시행착오. **L/R·접지 품질은 viewport(조남영)만 오라클.** z_advance는 추세 참고용일 뿐 게이트 아님(S04·느슨한 하네스 정합).
- **재시도 금지(실패):** 양발키 SKIP_L=0+SPACING_PAIR / SPACING_PAIR 단독(SKIP_L 시 키잉발 cycle간격 고정·분할 무효) / auto_physics.json tangent_pin 주입(Switch 시 기본값 재생성·원복) / change_section 발 핀(section=30프레임 통째라 접지창만 못 핀, 스윙까지 묶여 오작동). FulcrumPoint는 씬객체라 헤드리스 열거·키잉 경로 막힘.

## S06. 전방(forward-F) 전투 Walk Loop 완성 레시피 [해결됨·viewport 승인 2026-06-28 — 그대로 재실행, 시행착오 금지]

> **전방 이동 = 두 번 다시 같은 시행착오 금지(조남영). 아래 순서·스크립트·파라미터를 그대로 실행한다.** 흩어진 근거 = S02(파이프라인)·S05(좌우 비중)·핸드오프. 산출 실증 = `Local/Generated/forward_F_combat/Cbt_Walk_Loop_F_3cyc.fbx`(3 cycle, R<L, 절뚝거림 없음).

**입력:** 베이스 1-step 소스 `D:\CascadeurTest\Ho_StepGen_D119_FK.casc` (ARM_FK+발 fulcrum 포함, S02).

**순서 (각 단계 헤드리스, 베이크/뷰포트만 GUI):**
1. **연속걷기 생성 (R<L 비중)** = `Local/Scripts/run_fwd_combat_RstanceDown.py` → gen_walk. 핵심 파라미터: `SKIP_L=1`(L 물리 자동생성), `SKIP_R=0`, `SPACING_PAIR=""`, `SKIP_MID=""`, `DELTA=94.3`(cycle 188 보존), **`STANCE_SCALE=1.55`(R 콘택트 포즈 보폭 93→78.5 축소 = R<L 핵심)**, `SKIP_CANON=1`, `N_STEPS=11`, `T_STEP=15`, `SRC_FRAME=31`, `TORSO=HOLD`, `ARM_FK=1`. → `..._RstanceDown.casc`.
2. **AutoPhysics 베이크** = `Scripts/Cascadeur/Automation/ap_drive.ps1 -InputCasc <gen> -OutDir D:\CascadeurTest` → `..._RstanceDown_AP_001.casc`. **[게이트] viewport(조남영) — L>R(R<L) 자연스러움 확인**(slip 수치로 판정 금지, S05).
3. **깨끗한 중간 cycle 식별** = `Local/Scripts/probe_cycle_uniformity.py`. forward-F = **cycle 30프레임, 중간(3,4) 깨끗 = 프레임 91~120**(전진 191.5cm/cycle). 전환 cycle(1,2,5 = 시작 가속·끝 감속)은 **관성 흔들림이 일반적이라 버린다**(고치지 않음).
4. **정련** — 이 walk류는 **SKIP_MID(키 제거) 정련 부적합**(자세 변형·갭 stride 출렁). 규칙 = 정련 기본 필수, 품질 하락 시 생략 → **여기선 키 제거 없이 AutoPhysics 반영(2단계 1회 베이크)만**으로 충족.
5. **3× 복제 루프 빌드** = `Scripts/Cascadeur/Locomotion/build_loop_from_cycle.py`. env `NAVI_LOOP_INPUT=<_AP_001>`, `NAVI_LOOP_C0=91`, `NAVI_LOOP_PERIOD=30`, `NAVI_LOOP_NCYCLES=3` → Point 49개 90프레임 복제+전진 offset(ADV≈191.5) → `..._loop3.casc`(90f).
6. **★ 재베이크 금지** — 소스가 이미 1회 베이크라 loop3가 이미 AutoPhysics 반영 상태. **또 베이크하면 이중 적용 → 다리 절뚝거림.** loop3 그대로 사용.
7. **FBX export** = `Local/Scripts/run_export_loop3.py`(direct joints, up_axis=Y, 핵심 로직 인라인) → **`Local/Generated/forward_F_combat/Cbt_Walk_Loop_F_3cyc.fbx`** (UE5 Pose Search DB용). **[게이트] viewport 최종 확인.**

**★ 절대 금지 (이번 세션 실패 — 재시도 금지):**
- 좌우 비중을 **양발키(SKIP_L=0)·SPACING_PAIR 강제**로 내기 — SKIP_L 시 키잉발 cycle간격 고정·분할 무효 / 양발키는 등재된 실패. 비중은 **R 포즈 보폭(STANCE_SCALE) 축소 + SKIP_L**로만.
- **STANCE_SCALE로 R 보폭 줄인 뒤 fulcrum/fixation으로 슬립 잡기** — `change_section`은 section 전체(30f) 바꿔 접지창만 못 핀(스윙까지 묶여 왔다갔다). FulcrumPoint는 헤드리스 열거 불가. auto_physics.json 주입은 Switch 시 원복. **애초에 slip은 z_advance 과대계상(자연 발 구름)이라 문제 아님 — viewport로 판정.**
- **SKIP_MID 키 제거 정련** (자세 변형) / **루프 재베이크** (이중 물리 = 절뚝).
- **slip 수치(z_advance)를 품질 게이트로 사용** — viewport(조남영)만 오라클.

관련 메모리: [[slip-metric-overcounts-viewport-is-oracle]], [[loop-from-baked-source-no-rebake]].

## 등재 규칙

- 한 문제가 검증(육안+수치 또는 재현 성공)되면 즉시 `S##`로 등재한다.
- 등재 항목은 "추측 재도출 금지" 대상이다. 동일 문제 재작업 시 이 문서를 먼저 보고, 등재된 산출물/레시피를 사용한다.
- 작동 산출물이 외부 경로(`D:\CascadeurTest`)나 휘발성 위치에 있으면, 경로를 명시하고 가능하면 repo로 영속화한다.
