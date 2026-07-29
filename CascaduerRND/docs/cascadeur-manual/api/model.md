---
title: csc.model 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — model 모듈 (Data/Behaviour/Object 모델 편집 및 조회)
---

# csc.model — 씬 모델 시스템

씬의 오브젝트/데이터/비헤이비어/설정을 다루는 핵심 모듈.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# csc.model.ModelViewer

씬 모델 조회의 기본 메서드 제공.

## Methods

### `__init__(*args, **kwargs)`
ModelViewer 생성자.

### `behaviour_viewer(self) -> BehaviourViewer`
비헤이비어 조회용 viewer 반환.

### `data_viewer(self) -> DataViewer`
데이터 조회용 viewer 반환.

### `get_object_name(self, id: csc.model.ObjectId) -> str`
ObjectId의 이름 반환.

### `get_object_type_name(self, id: csc.model.ObjectId) -> str`
ObjectId의 타입명 반환 (Joint/Point/Mesh Object/Edge 등).

### `get_objects() -> list[csc.model.ObjectId]` (overloaded)
1. `get_objects(self) -> list[csc.model.ObjectId]` — 모든 오브젝트
2. `get_objects(self, name: str) -> list[csc.model.ObjectId]` — 이름 매칭 오브젝트

---

# csc.model.ModelEditor

씬 모델 편집의 기본 메서드 제공.

## Methods

### `add_object() -> ObjectId` (overloaded)
- `add_object(self) -> ObjectId`
- `add_object(self, id: ObjectId) -> ObjectId`

### `behaviour_editor(self) -> BehaviourEditor`
비헤이비어 편집기 반환.

### `data_editor(self) -> DataEditor`
데이터 편집기 반환.

### `delete_objects(self, ids: set[ObjectId], close_connections: bool = True) -> None`
지정 오브젝트 삭제 (연결 자동 종료 옵션).

### `fit_animation_size_by_layers(self) -> None`
레이어 컨텐츠 크기에 맞춰 애니메이션 길이 조정. **(extend_cycle_3x에서 길이 확장용으로 사용)**

### `get_viewer(self) -> ModelViewer`
연결된 ModelViewer 반환.

### `init_default_constants(self) -> None`
기본 상수값 초기화.

### `layers(self) -> csc.layers.Layers`
타임라인 레이어 컬렉션 반환.

### `layers_editor(self) -> csc.layers.Editor`
애니메이션 레이어 편집기 반환.

### `layers_selector(self) -> csc.layers.Selector`
레이어 선택기 반환.

### `move_obj_ids_in_layers(self, objIds: list[ObjectId] = [], layer_id: Guid) -> None`
오브젝트를 레이어 구조 내에서 이동.

### `move_objects_to_layer(self, ids: list[ObjectId], target_layer_id: Guid) -> None`
오브젝트를 지정 레이어로 이전.

### `set_fixed_interpolation_if_need(self, actuals: set[DataId], frame: int, ignore_locked: bool = False) -> None`
지정 프레임에 고정 보간 모드 적용.

### `set_object_name(self, id: ObjectId, name: str) -> None`
오브젝트 표시명 변경.

### `set_object_type_name(self, id: ObjectId, name: str) -> None`
오브젝트 타입명 설정.

---

# csc.model.DataViewer

씬 데이터와 속성을 읽기 전용으로 조회.

## Methods

### `cluster_viewer(self) -> ClusterViewer`
클러스터 viewer 반환.

### `get_all_data_id(self, object_id: ObjectId) -> List[DataId]`
오브젝트에 연결된 모든 DataId 반환.

### `get_all_settings_id(self, object_id: ObjectId) -> List[SettingId]`
오브젝트에 연결된 모든 SettingId 반환.

### `get_animation_size(self) -> int`
현재 애니메이션의 총 프레임 수 반환.

### `get_data(self, id: DataId) -> Data`
DataId로 Data 객체 조회.

### `get_data_id(self, id: ObjectId, name: str) -> DataId`
ObjectId + 이름으로 DataId 조회.

### `get_data_name(self, arg0: DataId) -> str`
DataId의 이름 반환.

### `get_data_value(self, id: DataId) -> Value`
현재 데이터 값 반환 (overloaded — frame 파라미터로 프레임별 값 조회). **(extend_cycle_3x의 값 읽기)**

### `get_description_by_name(self, arg0: str) -> str`
이름 기반 설명 텍스트 조회.

### `get_description_names(self) -> List[str]`
사용 가능한 설명 식별자 목록.

### `get_description_value(self, id: DataId | SettingId) -> str`
데이터/설정의 설명 텍스트.

