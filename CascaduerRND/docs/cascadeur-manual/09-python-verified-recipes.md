---
title: Cascadeur Python 검증 완료 스크립트 레시피
source: Proto_NAVI 실전 작업 (2026-04-13~)
topics: [cascadeur, python, scripting, verified, recipes]
ue5_relevance: high
---

# 09. Python 검증 완료 스크립트 레시피

08번 매뉴얼은 NotebookLM 기반 입문 정리이며 API 시그니처가 실제와 다른 부분이 있다. 본 문서는 **Proto_NAVI에서 실제로 실행 성공한 스크립트만** 기록한다. 새 스크립트가 성공할 때마다 여기에 추가.

## 공통 패턴 — API 접근 보일러플레이트

08번 매뉴얼(§5)의 예제와 **실제 동작하는 패턴**이 다르다. 아래가 정확한 접근 방식:

```python
import csc
from csc import fbx

app = csc.app.get_application()
sm = app.get_scene_manager()
tm = app.get_tools_manager()
current = sm.current_scene()

# ModelViewer 체인 — 모든 읽기 작업의 출발점
mv = scene.model_viewer()       # 메서드 호출 (속성 아님)
bv = mv.behaviour_viewer()      # mv에서 접근 (scene에서 직접 불가)
dv = mv.data_viewer()           # mv에서 접근

# DataSourceManager — 파일 I/O (SceneManager에는 load/save 없음)
dsm = None
for t in tm.tools():
    if hasattr(t, 'load_scene'):
        dsm = t
        break
```

### 시행착오 — 매뉴얼 표기 vs 실제

| 매뉴얼(§5) | 실제 | 비고 |
|-----------|------|------|
| `scene.model_viewer` | `scene.model_viewer()` | 메서드 호출 필요 |
| `scene.behaviour_viewer` | `mv.behaviour_viewer()` | model_viewer에서 접근 |
| `model_editor.get_data_editor()` | `model_editor.data_editor()` | 메서드명 다름 |
| `beh_v.get_data_id(beh, "name")` | `bv.get_behaviour_data(beh, "name")` | 함수명 다름 |
| `scene_updator.run_update(ids, start, end)` | `su.run_update(ids, frame)` — 프레임 단위 | 3인자 불가 |

---

## R01. 씬 로드 + Save As + FBX Animation Import

**용도**: UE5에서 export한 FBX를 Cascadeur Base Pose 위에 import. 전 구간 자동화.

**전제 조건**: Base Pose(`Ho_BasePose_Final_002.casc`)에 Weapon 컨트롤러 + 리그 세팅 완료.

```python
import csc
from csc import fbx

app = csc.app.get_application()
sm = app.get_scene_manager()
tm = app.get_tools_manager()

# 1. Base Pose 로드
dsm = None
for t in tm.tools():
    if hasattr(t, 'load_scene'):
        dsm = t
        break
dsm.load_scene("D:/CascadeurTest/Ho_BasePose_Final_002.casc")

# 2. 다른 이름으로 저장 (Base Pose 보호)
current = sm.current_scene()
dsm.save_scene_as(current, "D:/CascadeurTest/<작업명>.casc")

# 3. FBX Animation Import
fbx_tool = tm.get_tool("FbxSceneLoader")
fbx_loader = fbx_tool.get_fbx_loader(current)

settings = fbx.FbxSettings()
settings.up_axis = fbx.FbxSettingsAxis.Z
fbx_loader.set_settings(settings)

fbx_loader.import_animation("D:/CascadeurTest/<파일명>.fbx")

scene.info("Load + Save As + Import complete")
```

### 시행착오

| 시도 | 결과 | 원인 |
|------|------|------|
| `FbxSceneLoader.import_fbx_animation(scene, path)` | 축 꼬임 (캐릭터 누움) | 이 함수는 축 변환을 적용하지 않음 |
| `FbxLoader.import_animation(path)` + 빈 씬 | 축 꼬임 | 리그가 없어서 축 매핑 기준 없음 |
| `FbxLoader.import_animation(path)` + Base Pose 씬 | **성공** | 리그가 Z-up으로 서 있으므로 자동 매핑 |
| `SceneManager.load_scene(path)` | AttributeError | SceneManager에 load_scene 없음 — DataSourceManager 사용 |
| `dsm.save_scene_as(path)` | TypeError | scene 인자 필요: `dsm.save_scene_as(current, path)` |

---

