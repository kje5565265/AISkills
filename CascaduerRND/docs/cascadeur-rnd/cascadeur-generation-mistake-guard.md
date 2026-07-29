# Cascadeur 생성 실수 방지 가드

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> 작성일: 2026-06-19
>
> 목적: Cascadeur 자동 생성에서 이미 해결했던 COM, pelvis, 좌표계 문제가 다시 발생하지 않도록
> 생성 전/후에 반드시 확인해야 하는 불변 규칙을 기록한다.

이 문서는 일반적인 R&D 계획서가 아니다.

이 문서는 실제 생성 중 반복해서 재발한 실수, 특히 `MH_M_Neutral_Walk_Arc_F_Wide_L_Test_v7_UeWorldXYSparseContract`에서 정리된 성공 조건을 기준으로 한 실수 방지 가드다.

## 1. 성공 기준 사례

2026-06-19 기준 성공 사례:

- 원본 UE AnimSequence: `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Arc_F_Wide_L.uasset`
- 원본 trajectory 분석: `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Arc_F_Wide_L.motion-analysis.json`
- 성공 CASC: `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\MH_M_Neutral_Walk_Arc_F_Wide_L_Test_v7_UeWorldXYSparseContract_PostAutoPhysics.casc`
- UE 테스트 AnimSequence: `C:\UE5\Proto_NAVI\Proto_NAVI\Content\_Test\Cascadeur\Animations\MH_M_Neutral_Walk_Arc_F_Wide_L_Test_v7_UeWorldXYSparseContract.uasset`
- FBX: `C:\UE5\AnimAutomation\Local\FBX_for_Cascader\MH_M_Neutral_Walk_Arc_F_Wide_L_Test_v7_UeWorldXYSparseContract.fbx`
- 생성 스크립트: `C:\UE5\AnimAutomation\Local\Scripts\create_arc_f_wide_l_motion_pattern_test_v7_ue_world_xy_sparse_contract.ps1`
- pose plan: `C:\UE5\AnimAutomation\Local\Plans\MH_M_Neutral_Walk_Arc_F_Wide_L.motion-pattern-test-v7-ue-world-xy-sparse-contract.pose-plan.json`

이 결과물은 현재 보유한 걷기 pose만 사용했기 때문에 발 미끄러짐이나 contact 품질은 완성형이 아니다.
하지만 R&D 기준으로는 성공이다.

성공 이유:

- UE trajectory의 원본 arc 방향을 Cascadeur COM에 제대로 적용했다.
- 현재 PoseDatabase에서 사용할 수 있는 contact pose를 sparse guide pose로 적절히 배치했다.
- COM/pelvis/root를 다시 망가뜨리지 않았다.
- Cascadeur에서 보이는 결과와 UE에서 import된 결과가 같은 방향으로 나왔다.
- UE 최종 root delta가 원본 UE trajectory와 같은 방향으로 나왔다.

확인된 핵심 수치:

- 원본 전체 trajectory 요약: `totalDisplacementCm = [588.639587, -454.283158, 0.0]`
- v7 export 범위 `0~105` 기준 UE 최종 root delta: `x=573.997, y=-406.495, z=0.000`

즉 v7은 원본 전체 112프레임 중 0~105프레임까지만 사용했으므로 수치가 완전히 같을 필요는 없지만, 방향과 평면 좌표계는 원본과 일치해야 한다.

## 2. 절대 불변 규칙

### 2.1 COM이 이동/회전의 주인이다

Cascadeur 생성에서 캐릭터의 진행 방향과 이동 trajectory는 COM이 담당한다.

생성 스크립트에서 pelvis를 이동 방향의 주체처럼 다루면 안 된다.
pose를 배치할 때 skeleton pose가 pelvis를 덮어쓰면 안 된다.

필수 원칙:

- pose 적용은 `pure_skeleton_no_pelvis`를 사용한다.
- 이동 방향은 COM position으로 잡는다.
- facing은 COM rotation으로 잡는다.
- pelvis는 pose의 일부이지만, trajectory 제어의 주체가 아니다.
- guide pose frame의 pelvis key가 보이는 것은 곧바로 실패가 아니다.
- pelvis key를 삭제해서 문제를 고치려고 하면 안 된다.

