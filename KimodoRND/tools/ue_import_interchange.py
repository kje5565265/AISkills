# @UnrealClaude Script
# @Description: UE5.7 native Interchange import of Kimodo SOMA skinned FBX (creates skeleton+mesh+anim). NOT legacy FbxImportUI.
import unreal

FBX = r"C:/UE5/AISkills/KimodoRND/Local/out/first_walk_skinned.fbx"
DEST = "/Game/_Test/Kimodo"

mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
src = mgr.create_source_data(FBX)

params = unreal.ImportAssetParameters()
params.is_automated = True
# no override_pipelines -> use the project's default import pipeline (same as the GUI import,
# which auto-detects the skinned mesh as Skeletal and creates a new Skeleton).

ok = mgr.import_asset(DEST, src, params)
print("[interchange] import_asset returned:", ok)
print("[interchange] destination:", DEST)
