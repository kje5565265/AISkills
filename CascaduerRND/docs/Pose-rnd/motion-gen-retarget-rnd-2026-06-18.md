# Motion Gen Retarget R&D Notes - 2026-06-18

> **애니메이터 제공 자료 (비 R&D)** — A/B 트랙과 무관. [트랙 구분](../cascadeur-rnd-tracks.md)

이 문서는 Motion Gen에서 생성한 애니메이션을 NAVI/Ho 캐릭터, Cascadeur, Rigify 쪽으로 넘기기 위해 시도한 작업과 확인된 사실을 정리한다.

## 목적

- Motion Gen prompt 기반 애니메이션을 NAVI 캐릭터 기본체형에 적용할 수 있는지 확인한다.
- Motion Gen FBX 또는 Blender 데이터를 Cascadeur에서 Ho/NAVI `.casc`에 리타겟할 수 있는지 검증한다.
- 필요하면 Blender/Rigify를 중간 변환 단계로 사용할 수 있는지 확인한다.

## 사용한 주요 파일

### Source

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\Test.fbx`
  - Motion Gen에서 나온 애니메이션 FBX.
  - Blender FBX 검사 기준:
    - Armature: `Reference`
    - Bone count: 52
    - Action: `Reference|Scene`
    - Frame range: `2.0..91.0`
  - 주요 본 이름:
    - `Pelvis`
    - `L_Hip`, `R_Hip`
    - `Spine1`, `Spine2`, `Spine3`
    - `L_Shoulder`, `L_Elbow`, `L_Wrist`
    - `R_Shoulder`, `R_Elbow`, `R_Wrist`

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\motion-gen_test.blend`
  - Motion Gen 캐릭터와 애니메이션이 들어 있는 Blender 파일.
  - Armature: `Reference`
  - Bone count: 52
  - Action: `ReferenceAction.001`
  - Frame range: `1.0..90.0`

### Target

- `D:\work\project navi\3D\[01] Work_Base\D-Ho_BasePose_Final_002.casc`
  - Cascadeur용 Ho/NAVI base pose.
  - 실제로는 0프레임 포즈 성격이 강하다.

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\D-NonCombat_Test.fbx`
  - NAVI/Ho 기본체형 FBX.
  - Blender FBX 검사 기준:
    - Armature object: `root`
    - Bone count: 357
    - Mesh count: 2
    - 주요 본 이름은 Ho/Cascadeur 계열과 일치:
      - `pelvis`
      - `spine_01` ~ `spine_05`
      - `neck_01`, `head`
      - `thigh_l/r`, `calf_l/r`, `foot_l/r`, `ball_l/r`
      - `upperarm_l/r`, `lowerarm_l/r`, `hand_l/r`

## Motion Gen 애드온 동작 이해

Blender Motion Gen 애드온은 대략 다음 순서로 작동한다.

1. Prompt를 입력한다.
2. CLIP/Qwen 계열 텍스트 임베딩을 만든다.
3. HY-Motion diffusion 모델이 `rot6d`, `transl` 형태의 모션 데이터를 만든다.
4. Motion Gen 내장 캐릭터/SMPL 계열 리그에 joint rotation과 root translation을 적용한다.
5. Blender 안에서 FBX/애니메이션으로 사용할 수 있는 상태가 된다.

확인된 출력 데이터:

- `motion_output.npz`
  - `rot6d`: `(1, 90, 22, 6)`
  - `transl`: `(1, 90, 3)`
- `motion_output.json`
  - `fps`
  - `length`
  - `root_translation`
  - `joint_rotations`

중요한 점:

- Motion Gen의 기본 리그는 NAVI/Ho 리그가 아니다.
- Motion Gen 본 이름과 Ho/NAVI 본 이름은 다르다.
- 따라서 Motion Gen 결과는 바로 NAVI 캐릭터에 적용할 수 없고, 반드시 리타겟/매핑 단계가 필요하다.

## Motion Gen to Ho 본 매핑 후보

이번 테스트에서 사용한 22개 핵심 본 매핑은 다음과 같다.

| Motion Gen | Ho/NAVI |
| --- | --- |
| `Pelvis` | `pelvis` |
| `L_Hip` | `thigh_l` |
| `R_Hip` | `thigh_r` |
| `Spine1` | `spine_01` |
| `Spine2` | `spine_03` |
| `Spine3` | `spine_05` |
| `Neck` | `neck_01` |
| `Head` | `head` |
| `L_Collar` | `clavicle_l` |
| `R_Collar` | `clavicle_r` |
| `L_Shoulder` | `upperarm_l` |
| `R_Shoulder` | `upperarm_r` |
| `L_Elbow` | `lowerarm_l` |
| `R_Elbow` | `lowerarm_r` |
| `L_Wrist` | `hand_l` |
| `R_Wrist` | `hand_r` |
| `L_Knee` | `calf_l` |
| `R_Knee` | `calf_r` |
| `L_Ankle` | `foot_l` |
| `R_Ankle` | `foot_r` |
| `L_Foot` | `ball_l` |
| `R_Foot` | `ball_r` |

이 매핑은 이름 대응용 1차 매핑일 뿐이다.

문제점:

- source/target의 bone roll, rest pose, 축 기준이 다르다.
- world rotation delta를 단순 적용하면 메쉬가 찢어지거나 관절이 크게 꼬일 수 있다.
- 특히 팔, 손목, 어깨, 골반-다리 계열이 취약하다.

## Cascadeur Import Animation 테스트

### 1. 원본 `Test.fbx` 직접 import

시도:

- base `.casc`: `D-Ho_BasePose_Final_002.casc`
- input FBX: `Test.fbx`
- Cascadeur script: `create_animsequence_to_cascadeur_scene.py`
- API: `FbxSceneLoader.import_animation(...)`

결과:

- 로그상 `import animation FBX`까지 진행.
- output `.casc` 파일은 생성됨.
- 하지만 실제 Cascadeur timeline에 키프레임이 생기지 않음.
- `scene/scene.json` 길이와 키 관련 토큰 수가 원본과 동일.

판정:

- 실패.
- Cascadeur가 Motion Gen FBX를 현재 Ho `.casc` 리그의 애니메이션으로 인식하지 못했다.

### 2. 본 이름 리네임 FBX import

생성 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\Test_motiongen_bones_renamed_to_ho.fbx`

