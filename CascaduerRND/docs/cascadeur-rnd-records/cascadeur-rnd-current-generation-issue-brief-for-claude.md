# Cascadeur R&D Current Generation Issue Brief For Claude

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> Record type: cross-document issue review and external-agent brief.

> 2026-06-12 현재 해석:
> 이 brief는 v46~v47 이슈 상태의 스냅샷이다.
> 이후 v54 결과는 `cascadeur-rnd-history.md`, 현재 방향은 `../cascadeur-rnd/cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md`와 `../cascadeur-rnd/cascadeur-rnd-motion-pattern-learning.md`와 함께 읽는다.
> `cascadeur-rnd-template-assembly-plan.md`는 2026-06-19 기준 보류 문서다.

## 2026-06-12 문서 간 해석 정리

현재 방향은 더 이상 "중요 프레임마다 독립 PoseDatabase pose를 고르고 나머지는 AI inbetweening이 고쳐주길 기대한다"가 아니다.

활성 방향:

- UE trajectory / motion-analysis는 주로 의도로 사용한다: direction, facing, segment type, endpoint contract, continuity check.
- PoseDatabase index data는 후보 pose를 좁히는 데 사용한다.
- source-frame spacing은 같은 source segment 안에서 rhythm / velocity 힌트로만 사용한다.
- key grammar가 유효한 구간에서는 template / segment assembly + AI bridge generation을 우선한다.
- 결과는 foot-motion sanity, COM continuity, support-foot continuity, visual review로 검증한다.

AI inbetweening 해석:

- 과거 실패 진술은 여전히 맞다. AI inbetweening은 잘못 고른 pose, 틀린 phase order, 과밀 key 배치를 고쳐주지 않는다.
- 새로운 template-assembly 방향은 더 구체적이다. anchor, timing, support phase, spacing grammar가 맞으면 Cascadeur AI가 유효한 bridge motion을 만들 수 있다.

> Migration note: this document is historical R&D context. Legacy references such as `Scripts/AnimationPipeline/...` and `NaviLog/...` describe the old Proto_NAVI layout. In AnimAutomation, use `Scripts/Cascadeur/...`, `Local/Logs`, `Local/Plans`, and `Local/Dumps` for new work.


| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-06-09 | 김재우 | 트랜잭토리와 PoseDatabase 색인 기반 `.casc` 자동 생성 방식의 현재 상태와 반복 이슈 정리 |
| 2026-06-09 | 김재우 / Claude | Claude 피드백 섹션 추가 — 포즈 픽 부분에 대한 검토 (속도 인지 색인 / 구간 단위 선택 / 이음매 속도 연속성 지표) |

## 목적

이 문서는 Claude에게 현재 Cascadeur R&D 상황을 공유하기 위한 브리프다.

현재 목표는 UE locomotion trajectory와 Cascadeur PoseDatabase를 사용해서 전투 자유이동 애니메이션용 `.casc` 파일을 자동 생성하는 것이다. 테스트 대상은 `MH_M_Neutral_Walk_Reface_Start_F_L_090` 계열의 L 방향 전환 후 정면 걷기 시퀀스다.

## 현재 생성 방식

현재 자동 생성은 대략 아래 순서로 동작한다.

1. UE trajectory 분석 데이터에서 전체 프레임, 이동 의도, 회전 방향, COM trajectory, end frame을 읽는다.
2. PoseDatabase에서 redirect / forward walk 포즈 후보를 찾는다.
3. PoseDatabase index와 enriched index를 사용해 포즈의 의미를 해석한다.
4. 선택한 포즈들을 특정 프레임에 배치한 pose placement plan JSON을 만든다.
5. `create_casc_from_pose_placement_plan.py`로 base `.casc`에 포즈 키를 심는다.
6. `patch_com_trajectory_final_pass.py`로 COM position을 UE trajectory 기준으로 적용한다.
7. `patch_com_rotation_by_pose_policy.py`와 `patch_com_y_and_rotation_from_pose_plan.py`로 COM rotation과 COM Y를 보정한다.
8. `cleanup_casc_keys_to_pose_plan.py`로 불필요한 키를 정리하고 AI / Bezier / Clamped Bezier inbetweening을 적용한다.
9. sanity JSON과 실제 keyframe verify JSON으로 결과를 검증한다.

현재 핵심 산출물 예시는 아래 파일이다.

```text
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_NewRedirectPose_v47_GenerationHints.casc
```

관련 로그와 플랜:

```text
NaviLog\pose-placement-plans\weighted-reface-pose-placement-plan-v47-generation-hints.json
NaviLog\pose-placement-plans\weighted-reface-pose-placement-plan-v47-generation-hints-sanity.json
NaviLog\verify-keyframes-v47.json
NaviLog\create_reface_fl90_from_ue_new_redirect_pose_v47_generation_hints.txt
```

