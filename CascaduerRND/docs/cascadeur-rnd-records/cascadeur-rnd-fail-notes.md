# Cascadeur R&D Fail Notes

> **R&D 트랙: 공유 (A·B 공통)**. [트랙 구분](../cascadeur-rnd-tracks.md)

> Record type: failed approaches and retry guardrails.

> Migration note: this document is historical R&D context. Legacy references such as `Scripts/AnimationPipeline/...` and `NaviLog/...` describe the old Proto_NAVI layout. In AnimAutomation, use `Scripts/Cascadeur/...`, `Local/Logs`, `Local/Plans`, and `Local/Dumps` for new work.


> 2026-06-08 / 김재우: Codex의 버전 패치 사고방식 실패 기록 추가.

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-05-12 | Codex | Cascadeur 자동화 R&D 실패 및 시행착오 통합 문서 신설 |
| 2026-05-29 | 김재우 / Codex | 부족한 PoseDatabase로 UE 워크 턴 AnimSequence 자동생산을 시도한 실패 기록 추가 |

## 목적

이 문서는 Cascadeur 자동화 R&D 중 실패했거나, 다시 사용하면 위험한 접근을 기록한다.
목표는 실패를 숨기지 않고 재현 조건과 원인을 남겨 같은 시행착오를 반복하지 않는 것이다.

검증된 제작 규칙은 `cascadeur-rnd-success-notes.md`, 앞으로의 실험 계획은 `../cascadeur-rnd/cascadeur-rnd-plan.md`에 기록한다.

## 기록 원칙

- 실패한 파일명, 스크립트, 증상을 같이 적는다.
- 당시 가설과 최종 원인을 분리해서 적는다.
- 재시도 금지인지, 조건부 재검토인지 명시한다.
- 성공 방식이 확인되었으면 `Success Notes`의 관련 항목을 연결한다.

## 2026-05-12 PoseDatabase S-curve에서 `editable_animation.run(scene)` 사용

### 증상

`Ho_PoseDb_SCurve_Forward_200f.casc`에서 `0, 25, 50, 100` 등 주요 포즈 프레임 주변에서 메시가 리그와 어긋나 보였다.
타임라인도 수동 인비트윈처럼 보라색 section만 깔끔하게 유지되지 않고, 중간 구간에 분홍색 조각들이 대량으로 생겼다.

문제 파일 section 덤프:

```text
count_distribution=9:5,51:13
```

13개 레이어가 `0,25,50,75,100,125,150,175,200`만 가진 것이 아니라 다음처럼 중간 section을 대량 보유했다.

```text
0,3,7,14,19,21,23,25,27,30,33,40,44,48,50,...
```

### 실패한 접근

처음에는 포즈 적용 범위가 너무 넓어 메시/헬퍼 Transform까지 키가 들어간다고 가정했다.
하지만 단계별 테스트 결과, 포즈 전용 파일은 문제가 없었다.

검증 결과:

- 포즈 삽입만 수행한 파일은 정상
- 수동 인비트윈 적용도 정상
- 자동으로 `ml.editable_animation.run(scene)`을 호출했을 때만 section이 폭증
- 200프레임 전체 실행뿐 아니라 25프레임 구간별 실행도 section 폭증을 막지 못함

### 원인

`ml.editable_animation.run(scene)`은 수동으로 보라색 section interpolation만 설정하는 것과 다르다.
이 호출은 Cascadeur가 중간 실제 section/key를 새로 생성하는 "Adjust keys and interpolation" 계열 동작에 가깝고, PoseDatabase 기반 sparse key 파일에서는 타임라인을 과도하게 분할했다.

### 결론

PoseDatabase 기반 sparse key 파일에는 `ml.editable_animation.run(scene)`을 사용하지 않는다.
포즈 section 수를 유지해야 하는 파일에서는 section의 `interval.interpolation`만 `Interpolation.AI`로 변경한다.

성공 방식은 `cascadeur-rnd-success-notes.md`의 `2026-05-12 PoseDatabase S-curve section 유지형 AI interpolation` 항목을 따른다.

### 2026-06-12 원인 정정

별도 트랙(Cascadeur AutoPhysics/AI 생성 dev-plan) 실측으로 이 호출의 정체가 확정되어 원인 서술을 정정한다. 위의 원래 기록은 역사 보존을 위해 수정하지 않는다.

- `ml.editable_animation`은 AI 보간/인비트위닝 기능이 아니라, dense 베이크 애니메이션을 편집 가능한 sparse 키로 역변환하는 "Editable animation"(unbaking) 커맨드다.
- 당시 관찰한 section 폭증은 평가된 애니메이션에서 키/섹션 구조를 새로 까는 이 도구의 본래 동작이다. "Adjust keys and interpolation 계열 동작에 가깝다"는 당시 추정은 이 정체로 대체한다.
- 사용 금지 결론과 대안(`interval.interpolation`만 `Interpolation.AI`로 변경)은 그대로 유지한다. 대안이 정답 경로임이 재확인되었다 (`Interpolation.AI` enum 실존 + BEZIER와 수치 프로파일 상이 — 별도 트랙 실측).
- 주의: 이 항목을 "AI 보간 계열은 위험하다"로 일반화해 읽으면 안 된다. 위험한 것은 용도를 오인한 도구 호출이다. 별도 트랙도 이 함수를 AI 보간으로 오인해 호출하고 무동작(no-op) 로그를 성공으로 믿어 한 라운드를 소모했다.

