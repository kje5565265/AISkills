# -*- coding: utf-8 -*-
import math
import os
import shutil
import sys
import traceback

import csc
from csc.math import Quaternion, Rotation
import numpy as np
import pycsc


PROJECT_ROOT = os.environ.get(
	"NAVI_PROJECT_ROOT",
	os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")),
)
INPUT_CASC = os.environ.get("NAVI_CASCADEUR_INPUT_CASC")
OUTPUT_CASC = os.environ.get("NAVI_CASCADEUR_OUTPUT_CASC")
LOG_PATH = os.environ.get(
	"NAVI_CASCADEUR_LOG_PATH",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "cascadeur_create_follow_curve_hook.txt"),
)
START_FRAME = int(os.environ.get("NAVI_CASCADEUR_START_FRAME", "0"))
MID_FRAME = int(os.environ.get("NAVI_CASCADEUR_MID_FRAME", "30"))
END_FRAME = int(os.environ.get("NAVI_CASCADEUR_END_FRAME", "60"))
SIDE_SIGN = float(os.environ.get("NAVI_CASCADEUR_SIDE_SIGN", "1.0"))
SIDE_DISTANCE_SCALE = float(os.environ.get("NAVI_CASCADEUR_SIDE_DISTANCE_SCALE", "1.0"))
FORWARD_DISTANCE_SCALE = float(os.environ.get("NAVI_CASCADEUR_FORWARD_DISTANCE_SCALE", "1.0"))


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


def _find_center_of_mass(py_scene):
	objects = list(py_scene.get_scene_objects(with_behaviour="CenterOfMass"))
	if len(objects) == 1:
		return objects[0]
	for obj in py_scene.get_scene_objects(with_behaviour="Transform"):
		if _name_of(obj).lower() == "center of mass":
			return obj
	raise RuntimeError("CenterOfMass object was not found")


def _position_data(transform_node):
	if transform_node.local_pos_data is not None:
		return transform_node.local_pos_data
	if transform_node.global_pos_data is not None:
		return transform_node.global_pos_data
	return None


def _rotation_data(transform_node):
	if transform_node.local_rot_data is not None:
		return transform_node.local_rot_data
	if transform_node.global_rot_data is not None:
		return transform_node.global_rot_data
	return None


def _value_vec(data_node, frame):
	return np.array(data_node.value(frame), dtype=np.float32)


def _fmt(value):
	return f"x={float(value[0]):.3f}, y={float(value[1]):.3f}, z={float(value[2]):.3f}"


def _yaw_y_rotation(radians):
	half = radians * 0.5
	return Rotation.from_quaternion(Quaternion(math.cos(half), 0.0, math.sin(half), 0.0))


def _yaw_z_rotation(radians):
	half = radians * 0.5
	return Rotation.from_quaternion(Quaternion(math.cos(half), 0.0, 0.0, math.sin(half)))


def _set_key(model, edit_scene, transform_node, data_node, frame, value):
	layers_viewer = edit_scene.lv.unwrap()
	for layer_id in list(layers_viewer.all_layer_ids()):
		model.layers_editor().set_fixed_interpolation_or_key_if_need(layer_id, frame, True)
	data_node.set_value(value, frame)
	edit_scene.su.handle.run_update({data_node.raw_id}, frame)


