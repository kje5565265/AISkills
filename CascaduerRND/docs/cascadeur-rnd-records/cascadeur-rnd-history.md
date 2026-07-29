# Cascadeur R&D 히스토리

> **R&D 트랙: 공유 (A·B 공통)**. [트랙 구분](../cascadeur-rnd-tracks.md)

> Record type: chronological R&D decisions and experiment history.

> Migration note: this document is historical R&D context. Legacy references such as `Scripts/AnimationPipeline/...` and `NaviLog/...` describe the old Proto_NAVI layout. In AnimAutomation, use `Scripts/Cascadeur/...`, `Local/Logs`, `Local/Plans`, and `Local/Dumps` for new work.

## 2026-06-12 문서 간 해석 정리

과거 R&D 노트끼리 충돌해 보이는 내용은 이 history의 해석을 우선해서 정리한다.

현재 해석:

- `v38` = 과거 PoseDatabase/index-era generation-cycle reference였다. 현재는 레거시로 격하하며 새 생성 규칙으로 사용하지 않는다.
- `v54` = index-and-foot-motion-guard 라인의 최신 최고 기록 결과. template-assembly 전환 전의 최고 품질 확인에 사용한다.
- `sourceFrameDelta` = hard production rule이 아니다. 다만 같은 원본 연속 source segment 안에서는 rhythm / velocity / foot-continuity 근거로 사용할 수 있다.
- `PoseDatabase` COM 직접 사후 수정 = pelvis/local pose 평가를 오염시킬 수 있으므로 폐기한다.
- PoseDatabase bake-time COM X/Z 정규화 = bake pipeline이 새 pose 파일 저장 전에 수행하고, 기대한 update/final-pass 흐름을 따를 때 허용한다.
- AI inbetweening = 잘못된 pose 선택을 수리하는 도구가 아니다. 하지만 anchor, timing, support phase, spacing grammar가 유효하면 쓸 수 있다.

v54 라인 이후 전략 방향:

- PoseDatabase 자동화에서 얻은 유용한 기반은 유지한다.
- 독립 정지 포즈 선택을 전체 production model로 보지 않는다.
- foot-motion과 COM continuity 검증을 포함한 template / segment assembly + AI bridge generation 방향으로 이동한다.


> 이 문서는 Cascadeur R&D의 일일 작업 기록입니다.  
> R&D 배경과 방향 전환 이유는 [Cascadeur R&D 개요](./cascadeur-rnd-overview.md)에 기록합니다.  
> Success Notes는 재사용 가능한 성공 규칙, Fail Notes는 재시도 금지 또는 실패 원인, Plan은 현재 검증 방향을 기록합니다.  
> History는 Codex/Claude 세션 기억을 대체할 수 있도록 "언제 무엇을 했는지"를 날짜별로 남깁니다.

## 기록 원칙

- 하루 단위로 실제 진행한 작업, 확인한 산출물, 다음 작업으로 넘긴 판단을 적는다.
- 성공/실패의 자세한 원인 분석은 각각 Success Notes / Fail Notes에 적고, 여기에는 링크와 요약만 둔다.
- 임시 산출물이라도 다음 작업자가 이어받아야 하면 입력 자산, 출력 파일명, 사용 스크립트를 남긴다.
- 방향 전환이 있었으면 "왜 바뀌었는지"를 짧게 남긴다.

## 2026-06-25

### Loop_F 상체 끄덕 — (A)안 강제·검집 보정 전부 실패, 접근 폐기 (Claude)

**결론 먼저:** `Loop_F_even` 이후 끄덕을 없애려 한 **"상체 맞추기"(상체/검집을 가이드값으로 강제·스무딩) 전부 실패**. 리듬을 죽인다. 상세 원인·재시도 금지는 [fail-notes 2026-06-25](./cascadeur-rnd-fail-notes.md) 참고.

**무엇을 했나:** 06-24 진단(autoposing pelvis over-pitch) 후 (A)안 = pelvis+척추 global 회전을 가이드 보간값으로 dense에 강제(`Loop_F_Aupper`) + 스무딩(`Asmooth`) + 검집 global 강제(`Asheath`, 무시됨) + COM 강제(`Acom`, 무시됨) + 검집 루트 local 보정 post-process(`Asheathfix`).

**왜 실패:** 검집을 부드러운 pelvis에 맞추니 **몸 리듬에서 분리돼 혼자/반대로 움직임**(사용자 GUI 확인 — 허리 올라갈 때 검집이 안 따라옴). 자연 리듬과 over-pitch가 같은 pelvis 신호에 엉켜있어 스무딩으로 분리 불가. 검집은 pelvis rigid가 맞고, 끄덕은 소스(autoposing) 진폭에서 줄여야지 상체 덮어쓰기로는 안 됨. pelvis/COM 회전은 autoposing inactive라 강제 자체가 로드 시 덮어써짐.

**산출물(실패 기록용):** `Local/Generated/Loop_F_A{upper,smooth,sheath,com,sheathfix}.casc`. 스크립트 `make_loop_e2e_sparse.py`(`APPLY_A`/`A_SMOOTH`/`UPPER_AI`), `sheathfix_postprocess.py`. 진단 `diag_sheath_*.py`·`diag_find_rotparent.py`·`diag_sheath_hier.py`·`diag_mesh_kink.py`.

**baseline 유지:** `Loop_F_even.casc`(잘 걷지만 끄덕 있음)가 마지막 클린 기준.

## 2026-06-24

### 정면걷기(Loop_F) 상체 끄덕 — 원인 진단 + AutoPhysics/보폭 시도 (Claude)

**배경:** Loop_F sparse-key 빌드(`make_loop_e2e_sparse.py`)가 잘 걷지만, 상체가 희소키 갭마다 앞으로 한 번씩 끄덕(덜그럭)거린다. GASP 원본엔 없는 빌드 아티팩트.

**근본 원인 (측정 확정):**

- 상체 lean이 갭마다 9°↔18° 진동(head 7→23°), 갭 중간이 peak. 모든 척추 레벨 진폭이 거의 동일(spine_01~head 다 ~15°, head/spine_01=1.06) → **pelvis 회전이 통째로 끄덕**이고 상체는 FK로 라이드. spine 휨이 아님.
- GASP 원본 pelvis lean은 steady(head 진폭 4.4°). **우리 빌드는 ~16° = GASP의 3.7배 over-pitch.**
- 원인 = **autoposing**(모캡 DB 학습 AI)이 COM/발 위치에서 pelvis 회전을 resolve하는데, 학습 스타일이 GASP보다 과하게 pitch한다. (Active=우리가 지정한 COM/발, Inactive=pelvis는 AI가 추론)

**시도 1 — AutoPhysics:**

- `--run-script`는 presenter_lib가 링크됨(헤드리스 `--run-python-code`와 다름)이지만 **배치 모드(커맨드 실행 후 종료) + offscreen** → 비동기 `call_action` 큐가 이벤트 루프를 못 돌려 AutoPhysics가 안 돈다. 창 강제(QT_QPA_PLATFORM=windows)해도 배치 종료라 동일. 동기 API 없음(`AutoPhysicTool`=turn_off만, `InbetweeningTool`=param만). **→ AutoPhysics는 라이브 인터랙티브 GUI 콘솔에서만 가능**(computer-use 또는 수동 타이핑).
- 수동 GUI로 실제 적용 → **상체 끄덕에 효과 미미**(상체는 hold/Bezier라 AutoPhysics의 하체 COM 재솔브가 안 건드림). 2026-06-10 예측과 일치.
- 인프라 남김: `Local/Scripts/navi_ap*.py`(`--run-script` 커맨드 + `scene_opened` 이벤트 wrapper, install 폴더에 admin 복사). 자세한 원인분석은 fail-notes 참고 권장.

**시도 2 — 보폭(STRIDE) 축소** (가설: 보폭↓ → autoposing 끄덕↓): `make_loop_e2e_sparse.py`에 `STRIDE` env 추가(COM+발 전진축을 frame-0 기준으로 압축).

- spine01/head 진폭: 1.0=15/16, 0.8=10.6/12, 0.6=15/12, 0.4=15/12, 0.2=10/9. travel≈STRIDE×857.
- **erratic(비단조) + plateau ~10°, GASP 목표 5°엔 못 미침.** 덴스키(키 촘촘)는 오히려 악화(발 위치 더 캡처 → over-pitch 더 추론). **→ 보폭은 부분 완화(~35%)만, 완전한 fix가 아님**(autoposing baseline over-pitch가 핵심).

