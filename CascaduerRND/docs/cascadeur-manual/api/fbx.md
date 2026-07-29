---
title: csc.fbx 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — fbx 모듈 (FbxLoader, FbxSettings, FbxSceneLoader)
---

# csc.fbx — FBX 임포트/익스포트

FBX 파일 처리. Cascadeur ↔ UE5/Maya/Blender 등 외부 툴 데이터 교환.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# csc.fbx.FbxLoader

FBX 임포트/익스포트 핵심 클래스.

## Methods

### `__init__(self, fps: float, handler: csc.domain.IMessageHandler, scene: csc.view.Scene) -> None`

### `add_model(self, file_name: csc.Path) -> None`
파일의 모델을 씬에 추가.

### `add_model_to_selected(self, file_name: csc.Path) -> None`
현재 선택 오브젝트에 파일 모델 병합.

### `export_all_objects(self, file_name: csc.Path) -> None`
씬 전체 오브젝트를 파일로 export.

### `export_model(self, file_name: csc.Path) -> None`
모델을 파일로 export.

### `export_joints(self, file_name: str) -> None`
모든 joint를 파일로 export. **(Proto_NAVI UE5 AnimSequence 호환 — R02 검증)**

### `export_joints_selected(self, file_name: str) -> None`
선택된 joint만 export.

### `export_joints_selected_frames(self, file_name: str) -> None`
선택 프레임 구간의 joint export.

### `export_joints_selected_objects(self, file_name: str) -> None`
선택 오브젝트의 joint export.

### `export_scene_selected(self, file_name: str) -> None`
### `export_scene_selected_frames(self, file_name: str) -> None`
### `export_scene_selected_objects(self, file_name: str) -> None`

### `get_takes(self, file_name: csc.Path) -> list[str]`
파일의 take 목록 조회.

### `import_model(self, file_name: csc.Path) -> None`

### `import_animation(self, file_name: csc.Path, num_take: int = -1) -> None`
애니메이션 import. `num_take`는 `get_takes()`의 인덱스.

### `import_animation_to_selected_frames(self, file_name: csc.Path, num_take: int = -1) -> None`
### `import_animation_to_selected_objects(self, file_name: csc.Path, num_take: int = -1) -> None`

### `import_scene(self, file_name: csc.Path, num_take: int = -1, is_set_offset: bool = True) -> None`

### `set_settings(self, settings: csc.fbx.FbxSettings) -> None`
import/export 옵션 설정.

---

# csc.fbx.FbxSettings

FBX 처리 옵션.

## Constructor

### `__init__(self) -> None`
기본값으로 초기화.

## Properties

### `mode: csc.fbx.FbxSettingsMode`
파일 포맷 (Ascii/Binary).

### `up_axis: csc.fbx.FbxSettingsAxis`
Up axis (X/Y/Z).

### `bake_animation: bool`
애니메이션 bake 여부.

### `apply_euler_filter: bool`
Euler 필터 적용 여부.

## 사용 예

```python
import csc
from csc import fbx

def run(scene):
    app = csc.app.get_application()
    settings = fbx.FbxSettings()
    settings.mode = fbx.FbxSettingsMode.Ascii
    settings.up_axis = fbx.FbxSettingsAxis.Y
    settings.apply_euler_filter = False

    scene_manager = app.get_scene_manager()
    tools_manager = app.get_tools_manager()
    fbx_tool = tools_manager.get_tool("FbxSceneLoader")
    fbx_loader = fbx_tool.get_fbx_loader(scene_manager.current_scene())
    fbx_loader.set_settings(settings)
    fbx_loader.export_all_objects("output.fbx")
```

---

# csc.fbx.FbxSceneLoader

씬 단위 FBX 임포트/익스포트.

## Methods

### `__init__(*args, **kwargs)`

### `export_fbx_scene(scene: csc.view.Scene, file_name: str) -> None`

### `get_fbx_loader(scene: csc.view.Scene) -> csc.fbx.FbxLoader`
해당 씬의 FbxLoader 인스턴스 획득.

### `import_fbx_animation(scene: csc.view.Scene, file_name: str) -> None`

### `import_fbx_scene(scene: csc.view.Scene, file_name: str) -> None`

## 사용 예

```python
import csc

def run(scene):
    app = csc.app.get_application()
    scene_manager = app.get_scene_manager()
    tools_manager = app.get_tools_manager()
    current_scene = scene_manager.current_scene()
    fbx_scene_loader_tool = tools_manager.get_tool("FbxSceneLoader")
    fbx_loader = fbx_scene_loader_tool.get_fbx_loader(current_scene)
```
