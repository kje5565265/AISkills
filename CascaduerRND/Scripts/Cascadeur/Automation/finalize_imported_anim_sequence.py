# -*- coding: utf-8 -*-
import math
import os
import sys

import unreal


ANIM_PATH = os.environ.get("NAVI_UE_ANIM_PATH", "/Game/_Test/Cascadeur/Ho/Ho_BasePose_Final_002_new_rootmotion_baked")
ENABLE_ROOT_MOTION = os.environ.get("NAVI_UE_ENABLE_ROOT_MOTION", "0").lower() in ("1", "true", "yes", "on")
FORCE_ROOT_LOCK = os.environ.get("NAVI_UE_FORCE_ROOT_LOCK", "0").lower() in ("1", "true", "yes", "on")
STABILIZE_HEAD_NECK = os.environ.get("NAVI_UE_STABILIZE_HEAD_NECK", "1").lower() in ("1", "true", "yes", "on")
LOG_PREFIX = os.environ.get("NAVI_UE_LOG_PREFIX", "CascadeurAnimFinalize")
HEAD_NECK_BONES = ["neck_01", "neck_02", "head"]
VERIFY_FRAMES = [0, 20, 30, 60]
# Upper-body smoothing (all-AI wrist/weapon tremble fix). Tremble = body (root/pelvis/spine)
# position jerk carrying the held arm, not the arm itself; can't be fixed in casc (IK hand is
# rig-recomputed). Smooth the baked UE tracks: arm rotation strong, spine rotation moderate
# (keep sway rhythm), position moderate (kill body jerk, keep bob). rhythmB recipe.
SMOOTH_UPPER = os.environ.get("NAVI_UE_SMOOTH_UPPER", "1").lower() in ("1", "true", "yes", "on")
SMOOTH_ARM_BONES = ["clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "hand_l", "hand_r", "weapon_l", "weapon_r", "lowerarm_twist_01_l", "lowerarm_twist_01_r", "lowerarm_twist_02_l", "lowerarm_twist_02_r", "upperarm_twist_01_l", "upperarm_twist_01_r", "upperarm_twist_02_l", "upperarm_twist_02_r"]
SMOOTH_SPINE_BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
SMOOTH_POS_BONES = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "hand_l", "hand_r"]
SMOOTH_W_ARM = int(os.environ.get("NAVI_UE_SMOOTH_W_ARM", "12"))
SMOOTH_W_SPINE = int(os.environ.get("NAVI_UE_SMOOTH_W_SPINE", "4"))
SMOOTH_W_POS = int(os.environ.get("NAVI_UE_SMOOTH_W_POS", "4"))


def _vector_text(Vector):
	return f"x={Vector.x:.3f}, y={Vector.y:.3f}, z={Vector.z:.3f}"


def _inspect_bone(Anim, BoneName):
	length = Anim.get_play_length()
	start = unreal.AnimationLibrary.get_bone_pose_for_time(Anim, BoneName, 0.0, False)
	end = unreal.AnimationLibrary.get_bone_pose_for_time(Anim, BoneName, length, False)
	delta = end.translation - start.translation
	dist = math.sqrt(delta.x * delta.x + delta.y * delta.y + delta.z * delta.z)
	unreal.log(f"[{LOG_PREFIX}] {BoneName}: delta=({_vector_text(delta)}) dist={dist:.3f}")


def _as_quat(RotationValue):
	if all(hasattr(RotationValue, attr) for attr in ("x", "y", "z", "w")):
		return RotationValue
	return unreal.MathLibrary.conv_rotator_to_quaternion(RotationValue)


def _quat_angle_degrees(A, B):
	dot = abs(A.x * B.x + A.y * B.y + A.z * B.z + A.w * B.w)
	dot = max(-1.0, min(1.0, dot))
	return math.degrees(2.0 * math.acos(dot))


def _stabilize_head_neck(Anim):
	controller = Anim.controller
	if controller is None:
		unreal.log_warning(f"[{LOG_PREFIX}] Head/neck stabilization skipped: controller is not available")
		return

	num_frames = unreal.AnimationLibrary.get_num_frames(Anim)
	if num_frames <= 0:
		unreal.log_warning(f"[{LOG_PREFIX}] Head/neck stabilization skipped: no frames")
		return

	for bone_name in HEAD_NECK_BONES:
		bone = unreal.Name(bone_name)
		if not unreal.AnimationLibrary.does_bone_name_exist(Anim, bone):
			unreal.log_warning(f"[{LOG_PREFIX}] Head/neck stabilization skipped for {bone_name}: bone was not found")
			continue

		base_pose = unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, bone, 0, False)
		base_rot = _as_quat(base_pose.rotation)
		pos_keys = []
		rot_keys = []
		scale_keys = []
		for frame in range(num_frames):
			pose = unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, bone, frame, False)
			pos_keys.append(pose.translation)
			rot_keys.append(base_rot)
			scale_keys.append(pose.scale3d)

		controller.open_bracket(f"Stabilize head/neck rotation: {bone_name}")
		try:
			try:
				controller.add_bone_curve(bone, False)
			except Exception:
				pass
			controller.set_bone_track_keys(bone, pos_keys, rot_keys, scale_keys, True)
		finally:
			controller.close_bracket()

		unreal.log(f"[{LOG_PREFIX}] Stabilized {bone_name} rotation keys to frame 0 across {num_frames} frames")


