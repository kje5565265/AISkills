---
title: Cascadeur Python 스크립팅 — API, Modify Methods, Add-on
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, python, scripting, automation, api, addons]
ue5_relevance: medium
---

# 08. Python 스크립팅 — 자동화, Modify Methods, Add-on 개발

Cascadeur의 Python API로 임포트/익스포트, 리타기팅, 씬 셋업 등을 자동화. Proto_NAVI에서 외주 Mocap 일괄 처리, 무기 본 자동 추가, 스켈레톤 표준화 같은 반복 작업을 줄일 수 있는 영역.

## 1. 환경

### Python 콘솔
- **Window → Python Console** 메뉴
- 매우 기초적인 에디터 (코드 편집 기능 부족)
- 본격 개발은 **VS Code**나 **PyCharm** 권장

### Cascadeur Python 버전 확인
```python
import sys
sys.version  # 예: 3.11.x
```
- Cascadeur 2024.12 이후 Python 3.11
- 외부 모듈 설치 시 동일 버전을 타겟으로 해야 함

### 이벤트 로그
- `print(...)` 결과는 Event Log 창에 표시
- 큰 텍스트는 표시 버그가 있어 클릭해야 전체 보임
- 더 좋은 방법: `scene.success("...")`, `scene.warning("...")`, `scene.error("...")`, `scene.info("...")`
  - 색상 출력 + 뷰포트에도 표시됨

## 2. API 학습 자료

| 위치 | 용도 |
|------|------|
| `<install>/resources/scripts/python/samples/` | 기본 예제 (이동, 익스포트, 로그) |
| `<install>/resources/scripts/python/commands/` | UI Commands 메뉴의 실제 구현 |
| 자동생성 API 레퍼런스 | 함수 검색에 유용 (단, 일부 outdated) |
| **`help(...)` 함수** | 가장 신뢰할 수 있는 최신 정보 |

### help() 활용
```python
import csc
help(csc)               # 전체 모듈 구조
help(csc.app)           # 앱 레벨 매니저들
help(csc.app.SceneManager)
help(scene)             # 현재 씬 (자동 노출 변수)
```

### Type Hints 읽기
- `method(self: ClassName, param: int) -> List[Scene]:`
- `self`는 클래스 인스턴스, `->` 뒤가 반환 타입

## 3. 핵심 모듈 구조

### `csc.app` — 앱 레벨
- **SceneManager**: 씬 열기/닫기/전환
- **ToolsManager**: FBX Importer/Exporter, 리깅 툴 접근
- **ActionManager / DataSourceManager**

### `scene` (자동 노출) — 현재 씬 도메인
세 가지 핵심 viewer + 그에 대응하는 editor:

| Viewer (읽기) | Editor (쓰기) |
|--------------|-------------|
| `model_viewer` | `model_editor` |
| `behavior_viewer` | `behavior_editor` |
| `data_viewer` | `data_editor` |
| `layers_viewer` | `layers_editor` |

읽기 예시 — Cube의 Global Position 가져오기:
```python
model = scene.model_viewer
cube = model.get_objects("Cube")[0]
beh = scene.behaviour_viewer.get_behaviour_by_name(cube, "Transform")
data_id = scene.behaviour_viewer.get_data_id(beh, "globalPosition")
value = scene.data_viewer.get_data_value(data_id, 0)  # frame 0
print(str(value))
```

### Object/Behavior/Data IDs
- 모든 객체·동작·데이터는 ID로 참조됨
- 뷰포트에서 ID를 보려면: `View → Show All Components`, `Additional Info → Hidden Behaviors`
- **Node Editor** 측면 패널에서 정확한 behavior 이름 확인 가능

## 4. Modify Methods (씬 변경의 핵심)

### 4가지 메서드
| 메서드 | 접근 가능 객체 |
|--------|---------------|
| `modify` | model_editor, update_editor |
| `modify_update` | + `scene_updator` |
| `modify_with_session` | + `session` |
| `modify_update_with_session` | + 둘 다 |

### 호출 형식
```python
def my_func(model_editor, update_editor, scene_updator):
    # 변경 로직
    ...

scene.modify_update("My Action", my_func)
```

- **첫 인자**: 액션 이름 (Undo 히스토리에 표시됨)
- **둘째 인자**: 실행 함수
- 함수는 modify 메서드 종류에 따라 다른 객체를 인자로 받음

### 핵심 주의사항 — 성능과 Undo
- **각 modify 호출은 Undo 히스토리에 1개 항목을 추가**
- 116개 객체 이름 변경 예시:
  - **나쁨**: 116번 modify 호출 → 7~8초 + Ctrl+Z 116번
  - **좋음**: 1번 modify 호출 + 함수 안에서 116개 변경 → 1초 미만 + Ctrl+Z 1번
