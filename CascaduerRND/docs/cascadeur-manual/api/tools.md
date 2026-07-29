---
title: csc.tools 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — tools 모듈 (Rigging, Mirror, Selection, Physics, Posing, Render, Trajectory, Attractor)
---

# csc.tools — 툴 집합

Cascadeur 에디터 도구들의 Python 래퍼. `app.get_tools_manager().get_tool("ToolName")` 으로 획득.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# Rigging

## csc.tools.RiggingModeTool

리깅 모드 진입/리그 구조 보존/복원. 조인트 데이터 + 레이어 ID + 오브젝트 ID 영속화.

### Methods

세션 파라미터는 `csc.domain.Session`.

#### Joints
- `get_joints_data(self) -> dict[csc.model.ObjectId, list[JointData]]`
- `set_joints_data(self, session, data: dict[ObjectId, list[JointData]]) -> None`
- `erase_joints_data(self, session) -> None`

#### Layer IDs
- `get_layer_id_by_object_ids(self) -> dict[csc.Guid, list[ObjectId]]`
- `get_layers_ids(self) -> set[csc.Guid]`
- `set_layers_ids(self, session, ids: set[csc.Guid]) -> None`
- `erase_layer_id_by_object_ids(self, session) -> None`
- `erase_layers_ids(self, session) -> None`

#### Preserved Data
- `get_preserved_data(self) -> dict[DataKey, list]`
- `set_preserved_data(self, session, data) -> None`
- `erase_preserved_data(self, session) -> None`

#### Preserved Object IDs
- `get_preserved_object_ids(self) -> dict[csc.model.PathName, ObjectId]`
- `set_preserved_object_ids(self, session, data) -> None`
- `erase_preserved_object_ids(self, session) -> None`

#### Preserved Settings
- `get_preserved_setting(self) -> dict[DataKey, list[bool | int]]`
- `set_preserved_setting(self, session, setting) -> None`
- `erase_preserved_setting(self, session) -> None`

#### Undo/Redo
- `set_undo_redo_context(self, session, reactor: Callable, undo_context, redo_context) -> None`

## csc.tools.JointData

리깅 시 조인트 로컬 트랜스폼 묶음.

### Attributes
- `local_position` — numpy.ndarray
- `local_rotation` — csc.math.Rotation
- `local_scale` — numpy.ndarray
- `visibility` — int

## csc.tools.ObjectKey

PathName + 비헤이비어 이름 조합 키.

### Properties
- `behaviour_name` — str
- `path_name` — csc.model.PathName

### Methods
- `__init__(self) -> None`
- `__eq__`, `__ne__`, `__hash__`

## csc.tools.DataKey

ObjectKey + 데이터 이름 조합 키.

### Properties
- `object_key` — ObjectKey
- `data_name` — str

### Methods
- `__init__(self) -> None`
- `__eq__`, `__ne__`, `__hash__`

---

# Mirror

## csc.tools.MirrorTool

미러 평면 기반 프레임/구간 미러링. 좌/우 페어 자동 전환에 활용 (**로코모션 L↔R 양산 후보**).

### Methods

#### `core(self) -> csc.tools.mirror.Core`
실제 미러 연산 객체 획득.

## csc.tools.mirror.Core

### Methods

#### `plane(self) -> csc.math.Plane`
#### `set_plane(self, plane: csc.math.Plane) -> None`

#### `mirror_frame(self, ids: set[ObjectId]) -> None`
현재 프레임만 미러.

#### `mirror_interval(self, ids: set[ObjectId]) -> None`
현재 선택 구간 미러.

### 사용 예

```python
import csc
app = csc.app.get_application()
scene_manager = app.get_scene_manager()
tools_manager = app.get_tools_manager()
mirror_tool = tools_manager.get_tool("MirrorTool").editor(scene_manager.current_scene())
core = mirror_tool.core()
core.set_plane(csc.math.Plane([1.0, 0.0, 0.0], [0.0, 0.0, 0.0]))  # YZ 평면 기준
core.mirror_interval(selected_object_ids)
```

---

# Selection

## csc.tools.SelectionGroups

Selection Group 관리 툴.

### Methods
- `core(self) -> csc.tools.selection.Core`
- `activate(self, arg0, arg1) -> None`
- `deactivate(self, arg0, arg1) -> None`
- `import_file(self, path: str) -> None`

## csc.tools.selection.Core

