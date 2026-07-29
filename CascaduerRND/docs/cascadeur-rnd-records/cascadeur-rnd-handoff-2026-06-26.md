# Cascadeur 로코모션 파이프라인 R&D — 세션 핸드오프 (2026-06-26)

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../cascadeur-rnd-tracks.md)

> 트랙 = 조남영(B). 목적: 새 세션이 재도출·혼동 반복 없이 이어가도록. 이번 세션은 **중요 결정이 다수** 확정됐다.

## 0. 먼저 읽을 것 (이 순서)

1. **자동 로드 메모리 8종**(`MEMORY.md`) — 이번 세션 하드 교훈·기준 전부.
2. **`CLAUDE.md` "솔루션 우선 / 재시도 금지"**.
3. **`docs/cascadeur-rnd-records/cascadeur-solved-solutions-registry.md`** — S01~S04 + 파이프라인 확정 기준 + 우선순위 + S02(③ AutoPhysics 무인 적용 해결).
4. **`docs/cascadeur-rnd-records/external/2026-06-26-locomotion-production-pipeline.md`** — 파이프라인 완성 아키텍처(스테이지↔스크립트).
5. **`docs/combat-specs/2026-06-25-cbt-locomotion-target-asset-sheet.md`** + `2026-06-25-cbt-locomotion-production-matrix.xlsx` — 타깃 카탈로그(725).
6. **`docs/cascadeur-manual/09-python-verified-recipes.md`** R06(ik_fk layer section 읽기/쓰기).

## 1. 한 줄 상태

세션 내내 막혔던 **AutoPhysics 무인 적용 블로커 해결**(커밋). **다수 근본 기준 정립·영속화.** 단 **Rank 1 정규 프로세스(진짜 진전)는 미확정** — 다음 과제.

## 2. 이번 세션 확정 결정 (누락되면 안 됨)

1. **진전 단위 = Rank 정규 프로세스 확정.** 고립 산출물(1-step·N방향 데모)은 진전 아님([[progress-unit-is-confirmed-rank-process]]).
2. **Rank 1 = (b) L0 Walk Loop strafe 층 = 카탈로그 Walk Loop 14종**(8방향 F/B/LL/LR/RL/RR/FL/FR + F_L_20/F_R_20 + offset/Strafe 변형), 전부 **strafe**(heading 고정·course 회전, turn+forward 아님), **forward-F 게이트 먼저**.
3. **Loop = ≥3 cycle 근동일 반복** (Motion Matching 구동 요건). 1-step/단일 cycle은 Loop 아님.
4. **Strafe vs Turn&Move-forward = 독립 3채널**([[strafe-vs-moveforward-heading-course-slip]]):
   - **Course** = Root 위치 변화(이동 방향).
   - **Heading** = **Root 노드 facing = Target(lock-on) 방향** — pose 본 아님(Root도 스켈레톤이나 pose 본 pelvis/척추는 스탠스로 bladed). β=Course−Heading. **함정**: Root facing을 pelvis 베이크로 얻으면 blade 오염 → 게임플레이/타깃 orientation으로 정의.
   - **Pelvis 각도** = 스탠스 blade. **베이스 포즈에서 생성 키프레임으로 전파 금지(경계조차)** — 동역학(AI/물리)이 만든 출력. 수확 시 생성된 각도 그대로([[quality-via-loose-harness-not-forcing]]).
   - body-frame 정식화(Codex): forward_speed=v_body.z, side_speed=v_body.x, turn_rate, speed. speed≈0이면 β 판정 금지.
5. **느슨한 하네스** = 강제 아닌 물리/AI 자유 보장 + 레버 조절. 결함은 키 아닌 레버로([[quality-via-loose-harness-not-forcing]]).
6. **우선순위 = 위상정렬은 제약, 우선순위 아님.** 1순위 = 전방 Walk Loop = 베이스 포즈 검증 게이트. viewport 통과 전 fan-out 금지(registry).
7. **카탈로그**: 폴더 기반 Proto1 = Walk/Run/Sprint/Idle, Neutral 505 + Guard 220(게이트전환 제외) = 725. Slide·AimOffset Proto1 제외(Slide 향후 필수).

## 3. AutoPhysics 무인 적용 (세션 핵심 해결 — registry S02 ③)

- 헤드리스 call_action no-op → **GUI 인스턴스 주입**(Start-Process + `--run-python-code`가 그 인스턴스에 주입, proc 수 불변).
- Switch → ghost(로그 `Autophysics core finished`). **Snap이 모달 2개**("frame 51 키 없음 add?" / "secondary motion 등 turn off after snap?") 띄워 블로킹 = 진짜 원인.
- 해결: 모달은 top-level 창 아닌 **메인윈도우 내 QML 다이얼로그**(`BaseButtonsDialog_QMLTYPE`). **UIAutomation `RootElement` Descendants에서 `Name="Yes"` FindAll → InvokePattern.Invoke** 로 자동 확인(`yes_clicks=2` 실증). PS: `Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes`.
- 저장 = `dsm.save_current_scene()`(비대화형). `save_scene_as`는 Save-As 다이얼로그 띄워 금지. 넘버드 출력 = 로드 전 복사.
- 검증 = **COM 트래젝토리 변화**(키 밀도 `is_key`는 부적합). 양호 소스는 보정 작음.
- 드라이버 = `Local/Scripts/ap_drive.ps1` (end-to-end `AP_DONE yes_clicks=2`).