**다음 방향:** pelvis 회전 **스무딩**(`finalize_imported_anim_sequence.py` rhythmB류, post). GASP 강제(A안=AI 다리와 mismatch 위험)가 아니라, autoposing 결과의 고주파 끄덕만 깎는 방식이라 AI와 안 싸운다. 보폭 0.8을 베이스로 + 스무딩.

**산출물:** `Local/Generated/Loop_F_even.casc`(STRIDE 1.0)·`Loop_F_s08/s06/s04/s02.casc`. 측정 스크립트 `Local/Scripts/analyze_jitter.py`·`analyze_jitter_source.py`.

## 2026-06-05

### PoseDatabase 색인 기반 Reface FL90 L 전환 재시도

오늘은 새로 구축한 PoseDatabase 색인 정보를 사용해서 `MH_M_Neutral_Walk_Reface_Start_F_L_090` UE transition trajectory를 Cascadeur L 전환 파일로 다시 생성하는 실험을 진행했다.

목표는 다음과 같았다.

```text
UE transition trajectory가 요구하는 큰 동작 의도는 유지한다.
실제 자세 품질은 애니메이터가 만든 PoseDatabase를 우선 사용한다.
색인 정보로 현재 구간에 맞는 redirect / forward walk 포즈를 고른다.
AI / Bezier inbetweening을 누락하지 않는다.
```

### 오늘 확인한 산출물

주요 확인 대상은 아래 버전들이다.

```text
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_NewRedirectPose_v28_V25RuleFixed.casc
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_NewRedirectPose_v29_IndexedDenseRedirect.casc
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_NewRedirectPose_v29_IndexedDenseRedirect_Sparse.casc
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_NewRedirectPose_v30_IndexedStable.casc
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_NewRedirectPose_v31_IndexedRoleGuard.casc
```

관련 계획 파일과 검증 로그는 아래에 남았다.

```text
NaviLog/pose-placement-plans/weighted-reface-pose-placement-plan-v30-indexed-stable.json
NaviLog/pose-placement-plans/weighted-reface-pose-placement-plan-v31-indexed-role-guard.json
NaviLog/verify-keyframes-v30.json
NaviLog/verify-interpolation-v30.json
NaviLog/verify-keyframes-v31.json
NaviLog/verify-interpolation-v31.json
```

### v29 실패: sparse cleanup 이후 AI / Bezier 정보 손실

`v29`는 색인 시스템을 사용하고 0~20 초반 redirect 구간에 키를 촘촘히 넣는 실험이었다.

확인 결과 문제는 다음과 같았다.

- 10~17프레임에 키가 과하게 촘촘히 들어가 발이 스케이트처럼 미끄러졌다.
- 최종 sparse 파일에서 모든 section interpolation이 `STEP`으로 남았다.
- 비어 있는 구간에 AI / Bezier inbetweening이 적용되어야 하는데, cleanup 이후 보간 설정 복구가 빠져 있었다.

확인된 원인:

```text
cleanup_casc_keys_to_pose_plan.py가 key를 정리한 뒤 normalize_sections를 호출하면서 section interpolation이 STEP으로 재정리되었다.
그 뒤 walk_source_style_upper_body_bezier 규칙을 다시 적용하지 않아 최종 파일에 AI / Bezier가 남지 않았다.
```

조치:

- `cleanup_casc_keys_to_pose_plan.py`에 cleanup 이후 interpolation 복구 단계를 추가했다.
- `verify_casc_interpolation_sections.py`를 추가해 저장된 `.casc`의 section 분포를 확인할 수 있게 했다.

### v30 결과: 0~20은 개선, 걷기 구간에 같은 포즈 반복 발생

`v30`은 v29의 과밀 키를 제거하고, 안정적인 sparse key 구조에 색인 시스템을 얹은 실험이었다.

검증 결과:

```text
key frames = 0,5,10,15,20,30,35,40,45,50,55,60,65,70,75,80,85,90,95,100,105,110,115,120,125,130,135,140,145,150
interpolation = AI=58, STEP=18, CLAMPED_BEZIER=290, BEZIER=174
```

사용자 확인:

- 0~20프레임은 v29보다 훨씬 부드러워졌다.
- 약간의 발 미끄러짐은 남았지만 감당 가능한 수준이었다.
- 다만 20~30프레임 사이에 키가 없어, 20부터 실제 걷기 시작으로 넘어가는 접합부에는 보조 키가 필요해 보였다.
- 35/40, 55/60처럼 같은 poseId가 연속으로 선택되는 문제가 있었다.

확인된 원인:

```text
sourceFrameHintScore가 너무 강했다.
원본 프레임 번호는 provenance / phase hint일 뿐인데, 실제 선택 점수에서는 role 불일치보다 강하게 작동했다.
또한 직전 key와 같은 poseId를 다시 선택하는 것을 막는 continuity penalty가 없었다.
```

중요 반성:

```text
v30에서 20~30 사이에 key가 없었던 이유는 v25/v28의 안정 key 목록을 그대로 참고했기 때문이다.
이번 작업은 기존 결과 복제가 아니라 새 규칙 안정화 과정이므로, 이전 버전의 key 목록은 참고값일 뿐 공통 규칙처럼 복사하면 안 된다.
```

### v31 결과: 중복 poseId는 제거했지만 걷기 리듬이 깨짐

`v31`은 다음 보정을 넣은 실험이었다.

- 25프레임 key 추가
- source frame hint score 제한
- role mismatch penalty 추가
- 직전 poseId 반복 선택 penalty 추가
- `left_passing` / `right_passing`을 서로 호환으로 보지 않도록 수정

검증 결과:

```text
key frames = 0,5,10,15,20,25,30,35,40,45,50,55,60,65,70,75,80,85,90,95,100,105,110,115,120,125,130,135,140,145,150
interpolation = AI=60, STEP=18, CLAMPED_BEZIER=300, BEZIER=180
adjacent duplicate poseId = none
```

사용자 확인:

- 10~20프레임 회전하면서 도는 구간은 좋아졌다.
- 0~20 전체 품질은 v30보다 나빠졌다.
- 20~35 이후 걷기 구간은 한쪽 발로 콩콩이 점프하듯 보였다.
- 35 이후도 걷기가 아니라 한쪽 발을 기준으로 계속 튀는 느낌이 생겼다.

확인된 원인:

```text
v31은 role / support를 너무 강하게 맞추려다 자연스러운 애니메이터 포즈 순서를 망쳤다.
프레임별 독립 선택 방식이라 이전/다음 포즈와의 흐름을 보지 못했다.
25프레임을 추가했지만 redirect에서 forward walk로 넘어가는 bridge 흐름으로 선택한 것이 아니라, 해당 프레임의 점수만 보고 독립 선택했다.
```

### UE transition과 애니메이터 PoseDatabase 시간축 차이 확인

UE transition `MH_M_Neutral_Walk_Reface_Start_F_L_090.motion-analysis.json`의 0~40프레임 support phase를 확인했다.

UE transition 기준:

```text
0~9    right support
10~20  left support
24~35  right support
38~40  left support
```

PoseDatabase 색인 기준:

```text
redirect_ll_01_right_contact_f005            source 5   support right
redirect_ll_04_right_contact_f011            source 11  support right
redirect_ll_05_left_contact_f012             source 12  support left
redirect_ll_09_left_contact_f016             source 16  support left
redirect_ll_10_end_f017                      source 17  end
forward_walk_loop_left_contact_f030          source 30  support left
forward_walk_loop_left_passing_f038          source 38  support left
forward_walk_loop_right_contact_f043         source 43  support right
forward_walk_loop_right_contact_settle_f045  source 45  support right
```

여기서 중요한 점:

- UE transition과 애니메이터 원본 redirect / forward walk의 foot phase는 100% 일치하지 않는다.
- UE GASP locomotion은 요구 동작의 trajectory / timing 참고 자료이며, 최종 포즈 정답은 아니다.
- 애니메이터 PoseDatabase를 사용하는 목적은 UE trajectory를 그대로 복제하는 것이 아니라, UE가 요구하는 큰 동작 의도에 맞춰 애니메이터 포즈를 자연스럽게 재구성하는 것이다.

