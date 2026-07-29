# -*- coding: utf-8 -*-
"""Cascadeur .casc scene 에서 locomotion sub-cycle JSON 을 추출한다.

본 스크립트는 Cascadeur 의 --run-python-code 안에서 실행된다. Phase 2 에서는
스크립트만 작성하며, 실제 walk/run JSON 산출은 사용자가 Cascadeur 에서 실행한 뒤
Phase 3 산출물로 추적한다.
"""

from __future__ import annotations

import datetime
import json
import math
import os
import sys
import traceback


PROJECT_ROOT = os.environ.get("NAVI_PROJECT_ROOT", os.getcwd())
INPUT_CASC = os.environ.get("NAVI_CASCADEUR_INPUT_CASC", "")
OUTPUT_JSON = os.environ.get("NAVI_SUBCYCLE_OUTPUT_JSON", "")
SUBCYCLE_ID = os.environ.get("NAVI_SUBCYCLE_ID", "walk_straight_stride07_turn0")
CATEGORY = os.environ.get("NAVI_SUBCYCLE_CATEGORY", "walk")
START_FRAME = int(os.environ.get("NAVI_SUBCYCLE_START_FRAME", "0"))
END_FRAME = int(os.environ.get("NAVI_SUBCYCLE_END_FRAME", "-1"))
FRAME_COUNT = int(os.environ.get("NAVI_SUBCYCLE_FRAME_COUNT", "0"))
STRIDE_M = float(os.environ.get("NAVI_SUBCYCLE_STRIDE_M", "0.7"))
CURVATURE_BUCKET = os.environ.get("NAVI_SUBCYCLE_CURVATURE_BUCKET", "straight")
CURVATURE_RADIUS_M = os.environ.get("NAVI_SUBCYCLE_CURVATURE_RADIUS_M", "")
TURN_BUCKET = os.environ.get("NAVI_SUBCYCLE_TURN_BUCKET", "turn0")
TURN_ANGLE_DEG = float(os.environ.get("NAVI_SUBCYCLE_TURN_ANGLE_DEG", "0.0"))
SWING_CONTACT_RATIO = float(os.environ.get("NAVI_SUBCYCLE_SWING_CONTACT_RATIO", "0.4"))
SOURCE_ASSET = os.environ.get("NAVI_SUBCYCLE_SOURCE_ASSET", "")
SOURCE_COMMIT = os.environ.get("NAVI_SUBCYCLE_SOURCE_COMMIT", "e77d628c3")
PHASES_JSON = os.environ.get("NAVI_SUBCYCLE_PHASES_JSON", "")
LOG_PATH = os.environ.get(
    "NAVI_SUBCYCLE_LOG_PATH",
    os.path.join(PROJECT_ROOT, "Local", "Logs", "cascadeur_extract_subcycle.txt"),
)

METAHUMAN_BONES = [
    "root", "pelvis",
    "spine_01", "spine_02", "spine_03", "spine_04", "spine_05",
    "neck_01", "neck_02", "head",
    "clavicle_l", "clavicle_r",
    "upperarm_l", "upperarm_r",
    "lowerarm_l", "lowerarm_r",
    "hand_l", "hand_r",
    "thigh_l", "thigh_r",
    "calf_l", "calf_r",
    "foot_l", "foot_r",
    "ball_l", "ball_r",
]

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

DOMAIN_SCENE_GETTER_CANDIDATES = (
    "domain_scene",
    "domain",
    "get_domain_scene",
    "as_domain",
)


def _log(message: str) -> None:
    if LOG_PATH:
        try:
            os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
            with open(LOG_PATH, "a", encoding="utf-8") as log_file:
                log_file.write(message + "\n")
        except Exception:
            pass
    try:
        print(message)
    except UnicodeEncodeError:
        print(message.encode("ascii", errors="replace").decode("ascii"))


def _resolve_application(csc):
    for name, getter in APPLICATION_ENTRY_CANDIDATES:
        try:
            application = getter(csc)
            if application is not None:
                _log(f"[SubcycleExtract] application entry: {name}")
                return application
        except Exception as exc:
            _log(f"[SubcycleExtract] application entry failed: {name} / {exc}")
    raise RuntimeError("Cascadeur application 진입 실패")


