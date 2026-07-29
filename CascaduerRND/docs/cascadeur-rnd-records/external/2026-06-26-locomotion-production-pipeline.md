# 로코모션 자동 생산 파이프라인 — 완성 아키텍처 (조남영 트랙 B, 2026-06-26)

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../../cascadeur-rnd-tracks.md)

> 트랙 = 조남영(B): AutoPhysics + AI Inbetweening 물리 생성 대량생산.
> 목적: 타깃 카탈로그(725)를 Claude 무인 실행으로 생산하는 end-to-end 파이프라인의 단일 진실원.
> 단일 솔루션 인덱스 = `../cascadeur-solved-solutions-registry.md`. 본 문서는 그 스테이지들을 하나의 체인으로 묶는다.

## 0. 한 줄 상태

**기계 원시연산(방향변형·AutoPhysics·export)은 연결됐으나, 진짜 Loop/Rank1 정규 공정(연속 steady 걷기·정련·수확+3×복제)은 미완.** 이번 세션 성과 = 막혔던 **빠진 고리(AutoPhysics 무인 적용) 해결**. 품질 수렴(느슨한 하네스)은 **viewport 게이트(조남영)** 가 본질적 단계.

## 1. 입력 2종 (불변)

- (A) **베이스 정지 포즈** = `private_defaultFiles\Ho_BasePose_Final_002.casc` (인간 입력, 김용식 FBX → 조남영 지정).
- (B) **트래젝토리** = 타깃별 방향·거리·속도·yaw. 데이터원 = GASP 카탈로그(`docs/combat-specs/2026-06-25-cbt-locomotion-production-matrix.xlsx`, root_dx/dy/dyaw) / UE `build_cascadeur_trajectory_keys.py`.

## 2. 스테이지 체인 (스크립트 매핑)

| # | 스테이지 | 스크립트 (검증) | 비고 |
|---|---|---|---|
| 0 | 타깃·우선순위 | `combat-specs/2026-06-25-cbt-...matrix.xlsx` + 생성기 | 725행, 폴더 스코프, 의존성 레이어 |
| 1 | 트래젝토리 주입 → 자산별 소스 | `Scripts/.../inject_trajectory_keys.py` + `phase_b_pipeline.ps1` | BasePose + UE 트래젝토리 키 → 자산별 `.casc`. **Phase B 검증** |
| 1b | 방향 변형(전방→8방향) | `Scripts/.../create_direction_from_front_com.py` + `run_direction_variants_from_front.ps1` | ⚠️ **Turn&Move-forward(전방 워크 회전), strafe 아님** — Rank1 strafe Walk Loop엔 부적합. strafe = course만 회전·heading 고정 |
| 1c | 레이어 강제(ARM_FK 등) | `change_section` (registry S02 ①, 레시피 R06) | 다리=AI+IK / 팔·상체=FK+BEZIER |
| **3** | **AutoPhysics 무인 적용** | **`ap_drive.ps1` (이번 세션 해결)** | **빠졌던 고리.** Switch→ghost→Snap→모달 UIAutomation 자동 Yes→save_current |
| 5 | 루프 서브사이클 추출 | `Scripts/.../extract_subcycle_from_casc.py` | 1 cycle 절단·복제 |
| 6 | 콘택트 포즈 수확 | `Scripts/.../bake_pose_database_from_casc_frame.py` (S03) | 접지 이벤트 기반 |
| 7 | FBX export + UE import | `run_cascadeur_to_ue_anim_pipeline.ps1` | 루트모션 bake 포함 |

**통합 오케스트레이터** = `Local/Scripts/run_locomotion_pipeline.ps1` (전방 소스 → 방향변형 → AutoPhysics 체인). 검증 후 `Scripts/`로 승격 예정.

## 3. 이번 세션 핵심 해결 (AutoPhysics 무인 적용)