## PoseDatabase 색인 상태

기본 색인은 `build_pose_database_index.py`가 만든다.

기본 색인 필드:

- source: 원본 애니메이션 이름, 원본 프레임
- context: locomotionType, direction, transitionType, stance, weaponContext
- poseSemantics: phase, phaseDetail, supportFoot, leadFoot, contactFoot
- selection: includeFor, excludeFor, qualityTags, inferenceConfidence

추가 색인은 `build_enriched_forward_walk_pose_index.py`가 만든다.

현재 enriched index에 추가된 주요 필드:

- timing: sourceFrame, previousBySourceFrame, nextBySourceFrame
- similarity: closestPairs, microTimingPairs, farFrameNearPairs, samePhasePairs
- usage: canUseInSteadyWalk, canStartSteadyWalkAfterRedirect, canRepeatLoopFromHere
- cycleInterpretation: actualCycleRole, actualSupportFoot, special role 해석
- generationHints: keyUsage, motionContinuity, footPlant, aiInterpolation

`sourceFrame`과 `sourceFrameDelta`는 이제 제작 하드 룰이 아니다.
이 값은 provenance / debug 참고값으로만 사용한다.

## 최근 시도 요약

### v46

v46은 trajectory intent와 PoseDatabase 색인을 더 적극적으로 사용해서 각 키프레임마다 적합한 포즈를 고르는 방식이었다.

사용 기준:

- phase
- phaseDetail
- supportFoot
- contactFoot
- usage.canUseInSteadyWalk
- actualCycleRole
- similarity

문제:

- 색인상으로는 맞는 포즈가 선택됐지만, 실제 애니메이션은 매우 부자연스러웠다.
- 안정 걷기 구간에 `contact_prepare -> contact -> contact_settle` 같은 micro key가 과하게 들어갔다.
- 키가 너무 촘촘해서 Cascadeur AI가 자연스러운 보간을 만들 여백이 없었다.
- 사용자는 “틱장애 있는 사람처럼 걷는다”고 피드백했다.

결론:

색인을 순간 포즈 선택용으로 직접 쓰는 방식은 위험하다.
정지 포즈 단위의 정확도와 연속 애니메이션 품질은 다르다.

### v47

v47은 v46 실패를 바탕으로 색인에 `generationHints`를 추가하고, 안정 걷기 구간에서는 `main_key` 위주로만 배치했다.

변경점:

- `keyUsage`: `main_key`, `micro_key`, `avoid_as_regular_key`
- `motionContinuity`: preferredNextRoles, badNextRoles, stableCycleRole
- `footPlant`: lockedFoot, swingFoot, plantStrength
- `aiInterpolation`: preferredGap, minGap, maxGap, avoidDenseKeys

v47 keyframe:

```text
0, 6, 8, 10, 12, 14, 16, 18, 20, 23, 28, 31, 34, 35,
43, 50, 58, 66, 74, 82, 90, 99, 107, 115, 123, 131,
139, 147, 150
```

검증:

- sanity warnings: 없음
- adjacent duplicate: 없음
- adjacent near duplicate: 없음
- keyCount: 522
- AI / Bezier 적용됨

문제:

- 사용자가 v47에서 팔 움직임이 이상하다고 보고했다.
- COM rotation은 생성 로그상 정상 경로로 들어간 것으로 보인다.
- 팔 문제는 COM rotation보다 upper body / arm / weapon layer 보간 정책, 또는 포즈 간 상체 연속성 부족 문제일 가능성이 크다.

## 반복적으로 발생한 문제

### 1. 정지 포즈 선택과 연속 애니메이션 품질의 차이

색인 기준으로는 `left_contact`, `right_passing` 같은 포즈 의미가 맞아도, 이어붙이면 부자연스러운 경우가 많았다.

원인 추정:

- 현재 색인은 포즈 하나의 의미를 설명하는 데는 유용하지만, 포즈 사이의 동작 흐름을 충분히 보장하지 못한다.
- 걷기는 phase만 맞으면 되는 동작이 아니라 foot plant, COM 이동, 팔 스윙, 무기 위치, 보간 의도가 함께 맞아야 한다.

### 2. micro key 과밀 배치

v46에서 `contact_prepare`, `contact`, `contact_settle`을 모두 키로 넣으니 AI 보간이 오히려 망가졌다.

원인 추정:

- micro pose는 안정 걷기 구간의 일반 키가 아니라 전환부 또는 문제 해결용 보조 키에 가깝다.
- 안정 걷기 구간에서는 contact / passing 중심의 main key chain을 쓰는 편이 낫다.

### 3. AI inbetweening 고려 부족