- **루프 안에서 modify 호출 금지**, 루프를 modify 함수 내부에 두기

## 5. 실전 예 — 큐브 애니메이션 만들기

```python
import csc
import numpy as np

def make_animation(model_editor, update_editor, scene_updator):
    # 1. 큐브 찾기
    model_v = scene.model_viewer
    cube = model_v.get_objects("Cube")[0]

    # 2. 트랜스폼 데이터 ID
    beh_v = scene.behaviour_viewer
    transform = beh_v.get_behaviour_by_name(cube, "Transform")
    pos_id = beh_v.get_data_id(transform, "globalPosition")

    # 3. 레이어 ID
    layer_v = scene.layers_viewer
    layer_id = layer_v.layer_id_by_object_id(cube)

    # 4. 데이터/레이어 에디터
    data_e = model_editor.get_data_editor()
    layers_e = model_editor.get_layers_editor()

    # 5. 사인파 좌표 생성
    coords = generate_sine_path(fps=30, duration=3.0, amp=100, freq=1.0)

    # 6. 각 프레임에 키 + 위치 설정
    for frame, coord in enumerate(coords):
        # 키프레임 설정
        layers_e.set_fixed_interpolation_or_key_if_needed(layer_id, frame, True)
        # 위치 설정
        data_e.set_data_value(pos_id, frame, np.array(coord))

    # 7. 애니메이션 길이 확장 (2024.12+ 필수)
    model_editor.fit_animation_size_by_layers()

    # 8. 업데이트
    scene_updator.run_update({pos_id}, 0, len(coords))

scene.modify_update("Make Sine Animation", make_animation)
```

### 핵심 포인트
- **위치 데이터 형식**: `np.array([x, y, z])` (3x1 행렬, 단위 cm)
- **set_data_value(data_id, frame, value)**: 프레임 단위로 값 설정
- **set_fixed_interpolation_or_key_if_needed(layer_id, frame, True)**: True면 키프레임 강제
- **fit_animation_size_by_layers()**: 키 설정 후 애니메이션 범위 자동 확장 (2024.12 이후 추가, **필수**)
- **scene_updator.run_update({data_ids}, start_frame, end_frame)**: 변경 사항 반영

### 데이터 타입
- `bool`, `int`, `float`, `str`
- numpy 배열: `np.array([...])` — 3x1, 4x1, 행렬
- `csc.Quaternion`, `csc.Rotation` — 회전 전용

## 6. Add-on 만들기

### 표준 Add-on 구조
파일: `<install>/resources/scripts/python/commands/my_command.py`
```python
def command_name():
    return "My Command"

def run(scene):
    scene.info("Hello from add-on")
```

### UI 노출
- 파일이 있으면 Cascadeur 재시작 후 **Commands 메뉴**에 자동 등록
- 서브메뉴는 **점 표기법**으로:
  ```python
  def command_name():
      return "My Submenu.My Command"
  ```

### CLI에서 실행
```bash
"<install>/cascadeur.exe" --run-script commands.my_command
```
- 외부 워크플로우와 통합 가능 (배치 처리 등)
- 서브폴더면 `commands.subfolder.my_command` 형식

## 7. 커스텀 디렉토리에 Add-on 분리

설치 폴더 안에 두지 말고 외부 폴더로 분리:

1. 임의 폴더 생성 (예: `D:/cascadeur_addons/`)
2. `<install>/resources/settings.json` 편집:
   ```json
   {
       "scripts_path": "D:/cascadeur_addons",
       "commands": ["addons.my_command"]
   }
   ```
   - **forward slash 사용** (백슬래시 X)
   - `commands` 배열에 디렉토리명 + 파일명을 쉼표로 추가
3. 재시작 → Commands 메뉴에 노출
4. CLI 실행 시 `addons.my_command` 형식

## 8. VS Code 통합 워크플로우

### Code Runner Extension 사용
1. VS Code에 **Code Runner** 설치
2. Workspace `settings.json`에:
   ```json
   {
       "code-runner.executorMap": {
           "python": "python D:/cascadeur_addons/run_command.py $fileName"
       },
       "code-runner.runInTerminal": true,
       "code-runner.executorMapByGlob": {}
   }
   ```
