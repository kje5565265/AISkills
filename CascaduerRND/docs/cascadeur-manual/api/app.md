---
title: csc.app 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — app 모듈 (Application, SceneManager)
---

# csc.app — 애플리케이션 관리

Cascadeur 애플리케이션 전역 접근점. Manager들을 통해 씬/액션/도구/설정 접근.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# csc.app.Application

다양한 manager와 씬 오퍼레이션의 중앙 접근점.

## Methods

### `__init__(*args, **kwargs)`

### `current_scene(self) -> csc.view.Scene`
현재 활성 씬 반환.

### `get_action_manager(self) -> csc.app.ActionManager`

### `get_data_source_manager(self) -> csc.app.DataSourceManager`

### `get_file_dialog_manager(self) -> object`

### `get_scene_clipboard(self) -> csc.parts.SceneClipboard`

### `get_scene_manager(self) -> csc.app.SceneManager`
**(씬 탭 관리 + FbxLoader 획득 경로)**

### `get_setting_manager(self) -> csc.app.SettingsManager`

### `get_status_manager(self) -> csc.app.StatusManager`

### `get_tools_manager(self) -> csc.app.ToolsManager`
**(FbxSceneLoader 등 tool 획득 경로)**

## 사용 예

```python
import csc
app = csc.app.get_application()
scene_manager = app.get_scene_manager()
tools_manager = app.get_tools_manager()
fbx_tool = tools_manager.get_tool("FbxSceneLoader")
fbx_loader = fbx_tool.get_fbx_loader(scene_manager.current_scene())
```

---

# csc.app.SceneManager

씬 탭 관리.

## Methods

### `__init__(*args, **kwargs)`

### `create_application_scene(self) -> csc.view.Scene`
새 씬 탭 생성.

### `current_scene(self) -> csc.view.Scene`
현재 활성 씬 탭 반환.

### `remove_application_scene(self, arg0: csc.view.Scene) -> None`
지정 씬 탭 닫기.

### `scenes(self) -> List[csc.view.Scene]`
모든 씬 탭 목록.

### `set_current_scene(self, arg0: csc.view.Scene) -> None`
활성 씬 탭 지정.
