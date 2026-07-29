---
name: ue5-python-editor-scripting
description: "UE 5.7 에디터 Python 자동화 전문 스킬. EditorAssetLibrary·AssetTools·EditorUtilityWidget 기반 에셋 일괄 처리, FBX/AnimSequence·DataTable 임포트, 레벨 자동화, 머티리얼·텍스처 배치, CI/CD 파이프라인. Cascadeur 산출물의 UE 시퀀스 임포트 자동화에 사용."
---

# UE5 Python Editor Scripting

Unreal Engine 5.7.1 에디터 전용 Python 자동화 스킬. AnimAutomation R&D에서는 Cascadeur 산출물(FBX/애니메이션)을 UE 시퀀스로 임포트·정리하는 에디터 자동화에 사용한다.

## When to Use

- UE5 에디터에서 Python으로 에셋 생성/수정/삭제/이동 자동화
- FBX, Texture, Material, DataTable 등 대량 에셋 일괄 처리
- Editor Utility Widget/Script 기반 커스텀 툴 제작
- CI/CD 파이프라인에서 Commandlet 연동 Python 스크립트
- Level/World 자동화 (액터 배치, 레벨 스트리밍 설정)
- 프로젝트 유효성 검증 (에셋 참조 체크, 네이밍 컨벤션 검사)

## When NOT to Use

- 게임 런타임 로직 (Python은 에디터 타임 전용)
- 순수 Python 프로젝트 (UE5 무관)

## Core Principles

### 1. API 기준

모든 코드는 `unreal` 모듈 기준으로 작성한다. UE5.7의 Python API는 에디터 모드에서만 동작한다.

```python
import unreal
```

핵심 모듈:
- `unreal.EditorAssetLibrary` — 에셋 CRUD
- `unreal.AssetToolsHelpers.get_asset_tools()` — 에셋 생성/임포트
- `unreal.EditorLevelLibrary` — 레벨 액터 조작
- `unreal.SystemLibrary` — 유틸리티
- `unreal.MaterialEditingLibrary` — 머티리얼 파라미터 수정
- `unreal.EditorFilterLibrary` — 에셋 필터링
- `unreal.EditorUtilityLibrary` — 선택된 에셋 가져오기

### 2. 코드 작성 규칙

**진행률 표시 필수** — 대량 작업 시 `unreal.ScopedSlowTask` 사용:

```python
total = len(assets)
with unreal.ScopedSlowTask(total, "Processing assets...") as slow_task:
    slow_task.make_dialog(True)
    for asset in assets:
        if slow_task.should_cancel():
            break
        slow_task.enter_progress_frame(1, f"Processing {asset}")
        # ... work
```

**트랜잭션 래핑** — 에디터 Undo 지원:

```python
with unreal.ScopedEditorTransaction("Batch Rename Assets") as trans:
    # ... modifications
```

**에셋 경로 규칙** — 항상 `/Game/` 접두사 사용:

```python
# 올바른 경로
asset_path = "/Game/Characters/Meshes/SK_Hero"
# 잘못된 경로
asset_path = "Content/Characters/Meshes/SK_Hero"  # WRONG
```

**로그** — `unreal.log()`, `unreal.log_warning()`, `unreal.log_error()` 사용:

```python
unreal.log(f"Processed {count} assets successfully")
unreal.log_warning("Missing texture reference detected")
unreal.log_error("Failed to import: {path}")
```

### 3. 금지 사항

- `os.system()`, `subprocess` 로 에디터 외부 프로세스 직접 호출 금지 (Commandlet 사용)
- `open()` 으로 .uasset 직접 읽기/쓰기 금지
- 런타임 모듈 (`unreal.GameplayStatics` 등) 에디터 스크립트 내 호출 금지
- `time.sleep()` 대신 에디터 Tick/Timer 사용
- 하드코딩 경로 금지 → 설정 파일 또는 인자로 전달

## Common Patterns

패턴별 상세 코드는 `references/patterns.md` 참조. 아래는 요약:

### 에셋 일괄 임포트