포즈 사이에는 Cascadeur AI / Bezier / Clamped Bezier가 실제 동작을 만든다.
따라서 “어떤 포즈를 고를까”뿐 아니라 “AI가 이 포즈 사이를 어떻게 해석할까”가 중요하다.

현재 문제:

- 키가 너무 촘촘하면 AI가 움직임을 만들 여백이 없다.
- 키가 너무 멀면 발 미끄러짐이 발생한다.
- 같은 actualCycleRole이 연속되면 같은 자세가 COM만 따라 이동하는 것처럼 보일 수 있다.

### 4. 상체와 팔 보간 문제

v47에서 하체 키를 줄인 뒤 팔이 이상하게 움직인다는 피드백이 나왔다.

추정:

- 팔 / 무기 / 상체 레이어가 하체와 같은 보간 정책을 타고 있다.
- 안정 걷기 구간의 팔 스윙은 포즈 키만으로 제어하기 어렵고, 원본 클립 리듬 또는 별도 upper body policy가 필요할 수 있다.
- `walk_source_style_upper_body_bezier` 정책이 모든 구간에 적합하지 않을 수 있다.

## 현재 의심되는 근본 원인

가장 큰 문제는 “색인 기반 포즈 선택” 자체가 애니메이션 생성의 단위로는 너무 작다는 점이다.

사람 애니메이터는 보통 매 키마다 독립 포즈를 고르는 방식으로 걷기를 만들지 않는다.
대신 검증된 걷기 클립, 회전 클립, 전환 클립을 가져오고, 연결부를 손으로 다듬는다.

따라서 지금 방식은 아래 방향으로 한계가 있다.

```text
trajectory intent + pose index -> independent pose selection -> key placement -> AI interpolation
```

더 나은 방향은 아래에 가까워 보인다.

```text
trajectory intent -> clip / segment selection -> preserve authored rhythm -> bridge only where needed -> AI interpolation
```

## 더 나은 접근 제안

### 클립 조립 기반 생성

포즈 하나를 고르는 것이 아니라, PoseDatabase 또는 원본 애니메이션에서 “검증된 연속 구간”을 선택한다.

예:

- L redirect 구간
- forward walk stable cycle
- walk start right-foot lead
- left turn to forward walk bridge

구간 내부의 키 순서와 리듬은 최대한 유지한다.
trajectory는 구간 선택, 방향, COM trajectory, end frame contract에 사용한다.

### 색인의 역할 변경

색인은 최종 포즈를 매번 결정하는 장치가 아니라, 후보 구간을 찾고 잘못된 포즈 계열을 거르는 장치로 사용한다.

색인이 담당하면 좋은 것:

- 이 클립 또는 포즈가 어떤 locomotion intent에 속하는지
- 이 구간이 start / redirect / stable walk / end 중 무엇인지
- 이 포즈가 main key인지 micro key인지
- 이 포즈가 안정 걷기 일반 키로 적합한지
- 이 포즈 다음에 어떤 role이 자연스러운지
- 이 포즈에서 어떤 발이 접지되어야 하는지

색인이 직접 담당하면 위험한 것:

- 매 키프레임마다 최종 포즈를 독립적으로 선택하는 일
- 원본 클립 리듬 없이 phase만 보고 걷기 루프를 재조립하는 일
- 상체 / 팔 / 무기 움직임을 하체 phase만 보고 예측하는 일

## Claude에게 요청하고 싶은 검토 포인트

1. 현재처럼 PoseDatabase 색인 기반으로 포즈를 직접 고르는 방식이 구조적으로 적절한지 검토한다.
2. 정지 포즈 데이터베이스를 계속 확장하는 것과, 원본 애니메이션 클립 구간 데이터베이스를 만드는 것 중 어느 방향이 더 현실적인지 판단한다.
3. `generationHints`에 추가해야 할 필드가 더 있는지 검토한다.
4. 안정 걷기 구간에서 AI가 자연스럽게 보간할 수 있는 키 간격 정책을 어떻게 잡아야 하는지 검토한다.
5. upper body / arm / weapon layer는 하체와 분리된 보간 정책을 가져야 하는지 검토한다.
6. foot sliding과 upper body pop을 자동 검증하려면 어떤 측정값을 로그로 뽑아야 하는지 검토한다.

## 현재 보류된 별도 작업

새 정면 걷기 원본 파일이 도착했다.

```text
.\AS_M_Combat_Walk_Loop_F.casc
```

이 파일은 새 PoseDatabase 추출 대상이다.
다만 이 문서의 핵심 이슈는 새 파일 반영 전에도 발생한 “trajectory + pose index 기반 생성 품질 문제”다.
따라서 새 데이터베이스 추출은 잠시 보류하고, 먼저 생성 방식 자체의 방향을 재검토한다.

## 현재 판단

PoseDatabase 자체가 쓸모없는 것은 아니다.
다만 현재 방식처럼 정지 포즈를 색인으로 고르고 AI에 보간을 맡기는 구조는 품질이 불안정하다.

