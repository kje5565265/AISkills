# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import json
import math
import os
import shutil
import sys
import traceback

import csc
import numpy as np
import pycsc


PROJECT_ROOT = os.environ.get("NAVI_PROJECT_ROOT", r".")
SOURCE_DIR = os.environ.get("NAVI_CASCADEUR_REDIRECT_SOURCE_DIR", r".\Cascadeur_Animater")
OUTPUT_DIR = os.environ.get("NAVI_CASCADEUR_POSE_OUTPUT_DIR", r".\Cascadeur_PoseDatabase")
LOG_PATH = os.environ.get(
	"NAVI_CASCADEUR_LOG_PATH",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "bake_redirect_pose_database_dynamic.txt"),
)
SUMMARY_JSON = os.environ.get(
	"NAVI_CASCADEUR_REDIRECT_SUMMARY_JSON",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "redirect_pose_database_dynamic_summary.json"),
)
SUMMARY_CSV = os.environ.get(
	"NAVI_CASCADEUR_REDIRECT_SUMMARY_CSV",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "redirect_pose_database_dynamic_summary.csv"),
)

TARGET_FRAME = 0
NORMALIZE_COM_XZ = os.environ.get("NAVI_CASCADEUR_NORMALIZE_COM_XZ", "1") == "1"
TARGET_COM_X = float(os.environ.get("NAVI_CASCADEUR_COM_X", "0.0"))
TARGET_COM_Z = float(os.environ.get("NAVI_CASCADEUR_COM_Z", "0.0"))
REDIRECT_DIRECTIONS = ["B", "BL", "BR", "F", "FL", "FR", "LL", "RR"]
MIN_POSES_PER_FILE = int(os.environ.get("NAVI_CASCADEUR_MIN_POSES_PER_REDIRECT", "8"))
MAX_POSES_PER_FILE = int(os.environ.get("NAVI_CASCADEUR_MAX_POSES_PER_REDIRECT", "16"))