따라서 `UE supportPhase hard gate`도 정답이 아니다.

```text
UE supportPhase는 미끄럼 / 콩콩이 / 지지발 순간이동을 감지하는 continuity check로 사용한다.
하지만 PoseDatabase 포즈 선택은 구간의 큰 동작 의도와 애니메이터 원본 source sequence의 자연스러운 phase 순서를 우선한다.
```

### 오늘 결론

색인 시스템 자체는 폐기하지 않는다.

다만 오늘 실험으로 아래 방식은 실패로 본다.

```text
source frame 번호를 강한 선택 기준으로 쓰기
프레임별 독립 점수만으로 포즈 선택하기
UE supportPhase를 hard gate로 삼기
이전 성공 버전 key 목록을 새 규칙처럼 그대로 복사하기
같은 poseId 중복만 막으면 걷기 리듬이 좋아질 것이라고 가정하기
```

다음 방향은 다음과 같다.

```text
색인은 후보 필터와 설명 자료로 유지한다.
source frame은 provenance / phase hint로만 사용한다.
구간별로 어떤 애니메이터 source sequence를 쓸지 먼저 고른다.
선택한 source sequence 안에서는 자연스러운 phase 순서를 유지한다.
UE transition은 회전량, 이동 경로, 큰 동작 의도, 미끄럼 감지 기준으로 사용한다.
```

### 다음주 월요일 우선 재시도 순서

월요일에는 바로 v32를 만들지 말고, 먼저 아래 순서로 작은 검증부터 진행한다.

1. `v30`과 `v31`의 0~40프레임 pose placement를 표로 다시 비교한다.
   - 확인 기준: poseId, source sequence, source frame, phase, support foot, UE supportPhase
   - 목적: 어떤 구간에서 UE trajectory와 PoseDatabase phase가 엇갈렸는지 명확히 표시한다.

2. L 전환을 구간 단위로 다시 나눈다.
   - 방금 샘플 기준 후보:
     - 0~20: `AS_M_CombatIdle_To_Walk_Redirect_LL`
     - 20~30: redirect에서 forward walk로 넘어가는 bridge
     - 30 이후: `AS_M_Combat_Walk_Loop_F`
   - 주의: 이 프레임 값은 방금 L 테스트 샘플 기준이며, 공통 규칙으로 고정하지 않는다.

3. 각 구간에서 사용할 source sequence와 phase 순서를 먼저 정한다.
   - redirect 구간은 `redirect_ll_*`의 원본 phase 순서를 우선 유지한다.
   - forward walk 구간은 `AS_M_Combat_Walk_Loop_F`의 걷기 phase 순서를 유지하되, 최종 key frame에 그대로 source frame을 대응시키지 않는다.

4. `UE supportPhase`는 hard gate가 아니라 continuity warning으로 사용한다.
   - 같은 지지발만 반복되어 콩콩이처럼 보이는지 확인한다.
   - 디딤발이 갑자기 큰 폭으로 이동하는지 확인한다.
   - UE와 다르다는 이유만으로 후보를 제외하지 않는다.

5. 20~30 bridge 구간을 별도 실험한다.
   - 목적: 20프레임 redirect end와 30프레임 forward walk 시작 사이를 어떤 포즈로 이어야 자연스러운지 확인한다.
   - 바로 전체 0~150을 만들지 말고, 먼저 0~40 짧은 CASC 또는 placement plan으로 확인한다.

6. v32는 위 검증 뒤 생성한다.
   - v32 목표:
     - v30의 0~20 부드러움 유지
     - 20~35 콩콩이 제거
     - 35/40, 55/60 같은 동일 포즈 반복 제거
     - AI / Bezier inbetweening 유지

## 2026-06-02

### AS_M_Combat_Walk_Loop_F 기반 정면걷기 PoseDatabase 재추출

- 애니메이터가 새로 전달한 정면 걷기 루프 파일 `AS_M_Combat_Walk_Loop_F.casc`를 `.\Cascadeur_Animater`에서 확인했다.
- `extract_combat_walk_f_forward_poses.py`를 사용해 0~160프레임 분석 JSON/CSV를 다시 생성했다.
- 분석 결과 0~120프레임은 발/골반 데이터가 정상적으로 평가되지만, 130~160프레임은 발/골반 값이 비어 포즈 후보에서 제외했다.
- `bake_pose_database_scene_from_evaluated_frame.py`를 순차 실행해 0~120프레임 10프레임 간격의 정면걷기 루프 PoseDatabase 후보 13개를 생성했다.
- 출력 위치:

```text
.\Cascadeur_PoseDatabase\forward_walk_loop_*.casc
```

- 검증 결과:
  - 생성 파일 수: 13개
  - 각 파일은 1프레임 포즈 파일로 저장됨
  - 베이크 로그 기준 최대 검증 거리: 0.002437cm 이하
- 포즈 목록과 원본 계보는 [cascadeur-rnd-pose-database.md](../cascadeur-rnd/cascadeur-rnd-pose-database.md)의 `2026-06-02 전투자세 정면걷기 포즈 추출` 항목에 갱신했다.

### AS_M_CombatIdle_to_Walk_redirect 기반 방향 전환 PoseDatabase 추출

- 애니메이터가 전달한 `AS_M_CombatIdle_to_Walk_redirect_*.casc` 8개 파일을 방향 전환 한걸음 포즈 소스로 사용했다.
- 대상 방향은 `B`, `BL`, `BR`, `F`, `FL`, `FR`, `LL`, `RR`이다.
- B 파일 분석 기준 0~20프레임은 발/골반 데이터가 정상적으로 평가되지만, 25프레임 이후는 값이 비어 있어 유효 추출 구간을 0~20프레임으로 정했다.
- 각 방향에서 0, 5, 10, 15, 20프레임을 뽑아 시작, 회전 초반, 회전 중간, 회전 후반, 도착/접지 포즈로 분류했다.
- `bake_redirect_pose_database.py`를 추가해 Cascadeur 한 실행 안에서 8개 파일을 순차 로드하고 40개 포즈를 베이크했다.
- 출력 위치:

```text
.\Cascadeur_PoseDatabase\redirect_*.casc
```

- 검증 결과:
  - 생성 파일 수: 40개
  - 각 방향별 후보 수: 5개
  - 베이크 로그 기준 최대 검증 거리: 0.004175cm 이하
- 포즈 목록과 원본 계보는 [cascadeur-rnd-pose-database.md](../cascadeur-rnd/cascadeur-rnd-pose-database.md)의 `2026-06-02 전투자세 방향 전환 한걸음 포즈 추출` 항목에 기록했다.

### 모션매칭 추저/PSD staging 구성 (엔진 작업, Claude)

- 케스케이더로 만들 전투 로코모션을 모션매칭에 붙이기 위한 추저(Chooser)·PoseDatabase staging 작업을 UE 에디터에서 진행했다. 상세 구조·표·PSD별 애니 목록은 [cascadeur-rnd-ue-sequence-analysis.md](../cascadeur-rnd/cascadeur-rnd-ue-sequence-analysis.md) §7에 단일 기록(Codex 공유용).
- **라이브 추저 구조 확인**: `ABP_Hero_Base → CHT_Hero_Master → (Is Defending) CHT_Hero_Guard / (Is Combat Mode) CHT_Hero_Combat_v2 / (그 외) Dense`. 마스터 0번 행이 Is Defending 이라 가드 중이면 전투보다 먼저 Guard 추저로 빠진다 → 가드는 별도 추저가 전담 중. MMD 폴더에 기획자 실험 잔재 추저 다수(라이브는 Master/Combat_v2/Guard/Dense 4개만 실선택).
- **가드 처리 결정**: 가드 = 홀드 방어 → 별도 스탠스 유지(라이브 구조와 동일). staging `CHT_Hero_Cascadeur_Combat`은 전투(방어 아님) 진입만 하므로 그 안의 `Is Defending=참` 가드 행(PSD_Guard_* 3개)을 제거(수동).
- **폴더 정리**: `MMD/Cascadeur/`(추저) + `MMD/Cascadeur/PSD/`(DB) 신설. `CHT_Hero_Cascadeur_Combat` / `_Guard` 이동(둘 다 참조 0, 안전).
- **Combat Idles 파일럿 (완료)**: 해당 하위 추저가 가리키던 PSD 7개를 `EditorAssetLibrary.duplicate_asset` 으로 복사해 `PSD_Cascadeur_Combat_*` 생성, 추저 7행을 복사본으로 재연결(수동). 복사라 GASP 스키마/샘플링/선택 룰 유지 — 이후 각 PSD 안 애니만 케스케이더 결과물로 교체.