## R02. FBX Export (joints만 — UE5 AnimSequence 호환)

**용도**: Cascadeur 씬을 FBX로 export하여 UE5에 AnimSequence로 import.

```python
import csc

app = csc.app.get_application()
sm = app.get_scene_manager()
tm = app.get_tools_manager()

current = sm.current_scene()
fbx_tool = tm.get_tool("FbxSceneLoader")
fbx_loader = fbx_tool.get_fbx_loader(current)
fbx_loader.export_joints("D:/CascadeurTest/<파일명>.fbx")

scene.info("Export joints complete")
```

### 시행착오

| 함수 | 출력 내용 | UE5 import 결과 |
|------|---------|----------------|
| `export_fbx_scene(scene, path)` | 메쉬 + 스켈레톤 + 애니메이션 | **SkeletalMesh** (잘못됨) |
| `fbx_loader.export_joints(path)` | 스켈레톤 + 애니메이션만 | **AnimSequence** (올바름) |
| `fbx_loader.export_all_objects(path)` | 모든 오브젝트 | 메쉬 포함 — 부적합 |

---

## R03. 특정 본의 Transform을 전체 프레임에 복사

**용도**: 특정 프레임에서 조정한 본(hand, 손가락, Weapon 등)의 포즈를 전체 프레임에 일괄 고정. 표준 포즈 제작(Combat Idle, Guard 등)에서 사용.

**GUI 대신 Python을 사용하는 이유**: Copier Local 모드(Ctrl+C/V)로 hand_r을 붙여넣으면 하위 손가락 본이 의도치 않게 꼬임. Python API로 Transform 데이터를 직접 복사하면 정확.

```python
import csc

mv = scene.model_viewer()
bv = mv.behaviour_viewer()
dv = mv.data_viewer()
all_objs = mv.get_objects()

SOURCE_FRAME = 0       # 복사할 소스 프레임
TOTAL_FRAMES = 187     # 전체 프레임 수

# ── 대상 본 수집 ──
target_bones = []
finger_prefixes = ["thumb_", "index_", "middle_", "ring_", "pinky_"]
weapon_names = ["Weapon_r", "Weapon_l", "katana_r", "katana_l", "katana_Targer01", "katana_target02"]

for obj in all_objs:
    name = mv.get_object_name(obj)
    obj_type = mv.get_object_type_name(obj)
    if obj_type != "Joint":
        continue
    if name == "hand_r" or name == "hand_l":
        target_bones.append((name, obj))
    elif any(name.startswith(p) for p in finger_prefixes):
        if "toe" not in name:
            target_bones.append((name, obj))
    elif name in weapon_names:
        target_bones.append((name, obj))

# ── 소스 프레임의 전체 Transform 값 읽기 ──
TRANSFORM_PROPS = ["local_position", "local_rotation", "local_scale"]
frame0_data = {}

for name, obj in target_bones:
    transform = bv.get_behaviour_by_name(obj, "Transform")
    for prop in TRANSFORM_PROPS:
        data_id = bv.get_behaviour_data(transform, prop)
        val = dv.get_data_value(data_id, SOURCE_FRAME)
        frame0_data[data_id] = val

data_id_set = set(frame0_data.keys())
scene.info(f"Applying {len(target_bones)} bones x {len(TRANSFORM_PROPS)} props x {TOTAL_FRAMES} frames...")

# ── 전체 프레임에 적용 ──
def apply_all(me, ue, su):
    de = me.data_editor()
    for data_id, val in frame0_data.items():
        for frame in range(0, TOTAL_FRAMES):
            de.set_data_value(data_id, frame, val)
    for frame in range(0, TOTAL_FRAMES):
        su.run_update(data_id_set, frame)
    scene.info("All frames updated")

scene.modify_update("Copy bone transforms to all frames", apply_all)
scene.info("Done")
```

### 커스터마이즈

| 변경 | 수정 위치 |
|------|---------|
| 오른손만 | 손가락 필터에 `if name.endswith("_r") or "_r_" in name:` 조건 추가 |
| 손가락 제외 | `finger_prefixes = []` |
| 특정 프레임 범위만 | `range(0, TOTAL_FRAMES)` → `range(start, end)` |
| 속성 선택 | `TRANSFORM_PROPS`에서 불필요 항목 제거 |

### 시행착오