```python
def batch_import_fbx(source_dir: str, dest_path: str):
    """FBX 파일 일괄 임포트"""
    import os
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    
    tasks = []
    for f in os.listdir(source_dir):
        if not f.endswith(".fbx"):
            continue
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", os.path.join(source_dir, f))
        task.set_editor_property("destination_path", dest_path)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        
        # FBX 옵션
        options = unreal.FbxImportUI()
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_as_skeletal", False)
        options.skeletal_mesh_import_data.set_editor_property("import_morph_targets", True)
        task.set_editor_property("options", options)
        
        tasks.append(task)
    
    asset_tools.import_asset_tasks(tasks)
    unreal.log(f"Imported {len(tasks)} FBX files to {dest_path}")
```

### 에셋 유효성 검증

```python
def validate_naming_convention(base_path: str = "/Game/"):
    """네이밍 컨벤션 위반 에셋 탐지"""
    prefixes = {
        "StaticMesh": "SM_",
        "SkeletalMesh": "SK_",
        "Texture2D": "T_",
        "Material": "M_",
        "MaterialInstanceConstant": "MI_",
        "Blueprint": "BP_",
        "WidgetBlueprint": "WBP_",
        "AnimSequence": "AS_",
        "AnimMontage": "AM_",
        "SoundWave": "S_",
        "ParticleSystem": "PS_",
        "NiagaraSystem": "NS_",
    }
    
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    all_assets = registry.get_assets_by_path(base_path, recursive=True)
    
    violations = []
    for asset_data in all_assets:
        class_name = str(asset_data.asset_class_path.asset_name)
        asset_name = str(asset_data.asset_name)
        
        expected_prefix = prefixes.get(class_name)
        if expected_prefix and not asset_name.startswith(expected_prefix):
            violations.append((asset_name, class_name, expected_prefix))
    
    for name, cls, prefix in violations:
        unreal.log_warning(f"[Naming] {name} ({cls}) should start with '{prefix}'")
    
    return violations
```

### DataTable CSV 임포트

```python
def import_csv_to_datatable(csv_path: str, table_path: str, row_struct_path: str):
    """CSV를 DataTable로 임포트"""
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    
    # DataTable Factory
    factory = unreal.CSVImportFactory()
    factory.automated_import_settings.import_row_struct = unreal.load_object(
        None, row_struct_path
    )
    
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", csv_path)
    task.set_editor_property("destination_path", table_path.rsplit("/", 1)[0])
    task.set_editor_property("destination_name", table_path.rsplit("/", 1)[1])
    task.set_editor_property("factory", factory)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    
    asset_tools.import_asset_tasks([task])
```

## Editor Utility Script 구조

모든 에디터 자동화 스크립트는 다음 구조를 따른다:

```python
# -*- coding: utf-8 -*-
"""
[스크립트 목적 1줄 요약]

Usage: UE5 Editor > Tools > Execute Python Script
       또는 Editor Utility Widget에서 호출
"""
import unreal


def main():
    """엔트리포인트"""
    # 1. 파라미터 / 설정
    # 2. 에셋 수집
    # 3. 처리 (ScopedSlowTask 래핑)
    # 4. 결과 로그
    pass


if __name__ == "__main__":
    main()
```

## CI/CD 연동

Commandlet을 통한 헤드리스 실행:

```bash
UnrealEditor-Cmd.exe <project.uproject> \
    -run=pythonscript \
    -script="Scripts/validate_assets.py" \
    -unattended -nopause -nosplash
```

Jenkins/GitHub Actions에서 사용 시 종료 코드로 성공/실패 판별:

```python
import sys
violations = validate_naming_convention()
if violations:
    unreal.log_error(f"{len(violations)} naming violations found")
    sys.exit(1)
sys.exit(0)
```

## Reference Files

| 파일 | 내용 | 참조 시점 |
|------|------|----------|
| `references/patterns.md` | 에셋 임포트, 머티리얼 배치, 레벨 자동화 등 상세 코드 패턴 | 구체적 구현 코드 필요 시 |
| `references/api-cheatsheet.md` | unreal Python API 주요 클래스/메서드 빠른 참조표 | API 이름이 기억나지 않을 때 |

## Checklist

- [ ] `unreal` 모듈만 사용하는가? (런타임 API 혼용 없는가?)
- [ ] 대량 작업 시 `ScopedSlowTask` 진행률 표시가 있는가?
- [ ] 에셋 경로가 `/Game/` 으로 시작하는가?
- [ ] 에디터 Undo 지원을 위한 `ScopedEditorTransaction` 이 필요한 곳에 있는가?
- [ ] 하드코딩 경로 대신 파라미터/설정 파일을 사용하는가?
- [ ] 에러 처리와 로그가 적절한가?