```text
MMD/Cascadeur/PSD/PSD_Cascadeur_Combat_Dense_Stand_TurnInPlace / _Sprint_Stops / _Run_Stops / _Walk_Stops / _Idle_Lands_Light / _Idle_Lands_Heavy
```

- **대기(Idle) 슬롯 정정**: 처음 `PSD_Combat_Idle` 복사본(`PSD_Cascadeur_Combat_Idle`, 스키마 `PSS_Navi_Combat_Default` = 비-GASP)을 썼으나 폐기. GASP는 대기를 `PSS_Idle` 전용 스키마(`PSD_Dense_Stand_Idles`)로 두므로, 대기도 `PSD_Dense_Stand_Idles` 복사본(`PSD_Cascadeur_Combat_Dense_Stand_Idles`, PSS_Idle)으로 전환 예정. 삭제는 사용자 직접.
- **제약 메모**: 추저 행 편집은 Python 자동화 불가(`ResultsStructs`/`NestedObjects` 미노출) → 추저 에디터 수동. PSD 생성·복사·애니 교체는 자동 가능.
- **남은 작업**: Cascadeur_Combat 나머지 하위 추저(Combat Walks/Runs/Sprint/InAir/Crouch) + Cascadeur_Guard PSD 준비, 각 PSD 애니 교체, 최종 마스터 배선(Combat_v2/Guard → Cascadeur 세트 교체).

## 2026-06-01

### Combat_Walk_F 기반 방향별 걷기 R&D 결론 정리

- 전투자세 정면 걷기 원본 `Combat_Walk_F.casc`를 이용해 L/R/B 방향 걷기 생성을 검증했다.
- 초반에는 0~160프레임 전체를 방향별 걷기로 변환하려고 했으나, 긴 구간에서 AI/Bezier 보간이 점프, 팔/발 꼬임, 상체 뒤틀림을 반복적으로 만들었다.
- 0~20프레임 짧은 구간에서는 20프레임 `Center of mass` position/rotation 변경과 15프레임 `Hand_R` 보정만으로 자연스러운 회전 진입이 가능하다는 결론을 얻었다.
- AI 인비트위닝을 다시 실행하지 않고 원본 F를 복사한 뒤 15프레임, 20프레임만 수정하고 21~160프레임을 제거하는 방식으로 L/R/B 스타트 클립을 생성했다.
- 생성 결과물:

```text
.\Cascadeur_Auto_Result\Combat_Walk_L.casc
.\Cascadeur_Auto_Result\Combat_Walk_R.casc
.\Cascadeur_Auto_Result\Combat_Walk_B.casc
```

- 검증 결과:
  - L/R/B 모두 20프레임 COM 값이 방향별로 저장됐다.
  - 주요 레이어는 0, 20프레임 키만 남겼다.
  - `Hand_R` 레이어는 0, 15, 20프레임 키를 유지했다.
  - `Weapon_L/R` 레이어는 원본처럼 0프레임 키만 유지했다.
- 성공으로 남길 내용:
  - 0~20프레임 방향 전환 스타트 클립 생성 규칙은 `cascadeur-rnd-success-notes.md`에 기록했다.
- 실패로 남길 내용:
  - 0~160프레임 전체 방향별 걷기 자동 변환 시도와 긴 구간 AI/Bezier 재생성 실패는 `cascadeur-rnd-fail-notes.md`에 기록했다.
- 다음 판단:
  - 자유 이동용 방향 데이터는 `Combat_Walk_F` 장거리 전진 보행 원본 1개와 방향별 0~20프레임 회전 진입 클립을 조합하는 방향으로 검증한다.

### Combat_Walk_F 기반 수직 4방향 제작

- 애니메이터가 전달한 `Combat_Walk_F.casc`를 기준으로 전투자세 정면 걷기 원본을 확인했다.
- 원본은 단순 시작/끝 이동이 아니라 0~160프레임 동안 4걸음 전진을 세밀하게 잡은 파일이라, COM 끝점 한두 개만 바꾸는 방식으로는 L/R/B를 만들 수 없다고 판단했다.
- Cascadeur 전역 좌표 기준으로 전진축은 `+Z`이며, `Center of mass`는 0프레임에서 160프레임까지 약 586cm 전진하는 것을 확인했다.
- 초록색 타임라인 구간은 Cascadeur Bezier curve이므로, 키 몇 개만 이동하면 구간 중간 보간이 원본 전진 방향을 유지해 캐릭터가 왔다 갔다 하는 문제가 생길 수 있다고 정리했다.

### 방향 변환 자동화 방식 변경과 피드백

- 기존 `create_direction_from_front_com.py` 계열의 sparse COM 키 방식은 이번 전투 걷기 파일에 부적합하다고 판단했다.
- 첫 실험으로 원본 `Combat_Walk_F.casc`의 모든 Transform global position/rotation을 0~160프레임 단위로 캐시해 회전하는 방식을 시도했으나, 시작 프레임부터 메시 전체가 회전되어 원본 정면 시작 자세가 깨지는 문제가 있었다.
- 사용자 피드백 기준으로 "처음에는 정면을 보고 있다가 약 10프레임에서 목표 방향을 바라본 뒤 그 방향으로 걷는 방식"이 필요하다고 정리했다.
- 최종적으로 L부터 하나씩 검증하기 위해 새 스크립트 `Scripts/AnimationPipeline/Cascadeur/Automation/create_direction_from_front_com_keys.py`를 추가했다.
- 1차 재작업은 `Center of mass` 키만 수정했으나, 사용자 검수에서 `Hand_R`, `Pelvis`처럼 사람이 직접 찍은 개별 파란 키도 함께 방향 변환해야 한다는 누락점이 확인됐다.
- 최종 L 재작업은 `layer.key_frame_indices()`와 `layer.obj_ids`를 기준으로 실제 authored key가 찍힌 object들을 수집하고, 0프레임은 원본 유지, 10프레임은 목표 방향 회전 키 추가, 10프레임 이후 authored key 전체를 목표 방향으로 회전 적용하는 방식으로 변경했다.
- `EdgeView_*`와 `_LimbDir_` 보조 노드는 Cascadeur가 직접 global transform 수정을 허용하지 않거나 시각 보조/방향 보조 성격이므로 회전 대상에서 제외했다.
- 메시 깨짐 피드백 이후 `SKM_*` 메시와 `Joint` behaviour를 가진 실제 본/조인트는 직접 수정하지 않고, `MainPoint` / `AdditionalPoint` / `DirectionPoint` / `Box` / `Rigid` / spline helper / `Center of mass` 컨트롤만 회전 대상으로 좁혔다.

### 산출물과 검증

- 첫 실험으로 L/R/B 파일을 생성했지만, 사용자 검수에서 R은 시작부터 회전되어 있고 L은 F와 이동 방향이 같아 보이며 L의 시작 프레임 메시가 깨지는 문제가 확인됐다.
- 따라서 현재 유효 검증 대상은 새 COM 키 방식으로 다시 생성한 L 파일 하나다.

```text
.\Cascadeur_Auto_Result\Combat_Walk_L.casc
```

- 최종 L 생성 로그 기준:
  - authored frame count: 22
  - authored frames: `[15, 20, 32, 33, 40, 48, 51, 53, 60, 71, 80, 91, 95, 100, 112, 120, 128, 134, 140, 149, 156, 160]`
  - authored object count: 148
  - failed updates: 0
- 사용자 검수에서 `Weapon_L/R`은 원본 F에서도 키가 `[0]`만 있는 것이 재확인되어, L 결과도 같은 구조로 되돌렸다.
- 10프레임 방향 전환 키는 `Center of mass`가 속한 큰 레이어에 추가되면서 Leg/Foot 쪽에도 추가 키가 생기는 부작용이 있어 제거했다.
- 최종 L 결과는 새 프레임을 만들지 않고 원본 authored key frame 구조를 유지한 상태에서 기존 컨트롤 키 값만 좌측 방향으로 회전한다.
- 저장 후 L 파일을 다시 열어 `Center of mass`, `pelvis`, `hand_r`, `Weapon_r` 샘플 위치를 확인했다.
- `Center of mass` 재오픈 검증 결과:
  - 0프레임: `x=-3.693, y=90.325, z=5.478`
  - 10프레임: `x=11.477, y=92.920, z=5.000`
  - 15프레임: `x=30.350, y=99.247, z=7.073`
  - 20프레임: `x=68.007, y=90.805, z=3.966`
  - 160프레임: `x=581.889, y=89.488, z=6.463`