### `get_setting(self, id: SettingId) -> Setting`
SettingId로 Setting 객체 조회.

### `get_setting_id(self, id: ObjectId, name: str) -> SettingId`
ObjectId + 이름으로 SettingId 조회.

### `get_setting_name(self, arg0: SettingId) -> str`
SettingId 이름 반환.

### `get_setting_value(self, id: SettingId) -> Value`
설정 값 반환 (overloaded — pos 파라미터).

### `has_data(self, arg0: DataId) -> bool`
DataId 존재 여부.

### `has_setting(self, arg0: SettingId) -> bool`
SettingId 존재 여부.

### `union_get_data_value(self, data_id: DataId, frame: int = 0) -> Value`
통합 타입으로 프레임 값 조회.

---

# csc.model.DataEditor

씬 데이터와 속성 편집.

## Methods

### `__init__(*args, **kwargs) -> None`

### `add_data(*args, **kwargs) -> Data` (overloaded)
1. `add_data(object_id: ObjectId, name: str, mode: DataMode, value: Data.Value) -> Data`
2. `add_data(object_id: ObjectId, name: str, mode: DataMode, value: Data.Value, id: DataId) -> Data`

### `add_constant_data(*args, **kwargs) -> Data` (overloaded)
1. `add_constant_data(name: str, value: Data.Value) -> Data`
2. `add_constant_data(name: str, value: Data.Value, id: DataId) -> Data`

### `add_setting(*args, **kwargs) -> Setting` (overloaded)
1. `add_setting(object_id: ObjectId, name: str, value: Setting.Value, mode: SettingMode = SettingMode.Static) -> Setting`
2. `add_setting(object_id: ObjectId, name: str, value: Setting.Value, mode: SettingMode, id: SettingId) -> Setting`

### `add_constant_setting(*args, **kwargs) -> Setting` (overloaded)
1. `add_constant_setting(name: str, value: Setting.Value) -> Setting`
2. `add_constant_setting(name: str, value: Setting.Value, id: SettingId) -> Setting`

### `set_data_value(*args, **kwargs) -> None` (overloaded) **(extend_cycle_3x의 값 쓰기 핵심)**
1. `set_data_value(id: DataId, value: Data.Value) -> None`
2. `set_data_value(id: DataId, frames: set[int], value: Data.Value) -> None`
3. `set_data_value(id: DataId, frame: int, value: Data.Value) -> None`

**주의**: `set_data_value`는 애니메이션 길이 밖 프레임을 거부한다 (`RuntimeError: cannot set value on frame N, last frame in animation is M`). 길이 밖 프레임에 값을 쓰려면 먼저 키 생성 → `fit_animation_size_by_layers()`로 길이 확장 → 값 쓰기 순서.

### `set_setting_value(*args, **kwargs) -> None` (overloaded)
1. `set_setting_value(id: SettingId, value: Setting.Value) -> None`
2. `set_setting_value(id: SettingId, frame: int, value: Setting.Value) -> None`

### `set_data_name(id: DataId, name: str) -> None`

### `set_setting_name(id: SettingId, name: str) -> None`

### `delete_data(id: DataId, clear_behaviour_fields: bool = True) -> None`

### `delete_setting(id: SettingId, clear_behaviour_fields: bool = True) -> None`

### `copy_data(from_to: list[tuple[DataId, DataId]]) -> None`
DataId 쌍 간 값 복사.

### `add_description(name: str, description: str) -> None`
### `change_description(name: str, description: str) -> None`
### `remove_description(name: str) -> None`
### `set_description_value(*args, **kwargs) -> None`
### `reset_description_value(*args, **kwargs) -> None`

### `cluster_editor() -> ClusterEditor`
클러스터 편집기 반환.

---

# csc.model.BehaviourViewer

씬 비헤이비어 및 속성 조회.

## Methods

### `behaviour_id(object_id, behaviour_name) -> BehaviourId`
오브젝트 + 비헤이비어 이름으로 ID 조회.

### `get_behaviour_asset(behaviour_id, name) -> Asset`

### `get_behaviour_asset_range(behaviour_id, name) -> list[Asset]`

### `get_behaviour_by_name(object_id, behaviour_name) -> BehaviourId`
**(extend_cycle_3x에서 Transform 비헤이비어 조회에 사용)**

### `get_behaviour_data(behaviour_id, name) -> DataId`
비헤이비어의 데이터 속성 반환. **(local_position/rotation/scale DataId 조회)**

### `get_behaviour_data_range(behaviour_id, name) -> list[DataId]`

### `get_behaviour_data_subtype(behaviour_name, property_name) -> str`

### `get_behaviour_default_data_value(behaviour_name, property_name) -> Optional[Union[bool, int, float, ndarray, Rotation, Quaternion, str]]`