def _resolve_view_scene(application):
    for name, getter in VIEW_SCENE_ENTRY_CANDIDATES:
        try:
            view_scene = getter(application)
            if view_scene is not None:
                _log(f"[SubcycleExtract] view scene entry: {name}")
                return view_scene
        except Exception as exc:
            _log(f"[SubcycleExtract] view scene entry failed: {name} / {exc}")
    raise RuntimeError("Cascadeur view scene 진입 실패")


def _resolve_domain_scene(view_scene):
    for getter_name in DOMAIN_SCENE_GETTER_CANDIDATES:
        if hasattr(view_scene, getter_name):
            attr = getattr(view_scene, getter_name)
            try:
                domain_scene = attr() if callable(attr) else attr
                if domain_scene is not None:
                    _log(f"[SubcycleExtract] domain scene entry: {getter_name}")
                    return domain_scene
            except Exception as exc:
                _log(f"[SubcycleExtract] domain scene entry failed: {getter_name} / {exc}")
    raise RuntimeError("Cascadeur domain scene 진입 실패")


def _call_modify(domain_scene, label, callback):
    # 디버그 강화 (2026-05-11 fast-path 정정) — hasattr / exception trace 모두 로그 출력.
    last_exc = None
    available_attrs = sorted([attr for attr in dir(domain_scene) if "modify" in attr.lower()])
    _log(f"[SubcycleExtract] domain_scene 의 modify 관련 attr 후보: {available_attrs}")
    for method_name in ("modify_update_with_session", "modify_with_session", "modify_update", "modify"):
        if not hasattr(domain_scene, method_name):
            _log(f"[SubcycleExtract] {method_name}: hasattr False — skip")
            continue
        _log(f"[SubcycleExtract] {method_name}: hasattr True — 호출 시도")
        method = getattr(domain_scene, method_name)
        try:
            if method_name in ("modify_update_with_session", "modify_with_session"):
                def wrapped(model, update, sc, session):
                    return callback(model, update, sc, session)
            else:
                def wrapped(model, update, sc):
                    return callback(model, update, sc, None)
            result = method(label, wrapped)
            _log(f"[SubcycleExtract] {method_name}: 호출 완료 (result={result!r}) — callback 실행 됨")
            # result 값 무관 — Cascadeur modify_update_with_session 의 False 반환 = scene 변경 commit 거부 (read-only OK).
            # 본 extract = read-only 추출 → closure result 갱신 만 보장 되면 충분.
            return method_name
        except Exception as exc:
            last_exc = exc
            _log(f"[SubcycleExtract] {method_name} failed: {type(exc).__name__}: {exc}")
            _log(traceback.format_exc())
    raise RuntimeError(f"domain_scene modify 계열 호출 실패 (last_exc={last_exc!r})")


def _as_float(value) -> float:
    return float(value)


def _vector3_to_list(value) -> list[float]:
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return [round(_as_float(value[0]), 7), round(_as_float(value[1]), 7), round(_as_float(value[2]), 7)]
    for fields in (("x", "y", "z"), ("X", "Y", "Z")):
        if all(hasattr(value, field) for field in fields):
            return [round(_as_float(getattr(value, field)), 7) for field in fields]
    try:
        return [round(_as_float(value[index]), 7) for index in range(3)]
    except Exception as exc:
        raise RuntimeError(f"3D position 변환 실패: {value!r}") from exc