- `hand_r`와 `Weapon_r`도 15프레임 authored key 기준으로 좌측 방향 위치가 반영된 것을 확인했다.
- 다음 확인은 Cascadeur 뷰포트에서 새 L 파일을 실제 재생했을 때 10프레임 전후 회전 타이밍, 발 미끄러짐, 무기 방향이 기대와 맞는지 육안 검수하는 것이다.

### L 메시 깨짐 원인 비교와 위치-only 테스트

- 원본 `Combat_Walk_F.casc`와 생성된 `Combat_Walk_L.casc`를 0~20프레임 범위로 덤프해 비교했다.
- 비교 결과 원본과 L의 레이어 키 구조 차이는 없었고, `Weapon_L/R`도 원본처럼 0프레임 키만 유지되는 것이 맞다고 확인했다.
- 깨짐 원인은 키 누락보다 변환 적용 범위가 과한 쪽으로 좁혔다. 기존 L 생성에서는 authored control 138개를 대상으로 위치 1179개, 회전 806개를 수정했으며, `Box`, `Rigid`, finger/weapon 보조 회전까지 함께 바뀌어 리그 해석이 틀어질 수 있다고 판단했다.
- 원인 확인용으로 `NAVI_CASCADEUR_ROTATION_SCOPE=com_only`, `NAVI_CASCADEUR_TOUCH_LAYER_KEYS=0` 모드를 추가하고 `Combat_Walk_L_PosOnly_Test.casc`를 생성했다.
- 위치-only 테스트는 같은 authored frame 22개와 object 138개를 사용하되 위치 1179개, 회전 8개만 수정했고 failed updates는 0이었다.

```text
.\Cascadeur_Auto_Result\Combat_Walk_L_PosOnly_Test.casc
```

### COM 단독 수정 가설 검증

- 사용자가 `Combat_Walk_F_After.casc`에서 20프레임의 `Center of mass` position/rotation만 변경했을 때 자연스럽게 전신이 따라오는 것을 확인했다.
- 같은 조건을 코드로 재현하기 위해 `Combat_Walk_F_Before.casc`를 복사한 뒤 After의 20프레임 COM position/rotation만 이식해 `Combat_Walk_F_ComOnly_CodeTest.casc`를 생성했다.
- 코드 생성 결과도 Before 대비 20프레임 `pos.global`이 491개 오브젝트에서 변경되었고, 분류는 Joint 347개, Box/Rigid/SplineHelper 96개, TrajectoryControl 35개, OtherTransform 8개, LimbDir 4개, COM 1개였다.
- `Combat_Walk_F_ComOnly_CodeTest.casc`와 사용자가 만든 `Combat_Walk_F_After.casc`의 20프레임 위치 값 차이는 모든 비교 대상에서 0.01cm 이하였고, 평균 차이는 약 0.00016cm였다.
- 결론: Cascadeur Python에서 개별 컨트롤을 직접 회전시키는 방식보다, authored key 프레임마다 `Center of mass`의 position/rotation만 목표값으로 바꾸고 `run_update`를 통해 Cascadeur 솔버가 전신 리그를 재계산하게 하는 방식이 UI 작업과 일치한다.

```text
.\Cascadeur_Auto_Result\Combat_Walk_F_ComOnly_CodeTest.casc
```

### Codex 앱 Computer Use 작업 전 인계 메모

- Codex 앱의 Computer Use를 켠 새 세션에서는 먼저 이 `cascadeur-rnd-history.md`의 `2026-06-01` 항목을 읽고 시작한다.
- 지금까지의 핵심 결론은 "개별 컨트롤/Joint/Box/Rigid를 직접 수학적으로 회전시키면 메시가 깨지고, `Center of mass` position/rotation만 바꾸면 Cascadeur solver가 전신 리그를 자연스럽게 재계산한다"이다.
- `Combat_Walk_F_Before.casc`를 복사한 뒤 20프레임 COM position/rotation만 사용자가 만든 `Combat_Walk_F_After.casc` 값으로 이식한 `Combat_Walk_F_ComOnly_CodeTest.casc`는 사용자 GUI 작업 결과와 0.01cm 이하 오차로 일치했다.
- 따라서 다음 자동화의 기본 방향은 "목표 방향으로 직접 모든 컨트롤을 회전"이 아니라 "필요 프레임에서 COM만 이동/회전시키고 Cascadeur solver가 나머지를 풀게 하기"이다.
- 이 방향으로 `Combat_Walk_L_ComOnly_AllAuthored_Test.casc`를 만들었다. 이 테스트는 모든 authored key frame `[15, 20, 32, 33, 40, 48, 51, 53, 60, 71, 80, 91, 95, 100, 112, 120, 128, 134, 140, 149, 156, 160]`에서 COM만 L 방향으로 이동/회전시켰다.
- 결과는 기존 L보다 훨씬 자연스러워졌지만, 15프레임에서는 양발이 겹쳐 보이고 71프레임에서는 포즈가 꼬이는 문제가 남아 있다. 이는 "모든 authored frame에 COM 키를 넣는 것"이 항상 정답은 아니며, partial key frame마다 COM을 넣을지/원본 보간에 맡길지를 분류해야 함을 의미한다.
- Computer Use로 Cascadeur GUI를 직접 볼 수 있다면, 다음 세션의 우선 작업은 `Combat_Walk_L_ComOnly_AllAuthored_Test.casc`를 열어 15프레임과 71프레임을 눈으로 확인하고, 해당 프레임에서 사용자가 손으로 하는 COM 이동/회전 보정 절차가 어떤 값과 선택 상태를 만드는지 기록하는 것이다.
- 기존 결과 파일은 덮어쓰지 말고, GUI 실험 결과는 별도 이름으로 저장한다.
- 이후 사용자가 만든 L 결과와 AI/Bezier 구간을 비교하기 위해, Codex 쪽에서도 원본 F에서 다시 `Combat_Walk_L_Codex_COMOnly_Reeval_Test.casc`를 생성했다. 이 파일은 모든 authored frame에서 COM만 L 방향으로 이동/회전시킨 뒤 저장 전에 0~160프레임을 순회해 8/15/20/71프레임에서 update를 강제로 한 번 더 호출한 비교용 산출물이다.
- 이 비교용 파일의 71프레임 COM 변환은 `x=-5.567, y=92.632, z=268.262`에서 `x=259.090, y=92.632, z=7.352`로 들어갔다.
- 사용자가 만든 `Combat_Walk_L_WindowUse_ComOnly.casc`의 20프레임 COM 값을 원본 F 복사본에 그대로 이식한 `Combat_Walk_L_FromWindowUse_Frame20COM_Test.casc`는 8프레임 왼발이 자연스럽게 따라가는 것을 확인했다. 이로써 20프레임 COM 값만으로도 0~20 구간의 기본 solve는 가능하다고 판단했다.
- 그 다음 `Combat_Walk_L_FromWindowUse_Frame20COM_Test.casc`를 기반으로 15프레임의 `Hand_R` partial key만 L 방향으로 보정한 `Combat_Walk_L_Frame20COM_HandR15_Test.casc`를 생성했다. 직접 수정 대상은 `hand_MainPoint_r`, `hand_AdditionalPoint_r`, `hand_DirectionPoint_r`, `hand_Rigid_r`, `hand_Box_r`이며, Joint인 `hand_r`와 `katana_r`는 직접 수정하지 않았다.
- 최종 L 생성 규칙은 "COM 원본 키 프레임에서는 COM만 이동/회전, COM 키가 없는 partial key 프레임에서는 해당 Hand 컨트롤만 이동/회전"으로 정리했다. 이 규칙으로 `Combat_Walk_L.casc`를 다시 생성했다.
- 최종 생성에서 COM 프레임은 `[20, 40, 60, 80, 100, 120, 140, 160]`, partial 프레임은 `[15, 32, 33, 48, 51, 53, 71, 91, 95, 112, 128, 134, 149, 156]`이며, partial 직접 수정 대상은 좌우 Hand 컨트롤 10개로 제한했다. 원본 partial 값은 COM 수정 전에 먼저 캐시해 solver 갱신 후 값을 다시 읽어 이중 회전되는 문제를 막았다.