## 4. 기타 확정 사실 (재도출 금지)

- **.casc = ZIP(zstd method 93)** — Cascadeur 없이 config 직독(`Local/Scripts/dump_casc_json.py`, zstandard).
- **헤드리스 scene = `sm.current_scene().domain_scene()`** (model_viewer/behaviour_viewer/data_viewer/modify_update). `sm.current_scene()`는 model_viewer 없음.
- **ik_fk = layer section** (`layers_viewer().layer(lid).section(pos).interval.common.ik_fk` = `csc.layers.layer.IkFk.{FK,IK}`). 쓰기 = `modify_update`→`layers_editor().change_section`. 레시피 R06. (behaviour 속성 아님.)
- 검증 파일 ARM_FK 맵: Arm/Hand/Torso=FK+BEZIER, Leg/Foot/Pelvis=AI+IK.
- AutoPhysics 설정 = `tool/auto_physics.json`(fulcrum max_force_normal=5.0 등).
- **검증 스크립트 `--run-python-code "exec(open(...).read())"` 호출 시 `__file__` 미정의 → 코드에 `__file__=r'<script>';` prepend 필수**(create_direction·export_joints 등).
- 기존 파이프라인 인프라 = `Scripts/Cascadeur/Automation/`(inject_trajectory_keys·create_direction_from_front_com·phase_b_pipeline·export_casc_to_fbx_joints·extract_subcycle 등) + `run_cascadeur_to_ue_anim_pipeline.ps1`.

## 5. ⚠️ 하지 말 것 / 이번 세션 실패

- **고립 산출물을 "진전"으로 보고 금지**(8방향 1-step을 "Walk Loop 생산"이라 over-claim한 사고).
- **create_direction_from_front_com = Turn&Move-forward**(전방 워크 회전), strafe Walk Loop 아님. strafe = course만 회전·heading 고정.
- **pelvis 등 pose 본을 facing(heading)으로 쓰기 금지.** **pelvis 각도를 생성 키프레임에 강제/전파 금지.**
- v1 류 추측 생성 금지(registry).

## 6. 블로커 / 다음 단계

1. **`Local/` 스크립트 → `Scripts/Cascadeur/Automation/` 승격**(유실 방지, 사용자 확인 필요): `ap_drive.ps1`, `ap_inject_*.py`, `run_locomotion_pipeline.ps1`, `classify_locomotion_mode.py`, `dump_casc_json.py`.
2. **분류기 `classify_locomotion_mode.py` heading 소스 = Root 노드 facing/Target**로 수정(현재 pose 본 thigh 사용 = 버그). 검증: F=forward, 8방향=turn+forward 수치 확인.
3. **Rank 1 정규 프로세스 확정**: 연속 steady 전방 걷기(S02 2단계, 미구현 핵심 갭) → AutoPhysics(✅) → 정련(4) → steady 1 cycle 수확(생성 pelvis 그대로)+3× 복제(5) → 진짜 Walk Loop F(≥3 cycle, β로 strafe 검증) → **viewport(조남영)** → 통과 시 L0 Walk Loop 14종 strafe 확장 = Rank 1 완료.
   - **연속 steady 걷기 진입점 = 새 파이프라인으로 새로 생성 (확정 2026-06-26).** 기존 `Ho_GenWalk_v9f` 수확이 **아님** — v9f는 입력 아님. 부트스트랩: 1-step → AutoPhysics → 콘택트 수확 → 그 콘택트로 연속 걷기 빌드(S02 2단계) → AutoPhysics → steady cycle 수확. 즉 Rank1 진입점 자체를 정규 프로세스로 생성.

## 7. 환경 사실

- Cascadeur `C:\Program Files\Cascadeur\cascadeur.exe` (2026.1.3). GASP dump `D:/Github/Proto_NAVI_UE58/NaviLog/gasp_catalog_dump.csv`(926행). 베이스 `private_defaultFiles\Ho_BasePose_Final_002.casc`(또는 D:\CascadeurTest). 검증 소스 `D:\CascadeurTest\Ho_StepGen_D119_FK.casc`(1-step). 연속 걷기 `Ho_GenWalk_v9f.casc`(정련 이전 주의).
- 로그 오라클 `C:\Users\c\AppData\Local\Nekki Limited\Cascadeur\logs\cascadeur_log.log`.
- viewport 품질 오라클 = 조남영(나는 못 봄).

## 8. 이번 세션 커밋

f9fe684(카탈로그·공정) → cbf3cb4(원시연산·폴더스코프) → d6add17(AutoPhysics 솔루션) → 6e9ab3f(파이프라인 아키텍처) → 8fed50b(통합체인) → 71518dc(FBX 에셋) → c76ce92(8방향 배치) → e0cd7e7(정정: 1-step≠Loop) → 7cfaf7d(Loop=3cycle 요건). 메모리(~/.claude)는 비커밋·자동로드.
