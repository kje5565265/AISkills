---
title: Cascadeur Python API 로컬 스냅샷 인덱스
author: 이명운
version: 1.0
date: 2026-04-21
source: https://cascadeur.com/python-api/
description: Proto_NAVI 가드 로코모션 파이프라인에서 참조하는 Cascadeur 공식 Python API 문서 로컬 복제본. 모듈별 파일 분할 + 진입점 매핑.
---

# Cascadeur Python API — 로컬 메뉴얼

본 폴더는 https://cascadeur.com/python-api/ 공식 문서의 로컬 스냅샷이다.
공식 문서가 오프라인이거나, API 메서드 시그니처를 빠르게 크로스체크해야 할 때 사용한다.

- **스냅샷 일자**: 2026-04-21
- **Cascadeur 버전**: 2024.12+ 기준 (일부 API는 `08-python-scripting.md`의 옛 문서와 이름이 다름 — 본 스냅샷이 최신)
- **원본**: https://cascadeur.com/python-api/

---

## 모듈 파일

| 모듈 | 파일 | 주요 내용 |
|------|------|---------|
| `csc.app` | [app.md](./app.md) | Application, SceneManager — 전역 진입점 |
| `csc.domain` | [domain.md](./domain.md) | Scene, SceneUpdater, Session — modify_update/run_update |
| `csc.model` | [model.md](./model.md) | ModelViewer/Editor, DataViewer/Editor, BehaviourViewer/Editor, ID 클래스 |
| `csc.layers` | [layers.md](./layers.md) | Viewer, Editor, Layers, Layer, Header — 레이어/키 관리 |
| `csc.update` | [update.md](./update.md) | Update, Node, Group, RegularData/Function, Attribute, Connection |
| `csc.math` | [math.md](./math.md) | Quaternion, Rotation, Transform, 수학 유틸 |
| `csc.fbx` | [fbx.md](./fbx.md) | FbxLoader, FbxSettings, FbxSceneLoader — 외부 툴 교환 |
| `csc.tools` | [tools.md](./tools.md) | Rigging, Mirror, Selection, Physics, Posing, Render, Attractor |

---

## 빠른 진입점 매핑 (extend_cycle_3x 기준)

| 목적 | API 경로 | 파일 |
|------|---------|------|
| 씬 획득 | `csc.app.get_application().get_scene_manager().current_scene()` | app.md |
| 수정 래퍼 | `scene.modify_update(name, func)` | domain.md |
| 값 반영 | `scene_updater.run_update(data_ids, frame)` / `run_update(data_ids, FramesIndices)` | domain.md |
| 오브젝트 순회 | `scene.model_viewer().get_objects()` | model.md |
| 비헤이비어 조회 | `behaviour_viewer.get_behaviour_by_name(obj, "Transform")` | model.md |
| 데이터 조회 | `behaviour_viewer.get_behaviour_data(transform, "local_position")` | model.md |
| 값 읽기 | `data_viewer.get_data_value(data_id, frame)` | model.md |
| 값 쓰기 | `data_editor.set_data_value(data_id, frame, value)` ⚠ 애니 길이 밖 거부 | model.md |
| 길이 확장 | `model_editor.fit_animation_size_by_layers()` | model.md |
| 레이어 ID | `layers_viewer.layer_id_by_obj_id(obj_id)` | layers.md |
| 키 생성 | `layers_editor.set_fixed_interpolation_or_key_if_need(layer_id, frame, True)` | layers.md |
| FBX export | `FbxLoader.export_joints(file_name)` (UE5 AnimSequence 호환) | fbx.md |
| 미러 (L/R) | `MirrorTool.core().mirror_interval(object_ids)` | tools.md |

---

## 용어 주의 (스냅샷 검증)

- **`layer_id_by_obj_id`** (정식) — `layer_id_by_object_id`는 문서 축약 표기
- **`set_fixed_interpolation_or_key_if_need`** (단수 `need`) — 08 로컬 문서의 `_if_needed`는 outdated
- **`set_data_value` 제약** — 애니메이션 길이 밖 프레임에 값 쓰기 불가 → 키 먼저 찍고 `fit_animation_size_by_layers()` 호출 후 값 쓰기 (3-phase 패턴)

---

## 추가 필요 시

본 스냅샷은 Proto_NAVI 가드 로코모션 파이프라인에서 직접 쓰이는 모듈 중심으로 수집됨. 아래 모듈은 **비수집**:

- `csc.view` (Scene, SceneView) — FBX/에디터 UI 시 간접 사용만
- `csc.parts` (SceneClipboard) — 씬 클립보드
- `csc.animation` — 애니메이션 편집 고수준 API
- `csc.render` — 고수준 렌더링

필요 시 해당 클래스 페이지를 원본에서 조회: `https://cascadeur.com/python-api/_generate/csc.{module}.{Class}.html`