```text
.\Cascadeur_Auto_Result\Combat_Walk_L.casc
.\Cascadeur_Auto_Result\Combat_Walk_L_ComOnly_AllAuthored_Test.casc
.\Cascadeur_Auto_Result\Combat_Walk_L_Codex_COMOnly_Reeval_Test.casc
.\Cascadeur_Auto_Result\Combat_Walk_L_FromWindowUse_Frame20COM_Test.casc
.\Cascadeur_Auto_Result\Combat_Walk_L_Frame20COM_HandR15_Test.casc
```

### Computer Use 기반 Combat_Walk_L GUI 확인과 COM-only 재생성

- Codex Windows 앱 제어가 `sandbox = "elevated"` 상태에서 `windows sandbox failed: spawn setup refresh`로 실패했으나, `C:\Users\jaewoo\.codex\config.toml`의 `[windows] sandbox` 값을 `unelevated`로 바꾼 뒤 Computer Use가 정상 동작했다.
- Cascadeur GUI에서 `.\Cascadeur_Auto_Result\Combat_Walk_L.casc`를 직접 열고 Outliner의 `Center of mass`를 검색/선택해 COM 기즈모가 잡히는 것을 확인했다.
- 수십 개 authored key를 손 드래그로 일괄 보정하는 것은 재현성이 낮다고 판단해, GUI에서 확인한 대상과 동일하게 `Center of mass` position/rotation만 수정하는 스크립트 재생성을 수행했다.
- `Scripts/AnimationPipeline/Cascadeur/Automation/Local/create_combat_walk_L_com_only_all_authored.py`가 입력/출력 경로 환경변수를 받을 수 있게 정리되었다.
- `Combat_Walk_L.casc`를 입력으로 사용해 다음 결과를 생성했다.

```text
.\Cascadeur_Auto_Result\Combat_Walk_L_WindowUse_ComOnly.casc
```

- 생성 로그 기준 authored frame은 `[15, 20, 32, 33, 40, 48, 51, 53, 60, 71, 80, 91, 95, 100, 112, 120, 128, 134, 140, 149, 156, 160]` 22개이며, 수정 대상은 COM transform뿐이다.
- GUI로 결과 파일을 다시 열어 15프레임 근처와 70~71프레임 근처를 확인했다. 15프레임 근처는 전신이 비교적 자연스럽게 따라오지만, 70~71프레임 근처는 상체/무기 방향과 화면 오른쪽으로 밀린 포즈가 아직 불안정해 보여 추가 보정 후보로 남긴다.

## 2026-05-29

### R&D 문서 체계 정리

- `../cascadeur-rnd/cascadeur-rnd-plan.md`, `cascadeur-rnd-success-notes.md`, `cascadeur-rnd-fail-notes.md`, `cascadeur-rnd-history.md`의 역할을 분리했다.
- Plan은 현재 활성 검증 방향, Success Notes는 검증된 재사용 규칙, Fail Notes는 실패 접근과 금지 조건, History는 날짜별 작업 기록으로 쓰기로 정리했다.
- 기존 R&D 폴더에 있던 자동화 가이드 성격의 내용은 Success Notes와 `docs/animation/cascadeur-use-guides/` 계열 문서로 흡수하는 방향을 잡았다.

### 전투자세/가드 로코모션 제작 방향 재정리

- 기존 GASP 모션매칭 리소스를 그대로 쓰면 비전투 기본 로코모션에는 유용하지만, 세키로류 전투 상태의 검 위치, 어깨/허리 보상, 무게중심, 보폭 리듬까지 해결하지 못한다고 정리했다.
- 단순 상체 포즈 블렌드는 아이들/걷기/달리기/스프린트 움직임과 분리되어 보여 최종 제작 방향으로 부적합하다고 판단했다.
- 상체 단독 베이크가 아니라 원본 전신 로코모션을 기준으로 전투자세/가드 자세를 포함한 풀바디 애니메이션을 제작해야 한다는 방향으로 정리했다.

### UE AnimSequence 모션 분석 JSON 작성 흐름 추가

- UE `AnimSequence`에서 PoseDatabase 자동생산에 필요한 메타데이터를 뽑는 흐름을 정리했다.
- 분석 대상 데이터는 root trajectory, facing direction, speed curve, angular velocity, foot contact 후보, left/right support phase, motion type, loop seam, direction mode다.
- 출력은 AI가 포즈를 빠르게 고를 수 있도록 `<AnimSequenceName>.motion-analysis.json` 형태로 한 번 더 가공하는 방향으로 잡았다.
- 공유 스크립트와 사용 문서를 추가했다.
  - `Content/Python/analyze_animsequence_motion_metadata.py`
  - `docs/cascadeur-use-guides/03-ue-animsequence-motion-analysis-guide.md`

### 현재 PoseDatabase 기반 시험 생성

- 워크 턴 계열 UE `AnimSequence`를 입력으로 삼아, 현재 보유 중인 PoseDatabase 후보만으로 Cascadeur 작업 씬을 시험 생성했다.
- 입력 AnimSequence:

```text
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Walk/MH_M_Neutral_Walk_Turn_L_135_Lfoot
```

- 테스트 산출물:

```text
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_Auto.casc
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_SparseKeys.casc
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_KeyframesOnly.casc
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_KeyframesOnly_FacingFixed.casc
```

- 포즈 배치 계획 생성 스크립트를 추가했다.
  - `Scripts/AnimationPipeline/Cascadeur/Automation/build_pose_placement_plan.py`
- 스크립트는 motion analysis JSON과 PoseDatabase `.casc` 후보를 읽고, 각 key frame에 들어갈 후보 포즈를 점수화해 `<AnimSequenceName>.pose-placement-plan.json`을 만든다.

### 시험 생성 결과와 판단

- sparse key 배치와 Cascadeur AI inbetweening을 연결하는 흐름 자체는 검증 가치가 있다고 판단했다.
- 다만 현재 PoseDatabase 후보만으로는 정상적인 걷기 리듬을 만들지 못했다.
- 실패 원인은 자동화 방향 자체가 아니라, 현재 PoseDatabase 후보가 워크 턴 AnimSequence의 프레임 조건을 충분히 설명하지 못하는 데 있다고 정리했다.
- 특히 left/right contact, toe off, passing, weight shift, turn start, turn apex, turn end 같은 포즈 후보와 태그가 부족했다.
- 자세한 실패 기록은 [cascadeur-rnd-fail-notes.md](./cascadeur-rnd-fail-notes.md)의 `2026-05-29 부족한 PoseDatabase로 UE 워크 턴 자동생산` 항목에 남겼다.

### 다음 작업으로 넘긴 것

- PoseDatabase 후보마다 다음 태그를 명확히 붙이는 방향으로 넘겼다.

```text
pose_role
motion_type
direction_mode
move_direction
facing_direction
support_foot
upper_body_type
weapon_direction
quality_note
source_casc
source_frame
```

- AI 포즈 선택은 "정확히 맞는 포즈"를 찾는 방식이 아니라, 현재 PoseDatabase 안에서 입력 프레임 조건을 가장 그럴듯하게 설명하는 후보를 고르는 방식으로 정의했다.
- 후보가 부족한 구간은 억지 생성하지 않고 `데이터 부족 구간`으로 기록해야 한다고 정리했다.
- 다음 검증은 충분한 포즈 후보를 먼저 확보한 뒤, 동일한 UE 워크/턴 계열 AnimSequence로 다시 자동생산을 시도하는 방향이다.

## 관련 문서

