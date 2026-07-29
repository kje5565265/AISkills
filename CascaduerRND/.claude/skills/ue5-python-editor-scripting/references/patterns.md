# UE5 Python Editor Patterns

## Table of Contents
1. [Batch Material Setup](#batch-material-setup)
2. [Level Auto-Population](#level-auto-population)
3. [Asset Audit & Cleanup](#asset-audit--cleanup)
4. [DataAsset Batch Generator](#dataasset-batch-generator)
5. [Texture Channel Packing](#texture-channel-packing)
6. [LOD Auto Configuration](#lod-auto-configuration)
7. [Blueprint Bulk Property Edit](#blueprint-bulk-property-edit)

---

## Batch Material Setup

머티리얼 인스턴스를 텍스처 세트 기반으로 자동 생성하는 패턴.

```python
import unreal
import os

def create_material_instances_from_textures(
    texture_dir: str,
    parent_material: str,
    output_dir: str
):
    """
    텍스처 폴더에서 _D(Diffuse), _N(Normal), _ORM 패턴을 감지하여
    머티리얼 인스턴스를 자동 생성한다.
    """
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    parent_mat = unreal.EditorAssetLibrary.load_asset(parent_material)

    # 텍스처 그룹핑 (prefix 기준)
    texture_assets = unreal.EditorAssetLibrary.list_assets(
        texture_dir, recursive=False, include_folder=False
    )

    groups = {}
    for tex_path in texture_assets:
        name = tex_path.rsplit("/", 1)[-1].split(".")[0]
        for suffix in ("_D", "_N", "_ORM", "_E", "_M", "_R"):
            if name.endswith(suffix):
                base = name[:-len(suffix)]
                groups.setdefault(base, {})[suffix] = tex_path
                break

    total = len(groups)
    with unreal.ScopedSlowTask(total, "Creating Material Instances") as slow_task:
        slow_task.make_dialog(True)
        for base_name, textures in groups.items():
            if slow_task.should_cancel():
                break
            slow_task.enter_progress_frame(1, f"MI_{base_name}")

            mi_path = f"{output_dir}/MI_{base_name}"
            if unreal.EditorAssetLibrary.does_asset_exist(mi_path):
                mi = unreal.EditorAssetLibrary.load_asset(mi_path)
            else:
                mi = asset_tools.create_asset(
                    f"MI_{base_name}",
                    output_dir,
                    unreal.MaterialInstanceConstant,
                    unreal.MaterialInstanceConstantFactoryNew()
                )
                mi.set_editor_property("parent", parent_mat)

            param_map = {
                "_D": "BaseColor",
                "_N": "Normal",
                "_ORM": "ORM",
                "_E": "Emissive",
            }
            for suffix, param_name in param_map.items():
                if suffix in textures:
                    tex = unreal.EditorAssetLibrary.load_asset(textures[suffix])
                    unreal.MaterialEditingLibrary \
                        .set_material_instance_texture_parameter_value(
                            mi, param_name, tex
                        )

            unreal.EditorAssetLibrary.save_asset(mi_path)

    unreal.log(f"Created {total} material instances")
```

---

## Level Auto-Population

데이터 파일 기반으로 레벨에 액터를 자동 배치하는 패턴.

```python
import unreal
import json

def populate_level_from_json(json_path: str):
    """
    JSON 정의에 따라 레벨에 액터를 배치한다.
    
    JSON 형식:
    [
        {
            "class": "/Game/Blueprints/BP_Tree.BP_Tree_C",
            "location": [100, 200, 0],
            "rotation": [0, 45, 0],
            "scale": [1, 1, 1],
            "properties": {"TreeType": "Oak"}
        }
    ]
    """
    with open(json_path, "r") as f:
        placements = json.load(f)

    total = len(placements)
    spawned = 0

    with unreal.ScopedSlowTask(total, "Populating Level") as slow_task:
        slow_task.make_dialog(True)
        with unreal.ScopedEditorTransaction("Auto Populate Level"):
            for item in placements:
                if slow_task.should_cancel():
                    break
                slow_task.enter_progress_frame(1)

                actor_class = unreal.load_class(None, item["class"])
                if not actor_class:
                    unreal.log_warning(f"Class not found: {item['class']}")
                    continue

                loc = item.get("location", [0, 0, 0])
                rot = item.get("rotation", [0, 0, 0])

                actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
                    actor_class,
                    unreal.Vector(*loc),
                    unreal.Rotator(*rot)
                )

                if actor and "scale" in item:
                    s = item["scale"]
                    actor.set_actor_scale3d(unreal.Vector(*s))

                if actor and "properties" in item:
                    for prop, val in item["properties"].items():
                        try:
                            actor.set_editor_property(prop, val)
                        except Exception as e:
                            unreal.log_warning(f"Cannot set {prop}: {e}")

                if actor:
                    spawned += 1

    unreal.log(f"Spawned {spawned}/{total} actors")
```

---

## Asset Audit & Cleanup

미사용 에셋 탐지, 순환 참조 검사 패턴.

```python
import unreal

def find_unused_assets(scan_path: str = "/Game/"):
    """직접 또는 간접적으로 어떤 레벨에서도 참조되지 않는 에셋 탐지"""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    all_assets = registry.get_assets_by_path(scan_path, recursive=True)
    
    # 맵 에셋 수집
    map_filter = unreal.ARFilter()
    map_filter.class_paths = [
        unreal.TopLevelAssetPath("/Script/Engine", "World")
    ]
    maps = registry.get_assets(map_filter)
    
    # 맵에서 참조하는 모든 에셋 (재귀)
    referenced = set()
    
    def collect_refs(package_name):
        if package_name in referenced:
            return
        referenced.add(package_name)
        deps = registry.get_dependencies(
            unreal.Name(str(package_name)),
            unreal.AssetRegistryDependencyOptions()
        )
        for dep in deps:
            collect_refs(dep)
    
    for map_data in maps:
        collect_refs(map_data.package_name)
    
    # 미참조 에셋 필터링
    unused = []
    for asset_data in all_assets:
        pkg = str(asset_data.package_name)
        if pkg not in referenced:
            unused.append(pkg)
    
    for u in unused:
        unreal.log_warning(f"[Unused] {u}")
    
    unreal.log(f"Found {len(unused)} potentially unused assets")
    return unused


def find_large_textures(max_size: int = 4096, path: str = "/Game/"):
    """과도하게 큰 텍스처 탐지"""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    tex_filter = unreal.ARFilter()
    tex_filter.class_paths = [
        unreal.TopLevelAssetPath("/Script/Engine", "Texture2D")
    ]
    tex_filter.package_paths = [unreal.Name(path)]
    tex_filter.recursive_paths = True
    
    textures = registry.get_assets(tex_filter)
    oversized = []
    
    for tex_data in textures:
        tex = tex_data.get_asset()
        if tex:
            x = tex.get_editor_property("max_texture_size")
            source = tex.get_editor_property("source")
            if hasattr(source, "size_x") and source.size_x > max_size:
                oversized.append((str(tex_data.asset_name), source.size_x, source.size_y))
    
    for name, w, h in oversized:
        unreal.log_warning(f"[Oversized] {name}: {w}x{h}")
    
    return oversized
```

---

## DataAsset Batch Generator

CSV/JSON에서 DataAsset을 대량 생성하는 패턴.

```python
import unreal
import csv

def generate_data_assets_from_csv(
    csv_path: str,
    da_class_path: str,
    output_dir: str,
    name_column: str = "ID"
):
    """
    CSV의 각 행을 하나의 PrimaryDataAsset으로 생성한다.
    da_class_path: DataAsset Blueprint 클래스 경로
    """
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    da_class = unreal.load_class(None, da_class_path)
    
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    total = len(rows)
    with unreal.ScopedSlowTask(total, "Generating DataAssets") as slow_task:
        slow_task.make_dialog(True)
        for row in rows:
            if slow_task.should_cancel():
                break
            slow_task.enter_progress_frame(1)
            
            asset_name = f"DA_{row[name_column]}"
            asset_path = f"{output_dir}/{asset_name}"
            
            if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
                da = unreal.EditorAssetLibrary.load_asset(asset_path)
            else:
                factory = unreal.DataAssetFactory()
                factory.data_asset_class = da_class
                da = asset_tools.create_asset(
                    asset_name, output_dir,
                    None, factory
                )
            
            # 프로퍼티 매핑 (문자열→적절한 타입 변환 필요)
            for key, value in row.items():
                if key == name_column:
                    continue
                try:
                    # 숫자 자동 변환
                    if value.replace(".", "").replace("-", "").isdigit():
                        if "." in value:
                            da.set_editor_property(key, float(value))
                        else:
                            da.set_editor_property(key, int(value))
                    else:
                        da.set_editor_property(key, value)
                except Exception as e:
                    unreal.log_warning(f"Skip {asset_name}.{key}: {e}")
            
            unreal.EditorAssetLibrary.save_asset(asset_path)
    
    unreal.log(f"Generated {total} DataAssets in {output_dir}")
```

---

## LOD Auto Configuration

StaticMesh LOD를 스크린 사이즈 기반으로 자동 설정하는 패턴.

```python
import unreal

def configure_lod_screen_sizes(
    mesh_path: str,
    screen_sizes: list = None
):
    """
    StaticMesh의 LOD 스크린 사이즈를 자동 설정한다.
    screen_sizes: [1.0, 0.5, 0.25, 0.1] 형태. None이면 LOD 수에 따라 자동 계산.
    """
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
    if not mesh:
        unreal.log_error(f"Mesh not found: {mesh_path}")
        return
    
    num_lods = mesh.get_num_lods()
    if num_lods <= 1:
        return
    
    if screen_sizes is None:
        # LOD 수에 따라 균등 분배
        screen_sizes = [1.0 / (2 ** i) for i in range(num_lods)]
    
    for i, size in enumerate(screen_sizes[:num_lods]):
        mesh.set_editor_property(
            f"lod_info",  # 실제로는 LODInfo 배열 접근
        )
        # UE5.7 방식: EditorStaticMeshLibrary 사용
        unreal.EditorStaticMeshLibrary.set_lod_screen_size(
            mesh, i, size
        )
    
    unreal.EditorAssetLibrary.save_asset(mesh_path)
    unreal.log(f"Configured {num_lods} LODs for {mesh_path}")


def batch_configure_lods(base_path: str = "/Game/Meshes"):
    """디렉토리 내 모든 StaticMesh에 대해 LOD 스크린 사이즈 자동 설정"""
    assets = unreal.EditorAssetLibrary.list_assets(base_path, recursive=True)
    
    sm_assets = [a for a in assets if "StaticMesh" in str(
        unreal.EditorAssetLibrary.find_asset_data(a).asset_class_path
    )]
    
    total = len(sm_assets)
    with unreal.ScopedSlowTask(total, "Configuring LODs") as slow_task:
        slow_task.make_dialog(True)
        for sm_path in sm_assets:
            if slow_task.should_cancel():
                break
            slow_task.enter_progress_frame(1)
            configure_lod_screen_sizes(sm_path)
    
    unreal.log(f"Processed LODs for {total} meshes")
```