def _quaternion_to_list(value) -> list[float]:
    if isinstance(value, (list, tuple)) and len(value) >= 4:
        return [round(_as_float(value[index]), 7) for index in range(4)]
    # Cascadeur Rotation 객체 fallback (2026-05-11 fast-path) — dev-plan A §3.2.3 영구 보존 의
    # 검증 된 to_euler_angles_x_y_z() 사용 + Euler XYZ intrinsic → Quaternion [w, x, y, z] 수학 변환.
    if type(value).__name__ == "Rotation" and hasattr(value, "to_euler_angles_x_y_z"):
        try:
            euler = value.to_euler_angles_x_y_z()
            # numpy ndarray / list / tuple / 객체 모두 대응
            if hasattr(euler, "__getitem__"):
                ex = float(euler[0])
                ey = float(euler[1])
                ez = float(euler[2])
            elif all(hasattr(euler, attr) for attr in ("x", "y", "z")):
                ex = float(euler.x)
                ey = float(euler.y)
                ez = float(euler.z)
            else:
                raise RuntimeError(f"Euler 결과 의 3-vec 추출 실패: {euler!r}")
            # Euler XYZ intrinsic → Quaternion [w, x, y, z] 수학 변환
            cx, sx = math.cos(ex / 2.0), math.sin(ex / 2.0)
            cy, sy = math.cos(ey / 2.0), math.sin(ey / 2.0)
            cz, sz = math.cos(ez / 2.0), math.sin(ez / 2.0)
            w = cx * cy * cz + sx * sy * sz
            qx = sx * cy * cz - cx * sy * sz
            qy = cx * sy * cz + sx * cy * sz
            qz = cx * cy * sz - sx * sy * cz
            return [round(_as_float(w), 7), round(_as_float(qx), 7), round(_as_float(qy), 7), round(_as_float(qz), 7)]
        except Exception as exc_euler:
            _log(f"[SubcycleExtract] Rotation Euler fallback failed: {type(exc_euler).__name__}: {exc_euler}")
    for method_name in ("to_quaternion", "quaternion", "as_quaternion"):
        if hasattr(value, method_name):
            method = getattr(value, method_name)
            try:
                return _quaternion_to_list(method() if callable(method) else method)
            except Exception:
                pass
    for fields in (("w", "x", "y", "z"), ("W", "X", "Y", "Z")):
        if all(hasattr(value, field) for field in fields):
            return [round(_as_float(getattr(value, field)), 7) for field in fields]
    getter_names = ("get_w", "get_x", "get_y", "get_z")
    if all(hasattr(value, getter_name) for getter_name in getter_names):
        return [round(_as_float(getattr(value, getter_name)()), 7) for getter_name in getter_names]
    try:
        return [round(_as_float(value[index]), 7) for index in range(4)]
    except Exception as exc:
        raise RuntimeError(f"quaternion 변환 실패: {value!r}") from exc


def _round_list(values: list[float]) -> list[float]:
    return [round(float(value), 7) for value in values]


def _quaternion_normalize(quaternion: list[float]) -> list[float]:
    norm = math.sqrt(sum(float(value) * float(value) for value in quaternion))
    if norm <= 1.0e-8:
        raise RuntimeError(f"quaternion 길이가 너무 작습니다: {quaternion!r}")
    return [float(value) / norm for value in quaternion]


def _quaternion_multiply(a: list[float], b: list[float]) -> list[float]:
    aw, ax, ay, az = _quaternion_normalize(a)
    bw, bx, by, bz = _quaternion_normalize(b)
    return _quaternion_normalize([
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    ])


def _quaternion_inverse(quaternion: list[float]) -> list[float]:
    w, x, y, z = _quaternion_normalize(quaternion)
    return [w, -x, -y, -z]


def _yaw_quaternion_z(yaw_rad: float) -> list[float]:
    half = float(yaw_rad) * 0.5
    return [math.cos(half), 0.0, 0.0, math.sin(half)]


def _quaternion_yaw_rad(quaternion: list[float]) -> float:
    w, x, y, z = _quaternion_normalize(quaternion)
    return math.atan2(
        2.0 * (w * z + x * y),
        1.0 - 2.0 * (y * y + z * z),
    )


def _rotate_xy_by_yaw_rad(position: list[float], yaw_rad: float) -> list[float]:
    cos_yaw = math.cos(float(yaw_rad))
    sin_yaw = math.sin(float(yaw_rad))
    x = float(position[0])
    y = float(position[1])
    z = float(position[2])
    return [
        cos_yaw * x - sin_yaw * y,
        sin_yaw * x + cos_yaw * y,
        z,
    ]


def _root_relative_position(global_position: list[float], root_frame0_position: list[float], root_frame0_yaw_rad: float) -> list[float]:
    delta = [
        float(global_position[axis]) - float(root_frame0_position[axis])
        for axis in range(3)
    ]
    return _round_list(_rotate_xy_by_yaw_rad(delta, -root_frame0_yaw_rad))


