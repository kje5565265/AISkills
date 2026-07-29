# Cascadeur R&D Success Notes

> **R&D 트랙: 공유 (A·B 공통)**. [트랙 구분](../cascadeur-rnd-tracks.md)

> Record type: verified rules and reusable success patterns.

> 2026-06-19 current interpretation:
> The active success rules are the trajectory + AI Inbetweening + AutoPhysics rules below.
> Older PoseDatabase/index-era sections remain as historical context only when another document explicitly references them.
> Do not use old fixed placement recipes, v38 key lists, or source frame suffixes as current production rules.

## 2026-06-19 Active Success Rules: trajectory + AI Inbetweening + AutoPhysics

The current successful generation pattern is not "copy a pose sequence and patch the numbers."
The current pattern is to give Cascadeur a sparse, physically meaningful scene that AI Inbetweening and AutoPhysics can solve.

### Responsibility split

```text
UE/GASP trajectory:
  Provides COM path, movement intent, and facing reference.

Pose / guide pose:
  Provides sparse full-body motion anchors.
  Source frame numbers are provenance only, not timing rules.

COM position:
  Owns the movement path.
  Do not replace it with PoseDatabase COM positions.

COM rotation:
  Owns facing.
  Do not key pelvis as the facing/movement driver.

AI Inbetweening:
  Fills the motion between sparse anchors.

AutoPhysics:
  Final physical settle, not a magic fix for wrong guide poses.
```

### Current success criteria

A generated CASC can be promoted to success only when both checks pass:

- Numeric checks: COM path, root delta, key counts, foot/ball height, plant drift, foot spacing, loop seam or trajectory delta.
- Visual/motion checks: the motion reads as the intended action in Cascadeur/UE, including foot role, pelvis/torso balance, facing, and weapon/arm behavior.

If numeric checks pass but the motion intent is wrong, the result is not a success.
Example: the 2026-06-19 procedural strafe v8 test had better foot-span/ball-Y numbers than v9/v10, but visual review showed it did not read as strafe. It must be treated as a failed guide-pose attempt, not as a success reference.

### Current reusable rules

- Work from actual UE/GASP AnimSequence trajectory or animator source motion.
- Analyze motion pattern before creating guide poses.
- Use sparse contract frames; do not key every UE sample frame.
- Use `ue_world_xy` when the generated result must match the original UE preview trajectory.
- Use `initial_facing_relative` only for explicit relative-movement reinterpretation, not as a default.
- Keep pose shape separate from COM/facing.
- Do not key pelvis as the movement controller.
- Do not use pelvis-key deletion as a normal fix.
- Use AutoPhysics only after the sparse scene and AI sections are correctly set up.
- Verify final files in `C:\UE5\AnimAutomation`, not a Codex worktree copy.

### Relationship to generation mistake guard

`docs/cascadeur-rnd/cascadeur-generation-mistake-guard.md` is the prevention checklist for these success rules.
If success-notes and the guard appear to conflict, the current active interpretation is:

```text
success-notes = what is reusable after verification
generation-mistake-guard = what must not be violated while generating
```

The guard is allowed to be stricter than success-notes.
Success-notes must not promote anything the guard marks as unsafe or visually failed.

## Legacy Context Below

The older sections below are preserved only because fail/history documents still reference some of their dated entries.
They are not the active production recipe unless a newer section explicitly re-promotes a rule.

> 2026-06-12 현재 해석:
> 이 문서에는 성공 규칙과 과거 성공 인접 실험이 함께 들어 있다.
> 섹션끼리 충돌해 보이면 아래 정책 정리를 현재 해석으로 본다.

## 2026-06-12 정책 정리: PoseDatabase COM 정규화

`PoseDatabase` COM 처리는 두 경우를 구분한다.

금지:

- 기존 source pose `.casc`를 열어서 사후에 `Center of mass` X/Z를 직접 수정하지 않는다.
- 이 방식은 2026-06-04 테스트에서 pelvis/local pose 평가를 오염시켰고 실패 접근으로 기록한다.

허용 / 검증:

- bake 스크립트가 새 PoseDatabase pose를 저장하기 전에 `Center of mass` X/Z를 정규화하는 것은 허용한다.
- 이 bake-time 경로에서는 스크립트가 pose를 저장하고, Cascadeur update/evaluation을 기대 순서로 실행하며, 최종 애니메이션의 COM position은 여전히 transition/final-pass trajectory에서 받는다.
- 따라서 이것은 추출 후 기존 source pose 파일을 손으로 패치하는 것과 다르다.

현재 규칙:

- `PoseDatabase`는 재사용 가능한 pose shape와 pose metadata를 보관한다.
- `PoseDatabase` COM X/Z는 최종 로코모션 위치를 결정하지 않는다.
- 최종 COM position은 transition/generation final pass에서 온다.
- 최종 COM rotation은 rotation policy pass에서 온다.

> Migration note: this document is historical R&D context. Legacy references such as `Scripts/AnimationPipeline/...` and `NaviLog/...` describe the old Proto_NAVI layout. In AnimAutomation, use `Scripts/Cascadeur/...`, `Local/Logs`, `Local/Plans`, and `Local/Dumps` for new work.


## 2026-06-04 Transition 데이터 기반 L CASC 생성 전체 파이프라인 상세

### 검증 결론

`MH_M_Neutral_Walk_Reface_Start_F_L_090` transition 데이터와 PoseDatabase를 사용해 L 방향 CASC를 자동 생성하는 파이프라인은 성공으로 본다.

성공 기준 파일:

```text
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_PosePolicyFinal_v9.casc
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_TestNormalPose_v1.casc
```

`test_normal` 검증에서 PoseDatabase의 `Center of mass` X/Z를 0으로 정규화해도 최종 L 애니메이션 결과가 기존 v9와 동일하게 정상 생성되는 것을 확인했다. 이로써 다음 책임 분리가 맞다는 것이 검증되었다.

```text
PoseDatabase:
  포즈의 local transform shape를 제공한다.
  COM X/Z 위치는 최종 애니메이션 위치를 결정하지 않는다.

Transition data:
  최종 COM position trajectory를 제공한다.
  최종 이동 방향과 facing 기준을 제공한다.

COM rotation policy:
  pose가 이미 방향을 포함하는지, forward 기준 pose인지에 따라 별도 pass에서 결정한다.
```

### 입력 데이터

```text
Transition 분석 데이터:
.\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Reface_Start_F_L_090.motion-analysis.json

Pose placement plan:
.\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_L_090.weighted-pelvis-priority-plan.json

Base scene:
.\private_defaultFiles\Ho_BasePose_Final_002.casc

기존 PoseDatabase:
.\Cascadeur_PoseDatabase

COM X/Z 정규화 테스트 PoseDatabase:
.\Cascadeur_PoseDatabase\test_normal
```

### 최종 실행 러너

