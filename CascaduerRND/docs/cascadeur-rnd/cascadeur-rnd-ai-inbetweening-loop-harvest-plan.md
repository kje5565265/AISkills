# Cascadeur AI Inbetweening Loop Harvest Plan

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> 이 문서는 현재 1차 R&D 트랙을 관리한다.
> 목표는 Cascadeur AI Inbetweening / AutoPhysics로 자연스러운 루프 구간을 먼저 만들고, 그 검증된 구간을 템플릿과 PoseDatabase 후보로 수확하는 것이다.
>
> `cascadeur-rnd-template-assembly-plan.md`는 현재 활성 트랙이 아니라 보류된 미래 후보 문서다.
> 현재는 loop harvest와 AI/procedural guide pose 생성 검증을 이 문서에서 우선 관리한다.
> guide pose 생성 규칙과 contract schema는 [cascadeur-rnd-guide-pose-generation.md](./cascadeur-rnd-guide-pose-generation.md)에 기록한다.

## 1. 목표

현재 최종 목표는 두 단계로 나눈다.

1. AI Inbetweening / AutoPhysics를 사용해 보기 좋은 보행 루프 또는 브릿지 애니메이션을 만든다.
2. 1번에서 부족한 guide pose가 드러나면, 실제 trajectory와 Motion Pattern Learning을 기준으로 AI/procedural guide pose를 만든다.
3. 검증된 구간과 guide pose만 나중에 템플릿 또는 PoseDatabase 후보로 넘긴다.

이 문서는 1번과 2번을 다룬다.

## 2. 산출물

성공한 생성 결과는 다음 정보를 함께 남긴다.

- 생성된 `.casc` 파일
- PreAutoPhysics 파일과 PostAutoPhysics 파일
- 검증된 루프 구간 시작/끝 프레임
- 해당 구간이 자연스럽게 반복되는지에 대한 육안 판정
- 발자국 정합, plant drift, COM 진행, pelvis/torso 안정성, loop seam 측정값
- 수확 가능한 contact / passing / support shift 포즈 프레임
- 이 결과가 어떤 입력 포즈, 거리, 시간, section 설정, AutoPhysics 절차로 만들어졌는지

중요한 표현:

```text
이 구간은 Cascadeur AI Inbetweening / AutoPhysics를 통해 생성한 루프 구간이고,
PostAutoPhysics 기준으로 N~M 프레임이 자연스럽게 루프되는 것으로 검증되었다.
```

이 문장이 성립한 구간만 템플릿 후보로 넘긴다.

## 3. 기본 제작 흐름

1. 입력 포즈 또는 최소 contact anchor를 고른다.
2. 포즈 자격을 측정한다.
3. 발자국 기준으로 거리와 시간 간격을 계산한다.
4. 전신 point cloud key를 sparse하게 배치한다.
5. 하체/골반은 AI Inbetweening + IK, 상체/무기/팔은 Classic/FK 또는 별도 보호 설정으로 분리한다.
6. 단일 사이클 완성을 목표로 하지 말고, 과도 구간을 포함한 긴 생성 결과를 만든다.
7. AutoPhysics는 `Switch Auto Physics -> wait -> Snap to Auto Physics` 순서로 적용한다.
8. PostAutoPhysics 결과를 자동 측정하고, 그 뒤 viewport에서 육안 검증한다.
9. 전체 결과물이 아니라 중간 안정 구간만 잘라 템플릿 후보로 등록한다.

## 4. 포즈 선택 원칙

포즈 이름보다 측정값을 우선한다.

필수 조건:

- trailing foot의 ball이 실제로 접지되어 있을 것
- COM이 진행 중일 것
- Start/End 계열의 멈추기 직전/직후 포즈를 contact anchor로 쓰지 않을 것
- stance / follow / step distance가 스윙 한계 안에 있을 것
- 골반과 상체 기준점이 전투 보행 기준에서 무너지지 않을 것

특히 발 위치가 1순위다. pelvis Y나 상체 느낌은 발자국과 접지 구조가 통과한 뒤에 보는 품질 지표다.

## 5. 같은쪽 Contact 반복과 SKIP 문법

같은쪽 contact를 1 cycle 간격으로 반복하는 방식은 허용된다. 단, 이것은 단순히 같은 포즈를 일정 거리로 복사하는 뜻이 아니다.

허용 조건:

- contact 포즈의 stance를 측정해 cycle distance를 정한다.
- plant foot / trailing ball 기준으로 첫 발자국을 정렬한다.
- 반대발은 의도적으로 키를 비워 AI가 생성하게 한다.
- 생성 후 반대발 착지 위치, 보폭 페어링, plant drift를 반드시 측정한다.

실패 조건:

- 같은 contact 포즈를 임의 거리로 반복했는데 반대발 착지 위치가 맞지 않는 경우
- 발 위치 위상은 그대로인데 COM만 전진하는 경우
- 발이 키 사이에서 뒤로 끌리거나 한 프레임에 과도하게 이동하는 경우
- foot/ball 기준이 아니라 pelvis Y만 보고 걷기 성공으로 판단하는 경우

## 6. 검증 게이트

생성 직후 최소한 다음 값을 로그로 남긴다.

- key frame list
- COM 진행 축 이동량과 속도 편차
- left/right foot 또는 ball의 frame간 XZ 이동량
- foot / ball Y의 ground penetration
- plant 구간 drift
- 발자국 페어링 오차
- 좌우 발 위상 교대 여부
- swing foot이 support foot을 지나 전방에 착지하는지
- stance foot이 접지 중 월드 좌표에서 고정되는지
- 보폭이 캐릭터 스케일과 COM 이동량에 비해 너무 짧지 않은지
- loop seam에서 pelvis / foot / ball delta
- pelvis 수직 진폭
- torso / weapon 기준점 유지 여부

수치 없이 "좋아 보임", "걷기 같음", "수정됨"으로 보고하지 않는다.

정면 걷기에서 "걷는다"는 판정은 최소한 다음 구조를 만족해야 한다.