다음 R&D는 “더 좋은 포즈 하나를 고르는 법”이 아니라 “검증된 연속 클립 또는 구간을 선택하고, 연결부만 색인으로 보정하는 법”을 중심으로 진행하는 것이 더 적절해 보인다.

## Claude 피드백 (2026-06-09)

삭제된 레거시 `cascadeur-rnd-fix-generation-cycle` 문서의 PoseDatabase 색인 기반 포즈 픽 부분에 대한 2026-06-09 검토다. 결론부터: 포즈 픽이 아쉬운 근본 원인은 **색인이 포즈의 "모양"은 보지만 "속도"는 보지 않는다**는 데 있다.

### 1. 근본 진단 — 색인에 속도 차원이 빠져 있다

현재 색인 필드는 풍부하다 (`phase`, `supportFoot`, `contactFoot`, `similarity`, `actualCycleRole`, COM/foot continuity). 그러나 이 정보는 전부 **정지 포즈의 형태**를 설명한다. 걷기 품질을 결정하는 것은 포즈 형태가 아니라 **포즈와 포즈 사이의 속도**다.

- 두 포즈가 형태(`similarity`)가 동일해도, 하나는 발이 내려오는 중이고 하나는 올라가는 중이면 속도가 정반대다. 이 둘을 이어붙이면 동작이 거꾸로 튄다.
- `similarity` 는 포즈 거리(형태)만 측정하고 속도 일치는 측정하지 않는다. 그래서 "색인상 맞는 포즈"를 골라도 이어붙이면 부자연스럽다.
- 지금까지의 실패 증상 (v46 "틱장애", 컨베이어벨트, 마네킹, 발 미끄러짐) 은 **전부 동일한 병 — 이음매에서의 속도 불연속**이다.

즉 현재 구조는 모션 매칭을 손으로 재현하고 있는데, 모션 매칭의 핵심 입력 중 하나인 velocity feature 를 빼고 pose feature 만으로 매칭하고 있다.

### 2. 포즈 픽 개선 제안

**(a) 선택 단위를 "포즈 1개" 가 아니라 "연속 구간(segment)" 으로.**
키프레임마다 포즈를 독립 선택하지 말고, 같은 원본에서 연속된 프레임 덩어리를 원본 간격 그대로 가져온다. 그러면 그 구간 내부의 속도가 보존된다. 색인은 "어떤 구간을 / 어디서 이어붙일지" 를 고르는 데 쓰고, 이음매에서만 AI 보간을 적용한다.

**(b) `sourceFrameDelta` 를 완전히 폐기하지 말 것 — 속도의 대리값이다.**
접지 사이 프레임 수 = 원본 보행 속도다. 전체 타임라인을 강제하는 하드 룰로 쓰는 것은 폐기가 맞지만, **"같은 원본 연속 구간 안에서는 원본 간격 보존" 은 velocity/rhythm 힌트로 볼 수 있다.** 과거 `FL90_L_v38_FixCycleRef`의 특정 배치값 자체는 현재 production rule이 아니다. 현재는 원본 프레임 번호를 배치 규칙으로 쓰지 않고, 실제 motion velocity / contact / trajectory 분석으로 다시 판단한다.

**(c) 색인에 속도 필드를 추가하고, 이음매 선택을 속도 인지로.**
각 포즈에 원본의 앞뒤 프레임 차이로 계산한 **발 속도 / COM 속도** 를 넣는다. 이음매 후보 선택 비용을 "직전 구간 끝 속도 ↔ 다음 구간 시작 속도가 얼마나 일치하는가" 로 계산한다. 이것이 사실상 **오프라인 모션 매칭 cost function** 이며, 현재 빠져 있는 결정적 차원이다. `actualCycleRole` 의 nearest-similarity 재해석(seam → left_contact 등)도 형태가 아니라 속도까지 함께 봐야 잘못된 phase 로 끌려가지 않는다.

### 3. 북극성 지표 — 이음매 속도 연속성

지금까지의 실패는 전부 이음매 속도 불연속의 발현이다. 따라서 시각 리뷰로 판단하기 전에 **각 이음매에서 주요 본의 속도 불연속(프레임당 가속도 스파이크)을 숫자로 측정** 하고, 그 값을 최소화하는 것을 생성 목표로 삼는다. sanity 항목에 이 측정값을 추가하면 버전을 돌릴 때마다 객관적 점수가 나와 감(感) 의존을 줄일 수 있다.

> 요약: 포즈 픽의 아쉬움은 "형태는 보는데 속도를 안 봐서" 이고, 방향은 "포즈 단위 → 속도 보존 구간 단위 선택 + 속도 인지 매칭 + 이음매 속도 연속성 측정" 이다.