검증된 기본 v9 러너:

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/run_create_reface_fl90_from_ue_pose_policy_final_v9.py
```

핵심 경로:

```python
PLAN_JSON = os.path.join(
	PROJECT_ROOT,
	r"NaviLog\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_L_090.weighted-pelvis-priority-plan.json",
)
MOTION_ANALYSIS_JSON = os.path.join(
	r".\UE_Sequence_Trajectory",
	"MH_M_Neutral_Walk_Reface_Start_F_L_090.motion-analysis.json",
)
BASE_CASC = r".\private_defaultFiles\Ho_BasePose_Final_002.casc"
FORWARD_REFERENCE_POSE_CASC = r".\Cascadeur_PoseDatabase\forward_walk_loop_left_contact_f030.casc"
WORK_CASC = os.path.join(AUTO_RESULT_DIR, "Reface_FL90_FromUE_PosePolicy_Work_v9.casc")
COM_POS_CASC = os.path.join(AUTO_RESULT_DIR, "Reface_FL90_FromUE_PosePolicy_ComPos_v9.casc")
OUTPUT_CASC = os.path.join(AUTO_RESULT_DIR, "Reface_FL90_FromUE_PosePolicyFinal_v9.casc")
```

실행 순서:

```python
os.environ["NAVI_CASCADEUR_INPUT_CASC"] = BASE_CASC
os.environ["NAVI_POSE_PLACEMENT_PLAN_JSON"] = PLAN_JSON
os.environ["NAVI_MOTION_ANALYSIS_JSON"] = MOTION_ANALYSIS_JSON
os.environ["NAVI_CASCADEUR_OUTPUT_CASC"] = WORK_CASC
os.environ["NAVI_CASCADEUR_POSE_APPLY_MODE"] = "pure_skeleton"
os.environ["NAVI_CASCADEUR_POSE_KEY_ORDER_MODE"] = "keys_then_inbetween"
os.environ["NAVI_CASCADEUR_INTERPOLATION_MODE"] = "mixed_body_ai_arms_bezier"
os.environ["NAVI_CASCADEUR_POSITION_CONVERSION_MODE"] = "initial_facing_relative"
_exec_script(os.path.join(SCRIPT_DIR, "create_casc_from_pose_placement_plan.py"))

os.environ["NAVI_CASCADEUR_INPUT_CASC"] = WORK_CASC
os.environ["NAVI_CASCADEUR_OUTPUT_CASC"] = COM_POS_CASC
_exec_script(os.path.join(SCRIPT_DIR, "patch_com_trajectory_final_pass.py"))

os.environ["NAVI_CASCADEUR_INPUT_CASC"] = COM_POS_CASC
os.environ["NAVI_CASCADEUR_OUTPUT_CASC"] = OUTPUT_CASC
os.environ["NAVI_CASCADEUR_FORWARD_REFERENCE_POSE_CASC"] = FORWARD_REFERENCE_POSE_CASC
_exec_script(os.path.join(SCRIPT_DIR, "patch_com_rotation_by_pose_policy.py"))
```

`Cascadeur_Auto_Result`에는 최종 `OUTPUT_CASC`만 남긴다. `WORK_CASC`와 `COM_POS_CASC`는 단계별 검증을 위해 실행 중에는 만들지만, `OUTPUT_CASC`가 정상 저장된 뒤 runner에서 즉시 삭제한다. 최종 저장 실패 시에는 원인 분석을 위해 중간 파일을 보존한다.

### 1단계: Pose local transform 적용

사용 스크립트:

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/create_casc_from_pose_placement_plan.py
```

목적:

```text
Base scene을 복사해 Work CASC를 만든다.
Placement plan의 각 frame에 PoseDatabase pose local transform을 넣는다.
이 단계에서는 최종 COM position을 확정하지 않는다.
```

Pose 적용 대상은 `NAVI_CASCADEUR_POSE_APPLY_MODE=pure_skeleton` 기준으로 제한한다.

적용 대상:

```python
PURE_POSE_PREFIXES = (
	"pelvis",
	"spine_",
	"neck_",
	"head",
	"clavicle_",
	"upperarm_",
	"lowerarm_",
	"hand_",
	"thumb_",
	"index_",
	"middle_",
	"ring_",
	"pinky_",
	"thigh_",
	"calf_",
	"foot_",
	"ball_",
	"toe_",
)
```

제외 대상:

```python
if lower_name in {"root", "center of mass"}:
	return False
if lower_name.startswith(("ik_", "fk_", "rig", "auto_", "edgeview_", "weapon_", "katana_")):
	return False
if "additionalpoint" in lower_name or "trajectory" in lower_name:
	return False
if "<->" in lower_name or "_limbdir_" in lower_name:
	return False
for token in ("_mesh", " mesh", "geometry", "lod", "hair", "cloth"):
	if token in lower_name:
		return False
```

중요 결론:

```text
PoseDatabase에서 root와 Center of mass는 pose local transform 복사 대상이 아니다.
PoseDatabase의 COM position을 그대로 가져오면 transition trajectory와 충돌한다.
```

Pose local transform 수집:

```python
for key, data_node in (
	("local_pos", node.local_pos_data),
	("local_rot", node.local_rot_data),
	("local_scale", node.local_scale_data),
):
	if data_node is None:
		continue
	object_values[key] = _copy_value(data_node.value(POSE_SOURCE_FRAME))
```

Pose local transform 적용:

```python
def _apply_pose_values(model, edit_scene, target_objects, pose_values, frame):
	updated_raw_ids = set()
	for name, object_values in pose_values.items():
		obj = target_objects.get(name)
		if obj is None:
			continue
		node = pycsc.TransformUpdate(obj, edit_scene)
		_key_transform_object(model, edit_scene, node, frame)
		for key, value in object_values.items():
			data_node = getattr(node, f"{key}_data", None)
			if data_node is None:
				continue
			data_node.set_value(value, frame)
			updated_raw_ids.add(data_node.raw_id)
	if updated_raw_ids:
		edit_scene.su.handle.run_update(updated_raw_ids, frame)
```

핵심은 `local_pos`, `local_rot`, `local_scale`만 복사한다는 점이다. 이 값은 포즈의 상대 형태를 표현하고, 최종 월드 이동은 여기서 결정하지 않는다.

### 2단계: COM position trajectory final pass

사용 스크립트:

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/patch_com_trajectory_final_pass.py
```

목적:

```text
Pose 적용 이후 Work CASC의 Center of mass position을 transition 데이터 기준으로 다시 넣는다.
PoseDatabase COM position은 사용하지 않는다.
```

Transition root position을 Cascadeur offset으로 변환:

```python
def _ue_position_to_cascadeur_offset(position, initial_facing_yaw_degrees):
	ue_x = float(position[0])
	ue_y = float(position[1])
	if POSITION_CONVERSION_MODE == "initial_facing_relative":
		facing_radians = math.radians(float(initial_facing_yaw_degrees))
		left = -ue_x * math.cos(facing_radians) + ue_y * math.sin(facing_radians)
		forward = ue_x * math.sin(facing_radians) + ue_y * math.cos(facing_radians)
		return np.array([left, 0.0, forward], dtype=np.float32)
	return np.array([ue_x, 0.0, ue_y], dtype=np.float32)
```

COM transform 적용:

```python
base_pos = _value_vec(pos_node, START_FRAME)
base_rot = rot_node.value(START_FRAME)
first_sample = samples_by_frame.get(START_FRAME) or samples_by_frame[min(samples_by_frame.keys())]
initial_facing_yaw = float(first_sample["root"].get("yawDeg", 0.0))

for frame in target_frames:
	sample = samples_by_frame.get(frame)
	if sample is None:
		continue
	root = sample["root"]
	position = root["position"]
	target_pos = base_pos + _ue_position_to_cascadeur_offset(position, initial_facing_yaw)
	target_rot = _yaw_y_rotation(
		_ue_yaw_to_cascadeur_relative_yaw_radians(root.get("yawDeg", 0.0), initial_facing_yaw)
	) * base_rot
	_key_transform_object(model, edit_scene, com_node, frame)
	pos_node.set_value(target_pos, frame)
	rot_node.set_value(target_rot, frame)
	edit_scene.su.handle.run_update({pos_node.raw_id, rot_node.raw_id}, frame)
