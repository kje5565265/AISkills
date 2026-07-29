---
title: csc.layers 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — layers 모듈 (레이어/폴더 계층 및 키/보간 관리)
---

# csc.layers — 레이어 시스템

레이어는 씬 오브젝트의 보간 속성(키프레임, 섹션, 고정 보간)을 담는 기본 단위. 폴더 계층으로 정리되며 각 오브젝트는 자기 레이어에 배치됨.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# csc.layers.Viewer

씬 오브젝트의 보간 속성을 폴더로 나눈 레이어 계층 구조를 조회하는 클래스.

## Methods

### `__init__(*args, **kwargs)`
Viewer 생성자.

### `actual_key_pos(self, pos: int) -> int`
주어진 위치의 실제 키 위치 반환.

### `all_child_ids(self, id: csc.Guid) -> list[csc.Guid]`
주어진 아이템의 모든 하위 아이템 ID 반환.

### `all_included_layer_ids(self, items: list[csc.Guid], ignore_locked: bool = False) -> list[csc.Guid]`
아이템 목록에서 포함된 모든 레이어 ID 반환. 잠긴 레이어 무시 옵션.

### `all_layer_ids(self) -> list[csc.Guid]`
계층 내 모든 레이어 ID 반환.

### `all_parent_ids(self, id: csc.Guid) -> list[csc.Guid]`
아이템의 모든 상위 폴더 ID 반환.

### `default_layer_id(self) -> csc.Guid`
기본 레이어 ID 반환.

### `find_folder(self, id: csc.Guid) -> Folder`
ID로 폴더 검색.

### `find_layer(self, id: csc.Guid) -> Layer`
ID로 레이어 검색.

### `folder(self, id: csc.Guid) -> Folder`
ID로 폴더 조회.

### `folders_map(self) -> dict[csc.Guid, csc.layers.Folder]`
폴더 ID → Folder 딕셔너리 반환.

### `for_all_ordered_items(self, arg0: Callable[[csc.Guid], bool]) -> None`
정렬된 모든 아이템을 순회하며 콜백 호출.

### `frames_count(self) -> int` / `frames_count(self, id_arr: list[csc.Guid]) -> int`
전체 또는 지정 레이어의 프레임 수 반환 (overloaded).

### `has_item(self, id: csc.Guid) -> bool`
ID로 아이템 존재 여부 확인.

### `header(self, id: csc.Guid) -> Header`
아이템 ID의 헤더 반환.

### `is_deep_child(self, item_id: csc.Guid, folder_id: csc.Guid) -> bool`
아이템이 폴더의 deep child인지 확인.

### `item(self, id: csc.Guid) -> csc.layers.ItemVariant`
ID로 아이템 variant 반환.

### `last_key_pos(self) -> int` / `last_key_pos(self, id_arr: list[csc.Guid]) -> int`
전체/지정 레이어의 마지막 키 위치 반환 (overloaded).

### `layer(self, id: csc.Guid) -> Layer`
ID로 레이어 반환.

### `layer_id_by_obj_id(self, id: csc.model.ObjectId) -> csc.Guid`
ObjectId에 대응되는 레이어 ID 반환. **(extend_cycle_3x에서 사용하는 핵심 메서드)**

### `layer_id_by_obj_id_or_null(self, id: csc.model.ObjectId) -> csc.Guid`
ObjectId의 레이어 ID, 없으면 null 반환.

### `layer_ids_by_obj_ids(self, ids: list[csc.model.ObjectId]) -> set[csc.Guid]`
여러 ObjectId에 대응되는 레이어 ID 집합 반환.

### `layers_indices(self, id_arr, ignore_locked: bool = False) -> IndicesContainer`
지정 레이어의 인덱스 컨테이너 반환.

### `layers_map(self) -> dict[csc.Guid, csc.layers.Layer]`
레이어 ID → Layer 딕셔너리 반환.

### `merged_layer(self, scene, ids: list[csc.Guid], normalize: bool = True) -> csc.layers.Layer`
여러 레이어를 병합한 단일 레이어 반환.

### `obj_ids_by_layer_ids(self, id_arr: list[csc.Guid]) -> list[csc.model.ObjectId]`
레이어 ID 목록에 대응되는 ObjectId 목록 반환.

### `pos_in_parent(self, id: csc.Guid) -> int`
아이템의 부모 내 위치 반환.

### `root_id(self) -> csc.Guid`
루트 폴더 ID 반환.

### `significant_frames(self) -> FramesIndices` / `significant_frames(self, id_arr: set[csc.Guid]) -> FramesIndices`
전체/지정 레이어의 주요 프레임 반환.

### `top_layer_id(self, id: csc.Guid) -> csc.Guid` / `top_layer_id(self, id_arr: list[csc.Guid]) -> csc.Guid`
아이템/아이템 목록의 최상위 레이어 ID 반환.

### `unlocked_layer_ids(self, id_arr: list[csc.Guid]) -> list[csc.Guid]`
잠기지 않은 레이어 ID만 필터링하여 반환.

---

# csc.layers.Editor

폴더 계층으로 나뉜 레이어 구조를 편집하는 클래스.

## Methods

### `__init__(*args, **kwargs)`
Editor 생성자.

### `clear() -> None`
모든 레이어와 폴더 삭제.

### `create_folder(name: str, parent: csc.Guid, with_default_layer: bool = True, pos: int | None = None) -> csc.Guid`
지정 위치에 새 폴더 생성 (기본 레이어 포함 옵션).

