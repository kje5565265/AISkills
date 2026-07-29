"""Create a Cascadeur scene by importing a UE-exported animation FBX."""

import os
import shutil
import traceback

import csc
from csc import fbx


BASE_CASC = os.environ.get(
    "NAVI_GROGGY_LOOP_BASE_CASC",
    "<HO_BASE_POSE_CASC_PATH>",
).replace("\\", "/")
INPUT_FBX = os.environ.get(
    "NAVI_GROGGY_LOOP_INPUT_FBX",
    "<UE_FBX_OUTPUT_PATH>",
).replace("\\", "/")
OUTPUT_CASC = os.environ.get(
    "NAVI_GROGGY_LOOP_OUTPUT_CASC",
    "<CASCADEUR_OUTPUT_CASC_PATH>",
).replace("\\", "/")
LOG_PATH = os.environ.get(
    "NAVI_GROGGY_LOOP_LOG_PATH",
    "<PROJECT_ROOT>/NaviLog/cascadeur_create_animsequence_to_cascadeur_scene.txt",
).replace("\\", "/")


def _log(message):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as log_file:
        log_file.write(message + "\n")
    print(message)


def _set_current_frame(scene, frame):
    domain_scene = scene.domain_scene()

    direct_setter = getattr(domain_scene, "set_current_frame", None)
    if direct_setter is not None:
        try:
            direct_setter(frame)
            getter = getattr(domain_scene, "get_current_frame", None)
            if getter is not None:
                _log(f"[GroggyLoopCasc] current_frame={getter(False)}")
            return True
        except Exception as exc:
            _log(f"[GroggyLoopCasc] domain set_current_frame failed: {exc}")

    try:
        import pycsc

        py_scene = pycsc.wrap(domain_scene)

        def edit_callback(edit_scene):
            edit_scene.sess.unwrap().set_current_frame(frame)

        py_scene.edit("Set current frame", edit_callback)
        _log(f"[GroggyLoopCasc] current_frame={frame}")
        return True
    except Exception as exc:
        _log(f"[GroggyLoopCasc] pycsc set_current_frame failed: {exc}")

    return False


def _fit_animation_size(scene):
    domain_scene = scene.domain_scene()

    def callback(model_editor, _update_editor, _scene):
        model_editor.fit_animation_size_by_layers()

    for method_name in ("modify_update", "modify"):
        method = getattr(domain_scene, method_name, None)
        if method is None:
            continue
        try:
            method("Fit animation size by layers", callback)
            return True
        except TypeError:
            continue
        except Exception as exc:
            _log(f"[GroggyLoopCasc] fit_animation_size_by_layers failed: {exc}")
            return False
    return False


def main():
    with open(LOG_PATH, "w", encoding="utf-8") as log_file:
        log_file.write("")

    _log("[GroggyLoopCasc] start")
    _log(f"[GroggyLoopCasc] base: {BASE_CASC}")
    _log(f"[GroggyLoopCasc] fbx: {INPUT_FBX}")
    _log(f"[GroggyLoopCasc] output: {OUTPUT_CASC}")

    if not os.path.exists(BASE_CASC):
        raise FileNotFoundError(BASE_CASC)
    if not os.path.exists(INPUT_FBX):
        raise FileNotFoundError(INPUT_FBX)

    app = csc.app.get_application()
    scene_manager = app.get_scene_manager()
    tools_manager = app.get_tools_manager()
    data_source_manager = app.get_data_source_manager()

    _log("[GroggyLoopCasc] copy base scene")
    os.makedirs(os.path.dirname(OUTPUT_CASC), exist_ok=True)
    shutil.copy2(BASE_CASC, OUTPUT_CASC)

    _log("[GroggyLoopCasc] load working scene")
    data_source_manager.load_scene(OUTPUT_CASC)
    scene = scene_manager.current_scene()
    if scene is None:
        raise RuntimeError("No current Cascadeur scene.")
    _set_current_frame(scene, 0)

    _log("[GroggyLoopCasc] import animation FBX")
    fbx_loader = tools_manager.get_tool("FbxSceneLoader").get_fbx_loader(scene)
    settings = fbx.FbxSettings()
    settings.up_axis = fbx.FbxSettingsAxis.Z
    fbx_loader.set_settings(settings)
    fbx_loader.import_animation(INPUT_FBX)
    _set_current_frame(scene, 0)

    _log("[GroggyLoopCasc] fit animation size by layers")
    fit_result = _fit_animation_size(scene)
    _log(f"[GroggyLoopCasc] fit_result={fit_result}")

    _log("[GroggyLoopCasc] save imported scene")
    save_result = data_source_manager.save_current_scene()
    _log(f"[GroggyLoopCasc] save_result={save_result}")
    _log("[GroggyLoopCasc] done")


try:
    main()
except Exception:
    _log("[GroggyLoopCasc] failed")
    _log(traceback.format_exc())
    raise