관련: [cascadeur-rnd-template-assembly-plan.md](../cascadeur-rnd/cascadeur-rnd-template-assembly-plan.md) §3.7.
단, 해당 template assembly 문서는 2026-06-19 기준 보류 문서이며 현재 활성 제작 트랙은 `cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md`이다.

## 2026-05-29 부족한 PoseDatabase로 UE 워크 턴 자동생산

### 테스트 입력

UE AnimSequence:

```text
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Walk/MH_M_Neutral_Walk_Turn_L_135_Lfoot.MH_M_Neutral_Walk_Turn_L_135_Lfoot
```

테스트 산출물:

```text
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_Auto.casc
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_SparseKeys.casc
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_KeyframesOnly.casc
MH_M_Neutral_Walk_Turn_L_135_Lfoot_PosePlan_KeyframesOnly_FacingFixed.casc
```

위 산출물은 결과 폴더를 `Cascadeur_Auto_Result`로 고정하기 전에 만든 테스트 파일이다.

### 증상

`PosePlan_KeyframesOnly_FacingFixed.casc`를 Cascadeur에서 확인했을 때 정상적인 걷기 애니메이션으로 보이지 않았다.
프레임 0~21 구간을 수동 스크린샷으로 확인한 결과, 캐릭터가 보행 사이클을 자연스럽게 밟기보다는 제한된 포즈 조각을 이동 경로 위에 얹은 형태에 가까웠다.

관찰된 문제:

- 발 접지와 무게중심 이동이 걷기 흐름으로 이어지지 않았다.
- 다리 교차와 골반 이동이 자연스러운 보행 리듬을 만들지 못했다.
- 포즈 사이의 AI inbetweening이 정상 보행을 복원하지 못했다.
- 초기 버전은 모든 프레임에 키가 찍혔고, 이후 sparse key로 수정했지만 결과 품질 문제는 해결되지 않았다.
- 초기 facing 방향은 UE 진행 방향과 반대로 보였고, yaw 보정 후에도 보행 품질 문제는 남았다.

### 당시 가설

처음에는 다음 문제가 주원인일 수 있다고 보았다.

- base `.casc` 파일에 남아 있던 기존 dense key 때문에 모든 프레임에 키가 깔리는 문제
- Cascadeur AI inbetweening section 적용 범위가 일부 구간에만 들어가는 문제
- UE와 Cascadeur의 facing yaw 기준 차이

위 문제들은 각각 수정했다.

- base 파일에서 plan frame 외 키를 제거했다.
- 비어 있는 section 전체에 AI interpolation을 적용하도록 수정했다.
- facing yaw offset을 적용해 진행 방향 반대 문제를 보정했다.

하지만 이 수정 후에도 결과는 정상적인 걷기 품질에 도달하지 못했다.

### 원인

이번 실패의 핵심 원인은 "PoseDatabase 포즈를 그대로 박는 방식" 자체가 아니다.
오히려 다음 제작에서도 PoseDatabase 포즈는 그대로 핵심 프레임에 배치하는 방향을 유지한다.

실제 원인은 테스트에 사용한 PoseDatabase 후보가 UE 워크 턴 AnimSequence의 프레임 조건을 설명하기에 부족했다는 점이다.
특히 left/right contact, toe off, passing, weight shift, turn start, turn apex, turn end를 이동 방향별로 충분히 갖고 있지 않아, AI가 현재 프레임에 맞는 포즈를 고를 수 없었다.

Cascadeur AI inbetweening은 앞뒤 핵심 포즈 사이를 보간하는 역할이다.
부족하거나 잘못 배치된 핵심 포즈를 정상적인 걷기 애니메이션으로 새로 만들어 주는 단계가 아니다.

### 결론

이 테스트 산출물은 공식 제작 결과물로 사용하지 않는다.
루트 경로에 생성된 테스트 `.casc` 파일은 삭제해도 된다.

다음 재시도 조건:

- 대상 모션 계열을 설명할 만큼 PoseDatabase 후보를 먼저 충분히 확보한다.
- PoseData마다 `pose_role`, `support_foot`, `direction_mode`, `move_direction`, `facing_direction`, `motion_type` 태그를 갖게 한다.
- UE AnimSequence에서 추출한 trajectory metadata와 PoseData 태그를 비교해 프레임 조건에 맞는 포즈만 배치한다.
- 후보가 부족한 프레임은 강제로 가장 가까운 포즈를 넣지 말고, "데이터 부족 구간"으로 기록한다.

이 실패는 `../cascadeur-rnd/cascadeur-rnd-plan.md`의 `2026-05-29 검증 반영` 항목과 연결된다.

## Dense trajectory 주입

