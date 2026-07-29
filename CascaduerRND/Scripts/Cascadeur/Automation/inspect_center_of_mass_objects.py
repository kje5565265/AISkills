# -*- coding: utf-8 -*-
import os
import sys
import traceback

import csc
import pycsc


PROJECT_ROOT = os.environ.get(
	"NAVI_PROJECT_ROOT",
	os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")),
)
INPUT_CASC = os.environ.get("NAVI_CASCADEUR_INPUT_CASC")
LOG_PATH = os.environ.get(
	"NAVI_CASCADEUR_LOG_PATH",
	os.path.join(PROJECT_ROOT, "Local", "Logs", "cascadeur_inspect_center_of_mass_objects.txt"),
)


def _log(message):
	os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
	with open(LOG_PATH, "a", encoding="utf-8") as log_file:
		log_file.write(message + "\n")
	print(message)


def _name_of(obj):
	try:
		return obj.name
	except Exception:
		return str(obj)


def _behaviour_names(obj):
	names = []
	try:
		for attr in dir(obj):
			if "beh" in attr.lower():
				names.append(attr)
	except Exception:
		pass
	return names


def main():
	open(LOG_PATH, "w", encoding="utf-8").close()
	if not INPUT_CASC:
		raise RuntimeError("NAVI_CASCADEUR_INPUT_CASC is required")
	application = csc.app.get_application()
	data_source_manager = application.get_data_source_manager()
	scene_manager = application.get_scene_manager()

	_log(f"[ComInspect] load: {INPUT_CASC}")
	data_source_manager.load_scene(INPUT_CASC.replace("\\", "/"))
	application_scene = scene_manager.current_scene()
	py_scene = pycsc.wrap(application_scene.domain_scene())

	for behaviour in ["CenterOfMass", "Center of mass", "Transform", "Basic"]:
		try:
			objects = list(py_scene.get_scene_objects(with_behaviour=behaviour))
			_log(f"[ComInspect] with_behaviour={behaviour!r} count={len(objects)}")
			for obj in objects:
				name = _name_of(obj)
				if "center" in name.lower() or "mass" in name.lower() or behaviour != "Transform":
					_log(f"[ComInspect]   {name} raw={getattr(obj, 'raw_id', None)} attrs={_behaviour_names(obj)[:10]}")
		except Exception as exc:
			_log(f"[ComInspect] with_behaviour={behaviour!r} failed: {exc}")


try:
	main()
except Exception:
	_log("[ComInspect] failed")
	_log(traceback.format_exc())
	sys.exit(1)
