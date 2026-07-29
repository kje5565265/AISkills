# -*- coding: utf-8 -*-
# GUI 주입: AP 토글 상태 정규화(turn_off) 후 Switch(=확실히 ON, ghost 계산).
import csc, traceback
M = r"C:\UE5\AnimAuto\AnimAutomation\Local\Logs\ap_switch_done.txt"
try:
    app = csc.app.get_application()
    am = app.get_action_manager()
    tm = app.get_tools_manager()
    asc = app.get_scene_manager().current_scene()
    tm.get_tool("AutoPhysicsTool").editor(asc).turn_off()   # 정규화: 토글 OFF로 시작
    am.call_action("AutoPhysicsTool.Switch Auto Physics")   # -> ON + ghost
    open(M, "w", encoding="utf-8").write("turn_off+switch on %s\n" % asc.get_path_name())
except Exception:
    open(M, "w", encoding="utf-8").write("FAIL\n" + traceback.format_exc())
