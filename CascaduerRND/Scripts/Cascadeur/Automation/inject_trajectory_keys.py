# -*- coding: utf-8 -*-
"""
Phase 5: Cascadeur position-only trajectory key 주입 (매뉴얼 정식 API 기반).

매뉴얼 정식 흐름:
  1. Application 진입 → current_scene() → view.Scene
  2. view_scene → domain_scene() → csc.domain.Scene
  3. domain_scene.modify("label", lambda modelEditor, updateEditor, scene: ...)
     (또는 modify_update, modify_with_session, modify_update_with_session)
  4. 콜백 내부:
     - object_id = modelEditor.get_viewer().get_objects(target_node)[0]
     - behaviour_id = behaviour_viewer.behaviour_id(object_id, "Transform")
     - data_id = behaviour_viewer.get_behaviour_data(behaviour_id, "<position_property>")
     - regular_data = updateEditor.get_node_by_id(data_id)
     - regular_data.set_value(np.array([x, y, z], dtype=np.float32), frame)  ← csc.update.RegularData 정식 API

매뉴얼만으로 미확정 항목 (1회 discovery 모드로 dynamic dump):
  - Application 진입 함수명
  - view.Scene → domain.Scene 변환 메서드
  - Transform behaviour 의 position property 이름
  - set_value 의 정확한 값 형식

환경변수:
  NAVI_TRAJECTORY_KEYS_JSON       주입할 .cascadeur-keys.json 경로 (필수)
  NAVI_CASCADEUR_INPUT_CASC       대상 .casc scene 경로 (필수)
  NAVI_CASCADEUR_OUTPUT_FBX       FBX export 경로 (선택)
  NAVI_CASCADEUR_LOG_PATH         로그 경로 (선택)
  NAVI_TRAJECTORY_DISCOVER        "1" 이면 discovery 모드만 실행 (주입 안 함)
  NAVI_TRANSFORM_POSITION_PROPERTY  Transform behaviour 의 position property 이름 override
                                   (기본: discovery 결과 기반 후보 자동 시도)

실행 (Cascadeur GUI 또는 CLI):
  PowerShell:
    $env:NAVI_TRAJECTORY_DISCOVER = "1"
    $scriptPath = "<path_to_this_script>"
    & $env:NAVI_CASCADEUR_EXE --run-python-code "exec(open(r'$scriptPath', encoding='utf-8').read())"

  discovery 결과 로그 보고 정확한 진입점/property 이름 확인 → discovery 끄고 본격 주입
"""

import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone

import numpy as np


# ---------- 환경변수 / 상수 ----------

PROJECT_ROOT = os.environ.get("NAVI_PROJECT_ROOT", os.getcwd())
TRAJECTORY_KEYS_JSON = os.environ.get("NAVI_TRAJECTORY_KEYS_JSON", "")
INPUT_CASC = os.environ.get("NAVI_CASCADEUR_INPUT_CASC", "")
WORKING_CASC_OVERRIDE = os.environ.get("NAVI_CASCADEUR_WORKING_CASC", "")
WORKING_CASC_DIR = os.environ.get("NAVI_CASCADEUR_WORKING_DIR", os.path.join(PROJECT_ROOT, "Local", "Working", "inject"))
OUTPUT_FBX = os.environ.get("NAVI_CASCADEUR_OUTPUT_FBX", "")
LOG_PATH = os.environ.get(
	"NAVI_CASCADEUR_LOG_PATH",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "cascadeur_inject_trajectory_keys.txt"),
)
DISCOVER_MODE = os.environ.get("NAVI_TRAJECTORY_DISCOVER", "0").lower() in ("1", "true", "yes")
POSITION_PROPERTY_OVERRIDE = os.environ.get("NAVI_TRANSFORM_POSITION_PROPERTY", "")

