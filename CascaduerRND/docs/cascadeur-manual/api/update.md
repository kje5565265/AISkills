---
title: csc.update 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — update 모듈 (노드 그래프, 데이터/함수, 속성, 커넥션)
---

# csc.update — 업데이트 에디터 (노드 그래프)

Cascadeur 내부 계산 그래프(rigging mode에서 보이는 node graph). Object/Group 아래에 RegularData, RegularFunction, Setting들이 배치되며, NodeAttribute를 Connection으로 연결한다.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# csc.update.Update

업데이트 에디터 전체.

## Methods

### `__init__(*args, **kwargs)`

### `root(self) -> ObjectGroup`
업데이트 계층의 루트 ObjectGroup 반환.

### `get_node_by_id(self, id) -> Node`
ID로 노드 조회. 허용 ID: `GroupId | InterfaceId | ExternalPropertiesId | ConstantDatasId | ConstantSettingsId | ObjectId | HyperedgeId | DataId | SettingFunctionId | SettingId`.

### `get_object_by_id(self, arg0: csc.model.ObjectId) -> Object`

### `delete_node(self, id) -> None`
`get_node_by_id`와 동일한 ID 타입 허용.

### `ungroup(self, group: Group) -> None`
그룹 해체.

---

# csc.update.Node (베이스 클래스)

노드 그래프의 기본 클래스. Object, Group, RegularData 등 모든 노드가 상속.

## Methods

### `__init__(*args, **kwargs)`

### `attributes(self, d: csc.Direction) -> list[NodeAttribute]`
지정 방향(Input/Output)의 모든 속성.

### `equal_to(self, arg0: Node) -> bool`

### `full_name(self) -> str`
부모 노드 경로 포함 전체 이름.

### `has_input(self, name: str) -> bool`
### `has_output(self, name: str) -> bool`

### `id(self) -> Union[GroupId, InterfaceId, ExternalPropertiesId, ConstantDatasId, ConstantSettingsId, ObjectId, HyperedgeId, DataId, SettingFunctionId, SettingId]`

### `input(self, name: str) -> NodeAttribute`
### `inputs(self) -> list[NodeAttribute]`
### `output(self, name: str) -> NodeAttribute`
### `outputs(self) -> list[NodeAttribute]`

### `is_active(self) -> bool`
현재 actuality 상태에서 활성 여부.

### `is_fictive(self) -> bool`

### `name(self) -> str`
### `set_name(self, name: str) -> None`

### `parent_group(self) -> Group`
### `parent_object(self) -> Object`

---

# csc.update.InterfaceNode (Node 상속)

그룹 내부에서 외부 노드와의 연결을 관리하는 노드. 속성은 `InterfaceAttribute` 타입.

## Methods

### `add_attribute(self, name: str) -> InterfaceAttribute`
### `remove_attribute(self, attribute: InterfaceAttribute) -> None`
### `move_attribute(self, attribute: InterfaceAttribute, position: int) -> None`

### `direction(self) -> csc.Direction`
### `interface_attributes(self) -> list[InterfaceAttribute]`

---

# csc.update.Object (Node 상속)

오브젝트 노드. 기능 제한적 — 실무에서는 UpdateGroup 사용 권장.

## Methods

### `object_id(self) -> csc.model.ObjectId`
### `root_group(self) -> UpdateGroup`
### `add_input(self, name: str) -> InterfaceAttribute`
### `add_output(self, name: str) -> InterfaceAttribute`

---

# csc.update.Group (Node 상속)

노드 계층 관리 그룹.

## Methods

### Node Access
- `node(*args, **kwargs)` (overloaded) — 이름/ID로 노드 접근
- `node_deep(name: str) -> Node` — 재귀 접근
- `node_with_type(type_name: str, name: str) -> Node`
- `node_with_type_deep(type_name: str, name: str) -> Node`
- `has_node(name: str) -> bool`
- `nodes(self) -> set[Node]`
- `leaf_children(self) -> set[Node]`

### Group Operations
- `create_group(name: str) -> Group`
- `group(nodes: set[Node], name: str) -> Group`
- `group_id(self) -> GroupId`
- `delete_node(node: Node) -> None`

### Interface
- `add_input(name: str) -> InterfaceAttribute`
- `add_output(name: str) -> InterfaceAttribute`
- `interface_input(name: str) -> InterfaceAttribute`
- `interface_output(name: str) -> InterfaceAttribute`
- `interface_inputs(self) -> list[InterfaceAttribute]`
- `interface_outputs(self) -> list[InterfaceAttribute]`
- `interface_node(direction: csc.Direction) -> InterfaceNode`
- `input_interface_node(self) -> InterfaceNode`
- `output_interface_node(self) -> InterfaceNode`