```

중요한 점:

```text
이 pass는 COM position을 transition trajectory 기준으로 고정하는 단계다.
run_update를 frame마다 호출해야 Cascadeur solver가 새 COM transform을 실제 리그에 반영한다.
이 pass에서 rotation도 임시로 transition yaw 기준으로 들어가지만, 최종 rotation은 다음 policy pass에서 다시 확정한다.
```

### 3단계: COM rotation policy final pass

사용 스크립트:

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/patch_com_rotation_by_pose_policy.py
```

목적:

```text
COM position은 2단계 결과를 유지한다.
COM rotation만 placement별 pose policy에 따라 다시 쓴다.
```

기본 policy:

```python
def _rotation_policy(placement):
	explicit_policy = placement.get("rotationPolicy")
	if explicit_policy:
		return str(explicit_policy)

	pose_id = str(placement.get("poseId", ""))
	if pose_id.startswith("redirect_"):
		return "baked_direction"
	if pose_id.startswith("forward_walk_loop_"):
		return "apply_target_yaw_from_forward_reference"
	return "keep_trajectory"
```

정책 의미:

```text
baked_direction:
  pose 자체가 이미 target direction을 포함한다.
  redirect_ll_* 계열이 여기에 해당한다.
  COM rotation = source pose COM rotation
  targetRootYaw를 더하지 않는다.

apply_target_yaw_from_forward_reference:
  forward 기준 locomotion pose를 transition target direction으로 돌려야 한다.
  forward_walk_loop_* 계열이 여기에 해당한다.
  COM rotation = yaw(targetRootYaw) * forward_reference_rotation

keep_trajectory:
  명시 정책이 없는 pose의 fallback이다.
  2단계 COM trajectory pass의 rotation을 유지한다.
```

Rotation 적용:

```python
for placement in placements:
	policy = _rotation_policy(placement)
	if policy == "keep_trajectory":
		continue
	frame = int(placement["frame"])
	if policy == "baked_direction":
		pose_path = placement["posePath"].replace("\\", "/")
		target_rot = baked_pose_rotations[pose_path]
	elif policy == "apply_target_yaw_from_forward_reference":
		target_yaw = float(placement.get("target", {}).get("targetRootYaw", 0.0))
		target_rot = _yaw_y_rotation(target_yaw) * forward_reference_rotation

	_key_transform_object(model, edit_scene, com_node, frame)
	rot_node.set_value(target_rot, frame)
	edit_scene.su.handle.run_update({rot_node.raw_id}, frame)
```

검증된 counts:

```text
[ComRotPosePolicy] done placements=18 counts={'baked_direction': 5, 'apply_target_yaw_from_forward_reference': 13}
```

### 4단계: test_normal PoseDatabase 검증

사용 스크립트:

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/run_create_reface_fl90_from_test_normal_pose_database_v1.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/normalize_pose_database_com.py
```

목적:

```text
L 생성에 사용된 PoseDatabase pose들의 Center of mass X/Z를 0으로 정규화한다.
정규화한 pose만 사용해 같은 transition 데이터로 L CASC를 다시 만든다.
결과가 v9와 동일하게 정상이라면 PoseDatabase COM X/Z는 최종 위치와 분리 가능하다고 판단한다.
```

정규화 실행 환경:

```python
os.environ["NAVI_CASCADEUR_INPUT_CASC"] = pose_path
os.environ["NAVI_CASCADEUR_OUTPUT_CASC"] = output_path
os.environ["NAVI_CASCADEUR_TARGET_FRAME"] = "0"
os.environ["NAVI_CASCADEUR_COM_X"] = "0.0"
os.environ["NAVI_CASCADEUR_COM_Z"] = "0.0"
os.environ["NAVI_CASCADEUR_NORMALIZE_COM_ROTATION"] = "0"
os.environ["NAVI_CASCADEUR_RUN_UPDATE"] = "1"
_exec_script(os.path.join(SCRIPT_DIR, "normalize_pose_database_com.py"))
```

정규화 스크립트의 transform 적용:

```python
before_pos = np.array(pos_node.value(TARGET_FRAME), dtype=np.float32)
target_pos = np.array([TARGET_X, float(before_pos[1]), TARGET_Z], dtype=np.float32)

_key_transform_object(model, edit_scene, com_node, TARGET_FRAME)
pos_node.set_value(target_pos, TARGET_FRAME)
if NORMALIZE_ROTATION:
	target_rot = Rotation.from_quaternion(Quaternion(1.0, 0.0, 0.0, 0.0))
	rot_node.set_value(target_rot, TARGET_FRAME)
if RUN_UPDATE:
	updated_raw_ids = {pos_node.raw_id}
	if NORMALIZE_ROTATION:
		updated_raw_ids.add(rot_node.raw_id)
	edit_scene.su.handle.run_update(updated_raw_ids, TARGET_FRAME)
```

이번 검증에서는 `NAVI_CASCADEUR_NORMALIZE_COM_ROTATION=0`이므로 COM rotation은 유지한다.

정규화 결과:

```text
test_normal 생성 파일 수: 11

after_pos=(-0.000,90.880,0.000)
after_pos=(0.000,91.216,0.000)
after_pos=(-0.000,92.932,0.000)
after_pos=(-0.000,93.506,0.000)
after_pos=(-0.000,91.644,0.000)
after_pos=(-0.000,91.212,0.000)
after_pos=(-0.000,90.325,0.000)
after_pos=(0.000,91.005,0.000)
after_pos=(0.000,89.882,0.000)
after_pos=(0.000,90.660,-0.000)
after_pos=(0.000,87.227,-0.000)
```

정규화 포즈 기반 결과:

```text
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_TestNormalPose_v1.casc
```

사용자 확인 결과:

```text
test_normal 폴더 안의 pose들은 COM X/Z가 0으로 정상 정리되어 있다.
Reface_FL90_FromUE_TestNormalPose_v1.casc는 기존 성공 결과와 동일하게 정상으로 보인다.
```

### Transform 정보 적용 원칙

최종 파이프라인의 transform 책임 분리는 다음과 같다.

```text
Skeleton local transform:
  create_casc_from_pose_placement_plan.py
  PoseDatabase에서 pure skeleton local_pos/local_rot/local_scale를 복사한다.
  root, Center of mass, helper, trajectory, mesh, weapon/katana helper는 제외한다.

COM position:
  patch_com_trajectory_final_pass.py
  transition motion-analysis root.position을 Cascadeur 좌표로 변환해 넣는다.
  PoseDatabase의 COM position은 최종 결과에 사용하지 않는다.

COM rotation:
  patch_com_rotation_by_pose_policy.py
  redirect_*는 source pose COM rotation을 그대로 쓴다.
  forward_walk_loop_*는 forward reference COM rotation에 targetRootYaw를 곱한다.
```

수학적으로는 다음과 같이 해석한다.

```text
finalComPosition = baseComPosition + transitionRootPositionConvertedToCascadeur

finalComRotation =
  if baked_direction:
    sourcePoseComRotation
  if apply_target_yaw_from_forward_reference:
    yaw(targetRootYaw) * forwardReferenceComRotation