상세 = registry S02 ③. 요지:
- AutoPhysics는 헤드리스 call_action no-op → **GUI 인스턴스 주입** 필요(Start-Process + `--run-python-code` 주입, 프로세스 수 불변 확인).
- Switch → ghost 계산(로그 `Autophysics core finished`). Snap → **모달 2개**(① "missing keyframe frame 51" ② "secondary motion … turn off after snap?")가 블로커였음.
- 해결: 모달은 top-level 창이 아니라 메인윈도우 내부 **QML 다이얼로그**(`BaseButtonsDialog_QMLTYPE`). **UIAutomation `RootElement` Descendants에서 `Name="Yes"` FindAll → InvokePattern.Invoke** 로 자동 확인(`yes_clicks=2` 실증).
- 저장 = `dsm.save_current_scene()` (비대화형). `save_scene_as`는 Save-As 다이얼로그 띄워 금지. 넘버드 출력 = 로드 전 복사.
- 검증 = COM 트래젝토리 변화(키 밀도 `is_key`는 부적합 지표).

## 4. 검증 상태

- ✅ **검증**: 스테이지 1(Phase B)·1b·5·6·7(기존), **3(AutoPhysics, 이번 세션, `AP_DONE yes_clicks=2`)**, 1c(R06 라운드트립).
- ✅ **통합 체인 검증(2026-06-26) — 완결 에셋(FBX)까지**: `run_locomotion_pipeline.ps1`로 **F 소스 → 방향변형 R(COM +Z119 → −X119 90° 회전 확인) → AutoPhysics 무인 적용 → FBX export(`Ho_StepGen_D119_FK_R.fbx`, UE AnimSequence 호환)** 를 사람 개입 0으로 완주. 즉 파이프라인이 배포 가능한 에셋을 end-to-end 무인 생산함을 실증.
  - FBX export(`export_casc_to_fbx_joints.py`, R02)도 `__file__` prepend 필요(동일 exec 패턴).
- ✅ **메커니즘 배치 실증(2026-06-26)**: `run_locomotion_pipeline.ps1` 8방향 무인 배치 → 방향변형→AutoPhysics→FBX 체인이 8방향 모두 `ok_fbx` 완주(`Local/Generated/walkloop8/`).
- ⚠️ **정정(중요): 이 8개는 Walk Loop이 *아니다*.** 소스 `Ho_StepGen_D119_FK`가 2키 idle→2보→idle(~53f)인 **1-step source**라, 산출도 **방향별 단일 스텝**. **Loop 기준 = 최소 3 cycle**(registry S02 5단계: steady 1 cycle 수확 + 3× 복제. GASP `Walk_Loop_F`=120f≈4cycle). 따라서 8개는 카탈로그 `Cbt_Neutral_Walk_Loop_*`가 **아니라** "방향별 1-step source 후보".
- ◻ **Loop 생산 미완 = S02 2단계(연속 걷기, 다중 cycle)·4단계(정련)·5단계(수확+3×복제)**. 메커니즘(방향·물리·export)은 검증됐으나 **cycle 생성 단계가 빠져 Loop이 안 됨.**
- ★ **Loop 정규 공정 = "전환 버리고 중간 수확" (조남영 2026-06-28, 빠져 있던 필수 근거 — registry S02 5단계에도 등재):** 연속 걷기의 **시작·끝 전환 cycle은 관성 처리(물리 보정) 때문에 상체가 앞뒤로 흔들리는 게 일반적**(심하진 않아도 항상 — 정상 물리, 고칠 결함 아님). 등속 steady 중간 cycle만 깨끗. → 공정: **① 5+ cycle 연속 걷기** → **② 가장 깨끗한 중간 cycle 식별**(`probe_cycle_uniformity.py`, 판정은 viewport) → **③ 그 구간만 정련(stage 4)** → **④ viewport로 정련 완벽 확인** → **⑤ 구간 베이크** → **⑥ steady 1 cycle 추출+3× 복제 = 3+ cycle 근동일 Loop** → **⑦ UE5 PSD용 FBX export**. 전환 cycle을 고치지 말고 버린다. **루프 빌더(3× 복제+전진 offset+마감) = 미작성 gap**(`repeat_cycle_copy_test.py`는 복제 메커니즘만 검증, in-place).
- ✅ **forward-F 전투 R<L 보행 viewport 승인(2026-06-28)** = `Ho_GenWalk_fwd_combat_RstanceDown_AP_001.casc`(L:R 56:44). 좌우 비중은 **R 콘택트 포즈 보폭(STANCE_SCALE) 축소+SKIP_L(L 물리 자동생성)** 으로 실현(키 강제 아님). §66 미해결(좌우 비중)이 이로써 해결. 중간 cycle(3,4) viewport "아주 이상적", 전환(1,2,5)은 위 관성 흔들림 → 중간 수확 대상.
  - **핵심 수정**: 검증 스크립트를 `--run-python-code "exec(open(...).read())"`로 호출 시 **`__file__` 미정의 NameError** → 호출 코드에 `__file__=r'<script>';`를 **반드시 prepend**(create_direction 등 `__file__` 사용 스크립트). 이게 통합 1차 실패(`dir_fail`)의 원인이었음.