ANALYZE_NAMES = [
	"pelvis",
	"spine_01",
	"spine_03",
	"head",
	"thigh_l",
	"thigh_r",
	"calf_l",
	"calf_r",
	"foot_l",
	"foot_r",
	"upperarm_l",
	"upperarm_r",
	"hand_l",
	"hand_r",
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


def _find_center_of_mass(py_scene):
	objects = list(py_scene.get_scene_objects(with_behaviour="CenterOfMass"))
	if len(objects) == 1:
		return objects[0]
	return _find_transform(py_scene, "Center of mass")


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


def _vec(data_node, frame):
	return np.array(data_node.value(frame), dtype=np.float32)


def _quat(rotation):
	if hasattr(rotation, "to_quaternion"):
		rotation = rotation.to_quaternion()
	if all(hasattr(rotation, attr) for attr in ("w", "x", "y", "z")):
		return np.array(
			[float(rotation.w), float(rotation.x), float(rotation.y), float(rotation.z)],
			dtype=np.float32,
		)
	return np.array(
		[float(rotation.x), float(rotation.y), float(rotation.z), float(rotation.w)],
		dtype=np.float32,
	)


def _quat_delta_degrees(a, b):
	dot = float(abs(np.dot(a, b)))
	dot = max(-1.0, min(1.0, dot))
	return math.degrees(2.0 * math.acos(dot))


def _distance(a, b):
	delta = a - b
	return math.sqrt(float(delta[0]) * float(delta[0]) + float(delta[1]) * float(delta[1]) + float(delta[2]) * float(delta[2]))


def _fmt(value):
	return f"{float(value[0]):.3f},{float(value[1]):.3f},{float(value[2]):.3f}"


def _get_boundary(application_scene):
	try:
		boundary = application_scene.animation_boundary()
		first_frame = int(boundary.first_frame)
		last_frame = int(boundary.last_frame)
		if last_frame >= first_frame:
			return first_frame, last_frame
	except Exception as exc:
		_log(f"[RedirectDynamic] boundary read failed: {exc}")
	return 0, 30


def _valid_frame_values(data_node, first_frame, last_frame):
	valid = []
	for frame in range(first_frame, last_frame + 1):
		try:
			value = _vec(data_node, frame)
			if value.shape[0] >= 3 and np.isfinite(value).all():
				valid.append(frame)
		except Exception:
			continue
	return valid


def _key_transform_object(model, edit_scene, transform_node, frame):
	layer_id = edit_scene.lv.unwrap().layer_id_by_obj_id(transform_node.raw_id)
	model.layers_editor().set_fixed_interpolation_or_key_if_need(layer_id, frame, True)


def _normalize_com_xz(py_scene, edit_scene, frame):
	if not NORMALIZE_COM_XZ:
		return None
	com_obj = _find_center_of_mass(py_scene)
	if com_obj is None:
		_log("[RedirectDynamic] com normalize skipped: Center of mass not found")
		return None
	model = edit_scene.me.unwrap()
	com_node = pycsc.TransformUpdate(com_obj, edit_scene)
	pos_node = _position_data(com_node)
	if pos_node is None:
		_log("[RedirectDynamic] com normalize skipped: position data not found")
		return None
	before_pos = np.array(pos_node.value(frame), dtype=np.float32)
	target_pos = np.array([TARGET_COM_X, float(before_pos[1]), TARGET_COM_Z], dtype=np.float32)
	_key_transform_object(model, edit_scene, com_node, frame)
	pos_node.set_value(target_pos, frame)
	edit_scene.su.handle.run_update({pos_node.raw_id}, frame)
	after_pos = np.array(pos_node.value(frame), dtype=np.float32)
	return {
		"before": [float(before_pos[0]), float(before_pos[1]), float(before_pos[2])],
		"after": [float(after_pos[0]), float(after_pos[1]), float(after_pos[2])],
	}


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
				_log(f"[RedirectDynamic] unset failed layer={layer_id} frame={frame}: {exc}")
	try:
		layers_editor.normalize_sections(edit_scene.unwrap())
	except Exception as exc:
		_log(f"[RedirectDynamic] normalize_sections failed: {exc}")
	return removed


def _shrink_boundary(application_scene, frame):
	try:
		boundary = application_scene.animation_boundary()
		boundary.first_frame = frame
		boundary.last_frame = frame
		boundary.first_visible_frame = frame
		boundary.last_visible_frame = frame
	except Exception as exc:
		_log(f"[RedirectDynamic] boundary update failed: {exc}")


def _dedupe_frames(frames, first_frame, last_frame):
	result = []
	seen = set()
	for frame in frames:
		frame = int(max(first_frame, min(last_frame, frame)))
		if frame in seen:
			continue
		seen.add(frame)
		result.append(frame)
	return sorted(result)


def _role_for_frame(frame, first_frame, last_frame, metrics):
	if frame == first_frame:
		return "start"
	if frame == last_frame:
		return "end"
	span = max(1, last_frame - first_frame)
	t = (frame - first_frame) / float(span)
	if metrics.get(frame, {}).get("contactSide") in ("left", "right"):
		return f"{metrics[frame]['contactSide']}_contact"
	if t < 0.28:
		return "redirect_early"
	if t < 0.62:
		return "redirect_mid"
	return "redirect_late"


def _analyze_scene(py_scene, edit_scene, first_frame, last_frame):
	nodes = {}
	for name in ANALYZE_NAMES:
		obj = _find_transform(py_scene, name)
		if obj is None:
			continue
		node = pycsc.TransformUpdate(obj, edit_scene)
		if node.global_pos_data is None:
			continue
		nodes[name] = node

	com_obj = _find_center_of_mass(py_scene)
	com_node = pycsc.TransformUpdate(com_obj, edit_scene) if com_obj is not None else None

	if "pelvis" in nodes:
		valid_frames = _valid_frame_values(nodes["pelvis"].global_pos_data, first_frame, last_frame)
	else:
		valid_frames = list(range(first_frame, last_frame + 1))
	if valid_frames:
		first_frame = min(valid_frames)
		last_frame = max(valid_frames)

	start_quats = {}
	for name, node in nodes.items():
		rot_data = _rotation_data(node)
		if rot_data is None:
			continue
		try:
			start_quats[name] = _quat(rot_data.value(first_frame))
		except Exception:
			continue
	com_rot_data = _rotation_data(com_node) if com_node is not None else None
	com_start_quat = None
	if com_rot_data is not None:
		try:
			com_start_quat = _quat(com_rot_data.value(first_frame))
		except Exception:
			com_start_quat = None

	metrics = {}
	for frame in range(first_frame, last_frame + 1):
		entry = {
			"poseDelta": 0.0,
			"comRotDelta": 0.0,
			"pelvisRotDelta": 0.0,
			"pelvis": None,
			"footL": None,
			"footR": None,
			"footDeltaY": None,
			"contactSide": None,
		}
		total_delta = 0.0
		delta_count = 0
		for name, node in nodes.items():
			rot_data = _rotation_data(node)
			if rot_data is None or name not in start_quats:
				continue
			try:
				rot = _quat(rot_data.value(frame))
				delta = _quat_delta_degrees(start_quats[name], rot)
				total_delta += delta
				delta_count += 1
				if name == "pelvis":
					entry["pelvisRotDelta"] = delta
			except Exception:
				continue
		entry["poseDelta"] = total_delta / max(1, delta_count)
		if com_rot_data is not None and com_start_quat is not None:
			try:
				entry["comRotDelta"] = _quat_delta_degrees(com_start_quat, _quat(com_rot_data.value(frame)))
			except Exception:
				pass

		for key, name in (("pelvis", "pelvis"), ("footL", "foot_l"), ("footR", "foot_r")):
			node = nodes.get(name)
			if node is None:
				continue
			try:
				value = _vec(node.global_pos_data, frame)
				entry[key] = [float(value[0]), float(value[1]), float(value[2])]
			except Exception:
				pass
		if entry["footL"] is not None and entry["footR"] is not None:
			entry["footDeltaY"] = float(entry["footL"][1] - entry["footR"][1])
			z_l = float(entry["footL"][2])
			z_r = float(entry["footR"][2])
			if z_l <= z_r - 0.5:
				entry["contactSide"] = "left"
			elif z_r <= z_l - 0.5:
				entry["contactSide"] = "right"
		metrics[frame] = entry

	span = max(1, last_frame - first_frame)
	frame_count = last_frame - first_frame + 1
	pelvis_path = 0.0
	foot_path = 0.0
	max_pose_delta = 0.0
	max_com_rot_delta = 0.0
	max_pelvis_rot_delta = 0.0
	prev_entry = None
	step_scores = {}
	for frame in range(first_frame, last_frame + 1):
		entry = metrics[frame]
		max_pose_delta = max(max_pose_delta, entry["poseDelta"])
		max_com_rot_delta = max(max_com_rot_delta, entry["comRotDelta"])
		max_pelvis_rot_delta = max(max_pelvis_rot_delta, entry["pelvisRotDelta"])
		if prev_entry is not None:
			pelvis_step = 0.0
			foot_step = 0.0
			if entry["pelvis"] is not None and prev_entry["pelvis"] is not None:
				pelvis_step = _distance(np.array(entry["pelvis"], dtype=np.float32), np.array(prev_entry["pelvis"], dtype=np.float32))
				pelvis_path += pelvis_step
			for foot_key in ("footL", "footR"):
				if entry[foot_key] is not None and prev_entry[foot_key] is not None:
					foot_step = max(
						foot_step,
						_distance(np.array(entry[foot_key], dtype=np.float32), np.array(prev_entry[foot_key], dtype=np.float32)),
					)
			foot_path += foot_step
			contact_bonus = 3.0 if entry.get("contactSide") != prev_entry.get("contactSide") else 0.0
			step_scores[frame] = pelvis_step + (foot_step * 0.5) + entry["poseDelta"] + entry["comRotDelta"] + contact_bonus
		prev_entry = entry

	complexity = pelvis_path + (foot_path * 0.35) + (max_pose_delta * 2.0) + (max_com_rot_delta * 1.5)
	target_count = int(round(8.0 + (complexity / 45.0)))
	target_count = max(MIN_POSES_PER_FILE, min(MAX_POSES_PER_FILE, target_count, frame_count))

	candidates = [first_frame, last_frame]

	# Even coverage keeps short redirects readable even when foot signals are subtle.
	even_count = max(2, min(target_count - 2, int(math.ceil(span / 3.0))))
	for i in range(1, even_count + 1):
		candidates.append(int(round(first_frame + (span * i / float(even_count + 1)))))

	# Foot height minima and foot order changes capture contacts and passing points.
	for foot_key in ("footL", "footR"):
		foot_frames = [
			(frame, metrics[frame][foot_key][2])
			for frame in range(first_frame, last_frame + 1)
			if metrics[frame].get(foot_key) is not None
		]
		for frame, _z in sorted(foot_frames, key=lambda item: item[1])[:4]:
			candidates.append(frame)

	prev_delta = None
	for frame in range(first_frame, last_frame + 1):
		delta = metrics[frame].get("footDeltaY")
		if delta is None:
			continue
		if prev_delta is not None and ((prev_delta <= 0.0 < delta) or (prev_delta >= 0.0 > delta)):
			candidates.extend([frame - 1, frame, frame + 1])
		prev_delta = delta

	# Pose novelty catches body turn moments that feet alone may miss.
	novelty_frames = sorted(
		[(frame, metrics[frame]["poseDelta"]) for frame in range(first_frame, last_frame + 1)],
		key=lambda item: item[1],
		reverse=True,
	)
	for frame, _score in novelty_frames[:6]:
		candidates.append(frame)

	for frame, _score in sorted(step_scores.items(), key=lambda item: item[1], reverse=True)[: max(2, target_count // 2)]:
		candidates.extend([frame - 1, frame])

	selected = _dedupe_frames(candidates, first_frame, last_frame)

	def far_enough(frame, chosen):
		return all(abs(frame - other) >= 2 for other in chosen)

	if len(selected) > target_count:
		kept = [selected[0], selected[-1]]
		middle = selected[1:-1]
		middle_ranked = sorted(
			middle,
			key=lambda frame: (
				step_scores.get(frame, 0.0)
				+ metrics[frame]["poseDelta"]
				+ metrics[frame]["comRotDelta"]
				+ metrics[frame]["pelvisRotDelta"]
			),
			reverse=True,
		)
		kept.extend(middle_ranked[: target_count - 2])
		selected = sorted(set(kept))

	if len(selected) < target_count:
		for frame in range(first_frame, last_frame + 1):
			if frame in selected:
				continue
			if not far_enough(frame, selected) and len(selected) >= max(5, target_count - 2):
				continue
			selected.append(frame)
			selected = sorted(set(selected))
			if len(selected) >= target_count:
				break

	return {
		"firstFrame": first_frame,
		"lastFrame": last_frame,
		"selectedFrames": selected,
		"analysisStats": {
			"frameCount": frame_count,
			"targetCount": target_count,
			"pelvisPath": pelvis_path,
			"footPath": foot_path,
			"maxPoseDelta": max_pose_delta,
			"maxComRotDelta": max_com_rot_delta,
			"maxPelvisRotDelta": max_pelvis_rot_delta,
			"complexity": complexity,
		},
		"metrics": metrics,
	}


def _bake_pose(scene_manager, data_source_manager, direction, source_casc, source_frame, pose_index, role):
	output_name = f"redirect_{direction.lower()}_{pose_index:02d}_{role}_f{source_frame:03d}.casc"
	output_casc = os.path.join(OUTPUT_DIR, output_name)
	os.makedirs(OUTPUT_DIR, exist_ok=True)
	shutil.copy2(source_casc, output_casc)

	data_source_manager.load_scene(output_casc.replace("\\", "/"))
	application_scene = scene_manager.current_scene()
	if application_scene is None:
		raise RuntimeError(f"No current Cascadeur scene after loading: {output_casc}")

	py_scene = pycsc.wrap(application_scene.domain_scene())
	result = {
		"direction": direction,
		"sourceFrame": source_frame,
		"poseIndex": pose_index,
		"poseRole": role,
		"source": source_casc,
		"output": output_casc,
		"maxVerifyDist": None,
		"removedKeys": None,
		"updatedObjects": None,
		"updatedProperties": None,
		"normalizedCom": None,
	}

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
					value = data_node.value(source_frame)
					data_node.set_value(value, TARGET_FRAME)
					updated_raw_ids.add(data_node.raw_id)
					updated_properties += 1
					object_updates += 1
				except Exception as exc:
					_log(f"[RedirectDynamic] set failed direction={direction} frame={source_frame} object={_name_of(obj)}: {exc}")
			if object_updates > 0:
				updated_objects += 1

		if updated_raw_ids:
			edit_scene.su.handle.run_update(updated_raw_ids, TARGET_FRAME)

		max_distance = 0.0
		for name in ANALYZE_NAMES:
			obj = _find_transform(py_scene, name)
			if obj is None:
				continue
			node = pycsc.TransformUpdate(obj, edit_scene)
			if node.global_pos_data is None:
				continue
			try:
				source_pos = _vec(node.global_pos_data, source_frame)
				target_pos = _vec(node.global_pos_data, TARGET_FRAME)
				if source_pos.shape[0] < 3 or target_pos.shape[0] < 3:
					continue
				if not np.isfinite(source_pos).all() or not np.isfinite(target_pos).all():
					continue
				max_distance = max(max_distance, _distance(source_pos, target_pos))
			except Exception:
				continue

		removed = _remove_non_target_keys(edit_scene, TARGET_FRAME)
		try:
			edit_scene.me.unwrap().fit_animation_size_by_layers()
		except Exception as exc:
			_log(f"[RedirectDynamic] fit_animation_size_by_layers failed: {exc}")
		edit_scene.sess.unwrap().set_current_frame(TARGET_FRAME)
		result["normalizedCom"] = _normalize_com_xz(py_scene, edit_scene, TARGET_FRAME)
		result["maxVerifyDist"] = max_distance
		result["removedKeys"] = removed
		result["updatedObjects"] = updated_objects
		result["updatedProperties"] = updated_properties

	py_scene.edit(f"Bake redirect dynamic {direction} {role} frame {source_frame}", edit_callback)
	_shrink_boundary(application_scene, TARGET_FRAME)
	save_result = data_source_manager.save_current_scene()
	result["saveResult"] = str(save_result)
	_log(
		f"[RedirectDynamic] baked direction={direction} index={pose_index:02d} frame={source_frame} "
		f"role={role} output={output_casc}"
	)
	return result


def _analyze_file(scene_manager, data_source_manager, direction, input_casc):
	data_source_manager.load_scene(input_casc.replace("\\", "/"))
	application_scene = scene_manager.current_scene()
	if application_scene is None:
		raise RuntimeError(f"No current Cascadeur scene after loading: {input_casc}")

	first_frame, last_frame = _get_boundary(application_scene)
	py_scene = pycsc.wrap(application_scene.domain_scene())
	analysis = {}

	def edit_callback(edit_scene):
		analysis.update(_analyze_scene(py_scene, edit_scene, first_frame, last_frame))

	py_scene.edit(f"Analyze redirect dynamic {direction}", edit_callback)
	analysis["direction"] = direction
	analysis["input"] = input_casc
	_log(
		f"[RedirectDynamic] analyzed direction={direction} range={analysis['firstFrame']}-{analysis['lastFrame']} "
		f"selected={analysis['selectedFrames']}"
	)
	return analysis


def main():
	if os.path.exists(LOG_PATH):
		os.remove(LOG_PATH)

	application = csc.app.get_application()
	scene_manager = application.get_scene_manager()
	data_source_manager = application.get_data_source_manager()

	_log(f"[RedirectDynamic] source_dir={SOURCE_DIR}")
	_log(f"[RedirectDynamic] output_dir={OUTPUT_DIR}")
	_log(f"[RedirectDynamic] min_poses={MIN_POSES_PER_FILE} max_poses={MAX_POSES_PER_FILE}")

	analyses = []
	results = []
	for direction in REDIRECT_DIRECTIONS:
		input_casc = os.path.join(SOURCE_DIR, f"AS_M_CombatIdle_to_Walk_redirect_{direction}.casc")
		if not os.path.exists(input_casc):
			raise RuntimeError(f"Input Cascadeur scene was not found: {input_casc}")
		analysis = _analyze_file(scene_manager, data_source_manager, direction, input_casc)
		analyses.append(analysis)
		for pose_index, frame in enumerate(analysis["selectedFrames"]):
			role = _role_for_frame(frame, analysis["firstFrame"], analysis["lastFrame"], analysis["metrics"])
			results.append(_bake_pose(scene_manager, data_source_manager, direction, input_casc, frame, pose_index, role))

	os.makedirs(os.path.dirname(SUMMARY_JSON), exist_ok=True)
	with open(SUMMARY_JSON, "w", encoding="utf-8") as json_file:
		json.dump({"analyses": analyses, "poses": results}, json_file, ensure_ascii=False, indent=2)
		json_file.write("\n")

	os.makedirs(os.path.dirname(SUMMARY_CSV), exist_ok=True)
	with open(SUMMARY_CSV, "w", encoding="utf-8", newline="") as csv_file:
		fieldnames = [
			"direction",
			"poseIndex",
			"sourceFrame",
			"poseRole",
			"output",
			"maxVerifyDist",
			"removedKeys",
			"updatedObjects",
			"updatedProperties",
		]
		writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
		writer.writeheader()
		for result in results:
			writer.writerow({key: result.get(key) for key in fieldnames})

	_log(f"[RedirectDynamic] pose_count={len(results)}")
	_log(f"[RedirectDynamic] summary_json={SUMMARY_JSON}")
	_log(f"[RedirectDynamic] summary_csv={SUMMARY_CSV}")
	_log("[RedirectDynamic] done")


try:
	main()
except Exception:
	_log("[RedirectDynamic] failed")
	_log(traceback.format_exc())
	sys.exit(1)