중요:

Cascadeur 내부에서 `Center of mass`, `pelvis`, `root`는 같은 transform layer나 연결된 구조처럼 보이는 경우가 있다.
그래서 UI상 pelvis key가 보인다고 해서 바로 "pelvis를 잘못 key했다"라고 판단하면 안 된다.
진짜 확인해야 할 것은 전체 프레임에 불필요한 pelvis/root key가 박혔는지, 그리고 COM global position이 실제 trajectory를 따라 움직이는지다.

### 2.2 sparse contract frame만 직접 key한다

AI Inbetweening과 AutoPhysics를 쓰는 현재 방식에서는 모든 프레임에 COM을 key하면 안 된다.

직접 key해야 하는 것은 guide pose contract frame뿐이다.

v7 기준 contract frame:

```text
0,15,30,45,60,75,90,105
```

필수 원칙:

- `NAVI_CASCADEUR_TARGET_FRAMES`는 sparse contract frame만 포함한다.
- UE trajectory의 모든 sample frame을 COM key로 넣지 않는다.
- 중간 구간은 AI Inbetweening과 AutoPhysics가 해결하게 둔다.
- source frame 번호나 pose 파일명 suffix는 timing rule이 아니라 provenance다.

실패 패턴:

- 0~105 모든 프레임에 COM/pelvis/root key가 생긴다.
- AutoPhysics가 보간할 여지가 사라진다.
- 캐릭터가 뻣뻣하게 흔들리거나, 몸통이 찢어지거나, root/pelvis가 서로 싸운다.

### 2.3 pelvis key 삭제는 해결책이 아니다

이전 실패에서 pelvis key가 많이 보인다는 이유로 pelvis key를 삭제한 적이 있다.
이 방식은 금지한다.

금지 이유:

- Cascadeur rig에서는 COM, pelvis, root가 구조적으로 연결되어 있다.
- pelvis key 삭제는 COM 적용 문제를 고치는 것이 아니라 rig 관계를 깨뜨릴 수 있다.
- 몸이 늘어나거나, COM이 적용되지 않은 것처럼 보이거나, 뼈대가 붕괴할 수 있다.

올바른 접근:

- pose 적용 단계에서 pelvis를 덮어쓰지 않게 한다.
- COM position/rotation을 sparse frame에 정확히 넣는다.
- key 검증으로 실제 key frame 수가 contract frame과 맞는지 확인한다.
- 필요하면 local/global COM inspect로 COM 이동을 확인한다.

## 3. 좌표계 가드

### 3.1 UE preview 좌표 기준

UE AnimSequence preview에서 확인한 좌표 기준:

- `X`: red
- `Y`: green
- `Z`: blue

UE trajectory JSON의 `root.position`은 UE preview 월드 평면 기준이다.

예:

```json
"root": {
  "position": [573.997253, -406.495362, 0.0],
  "yawDeg": -171.600967
}
```

이 값은 원본 UE sequence의 trajectory 방향을 나타내는 기준 데이터다.

### 3.2 UE world XY를 보존해야 하는 경우

원본 UE AnimSequence의 preview trajectory와 같은 방향을 CASC/UE 결과에서도 유지하려면 다음 변환을 사용한다.

```text
UE root.position [X, Y, Z]
-> Cascadeur COM [X, baseY, Y]
```

즉:

- UE `X`는 Cascadeur COM `X`
- UE `Y`는 Cascadeur COM `Z`
- Cascadeur COM `Y`는 캐릭터 기준 높이 `baseY`

v7에서 사용한 정책:

```text
NAVI_CASCADEUR_POSITION_CONVERSION_MODE = ue_world_xy
```

v7 COM 로그 예:

```text
frame=15 pos=(103.596,91.938,-4.883)
frame=30 pos=(206.880,91.938,-32.811)
frame=60 pos=(390.992,91.938,-140.233)
frame=90 pos=(526.760,91.938,-304.560)
```

