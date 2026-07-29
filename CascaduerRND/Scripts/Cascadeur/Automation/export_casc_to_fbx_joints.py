# -*- coding: utf-8 -*-
import os
import sys
import traceback

import csc
from csc import fbx


PROJECT_ROOT = os.environ.get(
	"NAVI_PROJECT_ROOT",
	os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")),
)
INPUT_CASC = os.environ.get("NAVI_CASCADEUR_INPUT_CASC")
OUTPUT_FBX = os.environ.get(
	"NAVI_CASCADEUR_OUTPUT_FBX",
	os.path.join(PROJECT_ROOT, "Exports", "Cascadeur", "Ho_FrontWalk_inplace.fbx"),
)
LOG_PATH = os.environ.get(
	"NAVI_CASCADEUR_LOG_PATH",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "cascadeur_export_casc_to_fbx_joints.txt"),
)


def _log(message):
	os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
	with open(LOG_PATH, "a", encoding="utf-8") as log_file:
		log_file.write(message + "\n")
	print(message)


def main():
	if os.path.exists(LOG_PATH):
		os.remove(LOG_PATH)
	if not INPUT_CASC:
		raise RuntimeError("NAVI_CASCADEUR_INPUT_CASC is required")
	if not os.path.exists(INPUT_CASC):
		raise RuntimeError(f"Cascadeur scene was not found: {INPUT_CASC}")

	application = csc.app.get_application()
	scene_manager = application.get_scene_manager()
	data_source_manager = application.get_data_source_manager()

	_log(f"[CascadeurExportJoints] Load: {INPUT_CASC}")
	_log(f"[CascadeurExportJoints] Output FBX: {OUTPUT_FBX}")
	data_source_manager.load_scene(INPUT_CASC.replace("\\", "/"))

	application_scene = scene_manager.current_scene()
	fbx_loader = application.get_tools_manager().get_tool("FbxSceneLoader").get_fbx_loader(application_scene)
	settings = fbx.FbxSettings()
	settings.up_axis = fbx.FbxSettingsAxis.Y
	fbx_loader.set_settings(settings)

	os.makedirs(os.path.dirname(OUTPUT_FBX), exist_ok=True)
	_log("[CascadeurExportJoints] Export joints FBX")
	fbx_loader.export_joints(OUTPUT_FBX)
	_log("[CascadeurExportJoints] Done")


try:
	main()
except Exception:
	_log("[CascadeurExportJoints] Failed")
	_log(traceback.format_exc())
	sys.exit(1)
