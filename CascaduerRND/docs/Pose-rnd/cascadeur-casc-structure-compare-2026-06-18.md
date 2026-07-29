# Cascadeur .casc 구조 비교 기록 - 2026-06-18

> **애니메이터 제공 자료 (비 R&D)** — A/B 트랙과 무관. [트랙 구분](../cascadeur-rnd-tracks.md)

## 목적

Cascadeur에서 Python 스크립트로 생성한 키가 타임라인에는 보이지만 실제 애니메이션처럼 재생되지 않는 문제를 확인하기 위해 `.casc` 내부 구조를 비교했다.

비교 대상:

- 기본 파일: `D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_Final_002.casc`
- 정상 애니메이션 파일: `D:\work\project navi\3D\0528\AS_M_Combat_Walk_Loop_F.casc`
- 스크립트 생성 실패 파일: `D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_OfficialDataEditorPoseSequence_0_150.casc`
- GUI 수동 키 테스트 파일: `D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_ManualKeyTest.casc.casc`

임시 추출 위치:

- `D:\work\project navi\3D\[01] Casaduer_Ani\.casc_compare_0618`

## 핵심 결론

현재 스크립트 결과는 단순한 포즈 값과 `layer section`은 일부 기록하지만, Cascadeur가 정상 애니메이션으로 다루는 전체 저장 구조를 완전히 만들지 못하고 있다.

특히 스크립트 생성 파일에는 정상 `.casc` 저장물에 들어있는 일부 보조 JSON 파일이 빠져 있다.

빠진 파일:

- `scene\control_picker\control_picker.json`
- `scene\outliner\outliner.json`
- `scene\scene_view\scene_view.json`
- `scene\timeline\timeline.json`
- `scene\viewport\viewports_controller.json`
- `tool\auto_physics.json`
- `tool\mirror.json`

이 때문에 Cascadeur UI에서는 프레임 구간이나 키처럼 보이는 흔적이 생겨도, 실제 재생 가능한 애니메이션 데이터로 해석되지 않을 가능성이 높다.

## 내부 데이터 비교

| 대상 | 내부 파일 수 | `animation_size` | `animation` 문자 길이 | 레이어 수 | 섹션 수 | 섹션 프레임 |
|---|---:|---:|---:|---:|---:|---|
| 기본 파일 | 17 | 34,439 | 45,920 | 18 | 18 | 0 |
| 정상 애니메이션 | 17 | 981,303 | 1,308,404 | 18 | 350 | 0-96 사이 다수 |
| 스크립트 생성 파일 | 10 | 207,794 | 277,060 | 18 | 108 | 0, 30, 60, 90, 120, 150 |
| GUI 수동 키 테스트 파일 | 17 | 172,067 | 229,424 | 18 | 78 | 0, 15, 30, 45, 60 |
| sidecar 보존 재패키징 파일 | 17 | 207,794 | 277,060 | 18 | 108 | 0, 30, 60, 90, 120, 150 |

정상 애니메이션은 섹션 수와 `animation` 데이터 크기가 훨씬 크다. 반면 스크립트 생성 파일은 목표 프레임마다 섹션은 생겼지만, 실제 애니메이션으로 평가되는 데이터나 저장 구조가 부족한 것으로 보인다.

GUI 수동 키 테스트 파일은 내부 파일 수가 기본 파일과 동일하게 17개이며, `scene\timeline\timeline.json`, `scene\scene_view\scene_view.json`, `scene\outliner\outliner.json`, `scene\control_picker\control_picker.json` 등도 정상적으로 포함되어 있다.

## GUI 수동 키 파일에서 확인된 점

수동 키 파일은 다음 프레임에 실제 섹션이 생성되어 있었다.

- `0`
- `15`
- `30`
- `45`
- `60`

대부분의 캐릭터 레이어에는 위 5개 프레임이 들어갔다.

- `Fingers_L`
- `Arm_L`
- `Fingers_R`
- `Leg_L`
- `Hand_L`
- `Head`
- `Weapon_R`
- `Torso`
- `Foot_R`
- `Foot_L`
- `Pelvis`
- `Hand_R`
- `Arm_R`
- `Weapon_L`
- `Leg_R`