def _verify_head_neck(Anim):
	num_frames = unreal.AnimationLibrary.get_num_frames(Anim)
	if num_frames <= 0:
		return

	for bone_name in HEAD_NECK_BONES:
		bone = unreal.Name(bone_name)
		if not unreal.AnimationLibrary.does_bone_name_exist(Anim, bone):
			continue

		base_pose = unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, bone, 0, False)
		base_rot = _as_quat(base_pose.rotation)
		for frame in VERIFY_FRAMES:
			if frame >= num_frames:
				continue
			pose = unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, bone, frame, False)
			angle = _quat_angle_degrees(base_rot, _as_quat(pose.rotation))
			unreal.log(f"[{LOG_PREFIX}] HeadVerify {bone_name} frame={frame} angleFromFrame0={angle:.6f}deg")


def _smooth_quats(Quats, Window):
	aligned = [list(q) for q in Quats]
	for i in range(1, len(aligned)):
		if sum(aligned[i][k] * aligned[i - 1][k] for k in range(4)) < 0:
			aligned[i] = [-c for c in aligned[i]]
	out = []
	for i in range(len(aligned)):
		a = max(0, i - Window)
		b = min(len(aligned), i + Window + 1)
		m = [sum(aligned[j][k] for j in range(a, b)) / (b - a) for k in range(4)]
		norm = math.sqrt(sum(c * c for c in m)) or 1.0
		out.append(unreal.Quat(m[0] / norm, m[1] / norm, m[2] / norm, m[3] / norm))
	return out


def _smooth_vecs(Vecs, Window):
	out = []
	for i in range(len(Vecs)):
		a = max(0, i - Window)
		b = min(len(Vecs), i + Window + 1)
		out.append(unreal.Vector(
			sum(Vecs[j][0] for j in range(a, b)) / (b - a),
			sum(Vecs[j][1] for j in range(a, b)) / (b - a),
			sum(Vecs[j][2] for j in range(a, b)) / (b - a)))
	return out


def _smooth_upper_body(Anim):
	controller = Anim.controller
	if controller is None:
		unreal.log_warning(f"[{LOG_PREFIX}] Upper-body smoothing skipped: controller is not available")
		return
	num_frames = unreal.AnimationLibrary.get_num_frames(Anim)
	if num_frames <= 0:
		return
	all_bones = set(SMOOTH_ARM_BONES) | set(SMOOTH_SPINE_BONES) | set(SMOOTH_POS_BONES)
	smoothed = 0
	for bone_name in sorted(all_bones):
		bone = unreal.Name(bone_name)
		if not unreal.AnimationLibrary.does_bone_name_exist(Anim, bone):
			continue
		poses = [unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, bone, f, False) for f in range(num_frames)]
		pos_raw = [[p.translation.x, p.translation.y, p.translation.z] for p in poses]
		scales = [p.scale3d for p in poses]
		quats = []
		for p in poses:
			q = _as_quat(p.rotation)
			quats.append([q.x, q.y, q.z, q.w])
		if bone_name in SMOOTH_ARM_BONES:
			rot_keys = _smooth_quats(quats, SMOOTH_W_ARM)
		elif bone_name in SMOOTH_SPINE_BONES:
			rot_keys = _smooth_quats(quats, SMOOTH_W_SPINE)
		else:
			rot_keys = [unreal.Quat(q[0], q[1], q[2], q[3]) for q in quats]
		if bone_name in SMOOTH_POS_BONES:
			pos_keys = _smooth_vecs(pos_raw, SMOOTH_W_POS)
		else:
			pos_keys = [p.translation for p in poses]
		controller.open_bracket(f"Smooth upper body: {bone_name}")
		try:
			try:
				controller.add_bone_curve(bone, False)
			except Exception:
				pass
			controller.set_bone_track_keys(bone, pos_keys, rot_keys, scales, True)
		finally:
			controller.close_bracket()
		smoothed += 1
	unreal.log(f"[{LOG_PREFIX}] Smoothed upper-body bones={smoothed} (armW={SMOOTH_W_ARM} spineW={SMOOTH_W_SPINE} posW={SMOOTH_W_POS})")


def main():
	anim = unreal.load_asset(ANIM_PATH)
	if not isinstance(anim, unreal.AnimSequence):
		unreal.log_error(f"[{LOG_PREFIX}] AnimSequence was not found: {ANIM_PATH}")
		sys.exit(1)

	anim.set_editor_property("enable_root_motion", ENABLE_ROOT_MOTION)
	anim.set_editor_property("force_root_lock", FORCE_ROOT_LOCK)
	if STABILIZE_HEAD_NECK:
		_stabilize_head_neck(anim)
	if SMOOTH_UPPER:
		_smooth_upper_body(anim)
	unreal.EditorAssetLibrary.save_loaded_asset(anim)

	skeleton = anim.get_editor_property("skeleton")
	unreal.log(f"[{LOG_PREFIX}] Anim={ANIM_PATH}")
	unreal.log(f"[{LOG_PREFIX}] Skeleton={skeleton.get_path_name() if skeleton else 'None'}")
	unreal.log(f"[{LOG_PREFIX}] Length={anim.get_play_length():.3f}s Frames={unreal.AnimationLibrary.get_num_frames(anim)}")
	unreal.log(f"[{LOG_PREFIX}] EnableRootMotion={anim.get_editor_property('enable_root_motion')} ForceRootLock={anim.get_editor_property('force_root_lock')}")
	unreal.log(f"[{LOG_PREFIX}] StabilizeHeadNeck={STABILIZE_HEAD_NECK}")

	for bone_name in ["root", "pelvis", "foot_l", "foot_r", "hand_l", "hand_r", "weapon_l", "weapon_r"]:
		try:
			_inspect_bone(anim, bone_name)
		except Exception as exc:
			unreal.log_warning(f"[{LOG_PREFIX}] Failed to inspect {bone_name}: {exc}")

	_verify_head_neck(anim)


if __name__ == "__main__":
	main()