def _root_relative_rotation(global_rotation: list[float], root_frame0_yaw_rad: float) -> list[float]:
    root_yaw_inverse = _quaternion_inverse(_yaw_quaternion_z(root_frame0_yaw_rad))
    return _round_list(_quaternion_multiply(root_yaw_inverse, global_rotation))


def _resolve_frame_range() -> tuple[int, int, int]:
    if END_FRAME >= START_FRAME:
        frame_count = END_FRAME - START_FRAME + 1
        return START_FRAME, END_FRAME, frame_count
    if FRAME_COUNT > 0:
        return START_FRAME, START_FRAME + FRAME_COUNT - 1, FRAME_COUNT
    default_count = 25 if CATEGORY == "run" else 30
    return START_FRAME, START_FRAME + default_count - 1, default_count


def _default_phases(frame_count: int) -> dict:
    half = frame_count // 2
    quarter = max(1, frame_count // 4)
    return {
        "left_contact_start_frame": 0,
        "left_contact_end_frame": max(0, quarter - 1),
        "left_passing_frame": min(frame_count - 1, quarter + max(1, frame_count // 8)),
        "right_contact_start_frame": half,
        "right_contact_end_frame": min(frame_count - 1, half + quarter - 1),
        "right_passing_frame": min(frame_count - 1, half + quarter + max(1, frame_count // 8)),
    }


def _load_phases(frame_count: int) -> dict:
    if not PHASES_JSON:
        return _default_phases(frame_count)
    phases = json.loads(PHASES_JSON)
    if not isinstance(phases, dict):
        raise RuntimeError("NAVI_SUBCYCLE_PHASES_JSON 은 object JSON 이어야 합니다")
    return phases


def _make_stride_bucket(stride_m: float) -> str:
    return f"stride{int(round(stride_m * 10.0)):02d}"


def _metadata(frame_count: int) -> dict:
    curvature_radius = None
    if CURVATURE_RADIUS_M:
        curvature_radius = float(CURVATURE_RADIUS_M)
    return {
        "curvature_radius_m": curvature_radius,
        "curvature_bucket": CURVATURE_BUCKET,
        "stride_m": STRIDE_M,
        "stride_bucket": _make_stride_bucket(STRIDE_M),
        "turn_angle_deg": TURN_ANGLE_DEG,
        "turn_bucket": TURN_BUCKET,
        "frame_count": frame_count,
        "swing_contact_ratio": SWING_CONTACT_RATIO,
        "source_asset": SOURCE_ASSET or os.path.basename(INPUT_CASC),
        "source_commit": SOURCE_COMMIT,
        "source_casc": INPUT_CASC.replace("\\", "/"),
        "transform_space": "root_frame0_relative",
        "source_position_property": "global_position",
        "source_rotation_property": "global_rotation",
        "extracted_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }


def _resolve_transform_data(viewer, behaviour_viewer, update_editor, bone_name: str, position_property: str, rotation_property: str):
    objects = viewer.get_objects(bone_name)
    if not objects:
        return None
    object_id = objects[0]
    behaviour_id = behaviour_viewer.behaviour_id(object_id, "Transform")
    position_data_id = behaviour_viewer.get_behaviour_data(behaviour_id, position_property)
    rotation_data_id = behaviour_viewer.get_behaviour_data(behaviour_id, rotation_property)
    if position_data_id is None or rotation_data_id is None:
        return None
    position_data = update_editor.get_node_by_id(position_data_id)
    rotation_data = update_editor.get_node_by_id(rotation_data_id)
    if position_data is None or rotation_data is None:
        return None
    return position_data, rotation_data


def _extract_bones(model_editor, update_editor, start_frame: int, end_frame: int) -> dict:
    viewer = model_editor.get_viewer()
    behaviour_viewer = viewer.behaviour_viewer()
    root_data = _resolve_transform_data(
        viewer,
        behaviour_viewer,
        update_editor,
        "root",
        "global_position",
        "global_rotation",
    )
    if root_data is None:
        raise RuntimeError("root global_position/global_rotation RegularData 진입 실패")
    root_position_data, root_rotation_data = root_data
    root_frame0_position = _vector3_to_list(root_position_data.value(start_frame))
    root_frame0_rotation = _quaternion_to_list(root_rotation_data.value(start_frame))
    root_frame0_yaw_rad = _quaternion_yaw_rad(root_frame0_rotation)
    _log(
        "[SubcycleExtract] root frame0 basis: "
        f"position={root_frame0_position}, yaw_deg={round(math.degrees(root_frame0_yaw_rad), 6)}"
    )
    bones = {}
    missing = []
    for bone_name in METAHUMAN_BONES:
        try:
            transform_data = _resolve_transform_data(
                viewer,
                behaviour_viewer,
                update_editor,
                bone_name,
                "global_position",
                "global_rotation",
            )
            if transform_data is None:
                missing.append(bone_name)
                continue
            position_data, rotation_data = transform_data
            frame_keys = []
            for frame in range(start_frame, end_frame + 1):
                global_position = _vector3_to_list(position_data.value(frame))
                global_rotation = _quaternion_to_list(rotation_data.value(frame))
                frame_keys.append({
                    "frame": frame - start_frame,
                    "local_position": _root_relative_position(
                        global_position,
                        root_frame0_position,
                        root_frame0_yaw_rad,
                    ),
                    "local_rotation": _root_relative_rotation(global_rotation, root_frame0_yaw_rad),
                })
            bones[bone_name] = frame_keys
        except Exception as exc:
            _log(f"[SubcycleExtract] bone extract failed: {bone_name} / {exc}")
            missing.append(bone_name)
    if missing:
        _log(f"[SubcycleExtract] missing bones ({len(missing)}): {missing}")
    return bones


def _write_output(payload: dict) -> None:
    if not OUTPUT_JSON:
        raise RuntimeError("NAVI_SUBCYCLE_OUTPUT_JSON 미설정")
    output_path = OUTPUT_JSON.replace("\\", "/")
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as output_file:
        json.dump(payload, output_file, indent=2, ensure_ascii=False)
        output_file.write("\n")
    _log(f"[SubcycleExtract] wrote: {output_path}")


def main() -> int:
    if LOG_PATH and os.path.exists(LOG_PATH):
        os.remove(LOG_PATH)
    if not INPUT_CASC:
        raise RuntimeError("NAVI_CASCADEUR_INPUT_CASC 미설정")
    if not os.path.exists(INPUT_CASC):
        raise RuntimeError(f"input .casc 파일 없음: {INPUT_CASC}")

    import csc

    _log("[SubcycleExtract] === start ===")
    _log(f"[SubcycleExtract] input={INPUT_CASC}")
    _log(f"[SubcycleExtract] output={OUTPUT_JSON}")
    start_frame, end_frame, frame_count = _resolve_frame_range()
    _log(f"[SubcycleExtract] frames={start_frame}..{end_frame} count={frame_count}")

    application = _resolve_application(csc)
    data_source_manager = application.get_data_source_manager()
    data_source_manager.load_scene(INPUT_CASC.replace("\\", "/"))
    view_scene = _resolve_view_scene(application)
    domain_scene = _resolve_domain_scene(view_scene)

    result = {}

    def callback(model_editor, update_editor, scene, session):
        # callback 본문 의 exception = Cascadeur modify_update_with_session 의 internal try/except
        # 에서 silent 처리 가능 → 명시 적 로그 + result["error"] 로 main 에 전달.
        try:
            result["bones"] = _extract_bones(model_editor, update_editor, start_frame, end_frame)
        except Exception as exc:
            _log(f"[SubcycleExtract] _extract_bones FAILED inside callback: {type(exc).__name__}: {exc}")
            _log(traceback.format_exc())
            result["error"] = exc

    _call_modify(domain_scene, "Extract locomotion sub-cycle", callback)
    payload = {
        "subcycle_id": SUBCYCLE_ID,
        "category": CATEGORY,
        "metadata": _metadata(frame_count),
        "phases": _load_phases(frame_count),
        "bones": result.get("bones", {}),
    }
    if not payload["bones"]:
        raise RuntimeError("추출된 bone 데이터가 없습니다")
    _write_output(payload)
    _log("[SubcycleExtract] === done ===")
    return 0


if globals().get("__name__", "__main__") == "__main__":
    try:
        sys.exit(main())
    except Exception:
        _log("[SubcycleExtract] FAILED")
        _log(traceback.format_exc())
        sys.exit(1)