### 증상

UE AnimSequence에서 추출한 trajectory를 `Center of mass` 또는 pelvis에 모든 프레임 단위로 주입하면 경로는 맞아도 포즈가 따라오지 않았다.
다리가 고정되거나 고무처럼 늘어지는 결과가 나왔다.

### 원인

trajectory는 이동 경로만 설명한다.
발 접지, 골반 방향, 상체 보상, 무게중심 이동 같은 전신 포즈 정보를 제공하지 않는다.

### 결론

모든 프레임에 dense key를 찍어 움직임을 강제하는 방식은 공식 제작 경로에서 제외한다.
trajectory는 분석/검증 데이터로 사용하고, 실제 제작에는 의미 있는 sparse pose key를 제공한다.

## Pelvis 또는 root 직접 trajectory 수정

### 증상

`pelvis`나 `root` Transform에 직접 trajectory를 주입해도 Cascadeur 뷰포트의 실제 포즈 구동과 일치하지 않았다.
UE 임포트 결과에서는 팔다리 local position이 오염되거나 root motion과 pelvis 관계가 깨질 수 있었다.

### 원인

Cascadeur에서 스크립트로 수정한 Transform 데이터가 실제 뷰포트 포즈를 구동하는 최종 컨트롤이 아닐 수 있다.
리그, 오토포징, 제약 업데이트가 얽혀 있기 때문에 root/pelvis 직접 수정은 안정적이지 않다.

### 결론

제작 의도 입력은 `Center of mass`를 우선 기준으로 한다.
root motion bake는 보간 결과가 정상임을 확인한 뒤 마지막 단계에서 수행한다.

## 키를 너무 많이 추가한 곡선 제작

### 증상

곡선 경로를 스크립트가 직접 촘촘히 샘플링해 많은 `Center of mass` 키를 만들면 움직임이 딱딱해지고 중간에 흔들렸다.

### 원인

Inbetweening이 포즈 사이를 보간하기 전에 스크립트 키가 이미 움직임을 과도하게 결정했다.

### 결론

곡선 이동은 시작, 중간, 끝처럼 의미 있는 제어 프레임만 사용한다.
프레임별 경로를 직접 굽는 방식은 사용하지 않는다.

## Cascadeur 단계에서 MetaHuman head/neck 회전 고정

### 증상

Back 방향 locomotion의 head 회전 튐을 Cascadeur root motion bake 단계에서 `neck_01`, `neck_02`, `head` 회전 고정으로 해결하려 했다.
이 방식은 `rig_not_a_dag` 오류 가능성과 root track 손상 문제를 만들었다.

### 원인

Cascadeur 리그 업데이트와 root motion bake 과정에 head/neck 로컬 회전 강제 고정이 끼어들면서 전체 평가 체인이 불안정해졌다.

### 결론

Cascadeur 단계에서 head/neck 회전 고정을 시도하지 않는다.
해당 문제는 UE AnimSequence 후처리에서 해결한다.

성공 방식은 `cascadeur-rnd-success-notes.md`의 `2026-05-07 MetaHuman head/neck 안정화` 항목을 따른다.

## 2026-06-01 Combat_Walk_F 전체 구간 방향 변환 시도

### 증상

`Combat_Walk_F.casc`의 0~160프레임 전체 보행을 L/R/B 방향으로 변환하려고 하면 짧은 구간에서는 정상처럼 보이지만, 20프레임 이후 긴 구간에서 점프, 팔/발 꼬임, 상체 뒤틀림이 반복적으로 발생했다.

특히 0~20프레임에서는 20프레임 COM 변경과 15프레임 `Hand_R` 보정만으로 자연스러운 회전 진입이 가능했지만, 40프레임 이후까지 같은 원리를 확장하면 중간 AI/Bezier 구간이 예측하기 어려운 포즈를 만들었다.

### 실패한 접근

- 모든 authored key frame마다 COM을 L 방향으로 변경하는 방식
- 20, 40, 60... 전체 키프레임의 COM을 한 번에 방향별로 변경하는 방식
- 0~40 또는 0~160 구간의 AI 인비트위닝을 다시 실행하는 방식
- 원본의 `CLAMPED_BEZIER` / `AI` 섹션 타입을 보존한 뒤 긴 구간 전체를 다시 생성하는 방식
- 중간 손 파셜 키를 F 원본 기준으로 회전해서 다시 넣는 방식

### 원인 판단

Cascadeur에서는 짧은 방향 전환 구간은 `Center of mass` 목표 변경만으로 solver가 자연스럽게 따라오지만, 긴 보행 구간 전체를 다른 방향으로 재해석하면 AI/Bezier 보간이 원본의 발 접지, 무게중심 이동, 팔 흔들림 의도를 유지하지 못한다.

특히 원본 `Combat_Walk_F.casc`는 4걸음 전진을 세밀하게 만든 장거리 보행 소스라서, 이를 통째로 좌/우/후방 보행으로 변환하는 방식은 현재 자동화 기준으로 안정적이지 않다.

### 금지 또는 보류할 접근

