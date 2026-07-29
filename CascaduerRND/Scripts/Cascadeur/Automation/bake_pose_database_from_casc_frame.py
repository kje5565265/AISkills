# -*- coding: utf-8 -*-
"""Bake one evaluated frame from a Cascadeur scene into a one-frame PoseDatabase .casc.

This is the shared version of the single-pose baker. It copies the source
scene to the output path, evaluates SOURCE_FRAME, writes all transform local
position/rotation/scale values to TARGET_FRAME, removes other keys, shrinks the
timeline to one frame, and normalizes Center of mass X/Z by default.
"""

import math
import os
import shutil
import sys
import traceback

import csc
import numpy as np
import pycsc


PROJECT_ROOT = os.environ.get("NAVI_PROJECT_ROOT", r".")
POSE_DATABASE_DIR = os.environ.get(
	"NAVI_CASCADEUR_POSE_DATABASE_DIR",
	r".\Cascadeur_PoseDatabase",
)
INPUT_CASC = os.environ.get("NAVI_CASCADEUR_INPUT_CASC", "")
OUTPUT_CASC = os.environ.get("NAVI_CASCADEUR_OUTPUT_CASC", "")
OUTPUT_POSE_ID = os.environ.get("NAVI_CASCADEUR_OUTPUT_POSE_ID", "")
LOG_PATH = os.environ.get(
	"NAVI_CASCADEUR_LOG_PATH",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "bake_pose_database_from_casc_frame.txt"),
)
SOURCE_FRAME = int(os.environ.get("NAVI_CASCADEUR_SOURCE_FRAME", "0"))
TARGET_FRAME = int(os.environ.get("NAVI_CASCADEUR_TARGET_FRAME", "0"))
NORMALIZE_COM_XZ = os.environ.get("NAVI_CASCADEUR_NORMALIZE_COM_XZ", "1") == "1"
TARGET_COM_X = float(os.environ.get("NAVI_CASCADEUR_COM_X", "0.0"))
TARGET_COM_Z = float(os.environ.get("NAVI_CASCADEUR_COM_Z", "0.0"))
VERIFY_NAMES = [
	name.strip()
	for name in os.environ.get(
		"NAVI_CASCADEUR_VERIFY_NAMES",
		"pelvis,spine_01,spine_03,head,thigh_l,thigh_r,calf_l,calf_r,foot_l,foot_r,upperarm_l,upperarm_r,hand_l,hand_r",
	).split(",")
	if name.strip()
]


def _resolve_output_casc():
	if OUTPUT_CASC:
		return OUTPUT_CASC
	if OUTPUT_POSE_ID:
		return os.path.join(POSE_DATABASE_DIR, f"{OUTPUT_POSE_ID}.casc")
	raise RuntimeError("NAVI_CASCADEUR_OUTPUT_CASC or NAVI_CASCADEUR_OUTPUT_POSE_ID is required")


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


def _find_center_of_mass(py_scene):
	objects = list(py_scene.get_scene_objects(with_behaviour="CenterOfMass"))
	if len(objects) == 1:
		return objects[0]
	return _find_transform(py_scene, "Center of mass")


def _vec(data_node, frame):
	return np.array(data_node.value(frame), dtype=np.float32)


def _distance(a, b):
	delta = a - b
	return math.sqrt(float(delta[0]) * float(delta[0]) + float(delta[1]) * float(delta[1]) + float(delta[2]) * float(delta[2]))


def _fmt(value):
	return f"{float(value[0]):.3f},{float(value[1]):.3f},{float(value[2]):.3f}"


def _position_data(transform_node):
	if transform_node.local_pos_data is not None:
		return transform_node.local_pos_data
	if transform_node.global_pos_data is not None:
		return transform_node.global_pos_data
	return None


def _key_transform_object(model, edit_scene, transform_node, frame):
	layer_id = edit_scene.lv.unwrap().layer_id_by_obj_id(transform_node.raw_id)
	model.layers_editor().set_fixed_interpolation_or_key_if_need(layer_id, frame, True)


def _normalize_com_xz(py_scene, edit_scene, frame):
	if not NORMALIZE_COM_XZ:
		return False
	com_obj = _find_center_of_mass(py_scene)
	if com_obj is None:
		_log("[PoseDbBake] com normalize skipped: Center of mass not found")
		return False
	model = edit_scene.me.unwrap()
	com_node = pycsc.TransformUpdate(com_obj, edit_scene)
	pos_node = _position_data(com_node)
	if pos_node is None:
		_log("[PoseDbBake] com normalize skipped: position data not found")
		return False
	before_pos = np.array(pos_node.value(frame), dtype=np.float32)
	target_pos = np.array([TARGET_COM_X, float(before_pos[1]), TARGET_COM_Z], dtype=np.float32)
	_key_transform_object(model, edit_scene, com_node, frame)
	pos_node.set_value(target_pos, frame)
	edit_scene.su.handle.run_update({pos_node.raw_id}, frame)
	after_pos = np.array(pos_node.value(frame), dtype=np.float32)
	_log(f"[PoseDbBake] normalized_com before=({_fmt(before_pos)}) after=({_fmt(after_pos)})")
	return True