### Virtual Nodes
- `constant_datas(self) -> ConstantDatas`
- `constant_settings(self) -> ConstantSettings`

### Utility
- `is_root(self) -> GroupId`

---

# csc.update.ObjectGroup (Group 상속)

오브젝트 그룹 노드.

## Methods

### `create_object(self, name: str) -> Object` (overloaded)
- `create_object(name: str, id: csc.model.ObjectId) -> Object`

### `create_sub_object_group(self, name: str) -> ObjectGroup`

### `object_groups(self) -> set[ObjectGroup]`
### `objects(self) -> set[Object]`

---

# csc.update.UpdateGroup (Group 상속)

실제 update 로직을 담는 그룹 — 데이터/함수 생성 경로.

## Methods

### Data Creation
- `create_regular_data(name: str, value, mode: csc.model.DataMode = Static) -> RegularData`
  - `value`: bool, int, float, ndarray, Rotation, Quaternion, str
- `create_setting_data(name: str, value, mode: csc.model.SettingMode = Static) -> SettingData`
  - `value`: bool, int

### Function Creation
- `create_regular_function(name: str, function: str) -> RegularFunction`
- `create_setting_function(name: str, function_name: str) -> SettingFunction`

### Sub-group
- `create_sub_update_group(name: str) -> UpdateGroup`
- `create_sub_update_group2(name: str, group_id: GroupId) -> UpdateGroup`

### Accessors
- `external_properties(self) -> ExternalProperties`
- `groups(self) -> set[UpdateGroup]`
- `regular_datas(self) -> set[RegularData]`
- `regular_functions(self) -> set[RegularFunction]`
- `setting_functions(self) -> set[SettingFunction]`
- `settings_datas(self) -> set[SettingData]`

---

# csc.update.RegularData (Node 상속)

데이터 노드 — 애니메이션/스태틱 값 보관.

## Methods

### `data_id(self) -> csc.model.DataId`

### `mode(self) -> csc.model.DataMode`
Animation / Static 구분.

### `input(self) -> RegularDataAttribute`
### `output(self) -> RegularDataAttribute`
### `attribute(self, d: csc.Direction) -> RegularDataAttribute`

### `actuality(self) -> ActualityAttribute`
### `is_actual(self) -> bool`
### `set_actual(self, act: bool) -> None`

### Value
- `value(*args, **kwargs)` (overloaded) — optional frame
- `set_value(*args, **kwargs)` (overloaded) — value (+ optional frame)
- 지원 타입: bool, int, float, Vector3, Vector4, Rotation, matrices, Quaternion, str, bool arrays

### Interpolation
- `get_lerp_mode(self) -> LerpMode`
- `set_lerp_mode(self, mode: LerpMode) -> None`
- `get_explicit_linear(self) -> bool`
- `set_explicit_linear(self, bool) -> None`
- `get_apply_euler_filter(self) -> bool`
- `set_apply_euler_filter(self, bool) -> None`

### Period (사이클)
- `get_period(self) -> Optional[float]`
- `set_period(self, period: float) -> None`
- `remove_period(self) -> None`

### `set_description_value(self, name: str) -> None`

---

# csc.update.RegularFunction (Node 상속)

데이터들 간 연산 노드.

## Methods

### `func_id(self) -> csc.model.HyperedgeId`
### `type_name(self) -> str`

### Arguments
- `arguments(self) -> list[RegularFunctionAttribute]`
- `results(self) -> list[RegularFunctionAttribute]`
- `activity(self) -> ActivityAttribute`

### Vector Operations
- `increase_vector(self, path: str, direction: csc.Direction) -> RegularFunctionAttribute`
- `decrease_vector(self, path: str, direction: csc.Direction) -> None`
- `resize_vector_inputs(self, count: int, path: str) -> None`
- `resize_vector_outputs(self, count: int, path: str) -> None`
- `remove_attribute(self, attribute: RegularFunctionAttribute) -> None`

### Convertibility
- `is_convertible(self) -> bool`
- `set_convertible(self, convertible: bool) -> None`

---

# csc.update.SettingData (Node 상속)

설정(bool/int) 데이터 노드.

## Methods

### `data_id(self) -> csc.model.SettingId`
### `output(self) -> SettingDataAttribute`

### Value
- `value(*args, **kwargs)` (overloaded) — bool/int8, optional frame
- `set_value(*args, **kwargs)` (overloaded)

---

# csc.update.SettingFunction (Node 상속)

설정 연산 함수 노드.

## Methods

### `func_id(self) -> csc.model.SettingFunctionId`
### `type_name(self) -> str`

### `arguments(self) -> list[SettingFunctionAttribute]`
### `results(self) -> list[SettingFunctionAttribute]`