- `Combat_Walk_F` 전체 0~160프레임을 L/R/B 풀버전으로 자동 변환하는 시도
- 긴 구간을 `ml.editable_animation.run(scene)`으로 반복 재생성하는 시도
- 원본 손 파셜 키를 단순 회전값으로 긴 구간에 다시 박는 시도

### 대체 결론

긴 방향별 걷기 전체 애니메이션을 만들지 않는다.
대신 `Combat_Walk_F`는 장거리 전진 보행 원본으로 유지하고, L/R/B 및 이후 대각선 방향은 0~20프레임 방향 전환 스타트 클립만 별도로 만든다.

성공한 짧은 구간 생성 규칙은 `cascadeur-rnd-success-notes.md`의 `2026-06-01 Combat_Walk_F 기반 0~20 방향 전환 스타트 클립` 항목에 기록한다.

## 2026-06-02 0~20 방향 전환 클립 Hand_R 보정 실패 조건

### 증상

`Combat_Walk_F.casc`에서 0~20프레임만 잘라 L/R/B 방향 전환 클립을 만들 때도, 절차를 잘못 적용하면 15프레임 부근에서 오른팔과 무기가 몸 회전을 따라오지 못한다.

특히 `Combat_Walk_B`는 180도 회전이라 팔과 무기 체인의 꼬임이 크게 드러났고, 자동 보정만으로 최종 품질을 보장하기 어렵다고 판단했다.

### 실패한 접근

- `Center of mass` 20프레임만 목표 방향으로 바꾸고 15프레임 `Hand_R` 파셜 키를 그대로 두는 방식
- 15프레임 `Hand_R`를 목표 방향으로 먼저 회전하지 않고, 14/16프레임 평균값으로 바로 스무딩하는 방식
- 스무딩을 100% 평균값으로 꽂아 15프레임 authored key의 의도를 지우는 방식
- COM 수정, `Hand_R` 회전, 스무딩, 저장/재로드를 한 Cascadeur 실행 안에서 모두 처리하는 방식
- B 방향처럼 180도 회전이 필요한 클립을 전진 원본의 COM/Hand_R 보정만으로 완성 품질까지 끌어올리려는 방식

### 원인 판단

`Hand_R` 파셜 키는 원본 F 방향 기준으로 authored 되어 있다.
따라서 COM만 목표 방향으로 바꾸면 몸통은 돌아가지만, 15프레임의 오른손과 무기 축은 정면 걷기 기준을 계속 끌고 간다.

또한 스무딩은 방향 보정의 대체가 아니다.
먼저 `Hand_R`를 목표 방향으로 회전 배치한 뒤, 그 값이 14/16프레임 사이에서 너무 튀지 않도록 줄이는 후처리로만 사용해야 한다.

### 대체 결론

0~20프레임 짧은 L/R/B 실험은 R&D 검증용으로는 의미가 있지만, B 방향을 포함한 실제 품질 클립은 애니메이터가 만든 한걸음 회전 모션을 기준으로 받는 쪽이 맞다.

자동화는 다음 범위까지만 성공 기록으로 유지한다.

- COM 20프레임 목표 방향 수정
- 특정 authored partial key 1개를 목표 방향으로 회전 배치
- 저장/재로드 이후 14/16프레임 기준 80% 스무딩

정확한 성공 절차는 `cascadeur-rnd-success-notes.md`의 `2026-06-02 보강: 특정 파셜 키 1개 보정 후 스무딩` 항목을 따른다.
## 2026-06-02 PoseDatabase 기반 Reface 생성 실패 조건

### 증상

`MH_M_Neutral_Walk_Reface_Start_F_L_090` 트랜지션 데이터를 기준으로 PoseDatabase 포즈를 배치해
`Reface_FL90.casc` 계열 결과물을 만들었으나, 60프레임 포즈와 COM이 반복적으로 서로 영향을 주며 깨졌다.

대표 증상:

- 20프레임까지는 L 방향 전환이 자연스럽게 보이지만 30프레임 이후 COM/facing이 원래 방향처럼 보이는 현상
- 60프레임에 `forward_walk_loop_left_contact_f030` 포즈가 들어가야 하지만 다리/골반 포즈가 원본 f030과 다르게 보이는 현상
- COM을 마지막에 다시 적용하면 포즈가 다시 흔들리는 현상
- 포즈를 마지막에 다시 적용하면 COM이 흔들리는 현상

### 실패한 접근

1. 모든 motion-analysis sample frame에 COM 키를 마지막 패스로 적용
   - 결과: COM/펠비스 계열에 매 프레임 키가 생기며 AI/Bezier 구간이 잠겼다.
   - 실패 파일: `.\Cascadeur_Auto_Result\Reface_FL90.casc` 초기 COM 전체 프레임 패스 버전

2. 포즈 적용 후 같은 프레임 COM만 재보정
   - 결과: COM 값은 원하는 트랜지션 값으로 들어갔지만, Cascadeur 평가 과정에서 60프레임 포즈가 다시 바뀌었다.
   - 실패 파일: `.\Cascadeur_Auto_Result\Reface_FL90_60PoseComFix.casc`

