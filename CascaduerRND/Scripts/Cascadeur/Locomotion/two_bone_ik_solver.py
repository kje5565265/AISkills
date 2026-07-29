# -*- coding: utf-8 -*-
"""Cascadeur locomotion sub-cycle 보정용 analytic 2-bone IK solver.

§8 사양의 Lee & Shin 계열 2-bone analytic IK 를 Python / numpy 로 구현한다.
반환 quaternion 은 Cascadeur fullbodyKeys schema 와 동일하게 [w, x, y, z] 순서다.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


EPSILON = 1.0e-6
REACH_EPSILON = 1.0e-4


@dataclass(frozen=True)
class TwoBonePoints:
    """IK 적용 후 검증에 사용할 관절 위치 결과."""

    root: np.ndarray
    knee: np.ndarray
    target: np.ndarray
    pole: np.ndarray
    clamped: bool


def _as_vec3(value: np.ndarray | list[float] | tuple[float, float, float], label: str) -> np.ndarray:
    vector = np.asarray(value, dtype=np.float64)
    if vector.shape != (3,):
        raise ValueError(f"{label} 는 3차원 벡터여야 합니다: shape={vector.shape}")
    return vector


def _normalize(vector: np.ndarray, label: str) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    if norm < EPSILON:
        raise ValueError(f"{label} 벡터 길이가 너무 작습니다")
    return vector / norm


def _fallback_pole(direction: np.ndarray) -> np.ndarray:
    """direction 과 평행하지 않은 안정적인 pole 후보를 고른다."""
    candidates = (
        np.array([0.0, 0.0, 1.0], dtype=np.float64),
        np.array([0.0, 1.0, 0.0], dtype=np.float64),
        np.array([1.0, 0.0, 0.0], dtype=np.float64),
    )
    best = candidates[0]
    best_length = -1.0
    for candidate in candidates:
        projected = candidate - direction * float(np.dot(candidate, direction))
        length = float(np.linalg.norm(projected))
        if length > best_length:
            best = projected
            best_length = length
    return _normalize(best, "fallback pole")


def _project_pole(pole_hint: np.ndarray, direction: np.ndarray) -> np.ndarray:
    pole = pole_hint - direction * float(np.dot(pole_hint, direction))
    pole_norm = float(np.linalg.norm(pole))
    if pole_norm < REACH_EPSILON:
        return _fallback_pole(direction)
    return pole / pole_norm


def quaternion_normalize(quaternion: np.ndarray | list[float]) -> np.ndarray:
    quat = np.asarray(quaternion, dtype=np.float64)
    if quat.shape != (4,):
        raise ValueError(f"quaternion 은 [w, x, y, z] 4차원이어야 합니다: shape={quat.shape}")
    norm = float(np.linalg.norm(quat))
    if norm < EPSILON:
        raise ValueError("quaternion 길이가 너무 작습니다")
    return quat / norm


def quaternion_multiply(a: np.ndarray | list[float], b: np.ndarray | list[float]) -> np.ndarray:
    aw, ax, ay, az = quaternion_normalize(a)
    bw, bx, by, bz = quaternion_normalize(b)
    return quaternion_normalize(np.array([
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    ], dtype=np.float64))


def quaternion_inverse(quaternion: np.ndarray | list[float]) -> np.ndarray:
    w, x, y, z = quaternion_normalize(quaternion)
    return np.array([w, -x, -y, -z], dtype=np.float64)


def axis_angle_to_quaternion(axis: np.ndarray | list[float], angle: float) -> np.ndarray:
    axis_vec = _normalize(_as_vec3(axis, "axis"), "axis")
    half = float(angle) * 0.5
    sin_half = math.sin(half)
    return quaternion_normalize(np.array([
        math.cos(half),
        axis_vec[0] * sin_half,
        axis_vec[1] * sin_half,
        axis_vec[2] * sin_half,
    ], dtype=np.float64))


def rotate_vector(vector: np.ndarray | list[float], axis: np.ndarray | list[float], angle: float) -> np.ndarray:
    """Rodrigues 공식 기반 벡터 회전."""
    vec = _as_vec3(vector, "vector")
    axis_vec = _normalize(_as_vec3(axis, "axis"), "axis")
    cos_a = math.cos(float(angle))
    sin_a = math.sin(float(angle))
    return (
        vec * cos_a
        + np.cross(axis_vec, vec) * sin_a
        + axis_vec * float(np.dot(axis_vec, vec)) * (1.0 - cos_a)
    )


def _quaternion_from_matrix(matrix: np.ndarray) -> np.ndarray:
    """3x3 회전 행렬을 [w, x, y, z] quaternion 으로 변환한다."""
    trace = float(matrix[0, 0] + matrix[1, 1] + matrix[2, 2])
    if trace > 0.0:
        scale = math.sqrt(trace + 1.0) * 2.0
        w = 0.25 * scale
        x = (matrix[2, 1] - matrix[1, 2]) / scale
        y = (matrix[0, 2] - matrix[2, 0]) / scale
        z = (matrix[1, 0] - matrix[0, 1]) / scale
    elif matrix[0, 0] > matrix[1, 1] and matrix[0, 0] > matrix[2, 2]:
        scale = math.sqrt(1.0 + matrix[0, 0] - matrix[1, 1] - matrix[2, 2]) * 2.0
        w = (matrix[2, 1] - matrix[1, 2]) / scale
        x = 0.25 * scale
        y = (matrix[0, 1] + matrix[1, 0]) / scale
        z = (matrix[0, 2] + matrix[2, 0]) / scale
    elif matrix[1, 1] > matrix[2, 2]:
        scale = math.sqrt(1.0 + matrix[1, 1] - matrix[0, 0] - matrix[2, 2]) * 2.0
        w = (matrix[0, 2] - matrix[2, 0]) / scale
        x = (matrix[0, 1] + matrix[1, 0]) / scale
        y = 0.25 * scale
        z = (matrix[1, 2] + matrix[2, 1]) / scale
    else:
        scale = math.sqrt(1.0 + matrix[2, 2] - matrix[0, 0] - matrix[1, 1]) * 2.0
        w = (matrix[1, 0] - matrix[0, 1]) / scale
        x = (matrix[0, 2] + matrix[2, 0]) / scale
        y = (matrix[1, 2] + matrix[2, 1]) / scale
        z = 0.25 * scale
    return quaternion_normalize(np.array([w, x, y, z], dtype=np.float64))


def look_rotation(forward: np.ndarray | list[float], up: np.ndarray | list[float]) -> np.ndarray:
    """로컬 +X 축을 forward 로 향하게 하는 world quaternion 을 만든다."""
    x_axis = _normalize(_as_vec3(forward, "forward"), "forward")
    up_vec = _as_vec3(up, "up")
    z_axis = up_vec - x_axis * float(np.dot(up_vec, x_axis))
    if float(np.linalg.norm(z_axis)) < REACH_EPSILON:
        z_axis = _fallback_pole(x_axis)
    else:
        z_axis = _normalize(z_axis, "up")
    y_axis = _normalize(np.cross(z_axis, x_axis), "right")
    z_axis = _normalize(np.cross(x_axis, y_axis), "up")
    rotation_matrix = np.column_stack((x_axis, y_axis, z_axis))
    return _quaternion_from_matrix(rotation_matrix)


def solve_2bone_points(
    root_pos: np.ndarray | list[float],
    target_pos: np.ndarray | list[float],
    l1: float,
    l2: float,
    pole_hint: np.ndarray | list[float],
) -> TwoBonePoints:
    """2-bone IK 의 위치 해를 계산한다.

    root_pos 와 target_pos 는 meters / world 기준이다. target 이 도달 한계 밖이면
    체인 길이에 맞게 target 을 clamp 하고 clamped=True 를 반환한다.
    """
    root = _as_vec3(root_pos, "root_pos")
    target = _as_vec3(target_pos, "target_pos")
    pole_input = _as_vec3(pole_hint, "pole_hint")
    upper_len = float(l1)
    lower_len = float(l2)
    if upper_len <= 0.0 or lower_len <= 0.0:
        raise ValueError(f"bone length 는 양수여야 합니다: l1={l1}, l2={l2}")

    delta = target - root
    distance = float(np.linalg.norm(delta))
    if distance < EPSILON:
        raise ValueError("root_pos 와 target_pos 가 너무 가까워 IK 평면을 정의할 수 없습니다")

    direction = delta / distance
    max_reach = max(upper_len + lower_len - REACH_EPSILON, REACH_EPSILON)
    min_reach = max(abs(upper_len - lower_len) + REACH_EPSILON, REACH_EPSILON)
    clamped_distance = min(max(distance, min_reach), max_reach)
    clamped = abs(distance - clamped_distance) > EPSILON
    solved_target = root + direction * clamped_distance

    pole = _project_pole(pole_input, direction)
    along = (
        upper_len * upper_len
        - lower_len * lower_len
        + clamped_distance * clamped_distance
    ) / (2.0 * clamped_distance)
    height_sq = max(upper_len * upper_len - along * along, 0.0)
    height = math.sqrt(height_sq)
    knee = root + direction * along + pole * height

    return TwoBonePoints(
        root=root,
        knee=knee,
        target=solved_target,
        pole=pole,
        clamped=clamped,
    )


def solve_2bone_ik(
    root_pos: np.ndarray | list[float],
    target_pos: np.ndarray | list[float],
    l1: float,
    l2: float,
    pole_hint: np.ndarray | list[float],
) -> tuple[np.ndarray, np.ndarray]:
    """analytic 2-bone IK 를 풀고 (thigh_world, calf_local) quaternion 을 반환한다."""
    points = solve_2bone_points(root_pos, target_pos, l1, l2, pole_hint)
    thigh_dir = _normalize(points.knee - points.root, "thigh direction")
    calf_dir = _normalize(points.target - points.knee, "calf direction")

    thigh_world_rot = look_rotation(thigh_dir, points.pole)
    calf_world_rot = look_rotation(calf_dir, points.pole)
    calf_local_rot = quaternion_multiply(quaternion_inverse(thigh_world_rot), calf_world_rot)

    return thigh_world_rot, calf_local_rot


def get_baked_knee_forward(
    thigh_world: np.ndarray | list[float],
    calf_world: np.ndarray | list[float],
    foot_world: np.ndarray | list[float],
) -> np.ndarray:
    """sub-cycle baked 위치에서 무릎 forward pole vector 를 추출한다."""
    thigh = _as_vec3(thigh_world, "thigh_world")
    calf = _as_vec3(calf_world, "calf_world")
    foot = _as_vec3(foot_world, "foot_world")
    chain_dir = _normalize(foot - thigh, "chain direction")
    knee_offset = calf - thigh
    forward = knee_offset - chain_dir * float(np.dot(knee_offset, chain_dir))
    if float(np.linalg.norm(forward)) < REACH_EPSILON:
        return _fallback_pole(chain_dir)
    return _normalize(forward, "knee forward")