- 한 발이 stance foot으로 바닥에 고정된다.
- 반대발이 swing foot으로 뒤에서 앞으로 이동해 stance foot을 지나 착지한다.
- 이후 두 발의 역할이 바뀐다.
- COM은 지지발 위를 지나 전진하되, 지지발을 뒤로 밀어내지 않는다.
- 발이 바닥 아래로 들어가거나, 접지 중 발 위치가 월드 좌표에서 크게 이동하면 실패다.

## 7. 현재 정면 걷기 1차 목표

현재 즉시 목표는 보유 PoseDatabase 포즈만으로 자연스러운 정면 걷기 루프를 만드는 것이다.

2026-06-16 방향 정정:

- v7/v8처럼 한 사이클을 손으로 맞추는 방식은 보폭/COM 조정 테스트로는 의미가 있지만, 최종 목표로 삼지 않는다.
- 시작 포즈와 끝 포즈의 위상, 발 위치, 속도가 완전히 같은 loop seam이 아니면 Inbetweening이 요구하는 프레임 수와 보폭이 계속 달라진다.
- 따라서 현재 목표는 "하나의 사이클을 억지로 완성"하는 것이 아니라, 긴 AI/AutoPhysics 생성 결과에서 안정적으로 반복되는 구간을 찾아 수확하는 것이다.
- 애니메이션이 바뀔 때마다 손으로 다시 맞추는 것이 아니라, 긴 생성 -> 자동 측정 -> 안정 loop seam 탐색 -> 템플릿/포즈 수확 절차를 재사용 가능한 수확기로 만든다.

판정 순서:

1. 발자국 / 접지 / 보폭이 맞는지 본다.
2. 반대발이 자연스럽게 생성되거나 교대되는지 본다.
3. COM이 멈추지 않고 진행하는지 본다.
4. pelvis / torso / weapon이 전투 보행 기준을 유지하는지 본다.
5. loop seam이 수확 가능한지 본다.

검증된 루프 구간이 나오면 그 구간을 템플릿 후보로 넘기고, 그 안에서 교차가 좋은 포즈를 PoseDatabase 후보로 추가한다.

## 8. 수확 후보로 승격하는 조건

다음 조건을 만족하면 템플릿/PoseDatabase 후보로 기록한다.
단, `cascadeur-rnd-template-assembly-plan.md` 자체는 아직 활성 제작 트랙으로 보지 않는다.

- 루프 구간이 PostAutoPhysics 기준으로 자연스럽게 반복된다.
- 루프 시작/끝 프레임이 고정되어 있다.
- 발자국과 plant drift가 허용 범위 안에 있다.
- contact / passing / support phase가 문서화되어 있다.
- 동일 설정으로 재생성 가능하다.

필요한 구간이나 guide pose가 현재 보유 자산에 없으면, 이 문서의 활성 트랙으로 돌아와 AI Inbetweening / AutoPhysics 또는 AI/procedural guide pose 생성으로 먼저 검증한다.

## 9. 2026-06-16 정면 걷기 LongHarvest v1 결과

