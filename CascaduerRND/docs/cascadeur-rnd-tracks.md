# Cascadeur R&D 트랙 구분 (A / B 공존)

> 이 저장소는 **같은 목표**(Cascadeur 기반 로코모션/전투 애니메이션 자동 생산 → UE5 AnimSequence / Motion Matching)를 **서로 다른 방식**으로 R&D하는 두 트랙이 공존한다.
> 트랙 라벨은 **방식**에 귀속한다(담당자 ≠ 트랙 고정).
> 각 R&D 문서 최상단의 `> R&D 트랙: A|B` 배너로 소속을 표시한다.

## 공유 전제 (양 트랙 공통)

- 입력 2종: (A) 베이스 정지 포즈(애니메이터 FBX) + (B) 트래젝토리(이동 의도: 방향·거리·속도·곡선)
- 품질 오라클: **Cascadeur viewport 육안** (UE/PIE는 지연된 패밀리 단위 최종 통합 10%)

## 트랙 A — AI Inbetweening + 가이드포즈

- **방식:** 트래젝토리·모션패턴 분석으로 **sparse 가이드포즈**를 잡고, **AI Inbetweening**이 그 사이 모션을 생성한다. COM 전진·팔검 IK·상체 고정, UE 임포트 후 rhythmB 마감·pelvis→root 루트모션 bake.
- **AutoPhysics:** **현재 보류.** 적용/미적용 품질 차이가 거의 없어 배제했다(단 **strafe 한정 관찰**, 다른 케이스는 미확인·추가 R&D 필요). 상세 = [cascadeur-rnd-records/cascadeur-rnd-overview.md](cascadeur-rnd-records/cascadeur-rnd-overview.md) "AutoPhysics 보류".
- **폐기된 초기형:** PoseDatabase 색인 + 고정 생성 사이클 / template assembly(Deferred).
- **방법론·레시피:** `.claude/skills/` (트랙 A 도구함 — `trajectory-to-casc` / `ue-trajectory-extract` / `casc-to-ue-import`)
- **문서:** `docs/cascadeur-rnd/`, `docs/Pose-rnd/`, `docs/cascadeur-rnd-records/`(옛 success/fail-notes·history·overview 등)

## 트랙 B — AutoPhysics 물리생성

- **방식:** 1-step 소스에 최소 콘택트 키 → **AutoPhysics 물리 시뮬이 연속 사이클을 생성** → 깨끗한 중간 cycle 수확 → 3× 복제 루프. "느슨한 하네스"(강제 최소, 레버 조절로 수렴).
- **제1원리:** 정지 포즈를 보행 키로 직접 박지 않는다(이음매 속도 불연속). 물리 생성 → 수확 → 정련 부트스트랩으로만 루프 콘택트를 얻는다.
- **단일 진실원:** [cascadeur-rnd-records/cascadeur-solved-solutions-registry.md](cascadeur-rnd-records/cascadeur-solved-solutions-registry.md) (S01~S06)
- **스크립트:** `Scripts/Cascadeur/Automation/`, `Scripts/Cascadeur/Locomotion/`
- **문서:** `docs/cascadeur-rnd-records/external/`, `docs/cascadeur-rnd-records/`(registry·handoff·heading 실험), `docs/combat-specs/`

## 일반(비 R&D) 문서 — 트랙 무관

아래는 A/B R&D 트랙과 무관한 일반/참조 문서다. 트랙 배너를 달지 않는다.

- **애니메이터 제공 자료:** `docs/Pose-rnd/` — 애니메이터의 수작업 포즈 오써링·합성·이식 실험 기록. (최상단 `> 애니메이터 제공 자료` 배너 표시)
- **레퍼런스:** `docs/cascadeur-manual/`(Cascadeur 공식 매뉴얼·API), `docs/cascadeur-rnd-reference/`(외부 논문 분석)
- **사용 가이드:** `docs/cascadeur-use-guides/`(임포트/익스포트·분석 워크플로 how-to)

## 경계 규칙

- 작업 시작 시 **어느 트랙인지 먼저 선언**한다.
- 두 트랙을 **하나의 제작 규칙으로 섞지 않는다.** 상대 트랙 문서는 **근거 인용으로만** 쓴다.
- `CLAUDE.md`의 "솔루션 우선 / 재시도 금지"는 **트랙 B 기준 거버넌스**(레지스트리 기반)로 본다. 트랙 A는 자체 검증 규칙(success/fail-notes·mistake-guard)을 따른다.