```

일반화하면:

```text
finalComRotation = yaw(targetFacingYaw - sourcePoseFacingYaw) * sourcePoseComRotation
```

이번 구현에서는 이 일반식을 poseId prefix 기반 policy로 단순화했다.

### PoseDatabase 베이크 단계 기본 정책

이번 검증을 기준으로 새 PoseDatabase를 뽑을 때 다음 정책을 기본값으로 적용한다. `bake_pose_database_from_casc_frame.py`와 `bake_redirect_pose_database.py`는 저장 직전 `Center of mass`의 X/Z를 0으로 정규화하고, Y와 rotation은 원본 pose 값을 유지한다.

```text
PoseDatabase 저장 시:
  Center of mass X = 0
  Center of mass Z = 0
  Center of mass Y = source pose 높이 유지
  Center of mass rotation = source pose rotation 유지

최종 CASC 생성 시:
  COM position은 transition final pass에서 다시 넣는다.
  COM rotation은 rotation policy final pass에서 다시 넣는다.
```

이 정책을 쓰면 PoseDatabase 파일을 열었을 때 포즈가 중앙 근처에 모여 관리하기 쉽고, 동시에 최종 애니메이션의 이동 경로는 transition 데이터가 계속 결정한다.

관련 베이크 옵션:

```text
NAVI_CASCADEUR_NORMALIZE_COM_XZ=1  기본값. COM X/Z 정규화 사용
NAVI_CASCADEUR_COM_X=0.0
NAVI_CASCADEUR_COM_Z=0.0
```

기존 위치를 그대로 보존해야 하는 비교 실험에서는 `NAVI_CASCADEUR_NORMALIZE_COM_XZ=0`으로 끌 수 있다.

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-05-12 | Codex | Cascadeur 자동화 R&D 성공 결과 및 재사용 가능한 제작 규칙 통합 문서 신설 |
| 2026-05-29 | 김재우 / Codex | R&D 폴더의 자동화 가이드 내용을 흡수하고 검증된 자동화 규칙 단일 문서로 정리 |

## 목적

이 문서는 Cascadeur 자동화 R&D 중 검증이 끝났고 다음 작업에서 재사용할 수 있는 제작 규칙을 기록한다.
R&D 폴더 안의 기존 자동화 가이드 내용은 이 문서로 흡수한다. 디자이너 또는 외부 작업자용 절차는 `docs/animation/cascadeur-use-guides/` 아래 전용 가이드에 작성한다.

실패와 시행착오는 `cascadeur-rnd-fail-notes.md`, 앞으로의 계획은 `../cascadeur-rnd/cascadeur-rnd-plan.md`에 기록한다.

## 승격 기준

Success Notes에 남기는 항목은 다음 조건을 만족해야 한다.

- 실제 `.casc` 또는 UE AnimSequence 산출물이 있다.
- 사용자가 시각적으로 결과를 확인했거나, 로그 검증으로 구조가 확인되었다.
- 같은 작업에서 반복 적용할 수 있는 규칙이 있다.
- 실패한 접근과 구분되는 이유가 명확하다.

## 2026-05-29 Cascadeur 자동화 실전 규칙 흡수

이 항목은 R&D 폴더에 따로 있던 자동화 가이드의 검증된 내용을 흡수한 것이다. 이 문서는 팀 내부에서 Codex와 작업자가 다시 보며 같은 실수를 줄이기 위한 성공 규칙이며, 디자이너가 그대로 따라 할 사용 가이드는 `docs/animation/cascadeur-use-guides/`에 별도로 둔다.

### 적용 범위

- Cascadeur에서 만든 `.casc`를 UE AnimSequence로 되가져오는 작업 규칙
- 자유이동 Front 기준 모션에서 나머지 자유이동 7방향을 파생하는 작업 규칙
- Root Motion bake, FBX export, UE import 후처리 검증 규칙

자유이동 방향 파생은 기존에 검증된 Front 기준 방식으로 유지한다. 단, 스트레이프는 이동 방향과 facing 방향이 분리된 동작이므로 자유이동 파생 방식을 그대로 적용하지 않는다. 스트레이프 7방향은 애니메이터가 제공한 결과를 기준 소스로 사용한다.

### 채택 스크립트

| 용도 | 스크립트 |
|------|----------|
| pelvis 기반 root track bake | `bake_root_motion_from_pelvis.py` |
| UE import 후 AnimSequence 옵션 정리 | `finalize_imported_anim_sequence.py` |
| Cascadeur export부터 UE import까지 실행 | `run_cascadeur_to_ue_anim_pipeline.ps1` |
| 자유이동 Front 기준 방향 파생 | `create_direction_from_front_com.py` |
| Center of mass 오브젝트 확인 | `inspect_center_of_mass_objects.py` |

### Root Motion bake 기본값

현재 표준은 pelvis 이동을 root track에 bake하되 UE의 Root Motion 옵션은 켜지 않는 방식이다.

```text
BakePathMode=PathAware
IncludeZ=False
IncludeLateralSway=False
EnableRootMotion=False
ForceRootLock=False
```

결과적으로 root는 진행 방향 XY 이동만 가진다. root Z는 제외하고, pelvis의 상하 움직임과 좌우 보행 sway는 그대로 유지한다. UE에서는 Root Motion 추출을 켜지 않고 애니메이션 자체의 root track과 pelvis 움직임을 검증한다.

### PathAware bake 규칙

`PathAware`는 pelvis의 진행 경로를 기준으로 forward 이동 성분을 root에 굽고, 보행 sway는 pelvis에 남기는 방식이다.

| 항목 | 처리 |
|------|------|
| 진행 방향 XY 이동 | root에 bake |
| pelvis lateral sway | pelvis에 유지 |
| pelvis Z 움직임 | pelvis에 유지 |
| root Z | 제외 |
| UE Root Motion 옵션 | 비활성 |

검증 기준은 root delta가 UE/Cascadeur에서 기대한 이동량과 맞고, pelvis loop seam이 1cm 이하로 유지되는 것이다.

### 자유이동 방향 파생 규칙

자유이동 8방향 제작에서는 Front 기준 `.casc`를 복사한 뒤 Center of mass 목표 이동 방향을 바꿔 나머지 방향을 만든다. 이 방식은 전체 애니메이션을 단순 회전시키는 방식이 아니라, 최종 프레임의 Center of mass transform을 목표 방향으로 수정해 Cascadeur가 경로를 다시 풀도록 하는 방식이다.

Center of mass 대상 오브젝트:

```text
with_behaviour="CenterOfMass"
Name: Center of mass
Type: CenterOfMass
```

방향 매핑:

```text
Left = +90
Right = -90
Back = 180
```

초기 테스트에서는 Left/Right 부호를 반대로 적용해 방향이 뒤집힌 문제가 있었다. 이후 기준은 위 매핑으로 고정한다. 한 방향을 만든 뒤 Cascadeur 결과를 저장하고, 그 결과 확인이 끝난 다음 다음 방향을 만든다.

### UE import 검증 기준

UE로 가져온 AnimSequence는 아래 기준으로 검증한다.

```text
Skeleton: /Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final
Preview Mesh: /Game/MetaHumans/Ho_20260406/SKM_Ho_Body_Final
EnableRootMotion=False
ForceRootLock=False
```

검증할 항목:

- root delta가 의도한 이동 방향과 거리로 들어왔는지 확인한다.
- pelvis delta가 과도하게 root로 빨려 들어가지 않았는지 확인한다.
- loop 애니메이션이면 시작/끝 pelvis 오차가 1cm 이하인지 확인한다.
- 발 접지와 무게중심이 방향 파생 후에도 무너지지 않았는지 확인한다.

### Cascadeur/FBX 주의사항

Cascadeur의 Root Motion 메뉴는 UE의 root motion track과 같은 의미가 아니다. 현재 파이프라인에서는 Cascadeur UI의 Root Motion 기능에 기대지 않고 Python으로 root track을 직접 만든 뒤 FBX로 내보낸다.

FBX export는 `export_fbx_scene`이 아니라 joint export 계열을 사용한다. `export_fbx_scene`은 현재 파이프라인에서 원하는 스켈레톤 애니메이션 export 결과를 안정적으로 주지 못했다.

Cascadeur Root Constraint는 공식 기능이지만 현재 표준은 아니다. 애니메이터는 pelvis 기반으로 작업하고, 자동화 단계에서 root track을 생성하는 방식을 표준으로 둔다.

## 2026-05-12 PoseDatabase S-curve section 유지형 AI interpolation

### 산출물

```text
.\Ho_PoseDb_SCurve_Forward_200f.casc
.\Ho_PoseDb_SCurve_Forward_200f_pose_only.casc
```

백업:

```text
.\Ho_PoseDb_SCurve_Forward_200f_before_clean_ai_20260512_112911.casc
```

### 확인된 규칙

PoseDatabase 기반 sparse key 애니메이션에서는 AI 인비트윈을 실행할 때 중간 key를 새로 생성하면 안 된다.
포즈 key와 section은 sparse하게 유지하고, 기존 section의 interpolation 타입만 AI로 변경한다.

정상 구조:

```text
section frames = 0,25,50,75,100,125,150,175,200
count_distribution=9:18
```

각 레이어는 9개 section만 가진다.
`0..175` section은 `interval.interpolation=AI`, 마지막 `200` section은 `STEP`으로 유지된다.

### 금지 방식

```text
ml.editable_animation.run(scene)
```

이 호출은 PoseDatabase S-curve 파일에서 중간 section을 대량 생성했다.

문제 구조:

```text
count_distribution=9:5,51:13
```

### 권장 절차

1. PoseDatabase 포즈를 목표 프레임에 삽입한 pose-only 파일을 만든다.
2. 포즈 전용 파일에서 section 분포를 확인한다.
3. 모든 레이어가 목표 포즈 프레임만 갖는지 확인한다.
4. section 개수를 유지한 채 `interval.interpolation`만 `Interpolation.AI`로 바꾼다.
5. 다시 section 분포를 확인한다.

검증 기준:

```text
count_distribution=9:18
```

### 사용한 검사 스크립트

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/inspect_cascadeur_layer_sections.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/set_ai_sections_save_casc.py
```