def main():
	if os.path.exists(LOG_PATH):
		os.remove(LOG_PATH)
	if not INPUT_CASC:
		raise RuntimeError("NAVI_CASCADEUR_INPUT_CASC is required")
	if not OUTPUT_CASC:
		raise RuntimeError("NAVI_CASCADEUR_OUTPUT_CASC is required")
	if not os.path.exists(INPUT_CASC):
		raise RuntimeError(f"Input Cascadeur scene was not found: {INPUT_CASC}")

	os.makedirs(os.path.dirname(OUTPUT_CASC), exist_ok=True)
	shutil.copy2(INPUT_CASC, OUTPUT_CASC)

	application = csc.app.get_application()
	scene_manager = application.get_scene_manager()
	data_source_manager = application.get_data_source_manager()

	_log(f"[FollowCurveHook] input: {INPUT_CASC}")
	_log(f"[FollowCurveHook] output: {OUTPUT_CASC}")
	_log(f"[FollowCurveHook] frames: {START_FRAME},{MID_FRAME},{END_FRAME}")

	data_source_manager.load_scene(OUTPUT_CASC.replace("\\", "/"))
	application_scene = scene_manager.current_scene()
	py_scene = pycsc.wrap(application_scene.domain_scene())
	com_obj = _find_center_of_mass(py_scene)

	def edit_callback(edit_scene):
		model = edit_scene.me.unwrap()
		com_node = pycsc.TransformUpdate(com_obj, edit_scene)
		pos_node = _position_data(com_node)
		rot_node = _rotation_data(com_node)
		if pos_node is None or rot_node is None:
			raise RuntimeError("Center of mass transform data was not found")

		start_pos = _value_vec(pos_node, START_FRAME)
		source_end_pos = _value_vec(pos_node, END_FRAME)
		source_delta = source_end_pos - start_pos
		start_rot = rot_node.value(START_FRAME)

		if abs(float(source_delta[2])) >= abs(float(source_delta[1])):
			plane = "XZ"
			distance = abs(float(source_delta[2]))
			side_dir = np.array([SIDE_SIGN, 0.0, 0.0], dtype=np.float32)
			forward_dir = np.array([0.0, 0.0, 1.0], dtype=np.float32)
			rotation_from_yaw = _yaw_y_rotation
		else:
			plane = "XY"
			distance = abs(float(source_delta[1]))
			side_dir = np.array([SIDE_SIGN, 0.0, 0.0], dtype=np.float32)
			forward_dir = np.array([0.0, 1.0, 0.0], dtype=np.float32)
			rotation_from_yaw = _yaw_z_rotation

		mid_pos = start_pos + side_dir * np.float32(distance * SIDE_DISTANCE_SCALE)
		end_pos = mid_pos + forward_dir * np.float32(distance * FORWARD_DISTANCE_SCALE)

		start_yaw = math.radians(90.0 * SIDE_SIGN)
		mid_yaw = math.radians(45.0 * SIDE_SIGN)
		end_yaw = 0.0

		_set_key(model, edit_scene, com_node, pos_node, START_FRAME, start_pos)
		_set_key(model, edit_scene, com_node, rot_node, START_FRAME, rotation_from_yaw(start_yaw) * start_rot)
		_set_key(model, edit_scene, com_node, pos_node, MID_FRAME, mid_pos)
		_set_key(model, edit_scene, com_node, rot_node, MID_FRAME, rotation_from_yaw(mid_yaw) * start_rot)
		_set_key(model, edit_scene, com_node, pos_node, END_FRAME, end_pos)
		_set_key(model, edit_scene, com_node, rot_node, END_FRAME, rotation_from_yaw(end_yaw) * start_rot)

		_log(f"[FollowCurveHook] source delta: {_fmt(source_delta)} plane={plane} distance={distance:.3f}")
		_log(f"[FollowCurveHook] start frame={START_FRAME} pos={_fmt(start_pos)} yaw={math.degrees(start_yaw):.3f}")
		_log(f"[FollowCurveHook] mid frame={MID_FRAME} pos={_fmt(mid_pos)} yaw={math.degrees(mid_yaw):.3f}")
		_log(f"[FollowCurveHook] end frame={END_FRAME} pos={_fmt(end_pos)} yaw={math.degrees(end_yaw):.3f}")
		edit_scene.sess.unwrap().set_current_frame(START_FRAME)

	py_scene.edit("Create follow-curve hook with Center of mass keys", edit_callback)
	save_result = data_source_manager.save_current_scene()
	_log(f"[FollowCurveHook] save_current_scene result: {save_result}")
	_log("[FollowCurveHook] saved")


try:
	main()
except Exception:
	_log("[FollowCurveHook] failed")
	_log(traceback.format_exc())
	sys.exit(1)
