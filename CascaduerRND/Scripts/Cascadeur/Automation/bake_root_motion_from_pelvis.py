# -*- coding: utf-8 -*-
import math
import os
import sys
import traceback

import csc
from csc import fbx
import numpy as np
import pycsc


def _env_float(name, default_value):
	value = os.environ.get(name, default_value)
	return float(str(value).replace(",", "."))


# `--run-python-code` exec 컨텍스트에는 __file__ 이 없으므로 globals() 폴백 (NAVI_PROJECT_ROOT 가 항상 세팅되어 실제 폴백은 쓰이지 않음)
_THIS_DIR = os.path.dirname(globals().get("__file__", "")) or os.getcwd()
PROJECT_ROOT = os.environ.get(
	"NAVI_PROJECT_ROOT",
	os.path.abspath(os.path.join(_THIS_DIR, "..", "..", "..", "..")),
)
INPUT_CASC = os.environ.get("NAVI_CASCADEUR_INPUT_CASC")
OUTPUT_FBX = os.environ.get(
	"NAVI_CASCADEUR_OUTPUT_FBX",
	os.path.join(PROJECT_ROOT, "Exports", "Cascadeur", "Ho_BasePose_Final_002_new_rootmotion_baked.fbx"),
)
LOG_PATH = os.environ.get(
	"NAVI_CASCADEUR_LOG_PATH",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "cascadeur_bake_root_motion_from_pelvis.txt"),
)

ROOT_NAME = os.environ.get("NAVI_CASCADEUR_ROOT_NAME", "root")
PELVIS_NAME = os.environ.get("NAVI_CASCADEUR_PELVIS_NAME", "pelvis")
MOTION_SOURCE_NAME = os.environ.get("NAVI_CASCADEUR_MOTION_SOURCE_NAME", PELVIS_NAME)
START_FRAME = int(os.environ.get("NAVI_CASCADEUR_START_FRAME", "0"))
END_FRAME = int(os.environ.get("NAVI_CASCADEUR_END_FRAME", "60"))
INCLUDE_Z = os.environ.get("NAVI_CASCADEUR_INCLUDE_Z", "0").lower() in ("1", "true", "yes", "on")
INCLUDE_LATERAL_SWAY = os.environ.get("NAVI_CASCADEUR_INCLUDE_LATERAL_SWAY", "0").lower() in ("1", "true", "yes", "on")
BAKE_PATH_MODE = os.environ.get("NAVI_CASCADEUR_BAKE_PATH_MODE", "PathAware")
KEEP_PELVIS_WORLD = os.environ.get("NAVI_CASCADEUR_KEEP_PELVIS_WORLD", "0").lower() in ("1", "true", "yes", "on")
# projected 모드에서 루트가 진행축을 따라 "뒤로도" 움직일 수 있게 할지. 기본은 부호 있는 투영(왕복 보존).
# 1로 켜면 레거시 전진-only(단조증가) 동작으로 복원된다 (방향 반전이 없는 순수 전진 보행 전용).
MONOTONIC_PROGRESS = os.environ.get("NAVI_CASCADEUR_MONOTONIC_PROGRESS", "0").lower() in ("1", "true", "yes", "on")
SMOOTH_CURVE_STRENGTH = _env_float("NAVI_CASCADEUR_SMOOTH_CURVE_STRENGTH", "1.0")
PATH_KEY_FRAMES = [
	int(frame.strip())
	for frame in os.environ.get("NAVI_CASCADEUR_PATH_KEY_FRAMES", f"{START_FRAME},{END_FRAME}").split(",")
	if frame.strip()
]
PRESERVE_LOCAL_POSITION_BONES = [
	name.strip()
	for name in os.environ.get(
		"NAVI_CASCADEUR_PRESERVE_LOCAL_POSITION_BONES",
		"clavicle_l,upperarm_l,upperarm_twist_01_l,lowerarm_l,lowerarm_twist_01_l,hand_l,"
		"clavicle_r,upperarm_r,upperarm_twist_01_r,lowerarm_r,lowerarm_twist_01_r,hand_r,"
		"thigh_l,thigh_twist_01_l,calf_l,calf_twist_01_l,foot_l,ball_l,"
		"thigh_r,thigh_twist_01_r,calf_r,calf_twist_01_r,foot_r,ball_r"
	).split(",")
	if name.strip()
]


