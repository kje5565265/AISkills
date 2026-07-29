# -*- coding: utf-8 -*- 
# GUI 주입: AutoPhysics Snap만 (저장 안 함 — 비동기 적용 대기 위해 분리).
import csc, traceback
M = r"C:\UE5\AnimAuto\AnimAutomation\Local\Logs\ap_snaponly.txt"
try:
    app = csc.app.get_application()
    app.get_action_manager().call_action("AutoPhysicsTool.Snap to Auto Physics")
    asc = app.get_scene_manager().current_scene()
    open(M,"w",encoding="utf-8").write("snap called on %s\n" % asc.get_path_name())
except Exception:
    open(M,"w",encoding="utf-8").write("FAIL\n"+traceback.format_exc())