def _remove_non_target_keys(edit_scene, target_frame):
	layers_viewer = edit_scene.lv.unwrap()
	layers_editor = edit_scene.le.unwrap()
	removed = 0
	for layer_id in list(layers_viewer.all_layer_ids()):
		layer = layers_viewer.layer(layer_id)
		for frame in sorted(list(layer.key_frame_indices())):
			if frame == target_frame:
				continue
			try:
				layers_editor.unset_section(frame, layer_id)
				removed += 1
			except Exception as exc:
				_log(f"[PoseDbBake] unset failed layer={layer_id} frame={frame}: {exc}")

	try:
		layers_editor.normalize_sections(edit_scene.unwrap())
	except Exception as exc:
		_log(f"[PoseDbBake] normalize_sections failed: {exc}")

	return removed


def _shrink_boundary(application_scene, frame):
	try:
		boundary = application_scene.animation_boundary()
		boundary.first_frame = frame
		boundary.last_frame = frame
		boundary.first_visible_frame = frame
		boundary.last_visible_frame = frame
		_log(f"[PoseDbBake] boundary set to {frame}-{frame}")
	except Exception as exc:
		_log(f"[PoseDbBake] boundary update failed: {exc}")


def main():
	output_casc = _resolve_output_casc()
	if os.path.exists(LOG_PATH):
		os.remove(LOG_PATH)
	if not INPUT_CASC or not os.path.exists(INPUT_CASC):
		raise RuntimeError(f"Input Cascadeur scene was not found: {INPUT_CASC}")

	os.makedirs(os.path.dirname(output_casc), exist_ok=True)
	shutil.copy2(INPUT_CASC, output_casc)

	application = csc.app.get_application()
	scene_manager = application.get_scene_manager()
	data_source_manager = application.get_data_source_manager()

	_log(f"[PoseDbBake] input={INPUT_CASC}")
	_log(f"[PoseDbBake] output={output_casc}")
	_log(f"[PoseDbBake] source_frame={SOURCE_FRAME} target_frame={TARGET_FRAME}")
	_log(f"[PoseDbBake] normalize_com_xz={NORMALIZE_COM_XZ} target_com_x={TARGET_COM_X:.3f} target_com_z={TARGET_COM_Z:.3f}")

	data_source_manager.load_scene(output_casc.replace("\\", "/"))
	application_scene = scene_manager.current_scene()
	if application_scene is None:
		raise RuntimeError("No current Cascadeur scene")

	py_scene = pycsc.wrap(application_scene.domain_scene())

	def edit_callback(edit_scene):
		updated_properties = 0
		updated_objects = 0
		updated_raw_ids = set()

		for obj in py_scene.get_scene_objects(with_behaviour="Transform"):
			transform_node = pycsc.TransformUpdate(obj, edit_scene)
			object_updates = 0
			for data_node in (
				transform_node.local_pos_data,
				transform_node.local_rot_data,
				transform_node.local_scale_data,
			):
				if data_node is None:
					continue
				try:
					value = data_node.value(SOURCE_FRAME)
					data_node.set_value(value, TARGET_FRAME)
					updated_raw_ids.add(data_node.raw_id)
					updated_properties += 1
					object_updates += 1
				except Exception as exc:
					_log(f"[PoseDbBake] set failed object={_name_of(obj)} frame={TARGET_FRAME}: {exc}")

			if object_updates > 0:
				updated_objects += 1

		if len(updated_raw_ids) > 0:
			edit_scene.su.handle.run_update(updated_raw_ids, TARGET_FRAME)

		max_distance = 0.0
		for name in VERIFY_NAMES:
			obj = _find_transform(py_scene, name)
			if obj is None:
				_log(f"[PoseDbBake] verify missing={name}")
				continue
			node = pycsc.TransformUpdate(obj, edit_scene)
			if node.global_pos_data is None:
				_log(f"[PoseDbBake] verify no global_pos={name}")
				continue
			source_pos = _vec(node.global_pos_data, SOURCE_FRAME)
			target_pos = _vec(node.global_pos_data, TARGET_FRAME)
			dist = _distance(source_pos, target_pos)
			max_distance = max(max_distance, dist)
			_log(
				f"[PoseDbBake] verify {name}: "
				f"source=({_fmt(source_pos)}) target=({_fmt(target_pos)}) dist={dist:.6f}"
			)

		_normalize_com_xz(py_scene, edit_scene, TARGET_FRAME)
		removed = _remove_non_target_keys(edit_scene, TARGET_FRAME)
		try:
			edit_scene.me.unwrap().fit_animation_size_by_layers()
		except Exception as exc:
			_log(f"[PoseDbBake] fit_animation_size_by_layers failed: {exc}")
		edit_scene.sess.unwrap().set_current_frame(TARGET_FRAME)
		_log(
			f"[PoseDbBake] updated_objects={updated_objects} "
			f"updated_properties={updated_properties} removed_keys={removed} max_verify_dist={max_distance:.6f}"
		)

	py_scene.edit("Bake pose database scene from evaluated frame", edit_callback)
	_shrink_boundary(application_scene, TARGET_FRAME)
	save_result = data_source_manager.save_current_scene()
	_log(f"[PoseDbBake] save_current_scene result={save_result}")
	_log("[PoseDbBake] done")


try:
	main()
except Exception:
	_log("[PoseDbBake] failed")
	_log(traceback.format_exc())
	sys.exit(1)