반면 `Track0` 계열 레이어는 수동 키 파일에서 0프레임만 가지고 있었다. 스크립트 생성 파일은 `Track0` 계열까지 전부 `0, 30, 60, 90, 120, 150` 프레임을 기계적으로 생성했다. 이 차이도 실패 원인 후보로 볼 수 있다.

`timeline.json` 비교:

- 기본 파일: 존재함. `EndFrame`은 300.
- GUI 수동 키 파일: 존재함. `EndFrame`은 100, `VisibleEndFrame`은 60, `CurrentFrame`은 60.
- 스크립트 생성 파일: 없음.

`animation` 데이터 시작부 비교:

- 기본 파일: `hAw...`
- 스크립트 생성 파일: `hAw...`
- GUI 수동 키 파일: `hQw...`

수동 키 파일은 기본/스크립트 파일과 `animation` 데이터의 시작 시그니처가 다르다. 따라서 문제는 단순히 누락된 보조 JSON만의 문제가 아니라, `scene.json` 내부의 실제 애니메이션 payload 생성 방식도 다르다고 봐야 한다.

## 공식 문서 확인 후 추가 실험

Cascadeur 공식 문서에서 확인한 내용:

- Python 스크립트는 `csc` 모듈을 통해 Cascadeur API에 접근한다.
- `scene.modify()` 또는 `scene.modify_with_session()` 계열을 통해 편집 작업을 수행해야 한다.
- `model.data_editor()`는 데이터 값을 수정한다.
- `model.layers_editor()`는 타임라인의 Animation Track, 즉 API상 Layer를 다룬다.
- `ActionManager.call_action()`으로 메뉴 명령을 호출할 수 있다.
- 키 생성 관련 액션 ID는 `Timeline.Add|Remove key`, `Timeline.Add|Remove key on all tracks`, `Timeline.Add|Remove key on Interval`이다.

테스트 결과:

- `ActionManager.call_action("Timeline.Add|Remove key on all tracks")` 호출 자체는 성공했다.
- `Timeline.Select all tracks`, `Scene.Update`, `Application.Fix scene`도 호출은 성공했다.
- 하지만 `--run-python-code` 환경에서 이 액션만으로는 실제 키와 `animation` payload가 생성되지 않았다.
- `D-Ho_BasePose_ActionKeyFromManualPose_Test_v2.casc`는 여전히 내부 파일 10개, 섹션 프레임 0만 가진 상태였다.

따라서 현재까지는 `call_action()`이 실행 성공을 반환하더라도, 헤드리스 실행 상태에서는 GUI 타임라인 선택/키잉 컨텍스트가 충분히 만들어지지 않는 것으로 보인다.

## sidecar 보존 재패키징 테스트

스크립트 실패 파일의 `scene.json`과 `tool` 데이터를 사용하되, 기본 파일에서 누락된 sidecar JSON을 보존한 테스트 파일을 만들었다.

출력 파일:

`D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_OfficialDataEditorPoseSequence_0_150_sidecar_preserved.casc`

주의:

- 처음 생성한 파일은 `tar -cf`로 만들어져 Cascadeur에서 `zip error: 19, archive is invalid`가 발생했다.
- 원본 `.casc`는 ZIP 계열 아카이브이므로, 같은 파일명을 ZIP 형식으로 다시 생성했다.
- 잘못 만든 TAR 파일은 `.bad-tar` 확장자를 붙여 백업했다.

이 파일의 내부 구조:

- 내부 파일 수: 17
- `scene\timeline\timeline.json`: 있음
- `animation_size`: 207,794
- 섹션 프레임: 0, 30, 60, 90, 120, 150

이 파일을 Cascadeur에서 직접 열어보면 다음을 분리할 수 있다.