def _log(message):
	os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
	with open(LOG_PATH, "a", encoding="utf-8") as log_file:
		log_file.write(message + "\n")
	print(message)


def _name_of(obj):
	try:
		return obj.name
	except Exception:
		return str(obj)


def _find_transform(py_scene, name):
	for obj in py_scene.get_scene_objects(with_behaviour="Transform"):
		if _name_of(obj) == name:
			return obj

	lower_name = name.lower()
	for obj in py_scene.get_scene_objects(with_behaviour="Transform"):
		if _name_of(obj).lower() == lower_name:
			return obj

	return None


def _position_data(transform_node):
	if transform_node.local_pos_data is not None:
		return transform_node.local_pos_data
	if transform_node.global_pos_data is not None:
		return transform_node.global_pos_data
	return None


def _local_position_data(transform_node):
	return transform_node.local_pos_data


def _value_vec(data_node, frame):
	return np.array(data_node.value(frame), dtype=np.float32)


def _fmt(value):
	return f"x={float(value[0]):.3f}, y={float(value[1]):.3f}, z={float(value[2]):.3f}"


def _dist(value):
	return math.sqrt(float(value[0]) * float(value[0]) + float(value[1]) * float(value[1]) + float(value[2]) * float(value[2]))


def _dist_2d(value):
	return math.sqrt(float(value[0]) * float(value[0]) + float(value[1]) * float(value[1]))


def _set_pos_key(model, edit_scene, transform_node, frame, position):
	pos_node = _position_data(transform_node)
	if pos_node is None:
		raise RuntimeError(f"Position data was not found: {transform_node.name}")

	pos_node.set_value(np.array(position, dtype=np.float32), frame)
	edit_scene.su.handle.run_update({pos_node.raw_id}, frame)

	layer_id = edit_scene.lv.unwrap().layer_id_by_obj_id(transform_node.raw_id)
	model.layers_editor().set_fixed_interpolation_or_key_if_need(layer_id, frame, True)


def _calculate_forward(source_delta):
	horizontal_delta = np.array([source_delta[0], source_delta[1]], dtype=np.float32)
	horizontal_length = _dist_2d(source_delta)
	if horizontal_length < 0.001:
		return np.array([0.0, 1.0], dtype=np.float32)
	return horizontal_delta / np.float32(horizontal_length)


def _calculate_root_delta(pelvis_delta, forward, max_progress):
	horizontal = np.array([pelvis_delta[0], pelvis_delta[1]], dtype=np.float32)

	if BAKE_PATH_MODE.lower() == "fullpath" or INCLUDE_LATERAL_SWAY:
		root_xy = horizontal
		new_max_progress = max_progress
	else:
		progress = float(np.dot(horizontal, forward))
		new_max_progress = max(max_progress, progress)
		# 단조증가(max_progress)는 전진 보행에서 루트가 뒤로 안 튀게 하려던 장치지만, 방향이 실제로
		# 반전되는 strafe(왼쪽으로 갔다가 오른쪽)에서는 왼쪽 구간(음수 progress)을 통째로 삼켜 루트모션이
		# 만들어지지 않는다. 기본은 부호 있는 progress로 실제 왕복을 따라가고, 레거시 동작은 플래그로 복원.
		progress_for_root = new_max_progress if MONOTONIC_PROGRESS else progress
		root_xy = forward * np.float32(progress_for_root)

	root_z = pelvis_delta[2] if INCLUDE_Z else 0.0
	return np.array([root_xy[0], root_xy[1], root_z], dtype=np.float32), new_max_progress


def _bezier_2d(p0, p1, p2, p3, t):
	u = 1.0 - t
	return (
		(u * u * u) * p0
		+ (3.0 * u * u * t) * p1
		+ (3.0 * u * t * t) * p2
		+ (t * t * t) * p3
	)