- ◻ **남은 통합**: 8방향 배치 + 서브사이클(5) + UE export(7)까지 한 체인 연결 / 725 전수 실행.
- ◻ **품질**: 모든 산출은 viewport(조남영) 판정 게이트를 거쳐야 "good". 느슨한 하네스 수렴([[quality-via-loose-harness-not-forcing]]).

## 5. 다음 (생산 진입)

1. 오케스트레이터 통합 테스트(F→R 등 1~2방향, 방향변형→AutoPhysics→viewport).
2. 통과 시 `Local/Scripts/{ap_drive.ps1, ap_inject_*.py, run_locomotion_pipeline.ps1}` → `Scripts/Cascadeur/Automation/` 승격(유실 방지).
3. 우선순위(위상정렬은 제약일 뿐; 전방 Walk Loop = 베이스 검증 게이트 1순위, viewport 통과 전 fan-out 금지)대로 배치 생산 + viewport 수렴.

## 6. 2026-06-28 최신화 — 연속걷기 빌드 위치 복원 + 무미끄러짐 보폭 역산(S05)

상세 = `../cascadeur-rnd-handoff-2026-06-28.md`, 레지스트리 S02/S05.

- **스테이지 2(연속걷기 빌드) 위치·로직 복원·이식**: 무인 스크립트 `gen_walk_v5_gui.py`가 `Proto_NAVI_UE58\Scripts\AnimationPipeline\Cascadeur\Automation\Local\`에만 있어 유실될 뻔 → `Scripts/Cascadeur/Locomotion/`으로 이식(S02 등재). 로직 = **포인트 클라우드 전신키**(★ Cascadeur 권위채널 = Point, 본/COM 직접 주입 무효): idle@0 + R콘택트@SRC 캡처 → 발자국 산수(플랜트 발 불변 앵커) → idle→콘택트×N_STEPS(T_STEP 간격)→idle 키 → 하체 AI / 팔 Classic+FK 보간 → `AutoPhysicsTool.Switch`. runner `run_fwd_88pct.py`(SRC 31, T_STEP 15, N_STEPS 11, DELTA 94.3=88% 톤). Snap+모달은 `ap_drive.ps1`이 이어받음.
- **forward-F 연속걷기 재현**: GASP `Walk_Loop_F` = 857cm/120f/4cycle → **cycle 214 / step 107 / cadence 30f**. 우리 cadence 30f 일치 — 보폭만 달랐음.
- **무미끄러짐 보폭 역산(S05) 확정·실증**: 미끄러짐 = 콘택트 stance < step + 발 핀 부재. **stance를 step에 맞추면(51→94, gen_walk 신규 `NAVI_STANCE_SCALE`) 무미끄러짐** — 발 접지중 전진 25~37 → 1~6cm, viewport "완벽 해결"(조남영). 속도=step×cadence, **88% GASP Walk=walk 확정**(Codex의 "walk초과"는 ℓ/θ 가정 오류로 폐기). 발 핀 강화 없이 기본 Snap으로 충분했음.
- **root motion**: export 단계 `bake_root_motion_from_pelvis`(PathAware)로 생성 — **작업단계 root=(0,0,0)은 사고 아닌 설계**(조남영 B 파이프라인). 추출(스테이지 5) 전 선행 필요(extract_subcycle이 root frame0 상대 정규화).
- **미해결(다음 세션 재개)**: **좌우 보폭 비중** — 측정 R 우세(L89:R99=47:53)가 (a)SKIP_L artifact인지 (b)blade 비중(전투 pelvis 우회전 → R<L)인지 구분. D119 blade≈0 측정. → **GASP Neutral Walk 좌우 비중 실측**으로 기준 확정(Neutral 50:50 vs 비대칭) 후 `SPACING_PAIR` 배분 → 정련(SKIP_MID)→root bake→추출→3×복제→Rank1 완료.