| 시도 | 결과 | 원인 |
|------|------|------|
| `local_rotation`만 복사 | Weapon 본 위치 어긋남 | position 오프셋 누락 |
| GUI Copier Local + Ctrl+C/V | 손가락 꼬임 | Copier가 하위 본에 의도치 않은 변환 적용 |
| GUI Shift+MMB 드래그 (키 복제) | **정상 동작** | 소수 프레임 복사에 적합. 대량 처리에는 스크립트 권장 |
| `model_editor.get_data_editor()` | AttributeError | 실제는 `model_editor.data_editor()` |
| `su.run_update(ids, 0, 187)` | TypeError | 3인자 불가 — `su.run_update(ids, frame)` 프레임 단위 |
| Joint 타입만 필터링 → Weapon 누락 | Weapon_r 미복사 | Weapon 본 이름이 finger prefix에 해당 안 함 — 별도 리스트 필요 |
| Mesh Object(SM_Katana_Ho2_equip) Transform 복사 | 불필요 | 메쉬는 부모 Joint에 고정 부착 — 메쉬 자체 Transform은 건드리지 않음 |
| Point 타입(Weapon_MainPoint_l 등) Transform 직접 접근 | **불가** | `get_behaviour_data`가 null ID 반환. Point의 Transform은 벡터로 저장되어 현재 API로 읽기/쓰기 불가 |
| import_animation 후 Weapon Point가 hand를 안 따라감 | import가 리그 연결 파괴 | FBX에 Weapon 본 트랙이 포함되어 Point 컨트롤러의 부모 추종을 덮어씀 |
| import 후 Weapon Point 키 삭제(Alt+F) | 글로벌 좌표에 고정 | 부모 추종 연결이 이미 파괴된 상태라 키 삭제해도 복원 안 됨 |
| import 후 Weapon_l Joint만 단독으로 전체 프레임 복사 | Point 안 따라감 | Weapon_l만 단독으로 값을 넣으면 상위 체인(hand_l)과의 관계가 불일치하여 Point가 엉뚱한 위치로 감 |
| **import 후 hand_l/r + 손가락 + Weapon 전체 하이어라키를 함께 복사** | **성공** | Point 컨트롤러는 상위 체인 전체의 로컬 값이 일관성 있게 설정되어야 올바른 위치 계산 |

### Weapon Point 추종 복원 — 정규 절차

`import_animation`은 Weapon 본의 리그 연결을 파괴한다. 복원 순서:
1. 납도/발도 등 모션 FBX import
2. **R04(크로스 씬 복사)**로 정상 포즈(Combat Idle 등)의 hand/finger/Weapon 값을 프레임 0에 주입
3. **R03(전체 프레임 복사)**로 프레임 0 값을 전체 프레임에 적용 — **반드시 hand + 손가락 + Weapon 전체 하이어라키를 함께 복사**
4. 이후 필요한 프레임만 수동 편집

**핵심**: Weapon만 단독으로 복사하면 실패. **hand 이하 전체 하이어라키를 한 번에 복사**해야 Point 컨트롤러가 정상 추종.

---

## R04. 크로스 씬 키프레임 복사 (씬 A → 씬 B 특정 프레임)

**용도**: 씬 A(예: Combat Idle)의 특정 프레임 포즈를 씬 B(예: 납도 모션)의 특정 프레임에 덮어쓰기. 표준 포즈를 다른 모션의 시작/끝 프레임에 이식할 때 사용.

**2단계 실행 필수** — 씬 전환 시 데이터 객체(`csc.math.Rotation` 등)가 파괴되므로, Python 기본 자료형으로 직렬화하여 `captured` 변수에 보관.

### Step 1 — 소스 씬 탭에서 실행 (값 캡처)

```python
import csc
import numpy as np

mv = scene.model_viewer()
bv = mv.behaviour_viewer()
dv = mv.data_viewer()
all_objs = mv.get_objects()

SOURCE_FRAME = 0  # 캡처할 프레임

finger_prefixes = ["thumb_", "index_", "middle_", "ring_", "pinky_"]
weapon_names = ["Weapon_r", "Weapon_l", "katana_r", "katana_l", "katana_Targer01", "katana_target02"]
TRANSFORM_PROPS = ["local_position", "local_rotation", "local_scale"]

captured = {}
for obj in all_objs:
    name = mv.get_object_name(obj)
    obj_type = mv.get_object_type_name(obj)
    if obj_type != "Joint":
        continue
    is_target = False
    if name in ["hand_r", "hand_l"]:
        is_target = True
    elif any(name.startswith(p) for p in finger_prefixes) and "toe" not in name:
        is_target = True
    elif name in weapon_names:
        is_target = True
    if not is_target:
        continue
    
    transform = bv.get_behaviour_by_name(obj, "Transform")
    bone_data = {}
    for prop in TRANSFORM_PROPS:
        data_id = bv.get_behaviour_data(transform, prop)
        val = dv.get_data_value(data_id, SOURCE_FRAME)
        if prop == "local_rotation":
            q = val.to_quaternion()
            bone_data[prop] = [q.w(), q.x(), q.y(), q.z()]
        else:
            bone_data[prop] = val.tolist()
    captured[name] = bone_data

scene.info(f"Captured {len(captured)} bones from current scene")
scene.info("Now switch to target scene tab and run Step 2")
```