### `increase_input_vector(self, index: int) -> SettingFunctionAttribute`
### `decrease_input_vector(self, index: int) -> None`
### `resize_vector_inputs(self, index: int, count: int) -> None`
### `remove_attribute(self, attribute: SettingFunctionAttribute) -> None`

### `is_convertible(self) -> bool`
### `set_convertible(self, convertible: bool) -> None`

---

# csc.update.ConstantDatas (Node 상속)

상수 데이터 컨테이너. 모든 그룹에 존재.

## Methods

### `add_data(self, name: str, value) -> None`
- `value`: bool, int, float, ndarray(3x1, 4x1 float32), Rotation, 3x3/4x4 matrices, Quaternion, str, 3x1 bool array

---

# csc.update.ConstantSettings (Node 상속)

상수 설정 컨테이너.

## Methods

### `add_setting(self, name: str, value: Union[bool, int]) -> None`

---

# csc.update.ExternalProperties (Node 상속)

외부 속성 노드 (e.g. 보간 중인가 여부 등).

## Methods

### `property_outputs(self) -> list[ExternalPropertyAttribute]`

---

# csc.update.ExternalProperty (Enum)

외부 속성 종류.

| Member | Value |
|--------|-------|
| `Fixation` | 0 |
| `IsForwardKinematics` | 1 |
| `KinematicsType` | 2 |
| `InterpolationType` | 3 |
| `IsInterpolation` | 4 |
| `AfterPhysics` | 5 |
| `IsKey` | 6 |
| `IsStretching` | 7 |

---

# csc.update — Attributes 공통

## csc.update.NodeAttribute

노드 속성 베이스. 그래프 연결의 엔드포인트.

### Methods
- `connect(self, attribute: NodeAttribute) -> None`
- `disconnect(*args, **kwargs)` (overloaded)
- `connected_attributes(self) -> list[NodeAttribute]`
- `connected_leaves(self, get_only_first: bool = False) -> list[NodeAttribute]`
- `connected_leaves_in_undirected_graph(self) -> list[NodeAttribute]`
- `direction(self) -> csc.Direction`
- `id(self) -> AttributeId` (union)
- `is_active(self) -> bool`
- `name(self) -> str`
- `node(self) -> Node`

## csc.update.InterfaceAttribute (NodeAttribute 상속)

그룹 인터페이스 속성 — 페어링 구조 (입출력 양쪽에 존재).

### Methods
- `group_attribute_id(self) -> GroupAttributeId`
- `other_side(self) -> InterfaceAttribute` — 페어링된 반대편 속성
- `set_name(self, name: str) -> None`

## csc.update.RegularDataAttribute (NodeAttribute 상속)

RegularData의 입출력 속성. 데이터 함수와 연결 가능.

## 기타 Attribute 클래스 (동일 인터페이스)

- `RegularFunctionAttribute` — RegularFunction 입출력
- `SettingDataAttribute` — SettingData 출력
- `SettingFunctionAttribute` — SettingFunction 입출력
- `ConstantDataAttribute` — ConstantDatas 출력
- `ConstantSettingAttribute` — ConstantSettings 출력
- `ExternalPropertyAttribute` — ExternalProperties 출력
- `ActualityAttribute` — 노드 활성화 상태 출력
- `ActivityAttribute` — 함수 활성화 상태 출력
- `InterfaceAttributeSide` — 인터페이스 속성의 방향 구분

## ID 타입

각 노드/속성은 고유 ID 타입을 가진다:
- `GroupId` / `InterfaceId` / `GroupAttributeId`
- `RegularDataAttributeId` / `RegularFunctionAttributeId`
- `ActualityAttributeId` / `SettingFunctionAttributeId`
- `ExternalPropertiesId` / `ExternalPropertyAttributeId`
- `ConstantDatasId` / `ConstantDataAttributeId`
- `ConstantSettingsId` / `ConstantSettingAttributeId`

---

# csc.update.Connection

노드 속성 간 연결.

## Methods

### `__init__(self, source: AttributeId, destination: AttributeId) -> None`
source → destination AttributeId 쌍으로 커넥션 생성.
허용 ID: `RegularFunctionAttributeId | HyperedgeId | RegularDataAttributeId | ActualityAttributeId | SettingFunctionAttributeId | SettingId | GroupAttributeId | ExternalPropertyAttributeId | ConstantDataAttributeId | ConstantSettingAttributeId`

## Properties
- `source` — 출발 AttributeId
- `destination` — 도착 AttributeId

---

# csc.update.HierarchyUpdate

커넥션 조작 전용 오퍼레이션 클래스.

## Methods

### `add_connection(self, connection: Connection) -> None`
### `remove_connection(self, connection: Connection) -> None`