| 용도 | 문서 |
|------|------|
| R&D 배경과 방향 전환 이유 | [cascadeur-rnd-overview.md](./cascadeur-rnd-overview.md) |
| 현재 활성 R&D 계획 | [cascadeur-rnd-plan.md](../cascadeur-rnd/cascadeur-rnd-plan.md) |
| R&D 실패 및 금지 접근 | [cascadeur-rnd-fail-notes.md](./cascadeur-rnd-fail-notes.md) |
| 검증된 제작 규칙 | [cascadeur-rnd-success-notes.md](./cascadeur-rnd-success-notes.md) |
| UE AnimSequence 모션 분석 | [../cascadeur-use-guides/03-ue-animsequence-motion-analysis-guide.md](../cascadeur-use-guides/03-ue-animsequence-motion-analysis-guide.md) |
| UE AnimSequence를 Cascadeur 작업 씬으로 만들기 | [../cascadeur-use-guides/01-ue-animsequence-to-cascadeur-scene-guide.md](../cascadeur-use-guides/01-ue-animsequence-to-cascadeur-scene-guide.md) |
| Cascadeur 작업 씬을 UE AnimSequence로 가져오기 | [../cascadeur-use-guides/02-cascadeur-scene-to-ue-animsequence-guide.md](../cascadeur-use-guides/02-cascadeur-scene-to-ue-animsequence-guide.md) |
## 2026-06-02

### PoseDatabase 기반 Reface FL90 생성 실험

오늘은 UE AnimSequence `MH_M_Neutral_Walk_Reface_Start_F_L_090`의 트랜지션 데이터를 기준으로,
현재 보유 중인 Cascadeur PoseDatabase 포즈를 배치해 `Reface_FL90` 계열 CASC 파일을 생성하는 실험을 진행했다.

목표는 다음과 같았다.

```text
UE 트랜지션 데이터의 COM/root trajectory를 유지한다.
PoseDatabase에서 고른 포즈를 각 key frame에 배치한다.
Cascadeur AI / Bezier 보간이 포즈 사이를 자연스럽게 이어주게 한다.
```

### 주요 실험

1. `MH_M_Neutral_Walk_Reface_Start_F_L_090_PoseDatabase_WeightedPelvis_Mixed.casc`와
   `MH_M_Neutral_Walk_Reface_Start_F_L_090_Frame60PurePose_v1.casc`의 60프레임을 비교했다.
   - 기존 파일은 `forward_walk_loop_left_contact_f030` 포즈의 local transform이 제대로 들어가지 않은 상태였다.
   - v1은 60프레임에 pure skeleton local transform을 다시 넣어 원본 f030 포즈와 거의 같아진 상태였다.

2. 같은 방식을 전체 트랜지션 생성에 적용해 A/B 순서 테스트를 진행했다.
   - A: 모든 pose key를 먼저 넣고 AI/Bezier 적용
   - B: 처음/마지막 key만 넣고 AI/Bezier 적용 후 중간 key 삽입
   - 결과적으로 순서 차이보다 포즈 적용 범위와 COM 재평가 문제가 더 크게 드러났다.

3. `Reface_FL90_Work.casc`를 만들었다.
   - Work 파일은 key / Bezier / AI 배치 상태가 비교적 정상으로 보였다.
   - 이후 COM을 모든 프레임에 다시 적용하는 패스를 돌리자 COM/펠비스 레이어에 매 프레임 키가 생기며 실패했다.

4. COM을 placement frame에만 다시 적용하는 패스를 시도했다.
   - 전체 프레임 COM 키 도배 문제는 줄었지만 60프레임 포즈가 여전히 원본 f030처럼 보이지 않았다.

5. 60프레임 단일 포즈 교체를 다시 시도했다.
   - `Reface_FL90_60Fix.casc`: 60프레임에 넓은 pure pose 방식으로 포즈만 적용했다.
   - 포즈는 들어갔지만 COM도 함께 흔들리는 것을 확인했다.
   - `Reface_FL90_60PoseComFix.casc`: 포즈 적용 후 같은 60프레임 COM만 다시 보정했다.
   - COM은 들어갔지만 포즈가 다시 흔들렸다.

6. strict bone pose 적용 범위를 새로 만들었다.
   - 기존 넓은 방식: 388 objects / 1095 raw ids
   - strict bone 방식: 75 objects / 150 raw ids
   - helper/Box/half/bulge/side/pip/dip/palm/slide/local_scale을 제외했다.
   - 결과 파일: `.\Cascadeur_Auto_Result\Reface_FL90_60Strict.casc`

### 오늘의 결론

오늘 최종본은 확정하지 않았다.

현재 가장 중요한 결론은 다음과 같다.

```text
문제는 포즈 선택이 아니라, 포즈 적용 범위와 COM 평가 순서다.
```

특히 다음 두 데이터가 같은 프레임에서 서로 평가를 흔든다.

```text
PoseDatabase skeleton local transform
Center of mass trajectory key
```

또한 "포즈"라는 이름으로 너무 넓은 Transform 묶음을 가져오면,
실제 본 포즈가 아니라 Cascadeur 보정/헬퍼 계열 transform까지 같이 들어갈 수 있다.

### 다음 세션 시작 지점

다음 세션에서는 아래 파일과 로그를 먼저 확인한다.

```text
.\Cascadeur_Auto_Result\Reface_FL90_60Strict.casc
NaviLog/patch_reface_fl90_frame60_strict_bone_pose.txt
```

확인할 질문:

```text
strict bone 75 objects 적용에서도 COM이 왜 흔들리는가?
local_pos를 더 줄이고 local_rot 중심으로만 적용하면 COM이 유지되는가?
pelvis local_pos는 유지해야 하는가, 아니면 COM과 충돌하므로 제외해야 하는가?
60프레임에서 COM을 먼저 넣고 strict pose를 넣는 순서와, strict pose 후 COM을 넣는 순서가 실제로 어떻게 다른가?
```

오늘의 실패 조건은 `cascadeur-rnd-fail-notes.md`의 `2026-06-02 PoseDatabase 기반 Reface 생성 실패 조건`에 기록했다.
채택할 방향은 `cascadeur-rnd-success-notes.md`의 `2026-06-02 PoseDatabase strict bone pose 적용 방향`에 기록했다.

## 2026-06-10 AnimAutomation 저장소 공유 준비와 v54 기준 정리

### 작업 목적

오늘 세션의 마지막 목표는 Cascadeur 자동화 R&D 작업물을 `C:\UE5\AnimAutomation` 저장소 기준으로 팀에 공유할 수 있게 정리하는 것이었다.

이 저장소를 기준으로 Codex나 Claude가 다시 실행됐을 때, 이전 세션 기억에 의존하지 않고 아래 정보를 문서와 저장소 구조만으로 복원할 수 있어야 한다.

```text
1. 현재 어떤 자동화 사이클이 기준인지
2. 어떤 접근이 실패했는지
3. 어떤 파일은 공유 대상이고 어떤 파일은 개인 로컬 작업물인지
4. 다음 세션에서 무엇을 먼저 읽고 어디서부터 이어가야 하는지
```

### 오늘 정리한 저장소 구조

`C:\UE5\AnimAutomation` 저장소를 팀 공유용 기준 저장소로 정리했다.

공유 대상은 다음과 같이 확정했다.

```text
CLAUDE.md
AGENTS.md
README.md
.gitattributes
.gitignore
Scripts/
docs/
Cascadeur_Animater/
Cascadeur_Auto_Result/
Cascadeur_PoseDatabase/
FBX_for_Cascader/
FBX_for_UE/
UE_Sequence_Trajectory/
private_defaultFiles/
```

개인 PC 전용 작업물은 Git에 올리지 않도록 아래 경로로 내렸다.

```text
AGENTS.local.md
Local/
```

`Local/`에는 임시 실행 스크립트, 검증 스크립트, 로그, dump, plan JSON, one-off runner를 둔다. 새 Codex나 Claude 세션에서 실험용 파일을 만들 때도 먼저 `Local/` 아래에 만든다.

### AGENTS / CLAUDE 규칙 정리

처음에는 `AGENTS.md`를 영어로 단순화하는 실수가 있었다. 사용자가 지적했고, 최종적으로 `AGENTS.md`는 한국어 UTF-8 문서로 다시 작성했다.

현재 규칙은 다음과 같다.

```text
AGENTS.md는 Codex 진입점이다.
Codex는 CLAUDE.md를 기본 공유 규칙으로 따른다.
AGENTS.local.md가 있으면 개인 PC 전용 로컬 규칙으로 함께 따른다.
AGENTS.local.md는 Git에 올리지 않는다.
```

`CLAUDE.md`는 저장소 전체 작업 규칙을 담는다. 특히 아래 정책을 명시했다.