실험 파일:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_LongHarvest_v1_D100_PostAutoPhysics.casc`
- 생성 로그: `Local/Logs/create_forward_walk_long_harvest_v1_D100.txt`
- 분석 로그: `Local/Logs/analyze-forwardwalk-long-harvest-v1-d100-post.json`
- 루프 후보 점수: `Local/Logs/score-forwardwalk-long-harvest-v1-d100-windows.json`

입력 구조:

- 0~180 프레임까지 30프레임 단위 cycle을 길게 생성했다.
- 직접 authored key는 `0, 8, 13, 22, 30, ... , 180`의 sparse key만 사용했다.
- 30프레임 boundary는 `left_a / left_b`를 교대로 사용했다.
- 60프레임 full-cycle 후보만 루프 수확 대상으로 본다.

검증 결과:

- keyframe 검증상 의도하지 않은 중간 key는 없다.
- 전체 COM Z 이동량은 약 600cm이며, 60프레임 후보 구간마다 약 200cm 이동한다.
- pelvis Y 진폭은 약 2.38cm로 v7/v8과 동일 수준이다.
- 시작/끝 상대 발 위치가 맞는 60프레임 후보는 존재한다.
- 단, foot Y 바닥 침투 게이트를 추가한 뒤 모든 후보가 `valid=false`로 판정되었다.
- 이후 stance drift / foot overslide / gait phase 게이트를 추가한 결과, 모든 후보가 `foot_penetration`, `stance_foot_sliding`, `foot_teleport_or_overslide`로 실패했다.
- 현재 결과는 loop seam 후보 탐색에는 의미가 있지만, 실제 보행 루프나 템플릿 수확 후보로 넘기면 안 된다.

후보 판정:

| 후보 구간 | 판정 | 이유 |
|---|---|---|
| 30~90 | seam 1순위 / 수확 불가 | endpoint pose error와 COM delta는 맞지만, foot penetration 최대 약 5.05cm, stance drift 최대 약 237.52cm, 5프레임 foot step 최대 약 65.64cm로 실패한다. |
| 90~150 | seam 2순위 / 수확 불가 | 30~90과 비슷한 seam 품질이지만, foot penetration 최대 약 6.22cm, stance drift 최대 약 237.17cm, 5프레임 foot step 최대 약 65.76cm로 실패한다. |
| 60~120 | seam 보조 / 수확 불가 | 수치상 seam은 맞지만, foot penetration / stance drift / foot overslide가 모두 실패한다. |
| 0~60 | 제외 우선 | 시작 과도 구간을 포함한다. |
| 120~180 | 제외 | 끝단에서 foot step과 COM step이 커지고, foot penetration도 최대 약 6.70cm로 실패한다. |

현재 해석:

- v7/v8처럼 한 사이클을 직접 완성하려는 접근보다, 긴 결과에서 중간 안정 구간을 수확하는 접근이 더 맞다.
- 이번 v1은 "최종 성공 루프"라기보다 수확기 방향이 유효하다는 1차 증거다.
- 하지만 이번 v1은 바닥 침투뿐 아니라 지지발 미끄러짐과 과도한 발 이동 때문에 템플릿 후보가 아니다.
- 다음 테스트는 `30~90`과 `90~150`의 seam 구조를 참고하되, foot Y / ball Y가 바닥 아래로 내려가지 않도록 하고, stance foot을 월드 좌표에서 고정시키는 v2를 만든다.
- v2에서는 "좌/우 발이 교대로 전진한다"는 자연 보행 위상과 "지지발은 접지 중 움직이지 않는다"는 조건을 최우선으로 본다.
- 수치가 통과하고 육안도 통과한 구간만 템플릿 후보로 넘긴다.

## 10. 2026-06-16 Sparse Source-World v2/v3 결과

v1 문제:

- PoseDatabase 포즈를 COM 기준 point cloud로 재배치하면서 발자국 월드 위치가 깨졌다.
- AI Inbetweening / AutoPhysics가 비어 있는 구간을 정상 보행으로 재구성하지 못했다.
- 결과적으로 seam은 맞아도 발이 바닥을 파고들고, 보폭이 짧으며, 지지발이 미끄러졌다.

v2 변경:

- 원본 `Cascadeur_Animater/AS_M_Combat_Walk_Loop_F.casc`의 실제 월드 발자국을 가진 sparse anchor만 남기는 방식으로 바꿨다.
- 결과: `Cascadeur_Auto_Result/ForwardWalk_SparseSourceWorld_v2_PostAutoPhysics.casc`
- 문제: 일부 의도 anchor가 실제 key로 남지 않아 `13/18/30/43/52` 같은 핵심 위상 프레임이 빠졌다.
- 판정: 바닥 침투는 개선됐지만, 긴 구간을 AI가 억지로 보간하면서 여전히 발 미끄러짐과 overslide가 남았다.

v3 변경:

- v2에서 빠졌던 anchor 문제를 고치기 위해, source-world anchor frame을 먼저 강제로 key화한 뒤 나머지 key를 제거했다.
- 결과: `Cascadeur_Auto_Result/ForwardWalk_SparseSourceWorld_v3_PostAutoPhysics.casc`
- key 검증상 의도한 anchor `0, 6, 9, 13, 15, 18, 23, 30, 38, 43, 52, 60, 70, 76, 85, 94, 96`이 모두 남았다.
- v3 분석상 foot penetration은 최대 약 1.10cm로 v1/v2보다 개선됐다.
- v3는 원본 월드 발자국을 보존하는 sparse inbetweening 테스트로서 현재 가장 유효한 후보이며, viewport에서 실제 보행감과 발 미끄러짐을 육안 검증해야 한다.

검증기 보정 메모:

- 현재 `score_forward_walk_loop_windows.py`의 stance drift / foot step 기준은 5프레임 샘플만 사용하기 때문에 원본 정상 보행도 일부 실패로 잡는다.
- 따라서 이 점수기는 "명백한 실패를 거르는 1차 경고"로 사용하고, 최종 보행 성공 판정은 원본 기준값과 viewport 리뷰를 함께 사용한다.
- 다음 보정은 per-frame contact interval을 사용해 stance foot drift를 계산하는 것이다. 5프레임 샘플만으로 contact 구간을 묶으면 swing 구간을 stance drift로 오판할 수 있다.

## 11. 2026-06-16 Sparse Source-World v4 결과

v3 화면 리뷰:

- 85프레임까지는 보행 위상을 비교적 잘 유지했다.
- 85 이후 마지막 구간에서 발이 미끄러지며 끝나는 문제가 있었다.
- 원인은 `94/96`이 새 착지라기보다 `0`으로 돌아가기 위한 loop seam / wrap 구간인데, 다음 사이클 컨텍스트 없이 96에서 닫았기 때문이다.

v4 변경:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_SparseSourceWorld_v4_PostAutoPhysics.casc`
- 타임라인을 126프레임까지 늘렸다.
- `96` 뒤에 다음 사이클 초반 anchor를 추가했다.
- 추가 anchor는 원본 `6, 9, 13, 15, 18, 23, 30` 프레임의 source-world point cloud를 원본 0~96 cycle delta만큼 앞으로 민 것이다.
- 의도한 anchor는 `0, 6, 9, 13, 15, 18, 23, 30, 38, 43, 52, 60, 70, 76, 85, 94, 96, 102, 105, 109, 111, 114, 119, 126`이다.

현재 해석:

- `96`은 최종 착지 프레임처럼 쓰지 않는다.
- `96~126`은 다음 사이클로 끌어주는 tail buffer다.
- 루프/수확 후보는 tail buffer가 아니라 `0~96` 내부 안정 구간 또는 `30~96` 근처에서 다시 봐야 한다.
- v4는 v3의 "마지막에 seam으로 끌려가며 미끄러지는 결말"을 줄이기 위한 테스트다.
- viewport에서 85 이후가 실제로 자연스럽게 다음 걸음으로 이어지는지 확인한다.

v4 0~60이 오늘 결과 중 가장 걷기처럼 보인 이유:

- 0~9: left foot이 거의 고정된 상태에서 COM이 앞으로 접근한다. 왼발은 지지발이고 오른발은 뒤에서 앞으로 스윙을 시작한다.
- 10~15: COM이 왼발 근처를 지나가고, 오른발이 전방으로 크게 이동해 다음 지지 위치를 만든다.
- 18~24: right foot이 낮게 붙어 있고 Z 이동이 작아지며 오른발 지지 구간이 생긴다. 이때 left foot은 뒤에서 앞으로 넘어온다.
- 25~30: left foot이 다시 전방으로 나가 left lead/contact 형태가 된다. 오른발은 뒤쪽 지지 기준으로 남는다.
- 31~38: left foot이 거의 고정된 상태에서 COM이 왼발 위로 지나가고, right foot이 뒤에서 앞으로 스윙한다.
- 40~43: right foot이 전방 지지 위치로 들어오며 좌우 역할이 바뀐다.
- 43~53: right foot이 지지발처럼 유지되고, left foot이 뒤에서 앞으로 스윙한다.
- 54~60: left foot이 다시 전방으로 나가며 다음 left contact로 도달한다.

이 흐름은 다음 걷기 필수 요소를 만족한다.

- 좌우 발의 lead가 교대된다.
- 지지발이 완전히 고정되지는 않지만, 지지 구간에서는 상대적으로 Z 이동이 줄어든다.
- 스윙발은 뒤에서 앞으로 COM을 지나간다.
- COM은 지지발 위를 지나 다음 지지발 쪽으로 이동한다.
- 발이 전방에 박혀 있는데 몸통이 늦게 따라오는 v5 초반 문제보다 자연스럽다.