# === batch 모드 환경변수 (신규 dev-plan §4.2.2, 2026-05-05 추가) ===
BATCH_MODE = os.environ.get("NAVI_CASCADEUR_BATCH_MODE", "0").lower() in ("1", "true", "yes")
BATCH_KEYS_LIST_FILE = os.environ.get("NAVI_TRAJECTORY_BATCH_KEYS_LIST", "")
BATCH_OUTPUT_DIR = os.environ.get(
	"NAVI_CASCADEUR_BATCH_OUTPUT_DIR",
	os.path.join(WORKING_CASC_DIR, "batch", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%S")),
)

EXPECTED_SCHEMA_VERSION = 2
PREVIEW_EPSILON_CM = 0.001

# 후보 진입점 (매뉴얼에서 미확정 — 1회 discovery 후 확정)
APPLICATION_ENTRY_CANDIDATES = (
	("csc.app.get_application", lambda csc: csc.app.get_application()),
	("csc.app.Application.instance", lambda csc: csc.app.Application.instance()),
	("csc.app.application", lambda csc: csc.app.application()),
	("csc.Application.instance", lambda csc: csc.Application.instance()),
)

VIEW_SCENE_ENTRY_CANDIDATES = (
	("application.current_scene", lambda application: application.current_scene()),
	("application.get_scene_manager().current_scene", lambda application: application.get_scene_manager().current_scene()),
)

# view.Scene → domain.Scene 변환 후보
DOMAIN_SCENE_GETTER_CANDIDATES = (
	"domain_scene",
	"domain",
	"get_domain_scene",
	"as_domain",
)

# Transform behaviour의 position property 후보
POSITION_PROPERTY_CANDIDATES = (
	"local_position",
	"position",
	"translation",
	"local_pos",
	"pos",
	"local_translation",
)

# modify_with_session 계열은 매뉴얼 예제의 4 인자 콜백을 그대로 받는다.
MODIFY_METHOD_CANDIDATES = (
	("modify_update_with_session", True),
	("modify_with_session", True),
	("modify_update", False),
	("modify", False),
)


# ---------- 로그 ----------

def _log(message):
	# 로그 파일은 utf-8 로 정상 작성 (모든 문자 보존)
	if LOG_PATH:
		try:
			os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
			with open(LOG_PATH, "a", encoding="utf-8") as log_file:
				log_file.write(message + "\n")
		except Exception:
			pass
	# Cascadeur 의 log_catcher 가 stdout 인코딩 (보통 cp949 — 한국 윈도우) 으로 기록.
	# em-dash / 한글 등 비 ASCII 문자가 들어오면 UnicodeEncodeError → 스크립트 종료 위험.
	# 따라서 print 는 인코딩 안전 처리 (실패 시 ASCII fallback, 그래도 실패하면 silent skip).
	try:
		print(message)
	except UnicodeEncodeError:
		try:
			print(message.encode("ascii", errors="replace").decode("ascii"))
		except Exception:
			pass
	except Exception:
		pass


def _dump(label, obj, max_count=80):
	if obj is None:
		_log(f"  [dump] {label} = None")
		return
	members = [m for m in dir(obj) if not m.startswith("_")]
	_log(f"  [dump] {label} ({type(obj).__name__}) members ({len(members)}):")
	for m in members[:max_count]:
		_log(f"    - {m}")


def _dump_value(label, value):
	try:
		_log(f"  [dump] {label}: type={type(value).__name__}, value={value!r}")
	except Exception as exc:
		_log(f"  [dump] {label}: repr 실패 — {exc}")


# ---------- 스키마 가드 ----------

def _validate_schema(payload, json_path):
	version = payload.get("version")
	if version != EXPECTED_SCHEMA_VERSION:
		raise RuntimeError(f"version 불일치: expected={EXPECTED_SCHEMA_VERSION}, actual={version}, file={json_path}")
	target_node = payload.get("targetNode")
	if not isinstance(target_node, str) or not target_node:
		raise RuntimeError(f"targetNode 누락 또는 비어있음 — file={json_path}")
	fallback_nodes = payload.get("fallbackNodes", [])
	if not isinstance(fallback_nodes, list):
		raise RuntimeError(f"fallbackNodes 는 list 여야 함 — actual={fallback_nodes!r}")
	for fallback_index, fallback_node in enumerate(fallback_nodes):
		if not isinstance(fallback_node, str) or not fallback_node:
			raise RuntimeError(f"fallbackNodes[{fallback_index}] 는 비어있지 않은 string 이어야 함")
	unit = payload.get("unit")
	if unit != "cm":
		raise RuntimeError(f"unit 은 cm 이어야 함 — actual={unit!r}, file={json_path}")
	basis = payload.get("basis")
	if not isinstance(basis, str) or not basis:
		raise RuntimeError(f"basis 누락 또는 비어있음 — file={json_path}")
	target_basis = payload.get("targetBasis")
	if not isinstance(target_basis, str) or not target_basis:
		raise RuntimeError(f"targetBasis 누락 또는 비어있음 — file={json_path}")
	position_space = payload.get("positionSpace")
	if position_space != "local":
		raise RuntimeError(f"positionSpace 은 local 이어야 함 — actual={position_space!r}, file={json_path}")
	if payload.get("writePelvisCompensation", False):
		raise RuntimeError("writePelvisCompensation=true 는 현재 position-only 주입 스크립트에서 지원하지 않음")
	matrix = payload.get("conversionMatrix")
	if not isinstance(matrix, list) or len(matrix) != 3:
		raise RuntimeError(f"conversionMatrix 는 3x3 list 여야 함 — file={json_path}")
	for row_index, row in enumerate(matrix):
		if not isinstance(row, list) or len(row) != 3:
			raise RuntimeError(f"conversionMatrix[{row_index}] 길이가 3 이어야 함")
		for column_index, value in enumerate(row):
			if not isinstance(value, (int, float)) or isinstance(value, bool):
				raise RuntimeError(f"conversionMatrix[{row_index}][{column_index}] 가 숫자가 아님: {value!r}")
	clip_policy = payload.get("clipPolicy")
	if not isinstance(clip_policy, dict):
		raise RuntimeError(f"clipPolicy 누락 — file={json_path}")
	for required_key in ("startFrame", "endFrame", "endFrameInclusive"):
		if required_key not in clip_policy:
			raise RuntimeError(f"clipPolicy.{required_key} 누락")
	start_frame = clip_policy["startFrame"]
	end_frame = clip_policy["endFrame"]
	end_frame_inclusive = clip_policy["endFrameInclusive"]
	if not isinstance(start_frame, int) or isinstance(start_frame, bool):
		raise RuntimeError(f"clipPolicy.startFrame 은 int 여야 함 — actual={start_frame!r}")
	if not isinstance(end_frame, int) or isinstance(end_frame, bool):
		raise RuntimeError(f"clipPolicy.endFrame 은 int 여야 함 — actual={end_frame!r}")
	if not isinstance(end_frame_inclusive, bool):
		raise RuntimeError(f"clipPolicy.endFrameInclusive 은 bool 이어야 함 — actual={end_frame_inclusive!r}")
	if end_frame < start_frame:
		raise RuntimeError(f"clipPolicy frame range 불일치 — start={start_frame}, end={end_frame}")
	keys = payload.get("keys")
	if not isinstance(keys, list) or len(keys) == 0:
		raise RuntimeError("keys 누락 또는 비어있음")
	expected_len = end_frame - start_frame + (1 if end_frame_inclusive else 0)
	if len(keys) != expected_len:
		raise RuntimeError(f"keys 길이 불일치: expected={expected_len}, actual={len(keys)}")
	for key_index, key in enumerate(keys):
		if not isinstance(key, dict):
			raise RuntimeError(f"keys[{key_index}] 는 object 여야 함")
		expected_frame = start_frame + key_index
		frame = key.get("frame")
		if frame != expected_frame:
			raise RuntimeError(f"keys[{key_index}].frame 불일치: expected={expected_frame}, actual={frame!r}")
		position = key.get("position")
		if not isinstance(position, list) or len(position) != 3:
			raise RuntimeError(f"keys[{key_index}].position 은 3개 숫자 list 여야 함")
		for axis_index, value in enumerate(position):
			if not isinstance(value, (int, float)) or isinstance(value, bool):
				raise RuntimeError(f"keys[{key_index}].position[{axis_index}] 가 숫자가 아님: {value!r}")
	validation = payload.get("validation", {})
	if not isinstance(validation, dict):
		raise RuntimeError(f"validation 은 object 여야 함 — actual={validation!r}")
	stored_preview = validation.get("targetPreviewLastPosition")
	if stored_preview is not None:
		if not isinstance(stored_preview, list) or len(stored_preview) != 3:
			raise RuntimeError("validation.targetPreviewLastPosition 은 3개 숫자 list 여야 함")
		for axis_index, value in enumerate(stored_preview):
			if not isinstance(value, (int, float)) or isinstance(value, bool):
				raise RuntimeError(f"validation.targetPreviewLastPosition[{axis_index}] 가 숫자가 아님: {value!r}")
	fullbody_keys = payload.get("fullbodyKeys", [])
	if fullbody_keys is not None:
		if not isinstance(fullbody_keys, list):
			raise RuntimeError(f"fullbodyKeys 는 list 여야 함 — actual={fullbody_keys!r}")
		for key_index, fullbody_key in enumerate(fullbody_keys):
			if not isinstance(fullbody_key, dict):
				raise RuntimeError(f"fullbodyKeys[{key_index}] 는 object 여야 함")
			frame = fullbody_key.get("frame")
			if not isinstance(frame, int) or isinstance(frame, bool):
				raise RuntimeError(f"fullbodyKeys[{key_index}].frame 은 int 여야 함")
			bone = fullbody_key.get("bone")
			if not isinstance(bone, str) or not bone:
				raise RuntimeError(f"fullbodyKeys[{key_index}].bone 은 비어있지 않은 string 이어야 함")
			position = fullbody_key.get("position")
			if not isinstance(position, list) or len(position) != 3:
				raise RuntimeError(f"fullbodyKeys[{key_index}].position 은 3개 숫자 list 여야 함")
			for axis_index, value in enumerate(position):
				if not isinstance(value, (int, float)) or isinstance(value, bool):
					raise RuntimeError(f"fullbodyKeys[{key_index}].position[{axis_index}] 가 숫자가 아님: {value!r}")
			rotation = fullbody_key.get("rotation")
			if not isinstance(rotation, list) or len(rotation) != 4:
				raise RuntimeError(f"fullbodyKeys[{key_index}].rotation 은 [w,x,y,z] 4개 숫자 list 여야 함")
			for axis_index, value in enumerate(rotation):
				if not isinstance(value, (int, float)) or isinstance(value, bool):
					raise RuntimeError(f"fullbodyKeys[{key_index}].rotation[{axis_index}] 가 숫자가 아님: {value!r}")


# ---------- 좌표 변환 ----------

def _matvec_apply(matrix, position):
	return [
		matrix[0][0] * position[0] + matrix[0][1] * position[1] + matrix[0][2] * position[2],
		matrix[1][0] * position[0] + matrix[1][1] * position[1] + matrix[1][2] * position[2],
		matrix[2][0] * position[0] + matrix[2][1] * position[1] + matrix[2][2] * position[2],
	]


def _fmt_vec(v):
	return f"({float(v[0]):.3f}, {float(v[1]):.3f}, {float(v[2]):.3f})"


def _resolve_transform_data_ids(model_viewer, behaviour_viewer, update_editor, bone_name):
	objects = model_viewer.get_objects(bone_name)
	if not objects:
		raise RuntimeError(f"fullbody bone {bone_name!r} scene object 미발견")
	object_id = objects[0]
	behaviour_id = behaviour_viewer.behaviour_id(object_id, "Transform")
	try:
		position_data_id = behaviour_viewer.get_behaviour_data(behaviour_id, "global_position")
	except Exception:
		position_data_id = None
	try:
		rotation_data_id = behaviour_viewer.get_behaviour_data(behaviour_id, "global_rotation")
	except Exception:
		rotation_data_id = None
	if position_data_id is None or rotation_data_id is None:
		raise RuntimeError(f"fullbody bone {bone_name!r} global_position/global_rotation data 미발견")
	position_regular_data = update_editor.get_node_by_id(position_data_id)
	rotation_regular_data = update_editor.get_node_by_id(rotation_data_id)
	if position_regular_data is None or rotation_regular_data is None:
		raise RuntimeError(f"fullbody bone {bone_name!r} RegularData 진입 실패")
	return {
		"positionDataId": position_data_id,
		"rotationDataId": rotation_data_id,
		"positionProperty": "global_position",
		"rotationProperty": "global_rotation",
		"positionRegularData": position_regular_data,
		"rotationRegularData": rotation_regular_data,
	}


def _to_np_vec3_meters(xyz):
	# fullbodyKeys.position 은 §9.1.1 에 따라 meters / world 기준이며 conversionMatrix 를 다시 적용하지 않는다.
	return np.array([float(xyz[0]), float(xyz[1]), float(xyz[2])], dtype=np.float32)


def _to_rotation_from_quaternion(csc, rotation_wxyz):
	w = float(rotation_wxyz[0])
	x = float(rotation_wxyz[1])
	y = float(rotation_wxyz[2])
	z = float(rotation_wxyz[3])
	return csc.math.Rotation.from_quaternion(csc.math.Quaternion(w, x, y, z))


def _inject_fullbody_keys(csc, model_viewer, behaviour_viewer, update_editor, sc, payload):
	fullbody_keys = payload.get("fullbodyKeys") or []
	if not fullbody_keys:
		return
	cache = {}
	injected_count = 0
	updated_data_ids = set()
	for fullbody_key in fullbody_keys:
		bone_name = fullbody_key["bone"]
		if bone_name not in cache:
			cache[bone_name] = _resolve_transform_data_ids(model_viewer, behaviour_viewer, update_editor, bone_name)
			_log(
				f"[CascadeurInject] fullbody bone resolved: {bone_name} "
				f"pos={cache[bone_name]['positionProperty']} rot={cache[bone_name]['rotationProperty']}"
			)
		resolved = cache[bone_name]
		frame = int(fullbody_key["frame"])
		resolved["positionRegularData"].set_value(_to_np_vec3_meters(fullbody_key["position"]), frame)
		resolved["rotationRegularData"].set_value(_to_rotation_from_quaternion(csc, fullbody_key["rotation"]), frame)
		updated_data_ids.add(resolved["positionDataId"])
		updated_data_ids.add(resolved["rotationDataId"])
		if hasattr(sc, "run_update"):
			sc.run_update({resolved["positionDataId"], resolved["rotationDataId"]}, frame)
		injected_count += 1
	payload["_fullbody_validation"] = {
		"injectedKeyCount": injected_count,
		"resolvedBoneCount": len(cache),
		"updatedDataIdCount": len(updated_data_ids),
		"positionUnit": "m",
		"rotationFormat": "quaternion_wxyz",
	}
	_log(
		f"[CascadeurInject] fullbodyKeys 주입 완료: {injected_count} keys, "
		f"bones={len(cache)}, dataIds={len(updated_data_ids)}"
	)


# ---------- 작업본 .casc 경로 해결 (베이스 보호) ----------

def _resolve_working_casc(input_casc, trajectory_keys_json, discover_mode):
	"""베이스 .casc 보호용 작업본 경로 결정.

	우선순위:
	  1. NAVI_CASCADEUR_WORKING_CASC 환경변수 (사용자 명시 override)
	  2. 자동 생성: <WORKING_CASC_DIR>/<base_stem>_<suffix>_<ISO timestamp>.casc

	suffix 결정:
	  - discover_mode  → "discover"
	  - keys json 있음 → cascadeur-keys.json 자산 stem (예: MH_M_Neutral_Walk_Loop_FR)
	  - 그 외          → "inject"

	베이스 동일성 가드: 결과 경로가 input_casc 와 같으면 raise (덮어쓰기 차단).
	"""
	if WORKING_CASC_OVERRIDE:
		working_path = WORKING_CASC_OVERRIDE
	else:
		base_stem = os.path.splitext(os.path.basename(input_casc))[0]
		if discover_mode:
			suffix = "discover"
		elif trajectory_keys_json:
			keys_basename = os.path.basename(trajectory_keys_json)
			# .cascadeur-keys.json suffix 제거 → 자산 이름만
			if keys_basename.endswith(".cascadeur-keys.json"):
				asset_stem = keys_basename[:-len(".cascadeur-keys.json")]
			else:
				asset_stem = os.path.splitext(keys_basename)[0]
			suffix = asset_stem
		else:
			suffix = "inject"
		timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%S")
		filename = f"{base_stem}_{suffix}_{timestamp}.casc"
		working_path = os.path.join(WORKING_CASC_DIR, filename)

	working_path_norm = os.path.normpath(os.path.abspath(working_path))
	input_path_norm = os.path.normpath(os.path.abspath(input_casc))
	if working_path_norm.lower() == input_path_norm.lower():
		raise RuntimeError(
			f"WORKING_CASC 가 INPUT_CASC 와 동일합니다 — 베이스 파일 덮어쓰기 차단: {input_casc}"
		)

	# 작업 디렉토리 보장
	working_dir = os.path.dirname(working_path)
	if working_dir and not os.path.exists(working_dir):
		os.makedirs(working_dir, exist_ok=True)

	# 슬래시 정규화 (Cascadeur API 가 forward slash 선호)
	return working_path.replace("\\", "/")


# ---------- Application / Scene 진입 ----------

def _resolve_application(csc):
	for name, getter in APPLICATION_ENTRY_CANDIDATES:
		try:
			app = getter(csc)
			if app is not None:
				_log(f"[CascadeurInject] Application 진입 성공: {name}")
				return app
		except Exception as exc:
			_log(f"[CascadeurInject] Application 진입 시도 실패: {name} — {exc}")
	raise RuntimeError("Application 인스턴스 획득 실패 — 모든 후보 시도 소진")


def _resolve_view_scene(application):
	for name, getter in VIEW_SCENE_ENTRY_CANDIDATES:
		try:
			view_scene = getter(application)
			if view_scene is not None:
				_log(f"[CascadeurInject] view scene 진입 성공: {name}")
				return view_scene
		except Exception as exc:
			_log(f"[CascadeurInject] view scene 진입 시도 실패: {name} — {exc}")
	raise RuntimeError("view.Scene 획득 실패 — 모든 후보 시도 소진")


def _resolve_domain_scene(view_scene):
	for getter_name in DOMAIN_SCENE_GETTER_CANDIDATES:
		if hasattr(view_scene, getter_name):
			attr = getattr(view_scene, getter_name)
			try:
				result = attr() if callable(attr) else attr
				if result is not None:
					_log(f"[CascadeurInject] domain scene 변환 성공: {getter_name}")
					return result
			except Exception as exc:
				_log(f"[CascadeurInject] domain scene 변환 시도 실패: {getter_name} — {exc}")
	raise RuntimeError("view.Scene → domain.Scene 변환 실패 — 모든 후보 시도 소진")


def _call_modify(domain_scene, label, callback):
	last_errors = []
	for method_name, uses_session in MODIFY_METHOD_CANDIDATES:
		if not hasattr(domain_scene, method_name):
			continue
		_log(f"[CascadeurInject] domain_scene.{method_name} 호출 시도")
		method = getattr(domain_scene, method_name)
		try:
			if uses_session:
				def wrapped(model, update, sc, session):
					return callback(model, update, sc, session)
			else:
				def wrapped(model, update, sc):
					return callback(model, update, sc, None)
			result = method(label, wrapped)
			if result is False:
				last_errors.append(f"{method_name}: false 반환")
				_log(f"[CascadeurInject] {method_name} 호출 실패: false 반환")
				continue
			_log(f"[CascadeurInject] {method_name} 호출 성공")
			return method_name
		except Exception as exc:
			last_errors.append(f"{method_name}: {exc}")
			_log(f"[CascadeurInject] {method_name} 호출 실패: {exc}")
	raise RuntimeError("모든 modify 계열 호출 실패 — " + " | ".join(last_errors))


# ---------- Discovery 모드 ----------

def _run_discovery(csc, application, view_scene, domain_scene):
	_log("\n[CascadeurInject] === DISCOVERY MODE ===\n")
	_log("[목적] Application 진입 / domain scene 변환 / Transform property 이름 / set_value 시그니처 확인")

	_dump("csc module", csc)
	_dump("csc.app", csc.app)
	_dump("csc.domain", csc.domain)
	_dump("csc.model", csc.model)
	_dump("csc.update", csc.update)

	try:
		from csc import fbx
		_dump("csc.fbx", fbx)
		_dump("fbx.FbxSettings", fbx.FbxSettings)
		_dump("fbx.FbxSettingsAxis", fbx.FbxSettingsAxis)
		_dump("fbx.FbxLoader", fbx.FbxLoader)
	except Exception as exc:
		_log(f"  csc.fbx dump 실패: {exc}")

	_dump("application", application)
	try:
		_dump("scene_manager", application.get_scene_manager())
	except Exception as exc:
		_log(f"  application.get_scene_manager() 실패: {exc}")
	try:
		_dump("data_source_manager", application.get_data_source_manager())
	except Exception as exc:
		_log(f"  application.get_data_source_manager() 실패: {exc}")
	try:
		_dump("tools_manager", application.get_tools_manager())
	except Exception as exc:
		_log(f"  application.get_tools_manager() 실패: {exc}")

	_dump("view_scene (Application.current_scene 결과)", view_scene)
	_dump("domain_scene (변환 후)", domain_scene)

	# modify 계열 메서드 노출 확인
	modify_methods = [m for m in dir(domain_scene) if "modify" in m.lower()]
	_log(f"\n[CascadeurInject] domain_scene modify 계열 메서드: {modify_methods}")

	# modify 콜백 안에서 viewer / behaviour 검사
	# 매뉴얼 Python Scripting 가이드 예제는 4 인자 (model, update, sc, session)
	def discovery_callback(model, update, sc, session=None):
		_log("\n[CascadeurInject] modify 콜백 진입")
		_dump("model (1st arg)", model)
		_dump("update (2nd arg)", update)
		_dump("sc (3rd arg)", sc)
		_dump("session (4th arg)", session)
		# alias for downstream
		modelEditor = model
		updateEditor = update

		# ModelViewer
		try:
			model_viewer = modelEditor.get_viewer()
			_dump("model_viewer", model_viewer)
		except Exception as exc:
			_log(f"  modelEditor.get_viewer() 실패: {exc}")
			model_viewer = None

		if model_viewer is None:
			return

		# Behaviour viewer
		try:
			behaviour_viewer = model_viewer.behaviour_viewer()
			_dump("behaviour_viewer", behaviour_viewer)
		except Exception as exc:
			_log(f"  model_viewer.behaviour_viewer() 실패: {exc}")
			behaviour_viewer = None

		# 객체 검색 (root_controller 우선, 실패 시 root)
		for candidate_name in ("root_controller", "root"):
			try:
				object_ids = model_viewer.get_objects(candidate_name)
				_log(f"  get_objects({candidate_name!r}) → {len(object_ids) if object_ids else 0} 개")
				if object_ids and len(object_ids) > 0:
					object_id = object_ids[0]
					_log(f"    object_id[0] = {object_id} ({type(object_id).__name__})")

					if behaviour_viewer is not None:
						try:
							behaviour_id = behaviour_viewer.behaviour_id(object_id, "Transform")
							_log(f"    Transform behaviour_id = {behaviour_id}")
							try:
								property_names = behaviour_viewer.get_behaviour_property_names(behaviour_id)
								_log(f"    Transform property_names ({len(property_names)}): {list(property_names)}")
							except Exception as exc:
								_log(f"    get_behaviour_property_names 실패: {exc}")

							# position property 후보 시도
							for prop_name in POSITION_PROPERTY_CANDIDATES:
								try:
									data_id = behaviour_viewer.get_behaviour_data(behaviour_id, prop_name)
									if data_id is not None:
										_log(f"    get_behaviour_data({prop_name!r}) → {data_id}")
										try:
											node = updateEditor.get_node_by_id(data_id)
											_dump(f"      RegularData node ({prop_name})", node)
											_dump_value("      regular_data.set_value", getattr(node, "set_value", None))
											try:
												current_frame = domain_scene.get_current_frame()
											except Exception:
												current_frame = 0
											try:
												_dump_value(f"      regular_data.value({current_frame})", node.value(current_frame))
											except Exception as exc:
												_log(f"      regular_data.value({current_frame}) 실패: {exc}")
										except Exception as exc:
											_log(f"      updateEditor.get_node_by_id 실패: {exc}")
										break
								except Exception:
									pass
						except Exception as exc:
							_log(f"    behaviour_id 실패: {exc}")
					break
			except Exception as exc:
				_log(f"  get_objects({candidate_name!r}) 실패: {exc}")

	_call_modify(domain_scene, "Discovery", discovery_callback)
	_log("[CascadeurInject] discovery 완료")


# ---------- 정식 주입 모드 ----------

def _resolve_position_property(behaviour_viewer, behaviour_id):
	if POSITION_PROPERTY_OVERRIDE:
		_log(f"[CascadeurInject] position property override = {POSITION_PROPERTY_OVERRIDE!r}")
		return POSITION_PROPERTY_OVERRIDE
	for prop_name in POSITION_PROPERTY_CANDIDATES:
		try:
			data_id = behaviour_viewer.get_behaviour_data(behaviour_id, prop_name)
			if data_id is not None:
				_log(f"[CascadeurInject] position property 자동 검출 = {prop_name!r}")
				return prop_name
		except Exception:
			continue
	raise RuntimeError(f"position property 자동 검출 실패 — 후보: {POSITION_PROPERTY_CANDIDATES}")


def _inject_keys(csc, domain_scene, payload):
	target_node = payload["targetNode"]
	fallback_nodes = payload.get("fallbackNodes", [])
	conversion_matrix = payload["conversionMatrix"]
	clip_policy = payload["clipPolicy"]
	start_frame = int(clip_policy["startFrame"])
	end_frame = int(clip_policy["endFrame"])
	keys = payload["keys"]

	_log(f"[CascadeurInject] sourceAssetPath={payload.get('sourceAssetPath')!r}")
	_log(f"[CascadeurInject] basis={payload.get('basis')!r} -> targetBasis={payload.get('targetBasis')!r}")
	_log(f"[CascadeurInject] unit={payload.get('unit')!r}, positionSpace={payload.get('positionSpace')!r}")
	_log(f"[CascadeurInject] conversionMatrix={conversion_matrix}")
	_log("[CascadeurInject] 좌표 보정 없음: JSON position 원본에 명시된 conversionMatrix 만 적용")

	first_cascadeur = _matvec_apply(conversion_matrix, keys[0]["position"])
	last_cascadeur = _matvec_apply(conversion_matrix, keys[-1]["position"])
	_log(f"[CascadeurInject] expected first key Cascadeur={_fmt_vec(first_cascadeur)}")
	_log(f"[CascadeurInject] expected last  key Cascadeur={_fmt_vec(last_cascadeur)}")
	stored_preview = payload.get("validation", {}).get("targetPreviewLastPosition")
	if stored_preview is not None:
		preview_diff = max(abs(float(a) - float(b)) for a, b in zip(stored_preview, last_cascadeur))
		_log(f"[CascadeurInject] preview cross-check: stored={stored_preview} computed={last_cascadeur} maxDiff={preview_diff:.6f}")
		if preview_diff > PREVIEW_EPSILON_CM:
			raise RuntimeError(f"targetPreviewLastPosition 불일치: maxDiff={preview_diff:.6f}cm")

	# 매뉴얼 Python Scripting 가이드 예제는 4 인자 (model, update, sc, session)
	def callback(model, update, sc, session=None):
		modelEditor = model
		updateEditor = update
		model_viewer = modelEditor.get_viewer()
		behaviour_viewer = model_viewer.behaviour_viewer()

		# target / fallback 검색
		object_id = None
		resolved_name = None
		for candidate in (target_node, *fallback_nodes):
			try:
				ids = model_viewer.get_objects(candidate)
				if ids and len(ids) > 0:
					object_id = ids[0]
					resolved_name = candidate
					break
			except Exception:
				continue
		if object_id is None:
			raise RuntimeError(f"target {target_node!r} / fallback {fallback_nodes!r} 모두 scene 에서 미발견")
		_log(f"[CascadeurInject] target object: {resolved_name!r} (id={object_id})")

		behaviour_id = behaviour_viewer.behaviour_id(object_id, "Transform")
		_log(f"[CascadeurInject] Transform behaviour_id = {behaviour_id}")

		position_property = _resolve_position_property(behaviour_viewer, behaviour_id)
		data_id = behaviour_viewer.get_behaviour_data(behaviour_id, position_property)
		_log(f"[CascadeurInject] position data_id = {data_id}")

		regular_data = updateEditor.get_node_by_id(data_id)
		if regular_data is None:
			raise RuntimeError(f"updateEditor.get_node_by_id({data_id}) 가 None 반환")

		def _to_value(xyz):
			return np.array([float(xyz[0]), float(xyz[1]), float(xyz[2])], dtype=np.float32)

		injected_count = 0
		for key in keys:
			frame = int(key["frame"])
			ue_position = key["position"]
			cascadeur_position = _matvec_apply(conversion_matrix, ue_position)
			value = _to_value(cascadeur_position)
			regular_data.set_value(value, frame)
			if hasattr(sc, "run_update"):
				sc.run_update({data_id}, frame)
			injected_count += 1

		_log(f"[CascadeurInject] position 주입 완료: {injected_count} keys, frames {start_frame}~{end_frame}")

		# === yaw 인젝션 + 자동 검증 (신규 dev-plan §4.2.1 + §5.2 yaw 수치 검증, 2026-05-05) ===
		yaw_keys = payload.get("yawKeys")
		if yaw_keys:
			yaw_unit = payload.get("yawUnit", "deg")
			rotation_property = payload.get("rotationTargetProperty", "local_rotation")
			try:
				import csc as _csc
				import math as _math
				rotation_data_id = behaviour_viewer.get_behaviour_data(behaviour_id, rotation_property)
				if rotation_data_id is None:
					_log(f"[CascadeurInject] yaw 인젝션 skip — '{rotation_property}' behaviour data 부재")
				else:
					rotation_regular_data = updateEditor.get_node_by_id(rotation_data_id)
					if rotation_regular_data is None:
						_log(f"[CascadeurInject] yaw 인젝션 skip — rotation RegularData 진입 실패")
					else:
						_log(f"[CascadeurInject] rotation data_id = {rotation_data_id} ('{rotation_property}', unit={yaw_unit})")
						yaw_count = 0
						for yaw_key in yaw_keys:
							frame = int(yaw_key["frame"])
							yaw_value = float(yaw_key["yawDeg"])
							yaw_rad = _math.radians(yaw_value) if yaw_unit == "deg" else yaw_value
							rotation_obj = _csc.math.Rotation.from_euler(0.0, 0.0, yaw_rad)
							rotation_regular_data.set_value(rotation_obj, frame)
							if hasattr(sc, "run_update"):
								sc.run_update({rotation_data_id}, frame)
							yaw_count += 1
						_log(f"[CascadeurInject] yaw 주입 완료: {yaw_count} keys")

						# === yaw 자동 검증 (신규 dev-plan §5.2 통과 기준 — 단위 정정 시나리오 트리거 자동 감지) ===
						# 마지막 frame 의 rotation 을 다시 읽어 expected yawDeg 와 비교 (tolerance ≤ 1도)
						try:
							last_yaw = yaw_keys[-1]
							last_frame = int(last_yaw["frame"])
							last_expected_deg = float(last_yaw["yawDeg"])
							rotation_read = rotation_regular_data.value(last_frame)
							euler = rotation_read.to_euler_angles_x_y_z()
							# euler[2] = z 축 회전 (yaw) — radians 단위 가정
							last_actual_rad = float(euler[2])
							last_actual_deg = _math.degrees(last_actual_rad)
							yaw_diff = abs(last_actual_deg - last_expected_deg)
							_log(
								f"[CascadeurInject] yaw 자동 검증 (last frame {last_frame}): "
								f"expected={last_expected_deg:.4f}deg, actual={last_actual_deg:.4f}deg, diff={yaw_diff:.4f}deg"
							)
							# 검증 결과를 payload 의 임시 필드에 기록 (batch 모드에서 summary 에 흡수)
							payload["_yaw_validation"] = {
								"lastFrame": last_frame,
								"expectedDeg": round(last_expected_deg, 4),
								"actualDeg": round(last_actual_deg, 4),
								"diffDeg": round(yaw_diff, 4),
								"passed": yaw_diff <= 1.0,
							}
							if yaw_diff > 1.0:
								_log(f"[CascadeurInject] [WARN] yaw 검증 실패 — diff {yaw_diff:.4f}deg > 1도 임계 (단위 정정 시나리오 트리거)")
						except Exception as exc_verify:
							_log(f"[CascadeurInject] yaw 검증 예외: {exc_verify}")
							payload["_yaw_validation"] = {"passed": False, "error": str(exc_verify)}
			except Exception as exc_yaw:
				_log(f"[CascadeurInject] yaw 인젝션 예외 (position 주입은 유효): {exc_yaw}")
				import traceback as _tb
				_log(_tb.format_exc())

		_inject_fullbody_keys(csc, model_viewer, behaviour_viewer, updateEditor, sc, payload)

	_call_modify(domain_scene, "Inject trajectory keys", callback)


def inject_keys_with_fullbody(csc, domain_scene, payload):
	"""§4.2.1 wrapper 명칭 보존용 진입점. 실제 구현은 _inject_keys 에 통합되어 있다."""
	return _inject_keys(csc, domain_scene, payload)


# ---------- batch 모드 (신규 dev-plan §4.2.2, 2026-05-05 추가) ----------

def _read_batch_keys_list(list_file: str) -> list[str]:
	"""keys.json 경로 list 텍스트 파일 (한 줄당 1개) 읽기."""
	if not os.path.exists(list_file):
		raise RuntimeError(f"NAVI_TRAJECTORY_BATCH_KEYS_LIST 파일 없음: {list_file}")
	paths = []
	with open(list_file, "r", encoding="utf-8") as f:
		for line in f:
			line = line.strip()
			if line and not line.startswith("#"):
				paths.append(line)
	return paths


def _run_batch(csc, application):
	"""batch 모드 — Cascadeur 1회 부팅 후 N 자산 순회.

	각 자산마다 BasePose .casc load → keys.json 인젝션 → 작업본 .casc 저장.
	실패 자산은 격리 + 나머지 계속 (운영 플랜 §5.5 5% 임계 패턴).
	"""
	if not BATCH_KEYS_LIST_FILE:
		raise RuntimeError("환경변수 NAVI_TRAJECTORY_BATCH_KEYS_LIST 미설정")
	keys_paths = _read_batch_keys_list(BATCH_KEYS_LIST_FILE)
	if not keys_paths:
		raise RuntimeError(f"batch keys list 가 비어있음: {BATCH_KEYS_LIST_FILE}")

	os.makedirs(BATCH_OUTPUT_DIR, exist_ok=True)
	_log(f"[CascadeurInject] === BATCH 모드 시작: {len(keys_paths)} 자산 ===")
	_log(f"[CascadeurInject] BasePose: {INPUT_CASC}")
	_log(f"[CascadeurInject] BATCH_OUTPUT_DIR: {BATCH_OUTPUT_DIR}")

	dsm = application.get_data_source_manager()
	input_casc_norm = INPUT_CASC.replace("\\", "/")

	success = []
	failed = []
	start_time = time.time()

	for index, keys_path in enumerate(keys_paths):
		asset_index = index + 1
		try:
			# 1. keys.json load + schema 검증
			if not os.path.exists(keys_path):
				raise RuntimeError(f"keys.json 부재: {keys_path}")
			with open(keys_path, "r", encoding="utf-8") as f:
				payload = json.load(f)
			_validate_schema(payload, keys_path)
			asset_path = payload.get("sourceAssetPath", "<unknown>")
			asset_name = asset_path.rsplit("/", 1)[-1] if asset_path != "<unknown>" else os.path.basename(keys_path).replace(".cascadeur-keys.json", "")
			_log(f"\n[CascadeurInject] ── [{asset_index}/{len(keys_paths)}] {asset_name} ──")

			# 2. BasePose .casc load (매 자산마다)
			dsm.load_scene(input_casc_norm)
			view_scene = _resolve_view_scene(application)
			domain_scene = _resolve_domain_scene(view_scene)

			# 3. position + yaw 인젝션
			_inject_keys(csc, domain_scene, payload)

			# 4. 작업본 .casc 저장
			output_casc = os.path.join(BATCH_OUTPUT_DIR, f"{asset_name}.casc").replace("\\", "/")
			view_scene.save(output_casc)

			# 5. disk 도달 확인 (polling)
			poll_deadline = time.time() + 5.0
			while time.time() < poll_deadline:
				if os.path.exists(output_casc):
					break
				time.sleep(0.2)
			if not os.path.exists(output_casc):
				raise RuntimeError(f"output .casc disk 도달 실패: {output_casc}")
			_log(f"[CascadeurInject] saved: {output_casc} ({os.path.getsize(output_casc)} bytes)")

			success.append({
				"asset": asset_path,
				"outputCasc": output_casc,
				"keyCount": len(payload.get("keys", [])),
				"yawKeyCount": len(payload.get("yawKeys", [])),
				"fullbodyKeyCount": len(payload.get("fullbodyKeys", [])),
				"yawValidation": payload.get("_yaw_validation"),
				"fullbodyValidation": payload.get("_fullbody_validation"),
			})
		except Exception as exc:
			_log(f"[CascadeurInject] [{asset_index}] FAILED: {exc}")
			_log(traceback.format_exc())
			failed.append({"keysPath": keys_path, "error": str(exc)})

	elapsed = time.time() - start_time
	failed_ratio = len(failed) / len(keys_paths) if keys_paths else 0.0

	# yaw 검증 통계 (자동 단위 정정 시나리오 감지)
	yaw_passed = sum(1 for s in success if (s.get("yawValidation") or {}).get("passed") is True)
	yaw_failed = sum(1 for s in success if (s.get("yawValidation") or {}).get("passed") is False)
	yaw_max_diff = max(
		((s.get("yawValidation") or {}).get("diffDeg", 0.0) for s in success if s.get("yawValidation")),
		default=0.0,
	)

	# summary 저장
	summary_path = os.path.join(BATCH_OUTPUT_DIR, "batch-inject-summary.json")
	summary = {
		"timestamp": datetime.now(timezone.utc).isoformat(),
		"basePoseCasc": INPUT_CASC,
		"batchOutputDir": BATCH_OUTPUT_DIR,
		"totalAssets": len(keys_paths),
		"successCount": len(success),
		"failedCount": len(failed),
		"failedRatio": round(failed_ratio, 4),
		"elapsedSec": round(elapsed, 2),
		"avgSecPerAsset": round(elapsed / len(keys_paths), 2) if keys_paths else 0.0,
		"yawValidation": {
			"passedCount": yaw_passed,
			"failedCount": yaw_failed,
			"maxDiffDeg": round(yaw_max_diff, 4),
			"thresholdDeg": 1.0,
			"unitCorrectionTriggered": yaw_failed > 0 and yaw_max_diff > 1.0,
		},
		"success": success,
		"failed": failed,
	}
	with open(summary_path, "w", encoding="utf-8") as f:
		json.dump(summary, f, indent=2, ensure_ascii=False)

	_log(f"\n[CascadeurInject] === BATCH 완료 ===")
	_log(f"[CascadeurInject] success={len(success)}/{len(keys_paths)} ({(1.0 - failed_ratio) * 100:.1f}%)")
	_log(f"[CascadeurInject] failed_ratio={failed_ratio:.4f}")
	_log(f"[CascadeurInject] elapsed={elapsed:.1f}s, avg={elapsed/len(keys_paths):.2f}s/asset")
	_log(f"[CascadeurInject] yaw 검증: passed={yaw_passed}/{len(success)}, max_diff={yaw_max_diff:.4f}deg (임계 1도)")
	_log(f"[CascadeurInject] summary: {summary_path}")

	# 5% 임계 초과 시 경고 (운영 플랜 §5.5)
	if failed_ratio > 0.05:
		_log(f"[CascadeurInject] [WARN] failed_ratio {failed_ratio:.4f} > 5% 임계 초과 — 사용자 검토 필요")
	if yaw_failed > 0:
		_log(f"[CascadeurInject] [WARN] yaw 검증 실패 {yaw_failed}건 — 단위 정정 시나리오 가능성 (radians ↔ degrees)")


# ---------- 메인 ----------

def main():
	if LOG_PATH and os.path.exists(LOG_PATH):
		os.remove(LOG_PATH)

	_log(f"[CascadeurInject] === Phase 5 trajectory key 주입 시작 ===")
	_log(f"[CascadeurInject] DISCOVER_MODE={DISCOVER_MODE} BATCH_MODE={BATCH_MODE}")

	import csc

	# Application / scene 진입 (discovery / batch / single 모드 공통)
	if not INPUT_CASC:
		raise RuntimeError("환경변수 NAVI_CASCADEUR_INPUT_CASC 미설정")
	if not os.path.exists(INPUT_CASC):
		raise RuntimeError(f"Cascadeur scene 파일이 없음: {INPUT_CASC}")

	application = _resolve_application(csc)

	# === BATCH 모드 분기 (신규 dev-plan §4.2.2, 2026-05-05 추가) ===
	if BATCH_MODE:
		_run_batch(csc, application)
		_log(f"[CascadeurInject] === BATCH 종료 ===")
		return

	data_source_manager = application.get_data_source_manager()
	input_casc_norm = INPUT_CASC.replace("\\", "/")
	data_source_manager.load_scene(input_casc_norm)
	view_scene = _resolve_view_scene(application)
	domain_scene = _resolve_domain_scene(view_scene)

	# 베이스 .casc 보호 — load 직후 작업본으로 save_scene_as 강제.
	# 이후 모든 키 주입 / FBX export 는 작업본 기준이며 베이스 파일은 절대 수정되지 않음.
	working_casc = _resolve_working_casc(INPUT_CASC, TRAJECTORY_KEYS_JSON, DISCOVER_MODE)
	_log(f"[CascadeurInject] base 파일 (read-only): {input_casc_norm}")
	_log(f"[CascadeurInject] working 파일 (save_scene_as): {working_casc}")
	# Cascadeur 설치 내부 sample (resources/scripts/python/samples/casc_import_export.py:54) 검증 패턴:
	# data_source_manager.save_scene_as 가 아닌 view_scene.save(path) 직접 호출이 --run-python-code 모드에서 disk 도달 보장.
	# data_source_manager.save_scene_as 는 매뉴얼상 동기이지만 cascadeur GUI 이벤트 루프 dispatch 의존이라 헤드리스에서 누락 발생 사례.
	try:
		view_scene.save(working_casc)
	except Exception as exc:
		raise RuntimeError(f"view_scene.save 실패 — 베이스 보호 차원에서 즉시 중단: {exc}") from exc

	# 동기 disk write 가 즉시 보장되지 않을 수 있으므로 polling 으로 도달 확인 (fail-closed).
	poll_deadline = time.time() + 5.0
	while time.time() < poll_deadline:
		if os.path.exists(working_casc):
			break
		time.sleep(0.2)
	if not os.path.exists(working_casc):
		raise RuntimeError(
			f"view_scene.save() 후 working .casc 가 disk 에 도달하지 않음 (5초 polling 실패): {working_casc}"
		)
	_log(f"[CascadeurInject] working .casc disk 도달 확인 ({os.path.getsize(working_casc)} bytes)")

	# save_scene_as 호출 후 current_scene 이 working 으로 전환되었는지 재확인
	view_scene = _resolve_view_scene(application)
	domain_scene = _resolve_domain_scene(view_scene)

	if DISCOVER_MODE:
		_run_discovery(csc, application, view_scene, domain_scene)
		_log("[CascadeurInject] === DISCOVERY 완료 — 주입은 생략 ===")
		return

	# 정식 주입 모드
	if not TRAJECTORY_KEYS_JSON:
		raise RuntimeError("환경변수 NAVI_TRAJECTORY_KEYS_JSON 미설정")
	if not os.path.exists(TRAJECTORY_KEYS_JSON):
		raise RuntimeError(f"trajectory keys JSON 파일이 없음: {TRAJECTORY_KEYS_JSON}")

	with open(TRAJECTORY_KEYS_JSON, "r", encoding="utf-8") as json_file:
		payload = json.load(json_file)
	_validate_schema(payload, TRAJECTORY_KEYS_JSON)
	_log(f"[CascadeurInject] schema OK: keys={len(payload['keys'])} target={payload['targetNode']!r}")

	_inject_keys(csc, domain_scene, payload)

	# FBX export (선택, 정식 csc.fbx API)
	if OUTPUT_FBX:
		try:
			from csc import fbx
			tools_manager = application.get_tools_manager()
			fbx_loader = tools_manager.get_tool("FbxSceneLoader").get_fbx_loader(view_scene)
			settings = fbx.FbxSettings()
			settings.up_axis = fbx.FbxSettingsAxis.Y
			fbx_loader.set_settings(settings)
			output_dir = os.path.dirname(OUTPUT_FBX)
			if output_dir:
				os.makedirs(output_dir, exist_ok=True)
			_log(f"[CascadeurInject] FBX export: {OUTPUT_FBX}")
			fbx_loader.export_joints(OUTPUT_FBX)
		except Exception as exc:
			_log(f"[CascadeurInject] FBX export 실패: {exc}")
			_log(traceback.format_exc())

	_log(f"[CascadeurInject] === 완료 ===")


try:
	main()
except Exception:
	_log("[CascadeurInject] FAILED")
	_log(traceback.format_exc())
	sys.exit(1)