이 값은 원본 UE `root.position`의 `X/Y`를 거의 그대로 Cascadeur `X/Z`에 넣은 형태다.

### 3.3 initial_facing_relative를 쓰면 안 되는 경우

`initial_facing_relative`는 UE trajectory를 캐릭터 시작 facing 기준 로컬 좌표로 한 번 더 회전시킨다.

이 방식은 특정 redirect나 상대 이동을 만들 때는 유용할 수 있다.
하지만 원본 UE preview의 월드 trajectory 모양을 그대로 재현해야 하는 경우에는 쓰면 안 된다.

이번 실패의 핵심:

- 원본 UE trajectory는 이미 월드 XY arc를 가지고 있었다.
- 그런데 v6에서 `initial_facing_relative`가 적용되었다.
- 시작 yaw `-100.990036` 기준으로 trajectory가 한 번 더 회전되었다.
- 그래서 CASC와 UE export는 서로 같았지만, 원본 UE sequence와 arc 방향이 달라졌다.

v6에서 나온 잘못된 방향 수치:

```text
frame=105 근처 COM/root delta가 대략 x=508, y=-486 계열로 나옴
```

v7에서 수정된 수치:

```text
frame=105 기준 root delta가 x=573.997, y=-406.495로 원본 UE trajectory 방향과 일치
```

판단 규칙:

- 원본 UE sequence preview의 trajectory curve를 그대로 따라야 한다면 `ue_world_xy`를 쓴다.
- 캐릭터 시작 facing 기준으로 상대 방향을 재정렬해야 하는 별도 목적이 있을 때만 `initial_facing_relative`를 검토한다.
- arc, wide turn, free locomotion trajectory를 원본과 비교할 때는 기본적으로 `ue_world_xy`가 안전하다.

### 3.4 CASC와 UE가 같아도 원본과 다를 수 있다

CASC에서 보이는 결과와 UE import 결과가 같다고 해서 원본 UE sequence와 일치한다는 뜻은 아니다.

가능한 상황:

1. UE trajectory JSON을 잘못 해석한다.
2. 잘못 해석된 좌표로 CASC를 만든다.
3. CASC -> FBX -> UE export는 그대로 잘 된다.
4. 결과적으로 CASC와 UE export는 서로 같지만, 원본 UE sequence의 trajectory와는 다르다.

따라서 검증 순서가 중요하다.

필수 비교:

- 원본 UE `motion-analysis.json`의 `root.position`
- CASC에 적용된 COM position 로그
- FBX bake 후 UE root delta
- UE preview에서 원본 sequence와 생성 sequence의 curve 방향

## 4. COM rotation / facing 가드

### 4.1 facing은 COM rotation으로 넣는다

진행 방향이나 바라보는 방향은 pelvis가 아니라 COM rotation으로 잡는다.

v7 pose plan은 각 contract frame에서 다음 정책을 사용했다.

```text
rotationPolicy = apply_target_yaw_from_forward_reference
```

target yaw 계산:

```text
targetRootYaw = NormalizeDeg(90.0 - UE root.yawDeg)
```

v7 예:

```text
frame 0   UE yaw=-100.990036 -> targetRootYaw=-169.009964
frame 15  UE yaw=-111.077271 -> targetRootYaw=-158.922729
frame 30  UE yaw=-121.164627 -> targetRootYaw=-148.835373
frame 60  UE yaw=-141.339127 -> targetRootYaw=-128.660873
frame 90  UE yaw=-161.513672 -> targetRootYaw=-108.486328
frame 105 UE yaw=-171.600967 -> targetRootYaw=-98.399033
```

주의:

이 식은 현재 forward reference pose와 Cascadeur scene의 facing 기준에서 검증된 방식이다.
새 캐릭터, 새 base scene, 새 reference pose로 바뀌면 반드시 다시 검증해야 한다.

### 4.2 포즈가 trajectory를 바라보지 않아도 COM이 정렬해야 한다

