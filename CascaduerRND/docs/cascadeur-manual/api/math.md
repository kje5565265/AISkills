---
title: csc.math 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — math 모듈 (Quaternion, Rotation, Transform, 유틸 함수)
---

# csc.math — 수학 유틸

회전/변환 표현 + 기본 수학 유틸. 회전축 변환, 방향 바꾸기 등 로코모션 자동화에 활용 가능.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# csc.math.Quaternion

회전 연산을 위한 쿼터니언 클래스.

## Methods

### `__init__(self, w: float, x: float, y: float, z: float) -> None`

### `identity() -> csc.math.Quaternion` (static)
단위 쿼터니언 반환.

### `from_two_vectors(arg0: ndarray[float32[3,1]], arg1: ndarray[float32[3,1]]) -> csc.math.Quaternion` (static)
한 벡터에서 다른 벡터로의 회전 쿼터니언 생성.

### `inverse(self) -> csc.math.Quaternion`
역 쿼터니언.

### `__mul__(self, arg0: csc.math.Quaternion) -> csc.math.Quaternion` (overloaded)
쿼터니언 곱 또는 벡터 회전.

### `__mul__(self, arg0: ndarray[float32[3,1]]) -> ndarray[float32[3,1]]`
3D 벡터에 회전 적용.

### `w() / x() / y() / z()` -> float
성분 반환.

---

# csc.math.Rotation

오일러 각 기반 3D 회전.

## Methods

### `__init__(self) -> None`

### `__mul__(self, arg0: csc.math.Rotation) -> csc.math.Rotation`
회전 합성.

### `from_angle_axis(*args, **kwargs)` (static, overloaded)
- `from_angle_axis(angle: float, axis: ndarray[float32[3,1]]) -> Rotation`
- `from_angle_axis(angle_axis: AngleAxis) -> Rotation`

### `from_euler(*args, **kwargs)` (static, overloaded)
- `from_euler(x: float, y: float, z: float) -> Rotation`
- `from_euler(vec3f: ndarray[float32[3,1]]) -> Rotation`

### `from_quaternion(*args, **kwargs)` (static, overloaded)
- `from_quaternion(w, x, y, z) -> Rotation`
- `from_quaternion(quaternion: Quaternion) -> Rotation`

### `from_rotation_matrix(arg0: ndarray[float32[3,3]]) -> Rotation` (static)

### `inverse(self) -> Rotation`

### `to_angle_axis(self) -> AngleAxis`
### `to_euler_angles(self) -> ndarray[float32[3,1]]`
### `to_euler_angles_x_y_z(self) -> ndarray[float32[3,1]]`
### `to_quaternion(self) -> Quaternion`
### `to_rotation_matrix(self) -> ndarray[float32[3,3]]`

---

# csc.math.ScaledTransform

position + rotation + scale을 담는 트랜스폼.

## Methods

### `__init__(self) -> None`
### `__copy__(self) -> ScaledTransform`
### `__deepcopy__(self, arg0: dict) -> ScaledTransform`

## Attributes

- `position` — Vector3f (get/set)
- `rotation` — Rotation (get/set)
- `scale` — Vector3f (get/set)

---

# csc.math.OrthogonalTransform

position + rotation만 담는 직교 변환.

## Methods

### `__init__(*args, **kwargs)` (overloaded)
- `__init__(self, position: ndarray[float32[3,1]], rotate: Quaternion) -> None`
- `__init__(self) -> None`

## Attributes

- `position` — Vector3f (get/set)
- `rotation` — Rotation (get/set)

---

# csc.math.Triangle

3D 공간의 삼각형.

## Attributes

- `point1` — Vector3f (get/set)
- `point2` — Vector3f (get/set)
- `point3` — Vector3f (get/set)

## Methods

### `__init__(self, point1, point2, point3) -> None`
세 꼭짓점으로 초기화 (각각 ndarray[float32[3,1]]).

---

# csc.math.SizesInterval

[start, end] 정수 구간.

## Methods

### `__init__(*args, **kwargs)` (overloaded)
- `__init__(self) -> None`
- `__init__(self, start: int, end: int) -> None`

### `start(self) -> int`
### `end(self) -> int`
### `empty(self) -> bool`
### `contains(self, i: int) -> bool`
### `inside_interval_inclusive(self, number: int) -> bool`

### `construct_in_right_order(first: int, second: int) -> SizesInterval` (static)
### `safe_construct(first: int, second: int) -> SizesInterval` (static)
### `intersect_intervals(first: SizesInterval, second: SizesInterval) -> SizesInterval` (static)
### `union_overlaping_intervals(first: SizesInterval, second: SizesInterval) -> SizesInterval` (static)

### `__eq__(self, arg0: SizesInterval) -> bool`
### `__lt__(self, arg0: SizesInterval) -> bool`

---

# csc.math — Free Functions

## `transform_point(transform_or_matrix, point) -> Vector3f` (overloaded)
- `transform_point(transform: OrthogonalTransform, point: ndarray[float32[3,1]]) -> ndarray[float32[3,1]]`
- `transform_point(matrix: ndarray[float32[4,4]], point: ndarray[float32[3,1]]) -> ndarray[float32[3,1]]`
3D 포인트에 변환 적용 (직교 변환 또는 4x4 행렬).

## `inverse_transform_point(transform: OrthogonalTransform, point) -> Vector3f`
역변환 적용 — 변환된 공간의 포인트를 원 좌표계로.

## `euler_angles_to_quaternion_x_y_z(euler_angles: ndarray[float32[3,1]]) -> Quaternion`
XYZ 순 오일러 각 → 쿼터니언.

## `modify_position_by_matrix(matrix: ndarray[float32[3,3]], position: ndarray[float32[3,1]]) -> Vector3f`
3x3 행렬 변환을 3D 포지션에 적용.

## `transforms_difference(first: OrthogonalTransform, second: OrthogonalTransform) -> OrthogonalTransform`
두 직교 변환의 상대 변환(first → second) 반환.

## `basic_transform_from_triangle(triangle: Triangle) -> OrthogonalTransform`
삼각형으로부터 직교 변환 도출.

## `project_point_on_basic_line(line_direction: ndarray[float32[3,1]], point: ndarray[float32[3,1]]) -> Vector3f`
원점과 방향 벡터로 정의된 기본 선에 포인트를 투영.

## `get_m3f_diag(matrix: ndarray[float32[3,3]]) -> ndarray[float32[3,1]]`
3x3 float 행렬의 대각 성분을 3x1 벡터로 추출.
