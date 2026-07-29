# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
import json
import math
import os
import traceback

import unreal


DEFAULT_ASSET_PATH = "/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Walk/MH_M_Neutral_Walk_Loop_F"
ASSET_PATH = os.environ.get("NAVI_ANIMSEQUENCE_PATH", DEFAULT_ASSET_PATH)
OUTPUT_DIR = os.environ.get("NAVI_POSE_RICH_OUTPUT_DIR", r"C:\UE5\AnimAutomation\UE_Sequence_Trajectory_Rich")

PRIMARY_BONES = (
	"root",
	"pelvis",
	"spine_01",
	"spine_02",
	"spine_03",
	"neck_01",
	"head",
	"clavicle_l",
	"upperarm_l",
	"lowerarm_l",
	"hand_l",
	"clavicle_r",
	"upperarm_r",
	"lowerarm_r",
	"hand_r",
	"thigh_l",
	"calf_l",
	"foot_l",
	"ball_l",
	"thigh_r",
	"calf_r",
	"foot_r",
	"ball_r",
	"bigtoe_01_l",
	"bigtoe_02_l",
	"bigtoe_01_r",
	"bigtoe_02_r",
)

WEAPON_OR_IK_CANDIDATES = (
	"weapon",
	"weapon_l",
	"weapon_r",
	"ik_hand_gun",
	"ik_hand_l",
	"ik_hand_r",
	"ik_foot_l",
	"ik_foot_r",
)


def _asset_name(asset_path: str) -> str:
	return asset_path.rstrip("/").split("/")[-1].split(".")[0]


def _output_path(asset_path: str) -> str:
	return os.path.join(OUTPUT_DIR, _asset_name(asset_path) + ".pose-rich.json")


def _get_translation(transform):
	for name in ("translation", "location"):
		try:
			value = getattr(transform, name)
			if value is not None:
				return value
		except Exception:
			pass
		try:
			value = transform.get_editor_property(name)
			if value is not None:
				return value
		except Exception:
			pass
	return None


def _get_rotation(transform):
	try:
		return transform.rotation
	except Exception:
		pass
	try:
		return transform.get_editor_property("rotation")
	except Exception:
		return None


def _vector_to_list(vector):
	if vector is None:
		return None
	return [
		round(float(getattr(vector, "x", 0.0)), 6),
		round(float(getattr(vector, "y", 0.0)), 6),
		round(float(getattr(vector, "z", 0.0)), 6),
	]


def _quat_to_tuple(quat):
	if quat is None:
		return None
	return (
		float(getattr(quat, "x", 0.0)),
		float(getattr(quat, "y", 0.0)),
		float(getattr(quat, "z", 0.0)),
		float(getattr(quat, "w", 1.0)),
	)


def _quat_to_yaw_deg(quat):
	x, y, z, w = quat
	siny_cosp = 2.0 * (w * z + x * y)
	cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
	return math.degrees(math.atan2(siny_cosp, cosy_cosp))


def _normalize_angle_deg(angle):
	while angle > 180.0:
		angle -= 360.0
	while angle < -180.0:
		angle += 360.0
	return angle


def _distance_2d(a, b):
	if a is None or b is None:
		return None
	dx = a[0] - b[0]
	dy = a[1] - b[1]
	return math.sqrt(dx * dx + dy * dy)


def _safe_divide(value, divisor):
	return value / divisor if divisor > 0.0 else 0.0


def _make_pose_options():
	options = unreal.AnimPoseEvaluationOptions()
	options.evaluation_type = unreal.AnimDataEvalType.RAW
	options.extract_root_motion = False
	options.incorporate_root_motion_into_pose = True
	return options


def _get_bone_pose_local(pose, bone_name):
	try:
		return unreal.AnimPoseExtensions.get_bone_pose(pose, bone_name, unreal.AnimPoseSpaces.LOCAL)
	except Exception:
		return unreal.AnimPoseExtensions.get_bone_pose(pose, unreal.Name(bone_name), unreal.AnimPoseSpaces.LOCAL)


def _get_bone_chain_to_root(anim_seq, bone_name):
	try:
		path = unreal.AnimationLibrary.find_bone_path_to_root(anim_seq, bone_name)
	except Exception:
		path = unreal.AnimationLibrary.find_bone_path_to_root(anim_seq, unreal.Name(bone_name))
	chain = [str(item) for item in reversed(path)]
	if not chain:
		raise RuntimeError("empty bone chain")
	return chain


def _sample_component_transform(anim_seq, pose, bone_name):
	transform = unreal.Transform()
	for bone in _get_bone_chain_to_root(anim_seq, bone_name):
		local_transform = _get_bone_pose_local(pose, bone)
		transform = unreal.MathLibrary.compose_transforms(local_transform, transform)
	return transform


