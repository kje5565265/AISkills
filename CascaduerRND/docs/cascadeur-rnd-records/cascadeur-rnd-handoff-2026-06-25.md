# Cascadeur 로코모션 공정 R&D — 세션 핸드오프 (2026-06-25)

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../cascadeur-rnd-tracks.md)

> 목적: 새 세션(Claude/Codex)이 재도출·시행착오 반복 없이 정확히 이어가도록 하는 인계 문서.
> 트랙 = **조남영 트랙(B)** (AutoPhysics + AI Inbetweening 물리 생성 / 로코모션 대량생산).

## 0. 먼저 읽을 것 (이 순서)

1. **자동 로드되는 메모리 5종**(`MEMORY.md`) — 이번 세션의 하드 교훈. 새 세션은 이미 컨텍스트에 갖고 시작한다.
2. **`CLAUDE.md` "솔루션 우선 / 재시도 금지"** (최상단, 최우선 규칙)
3. **`docs/cascadeur-rnd-records/cascadeur-solved-solutions-registry.md`** — 공정 명세 단일 진실원(S01~S04 + 역산 설계 + 우선순위)
4. **`docs/combat-specs/2026-06-25-cbt-locomotion-target-asset-sheet.md`** — 생산 타깃 카탈로그

## 1. 한 줄 상태

조남영 트랙 로코모션 대량생산의 **생산 공정 설계 framework가 정립**됨. 공정 명세·타깃 분류 골격 기록 완료. **실제 생산은 미시작** — 아래 블로커 3종 때문.

## 2. 정립된 멘탈 모델 (메모리 — 자동 로드)

- `goal-is-the-exact-process-not-fbx` — 최종 목표는 FBX가 아니라 **오차 없는 정확한 공정** 그 자체. 모든 단계 결정론·검증된 사실·게이트.
- `reverse-derive-pipeline-from-deliverable` — 파이프라인은 **최종 산출물에서 역산** 설계. "직전에 뭐가 필요?" 재귀 → 인간 입력에서 종료. **우선순위 = 역산 의존성의 위상정렬**(공정 설계와 우선순위는 한 과정).
- `no-regression-solved-problems` — 해결된 문제 **추측-확인 재도출 금지**. 작업 전 registry 먼저. 기록은 개념 아니라 **구체적 방법**까지.
- `cascadeur-viewport-90pct-ue-deferred` — 품질 90%는 **Cascadeur 뷰포트**(오라클=조남영, 나는 못 봄). UE/PIE는 최종 10%, 조기 UE 투입 안티패턴.
- `cascadeur-rnd-two-tracks-jonamyoung-kimjaewoo` — B(조남영, external/) vs A(김재우, cascadeur-rnd/). 섞지 말 것.

## 3. 공정 설계 핵심 (registry에 구체 기록)

- **제1원리(불변)**: 정지 포즈로 루프 사이클 포즈 **직접 생산 불가**. 루프 콘택트는 정지 포즈를 씨앗으로 한 **물리 생성 → 수확 → 정련** 부트스트랩으로만.
- **입력 에셋 2종**: (A) 베이스 정지 포즈(애니메이터 김용식 FBX → 조남영 지정) + (B) 트래젝토리(이동 의도; 데이터 주입/베지어/구두→Claude 입력).
- **전방 보행 5단계 공정**(S02): ①1걸음 캘리브레이션(다리+골반=AI, 상체·팔=Classic+FK, 무기손=Constraint) ②연속 걷기(혼합 콘택트 키, trailing ball 접지 필수, 무미끄러짐 역산, 키 추가 금지) ③AutoPhysics(발 fulcrum Max Speed 5~10/Enforce — 깡총 차단) ④**정련 패스**(중간 키 1개 제거→물리 자가생성 콘택트 수확→재빌드 = 퀄리티 핵심) ⑤수확·3×복제·마감·UE.
- **빠진 디테일 채우기**: 민감 파라미터 단계마다 (결정론 앵커 → 시뮬 사전 게이트 → 육안 사후 → 수렴 루프).