3. `run_command.py` 작성 (subprocess로 Cascadeur CLI 호출):
   ```python
   import sys, subprocess
   from pathlib import Path

   CASCADEUR_EXE = r"<install>/cascadeur.exe"
   file_path = Path(sys.argv[1])
   # 파일에서 commands.<folder>.<script> 형식 추출
   parts = file_path.parts[-2:]  # 마지막 2개 폴더/파일
   command = ".".join([parts[0], file_path.stem])

   subprocess.Popen([CASCADEUR_EXE, "--run-script", command])
   ```
4. VS Code에서 **Run Code** 클릭 → 스크립트가 Cascadeur로 전달되어 실행

### 핵심 장점
- 코드 수정 → 저장 → Run Code → Cascadeur가 알아서 패키지 리로드
- IntelliSense는 현재 미지원 (Cascadeur 측 작업 중)

## 9. 외부 Python 모듈 설치

Cascadeur는 자체 Python 인터프리터를 사용하므로 일반 `pip install`로는 부족:

```bash
pip install --target "<install>/python/Lib/site-packages" \
            --python-version 3.11 \
            --only-binary=:all: \
            <module_name>
```

### 핵심 옵션
- `--target`: Cascadeur의 site-packages 경로 (기본 `numpy`가 들어있는 곳)
- `--python-version`: Cascadeur Python 버전과 일치 (3.11)
- `--only-binary=:all:`: 소스 빌드 방지, 사전 컴파일 바이너리만

설치 후 Cascadeur 재시작 → `import <module>` 가능 확인.

## 10. Proto_NAVI 활용 시나리오

### 외주 Mocap 일괄 처리
- `D:/external_mocap/*.fbx` 폴더 안의 모든 FBX를:
  1. Base Pose 씬 열기
  2. 임포트
  3. Animation Unbaking
  4. Fulcrum 검증
  5. Save As `<original>_clean.casc`
  6. FBX Export
- 전부 Python 한 줄로 트리거 가능 → 외주 받은 파일 100개 처리도 자동

### 무기 스켈레톤 표준화
- Proto_NAVI 표준 무기 본 구조를 만들어 Add-on으로 등록
- 신규 무기 메시 임포트 → Commands → "Add Standard Weapon Bones" 클릭 → 본/리지드 바디/마스 자동 설정

### Mass 일괄 적용
- 무기 카탈로그(검 8kg, 액스 12kg, 창 6kg…)를 JSON으로 보관
- 스크립트가 무기 이름으로 카탈로그 조회 후 Rigid Body Mass 자동 설정

### 리타기팅 일괄
- Pro 라이선스의 Retargeting을 Python으로 호출
- 같은 사람이 녹화한 Mocap 50개 → Hero 캐릭터로 한꺼번에 리타기팅

## 11. 실전 API 패턴 (2026-04-13 Proto_NAVI 시행착오 기반)

NotebookLM 매뉴얼의 예제 코드(§5)와 **실제 2024.12+ API** 사이에 차이가 있다. 아래는 실전에서 검증된 패턴. **검증 완료 스크립트 레시피는 [09-python-verified-recipes.md](./09-python-verified-recipes.md) 참조.**

### 11.1 viewer/editor 접근 방식 — 매뉴얼 vs 실제

| 항목 | 매뉴얼(§5) 표기 | 실제 동작 |
|------|----------------|---------|
| model_viewer | `scene.model_viewer` (속성) | `scene.model_viewer()` (메서드 호출) |
| behaviour_viewer | `scene.behaviour_viewer` | `mv.behaviour_viewer()` — model_viewer에서 접근 |
| data_viewer | `scene.data_viewer` | `mv.data_viewer()` — model_viewer에서 접근 |
| data_editor | `model_editor.get_data_editor()` | `model_editor.data_editor()` — 메서드 호출 |
| layers_editor | `model_editor.get_layers_editor()` | `model_editor.layers_editor()` — 미검증 |

**핵심**: 매뉴얼의 `scene.behaviour_viewer`, `scene.data_viewer`는 직접 동작하지 않음. `scene.model_viewer()` → `mv.behaviour_viewer()` / `mv.data_viewer()` 체인으로 접근.

### 11.2 Transform 데이터 접근

```python
mv = scene.model_viewer()
bv = mv.behaviour_viewer()
dv = mv.data_viewer()

obj = mv.get_objects("hand_r")[0]  # ObjectId
transform = bv.get_behaviour_by_name(obj, "Transform")  # BehaviourId

# 데이터 속성 목록: get_behaviour_property_names
names = bv.get_behaviour_property_names(transform)
# → ['global_position', 'local_position', 'global_rotation', 'local_rotation', 'local_scale']

# 데이터 ID 가져오기
rot_id = bv.get_behaviour_data(transform, "local_rotation")  # DataId

# 값 읽기
val = dv.get_data_value(rot_id, 0)  # frame 0 → csc.math.Rotation 객체
```