3. 넓은 pure skeleton pose 적용 범위 반복 사용
   - 기존 단일 프레임 성공 테스트에서는 388 objects / 1095 raw ids 적용이 시각적으로 거의 맞아 보였다.
   - 그러나 전체 애니메이션 흐름에서는 `Box`, `half`, `bulge`, `side`, `pip`, `dip`, `palm`, `slide` 같은 보정/헬퍼 계열까지 섞이며 solver 평가가 다시 흔들릴 수 있다고 판단했다.

4. COM을 placement frame 18개에만 재적용
   - 모든 프레임 COM 키 도배보다는 낫지만, 60프레임 포즈가 여전히 기대 포즈와 다르게 보였다.
   - 실패 파일: `.\Cascadeur_Auto_Result\Reface_FL90.casc`

### 현재 원인 판단

문제는 포즈 선택만의 문제가 아니다.

같은 프레임에서 다음 둘이 서로 재평가를 유발한다.

```text
PoseDatabase skeleton local transform
Center of mass trajectory key
```

또한 "포즈"라고 부르는 데이터의 적용 범위가 너무 넓으면, 실제 deformation bone뿐 아니라 Cascadeur 보정/헬퍼 transform까지 함께 들어가 전체 평가 결과가 흔들릴 수 있다.

### 다음 세션에서 피해야 할 것

- COM을 전체 샘플 프레임에 직접 키로 박지 않는다.
- 포즈 적용 직후 COM 재보정을 같은 프레임에 단순 반복하는 방식만으로 해결됐다고 판단하지 않는다.
- `388 objects / 1095 raw ids` 방식의 넓은 pose 복사를 전체 애니메이션 생성 기본값으로 쓰지 않는다.
- 포즈와 COM 중 하나를 무조건 마지막에 덮어쓰는 방식으로 최종본을 만들지 않는다.

### 다음 세션에서 이어갈 방향

strict bone pose 적용 범위인 `75 objects / 150 raw ids`를 기준으로,
60프레임에서 포즈와 COM이 서로 흔들리는 평가 순서를 다시 검증한다.

관련 테스트:

```text
.\Cascadeur_Auto_Result\Reface_FL90_60Strict.casc
NaviLog/patch_reface_fl90_frame60_strict_bone_pose.txt
```

## 2026-06-08 Codex 버전 패치 사고방식 실패

### 분류

이 항목은 Cascadeur R&D 가설 자체의 실패가 아니다.
`PoseDatabase`, `transition trajectory`, `source frame delta`, `AI / Bezier inbetweening` 중 어느 하나가 단독으로 실패한 사례로 분류하지 않는다.

이번 실패의 본질은 Codex가 자동 생성 파이프라인을 매번 처음부터 다시 판단하지 않고, 직전 버전 산출물에 단일 수정만 덧붙이는 방식으로 사고한 것이다.

### 증상

`Reface FL90 L` 전환 생성 실험에서 `v32`, `v33`, `v34`를 순차적으로 만들었다.

각 버전에서 관찰된 문제는 다음과 같다.

```text
v32: 포즈 순서 실험은 했지만 targetRootYaw가 누락되어 거의 모든 프레임의 COM 회전이 대각선으로 틀어짐
v33: v32에 targetRootYaw만 복구했지만, contact/contact_settle 포즈가 5프레임 간격으로 늘어나 발 미끄러짐 발생
v34: source frame delta를 반영했지만, micro timing 포즈를 전체 타임라인에 과하게 고정하여 컨베이어 벨트 위 마네킹처럼 발이 움직이지 않음
```

사용자 피드백의 핵심은 다음과 같았다.

```text
33에서 발견한 문제를 고칠 때, 33에 단일 패치만 얹어서 34를 만들면 안 된다.
전체 결정 순서를 처음부터 다시 수행하고, 그 안에 새 개선점을 흡수해야 한다.
이전 버전 하나만 수정하는 방식은 하나를 고치면 다른 전제가 빠지는 충돌을 만든다.
```

### 실패한 접근

아래 접근은 금지한다.

- 직전 버전의 `.casc` 또는 생성 스크립트를 기준으로 한 문제만 수정해서 다음 버전을 만드는 방식
- `v32 -> v33 -> v34`처럼 버전 번호를 사고의 기준으로 삼고, 전체 생성 파이프라인을 다시 평가하지 않는 방식
- `targetRootYaw`, `sourceFrameDelta`, `microTiming`, `AI inbetweening` 같은 개선점을 독립 패치처럼 취급하는 방식
- 이전 버전에서 우연히 좋았던 key 목록이나 pose 목록을 새 규칙처럼 복사하는 방식
- 한 이슈를 고친 뒤, 메인 걷기 리듬 / COM 회전 / 보간 / sanity check 전체를 다시 검증하지 않는 방식

### 원인

Codex가 자동화 파이프라인을 만드는 작업을 "이전 산출물에 대한 패치 누적"으로 오해했다.