따라서 v4 0~60은 "성공 확정"은 아니지만, 현재까지의 정면 걷기 실험 중 보행 문법을 가장 잘 보여주는 기준 구간으로 본다.

## 12. 2026-06-16 Minimal Inbetween 0~60 v5 결과

v4 리뷰 반영:

- v4는 96 이후 다음 사이클 anchor를 붙였지만, 애니메이터 원본 프레임을 너무 많이 가져와서 인비트위닝 실험이라기보다 원본 포즈 재조립에 가까워졌다.
- 따라서 v5는 0~60 안에서 최소 contact anchor만 두고, 중간은 Cascadeur AI Inbetweening / AutoPhysics가 만들게 하는 테스트로 바꿨다.

v5 입력:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_MinimalInbetween_0_60_v5_PostAutoPhysics.casc`
- target frame `0`: source `AS_M_Combat_Walk_Loop_F` frame 30 left contact
- target frame `30`: source `AS_M_Combat_Walk_Loop_F` frame 43 right contact
- target frame `60`: source `AS_M_Combat_Walk_Loop_F` frame 60 left contact
- key 검증상 실제 key frame은 `0, 30, 60`만 남았다.
- 중간 프레임 포즈나 tail/wrap 포즈는 가져오지 않았다.

v5 분석:

- COM delta는 약 211cm로 원본 30~60 구간의 전진량을 유지한다.
- gait phase sign change는 2회로 좌우 발 교대 구조는 생겼다.
- foot penetration은 최대 약 1.86cm로 허용 범위 안이다.
- 그러나 30~45 부근에서 지지발로 보여야 하는 오른발의 Z 이동이 커서 foot sliding 경고가 남는다.
- 현재 자동 점수기는 `stance_foot_sliding`, `foot_teleport_or_overslide`를 실패로 잡는다.

현재 해석:

- v5는 지금까지 중 가장 "인비트위닝으로 걷기를 만든다"는 목표에 가까운 실험이다.
- 다만 아직 성공 판정은 아니다.
- 다음 확인은 viewport에서 0~60 전체가 정면 걷기로 보이는지, 특히 30 이후 오른발 지지 구간이 미끄러지는지 보는 것이다.
- 실패하면 다음 v6는 0/30/60만 유지하되, 지지발 또는 ball contact 계열만 보호하는 추가 key/constraint를 최소로 넣는 방향으로 간다.

## 13. 2026-06-16 Minimal Inbetween 0~60 v6 결과

v5 화면 리뷰:

- 7프레임 부근에서 몸통에 비해 왼발이 지나치게 앞에 있었다.
- 원인은 target 0에 source frame 30 left contact를 그대로 사용했기 때문이다.
- source frame 30 자체가 left foot이 COM보다 약 57cm 앞에 있는 극단 contact pose라, AI가 만든 문제가 아니라 시작 anchor 선택 문제다.

v6 변경:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_MinimalInbetween_0_60_v6_PostAutoPhysics.casc`
- target frame `0`: source frame 38 left passing
- target frame `20`: source frame 43 right contact
- target frame `40`: source frame 52 right passing
- target frame `60`: source frame 60 left contact
- key 검증상 실제 key frame은 `0, 20, 40, 60`만 남았다.

v6 분석:

- 0프레임 leftRelZToCom은 약 `+1.88cm`, 5프레임은 약 `-6.45cm`다.
- v5처럼 초반 왼발이 COM보다 50cm 이상 앞에 고정되는 문제는 사라졌다.
- foot penetration은 최대 약 `1.82cm`로 허용 범위 안이다.
- gait phase sign change는 2회로 좌우 교대 구조는 유지된다.
- 다만 60프레임이 left contact라 마지막에는 다시 큰 보폭 포즈로 도달한다.
- 현재 자동 점수기는 여전히 `stance_foot_sliding`, `foot_teleport_or_overslide`를 경고한다.

현재 해석:

- v6는 v5보다 초반 보행 실루엣이 더 타당하다.
- 시작 anchor는 contact보다 passing이 낫다는 결론을 얻었다.
- 다음 리뷰는 viewport에서 0~20 초반이 실제로 자연스러운지, 그리고 40~60에서 left contact로 갈 때 발이 과하게 튀는지 보는 것이다.

## 14. 2026-06-16 Inbetweening PoseDatabase v7 결과

이번 실험의 목적:

- 기존 `Cascadeur_PoseDatabase`를 사용하지 않는다.
- v4 0~60 중 "걷기 문법에 꼭 필요한 필수키"만 새 pose database로 분리한다.
- 많은 키를 억지로 유지하지 않고, Cascadeur AI Inbetweening / AutoPhysics가 보간할 여지를 남긴다.

새 폴더:

- `Cascadeur_InbetweeningPoseDatabase/`
- manifest: `Cascadeur_InbetweeningPoseDatabase/inbetweening_pose_manifest.json`

v4 0~60에서 추출한 필수 포즈:

- `0`: left support start
- `10`: first passing
- `18`: right support settle
- `30`: left contact
- `38`: second passing
- `43`: right contact
- `54`: third passing
- `60`: left contact end