내용:

- Motion Gen 주요 본 이름을 Ho/NAVI 이름으로 변경.
- 예: `Pelvis -> pelvis`, `L_Hip -> thigh_l`.

결과:

- FBX 파일 생성 성공.
- Cascadeur import 시도.
- 그러나 `.casc` 내부 `scene.json`은 원본과 동일.

판정:

- 실패.
- 단순 본 이름 변경만으로는 Cascadeur의 animation import가 동작하지 않는다.

### 3. Pre-keyed Cascadeur base 생성 후 import

생성 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\D-Ho_BasePose_Final_002_Prekeyed_0_89.casc`

내용:

- base `.casc`를 복사.
- animation boundary를 `0-89`로 설정.
- 18개 layer에 90프레임 키 구간 생성.
- 로그:
  - `layer_count=18`
  - `frames=90`
  - `key_ops=1620`

검증:

- 원본보다 `scene.json` 크기 증가.
- pre-key 자체는 성공.

이후 시도:

- pre-keyed `.casc`를 base로 삼아 리타겟 FBX import.

결과:

- import 후 output `.casc`와 pre-keyed base의 `scene.json` SHA 해시가 동일.
- 즉 import가 아무 데이터도 추가하지 않음.

판정:

- 실패.
- 프레임과 키 구간을 미리 만들어도 `import_animation()`은 적용되지 않았다.

## Blender Target FBX 리타겟 테스트

### 1. NAVI 기본체형 FBX로 리타겟

입력:

- source: `Test.fbx`
- target: `D-NonCombat_Test.fbx`

생성 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\D-NonCombat_Test_MotionGen_Retargeted.fbx`

검증:

- Armature: `NAVI_Target_Retargeted`
- Bone count: 357
- Mesh 유지:
  - `SKM_Ho_Body_Final`
  - `SculptWork`
- Action 있음.
- Frame range: `1.0..90.0`
- inserted rotation keys: 1,980

문제:

- Cascadeur에서 열면 메쉬/스킨이 깨진다.
- 기존 Ho `.casc`에 애니메이션만 붙은 것이 아니라, 메쉬/스킨/리그가 함께 들어오며 충돌하는 상태로 보인다.

판정:

- Blender 파일 레벨에서는 애니메이션 FBX 생성 성공.
- Cascadeur 적용 관점에서는 실패.

### 2. Animation-only FBX 생성