### Step 2 — 대상 씬 탭으로 전환 후 실행 (값 적용)

```python
import csc
import numpy as np
from csc.math import Quaternion, Rotation

mv = scene.model_viewer()
bv = mv.behaviour_viewer()
dv = mv.data_viewer()

TARGET_FRAME = 0  # 적용할 프레임
TRANSFORM_PROPS = ["local_position", "local_rotation", "local_scale"]

frame0_data = {}
for bone_name, props in captured.items():
    objs = mv.get_objects(bone_name)
    if not objs:
        continue
    obj = objs[0]
    transform = bv.get_behaviour_by_name(obj, "Transform")
    for prop in TRANSFORM_PROPS:
        if prop not in props:
            continue
        data_id = bv.get_behaviour_data(transform, prop)
        raw = props[prop]
        if prop == "local_rotation":
            val = Rotation.from_quaternion(Quaternion(raw[0], raw[1], raw[2], raw[3]))
        else:
            val = np.array(raw)
        frame0_data[data_id] = val

data_id_set = set(frame0_data.keys())
scene.info(f"Applying {len(frame0_data)} channels to frame {TARGET_FRAME}...")

def apply_frame(me, ue, su):
    de = me.data_editor()
    for data_id, val in frame0_data.items():
        de.set_data_value(data_id, TARGET_FRAME, val)
    su.run_update(data_id_set, TARGET_FRAME)
    scene.info(f"Frame {TARGET_FRAME} updated")

scene.modify_update("Apply cross-scene keyframe", apply_frame)
scene.info("Done")
```

### 커스터마이즈

| 변경 | 수정 위치 |
|------|---------|
| 소스 프레임 변경 | Step 1의 `SOURCE_FRAME` |
| 대상 프레임 변경 | Step 2의 `TARGET_FRAME` |
| 복수 프레임에 적용 | Step 2의 `apply_frame` 내부를 `range()` 루프로 변경 |

### 시행착오

| 시도 | 결과 | 원인 |
|------|------|------|
| `captured`에 `csc.math.Rotation` 객체 직접 저장 → 씬 전환 후 적용 | 값 무효화, 원본 포즈 변화 없음 | 씬 로드 시 이전 씬의 데이터 객체 파괴 |
| `Quaternion.w` (속성 접근) | `bound method` 반환 | 메서드 호출 필요: `q.w()` |
| `q.to_quaternion().tolist()` | AttributeError | `Quaternion`에 `tolist()` 없음 — `w()`, `x()`, `y()`, `z()` 개별 호출 |
| `Rotation.from_quaternion(Quaternion(w, x, y, z))` | **성공** | 직렬화: `[w, x, y, z]` 리스트 → 복원: `Quaternion(w, x, y, z)` → `Rotation` |

---

## R05. 오브젝트/본 탐색

**용도**: 씬 내 오브젝트 목록, 타입, behaviour, Transform 속성 확인.

### 전체 오브젝트 목록

```python
mv = scene.model_viewer()
all_objs = mv.get_objects()
for obj in all_objs:
    name = mv.get_object_name(obj)
    obj_type = mv.get_object_type_name(obj)
    scene.info(f"{name} ({obj_type})")
```

### 특정 오브젝트의 Behaviour 목록

```python
mv = scene.model_viewer()
bv = mv.behaviour_viewer()
obj = mv.get_objects("hand_r")[0]

behaviours = bv.get_behaviours(obj)
for b in behaviours:
    scene.info(bv.get_behaviour_name(b))
# → FbxExport, JointExtraAttributes, Joint, Basic, Transform, Node3d
```

### Transform 속성 목록