PoseDatabase의 걷기 pose는 정면 걷기 pose일 수 있다.
arc trajectory를 만든다고 해서 매 pose 파일이 arc 방향으로 만들어져 있어야 하는 것은 아니다.

올바른 방식:

- contact pose는 보행 phase를 제공한다.
- COM position은 trajectory path를 제공한다.
- COM rotation은 facing을 제공한다.
- AI Inbetweening과 AutoPhysics가 중간 구간을 연결한다.

잘못된 방식:

- pose 자체의 원본 방향을 믿고 그대로 배치한다.
- pelvis를 직접 돌려서 방향을 맞춘다.
- 이미 성공한 R/L 결과를 숫자만 바꾸거나 좌우 반전한다.

## 5. 생성 전 체크리스트

새 CASC 생성 전에 반드시 확인한다.

- 실제 작업 경로가 `C:\UE5\AnimAutomation`인지 확인한다.
- 산출물은 `C:\UE5\AnimAutomation` 아래에 생성한다.
- 원본 UE trajectory JSON이 존재하는지 확인한다.
- 사용하려는 pose `.casc`가 `C:\UE5\AnimAutomation\Cascadeur_PoseDatabase`에 존재하는지 확인한다.
- pose 파일명에 들어간 frame 번호를 timing rule로 사용하지 않는다.
- pose plan의 `contractFrames`가 sparse guide frame만 포함하는지 확인한다.
- `NAVI_CASCADEUR_TARGET_FRAMES`가 contract frame만 포함하는지 확인한다.
- `NAVI_CASCADEUR_POSE_APPLY_MODE = pure_skeleton_no_pelvis`인지 확인한다.
- 원본 UE trajectory를 그대로 재현할 목적이면 `NAVI_CASCADEUR_POSITION_CONVERSION_MODE = ue_world_xy`인지 확인한다.
- 상대 방향 재정렬 목적이 아니라면 `initial_facing_relative`를 쓰지 않는다.
- pelvis key 삭제 스크립트를 후처리로 넣지 않는다.

## 6. 생성 후 체크리스트

생성 후에는 반드시 실제 파일과 핵심 문자열을 확인한다.

필수 파일 확인:

```powershell
Test-Path -LiteralPath C:\UE5\AnimAutomation\Cascadeur_Auto_Result\<output>.casc
Test-Path -LiteralPath C:\UE5\AnimAutomation\Local\Plans\<plan>.json
Test-Path -LiteralPath C:\UE5\AnimAutomation\Local\Logs\<com-log>.txt
```

UE import까지 했다면:

```powershell
Test-Path -LiteralPath C:\UE5\Proto_NAVI\Proto_NAVI\Content\_Test\Cascadeur\Animations\<output>.uasset
```

필수 로그 확인:

- COM position log에 `mode=ue_world_xy` 또는 의도한 mode가 찍혔는지
- `samples=<n> target_frames=<sparse count>`인지
- `updated_frames`가 contract frame 개수와 같은지
- COM position이 원본 UE `root.position`과 같은 방향인지
- COM rotation log가 `apply_target_yaw_from_forward_reference`를 적용했는지
- AutoPhysics log가 저장 완료까지 갔는지

v7 기준 정상 로그:

```text
[ComFinalPass] samples=113 target_frames=8 mode=ue_world_xy
[ComFinalPass] updated_frames=8
[ComRotPosePolicy] done placements=8 counts={'apply_target_yaw_from_forward_reference': 8}
[AutoPhysicsPass] done
```

UE export 정상 로그:

```text
[CascadeurPipelineFinalize] root: delta=(x=573.997, y=-406.495, z=0.000) dist=703.357
[CascadeurPipelineFinalize] pelvis: delta=(x=0.377, y=1.995, z=1.071) dist=2.296
```

## 7. UE import 위치

Cascadeur에서 UE로 넣는 테스트 AnimSequence는 아래 위치를 사용한다.

```text
C:\UE5\Proto_NAVI\Proto_NAVI\Content\_Test\Cascadeur\Animations\
```