### `get_behaviour_default_setting_value(behaviour_name, property_name) -> Optional[Union[bool, int]]`

### `get_behaviour_name(behaviour_id) -> str`

### `get_behaviour_object(behaviour_id, name) -> ObjectId`

### `get_behaviour_objects_range(behaviour_id, name) -> list[ObjectId]`

### `get_behaviour_owner(behaviour_id) -> ObjectId`

### `get_behaviour_property_names(behaviour_id) -> list[str]`
비헤이비어의 모든 속성 이름 목록.

### `get_behaviour_reference(behaviour_id, name) -> BehaviourId`

### `get_behaviour_reference_range(behaviour_id, name) -> list[BehaviourId]`

### `get_behaviour_reference_subtype(behaviour_name, property_name) -> str`

### `get_behaviour_setting(behaviour_id, name) -> SettingId`

### `get_behaviour_setting_subtype(behaviour_name, property_name) -> str`

### `get_behaviour_settings_range(behaviour_id, name) -> list[SettingId]`

### `get_behaviour_string(behaviour_id, name) -> str`

### `get_behaviours(type_name) -> list[BehaviourId]` (overloaded)
- 타입명으로 모든 비헤이비어
- 오브젝트에 붙은 모든 비헤이비어

### `get_behaviours_by_name(object_id, behaviour_name) -> list[BehaviourId]`

### `get_children(object_id) -> list[BehaviourId]`

### `get_property_type(behaviour_id, name) -> PropertyType`

### `is_hidden(behaviour_id) -> bool`

### `is_valid_behaviour_type(behaviour_name) -> bool`

---

# csc.model.BehaviourEditor

씬 비헤이비어 편집.

## Methods

### `add_behaviour(object_id, behaviour_type, [behaviour_id]) -> BehaviourId`

### `add_behaviour_asset_to_range(behaviour_id, name, asset_id) -> bool`
### `add_behaviour_data_to_range(behaviour_id, name, data_id) -> bool`
### `add_behaviour_model_object_to_range(behaviour_id, name, mo_id) -> bool`
### `add_behaviour_reference_to_range(behaviour_id, name, beh_id) -> bool`
### `add_behaviour_setting_to_range(behaviour_id, name, setting_id) -> bool`

### `delete_behaviour(behaviour_id) -> None`
### `delete_behaviours(objects_id) -> None`

### `erase_behaviour_data_from_range(behaviour_id, name, data_id) -> bool`
### `erase_behaviour_model_object_from_range(behaviour_id, name, mo_id) -> bool`
### `erase_behaviour_reference_from_range(behaviour_id, name, beh_id) -> bool`
### `erase_behaviour_setting_from_range(behaviour_id, name, setting_id) -> bool`

### `get_viewer() -> BehaviourViewer`

### `hide_behaviour(behaviour_id, [hidden=True]) -> bool`

### `set_behaviour_asset(behaviour_id, name, asset_id) -> bool`
### `set_behaviour_data(behaviour_id, name, data_id) -> bool`
### `set_behaviour_data_to_range(behaviour_id, name, inserted_ids) -> bool`
### `set_behaviour_field_value(behaviour_id, name, name_value) -> bool`
### `set_behaviour_model_object(behaviour_id, name, mo_id) -> bool`
### `set_behaviour_model_objects_to_range(behaviour_id, name, inserted_ids) -> bool`
### `set_behaviour_reference(behaviour_id, name, beh_id) -> bool`
### `set_behaviour_references_to_range(behaviour_id, name, inserted_ids) -> bool`
### `set_behaviour_setting(behaviour_id, name, setting_id) -> bool`
### `set_behaviour_settings_to_range(behaviour_id, name, inserted_ids) -> bool`
### `set_behaviour_string(behaviour_id, name, str) -> bool`

---

# csc.model.ObjectId / csc.model.DataId / csc.model.BehaviourId / csc.model.SettingId

네 클래스 모두 동일한 인터페이스를 가진 **식별자 클래스**. 아래 예시는 DataId 기준.

## Methods

### `__init__(*args, **kwargs)` (overloaded)
1. `__init__(self, arg0: str) -> None` — 문자열로 초기화
2. `__init__(self) -> None` — null 초기화

### `__eq__(self, arg0) -> bool`
### `__ne__(self, arg0) -> bool`
### `__hash__(self) -> int`
### `__cmp__(self, arg0) -> int`
### `__str__(self) -> str`
### `to_string(self) -> str`

### `is_null(self) -> bool`
null 여부 확인.

### `null() -> (ClassName)`
static — null 인스턴스 반환.