### 결론

사용자가 확인한 최종 결과에서 메시 어긋남이 사라졌고, 타임라인도 수동 작업처럼 깔끔한 보라색 section 형태로 유지되었다.
이 방식은 PoseDatabase 기반 S-curve 제작의 현재 성공 기준이다.

## 2026-05-11 PoseDatabase 평가 포즈 추출

### 산출물

```text
.\Cascadeur_PoseDatabase
```

핵심 스크립트:

```text
Scripts/AnimationPipeline/Cascadeur/Automation/bake_pose_database_from_casc_frame.py
```

### 확인된 규칙

Cascadeur 원본 `.casc`의 특정 프레임에서 화면에 보이는 최종 평가 포즈를 포즈 데이터베이스로 만들 때는, 단순히 타임라인 key 또는 layer section을 복사하지 않는다.

성공 방식:

1. 입력 `.casc`를 출력 파일로 복사한다.
2. 출력 파일을 연다.
3. `SOURCE_FRAME`에서 Transform의 local position, rotation, scale 값을 읽는다.
4. `TARGET_FRAME=0`에 직접 세팅한다.
5. `run_update` 후 0프레임 외 불필요한 키를 제거한다.
6. 주요 본의 global position을 원본 프레임과 추출 씬에서 비교한다.

### 결론

이 방식으로 만든 1프레임 포즈 파일은 사용자가 원본 포즈와 잘 맞는 것으로 확인했다.
PoseDatabase 자동생산 R&D의 기초 추출 방식으로 유지한다.

## 2026-05-08 8방향 직선 locomotion 생성

### 확인된 규칙

Front 원본을 기준으로 8방향 직선 locomotion을 만들 때는 애니메이션 전체를 회전시키지 않는다.
`Center of mass`의 시작/끝 또는 필요한 중간 key만 방향에 맞게 수정한다.

중요한 점:

- `ml.editable_animation.run(scene)`을 사용하지 않는다.
- 기존 타임라인의 보간 구조를 유지한다.
- 결과물은 사용자가 확인했을 때 수동 작업처럼 깔끔한 보라색 section 형태를 유지했다.

### 기준 스크립트

```text
Scripts/AnimationPipeline/Cascadeur/Automation/create_direction_from_front_com.py
Scripts/AnimationPipeline/Cascadeur/Automation/run_direction_variants_from_front.ps1
```

### 결론

8방향 직선 생성 방식은 PoseDatabase S-curve 문제를 진단할 때도 좋은 기준 사례가 되었다.
새 자동화가 타임라인을 불필요하게 쪼개는지 확인할 때 이 결과물을 비교 기준으로 사용한다.

## 2026-05-07 MetaHuman head/neck 안정화

### 문제

Back 방향 locomotion UE AnimSequence에서 `head`, `neck_01` 회전이 크게 튀었다.

### 성공 방식

Cascadeur에서는 root motion을 정상적으로 뽑고, head/neck 안정화는 UE AnimSequence 후처리에서 수행한다.

절차:

1. Cascadeur root motion bake
   - `MotionSourceName = Center of mass`
   - `BakePathMode = PathAware`
2. UE AnimSequence 후처리
   - 대상 본: `neck_01`, `neck_02`, `head`
   - 위치/스케일 키는 유지
   - 회전 키만 0프레임 값을 전 프레임에 적용

### 검증 결과

`Ho_FrontWalk_B` 최종본에서 다음을 확인했다.

- root: `x=0` 직선 유지, `y=-150.078` 이동
- `neck_01`: 0 / 20 / 30 / 60프레임 회전 동일
- `neck_02`: 0 / 20 / 30 / 60프레임 회전 동일
- `head`: 0 / 20 / 30 / 60프레임 회전 동일

### 결론

MetaHuman head/neck 안정화는 Cascadeur 단계에서 처리하지 않는다.
UE AnimSequence 후처리로 분리한다.

## 2026-05-12 PathAware root motion bake 프레임워크

### 문제

직선은 `Projected`, 곡선은 `FullPath`로 나누면 결과는 만들 수 있지만 root motion bake의 기준 프레임워크가 둘로 갈라진다.
직선과 곡선은 서로 다른 파이프라인이 아니라, 같은 경로 인식 root bake 안에서 보정 정책만 달라져야 한다.

### 성공 방식

`BakePathMode = PathAware`를 기본값으로 사용한다.

- 직선: `PathKeyFrames`가 시작/끝 2개이면 straight-line projection으로 처리한다.
- 곡선: `PathKeyFrames`가 3개 이상이면 `KeySpline` path projection으로 처리한다.
- 보행 좌우 흔들림은 root에 태우지 않고 pelvis/포즈에 남긴다.
- `Center of mass`를 motion source로 사용한다.

### 검증 결과

직선 테스트:

```text
Input: Ho_FrontWalk_root_L.casc
Output: /Game/_Test/Cascadeur/Ho/Ho_FrontWalk_root_L_PathAware
PathAware resolved to straight-line projection.
root delta: x=150.078, y=0.000, z=0.000
pelvis delta: x=-3.681, y=1.565, z=0.000
```

S-curve 테스트:

```text
Input: Ho_PoseDb_SCurve_Forward_200f.casc
Output: /Game/_Test/Cascadeur/Ho/Ho_PoseDb_SCurve_Forward_200f_PathAware
PathKeyFrames: 0,25,50,75,100,125,150,175,200
PathAware resolved to KeySpline path projection.
root delta: x=-0.000, y=620.000, z=-0.000
pelvis delta: x=1.777, y=1.092, z=0.512
```

### 결론

이후 Cascadeur root motion bake의 정상 프레임워크는 `PathAware`다.
`Projected`, `FullPath`, `KeySpline`은 별도 운영 기준이 아니라 `PathAware` 내부 구현 또는 예외적 진단 옵션으로 취급한다.

## 2026-05 곡선 locomotion sparse key 방식

### 확인된 규칙

곡선 이동은 프레임별 dense key로 만들지 않는다.
시작, 중간, 끝처럼 의미 있는 제어 프레임에만 key를 두고, `Center of mass` position / rotation을 조정한다.

성공 기준 파일:

```text
Ho_FrontWalk_DiagonalCurve_1MidKey
Ho_FrontWalk_root_DiagonalCurve_1MidKey_COMFullPath
Ho_FrontWalk_FollowCurveHook_1MidKey
Ho_FrontWalk_root_FollowCurveHook_1MidKey_COMFullPath
```

### 결론

곡선 이동은 이동 경로뿐 아니라 facing 의도를 함께 받아야 한다.
현재 성공 기준은 `FollowCurve`이며, strafe는 별도 pose key와 facing rotation 검증이 필요하다.

## 2026-06-01 Combat_Walk_F 기반 0~20 방향 전환 스타트 클립

### 검증 결과

`Combat_Walk_F.casc`를 긴 방향별 걷기 전체 애니메이션으로 변환하지 않고, 0~20프레임짜리 방향 전환 스타트 클립으로만 잘라내는 방식은 재사용 가능한 성공 규칙으로 남긴다.

성공한 절차:

1. 원본 `Combat_Walk_F.casc`를 방향별 결과 파일로 복사한다.
2. AI 인비트위닝을 새로 실행하지 않는다.
3. 20프레임의 `Center of mass` position/rotation만 목표 방향으로 변경한다.
4. `Center of mass` 변경분을 먼저 저장하고 파일을 다시 로드한다.
5. 재로드 이후 15프레임의 `Hand_R` 파셜 키를 목표 방향으로 먼저 회전 배치하고 저장한다.
6. 별도 실행 또는 충분한 재로드 이후 최종 평가된 14/16프레임 값을 기준으로 15프레임의 `Hand_R` 파셜 키를 80% 스무딩한다.
   - 성공 로그 기준 스무딩은 `(현재값 20%) + (14/16 평균값 80%)`로 적용해 15프레임이 튀는 정도를 줄였다.
   - 14/16 평균값을 바로 100%로 꽂거나, `Hand_R` 목표 방향 회전 없이 스무딩만 적용하면 어제 성공한 결과와 다르다.
7. 21~160프레임 키를 제거하고 타임라인 범위를 0~20으로 줄인다.

방향 매핑:

```text
Left = +90
Right = -90
Back = 180
```

검증된 결과물:

```text
.\Cascadeur_Auto_Result\Combat_Walk_L.casc
.\Cascadeur_Auto_Result\Combat_Walk_R.casc
.\Cascadeur_Auto_Result\Combat_Walk_B.casc
```

검증 기준:

- 주요 레이어는 0, 20프레임 키만 유지한다.
- `Hand_R` 레이어는 원본 파셜 보정용 15프레임 키를 유지한다.
- `Weapon_L/R` 레이어는 원본처럼 0프레임 키만 유지한다.
- 20프레임 COM 값이 각 방향으로 저장되어야 한다.

### 2026-06-02 보강: 특정 파셜 키 1개 보정 후 스무딩

0~20프레임 방향 전환 클립에서는 모든 중간 키를 새로 만들 필요가 없다.
검증된 방식은 `Center of mass` 목표 방향 수정 후, 문제가 되는 authored partial key 1개만 방향에 맞게 먼저 재배치하고 저장한 뒤 스무딩하는 것이다.

`Combat_Walk_L/R/B` 재생성 테스트에서 공통으로 적용한 성공 절차:

1. `Center of mass` 20프레임을 목표 방향으로 변경한다.
2. 결과를 저장하고 다시 연다.
3. 15프레임의 `Hand_R` 파셜 키만 목표 방향으로 회전 배치한다.
4. 다시 저장한다.
5. 별도 실행으로 14/16프레임 최종 평가값을 읽고, 15프레임 `Hand_R`를 80% 스무딩한다.

스무딩 공식:

```text
smoothed_15F = current_15F * 0.20 + average(14F, 16F) * 0.80
```

검증 로그 예시:

```text
Combat_Walk_L hand_MainPoint_r jump 0.600 -> 0.120
Combat_Walk_R hand_MainPoint_r jump 1.330 -> 0.266
Combat_Walk_B hand_MainPoint_r jump 1.461 -> 0.292
```

주의할 점:

- `Hand_R`를 목표 방향으로 먼저 회전하지 않고 14/16 평균 스무딩만 적용하면 같은 결과가 나오지 않는다.
- 같은 Cascadeur 실행 안에서 연속 저장/재로드까지 모두 처리하면 일부 손 보정값이 최종 파일에 기대대로 남지 않을 수 있다.
- 안정 검증된 방식은 COM 저장 이후 `Hand_R` 회전 보정과 스무딩을 분리 실행하는 절차다.

### 결론

자유 이동용 8방향 걷기는 긴 방향별 걷기 전체를 새로 만들 필요가 없다.
전진 장거리 걷기 원본 1개와, 나머지 방향별 0~20프레임 회전 진입 클립을 조합하는 쪽이 현재 R&D 기준으로 더 안정적이다.

## 2026-06-02 PoseDatabase 순수 포즈 적용 규칙

### 검증 결과

`MH_M_Neutral_Walk_Reface_Start_F_L_090_PoseDatabase_WeightedPelvis_Mixed.casc`의 60프레임에
`forward_walk_loop_left_contact_f030.casc` 포즈가 원본과 다르게 들어가는 문제가 있었다.

동일 파일을 복사한 뒤 60프레임에 `forward_walk_loop_left_contact_f030.casc`의 순수 본 계열 local transform만 다시 적용한
`MH_M_Neutral_Walk_Reface_Start_F_L_090_Frame60PurePose_v1.casc`는 사용자가 원본 포즈와 거의 같다고 확인했다.

비교 로그:

```text
NaviLog/compare_weighted_vs_frame60_pure_pose_v1.txt
```

핵심 차이:

```text
core_bone: local position / rotation 차이 발생
leg_bone: local rotation 차이 발생
arm_bone: local rotation 차이 발생
```

### 성공 규칙

PoseDatabase에서 포즈를 가져올 때는 `Center of mass`, `root`, trajectory/helper/auto posing/IK/FK control을 포즈 데이터로 복사하지 않는다.
포즈는 말 그대로 신체 포즈이므로, 다음 pure skeleton 계열의 local transform만 적용한다.

포함 대상:

```text
pelvis
spine_*
neck_*
head
clavicle_*
upperarm_*
lowerarm_*
hand_*
thumb_*
index_*
middle_*
ring_*
pinky_*
thigh_*
calf_*
foot_*
ball_*
toe_*
```

제외 대상:

```text
root
Center of mass
ik_*
fk_*
rig*
auto_*
EdgeView_*
weapon_* / katana_* (필요 시 별도 옵션으로만 처리)
trajectory*
AdditionalPoint*
*_LimbDir_*
<-> 관계 helper
mesh / geometry / lod / hair / cloth
```

### 작업 순서 원칙

UE 트랜지션 데이터는 `Center of mass` / root trajectory에만 사용한다.
PoseDatabase 포즈 적용은 pure skeleton local transform 적용으로 제한한다.

검증된 단일 프레임 테스트:

```text
Input:
  MH_M_Neutral_Walk_Reface_Start_F_L_090_PoseDatabase_WeightedPelvis_Mixed.casc
Pose:
  forward_walk_loop_left_contact_f030.casc
Frame:
  60
Output:
  MH_M_Neutral_Walk_Reface_Start_F_L_090_Frame60PurePose_v1.casc
Result:
  사용자가 원본 f030 포즈와 거의 동일하다고 확인
```
## 2026-06-02 PoseDatabase strict bone pose 적용 방향

### 검증 배경

`MH_M_Neutral_Walk_Reface_Start_F_L_090_Frame60PurePose_v1.casc` 단일 프레임 검증에서는
`forward_walk_loop_left_contact_f030.casc`의 포즈가 원본과 거의 동일하게 들어가는 것을 확인했다.

다만 이후 전체 애니메이션 생성 과정에서 같은 방식의 넓은 `pure skeleton` 복사를 반복 적용하자,
COM 재평가와 Cascadeur solver 평가가 서로 간섭하면서 60프레임 포즈가 다시 틀어졌다.

오늘 결론은 다음과 같다.

```text
포즈 선택 자체가 틀린 것이 아니라,
PoseDatabase에서 가져오는 transform 범위가 너무 넓으면 전체 애니메이션 평가에서 다시 깨질 수 있다.
```

### 채택할 방향

PoseDatabase에서 가져오는 데이터는 "포즈"라는 의미에 맞게 실제 본 계열 local transform으로 제한한다.

가져올 것:

```text
pelvis
spine / neck / head
clavicle / upperarm / lowerarm / hand
finger main bone
thigh / calf / foot / ball / toe main bone
```

가져오지 말 것:

```text
Center of mass
root
IK / FK / control
trajectory / helper / additional point
auto posing 관련 control
weapon / katana
Box / half / bulge / side_inn / side_out
pip / dip / palm / palmMid / slide
local_scale
```

### 60프레임 strict bone 테스트

`Reface_FL90.casc`의 60프레임에 `forward_walk_loop_left_contact_f030.casc`를 적용할 때,
기존 넓은 pure pose 방식은 388 objects / 1095 raw ids를 수정했다.

strict bone 방식은 보정/헬퍼 오브젝트와 scale을 제외해 다음 범위만 수정했다.

```text
Output:
  .\Cascadeur_Auto_Result\Reface_FL90_60Strict.casc

Log:
  NaviLog/patch_reface_fl90_frame60_strict_bone_pose.txt

Result:
  collected_pose_objects=75
  target_pose_objects=75
  applied_objects=75
  updated_raw_ids=150
```

이 방향은 아직 최종 성공 판정은 아니지만, 전체 애니메이션 생성 시 PoseDatabase 적용 범위를 줄이는 기본 방향으로 채택한다.
다음 세션에서는 이 strict bone pose 적용 후 COM이 흔들리는 원인을 이어서 확인한다.

## 2026-06-04 Reface_FL90 60프레임 포즈 적용 COM rotation 보정

### 검증 배경

`Reface_FL90.casc`의 60프레임에 `forward_walk_loop_left_contact_f030.casc` 포즈를 넣을 때,
순수 본 local pose와 COM position은 들어가지만 화면에서 보이는 최종 자세가 원하는 L 진행 방향과 맞지 않는 문제가 있었다.

수동 확인 과정에서 COM rotation만 조정하면 포즈가 정상에 가까워지는 것을 확인했고,
이에 따라 문제를 "포즈 데이터 미적용"이 아니라 "포즈 적용 후 COM global rotation 평가 기준 불일치"로 재분류했다.

### 실패한 접근

PoseDatabase 포즈 파일의 COM position을 직접 정규화하는 방식은 폐기했다.

```text
테스트:
  forward_walk_loop_left_contact_f030.casc의 COM X/Z를 0으로 정리하고 Y=90.880을 유지

결과:
  COM position은 저장됐지만 pelvis local position까지 크게 변했다.
  즉 PoseDatabase 소스 파일의 COM을 직접 수정하면 순수 본 local pose 자체가 오염된다.
```

따라서 PoseDatabase 파일의 COM을 원점화하거나 직접 고치는 방식은 사용하지 않는다.
포즈 소스 파일은 그대로 두고, 타겟 프레임의 최종 COM global rotation을 별도로 계산해 적용한다.

### 성공한 방식

성공 파일:

```text
.\Cascadeur_Auto_Result\Reface_FL90_60PurePose_ComRotFromF030_YawY_P90_v1.casc
```

적용 순서:

1. `Reface_FL90.casc`를 기준으로 60프레임에 `forward_walk_loop_left_contact_f030.casc`의 순수 본 local pose를 적용한다.
2. 포즈 데이터로는 `Center of mass`, `root`, helper, IK/FK, control, weapon 계열을 복사하지 않는다.
3. 60프레임 COM global rotation에는 `forward_walk_loop_left_contact_f030.casc` 0프레임의 COM global rotation을 가져온다.
4. 가져온 COM global rotation에 L 진행 방향 보정으로 Yaw +90도를 추가한다.
5. 이 조합을 적용한 결과 사용자가 원하는 L 방향 키포즈와 일치하는 것으로 확인했다.

검증 후보와 결과:

```text
Reface_FL90_60PurePose_ComRotFromF030_v1.casc
  f030 COM rotation만 적용한 기준 후보.
  포즈는 들어갔지만 L 진행 방향 회전이 부족했다.

Reface_FL90_60PurePose_ComRotFromF030_YawY_P45_v1.casc
  f030 COM rotation + Yaw +45도.
  기준 후보보다 개선됐지만 최종 목표 방향에는 부족했다.

Reface_FL90_60PurePose_ComRotFromF030_YawY_P90_v1.casc
  f030 COM rotation + Yaw +90도.
  사용자가 최종 원하는 L 진행 방향 포즈로 확인했다.
```

### 채택 규칙

Reface_FL90 계열에서 60프레임에 `forward_walk_loop_left_contact_f030.casc` 포즈를 넣어 L 진행 방향 키포즈를 만들 때는 다음 규칙을 사용한다.

```text
Target pose local transforms:
  forward_walk_loop_left_contact_f030.casc @0
  pure bone local position / rotation만 복사

Target COM position:
  타겟 씬의 기존 COM trajectory 기준을 유지

Target COM rotation:
  source pose COM global rotation
  + movement direction yaw correction

검증된 L 보정값:
  Yaw +90도
```

중요한 주의사항:

- COM transform은 local이 아니라 global 기준이다.
- COM의 X/Y/Z 또는 rotation을 수동으로 조작하면 다른 축이 같이 변하는 것처럼 보일 수 있다.
- COM은 단순 표시용 오브젝트가 아니며 Cascadeur 평가와 연결되어 있다.
- PoseDatabase 원본 포즈 파일의 COM을 직접 수정하지 않는다.
- 최종 포즈가 틀어져 보일 때는 순수 본 local pose 복사 실패보다 COM global rotation/facing yaw 기준을 먼저 확인한다.