- 만약 타임라인/키가 보이고 애니메이션도 일부 재생된다면, 기존 실패의 큰 원인은 sidecar JSON 누락이다.
- 만약 여전히 애니메이션이 없다면, 문제의 핵심은 `scene.json` 내부 `animation` payload 생성 방식이다.

## 현재까지의 판단

기존 방식의 문제:

- `model_editor.data_editor().set_data_value()`로 컨트롤 값을 넣는 것 자체는 일부 동작한다.
- `layers_editor`를 통해 섹션이나 키처럼 보이는 항목도 만들 수 있다.
- 하지만 `--run-python-code` 실행 후 저장된 `.casc`가 GUI에서 수동으로 저장한 파일과 동일한 구조를 만들지 못한다.
- 따라서 "키 생성"과 "Cascadeur가 재생 가능한 애니메이션 생성"은 별개의 단계로 봐야 한다.
- GUI 수동 키 파일은 같은 기본 리그에서 만들어졌기 때문에, 앞으로는 이 파일을 정답 샘플로 삼아 스크립트 결과와 비교하는 것이 가장 정확하다.

가능성이 높은 원인:

- 현재 스크립트는 오브젝트 변환 값을 직접 기록하지만, Cascadeur 내부 애니메이션 그래프, 커브, 타임라인 상태까지 완전히 갱신하지 못한다.
- `save_current_scene()` 또는 `current_scene().save(path)`만으로는 GUI 저장과 같은 보조 JSON 구성이 보장되지 않는 것으로 보인다.
- 정상 애니메이션 파일처럼 촘촘한 `layer section`과 큰 `animation` 데이터를 만들려면 공식 명령 또는 GUI에서 실제 Set Key가 호출되는 경로를 찾아야 한다.

## 다음 작업 방향

1. GUI 수동 키 파일을 정답 샘플로 둔다.
2. sidecar 보존 재패키징 파일을 Cascadeur에서 열어 실제 재생 여부를 확인한다.
3. 그래도 실패하면 `animation` payload를 생성하는 공식 API 또는 GUI action 경로를 찾아야 한다.
4. 이후 포즈 조합 스크립트는 `Track0` 계열 레이어를 무조건 키잉하지 않도록 수정한다.

현재 상태에서는 무작위 포즈 조합을 계속 생성하기보다, 먼저 "Cascadeur가 인정하는 진짜 키 생성 경로"를 찾는 것이 우선이다.

## 로컬 레퍼런스 문서 비교 후 추가 실험

추가로 확인한 로컬 문서:

- `D:\Proto_NAVI\Proto_NAVI\Docs\references\cascadeur\08-python-scripting.md`
- `D:\Proto_NAVI\Proto_NAVI\Docs\references\cascadeur\09-python-verified-recipes.md`
- `D:\Proto_NAVI\Proto_NAVI\Docs\references\cascadeur\api\INDEX.md`
- `D:\Proto_NAVI\Proto_NAVI\Docs\references\cascadeur\api\model.md`
- `D:\Proto_NAVI\Proto_NAVI\Docs\references\cascadeur\api\layers.md`
- `D:\Proto_NAVI\Proto_NAVI\Docs\references\cascadeur\api\domain.md`

문서상 핵심 패턴:

1. 먼저 대상 레이어에 키를 만든다.
2. `model_editor.fit_animation_size_by_layers()`를 호출해 애니메이션 길이를 확장한다.
3. 그 다음 프레임별 값을 쓴다.
4. `scene_updater.run_update(data_ids, frame)`를 프레임 단위로 호출한다.

기존 실패 방식:

- visible Box 컨트롤러의 `Transform.global_position/global_rotation`을 `data_editor.set_data_value()`로 직접 썼다.
- 이 값은 실제 입력 채널이 아니라 계산 결과 성격일 가능성이 있다.
- 또한 키 생성, 길이 확장, 값 쓰기 순서가 엄격하지 않았다.

수정 실험:

`node_position_rotation_action_pose_test.py`를 작성해 `update.get_object_by_id(...).root_group().node_deep("Position" / "Rotation")`을 직접 사용했다.

출력 파일:

