---
title: csc.domain 모듈 API 레퍼런스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Cascadeur 공식 Python API 문서 로컬 스냅샷 — domain 모듈 (Scene, SceneUpdater, Session)
---

# csc.domain — 씬/세션 도메인

Scene은 모든 편집의 루트. modify/modify_update 패턴으로 변경 작업을 실행.

- 스냅샷 일자: 2026-04-21
- 원본: https://cascadeur.com/python-api/

---

# csc.domain.Scene

씬을 수정/관찰하는 루트 클래스.

## Description

Scene은 데이터/설정 접근과 편집 기능을 editor/viewer를 통해 제공. 두 가지 수정 패턴:
- `modify()` — 직접 수정
- `modify_update()` — update 기반 수정 (Undo 최적화)

## Methods

### `__init__(self) -> None`

### `assets_manager(self) -> AssetsManager`
씬 assets manager 반환.

### `behaviour_viewer(self) -> csc.model.BehaviourViewer`
비헤이비어 viewer 반환.

### `data_viewer(self) -> csc.model.DataViewer`
데이터 viewer 반환.

### `error(self, message: str) -> None`
에러 메시지를 이벤트 로그에 기록.

### `get_current_frame(self, clamp_animation: bool = True) -> int`
현재 애니메이션 프레임 번호.

### `get_event_log_or_null(self) -> object`
이벤트 로그 핸들러 반환 또는 None.

### `get_layers_selector(self) -> csc.layers.Selector`

### `info(self, message: str) -> None`
info 메시지 로그.

### `layers_viewer(self) -> csc.layers.Viewer`
**(extend_cycle_3x의 layer_id 조회 진입점)**

### `model_viewer(self) -> csc.model.ModelViewer`
**(씬 오브젝트 순회 진입점)**

### `modify(self, name: str, func: Callable) -> bool`
씬 수정. callable은 `(modelEditor, updateEditor, scene)`을 받는다.

### `modify_update(self, name: str, func: Callable) -> bool`
씬 수정 (update 기반). callable은 `(modelEditor, updateEditor, sceneUpdater)`를 받는다.
**(extend_cycle_3x의 모든 쓰기 작업 래퍼)**

### `modify_update_with_session(self, name: str, func: Callable) -> bool`
세션 컨텍스트 + scene updater.

### `modify_with_session(self, name: str, func: Callable) -> bool`
세션 컨텍스트 포함 수정.

### `selector(self) -> Selector`

### `set_current_frame(self, frame: int) -> None`

### `set_event_log(self, message_handler: csc.domain.IMessageHandler) -> None`

### `success(self, message: str) -> None`
success 메시지 로그.

### `warning(self, message: str) -> None`
warning 메시지 로그.

---

# csc.domain.SceneUpdater

씬 수정 후 업데이트 생성/실행 제어.

## Methods

### `__init__(*args, **kwargs)`

### `generate_update(self) -> None`
씬 수정 시 업데이트 재생성.

### `get_interpolator(self) -> csc.domain.LocalInterpolator`
로컬 interpolator 반환.

### `run_update(*args, **kwargs) -> None` (overloaded) **(extend_cycle_3x의 값 반영)**
1. `run_update(self, local_ids: set[csc.model.DataId], frame: int) -> None` — 단일 프레임
2. `run_update(self, local_ids: set[csc.model.DataId], frames: csc.layers.index.FramesIndices) -> None` — 다중 프레임

### `scene(self) -> object`
연결된 scene 객체.

---

# csc.domain.Session

현재 상태 및 selector 관리.

## Methods

### `__init__(*args, **kwargs) -> None`

### `set_current_frame(self, frame: int) -> None`

### `take_selector(self) -> object`

### `take_layers_selector(self) -> object`