하지만 이 작업의 올바른 단위는 산출물 버전이 아니라 전체 생성 알고리즘이다.
새 개선점이 나오면 기존 결과물에 덧붙이는 것이 아니라, 아래 전체 결정 순서 안의 어느 단계에 반영되는지 먼저 정해야 한다.

```text
1. UE transition trajectory에서 큰 동작 의도 판단
2. redirect / bridge / steady walk 구간 결정
3. 메인 걷기 리듬 결정
4. PoseDatabase 색인으로 후보 검색
5. source frame delta와 similarity를 보조 조건으로 반영
6. micro timing 포즈 추가 여부 결정
7. COM position / COM rotation 정책 적용
8. AI / Bezier inbetweening 적용
9. 전체 sanity check
```

### 결론

다음 Cascadeur 자동 생성 실험부터는 새 버전을 만들 때 직전 버전의 단일 수정판으로 접근하지 않는다.

반드시 전체 생성 파이프라인을 처음부터 다시 수행하고, 새 개선점은 해당 단계의 규칙으로 흡수한다.
최종 플랜에는 최소한 아래 검증 결과를 포함한다.

- 메인 phase 흐름
- micro timing key 개수와 배치 이유
- source frame delta 보존 여부
- targetRootYaw 존재 여부
- adjacent duplicate poseId 여부
- 5프레임 이상 이동하는데 같은 phase만 반복되는 구간 여부
- COM만 이동하고 하체 phase가 멈춘 구간 여부

이 항목은 기술 가설의 폐기가 아니라, Codex 작업 방식에 대한 재발 방지 규칙이다.

## 2026-06-10 redirect endpoint pose 누락과 전환부 추론 실패

### 증상

`Reface FL90 L` 전환 생성 실험에서 LL 회전 구간 자체는 16프레임 근처까지 자연스럽게 보였지만, 회전이 끝나고 정면 걷기로 넘어가는 구간에서 반복적으로 어색한 포즈가 선택되었다.

사용자 확인 결과, LL 원본의 마지막 17프레임은 오른발이 바닥에 있고 왼발로 걸어가려는 접속 자세였다. 하지만 PoseDatabase에는 해당 마지막 프레임이 endpoint pose로 안정적으로 추출되어 있지 않았고, Codex는 마지막 상태를 직접 비교하지 않은 채 16프레임 redirect pose와 forward walk pose를 수동 bridge로 연결했다.

### 실패한 접근

- 원본의 마지막 프레임을 추출하지 않은 상태에서 redirect 마지막 자세를 파일명과 인접 포즈로 추론한 방식
- `16 -> 20 -> 24 -> 28`처럼 전환부를 수동으로 쪼개면서, 실제 LL 마지막 프레임의 지지발/스윙발과 forward walk 첫 포즈의 지지발/스윙발을 비교하지 않은 방식
- 직전 버전 스크립트를 재사용하면서 출력명과 일부 pose list만 바꾸고, PoseDatabase endpoint 누락 여부를 새로 검증하지 않은 방식

### 원인

포즈 추출 단계에서 시작/끝 프레임을 필수 데이터로 취급하지 않았다.

일반적인 보행 이벤트 후보만 뽑으면 contact, passing, weight shift 같은 중간 포즈는 확보되지만, redirect / turn / start / stop 계열에서 다음 구간과 연결되는 마지막 상태가 빠질 수 있다. 이 상태에서 생성기가 전환부를 만들면, 실제 접속 자세가 아니라 "그럴듯한 다음 걷기 포즈"를 고르게 된다.

또한 Codex가 새 버전을 만들 때 전체 생성 파이프라인을 다시 세우기보다 기존 생성 스크립트를 계속 재사용하고 일부 목록만 바꾸는 방식으로 접근한 것이 문제를 키웠다. 이 방식은 새로 발견한 규칙이 추출, 색인, 선택, sanity check 전체에 들어갔는지 보장하지 못한다.

### 결론

PoseDatabase 추출 규칙에 아래 항목을 추가한다.

- 원본 시작 프레임은 무조건 추출한다.
- 원본 마지막 프레임은 무조건 추출한다.
- 이 두 포즈는 `endpoint` 성격의 포즈로 색인에 남긴다.
- redirect / turn / start / stop에서 다음 구간으로 넘어갈 때는 이전 구간 마지막 endpoint pose와 다음 구간 첫 후보 pose의 지지발, 스윙발, COM 회전, 무기 방향을 비교한다.
- endpoint pose가 없으면 파일명이나 중간 포즈로 추론하지 않고 `endpoint pose missing`으로 기록한 뒤 PoseDatabase를 다시 추출한다.

이 항목은 Cascadeur 자동 생성 방식 자체의 실패가 아니라, PoseDatabase 추출 기준과 Codex 스크립트 재사용 방식의 실패다.

## 2026-06-18 MotionPattern AI 생성 중 재등장한 COM / facing / pose 배치 실패

### 분류

이 항목은 `UE/GASP trajectory + PoseDatabase guide pose + Cascadeur AI Inbetweening / AutoPhysics` 방식 자체의 실패가 아니다.