def _catmull_rom(p0, p1, p2, p3, t):
	t2 = t * t
	t3 = t2 * t
	return 0.5 * (
		(2.0 * p1)
		+ (-p0 + p2) * t
		+ (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
		+ (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
	)


def _calculate_key_spline_deltas(source_motion, motion_base):
	keys = sorted(set(frame for frame in PATH_KEY_FRAMES if START_FRAME <= frame <= END_FRAME))
	if START_FRAME not in keys:
		keys.insert(0, START_FRAME)
	if END_FRAME not in keys:
		keys.append(END_FRAME)
	if len(keys) < 2:
		return None

	points = {frame: source_motion[frame] - motion_base for frame in keys}
	deltas = {}
	for index in range(len(keys) - 1):
		left_frame = keys[index]
		right_frame = keys[index + 1]
		p0 = points[keys[max(index - 1, 0)]]
		p1 = points[left_frame]
		p2 = points[right_frame]
		p3 = points[keys[min(index + 2, len(keys) - 1)]]
		span = float(right_frame - left_frame)
		for frame in range(left_frame, right_frame + 1):
			t = 0.0 if span <= 0.0 else float(frame - left_frame) / span
			delta = _catmull_rom(p0, p1, p2, p3, t)
			if not INCLUDE_Z:
				delta = np.array([delta[0], delta[1], 0.0], dtype=np.float32)
			deltas[frame] = np.array(delta, dtype=np.float32)
	return deltas


def _calculate_smooth_curve_deltas(source_pelvis, pelvis_base):
	start_xy = np.array([source_pelvis[START_FRAME][0], source_pelvis[START_FRAME][1]], dtype=np.float32)
	end_xy = np.array([source_pelvis[END_FRAME][0], source_pelvis[END_FRAME][1]], dtype=np.float32)
	end_delta = end_xy - start_xy
	chord_length = float(np.linalg.norm(end_delta))
	if chord_length < 0.001:
		return None, 0.0

	forward = end_delta / np.float32(chord_length)
	side = np.array([-forward[1], forward[0]], dtype=np.float32)
	max_abs_lateral = 0.0
	strongest_lateral = 0.0

	for frame in range(START_FRAME, END_FRAME + 1):
		current_xy = np.array([source_pelvis[frame][0], source_pelvis[frame][1]], dtype=np.float32)
		current_delta = current_xy - start_xy
		progress = float(np.dot(current_delta, forward))
		expected_on_line = forward * np.float32(progress)
		lateral = float(np.dot(current_delta - expected_on_line, side))
		if abs(lateral) > max_abs_lateral:
			max_abs_lateral = abs(lateral)
			strongest_lateral = lateral

	curve_offset = strongest_lateral * SMOOTH_CURVE_STRENGTH
	if abs(curve_offset) < chord_length * 0.05:
		curve_offset = chord_length * 0.35 * (1.0 if strongest_lateral >= 0.0 else -1.0)

	p0 = np.array([0.0, 0.0], dtype=np.float32)
	p3 = end_delta
	p1 = forward * np.float32(chord_length * 0.25) + side * np.float32(curve_offset)
	p2 = forward * np.float32(chord_length * 0.75) + side * np.float32(curve_offset)

	deltas = {}
	span = float(END_FRAME - START_FRAME)
	for frame in range(START_FRAME, END_FRAME + 1):
		t = float(frame - START_FRAME) / span if span > 0.0 else 0.0
		root_xy = _bezier_2d(p0, p1, p2, p3, t)
		pelvis_delta_z = source_pelvis[frame][2] - pelvis_base[2]
		root_z = pelvis_delta_z if INCLUDE_Z else 0.0
		deltas[frame] = np.array([root_xy[0], root_xy[1], root_z], dtype=np.float32)

	return deltas, abs(curve_offset)


def _motion_value_to_root_space(value):
	if MOTION_SOURCE_NAME.lower() in ("center of mass", "centerofmass", "com"):
		return np.array([value[0], -value[2], value[1]], dtype=np.float32)
	return np.array([value[0], value[1], value[2]], dtype=np.float32)


def main():
	if os.path.exists(LOG_PATH):
		os.remove(LOG_PATH)

	if END_FRAME < START_FRAME:
		raise RuntimeError(f"END_FRAME must be greater than or equal to START_FRAME: {START_FRAME}-{END_FRAME}")
	if not INPUT_CASC:
		raise RuntimeError("NAVI_CASCADEUR_INPUT_CASC is required")
	if not os.path.exists(INPUT_CASC):
		raise RuntimeError(f"Cascadeur scene was not found: {INPUT_CASC}")

	application = csc.app.get_application()
	scene_manager = application.get_scene_manager()
	data_source_manager = application.get_data_source_manager()

	_log(f"[CascadeurRootBake] Load: {INPUT_CASC}")
	_log(f"[CascadeurRootBake] Output FBX: {OUTPUT_FBX}")
	_log(f"[CascadeurRootBake] Frames: {START_FRAME}-{END_FRAME}")
	_log(f"[CascadeurRootBake] IncludeZ={INCLUDE_Z} IncludeLateralSway={INCLUDE_LATERAL_SWAY} BakePathMode={BAKE_PATH_MODE} KeepPelvisWorld={KEEP_PELVIS_WORLD} MonotonicProgress={MONOTONIC_PROGRESS} SmoothCurveStrength={SMOOTH_CURVE_STRENGTH:.3f}")
	_log(f"[CascadeurRootBake] PathKeyFrames={','.join(str(frame) for frame in PATH_KEY_FRAMES)}")
	_log(f"[CascadeurRootBake] PreserveLocalPositionBones={','.join(PRESERVE_LOCAL_POSITION_BONES)}")
	data_source_manager.load_scene(INPUT_CASC.replace("\\", "/"))

	application_scene = scene_manager.current_scene()
	py_scene = pycsc.wrap(application_scene.domain_scene())

	root_obj = _find_transform(py_scene, ROOT_NAME)
	pelvis_obj = _find_transform(py_scene, PELVIS_NAME)
	motion_source_obj = _find_transform(py_scene, MOTION_SOURCE_NAME)
	if root_obj is None:
		raise RuntimeError(f"Transform object named '{ROOT_NAME}' was not found.")
	if pelvis_obj is None:
		raise RuntimeError(f"Transform object named '{PELVIS_NAME}' was not found.")
	if motion_source_obj is None:
		raise RuntimeError(f"Transform object named '{MOTION_SOURCE_NAME}' was not found.")

	def edit_callback(edit_scene):
		model = edit_scene.me.unwrap()
		root_node = pycsc.TransformUpdate(root_obj, edit_scene)
		pelvis_node = pycsc.TransformUpdate(pelvis_obj, edit_scene)
		motion_source_node = pycsc.TransformUpdate(motion_source_obj, edit_scene)

		root_pos_node = _position_data(root_node)
		pelvis_pos_node = _position_data(pelvis_node)
		motion_source_pos_node = _position_data(motion_source_node)
		if root_pos_node is None or pelvis_pos_node is None or motion_source_pos_node is None:
			raise RuntimeError("Root, pelvis, or motion source position data was not found.")

		root_base = _value_vec(root_pos_node, START_FRAME)
		pelvis_base = _value_vec(pelvis_pos_node, START_FRAME)
		preserved_position_nodes = []
		for bone_name in PRESERVE_LOCAL_POSITION_BONES:
			bone_obj = _find_transform(py_scene, bone_name)
			if bone_obj is None:
				continue
			bone_node = pycsc.TransformUpdate(bone_obj, edit_scene)
			bone_pos_node = _local_position_data(bone_node)
			if bone_pos_node is None:
				continue
			preserved_position_nodes.append((bone_node, bone_pos_node, _value_vec(bone_pos_node, START_FRAME)))
		_log(f"[CascadeurRootBake] Preserved local position nodes: {len(preserved_position_nodes)}")
		source_pelvis = {}
		source_motion = {}
		for frame in range(START_FRAME, END_FRAME + 1):
			source_pelvis[frame] = _value_vec(pelvis_pos_node, frame)
			source_motion[frame] = _motion_value_to_root_space(_value_vec(motion_source_pos_node, frame))

		motion_base = source_motion[START_FRAME]
		source_delta = source_motion[END_FRAME] - source_motion[START_FRAME]
		forward = _calculate_forward(source_delta)
		effective_bake_path_mode = BAKE_PATH_MODE.lower()
		if effective_bake_path_mode == "pathaware":
			path_key_count = len(sorted(set(frame for frame in PATH_KEY_FRAMES if START_FRAME <= frame <= END_FRAME)))
			if path_key_count > 2:
				effective_bake_path_mode = "keyspline"
				_log("[CascadeurRootBake] PathAware resolved to KeySpline path projection.")
			else:
				effective_bake_path_mode = "projected"
				_log("[CascadeurRootBake] PathAware resolved to straight-line projection.")
		key_spline_deltas = None
		smooth_curve_deltas = None
		smooth_curve_offset = 0.0
		if effective_bake_path_mode == "keyspline":
			key_spline_deltas = _calculate_key_spline_deltas(source_motion, motion_base)
			if key_spline_deltas is None:
				_log("[CascadeurRootBake] KeySpline fallback: not enough valid path keys, use Projected mode.")
		elif effective_bake_path_mode == "smoothcurve":
			smooth_curve_deltas, smooth_curve_offset = _calculate_smooth_curve_deltas(source_motion, motion_base)
			if smooth_curve_deltas is None:
				_log("[CascadeurRootBake] SmoothCurve fallback: source movement is too short, use Projected mode.")
		max_progress = 0.0
		max_lateral = 0.0
		root_start = None
		root_end = None
		pelvis_start = None
		pelvis_end = None
		sample_step = max(1, (END_FRAME - START_FRAME) // 12)

		for frame in range(START_FRAME, END_FRAME + 1):
			pelvis_value = source_pelvis[frame]
			pelvis_delta = pelvis_value - pelvis_base
			motion_delta = source_motion[frame] - motion_base
			if key_spline_deltas is not None:
				root_delta = key_spline_deltas[frame]
			elif smooth_curve_deltas is not None:
				root_delta = smooth_curve_deltas[frame]
			else:
				root_delta, max_progress = _calculate_root_delta(motion_delta, forward, max_progress)
			new_root = root_base + root_delta
			new_pelvis = pelvis_value if KEEP_PELVIS_WORLD else pelvis_value - root_delta

			horizontal = np.array([pelvis_delta[0], pelvis_delta[1]], dtype=np.float32)
			projected = np.array([root_delta[0], root_delta[1]], dtype=np.float32)
			lateral = horizontal - projected
			max_lateral = max(max_lateral, _dist_2d(np.array([lateral[0], lateral[1], 0.0], dtype=np.float32)))

			_set_pos_key(model, edit_scene, root_node, frame, new_root)
			_set_pos_key(model, edit_scene, pelvis_node, frame, new_pelvis)
			for bone_node, bone_pos_node, preserved_position in preserved_position_nodes:
				_set_pos_key(model, edit_scene, bone_node, frame, preserved_position)

			if frame == START_FRAME or frame == END_FRAME or (frame - START_FRAME) % sample_step == 0:
				along = float(np.dot(np.array([root_delta[0], root_delta[1]], dtype=np.float32), forward))
				_log(f"[CascadeurRootBake]   f{frame:3d} pelvisXY=({float(pelvis_value[0]):7.1f},{float(pelvis_value[1]):7.1f}) rootXY=({float(new_root[0]):7.1f},{float(new_root[1]):7.1f}) alongFwd={along:7.1f}")

			if frame == START_FRAME:
				root_start = new_root.copy()
				pelvis_start = new_pelvis.copy()
			if frame == END_FRAME:
				root_end = new_root.copy()
				pelvis_end = new_pelvis.copy()

		edit_scene.sess.unwrap().set_current_frame(START_FRAME)

		root_delta_after = root_end - root_start
		pelvis_delta_after = pelvis_end - pelvis_start
		_log(f"[CascadeurRootBake] Source pelvis delta: {_fmt(source_delta)}, dist={_dist(source_delta):.3f}")
		_log(f"[CascadeurRootBake] Forward unit XY: x={float(forward[0]):.6f}, y={float(forward[1]):.6f}")
		_log(f"[CascadeurRootBake] Root delta after bake: {_fmt(root_delta_after)}, dist={_dist(root_delta_after):.3f}")
		_log(f"[CascadeurRootBake] Pelvis delta after bake: {_fmt(pelvis_delta_after)}, dist={_dist(pelvis_delta_after):.3f}")
		_log(f"[CascadeurRootBake] Max lateral left on pelvis: {max_lateral:.3f}")
		if key_spline_deltas is not None:
			_log("[CascadeurRootBake] KeySpline path was used.")
		if smooth_curve_deltas is not None:
			_log(f"[CascadeurRootBake] SmoothCurve offset: {smooth_curve_offset:.3f}")

	py_scene.edit("Bake root motion from pelvis", edit_callback)

	fbx_loader = application.get_tools_manager().get_tool("FbxSceneLoader").get_fbx_loader(application_scene)
	settings = fbx.FbxSettings()
	settings.up_axis = fbx.FbxSettingsAxis.Y
	fbx_loader.set_settings(settings)
	os.makedirs(os.path.dirname(OUTPUT_FBX), exist_ok=True)
	_log("[CascadeurRootBake] Export joints FBX")
	fbx_loader.export_joints(OUTPUT_FBX)
	_log("[CascadeurRootBake] Done")


try:
	main()
except Exception:
	_log("[CascadeurRootBake] Failed")
	_log(traceback.format_exc())
	sys.exit(1)