`D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_NodePR_ManualPose_Frame30_Test.casc`

sidecar 보존판:

`D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_NodePR_ManualPose_Frame30_Test_sidecar_preserved.casc`

결과:

- 적용 오브젝트: 24
- 변경 채널: 48
- modify 결과: True
- `animation_size`: 57,838
- `animation` 길이: 77,120
- 섹션 프레임: 0, 30
- 키가 생긴 주요 레이어: Arm, Leg, Hand, Head, Weapon, Torso, Foot, Pelvis 등

이 결과는 기존 `global_position/global_rotation` 방식보다 훨씬 정상에 가깝다. 다음 확인은 `D-Ho_BasePose_NodePR_ManualPose_Frame30_Test_sidecar_preserved.casc`를 Cascadeur에서 직접 열어 30프레임 포즈 변화가 실제로 보이는지 확인하는 것이다.

다음 분기:

1. `NodePR` sidecar 보존판에서 30프레임 포즈 변화가 보이면, 랜덤 포즈 조합 스크립트를 이 방식으로 전환한다.
2. 실패하면 Box 컨트롤러 대신 Joint의 `local_position/local_rotation/local_scale` 채널을 쓰는 레시피 방식으로 다음 실험을 진행한다.

## NodePR 랜덤 포즈 시퀀스 성공 버전

단일 NodePR 테스트에서 30프레임 포즈 변화와 위치 이동이 확인되었다. 이후 여러 소스 포즈를 한 번에 모아 적용하는 방식은 실패했다. 원인은 소스 씬에서 가져온 Cascadeur 값 객체가 씬 전환 이후 무효화되거나 저장 단계에서 반영되지 않는 것으로 추정된다.

해결 방식:

- 소스 포즈의 `Position`은 숫자 리스트로 저장한다.
- 소스 포즈의 `Rotation`은 quaternion `[w, x, y, z]` 숫자 리스트로 저장한다.
- 타깃 씬에서 `numpy.array(position)`과 `Rotation.from_quaternion(Quaternion(w, x, y, z))`로 새 값을 복원한다.
- 키 생성, `fit_animation_size_by_layers()`, 값 쓰기, `run_update()` 순서를 유지한다.

성공 스크립트:

`D:\work\project navi\3D\[01] Casaduer_Ani\node_pr_random_pose_sequence_serialized_to_0618_02.py`

출력 파일:

`D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_NodePR_RandomPoseSequence_0_150_SERIAL.casc`

sidecar 보존판:

`D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_NodePR_RandomPoseSequence_0_150_SERIAL_sidecar_preserved.casc`

검증 결과:

- 내부 파일 수: 10, sidecar 보존판은 17
- `animation_size`: 151,434
- `animation` 길이: 201,912
- 섹션 수: 83
- 섹션 프레임: 0, 30, 60, 90, 120, 150
- 주요 레이어: Arm, Leg, Hand, Head, Weapon, Torso, Foot, Pelvis 등에 30/60/90/120/150 키 생성

샘플 소스:

- 30프레임: `0611\MH_M_Neutral_Stand_Walk_Loop_Combat-Upper_UpperArmLR_GlobalYMinus30_LowerarmHandR_ChestDirYPlus50_TEST.casc`, 소스 프레임 38
- 60프레임: `0528\AS_M_Combat_Run_Loop_F.casc`, 소스 프레임 2
- 90프레임: `0528\AS_M_CombatIdle_to_Walk_redirect_FR.casc`, 소스 프레임 16
- 120프레임: `0423\003\Unarm_Weapon.casc`, 소스 프레임 57
- 150프레임: `0528\AS_M_Combat_Turn_InPoint_090_L.casc`, 소스 프레임 2

다음 확인:

`D-Ho_BasePose_NodePR_RandomPoseSequence_0_150_SERIAL_sidecar_preserved.casc`를 Cascadeur에서 열어 각 키프레임에서 포즈가 다르게 보이는지 확인한다. 성공하면 이 방식이 “여러 포즈 조합 자동 생성”의 현재 기준 구현이다.