생성 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\D-NonCombat_Test_MotionGen_Retargeted_ANIM_ONLY.fbx`

의도:

- 메쉬를 제거하고 armature animation만 남긴다.
- 기존 Cascadeur 메쉬를 깨지 않게 하기 위한 용도.

검증:

- Mesh count: 0
- Armature count: 1
- Armature object: `root`
- Bone count: 357
- Action: `root|Scene`
- Frame range: `2.0..91.0`
- inserted rotation keys: 1,980

Cascadeur import 결과:

- pre-keyed `.casc`에 import해도 `scene.json` 해시가 동일.
- 즉 애니메이션이 적용되지 않음.

판정:

- FBX 자체는 animation-only로 생성 성공.
- Cascadeur의 기존 `.casc`에 자동 import하는 경로는 실패.

## Cascadeur 직접 키 주입 테스트

Motion Gen FBX/JSON을 샘플링해 Cascadeur `fullbodyKeys` 형태로 직접 주입하는 테스트를 진행했다.

생성 데이터:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\Test_motiongen_to_ho_fullbody.cascadeur-keys.json`
- frame count: 90
- mapped bone count: 22
- fullbody key count: 1,980

시도한 방식:

- `global_position/global_rotation` 직접 주입.
- `pycsc` edit session 사용.
- `set_fixed_interpolation_or_key_if_need` 호출.
- animation boundary 0-89 설정.

관찰:

- base `.casc`가 0프레임 포즈 성격이라 1프레임 이후 값 쓰기가 거부됨.
- 오류 예:
  - `cannot set value on frame 1 ... last frame in animation is 0`
- boundary를 늘려도 각 data track의 last frame이 0으로 유지되는 경우가 있었다.
- `global_position/global_rotation`은 계산 결과 성격이라 직접 키 입력 대상으로 부적합해 보인다.
- `local_position/local_rotation` 쪽도 source/target 데이터가 올바르게 분리되지 않아 안정적으로 주입하지 못했다.

판정:

- 실패.
- 현재 Cascadeur Python API 경로만으로 Motion Gen 애니메이션을 기존 Ho `.casc`에 안정적으로 주입하지 못했다.

## Rigify 변환 테스트

### 1. Motion Gen 리그 구조 검사

파일:

- `motion-gen_test.blend`

검증:

- Rigify addon: enabled
- Armature: `Reference`
- Bone count: 52
- Action: `ReferenceAction.001`
- Frame range: `1.0..90.0`

### 2. Rigify metarig 생성 및 align

생성 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\motion-gen_test_rigify_retarget.blend`

내용:

- Rigify Human Metarig 생성.
- Motion Gen 52본 위치를 기준으로 metarig 주요 본 위치를 정렬.
- Rigify Generate 실행.

검증:

- Metarig bone count: 159
- aligned bone count: 52
- Generated Rig:
  - object: `MotionGen_Rigify_Rig`
  - bone count: 706
  - pose bone count: 706

판정:

- Rigify 리그 생성 자체는 성공.

### 3. Rigify FK control bake

생성 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\motion-gen_test_rigify_retarget_baked.blend`

내용:

- Motion Gen 원본 액션을 Rigify FK 컨트롤에 bake.
- Bake action: `MotionGen_Baked_To_Rigify_FK`
- Frame range: `1..90`
- mapped control count: 20
- inserted rotation keys: 1,800

문제:

- 화면 확인 결과 Rigify 변환 품질이 실패에 가깝다.
- NAVI 기본형 캐릭터에 적용했을 때 보였던 문제와 유사하게, 리그/메쉬/컨트롤 위치가 서로 맞지 않고 과도하게 분리되거나 꼬인다.

원인 추정:

- Motion Gen 리그와 Rigify 리그의 rest pose, bone roll, 축 방향이 다르다.
- 단순 world rotation delta 방식은 Rigify control rig에 맞지 않는다.
- Rigify는 deform bone, ORG bone, MCH bone, control bone 구조가 복잡해서 단순 FK 컨트롤 매핑만으로는 충분하지 않다.
- Motion Gen의 skeleton proportion과 Rigify generated rig proportion이 완전히 같지 않다.

판정:

- Rigify 생성은 성공.
- Rigify 애니메이션 변환은 실패.

## 현재까지의 핵심 결론

1. Motion Gen 결과는 SMPL/Motion Gen 계열 리그 기준이다.
2. Ho/NAVI 리그는 본 이름 일부가 대응되지만, rest pose와 bone roll이 달라 단순 이름 매핑으로는 충분하지 않다.
3. Cascadeur의 `import_animation()`은 이번 FBX들을 기존 Ho `.casc`에 애니메이션으로 적용하지 못했다.
4. base `.casc`에 프레임을 미리 생성해도 `import_animation()` 결과는 바뀌지 않았다.
5. 메쉬 포함 리타겟 FBX는 Cascadeur에서 메쉬/스킨이 깨진다.
6. animation-only FBX는 메쉬 문제는 피하지만, Cascadeur 기존 `.casc`에 자동 적용되지 않았다.
7. Rigify 리그 생성은 가능하지만, Motion Gen 애니메이션을 Rigify 컨트롤에 직접 굽는 방식은 품질 실패다.
8. 현재까지 자동화 경로 중 “바로 사용 가능한 NAVI/Cascadeur 애니메이션”은 나오지 않았다.