UE asset path:

```text
/Game/_Test/Cascadeur/Animations
```

기존 locomotion source 폴더에 직접 넣지 않는다.

## 8. 다시 밟으면 안 되는 실패들

### 8.1 COM이 안 움직이는 실패

증상:

- 캐릭터가 제자리에서 걷는다.
- 진행 방향 trajectory가 보이지 않는다.
- root/pelvis delta가 기대값보다 작다.

확인:

- COM position log가 존재하는지
- `updated_frames`가 0이 아닌지
- target frame 목록이 비어 있지 않은지
- `MotionSourceName`이 export에서 `Center of mass`인지

### 8.2 모든 프레임에 pelvis/root key가 박히는 실패

증상:

- 모든 UE sample frame에 key가 생긴다.
- AI Inbetweening/AutoPhysics가 해결할 공간이 없다.
- 몸이 흔들리거나 딱딱하게 꺾인다.

금지:

- UE sample 전체를 `NAVI_CASCADEUR_TARGET_FRAMES`로 넣기
- full trajectory를 매 프레임 COM key로 넣기

### 8.3 pelvis key 삭제로 rig를 고치는 실패

증상:

- 몸통이 늘어난다.
- COM이 적용되지 않은 것처럼 보인다.
- skeleton이 비정상적으로 붕괴한다.

원칙:

- pelvis key를 삭제하지 않는다.
- pose 적용 단계에서 pelvis를 덮어쓰지 않게 한다.
- COM/pelvis/root 구조는 유지한다.

### 8.4 좌표계가 틀어지는 실패

증상:

- CASC와 UE import는 서로 같다.
- 하지만 원본 UE sequence preview와 trajectory curve 방향이 다르다.
- left arc가 다른 사선이나 다른 곡률로 보인다.

원인:

- 원본 UE world XY trajectory를 `initial_facing_relative`로 한 번 더 회전했다.

수정:

- 원본 UE preview trajectory를 재현할 때는 `ue_world_xy`를 사용한다.
- COM log에서 `mode=ue_world_xy`를 확인한다.
- UE export root delta가 원본 `root.position` delta와 같은 방향인지 확인한다.

## 9. v7 제작 방식 요약

v7은 다음 원칙으로 만들었다.

1. 원본 UE `MH_M_Neutral_Walk_Arc_F_Wide_L` trajectory를 분석했다.
2. contract frame을 `0,15,30,45,60,75,90,105`로 잡았다.
3. 현재 PoseDatabase에서 사용 가능한 forward walk contact pose 두 개를 교대로 배치했다.
4. pose source frame 번호는 timing rule로 쓰지 않았다.
5. pose 적용은 `pure_skeleton_no_pelvis`로 했다.
6. COM position은 `ue_world_xy`로 원본 UE world XY를 보존했다.
7. COM rotation은 `targetRootYaw = 90 - UE yaw` 정책으로 넣었다.
8. key cleanup은 contract frame만 남기는 방향으로 했다.
9. AutoPhysics를 적용했다.
10. UE export는 `Center of mass`를 motion source로 사용했다.
11. UE import 위치는 `/Game/_Test/Cascadeur/Animations`를 사용했다.
12. CASC, FBX, UE uasset 존재를 실제 경로 기준으로 확인했다.

## 10. 다음 생성에서의 판단 기준

새로운 trajectory를 만들 때는 먼저 질문한다.

- 이 trajectory는 원본 UE preview path를 그대로 따라야 하는가?
- 아니면 캐릭터 시작 facing 기준의 상대 이동으로 재해석해야 하는가?

원본 UE preview path를 따라야 한다면:

```text
POSITION_CONVERSION_MODE = ue_world_xy
```

상대 이동으로 재해석해야 한다면:

```text
POSITION_CONVERSION_MODE = initial_facing_relative
```

단, `initial_facing_relative`는 기본값처럼 쓰면 안 된다.
특히 arc, wide arc, free locomotion, 원본 preview 비교가 필요한 sequence에서는 먼저 `ue_world_xy`를 사용한다.