def _sample_bone(anim_seq, pose, bone_name):
	transform = _sample_component_transform(anim_seq, pose, bone_name)
	position = _vector_to_list(_get_translation(transform))
	quat = _quat_to_tuple(_get_rotation(transform))
	return {
		"position": position,
		"yawDeg": round(_normalize_angle_deg(_quat_to_yaw_deg(quat)), 6) if quat else None,
		# Full component(world)-space rotation [x, y, z, w]. Needed to reconstruct
		# foot/toe orientation (roll/pitch), not just yaw. Added 2026-06-19.
		"rotation": [round(c, 6) for c in quat] if quat else None,
	}


def _load_anim_sequence(asset_path):
	anim_seq = unreal.EditorAssetLibrary.load_asset(asset_path)
	if anim_seq is None:
		raise RuntimeError(f"failed to load asset: {asset_path}")
	return anim_seq


def _frame_rate(anim_seq, frame_count):
	play_length = float(anim_seq.get_play_length())
	return _safe_divide(frame_count - 1, play_length)


def _sample_asset(asset_path):
	anim_seq = _load_anim_sequence(asset_path)
	asset_name = _asset_name(asset_path)
	frame_count = int(anim_seq.get_editor_property("number_of_sampled_keys"))
	frame_rate = _frame_rate(anim_seq, frame_count)
	play_length = float(anim_seq.get_play_length())
	options = _make_pose_options()

	bone_names = list(PRIMARY_BONES) + list(WEAPON_OR_IK_CANDIDATES)
	available = {}
	missing = {}
	samples = []

	for frame in range(frame_count):
		time_value = play_length if frame == frame_count - 1 else _safe_divide(frame, frame_rate)
		pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim_seq, time_value, options)
		bones = {}
		for bone_name in bone_names:
			if available.get(bone_name) is False:
				continue
			try:
				bones[bone_name] = _sample_bone(anim_seq, pose, bone_name)
				available[bone_name] = True
			except Exception as exc:
				available[bone_name] = False
				missing[bone_name] = f"{type(exc).__name__}: {exc}"
		sample = {"frame": frame, "time": round(time_value, 9), "bones": bones}
		samples.append(sample)

	# Small pose-quality metrics that need upper body and weapon/IK candidates.
	for sample in samples:
		bones = sample["bones"]
		pelvis = bones.get("pelvis", {}).get("position")
		head = bones.get("head", {}).get("position")
		hand_l = bones.get("hand_l", {}).get("position")
		hand_r = bones.get("hand_r", {}).get("position")
		foot_l = bones.get("foot_l", {}).get("position")
		foot_r = bones.get("foot_r", {}).get("position")
		sample["metrics"] = {
			"headToPelvis2dCm": round(_distance_2d(head, pelvis), 6) if head and pelvis else None,
			"handDistance2dCm": round(_distance_2d(hand_l, hand_r), 6) if hand_l and hand_r else None,
			"footDistance2dCm": round(_distance_2d(foot_l, foot_r), 6) if foot_l and foot_r else None,
			"pelvisYawDeg": bones.get("pelvis", {}).get("yawDeg"),
			"spine03YawDeg": bones.get("spine_03", {}).get("yawDeg"),
			"headYawDeg": bones.get("head", {}).get("yawDeg"),
			"handLYawDeg": bones.get("hand_l", {}).get("yawDeg"),
			"handRYawDeg": bones.get("hand_r", {}).get("yawDeg"),
		}

	present_bones = [name for name in bone_names if available.get(name)]
	payload = {
		"schemaVersion": 1,
		"generatedAt": datetime.datetime.now().isoformat(timespec="seconds"),
		"sourceAssetPath": asset_path,
		"assetName": asset_name,
		"summary": {
			"frameCount": frame_count,
			"playLengthSec": round(play_length, 6),
			"frameRate": round(frame_rate, 6),
			"sampledBoneCount": len(present_bones),
			"sampledBones": present_bones,
			"missingBones": missing,
			"weaponOrIkBonesPresent": [name for name in WEAPON_OR_IK_CANDIDATES if available.get(name)],
		},
		"notes": [
			"Rich pose sampler for Motion Pattern Learning.",
			"Weapon objects are only represented here if the UE skeleton exposes weapon/IK candidate bones.",
			"Frame numbers are source provenance only; do not use them as guide-pose timing.",
		],
		"samples": samples,
	}
	return payload


def main():
	os.makedirs(OUTPUT_DIR, exist_ok=True)
	out_path = _output_path(ASSET_PATH)
	try:
		payload = _sample_asset(ASSET_PATH)
		with open(out_path, "w", encoding="utf-8") as handle:
			json.dump(payload, handle, ensure_ascii=False, indent=2)
		unreal.log(f"[PoseRich] wrote {out_path}")
	except Exception:
		err_path = out_path + ".error.txt"
		with open(err_path, "w", encoding="utf-8") as handle:
			handle.write(traceback.format_exc())
		raise


main()