## 남은 유효 산출물

다음 파일들은 후속 분석용으로 유효하다.

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\D-NonCombat_Test_MotionGen_Retargeted_ANIM_ONLY.fbx`
  - 메쉬 없는 애니메이션 전용 FBX.
  - Cascadeur import는 실패했지만, FBX 애니메이션 데이터 자체는 있다.

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\motion-gen_test_rigify_retarget.blend`
  - Motion Gen 기준으로 생성한 Rigify 리그 포함.
  - 리그 생성 구조 분석용.

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\motion-gen_test_rigify_retarget_baked.blend`
  - Rigify FK bake 실패 사례.
  - bone roll/rest pose 문제 분석용.

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\Test_motiongen_to_ho_fullbody.cascadeur-keys.json`
  - Motion Gen FBX를 22개 Ho 본 기준으로 샘플링한 fullbody key 데이터.
  - Cascadeur 직접 주입 실험 재료.

## 권장하지 않는 경로

다음 경로는 현재 기준으로 중단하는 것이 좋다.

- Motion Gen FBX를 Cascadeur `import_animation()`으로 기존 Ho `.casc`에 바로 적용.
- Motion Gen 본 이름만 Ho 이름으로 바꿔 Cascadeur에 import.
- 메쉬 포함 리타겟 FBX를 Cascadeur에 씬으로 import.
- Motion Gen 데이터를 Rigify FK 컨트롤에 단순 world rotation delta로 bake.
- Cascadeur `global_position/global_rotation`에 직접 fullbody key를 주입.

## 다음 후보 경로

### 후보 1: Blender 안에서 NAVI deform skeleton에 정확히 bake

가장 현실적인 다음 경로는 Cascadeur를 우회하고 Blender에서 먼저 품질을 맞추는 것이다.

조건:

- `D-NonCombat_Test.fbx`의 deform skeleton만 사용한다.
- 컨트롤 리그나 보조 리그가 아니라 실제 skin deform 본에 bake한다.
- rest pose 보정 행렬을 본별로 계산한다.
- 가능하면 Copy Rotation constraint + offset 보정 + Visual Transform Bake를 사용한다.
- 결과를 Blender에서 먼저 눈으로 검증한다.

이 방식이 성공하면 그 다음에:

- Unreal용 FBX export
- Cascadeur 새 씬 import
- 혹은 Cascadeur에서 참고용 pose bake

를 검토한다.

### 후보 2: Retarget 전용 툴 사용

다음 중 하나를 검토할 수 있다.

- Rokoko Retargeter
- Auto-Rig Pro
- Blender native constraint 기반 retarget rig
- Mixamo/SMPL-to-Humanoid 변환 도구

목표는 “Motion Gen skeleton -> Ho/NAVI deform skeleton” 사이의 rest pose와 bone roll 차이를 자동/반자동으로 보정하는 것이다.

### 후보 3: Cascadeur에서는 최종 polish만 사용

현재 테스트 기준으로 Cascadeur는 Motion Gen 리타겟의 1차 변환 도구로 적합하지 않다.

권장 흐름:

1. Motion Gen prompt로 motion 생성.
2. Blender에서 NAVI skeleton으로 retarget.
3. Blender에서 mesh deformation 확인.
4. FBX export.
5. 필요할 때만 Cascadeur에서 새 씬으로 열어 수동 보정.

## 최종 판단

이번 R&D의 핵심 발견은 다음이다.

Motion Gen 애니메이션은 데이터 자체는 정상적으로 존재하지만, NAVI/Ho 캐릭터에 적용하려면 단순 FBX import나 이름 매핑이 아니라 rest pose, bone roll, deform skeleton 기준의 정교한 리타겟 단계가 필요하다.

Cascadeur의 기존 Ho `.casc`에 자동으로 애니메이션을 꽂는 방식은 현재까지 모두 실패했다.

Rigify도 컨트롤 리그 생성은 가능하지만 Motion Gen 애니메이션 변환 품질은 실패했다. Rigify는 이번 문제의 직접 해결책이라기보다, 리그 구조와 매핑 문제를 더 드러내는 테스트였다.

따라서 다음 단계는 Cascadeur/Rigify 자동 변환이 아니라 Blender에서 NAVI deform skeleton 기준의 retarget bake를 다시 설계하는 것이 맞다.
