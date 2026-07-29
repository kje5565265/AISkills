# -*- coding: utf-8 -*-
"""locomotion sub-cycle Python helper 단위 검증.

본 파일은 Phase 2 에서 실행하지 않는다. Phase 3 이후 수동 또는 자동 검증 때
`python Scripts/Cascadeur/Locomotion/two_bone_ik_solver_test.py`
형태로 실행한다.
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from two_bone_ik_solver import (
    axis_angle_to_quaternion,
    look_rotation,
    rotate_vector,
    solve_2bone_ik,
    solve_2bone_points,
)
import extract_subcycle_from_casc as extract_subcycle


class TwoBoneIkSolverTest(unittest.TestCase):
    def rotate_by_quaternion(self, quaternion, vector):
        # 테스트 전용 Hamilton product. 순서는 solver 와 동일한 [w, x, y, z] 다.
        w, x, y, z = [float(value) for value in quaternion]
        vx, vy, vz = [float(value) for value in vector]
        q = np.array([w, x, y, z], dtype=np.float64)
        p = np.array([0.0, vx, vy, vz], dtype=np.float64)
        q_inv = np.array([w, -x, -y, -z], dtype=np.float64)

        def mul(a, b):
            aw, ax, ay, az = a
            bw, bx, by, bz = b
            return np.array([
                aw * bw - ax * bx - ay * by - az * bz,
                aw * bx + ax * bw + ay * bz - az * by,
                aw * by - ax * bz + ay * bw + az * bx,
                aw * bz + ax * by - ay * bx + az * bw,
            ], dtype=np.float64)

        return mul(mul(q, p), q_inv)[1:]

    def assert_vector_close(self, actual, expected, tolerance=1.0e-5):
        self.assertLessEqual(float(np.linalg.norm(np.asarray(actual) - np.asarray(expected))), tolerance)

    def test_rotate_vector_matches_axis_angle_quaternion(self):
        axis = np.array([0.0, 0.0, 1.0])
        vector = np.array([1.0, 0.0, 0.0])
        angle = math.pi * 0.5

        rotated_by_rodrigues = rotate_vector(vector, axis, angle)
        rotated_by_quat = self.rotate_by_quaternion(axis_angle_to_quaternion(axis, angle), vector)

        self.assert_vector_close(rotated_by_rodrigues, [0.0, 1.0, 0.0])
        self.assert_vector_close(rotated_by_quat, [0.0, 1.0, 0.0])

    def test_look_rotation_maps_local_x_to_forward(self):
        forward = np.array([0.0, 1.0, 0.0])
        up = np.array([0.0, 0.0, 1.0])

        rotation = look_rotation(forward, up)

        self.assertAlmostEqual(float(np.linalg.norm(rotation)), 1.0, places=5)
        self.assert_vector_close(self.rotate_by_quaternion(rotation, [1.0, 0.0, 0.0]), forward)
        self.assert_vector_close(self.rotate_by_quaternion(rotation, [0.0, 0.0, 1.0]), up)

    def test_reachable_target_hits_expected_position(self):
        result = solve_2bone_points(
            root_pos=np.array([0.0, 0.0, 0.0]),
            target_pos=np.array([1.0, 1.0, 0.0]),
            l1=1.0,
            l2=1.0,
            pole_hint=np.array([0.0, 0.0, 1.0]),
        )

        self.assertFalse(result.clamped)
        self.assert_vector_close(result.target, [1.0, 1.0, 0.0])
        self.assertAlmostEqual(float(np.linalg.norm(result.knee - result.root)), 1.0, places=5)
        self.assertAlmostEqual(float(np.linalg.norm(result.target - result.knee)), 1.0, places=5)

    def test_straight_limit_keeps_lengths(self):
        result = solve_2bone_points(
            root_pos=[0.0, 0.0, 0.0],
            target_pos=[2.0, 0.0, 0.0],
            l1=1.0,
            l2=1.0,
            pole_hint=[0.0, 0.0, 1.0],
        )

        self.assertTrue(result.clamped)
        self.assertAlmostEqual(float(np.linalg.norm(result.knee - result.root)), 1.0, places=5)
        self.assertAlmostEqual(float(np.linalg.norm(result.target - result.knee)), 1.0, places=5)

    def test_overreach_clamps_to_chain_limit(self):
        result = solve_2bone_points(
            root_pos=[0.0, 0.0, 0.0],
            target_pos=[3.0, 0.0, 0.0],
            l1=1.0,
            l2=1.0,
            pole_hint=[0.0, 0.0, 1.0],
        )

        self.assertTrue(result.clamped)
        self.assertLess(float(np.linalg.norm(result.target)), 2.0)
        self.assertAlmostEqual(float(np.linalg.norm(result.knee - result.root)), 1.0, places=5)
        self.assertAlmostEqual(float(np.linalg.norm(result.target - result.knee)), 1.0, places=5)

    def test_parallel_pole_hint_uses_stable_fallback(self):
        thigh_rot, calf_rot = solve_2bone_ik(
            root_pos=[0.0, 0.0, 0.0],
            target_pos=[1.0, 0.0, 0.0],
            l1=0.7,
            l2=0.7,
            pole_hint=[1.0, 0.0, 0.0],
        )

        self.assertFalse(np.isnan(thigh_rot).any())
        self.assertFalse(np.isnan(calf_rot).any())
        self.assertAlmostEqual(float(np.linalg.norm(thigh_rot)), 1.0, places=5)
        self.assertAlmostEqual(float(np.linalg.norm(calf_rot)), 1.0, places=5)

    def test_zero_distance_rejected(self):
        with self.assertRaises(ValueError):
            solve_2bone_points(
                root_pos=[0.0, 0.0, 0.0],
                target_pos=[0.0, 0.0, 0.0],
                l1=1.0,
                l2=1.0,
                pole_hint=[0.0, 0.0, 1.0],
            )


class ExtractSubcycleTransformTest(unittest.TestCase):
    def assert_vector_close(self, actual, expected, tolerance=1.0e-5):
        self.assertLessEqual(float(np.linalg.norm(np.asarray(actual) - np.asarray(expected))), tolerance)

    def assert_quaternion_equivalent(self, actual, expected, tolerance=1.0e-5):
        actual_array = np.asarray(actual, dtype=np.float64)
        expected_array = np.asarray(expected, dtype=np.float64)
        dot = abs(float(np.dot(actual_array, expected_array)))
        self.assertLessEqual(abs(1.0 - dot), tolerance)

    def test_root_relative_position_removes_root_frame0_yaw(self):
        root_position = [10.0, 20.0, 3.0]
        root_yaw = math.pi * 0.5
        global_position = [10.0, 21.0, 5.0]

        local_position = extract_subcycle._root_relative_position(global_position, root_position, root_yaw)

        self.assert_vector_close(local_position, [1.0, 0.0, 2.0])

    def test_root_relative_rotation_removes_root_frame0_yaw(self):
        root_yaw = math.pi * 0.5
        global_rotation = extract_subcycle._yaw_quaternion_z(math.pi)

        local_rotation = extract_subcycle._root_relative_rotation(global_rotation, root_yaw)

        self.assert_quaternion_equivalent(local_rotation, extract_subcycle._yaw_quaternion_z(math.pi * 0.5))


if __name__ == "__main__":
    unittest.main()