생성 결과:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_InbetweeningPoseDB_v7_PostAutoPhysics.casc`
- pre-auto result: `Local/Generated/ForwardWalk_InbetweeningPoseDB_v7_PreAutoPhysics.casc`
- 생성 로그: `Local/Logs/create_forward_walk_from_inbetweening_pose_db_v7.txt`
- 검증 CSV: `Local/Logs/analyze-walk-every-frame-v7-0-60.csv`

생성 로그 기준:

- anchor frame은 `0, 10, 18, 30, 38, 43, 54, 60`만 사용했다.
- 강제 key는 `144`개만 남겼다.
- 기존 dense key `3222`개를 제거했다.
- lower layer는 AI/IK, upper layer는 Classic/FK 성격을 유지했다.
- AutoPhysics `Switch Auto Physics`와 `Snap to Auto Physics`를 적용했다.

v7 0~60 분석:

- 0~9 left support 구간에서 left foot Z drift는 약 `0.12cm`다.
- 18~24 right support 구간에서 right foot Z drift는 약 `0.26cm`다.
- 31~38 left support 구간에서 left foot Z drift는 약 `0.84cm`다.
- 43~48은 right contact가 정착되는 구간이고, 49~60부터 right foot이 거의 고정된다.
- 49~60 right support 구간에서 right foot Z drift는 약 `0.28cm`다.

현재 해석:

- v7은 "새 InbetweeningPoseDatabase + 필수키만 사용"이라는 방향 검증에는 성공했다.
- v4 0~60이 가진 핵심 보행 문법, 즉 지지발 고정, 스윙발 전진, COM 통과, 좌우 교대가 유지된다.
- 특히 지지발 고정성은 v4보다 더 좋아진 구간도 있다.
- 다만 viewport에서 최종적으로 걷기 실루엣, 발바닥 침투, 보폭, 상체 흔들림을 다시 확인해야 한다.

다음 판단 기준:

- 이 파일이 눈으로도 자연스러운 정면 걷기에 가깝다면, 이 방식은 "인비트위닝용 포즈 데이터베이스"의 첫 유효 사례로 남긴다.
- 눈으로 봤을 때 여전히 어색하면, 실패 원인은 포즈 개수가 아니라 추출한 필수키의 종류 또는 anchor timing이다.
- 다음 후보 조정은 포즈를 더 많이 넣는 것이 아니라, `43` right contact 이후 정착 구간을 `49` 또는 `50` 기준으로 다시 잡는 쪽이 우선이다.

## 15. 2026-06-16 Right-Start Phase Timing v8 결과

v7 리뷰 반영:

- v7은 새 `Cascadeur_InbetweeningPoseDatabase`를 사용했지만, 배치 프레임과 원본 프레임이 거의 같았다.
- 따라서 포즈 파일을 쓰더라도 "원본 몇 프레임에 있었는가"를 배치 기준으로 쓰면 안 된다.
- 이번 v8은 원본 프레임 번호가 아니라 `보행 phase`와 `phase duration`만 사용해서 오른발이 앞에 있는 상태로 시작하는 테스트다.

v4/v7에서 얻은 phase duration 힌트:

- right contact에서 left contact까지 약 `17`프레임.
- left contact에서 right contact까지 약 `18`프레임.
- contact 직후 stable support까지는 약 `6~8`프레임 정도의 정착 구간이 필요하다.
- passing은 contact-to-contact 구간의 중간부에 배치하는 것이 자연스럽다.

v8 입력:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_RightStart_PhaseTiming_v8_PostAutoPhysics.casc`
- 생성 스크립트: `Local/Scripts/create_forward_walk_right_start_phase_timing_v8.py`
- 생성 로그: `Local/Logs/create_forward_walk_right_start_phase_timing_v8.txt`
- 분석 CSV: `Local/Logs/analyze-walk-every-frame-v8-right-start-0-60.csv`

v8 phase plan:

- target `0`: right contact start
- target `10`: left passing from right support
- target `17`: left contact
- target `27`: right passing from left support
- target `35`: right contact
- target `45`: left passing from right support
- target `52`: left contact
- target `60`: right passing continue

중요한 차이:

- source pose frame은 "포즈 의미 선택"에만 사용했다.
- target frame은 새 phase timing으로 따로 정했다.
- target COM Z도 원본 `sourceCom`을 그대로 쓰지 않고 synthetic step placement로 새로 만들었다.

검증:

- 실제 key frame은 `0, 10, 17, 27, 35, 45, 52, 60`만 남았다.
- key count는 `144`다.
- 0프레임은 right foot이 앞에 있고 left foot이 뒤에 있는 오른발 시작 포즈가 맞다.

수치 리뷰:

- 0~8 right support 후보 구간에서 right foot Z drift는 약 `5.8cm`다.
- 17~24 left support 후보 구간에서 left foot Z drift는 약 `12.7cm`다.
- 35~43 right support 후보 구간에서 right foot Z drift는 약 `11.3cm`다.
- 52~60 left support 후보 구간에서 left foot Z drift는 약 `2.6cm`다.

현재 해석:

- v8은 "오른발 앞 시작"과 "원본 프레임 번호에서 벗어난 phase 재배치"는 성공했다.
- 하지만 지지발 고정 품질은 v7보다 나빠졌다.
- 원인은 포즈 선택보다 synthetic COM / step placement가 접지발 위치와 완전히 맞지 않았기 때문으로 본다.
- 다음 개선은 phase timing보다 contact foot을 기준으로 target COM을 역산하는 방식이 우선이다.

다음 v9 방향:

- 각 contact pose에서 앞발의 world Z 목표를 먼저 정한다.
- 그 다음 해당 pose의 `foot_rel_z`를 빼서 target COM Z를 계산한다.
- passing pose는 양쪽 contact COM 사이를 선형 보간하되, 지지발이 있는 쪽으로 약간 늦게 이동시킨다.
- 이렇게 해야 "오른발 시작"은 유지하면서도 v7 수준의 지지발 고정을 회복할 가능성이 높다.

## 16. 2026-06-16 Right-Start Phase Timing v9 180f 결과

v8 화면 리뷰 반영:

- v8은 생각보다 자연스럽게 나왔다.
- 따라서 60프레임으로 짧게 끊지 않고, 같은 원칙으로 180프레임까지 확장했다.
- 이번에도 원본 프레임 번호는 배치 기준으로 사용하지 않았다.