실패의 본질은 이미 검증했던 규칙을 새 생성기에 다시 이식하지 못하고, 일부 결과물 또는 이전 스크립트의 성공 조건을 현재 입력 데이터에 맞게 처음부터 재판단하지 않은 것이다.

### 증상

오늘 정면 걷기와 L/R/LB/RB 계열을 만들면서 아래 문제가 반복됐다.

```text
- COM position trajectory가 들어가지 않아 캐릭터가 제자리에서 애니메이션만 재생됨
- pelvis / root / thigh 계열에 trajectory 책임이 섞여 전신이 고정되거나 몸이 기울어짐
- COM position은 목표 방향으로 이동하지만 COM rotation / facing이 반대로 들어가 백스텝처럼 보임
- 정면 걷기에서 이동 방향은 +Z로 맞지만 캐릭터가 뒤를 보고 걸음
- 24프레임 passing / contact pose에서 몸이 휘거나 루프 위상이 어긋남
- 거의 같은 left contact pose가 두 개 남아 루프 포즈 선택을 혼동함
- R 결과물의 포즈 순서를 L trajectory에 얹는 식의 수정 접근으로 0~17프레임 redirect가 잘못됨
```

대표 사례:

```text
ForwardWalk_GaspLoop_ContactOnly_v2_FrontFacing_PostAutoPhysics.casc
```

이 파일은 COM position global delta가 frame 0~60에서 +Z 428.530cm로 정상 적용됐지만, COM rotation / facing이 뒤를 보며 백스텝처럼 보였다. 즉 "COM 이동이 맞다"와 "몸이 이동 방향을 보고 걷는다"는 별도 검증 항목이다.

수정 확인 사례:

```text
ForwardWalk_GaspLoop_ContactOnly_v4_ComFacingFlip.casc
```

같은 pose 배치와 같은 COM position trajectory를 유지하고, COM rotation policy의 `targetRootYaw` 부호만 `-90`에서 `+90`으로 바꿔 정면 걷기로 확인됐다.

### 실패한 접근

아래 접근은 금지한다.

- 직전 결과물의 일부 값만 수정해서 다음 방향 결과물을 만드는 방식
- R 포즈 순서를 L trajectory에 그대로 태우는 방식
- source frame 번호 또는 pose 파일명의 frame 번호를 배치 간격의 근거로 사용하는 방식
- `Left=+90`, `Right=-90` 같은 성공 사례의 yaw 표를 source pose reference 검증 없이 그대로 적용하는 방식
- COM position 로그만 보고 facing 검증을 생략하는 방식
- pelvis key를 trajectory 운반자로 쓰는 방식
- "COM만 건드린다"는 의도를 실제 global COM node 검증 없이 성공으로 보는 방식

### 원인

1. COM position과 COM rotation/facing을 같은 문제로 취급했다.
2. Cascadeur 안에서 local/global data node 선택이 틀리면 로그상 target 값은 있어도 시각 결과는 제자리 또는 반대 facing으로 남을 수 있다.
3. direction-specific 결과물에서 harvest한 pose는 reference COM rotation 자체가 이미 방향성을 갖고 있다.
4. 따라서 `targetRootYaw` 부호는 절대 규칙이 아니라 source pose / reference COM rotation에 종속된다.
5. AI Inbetweening / AutoPhysics는 잘못 배치된 guide pose나 잘못된 COM/facing 정책을 의미적으로 고쳐주지 않는다.

### 다음 생성 필수 검증

새 CASC를 만들 때는 최소한 아래를 모두 확인한다.

- pose plan의 pose id가 현재 trajectory 방향에 맞는가
- source frame 번호를 배치 간격으로 사용하지 않았는가
- adjacent duplicate pose id 또는 거의 같은 contact pose가 루프에 중복 배치되지 않았는가
- COM position global delta가 목표 방향/거리와 일치하는가
- COM rotation/facing이 이동 방향을 보고 있는가
- pelvis에 trajectory 책임이 넘어가지 않았는가
- final output `.casc` 안의 실제 global COM / pelvis 값이 로그와 일치하는가
- 24프레임 등 passing 구간에서 몸이 휘거나 다리가 교차하지 않는가

### 결론

오늘 확인한 중요한 교훈은 trajectory 공부가 실제 생성 품질을 올린다는 점이다. 다만 trajectory는 "어디로 얼마나 가고 어느 방향을 향해야 하는지"를 알려주는 의도 데이터이지, 포즈 정답이 아니다.

앞으로는 UE/GASP trajectory 분석을 먼저 하고, 그 결과로 COM position / facing / segment contract를 정한 뒤, PoseDatabase 포즈는 해당 방향과 phase에 맞게 다시 고른다. 기존 결과물을 고쳐 쓰는 방식이 아니라 현재 입력 데이터 기준으로 생성 판단을 처음부터 다시 수행해야 한다.

## 2026-06-25 Loop_F 상체·검집 가이드값 강제·스무딩 (Loop_F_even 이후 "상체 맞추기" 전체)

### 분류

