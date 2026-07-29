"""
Run INSIDE the Unreal 5.7 editor (Proto_NAVI) to import a Kimodo skinned FBX
as SkeletalMesh + Skeleton + AnimSequence into /Game/_Test/Kimodo.

How to run (in the open editor):
  Output Log window -> set the command box mode to "Python", or use the console:
      py "C:/UE5/AISkills/KimodoRND/tools/ue_import_kimodo.py"
  or Tools > Execute Python Script... and pick this file.

Edit FBX_PATH below to import a different clip.
"""
import unreal

FBX_PATH = r"C:\UE5\AISkills\KimodoRND\Local\out\first_walk_skinned.fbx"
DEST = "/Game/_Test/Kimodo"

def build_task(fbx, dest):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("automated", True)      # no import dialog
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)

    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)

    skel = ui.get_editor_property("skeletal_mesh_import_data")
    skel.set_editor_property("import_uniform_scale", 1.0)   # FBX is already cm / Z-up
    skel.set_editor_property("convert_scene", True)
    skel.set_editor_property("use_t0_as_ref_pose", True)    # frame 0 as reference pose

    anim = ui.get_editor_property("anim_sequence_import_data")
    anim.set_editor_property("import_uniform_scale", 1.0)

    task.set_editor_property("options", ui)
    return task

task = build_task(FBX_PATH, DEST)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

imported = list(task.get_editor_property("imported_object_paths") or [])
print("=" * 60)
print("Kimodo import done. Imported objects:")
for p in imported:
    print("   ", p)
print("Destination:", DEST)
print("=" * 60)

# make sure new packages are written to disk
unreal.EditorAssetLibrary.save_directory(DEST, only_if_is_dirty=False, recursive=True)