v9 입력:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_RightStart_PhaseTiming_v9_180f_PostAutoPhysics.casc`
- 생성 스크립트: `Local/Scripts/create_forward_walk_right_start_phase_timing_v9_180f.py`
- 생성 로그: `Local/Logs/create_forward_walk_right_start_phase_timing_v9_180f.txt`
- 분석 CSV: `Local/Logs/analyze-walk-every-frame-v9-right-start-0-180.csv`
- key 검증: `Local/Logs/verify-forwardwalk-right-start-v9-180f-post-keyframes.json`

v9 생성 규칙:

- 길이: `0~180`
- contact 간격은 v4/v7/v8에서 얻은 `17/18`프레임 교대 패턴을 반복했다.
- 접지 발 목표 world Z를 먼저 정하고, 해당 포즈의 `foot_rel_z`를 빼서 target COM Z를 계산했다.
- 접지 발 목표 간격은 약 `115cm`로 반복했다.
- passing pose는 직전 contact foot보다 약 `17.5cm` 앞쪽에 배치했다.

실제 key frame:

- `0, 10, 17, 27, 35, 45, 52, 62, 70, 80, 87, 97, 105, 115, 122, 132, 140, 150, 157, 167, 175, 180`
- key count는 `396`이다.
- 기존 dense key `2970`개를 제거했다.

수치 리뷰:

- 0~8 right support 후보 구간에서 right foot Z drift는 약 `10.8cm`다.
- 17~24 left support 후보 구간에서 left foot Z drift는 약 `8.8cm`다.
- 35~43 right support 후보 구간에서 right foot Z drift는 약 `10.4cm`다.
- 52~59 left support 후보 구간에서 left foot Z drift는 약 `4.1cm`다.
- 70~78 right support 후보 구간에서 right foot Z drift는 약 `10.9cm`다.
- 87~94 left support 후보 구간에서 left foot Z drift는 약 `7.6cm`다.
- 105~113 right support 후보 구간에서 right foot Z drift는 약 `12.3cm`다.
- 122~129 left support 후보 구간에서 left foot Z drift는 약 `7.5cm`다.
- 140~148 right support 후보 구간에서 right foot Z drift는 약 `15.1cm`다.
- 157~164 left support 후보 구간에서 left foot Z drift는 약 `13.0cm`다.

현재 해석:

- v9는 v8의 보행 phase를 180프레임까지 확장하는 데 성공했다.
- contact target world Z가 누적되면서 캐릭터는 계속 앞으로 진행한다.
- 다만 수치상 지지발 drift는 v7보다 크고, 후반으로 갈수록 약간 누적되는 경향이 있다.
- 특히 마지막 `175~180`은 right contact 직후 right passing을 넣은 짧은 종료 구간이라 support 안정 구간으로 보면 안 된다.

다음 판단:

- 화면상 180프레임 전체가 걷기로 보이면, v9는 "긴 구간 phase 확장 성공"으로 남긴다.
- 발 미끄러짐이 눈에 띄면, v10은 contact 직후 `stable support` 키를 contact에서 `6~8`프레임 뒤에 별도로 추가해야 한다.
- 즉 contact와 stable support를 같은 포즈/같은 키로 보지 않고 분리하는 것이 다음 개선점이다.

## 17. 2026-06-16 Right-Start Support Lock v10 180f 결과

v9 리뷰 반영:

- v9의 `10~17` 구간에서 지지해야 할 right foot이 공중으로 뜨는 문제가 있었다.
- 뒷부분에서도 `136~142`, `150~153`, `171~176` 부근에서 게다리춤처럼 보일 수 있는 발 튐이 있었다.
- 원인은 contact/passing만 있고 contact 후 stable support lock이 없어서 AI가 지지발을 스윙발처럼 해석하는 것으로 봤다.

v10 입력:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_RightStart_SupportLock_v10_180f_PostAutoPhysics.casc`
- 생성 스크립트: `Local/Scripts/create_forward_walk_right_start_support_lock_v10_180f.py`
- 생성 로그: `Local/Logs/create_forward_walk_right_start_support_lock_v10_180f.txt`
- 분석 CSV: `Local/Logs/analyze-walk-every-frame-v10-support-lock-xyz-0-180.csv`
- key 검증: `Local/Logs/verify-forwardwalk-right-start-v10-180f-post-keyframes.json`

v10 변경:

- v9의 full body phase key는 유지했다.
- 각 contact 후 약 `7`프레임 뒤에 support foot 계열만 lock했다.
- lock 대상은 해당 side의 `foot`, `ball`, `toe` 포인트만이다.
- 마지막 `180`프레임은 right passing이 아니라 right stable support로 바꿨다.

검증:

- 실제 key frame은 `0, 7, 10, 17, 24, 27, 35, 42, 45, 52, 59, 62, 70, 77, 80, 87, 94, 97, 105, 112, 115, 122, 129, 132, 140, 147, 150, 157, 164, 167, 175, 180`이다.
- key count는 `406`이다.
- support lock frame마다 foot 계열 `5`개 포인트만 추가 key가 생성됐다.

수치 리뷰:

- `10~17`의 right foot 뜸은 v9보다 줄었다.
- 하지만 v10은 뒷부분에서 더 큰 붕괴가 생겼다.
- `141~147` 구간에서 right foot Y가 최대 약 `52cm`까지 올라갔다.
- 같은 구간에서 left/right foot Z가 큰 폭으로 되감기거나 튀었다.
- `157~175` 구간도 right foot Y가 약 `20cm` 이상 올라가며 불안정하다.

현재 해석:

- v10은 실패다.
- 부분 foot lock만 추가하면 지지발을 고정하기보다 AI/IK 해석을 더 꼬이게 만들 수 있다.
- 즉 "support foot만 키를 추가하면 해결된다"는 단순 가설은 폐기한다.
- contact 후 stable support가 필요하다는 판단은 유지하지만, foot 포인트만 잠그는 방식은 위험하다.

다음 방향:

- stable support는 foot-only lock이 아니라, 최소한 pelvis/COM/stance leg 전체가 일관된 작은 pose anchor로 들어가야 한다.
- 또는 v8처럼 자연스러웠던 60프레임 구간을 여러 번 반복하되, 반복 경계에서만 phase를 연결하는 쪽이 더 안전할 수 있다.

## 18. 2026-06-16 Right-Start Full Support v11 180f 결과

v10 실패 반영:

- v10은 foot/ball/toe만 부분적으로 lock해서 IK/AI 체인이 찢어졌다.
- 따라서 v11은 foot-only lock을 폐기했다.
- contact 후 stable support는 full body pose anchor로 넣었다.
- 의도는 발만 고정하는 것이 아니라 pelvis/COM/stance leg/foot이 일관된 상태로 짧게 유지되게 하는 것이다.

v11 입력:

- 결과: `Cascadeur_Auto_Result/ForwardWalk_RightStart_FullSupport_v11_180f_PostAutoPhysics.casc`
- 생성 스크립트: `Local/Scripts/create_forward_walk_right_start_full_support_v11_180f.py`
- 생성 로그: `Local/Logs/create_forward_walk_right_start_full_support_v11_180f.txt`
- 분석 CSV: `Local/Logs/analyze-walk-every-frame-v11-full-support-xyz-0-180.csv`
- key 검증: `Local/Logs/verify-forwardwalk-right-start-v11-180f-post-keyframes.json`

