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
	os.path.join(PROJECT_ROOT, "Local", "Logs", "cascadeur_create_direction_from_front_com.txt"),
)
START_FRAME = int(os.environ.get("NAVI_CASCADEUR_START_FRAME", "0"))
END_FRAME = int(os.environ.get("NAVI_CASCADEUR_END_FRAME", "60"))
DIRECTION = os.environ.get("NAVI_CASCADEUR_DIRECTION", "Left")
ROTATION_KEY_FRAMES = os.environ.get("NAVI_CASCADEUR_ROTATION_KEY_FRAMES", "")
ROTATION_KEY_MODE = os.environ.get("NAVI_CASCADEUR_ROTATION_KEY_MODE", "Progressive")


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


def _rotate_xy(position, radians):
	sin_value = math.sin(radians)
	cos_value = math.cos(radians)
	return np.array(
		[
			position[0] * cos_value - position[1] * sin_value,
			position[0] * sin_value + position[1] * cos_value,
			position[2],
		],
		dtype=np.float32,
	)


def _rotate_xz(position, radians):
	sin_value = math.sin(radians)
	cos_value = math.cos(radians)
	return np.array(
		[
			position[0] * cos_value + position[2] * sin_value,
			position[1],
			-position[0] * sin_value + position[2] * cos_value,
		],
		dtype=np.float32,
	)


def _yaw_z_rotation(radians):
	half = radians * 0.5
	return Rotation.from_quaternion(Quaternion(math.cos(half), 0.0, 0.0, math.sin(half)))


def _yaw_y_rotation(radians):
	half = radians * 0.5
	return Rotation.from_quaternion(Quaternion(math.cos(half), 0.0, math.sin(half), 0.0))


def _direction_yaw_radians(direction):
	normalized = direction.lower().replace("-", "").replace("_", "")
	if normalized in ("front", "f"):
		return 0.0
	if normalized in ("frontright", "rightfront", "fr"):
		return math.radians(-45.0)
	if normalized in ("right", "r"):
		return math.radians(-90.0)
	if normalized in ("backright", "rightback", "br"):
		return math.radians(-135.0)
	if normalized in ("back", "b"):
		return math.radians(180.0)
	if normalized in ("backleft", "leftback", "bl"):
		return math.radians(135.0)
	if normalized in ("left", "l"):
		return math.radians(90.0)
	if normalized in ("frontleft", "leftfront", "fl"):
		return math.radians(45.0)
	raise RuntimeError(f"Unsupported direction: {direction}")


def _set_key(model, edit_scene, transform_node, data_node, frame, value):
	layers_viewer = edit_scene.lv.unwrap()
	for layer_id in list(layers_viewer.all_layer_ids()):
		model.layers_editor().set_fixed_interpolation_or_key_if_need(layer_id, frame, True)
	data_node.set_value(value, frame)
	edit_scene.su.handle.run_update({data_node.raw_id}, frame)


def _fmt(value):
	return f"x={float(value[0]):.3f}, y={float(value[1]):.3f}, z={float(value[2]):.3f}"


def _rotation_key_frames():
	frames = []
	for token in ROTATION_KEY_FRAMES.split(","):
		token = token.strip()
		if not token:
			continue
		frame = int(token)
		if frame <= START_FRAME or frame >= END_FRAME:
			raise RuntimeError(f"Rotation key frame must be inside range: {frame}")
		frames.append(frame)
	return sorted(set(frames))


def main():
	open(LOG_PATH, "w", encoding="utf-8").close()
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

	_log(f"[ComDirection] input: {INPUT_CASC}")
	_log(f"[ComDirection] output: {OUTPUT_CASC}")
	_log(f"[ComDirection] direction: {DIRECTION}")
	data_source_manager.load_scene(OUTPUT_CASC.replace("\\", "/"))
	application_scene = scene_manager.current_scene()
	if application_scene is None:
		raise RuntimeError("No current Cascadeur scene")

	py_scene = pycsc.wrap(application_scene.domain_scene())
	com_obj = _find_center_of_mass(py_scene)
	yaw = _direction_yaw_radians(DIRECTION)

	def edit_callback(edit_scene):
		model = edit_scene.me.unwrap()
		com_node = pycsc.TransformUpdate(com_obj, edit_scene)
		pos_node = _position_data(com_node)
		rot_node = _rotation_data(com_node)
		if pos_node is None or rot_node is None:
			raise RuntimeError("Center of mass transform data was not found")

		start_pos = _value_vec(pos_node, START_FRAME)
		end_pos = _value_vec(pos_node, END_FRAME)
		end_rot = rot_node.value(END_FRAME)
		source_delta = end_pos - start_pos
		if abs(float(source_delta[2])) >= abs(float(source_delta[1])):
			target_delta = _rotate_xz(source_delta, yaw)
			target_end_rot = _yaw_y_rotation(yaw) * end_rot
			rotation_from_yaw = _yaw_y_rotation
			rotation_axis = "Y"
			plane = "XZ"
		else:
			target_delta = _rotate_xy(source_delta, yaw)
			target_end_rot = _yaw_z_rotation(yaw) * end_rot
			rotation_from_yaw = _yaw_z_rotation
			rotation_axis = "Z"
			plane = "XY"
		target_end_pos = start_pos + target_delta

		_set_key(model, edit_scene, com_node, pos_node, START_FRAME, start_pos)
		_set_key(model, edit_scene, com_node, rot_node, START_FRAME, rot_node.value(START_FRAME))
		for frame in _rotation_key_frames():
			alpha = float(frame - START_FRAME) / float(END_FRAME - START_FRAME)
			frame_target_pos = start_pos + target_delta * np.float32(alpha)
			frame_source_rot = rot_node.value(frame)
			frame_yaw = yaw
			if ROTATION_KEY_MODE.lower() != "target":
				frame_yaw = yaw * alpha
			frame_target_rot = rotation_from_yaw(frame_yaw) * frame_source_rot
			_set_key(model, edit_scene, com_node, pos_node, frame, frame_target_pos)
			_set_key(model, edit_scene, com_node, rot_node, frame, frame_target_rot)
			_log(f"[ComDirection] COM mid key frame={frame} pos={_fmt(frame_target_pos)} yaw={math.degrees(frame_yaw):.3f}")
		_set_key(model, edit_scene, com_node, pos_node, END_FRAME, target_end_pos)
		_set_key(model, edit_scene, com_node, rot_node, END_FRAME, target_end_rot)
		edit_scene.sess.unwrap().set_current_frame(START_FRAME)

		_log(f"[ComDirection] COM source delta: {_fmt(source_delta)}")
		_log(f"[ComDirection] COM plane={plane} rotation_axis={rotation_axis}")
		_log(f"[ComDirection] COM yaw degrees: {math.degrees(yaw):.3f}")
		_log(f"[ComDirection] COM target delta: {_fmt(target_delta)}")
		_log(f"[ComDirection] COM target end: {_fmt(target_end_pos)}")

	py_scene.edit(f"Create {DIRECTION} locomotion target from Center of mass", edit_callback)

	data_source_manager.save_current_scene()
	_log("[ComDirection] saved")


try:
	main()
except Exception:
	_log("[ComDirection] failed")
	_log(traceback.format_exc())
	sys.exit(1)