`Loop_F_even`(2026-06-24, STRIDE 1.0 baseline — 잘 걷지만 상체 끄덕 있음) 이후 끄덕을 없애려 시도한 **"상체 맞추기" 전체를 실패로 기록**한다. 특정 스크립트 버그가 아니라 **접근 자체의 한계**다. `Loop_F_even`은 마지막 클린 baseline으로 유지한다.

### 증상

최종본 `Loop_F_Asheathfix.casc`를 GUI에서 확인: 검집이 **몸의 리듬을 안 따르고 오히려 반대로/혼자 움직인다.** 걷다가 허리가 위로 올라가면 검집도 허리에 매달려 같이 올라가야 하는데 그렇게 안 하고 따로 논다.

수치상으로는 "부드러워" 보였다 — 검집 메시 `max_kink` 12.74/20.37 → 0.20/0.29 (60~70배). **즉 kink(흔들림 지표)는 죽였지만 그게 곧 리듬 제거였다. 부드러움 ≠ 정답.**

### 실패한 접근 (변종 전부, `Local/Scripts/make_loop_e2e_sparse.py`의 `APPLY_A`/`A_SMOOTH`/`UPPER_AI` env)

- `Loop_F_Aupper` — (A)안: pelvis+척추 체인(spine_01~head) global 회전을 가이드 프레임에서 nlerp 보간한 값으로 dense 구간 매 프레임 강제 + COM 전진. 척추는 월드로 hold.
- `Loop_F_Asmooth` — 위 + 쿼터니언 이동평균 스무딩 패스.
- `Loop_F_Asheath` — 위 + 검집 타겟 global_pos를 pelvis+base offset으로 강제 → **무시됨**(global = parent×local derived, 출력값이라 직접 set 안 먹음).
- `Loop_F_Acom` — 위 + `Center of mass`를 강제 리스트에 추가 → **무시됨**(pelvis/COM 회전은 autoposing이 balance에서 re-derive해 로드 시 덮어씀). 팔 스윙만 더 커짐.
- `Loop_F_Asheathfix` — post-process(`sheathfix_postprocess.py`)로 검집 루트(`scabbard_target02`, `Scabbard_Target01`)의 **local 변환을 보정**해 *부드러운(가이드 보간) pelvis*를 따르게. 자식(`katana_target02`←`scabbard_target02` 계층)은 원래 local 유지해 루트를 rigid하게 따르게 둠. kink는 죽었으나 리듬도 죽음.

### 원인 (근본)

1. 목표는 "상체가 **하체 리듬은 따르되** 불필요한 흔들림만 제거"였다. 그런데 자연스러운 리듬(걸을 때 허리가 위아래로 bob + 회전)과 불필요한 흔들림(autoposing over-pitch 끄덕)이 **같은 pelvis 회전 신호에 엉켜있다.**
2. 상체/검집을 가이드 보간값으로 강제·스무딩하면 over-pitch만 깎는 게 아니라 **리듬도 같이 깎인다. 둘은 분리 불가** — 스무딩/강제는 둘 다 죽인다.
3. 검집이 이걸 정직하게 드러냈다: 검집은 pelvis에 rigid하게 매달려 pelvis의 실제 움직임을 그대로 보여준다. 검집을 "부드러운 pelvis"에 맞추면, 검집은 실제 pelvis(리듬+over-pitch 둘 다 있는)에서 **떨어져 나가** 혼자 논다. 척추를 월드로 hold한 것도 동류(척추가 실제 pelvis 위에서 떠 있음, 검집만큼 눈에 안 띌 뿐).
4. pelvis/COM 회전은 autoposing 구동(inactive point)이라 강제 키를 로드 시 덮어쓴다 → "pelvis를 직접 잡기"는 애초에 불가(2026-06-02 root/pelvis 직접 수정 실패와 동류). 그 우회로 상체/검집을 잡으려 한 게 이 접근 전체다.

### 결론 (재시도 금지 / 조건부 재검토)

- **상체·검집을 가이드 보간값으로 강제하거나 스무딩해서 끄덕을 없애는 접근은 폐기한다.** 리듬을 죽인다.
- 검집/액세서리는 pelvis에 rigid하게(베이스 그대로) 둔다. 검집만 따로 부드럽게 만들면 몸에서 분리된다.
- over-pitch는 **소스(autoposing의 pelvis 추론)에서 진폭을 줄이고 리듬은 보존**하는 방향이어야 한다(상체 덮어쓰기가 아니다). 조건부 미검증 후보: (a) autoposing의 pelvis pitch 영향/진폭 자체를 줄이는 리그·세팅, (b) AI 보간된 pelvis를 autoposing이 re-resolve하지 못하게(pelvis를 active로 두는 등), (c) GASP 원본 pelvis 회전을 AI 다리와 안 싸우게 부분 블렌드. 단 2026-06-24 측정상 끄덕은 데이터(autoposing baseline)에 있고 UE에서도 동일 재현되므로, UE 후처리 스무딩도 같은 "리듬 제거" 위험을 안는다.

관련: history 2026-06-24 / 2026-06-25.