**주의**: 매뉴얼의 `get_data_id(behaviour, "name")` → 실제는 `get_behaviour_data(behaviour, "name")`

### 11.3 run_update 시그니처

매뉴얼(§5)의 예제:
```python
scene_updator.run_update({pos_id}, 0, len(coords))  # 3인자 — 실제로는 동작 안 함
```

실제 시그니처 (2024.12+):
```python
# 프레임 단위 호출만 가능
scene_updator.run_update(data_id_set, frame)  # 2인자: set[DataId], int

# 전체 프레임 업데이트 시
for frame in range(0, total_frames):
    scene_updator.run_update(data_id_set, frame)
```

### 11.4 SceneManager — 파일 로드/저장

`SceneManager`에는 `load_scene` / `save_scene_as`가 없음. 파일 I/O는 **ToolsManager의 DataSourceManager**를 통해 접근:

```python
app = csc.app.get_application()
tm = app.get_tools_manager()

# DataSourceManager 찾기 (name 속성 없음 — hasattr로 탐색)
dsm = None
for t in tm.tools():
    if hasattr(t, 'load_scene'):
        dsm = t
        break

# 로드
dsm.load_scene("D:/CascadeurTest/MyScene.casc")

# 저장 (scene 인자 필수)
current = app.get_scene_manager().current_scene()
dsm.save_scene_as(current, "D:/CascadeurTest/MyScene_v02.casc")
```

### 11.5 FBX Import/Export

```python
app = csc.app.get_application()
sm = app.get_scene_manager()
tm = app.get_tools_manager()
current = sm.current_scene()

fbx_tool = tm.get_tool("FbxSceneLoader")
fbx_loader = fbx_tool.get_fbx_loader(current)

# Import (Base Pose 씬 위에서만 정상 동작)
fbx_loader.import_animation("D:/path/to/file.fbx")

# Export (joints만 — UE5 AnimSequence 호환)
fbx_loader.export_joints("D:/path/to/output.fbx")
```

**주의**: `FbxSceneLoader.import_fbx_animation(scene, path)` ≠ `FbxLoader.import_animation(path)`. 전자는 축 변환 실패, 후자만 정상 동작.

### 11.6 오브젝트 탐색

```python
mv = scene.model_viewer()

# 전체 오브젝트
all_objs = mv.get_objects()

# 이름으로 검색
hand_r_list = mv.get_objects("hand_r")

# 오브젝트 정보
name = mv.get_object_name(obj)       # str
obj_type = mv.get_object_type_name(obj)  # "Joint", "Point", "Mesh Object", "Edge" 등
```

### 11.7 Behaviour 탐색

```python
bv = mv.behaviour_viewer()

# 오브젝트의 모든 behaviour
behaviours = bv.get_behaviours(obj)
for b in behaviours:
    scene.info(bv.get_behaviour_name(b))
# → "FbxExport", "JointExtraAttributes", "Joint", "Basic", "Transform", "Node3d"

# 이름으로 접근
transform = bv.get_behaviour_by_name(obj, "Transform")
```

## 12. 한계와 주의

- **API가 직관적이지 않음** — 향후 리워크 예정이지만 현재 우선순위 낮음
- **IntelliSense/자동완성 없음** — `help()` 의존
- **API 문서 일부 outdated** — `help()` 결과를 신뢰. 특히 §5 예제의 viewer/editor 접근 패턴과 `run_update` 시그니처가 현재 API와 다름 (§11 참조)
- **Modify 호출 최소화 필수** — 성능과 Undo에 직결
- **print() 출력은 Event Log에만 표시** — Python Console 하단에는 보이지 않음. `scene.info()` 사용 권장
- **Copier Local 복사/붙여넣기의 손가락 꼬임**: GUI의 Ctrl+C/V (Copier Local 모드)로 hand_r을 다른 프레임에 붙여넣으면 하위 손가락 본이 꼬임. Python API로 Transform 전체(`local_position` + `local_rotation` + `local_scale`)를 직접 복사하는 것이 정확 (워크플로우 가이드 Step 4a 참조)
- **Transform 복사 시 rotation만 복사하면 불완전**: Weapon 본 등은 position 오프셋도 중요. 반드시 position + rotation + scale 3속성 모두 복사할 것
- 본 매뉴얼은 NotebookLM 영상 3개 기반의 입문 정리이며, 실제 자동화 스크립트 작성 시 Cascadeur 공식 Discord와 최신 API 문서 병행 권장