### 관련 스크립트

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/patch_single_frame_pure_pose_preserve_com.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/copy_com_rotation_between_scenes.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/offset_com_rotation_yaw.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/run_copy_com_rot_reface_no_update_from_f030.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/run_create_reface_fl90_com_yaw_candidates.py
```

### 결론

이번 성공 케이스는 "PoseDatabase 포즈를 원하는 프레임에 넣는 것"과 "그 포즈가 타겟 진행 방향으로 정상 평가되도록 COM global rotation을 맞추는 것"을 분리해야 한다는 점을 확인했다.

`Reface_FL90_60PurePose_ComRotFromF030_YawY_P90_v1.casc`는 60프레임 L 진행 방향 포즈 적용의 현재 성공 기준 파일이다.

## 2026-06-04 PoseDatabase + Transition 데이터 기반 Reface_FL90 전체 생성 정책

### 검증 목표

단일 60프레임 포즈 삽입 성공 이후, `Ho_BasePose_Final_002.casc`에서 시작해 UE transition 데이터와 PoseDatabase placement plan만으로 Reface_FL90 전체 `.casc`를 다시 생성하는 것을 목표로 했다.

이 과정에서 단순히 `source pose COM rotation + targetRootYaw`를 모든 placement에 적용하면 안 된다는 점을 확인했다. 전체 plan에는 방향 의미가 다른 pose가 섞여 있기 때문이다.

성공 파일:

```text
.\Cascadeur_Auto_Result\Reface_FL90_FromUE_PosePolicyFinal_v9.casc
```

### 실패에서 확인한 문제

`Reface_FL90_FromUE_PoseYawFull_v1.casc`, `v2`, `v3` 계열에서는 60프레임 또는 forward 구간이 L 방향으로 정상 평가되지 않았다.

원인은 두 가지였다.

```text
1. COM position 생성 기준 문제
   PoseDatabase의 COM position을 쓰거나 base scene의 현재 COM position을 그대로 기준으로 삼으면,
   transition trajectory가 의도한 L 위치와 다르게 들어간다.

2. COM rotation 정책 문제
   모든 pose에 targetRootYaw를 더하면,
   이미 L 방향이 baked된 redirect_ll_* 포즈가 90도 과회전되어 Back 방향을 본다.
```

v8에서는 `redirect_ll_*`를 rotation 보정에서 제외해 방향 과회전은 사라졌지만, 10/15/20프레임에 COM rotation 평가가 어색하게 남았다. 이는 `baked_direction` 포즈에서도 COM rotation을 방치하면 안 되고, source pose의 COM rotation을 명시적으로 넣어야 한다는 근거가 되었다.

### 최종 채택 파이프라인

전체 생성 순서:

```text
1. Ho_BasePose_Final_002.casc에서 새 Work .casc 생성
2. UE motion analysis + pose placement plan으로 pose local transform 적용
3. COM position final pass 적용
   - PoseDatabase COM position은 사용하지 않음
   - transition trajectory 기준으로 생성
   - initial_facing_relative 모드 사용
4. pose rotation policy 기반 COM rotation pass 적용
5. 저장
```

핵심 분리:

```text
Pose local transform:
  PoseDatabase에서 복사한다.

COM position:
  PoseDatabase에서 복사하지 않는다.
  transition trajectory가 만든다.

COM rotation:
  pose의 방향 의미에 따라 policy로 계산한다.
```

### Rotation Policy

각 placement는 명시 `rotationPolicy`가 없으면 poseId prefix로 기본 정책을 판정한다.

```text
redirect_*:
  baked_direction

forward_walk_loop_*:
  apply_target_yaw_from_forward_reference

unknown:
  keep_trajectory
```

정책별 의미:

```text
baked_direction:
  이미 target 방향이 pose 자체에 들어간 포즈다.
  예: redirect_ll_*
  COM rotation = source pose COM rotation
  targetRootYaw를 다시 더하지 않는다.

apply_target_yaw_from_forward_reference:
  기준 방향 locomotion pose를 target direction으로 돌려야 하는 포즈다.
  예: forward_walk_loop_*
  COM rotation = forward 기준 source COM rotation + targetRootYaw

keep_trajectory:
  아직 정책이 확정되지 않은 pose에 대한 보수적 fallback이다.
  COM rotation final pass 결과를 유지한다.
```

이번 L transition에서 확인된 분류:

```text
redirect_ll_* 5개:
  baked_direction

forward_walk_loop_* 13개:
  apply_target_yaw_from_forward_reference
```

v9 로그:

```text
[ComRotPosePolicy] done placements=18 counts={'baked_direction': 5, 'apply_target_yaw_from_forward_reference': 13}
[PosePolicyFinalV9] done
```

### 수학적 해석

이번 문제는 단순 복사가 아니라 pose space를 transition frame space로 옮기는 변환 합성 문제다.

일반화하면 다음과 같다.

```text
sourcePoseFacingYaw:
  PoseDatabase pose가 저장된 기준 방향

targetFacingYaw:
  transition frame이 요구하는 방향

finalComRotation:
  yaw(targetFacingYaw - sourcePoseFacingYaw) * sourcePoseComRotation
```

이번 케이스에 대입하면:

```text
forward_walk_loop_*:
  sourcePoseFacingYaw = 0
  targetFacingYaw = 90
  final = yaw(90 - 0) * sourcePoseComRotation

redirect_ll_*:
  sourcePoseFacingYaw = 90
  targetFacingYaw = 90
  final = yaw(90 - 90) * sourcePoseComRotation
  final = sourcePoseComRotation
```

현재 구현은 이 일반식을 poseId 기반 policy로 단순화한 첫 성공 버전이다.

### 관련 스크립트

최종 성공 경로:

```text
Scripts/AnimationPipeline/Cascadeur/Automation/Local/run_create_reface_fl90_from_ue_pose_policy_final_v9.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/patch_com_rotation_by_pose_policy.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/patch_com_trajectory_final_pass.py
Scripts/AnimationPipeline/Cascadeur/Automation/Local/create_casc_from_pose_placement_plan.py
```

중간 진단에서 확인한 사항:

```text
Reface_FL90_FromUE_PositionRefDiag_v5.casc
  Reface_FL90의 COM position을 키 고정 + run_update로 복사하면 position이 정상 반영됨을 확인했다.

Reface_FL90_FromUE_FinalRule_v7.casc
  redirect_ll_*에도 targetRootYaw를 더하면 15/20프레임이 Back 방향으로 과회전됨을 확인했다.

Reface_FL90_FromUE_PosePolicyFinal_v8.casc
  redirect_ll_* rotation을 방치하면 방향은 맞아도 10/15/20프레임에 COM rotation 평가 문제가 남음을 확인했다.

Reface_FL90_FromUE_PosePolicyFinal_v9.casc
  baked_direction pose에는 source pose COM rotation,
  forward locomotion pose에는 forward reference COM rotation + targetRootYaw를 적용해 position/rotation 정상 확인.
```

### 최종 결론

PoseDatabase는 캐릭터 자세의 local shape를 제공하고, Transition 데이터는 공간상의 COM position/facing을 제공한다.

단, COM rotation은 transition yaw를 무조건 더하거나 빼는 단일 공식으로 처리하면 안 된다. pose가 이미 target direction을 포함하는지, 기준 방향 pose인지에 따라 `rotationPolicy`를 적용해야 한다.

이 정책을 적용한 `Reface_FL90_FromUE_PosePolicyFinal_v9.casc`는 PoseDatabase + Transition 데이터 기반 Reface_FL90 전체 생성의 현재 성공 기준 파일이다.