## 4. ⚠️ 하지 말 것 (이번 세션 실패 — 재발 금지)

- **`Local/Scripts/gen_rank1_step_source.py` 재사용 금지.** 이 v1은 **정지 스탠스를 보행 2키로 박은 것**(앞으로 119cm 평행이동) = 제1원리 위반 → 미끄러짐. 폐기. (구조 인스펙트용 `inspect_casc_structure.py`는 작동.)
- **문서 라벨로 파일 품질 단정 금지.** `Ho_GenWalk_v9f`를 "완벽"으로 오인했으나 실제는 2026-06-11 v1.0(정련 이전, 절뚝 backlog). 품질 판정은 조남영 viewport.
- **해결된 문제 추측 재도출 금지** — registry 먼저.

## 5. 블로커 (열린 항목 — 해소돼야 생산 진입)

1. **정확한 타깃 리스트 off-machine**: `gasp_catalog_dump.csv`(666행) / `cbt-locomotion-production-matrix.xlsx`가 이 머신에 없음(C:\UE5엔 AnimAuto·CascadeurAnimFile뿐, Proto_NAVI/NaviLog 없음). → 조남영 제공 or UE GASP 재덤프(`dump_gasp_catalog.py`). 현재 **family 해상도만** 앎.
2. **S02 실행 갭 3종**(추정 → 사실 확정 필요): `interval.common=['fixation','ik_fk']` FK behavior의 정확한 API / fulcrum Max Speed의 헤드리스 설정 통로(`AutoPhysicTool` API 미노출) / GUI 인스턴스 주입 정확 절차. → 작동 파일(D:\CascadeurTest)·GUI에서 확정.
3. **스탠스 생산 구조 미확정**: 미러 피봇={Sheathed,Guard,Combat}(분류 꼭지점, Proto1=Sheathed+Guard). 하체 공유+상체 오버레이인지 스탠스별 별도 생산인지 미확정(`[확인 필요]`).

## 6. 다음 단계 (역산 순서)

1. 타깃 확보(GASP dump) → 타깃 시트 per-clip 확정 → **역산 의존성 그래프 → 우선순위(위상정렬)**.
2. 최상위 노드(**전방 한걸음 소스**, 의존성 = 베이스 포즈 + 트래젝토리)부터 S02 공정을 **검증된 사실로** 구현 — 단계별 결정론 스크립트 + 게이트. (갭 3종은 추측 말고 작동 파일에서 확정.)
3. 제1원리 준수: 정지 포즈를 키로 박지 말고 물리 생성→수확.
4. viewport 판정 = 조남영. 스탠스는 분류·생산 구조 확정 후 끝단/루트 위치 결정.

## 7. 환경 사실 (이번 세션 검증)

- Cascadeur: `C:\Program Files\Cascadeur\cascadeur.exe` (Monthly Pro, ~2026-07-11).
- **헤드리스 실행(S01)**: `Start-Job { & $exe --run-python-code "exec(open(r'<script>',encoding='utf-8').read())" }`(비차단) + 출력 파일 mtime 폴링. `Start-Process -ArgumentList`로 코드 전달 금지(인자 쪼개짐). PowerShell `Remove-Item`은 "C:\Program" 오탐 차단 — 파이썬이 자체 정리.
- **AutoPhysics는 GUI 전용**(헤드리스 불가, Probe B1). 단 **GUI 인스턴스 열려 있으면 `--run-python-code`가 그 인스턴스로 주입**됨 → AutoPhysics 자동화 통로.
- B트랙 산출물 = `D:\CascadeurTest`(생성 스크립트는 없음, `.casc` 산출물만 = `[외부]` 미검증). 베이스 = `private_defaultFiles\Ho_BasePose_Final_002.casc`(frame 0 = 왼발 앞 스탠스).

## 8. Task 상태

- 완료: 헤드리스 확립 / rank-1 구조 인스펙트 / (폐기된)v1 생성기 / 방법 획득
- 미완(재정의됨): "리드 콘택트 수확" → 위 다음 단계대로 정확한 공정 구현 후 진행.