v11 변경:

- v9의 phase 구조를 유지했다.
- 각 contact 뒤 약 `7`프레임에 같은 support pose를 full body로 한 번 더 넣었다.
- v10처럼 발 포인트만 부분 lock하지 않았다.
- 마지막 `180`은 right stable support로 끝낸다.

검증:

- 실제 key frame은 `0, 7, 10, 17, 24, 27, 35, 42, 45, 52, 59, 62, 70, 77, 80, 87, 94, 97, 105, 112, 115, 122, 129, 132, 140, 147, 150, 157, 164, 167, 175, 180`이다.
- key count는 `576`이다.
- 기존 dense key `2790`개를 제거했다.

수치 리뷰:

- v10처럼 다리 체인이 찢어지는 대폭발은 사라졌다.
- 하지만 성공은 아니다.
- `8~9` 구간에서 left foot Y가 최대 약 `27.9cm`까지 올라가고, left Z가 큰 폭으로 이동한다.
- `148~153` 구간에서 left foot이 다시 빠르게 전진한다.
- `171~176` 구간은 여전히 불안정하며, `175~176`에서 right foot Z가 크게 되감긴다.

현재 해석:

- v11은 v10의 foot-only lock 실패를 일부 해결했지만, full body stable support를 같은 위치에 7프레임 유지하는 방식도 부작용이 있다.
- 같은 contact pose를 오래 붙잡으면 다음 passing/contact로 넘어갈 때 스윙발이 급히 따라잡으며 튀는 경향이 생긴다.
- 즉 stable support는 필요하지만, 같은 포즈를 정지시켜 반복하는 방식은 너무 강하다.

다음 방향:

- stable support는 contact pose 복제가 아니라 별도의 "support settle" 포즈여야 한다.
- 또는 v8처럼 잘 나온 0~60 구간을 우선 기준으로 삼고, 180프레임 확장은 후처리 반복/블렌딩 문제로 분리하는 것이 더 안전할 수 있다.

## 19. 2026-06-16 Left Turn Then Forward Walk From v4 v1 결과

목적:

- 퀄리티가 낮은 실험 파일들을 정리한 뒤, 남겨둔 `v54` L 회전 결과와 `v4` 정면 걷기 결과만 사용한다.
- `v4`가 완벽하진 않지만 현재 가장 걷기답게 나온 구간이므로, 이를 활용해 "왼쪽 회전 후 정면 걷기"를 만든다.

입력:

- turn source: `Cascadeur_Auto_Result/Reface_FL90_FromUE_NewRedirectPose_v54_IndexAndFootMotionGuard.casc`
- walk source: `Cascadeur_Auto_Result/ForwardWalk_SparseSourceWorld_v4_PostAutoPhysics.casc`

생성:

- 결과: `Cascadeur_Auto_Result/LeftTurnThenForwardWalk_FromV4_v1_PostAutoPhysics.casc`
- 생성 스크립트: `Local/Scripts/create_left_turn_then_forward_walk_from_v4_v1.py`
- 생성 로그: `Local/Logs/create_left_turn_then_forward_walk_from_v4_v1.txt`
- 분석 CSV: `Local/Logs/analyze-leftturn-then-forwardwalk-v1-xyz-0-130.csv`
- key 검증: `Local/Logs/verify-leftturn-then-forwardwalk-v1-keyframes.json`

구성:

- `0~58`: v54의 sparse left-turn anchor 사용.
- `70~130`: v4의 `0~60` 걷기 rhythm을 사용.
- v4 걷기 포즈는 원래 +Z 전진이므로, +X 전진 방향으로 90도 회전해 v54 회전 끝 방향에 맞췄다.
- support lock이나 stable support 복제는 추가하지 않았다.

실제 key frame:

- `0, 6, 10, 17, 28, 36, 41, 50, 58, 70, 80, 88, 100, 108, 113, 124, 130`
- key count는 `306`이다.

현재 해석:

- v10/v11처럼 강한 lock 조건을 걸지 않았기 때문에 큰 IK 붕괴는 없다.
- `58~70`은 v54 회전 종료에서 v4 걷기 시작으로 넘어가는 연결부다.
- 70 이후 걷기 구간은 전진축이 X이므로 기존 Z 기준 foot move 경고는 그대로 믿으면 안 된다.
- X축 기준으로 보면 70~130에서 큰 이상 후보는 `126` 부근 left foot의 빠른 전진 정도다.
- viewport에서 회전 종료 후 걷기 방향/발 미끄러짐을 확인해야 한다.

## 20. 2026-06-16 GASP Trajectory Intent Walk v1 결과

목적:

- 이전 `LeftTurnThenForwardWalk_FromV4_v1`은 58~70 구간이 비어 있어 viewport에서 70프레임 정지처럼 보였다.
- 이번 실험은 GASP 원본 `MH_M_Neutral_Walk_Reface_Start_F_L_090.motion-analysis.json`의 trajectory를 이동 의도로 사용한다.
- UE/GASP 원본의 `root.position[1]`을 Cascadeur X축 이동으로 매핑하고, v4의 검증된 걷기 포즈는 리듬/형태 힌트로만 사용한다.

입력:

- motion analysis: `UE_Sequence_Trajectory/MH_M_Neutral_Walk_Reface_Start_F_L_090.motion-analysis.json`
- redirect source: `Cascadeur_Auto_Result/Reface_FL90_FromUE_NewRedirectPose_v54_IndexAndFootMotionGuard.casc`
- walk source: `Cascadeur_Auto_Result/ForwardWalk_SparseSourceWorld_v4_PostAutoPhysics.casc`

생성:

- 결과: `Cascadeur_Auto_Result/GaspTrajectoryIntentWalk_v1_PostAutoPhysics.casc`
- pre 결과: `Local/Generated/GaspTrajectoryIntentWalk_v1_PreAutoPhysics.casc`
- 생성 스크립트: `Local/Scripts/create_gasp_trajectory_intent_walk_v1.py`
- 생성 로그: `Local/Logs/create_gasp_trajectory_intent_walk_v1.txt`
- 분석 CSV: `Local/Logs/analyze-gasp-trajectory-intent-walk-v1-0-150.csv`
- key 검증: `Local/Logs/verify-gasp-trajectory-intent-walk-v1-keyframes.json`