### Methods
- `get_group(self, idx: int) -> csc.tools.selection.Group`
- `get_groups(self) -> dict[int, Group]`
- `set_group(self, index: int, group: Group) -> None`
- `set_groups(self, groups: dict[int, Group]) -> None`
- `process(self, index: int, mode: csc.tools.selection.Mode) -> None`

## csc.tools.selection.Mode / Group

- `Mode` — 선택 모드 Enum
- `Group` — 선택 그룹 인스턴스

---

# Physics

## csc.tools.AutoPhysicTool

오토피직스 제어.

### Methods
- `turn_off(self) -> None`
- `turn_off_all_fulcrum_points(self) -> None`

## csc.tools.AnimationPointsTypes

물리 툴의 기본 포인트(Center of Mass 등) 프레임별 관리.

### Constructor
```
__init__(arg0: int, arg1: int, arg2: csc.domain.Scene, arg3: StaticPointsTypes) -> None
```

### Methods
- `get_fulcrum_points(self) -> dict[int, set[ObjectId]]` — 풀크럼 포인트 (frame → ids)
- `get_fulcrum_points_with_group(self) -> dict[int, set[ObjectId]]`
- `get_collision_points(self) -> dict[int, set[ObjectId]]`
- `get_frame_collision_info_points(self) -> dict[int, dict[ObjectId, CollisionInfoForObject]]`
- `get_touch_points(self) -> dict[int, set[ObjectId]]`

## csc.tools.CollisionInfoForObject

프레임별 오브젝트 충돌 정보 래퍼. (세부 시그니처는 원본 문서 참조)

## csc.tools.FulcrumCollisionInfo

풀크럼 포인트 충돌 정보. (세부 시그니처는 원본 문서 참조)

---

# Posing

## csc.tools.AutoPosingTool

오토포징(AI 포징) 툴.

### Methods
- `add(self, arg0: csc.domain.Session) -> None`
- `update(self, arg0: csc.domain.Session) -> None`
- `activate(self, arg0, arg1)` / `deactivate(self, arg0, arg1)`

---

# Unbaking

## csc.tools.AnimationUnbakingTool

베이크된 애니메이션을 키 기반으로 역변환.

### Methods
- `get_interpolation_difference(self) -> float`

---

# Attractor

## csc.tools.AttractorTool

어트랙터 툴 — 물체를 지정 위치로 끌어당기는 기능.

### Methods
- `get_general_settings(self) -> csc.tools.attractor.AttractorGeneralSettings`
- `is_only_key_frames(self) -> bool`

## csc.tools.attractor.AttractorGeneralSettings

### Properties
- `factor` — 강도
- `mode` — 모드
- `mode_relative_to_pivot`
- `physic_type`
- `pivot` — 피봇
- `position_axis`
- `rotation_axis`
- `scale_axis`

## csc.tools.attractor.attract(args) -> None

함수 형태 — `Args` 객체로 한 번에 적용.

## csc.tools.attractor.Args / SpaceMode / ArgsMode / GSRotationAxis / GSAxisFlag / GSAxisIndex / GSPhysicsType

Args는 attract 호출에 필요한 파라미터 묶음, 나머지는 Enum. (세부 멤버는 원본 문서 참조)

---

# Rendering

## csc.tools.RenderParameters

렌더 파라미터 묶음.

### Properties
- `width`
- `height`
- `samples`

## csc.tools.RenderToFile

### Methods
- `take_image(self, scene_view: csc.view.Scene, render_parameters: RenderParameters, file_name: str) -> None`
  단일 프레임 이미지.
- `play_to_images_sequence(self, scene_view, render_parameters, folder_name: str) -> None`
  이미지 시퀀스.
- `play_to_video_file(self, scene_view, render_parameters, file_name: str) -> None`
  비디오 파일.

---

# Trajectory

## csc.tools.Trajectory

궤적 시각화/편집.

### Methods
- `activate(self, arg0, arg1)` / `deactivate(self, arg0, arg1)`

## csc.tools.BallisticTrajectory

탄도 궤적 전용.

### Methods
- `activate(self, arg0, arg1)` / `deactivate(self, arg0, arg1)`

---

# Misc

## csc.tools.ActivateDeactivate

오브젝트 활성/비활성 전환.

### Methods
- `activate(self, session: csc.domain.Session, mapping: dict[ObjectId, ObjectId]) -> bool`
- `deactivate(self, session: csc.domain.Session, ids: set[ObjectId]) -> None`