## 11. guide pose 보정 가드: Arc_F_Small_L

2026-06-19 `MH_M_Neutral_Walk_Arc_F_Small_L`에서 기존 PoseDatabase 포즈만 배치한 결과 위에 별도 guide pose 보정을 실험했다.

핵심 원칙:

- COM, pelvis, root는 건드리지 않는다.
- 이미 성공한 trajectory/COM sparse contract를 유지한다.
- foot/ball 컨트롤만 움직이는 보정은 guide pose가 아니다.
- guide pose는 손, 팔, 상체, 골반, 다리, 무기 흐름이 모두 걷기 포즈로 읽혀야 한다.
- "발이 붙었으니 크게 벌린다"가 아니라 원본 UE sequence의 motion intent를 목표로 삼는다.
- 과보정 결과는 실패 후보로 둔다.

이번에 보정한 문제 프레임:

```text
22f: early small-left arc balance
54f: small-left arc outside balance
69f: small-left arc opposite passing
```

실패 판정:

- v2는 54/69프레임 foot span이 170cm 이상으로 벌어져 과했다.
- v3는 foot span 수치만 보면 22f `31.6574`, 54f `76.4805`, 69f `81.0565`로 개선됐지만, 실제 포즈는 손/팔/상체 흐름이 걷기 포즈로 읽히지 않았다.
- 따라서 v3는 guide pose 성공이 아니라 `foot-only numeric correction failed as guide pose`로 분류한다.

새 후보:

- v4는 22/54/69에 foot-only 보정 대신 `redirect_ll` 계열 전신 포즈를 guide pose로 넣었다.
- 22f: `redirect_ll_03_right_contact_f008`
- 54f: `redirect_ll_10_left_contact_f016`
- 69f: `redirect_ll_04_right_contact_f010`
- v4 AutoPhysics 후 foot span은 22f `74.0731`, 54f `74.4507`, 69f `20.6719`였다.
- v4는 전신 guide pose 후보이며, 아직 사용자가 Cascadeur에서 직접 눈으로 확인해야 한다.

산출물:

- v4 script: `C:\UE5\AnimAutomation\Local\Scripts\create_arc_f_small_l_motion_pattern_test_v4_full_body_guides.ps1`
- v4 pose plan: `C:\UE5\AnimAutomation\Local\Plans\MH_M_Neutral_Walk_Arc_F_Small_L.motion-pattern-test-v4-full-body-guides.pose-plan.json`
- v4 AutoPhysics CASC: `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\MH_M_Neutral_Walk_Arc_F_Small_L_Test_v4_FullBodyGuides_AutoPhysics.casc`

다음 guide pose 생성 때 확인할 것:

- 보정 전후 foot span을 숫자로 비교한다.
- guide pose가 원본 motion pattern을 따라가는지 확인한다.
- guide pose는 trajectory를 새로 만들지 않는다. trajectory와 facing은 COM contract가 담당한다.
- 손, 팔, 무기, 상체가 걷기 포즈로 읽히는지 눈으로 확인한다.
- 보정이 과하면 새 버전에서 강도를 줄인다. 기존 과보정 또는 foot-only 버전을 성공 기준으로 삼지 않는다.
- 2026-06-19 strafe guide pose test note:
  - Procedural strafe guide poses must not be judged only by PreAutoPhysics foot-ball Y values.
  - Adding too many neutral stability guards can make the final AutoPhysics result worse, even when some key-frame numbers look cleaner.
  - Compare the final AutoPhysics CASC numerically and visually before promoting a version.
  - Numeric comparison alone selected v8 over v9/v10, but visual review showed v8 still does not read as strafe.
  - Therefore v8 is not a success reference. It is only evidence that foot span / ball Y / key-count checks are insufficient for guide-pose validation.
  - A strafe guide pose must show front-facing lateral locomotion intent: support foot bracing, swing foot moving sideways, pelvis/torso lateral balance, and weapon/arms staying in a combat strafe posture.