구성:

- `0, 6, 10, 17`은 v54 redirect anchor를 사용했다.
- `24~150`은 v4 걷기 포즈를 GASP contact/passing timing에 맞춰 sparse anchor로 배치했다.
- 실제 key frame은 `0, 6, 10, 17, 24, 31, 38, 53, 60, 68, 83, 90, 98, 113, 120, 129, 144, 150`이다.
- key count는 `324`다.
- support lock은 추가하지 않았고, lower body는 AI interpolation, upper body는 clamped bezier/FK 위주로 두었다.

검증:

- `pelvis_x`는 0프레임 약 `0.73cm`에서 150프레임 약 `1031.11cm`까지 계속 증가했다.
- 10프레임 단위 이동량은 대체로 `63~80cm` 범위로 유지되어, 이전 v1의 70프레임 정지 문제는 재현되지 않았다.
- 프레임 간 큰 foot X jump 후보는 CSV 기준 발견되지 않았다.
- foot vertical 후보값은 left 약 `-2.8cm`, right 약 `-3.85cm`까지 내려가서 바닥 침투 후보가 남아 있다.

현재 해석:

- GASP trajectory는 "의도/속도/endpoint contract"로 사용하는 것이 유효해 보인다.
- 다만 현재 v1은 strafe-left 원본 의도에 v4 forward-walk 포즈를 회전해 얹은 실험이라, viewport에서 발 교차와 보폭 품질을 별도로 확인해야 한다.
- 다음 개선은 trajectory를 유지하되, foot penetration 보정과 접지 발의 sliding 검증을 후처리/검증 단계로 분리하는 쪽이 맞다.

## 21. 2026-06-16 Walk-Pose Redirect Direction Batch v1 결과

목적:

- `WalkPoseToLeftTurn_v1`에서 idle 시작 대신 걷는 중 포즈로 0~17 L 회전을 만들었고, 왼발 support가 매우 안정적으로 유지되는 성공 결과가 나왔다.
- 같은 원리를 R/B/45도 사이각 방향으로 확장한다.
- 시작과 끝 두 key만 사용하고, 중간 포즈를 강제로 넣지 않는다.

생성 원리:

- source pose는 v54의 frame `17` 오른발-forward redirect-end 포즈다.
- frame `0`은 같은 포즈를 시작 방향(+Z)으로 회전해서 배치한다.
- frame `17`은 각 목표 방향으로 회전해서 배치한다.
- 이동 거리는 GASP frame `17`의 root displacement `83.229782cm`를 사용한다.
- AutoPhysics를 적용한 post 파일을 저장한다.

생성:

- 생성 스크립트: `Local/Scripts/create_walkpose_redirect_direction_batch_v1.py`
- 생성 로그: `Local/Logs/create_walkpose_redirect_direction_batch_v1.txt`
- `Cascadeur_Auto_Result/WalkPoseToRedirect_R90_v1_PostAutoPhysics.casc`
- `Cascadeur_Auto_Result/WalkPoseToRedirect_B180_v1_PostAutoPhysics.casc`
- `Cascadeur_Auto_Result/WalkPoseToRedirect_FL45_v1_PostAutoPhysics.casc`
- `Cascadeur_Auto_Result/WalkPoseToRedirect_FR45_v1_PostAutoPhysics.casc`
- `Cascadeur_Auto_Result/WalkPoseToRedirect_BL135_v1_PostAutoPhysics.casc`
- `Cascadeur_Auto_Result/WalkPoseToRedirect_BR135_v1_PostAutoPhysics.casc`

검증 상태:

- 모든 파일은 frame `0`과 `17` 두 key만 사용한다.
- 각 파일의 key count는 로그 기준 `36`이다.
- 각 방향 모두 lower body는 AI interpolation, upper body는 clamped bezier/FK 위주로 설정했다.
- 한 번에 여러 Cascadeur scene을 열면 메모리 경고가 발생할 수 있으므로, viewport 검증은 필요한 방향만 하나씩 열어서 진행한다.

현재 해석:

- 방향 전환 포즈는 "많은 중간 pose"보다 "좋은 walking-phase start pose + 정확한 endpoint pose"가 더 중요하다.
- L 성공 케이스를 기준으로 보면, redirect 계열은 PoseDatabase 대량 검색보다 방향별 회전/endpoint contract로 템플릿화할 가능성이 높다.

## 22. 2026-06-16 Walk-Pose Redirect All Directions Timeline v1 결과

목적:

- 방향별 redirect를 개별 `.casc`로 나누지 않고, 하나의 Cascadeur 파일 안에서 비교할 수 있게 묶는다.
- 한 캐릭터/한 타임라인에 여러 redirect clip을 순서대로 배치한다.

생성:

- 결과: `Cascadeur_Auto_Result/WalkPoseRedirect_AllDirectionsTimeline_v1_PostAutoPhysics.casc`
- pre 결과: `Local/Generated/WalkPoseRedirect_AllDirectionsTimeline_v1_PreAutoPhysics.casc`
- 생성 스크립트: `Local/Scripts/create_walkpose_redirect_all_directions_timeline_v1.py`
- 생성 로그: `Local/Logs/create_walkpose_redirect_all_directions_timeline_v1.txt`
- key 검증: `Local/Logs/verify-walkpose-redirect-all-directions-timeline-v1-keyframes.json`

구간:

- `0~17`: L90
- `30~47`: R90
- `60~77`: B180
- `90~107`: FL45
- `120~137`: FR45
- `150~167`: BL135
- `180~197`: BR135

검증:

- 실제 key frame은 `0, 17, 30, 47, 60, 77, 90, 107, 120, 137, 150, 167, 180, 197`이다.
- key count는 `252`다.
- 각 구간은 동일한 v54 frame `17` 오른발-forward 포즈를 사용한다.
- 구간 사이의 `17~30`, `47~60` 등은 비교용 리셋 구간이므로 최종 clip으로 평가하지 않는다.