### `create_layer(name: str, parent: csc.Guid, pos: int | None = None) -> csc.Guid`
폴더 내 새 레이어 생성.

### `delete_folder(id: csc.Guid) -> None`
ID로 폴더 삭제.

### `delete_layer(id: csc.Guid) -> None`
ID로 레이어 삭제.

### `delete_empty_folders() -> None`
빈 폴더 전부 삭제.

### `delete_empty_layers() -> None`
빈 레이어 전부 삭제.

### `find_header(arg0: csc.Guid) -> object`
헤더 검색.

### `insert_layer(layer: csc.layers.Layer, pos: int | None) -> None`
기존 레이어를 지정 위치에 삽입.

### `move_item(item_id: csc.Guid, folder_id: csc.Guid, pos: int | None = None) -> None`
레이어/폴더를 다른 부모로 이동.

### `set_name(name: str, id: csc.Guid) -> None`
레이어/폴더 이름 변경.

### `set_visible_for_layer(is_v: bool, id: csc.Guid) -> None`
레이어 전체 가시성 제어.

### `set_visible_for_item(is_v: bool, id: csc.Guid) -> None`
특정 아이템 가시성 제어.

### `set_locked_for_layer(is_l: bool, id: csc.Guid) -> None`
레이어 전체 잠금.

### `set_locked_for_item(is_l: bool, id: csc.Guid) -> None`
특정 아이템 잠금.

### `set_section(section: Section, pos: int, id: csc.Guid) -> None`
지정 위치에 섹션 할당.

### `unset_section(pos: int, id: csc.Guid) -> None`
섹션 제거.

### `set_sections(sections: dict[int, Section], id: csc.Guid) -> None`
레이어에 다중 섹션 할당.

### `change_section(arg0: int, arg1: csc.Guid, arg2: Callable) -> None`
콜백으로 섹션 수정.

### `set_fixed_interpolation_if_need(id: csc.Guid, start: int, end: int) -> bool`
필요 시 프레임 구간에 고정 보간 적용 (overloaded).

### `set_fixed_interpolation_if_need(id: csc.Guid, frame: int) -> bool`
필요 시 단일 프레임에 고정 보간 적용 (overloaded).

### `set_fixed_interpolation_or_key_if_need(id: csc.Guid, frame: int, set_key: bool) -> bool`
조건에 따라 고정 보간 또는 키 생성. **(extend_cycle_3x의 키 생성 핵심 메서드. `set_key=True`면 키 강제)**

### `set_default() -> None`
Editor 기본 상태로 리셋.

### `normalize_sections(scene: domain::scene::Scene) -> None`
씬 내 레이어 섹션 정규화.

---

# csc.layers.Layers

씬 레이어 계층의 루트 기술자. 각 씬 오브젝트는 임의 레이어에 배치 가능.

## Methods

### `__init__(*args, **kwargs)`
Layers 생성자.

### `folders(self) -> dict[FolderId, Folder]`
폴더 ID → Folder 딕셔너리 반환.

### `layers(self) -> LayersContainer`
LayersContainer 반환.

### `userLabels(self) -> UserLabels`
사용자 정의 레이블 반환.

## Attributes

### `root_id: csc.Guid`
루트 폴더 GUID.

---

# csc.layers.Layer

보간 속성을 설정하는 interval/section의 기본 요소.

## Properties

- **header** → Header — 레이어 헤더
- **is_locked** → bool — 잠금 상태
- **is_visible** → bool — 가시성 상태
- **obj_ids** → csc.model.ObjectId{} — 연결된 ObjectId 집합
- **sections** → std::map<Pos, Section> — 모든 섹션

## Methods

### `actual_key(pos: int) -> Key`
해당 위치의 실제 키 반환.

### `actual_key_pos(pos: int) -> int`
해당 위치의 실제 키 프레임 위치 반환.

### `actual_section(pos: int) -> Section`
해당 위치의 실제 섹션 반환.

### `actual_section_pos(pos: int) -> int`
해당 위치의 실제 섹션 위치 반환.

### `find_section(pos: int) -> Section`
위치로 섹션 검색.

### `interval(pos: int) -> Interval`
위치의 구간 반환.

### `is_key(pos: int) -> bool`
해당 위치가 키프레임인지 확인.

### `is_key_or_fixed(pos: int) -> bool`
키프레임 또는 고정 프레임 여부.

### `key(pos: int) -> Key`
위치의 Key 반환.

### `key_frame_indices() -> FramesIndices`
모든 키프레임 인덱스 반환.

### `last_key_pos() -> int`
마지막 키프레임 위치 반환.

### `section(pos: int) -> Section`
위치의 섹션 반환.

---

# csc.layers.Header

폴더 헤더 속성을 담는 클래스.

## Properties

### `id: csc.Guid`
고유 식별자 (get/set).

### `name: string`
헤더/폴더 이름 (get/set).

### `parent: csc.Guid`
부모 폴더/컨테이너 식별자 (get/set).

## Methods

### `__init__(*args, **kwargs)`
Header 생성자.

---

## 실전 노트 (Proto_NAVI 검증)

- **매뉴얼(`08-python-scripting.md`)의 이전 메서드 이름은 outdated**:
  - `layer_id_by_object_id` → 실제 `layer_id_by_obj_id` (obj 약어)
  - `set_fixed_interpolation_or_key_if_needed` → 실제 `_if_need` (단수)
- 공식 API 스냅샷 기준 정답: `layer_id_by_obj_id`, `set_fixed_interpolation_or_key_if_need`
- 2024.12+ 기준 확인 완료 (2026-04-21)