```text
- 공유 스크립트는 Scripts/Cascadeur/ 아래에 둔다.
- 임시/탐색/검증/one-off 스크립트는 Local/Scripts/ 아래에 둔다.
- 새 로그, dump, 임시 plan은 NaviLog가 아니라 Local/ 아래에 둔다.
- Cascadeur_Auto_Result는 공유 결과물 폴더이므로 ignore하지 않는다.
- 기존 결과물 삭제나 기준 산출물 교체는 사용자 확인 후 진행한다.
```

### Git / LFS / 경로 검증

업로드 전 공유 파일에서 개인 절대경로와 이전 프로젝트 경로가 남았는지 확인했다.

검사 대상 키워드:

```text
C:\
D:\
Proto_NAVI
NaviLog
CascadeurAnimFile
Scripts/AnimationPipeline
Scripts\AnimationPipeline
```

`Scripts`, `CLAUDE.md`, `AGENTS.md`, `.gitignore`, `.gitattributes`, `README.md` 기준으로 위 문자열이 공유 파일에 남아 있지 않은 것을 확인했다.

Git LFS는 아래 패턴을 추적하도록 설정했다.

```text
*.casc
*.fbx
*.uasset
*.umap
*.mp4
*.mov
*.avi
```

`AGENTS.local.md`와 `Local/`은 `.gitignore`로 무시되는 것을 확인했다.

### 공유 스크립트 정리

기존에 애매했던 실험/탐색 스크립트는 공유 스크립트에서 제외하고 `Local/Scripts`로 이동했다.

공식 공유 스크립트는 `Scripts/Cascadeur/` 아래에 남겼다. 공유 스크립트에서 `NAVI_PROJECT_ROOT` 같은 예전 Proto_NAVI 기본값은 제거하고, 저장소 루트 기준 상대경로 또는 명시 인자 기반으로 동작하도록 정리했다.

검증한 항목:

```text
- Python 공유 스크립트 py_compile 통과
- PowerShell wrapper Parser.ParseFile 통과
- 공유 스크립트에 개인 절대경로/이전 프로젝트 경로 없음
- 출력 정책이 NaviLog가 아니라 저장소 기준 경로 또는 Local 기준으로 정리됨
```

### 기준 산출물

`Cascadeur_Auto_Result/`에는 테스트 산출물을 계속 쌓아두지 않고, 현재 공유 기준으로 볼 수 있는 파일만 남겼다.

현재 기준 산출물:

```text
Cascadeur_Auto_Result/Reface_FL90_FromUE_NewRedirectPose_v54_IndexAndFootMotionGuard.casc
```

`v54`를 만들 때 사용한 로컬 생성/검증 스크립트와 plan JSON은 공유 대상이 아니므로 `Local/` 아래에 보존했다.

```text
Local/Scripts/run_create_reface_fl90_from_ue_new_redirect_pose_v54_index_and_foot_motion_guard.py
Local/Scripts/run_verify_reface_fl90_v54_index_and_foot_motion_guard.py
Local/Plans/weighted-reface-pose-placement-plan-v54-index-and-foot-motion-guard.json
Local/Plans/weighted-reface-pose-placement-plan-v54-index-and-foot-motion-guard-sanity.json
```

### 오늘까지의 Cascadeur 자동 생성 R&D 결론

현재 가장 좋은 결과물은 `v54`다.

`v54`는 아래 방향을 반영한 산출물이다.

```text
- trajectory는 완성 애니메이션을 그대로 복제하는 정답지가 아니라, 현재 구간 의도와 이동 방향을 읽는 입력으로 사용한다.
- PoseDatabase 색인은 후보 포즈를 고르는 핵심 기준이다.
- 파일명과 source frame은 추적 정보일 뿐이며, 단독 하드 룰로 쓰면 안 된다.
- 하지만 같은 원본에서 나온 연속 포즈의 시간 간격은 발 미끄러짐을 막기 위한 보조 검증 기준으로 참고한다.
- redirect endpoint와 forward walk 접합부에서는 지지발, 스윙발, COM 회전, 무기 방향을 비교한다.
- 선택한 포즈가 해당 프레임에 들어가도 되는지 foot motion sanity check를 거친다.
```

### 오늘까지 실패하거나 주의해야 하는 접근

아래 접근은 다시 사용하면 위험하다.

```text
1. 직전 산출물 스크립트를 복사해서 pose list나 출력명만 바꾸는 방식
2. 원본 source frame 번호만 보고 loop를 이어 붙이는 방식
3. sourceFrameDelta를 하드 룰로 두어 원본 길이 이후 구간의 포즈 선택을 막는 방식
4. sourceFrameDelta를 완전히 버리고 foot role / support foot / swing foot / COM 흐름 검증 없이 색인 점수만 보는 방식
5. adjacent key에 같은 포즈 또는 사실상 같은 하체 상태가 들어가는 것을 방치하는 방식
6. AI inbetweening이 들어갈 여지를 고려하지 않고 너무 촘촘하게 key를 박는 방식
7. 회전 끝과 정면 걷기 시작 접합부에서 endpoint pose를 확인하지 않고 그럴듯한 걷기 포즈를 바로 붙이는 방식
```

특히 오늘 세션에서 반복 확인한 문제는 다음 두 가지다.

```text
LL 회전이 끝나고 정면 걷기로 이어지는 접합부에서 포즈가 급하게 바뀌거나 발 역할이 뒤집힌다.
정면 걷기 루프가 원본 프레임 범위를 넘어가면 source frame 번호만으로 다음 포즈를 고르다가 발이 멈추거나 미끄러진다.
```

이 문제는 PoseDatabase 자체만의 문제도 아니고, trajectory 자체만의 문제도 아니다.

현재 판단은 다음과 같다.

```text
trajectory에서 구간 의도와 속도/방향을 읽고,
PoseDatabase 색인으로 후보를 좁힌 뒤,
최종 선택 전에 실제 발 역할과 발 이동 가능 간격을 검증해야 한다.
```

### 추가로 남긴 다음 시도 항목

대표 피드백으로 `팔과 다리가 COM 또는 pelvis를 따라가며 애니메이션하는 것 같다`는 품질 이슈가 있었다.

이후 논의에서 다음 가설을 plan 성격으로 남겼다.

```text
UE 시퀀스를 Cascadeur로 가져오는 것은 이미 가능하다.
그렇다면 UE 원본 locomotion의 발 위치와 하체 접지 흐름은 유지하고,
허리 위 또는 전투 포즈 느낌만 애니메이터 PoseDatabase로 덮는 방식도 검토할 수 있다.
```

이 접근은 아직 구현하지 않았다. 다음 R&D에서 검증할 선택지다.

또한 `v54` 이후 품질 개선은 아래 순서로 보는 것이 맞다.

```text
1. 원본 정면 걷기와 v54의 걷기 구간을 비교한다.
2. v54가 원본보다 포즈가 덜 촘촘한 구간을 찾는다.
3. 필요한 경우 정면 걷기 원본에서 포즈를 추가 추출한다.
4. supportFoot / swingFoot / contact state / foot height / stride phase 색인을 더 정확히 채운다.
5. foot slip sanity check를 생성 후 검증 단계에 넣는다.
```

### 다음 세션 시작 지점

새 Codex 또는 Claude 세션은 아래 순서로 읽고 시작한다.

```text
1. CLAUDE.md
2. AGENTS.md
3. docs/cascadeur-rnd-records/cascadeur-rnd-history.md
4. docs/cascadeur-rnd-records/cascadeur-rnd-fail-notes.md
5. docs/cascadeur-rnd-records/cascadeur-rnd-success-notes.md
6. docs/cascadeur-rnd/cascadeur-generation-mistake-guard.md
7. docs/cascadeur-rnd/cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md
8. docs/cascadeur-rnd/cascadeur-rnd-motion-pattern-learning.md
9. docs/cascadeur-rnd/cascadeur-rnd-pose-database.md
```

사용자가 `v54 이후 개선`을 요청하면, 직전 스크립트 복사부터 시작하지 않는다.

반드시 아래 질문부터 확인한다.

```text
현재 목표는 v54를 보정하는 것인가?
아니면 PoseDatabase 색인/추출 규칙을 고친 뒤 처음부터 다시 생성하는 것인가?
현재 기준 산출물은 Reface_FL90_FromUE_NewRedirectPose_v54_IndexAndFootMotionGuard.casc가 맞는가?
```

오늘 저장소 공유 준비 자체는 완료됐고, 현재 상태는 업로드 가능한 기준으로 판단했다.