```python
transform = bv.get_behaviour_by_name(obj, "Transform")
names = bv.get_behaviour_property_names(transform)
# → ['global_position', 'local_position', 'global_rotation', 'local_rotation', 'local_scale']
```

### 도구(Tool) 목록

```python
app = csc.app.get_application()
tm = app.get_tools_manager()
for t in tm.tools():
    if hasattr(t, 'name'):
        scene.info(t.name())
```

---

## R05. help() 출력 확인

**용도**: Python Console에서 `help()` 결과가 보이지 않을 때 Event Log 또는 scene.info로 출력.

```python
import io, contextlib

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    help(target_object)
scene.info(buf.getvalue())
```

`print()` 출력은 **Event Log** 창에만 표시되며 Python Console 하단에는 보이지 않는다.

---

## R06. 레이어 section의 ik_fk / interpolation 읽기·쓰기 (헤드리스)

**용도**: 레이어별 FK/IK behavior와 보간 모드를 읽고 설정. 로코모션 생성 1단계의 레이어 분리(다리=AI+IK / 상체·팔=Classic(BEZIER)+FK)를 스크립트로 강제하는 핵심. 2026-06-26 라운드트립+디스크 영속 검증.

**핵심 발견**: `ik_fk`/`fixation`은 behaviour 속성이 **아니라** layer **section**에 있다. 헤드리스 `sm.current_scene()`은 `csc.view.Scene`(뷰어 없음) — 레시피 전역 `scene` = **`current_scene().domain_scene()`**.

```python
import csc
app = csc.app.get_application()
dsm = app.get_data_source_manager()
dsm.load_scene(path.replace("\\", "/"))
ds = app.get_scene_manager().current_scene().domain_scene()   # ← 뷰어/에디터 루트

IkFk = csc.layers.layer.IkFk            # {FK, GR, IK}
Interp = csc.layers.layer.Interpolation # {AI, BEZIER, CLAMPED_BEZIER, STEP, LINEAR, ...}

# ── 읽기 ──
lv = ds.layers_viewer()
for lid in lv.all_layer_ids():
    layer = lv.layer(lid)
    name = layer.header.name                       # 분류는 layer name 기준 (object prefix 아님)
    for pos in layer.sections.keys():              # sections = {pos: section}
        sec = layer.section(pos)
        ik = sec.interval.common.ik_fk             # IkFk
        fx = sec.interval.common.fixation          # Fixation
        it = sec.interval.interpolation            # Interpolation

# ── 쓰기 (modify_update 트랜잭션 안에서) ──
TARGETS = ("Arm_L", "Arm_R", "Hand_L", "Hand_R", "Torso")  # FK+BEZIER 대상
def fn(me, ue, su):                                # me=ModelEditor, ue=Update, su=SceneUpdater
    le = me.layers_editor()
    for lid in lv.all_layer_ids():
        layer = lv.layer(lid)
        if layer.header.name not in TARGETS:
            continue
        for pos in list(layer.sections.keys()):
            def chg(section):
                section.interval.common.ik_fk = IkFk.FK
                section.interval.interpolation = Interp.BEZIER
            le.change_section(pos, lid, chg)
ds.modify_update("set arm FK sections", fn)
dsm.save_current_scene()                           # 디스크 영속 (검증됨)
```

### 시행착오

| 시도 | 결과 | 원인 |
|------|------|------|
| `behaviour_viewer().get_behaviour_property_names()`에서 ik_fk 탐색 | 0개 | ik_fk는 behaviour 속성 아님 — layer section에 있음 |
| `sm.current_scene().model_viewer()` | AttributeError | current_scene()=csc.view.Scene; 뷰어는 `.domain_scene()`에 |
| ik_fk를 `LOCAL/GLOBAL`로 추정 | 틀림 | 실제 enum = `IkFk.{FK,GR,IK}` (read-only 검증으로 정정) |
| ik_fk를 section 구조 확정 전 설정 | normalize가 덮음 | section 구조 확정 후 설정 |

---

## 문서 운용 규칙

- **성공한 스크립트만 기록** — 실패 버전은 기록하지 않음
- **시행착오는 최소한으로** — 같은 실수를 반복하지 않기 위한 핵심만 테이블로 정리
- **새 스크립트가 성공할 때마다** 이 문서에 `R##` 번호로 추가
- 08번 매뉴얼은 NotebookLM 기반 입문 참조용으로 유지, 본 문서가 **실전 레퍼런스**
