# UE5 Python API Quick Reference

## Table of Contents
1. [Asset Operations](#asset-operations)
2. [Level Operations](#level-operations)
3. [Material Operations](#material-operations)
4. [Import/Export](#importexport)
5. [Editor Utilities](#editor-utilities)
6. [Asset Registry](#asset-registry)
7. [Subsystem Access](#subsystem-access)

---

## Asset Operations

### EditorAssetLibrary

```python
# 에셋 존재 확인
unreal.EditorAssetLibrary.does_asset_exist("/Game/Path/Asset")

# 에셋 로드
asset = unreal.EditorAssetLibrary.load_asset("/Game/Path/Asset")

# 에셋 복제
unreal.EditorAssetLibrary.duplicate_asset("/Game/Src", "/Game/Dst")

# 에셋 삭제
unreal.EditorAssetLibrary.delete_asset("/Game/Path/Asset")

# 에셋 이동/리네임
unreal.EditorAssetLibrary.rename_asset("/Game/Old", "/Game/New")

# 디렉토리 내 에셋 목록
assets = unreal.EditorAssetLibrary.list_assets("/Game/Path", recursive=True)

# 에셋 저장
unreal.EditorAssetLibrary.save_asset("/Game/Path/Asset")

# 더티 에셋 전체 저장
unreal.EditorAssetLibrary.save_loaded_assets()

# 메타데이터 태그 읽기/쓰기
tag_value = unreal.EditorAssetLibrary.get_metadata_tag(asset, "MyTag")
unreal.EditorAssetLibrary.set_metadata_tag(asset, "MyTag", "Value")
```

### EditorUtilityLibrary

```python
# 콘텐츠 브라우저에서 선택된 에셋
selected = unreal.EditorUtilityLibrary.get_selected_assets()
selected_paths = unreal.EditorUtilityLibrary.get_selected_asset_paths()

# 선택된 에셋 수
count = unreal.EditorUtilityLibrary.get_selection_count()
```

---

## Level Operations

### EditorLevelLibrary

```python
# 월드에 액터 스폰
actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(0, 0, 0),
    unreal.Rotator(0, 0, 0)
)

# 모든 레벨 액터
actors = unreal.EditorLevelLibrary.get_all_level_actors()

# 클래스별 필터
meshes = unreal.EditorLevelLibrary.get_all_level_actors_components()

# 선택된 액터
selected = unreal.EditorLevelLibrary.get_selected_level_actors()

# 액터 트랜스폼 설정
actor.set_actor_location(unreal.Vector(100, 200, 0), False, False)
actor.set_actor_rotation(unreal.Rotator(0, 90, 0), False)
actor.set_actor_scale3d(unreal.Vector(2, 2, 2))

# 액터 삭제
unreal.EditorLevelLibrary.destroy_actor(actor)

# 현재 레벨 저장
unreal.EditorLevelLibrary.save_current_level()
```

---

## Material Operations

### MaterialEditingLibrary

```python
# 머티리얼 파라미터 설정
mat_instance = unreal.EditorAssetLibrary.load_asset("/Game/Materials/MI_Example")

unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
    mat_instance, "Roughness", 0.5
)

unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
    mat_instance, "BaseColor", unreal.LinearColor(1, 0, 0, 1)
)

unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
    mat_instance, "DiffuseTexture", texture_asset
)

# 머티리얼 인스턴스의 부모 머티리얼 가져오기
parent = unreal.MaterialEditingLibrary.get_material_instance_parent(mat_instance)

# StaticMesh 머티리얼 슬롯
unreal.MaterialEditingLibrary.set_material_instance_static_switch_parameter_value(
    mat_instance, "UseNormalMap", True
)
```

---

## Import/Export

### AssetImportTask 구성

```python
task = unreal.AssetImportTask()
task.set_editor_property("filename", "C:/Art/model.fbx")
task.set_editor_property("destination_path", "/Game/Meshes")
task.set_editor_property("destination_name", "SM_Model")  # 선택
task.set_editor_property("replace_existing", True)
task.set_editor_property("automated", True)  # 다이얼로그 비활성
task.set_editor_property("save", True)
```

### FBX Import Options

```python
options = unreal.FbxImportUI()
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_textures", False)
options.set_editor_property("import_materials", False)
options.set_editor_property("import_as_skeletal", False)

# StaticMesh 옵션
options.static_mesh_import_data.set_editor_property("combine_meshes", True)
options.static_mesh_import_data.set_editor_property("generate_lightmap_u_vs", True)
options.static_mesh_import_data.set_editor_property("auto_generate_collision", True)

# SkeletalMesh 옵션
options.skeletal_mesh_import_data.set_editor_property("import_morph_targets", True)
options.skeletal_mesh_import_data.set_editor_property("update_skeleton_reference_pose", False)

# Animation 옵션
options.anim_sequence_import_data.set_editor_property("import_bone_tracks", True)
options.anim_sequence_import_data.set_editor_property("animation_length",
    unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)

task.set_editor_property("options", options)
```

### Texture Import

```python
task = unreal.AssetImportTask()
task.set_editor_property("filename", "C:/Art/texture.png")
task.set_editor_property("destination_path", "/Game/Textures")
task.set_editor_property("automated", True)

# 텍스처 후처리
texture = unreal.EditorAssetLibrary.load_asset("/Game/Textures/texture")
texture.set_editor_property("compression_settings",
    unreal.TextureCompressionSettings.TC_NORMALMAP)
texture.set_editor_property("srgb", False)
```

---

## Editor Utilities

### ScopedSlowTask (진행률)

```python
with unreal.ScopedSlowTask(100, "Working...") as task:
    task.make_dialog(True)  # 취소 가능한 다이얼로그
    for i in range(100):
        if task.should_cancel():
            break
        task.enter_progress_frame(1, f"Step {i+1}/100")
```

### ScopedEditorTransaction (Undo 지원)

```python
with unreal.ScopedEditorTransaction("My Operation") as trans:
    # 모든 수정은 하나의 Undo 단위로 묶임
    pass
```

### 다이얼로그

```python
# 메시지 박스
result = unreal.EditorDialog.show_message(
    "Title", "Message", unreal.AppMsgType.OK
)

# 파일 다이얼로그 (에디터 서브시스템 경유)
subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
```

---

## Asset Registry

```python
registry = unreal.AssetRegistryHelpers.get_asset_registry()

# 경로 기반 검색
assets = registry.get_assets_by_path("/Game/Characters", recursive=True)

# 클래스 기반 검색 (FTopLevelAssetPath 사용 — UE5.1+)
filter = unreal.ARFilter()
filter.class_paths = [unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh")]
assets = registry.get_assets(filter)

# 에셋 의존성 조회
deps = registry.get_dependencies(
    unreal.Name("/Game/Path/Asset"),
    unreal.AssetRegistryDependencyOptions()
)

# 에셋 리디렉터 수정
unreal.AssetToolsHelpers.get_asset_tools().fixup_referencers(
    ["/Game/Old/Path"]
)
```

---

## Subsystem Access

```python
# 에디터 서브시스템 가져오기
editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
asset_subsystem = unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)

# 에셋 에디터 열기
asset_subsystem.open_editor_for_assets([asset])

# 레벨 로드
level_subsystem.load_level("/Game/Maps/MainLevel")
```
