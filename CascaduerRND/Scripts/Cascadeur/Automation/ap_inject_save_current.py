# -*- coding: utf-8 -*-
# GUI 주입: 키밀도(bake_ratio) 판정 + dense면 save_current(비대화형). Snap 적용 확인용.
import csc, traceback
M = r"C:\UE5\AnimAuto\AnimAutomation\Local\Logs\ap_savecur.txt"
try:
    app = csc.app.get_application()
    sm = app.get_scene_manager(); dsm = app.get_data_source_manager()
    asc = sm.current_scene(); ds = asc.domain_scene()
    lv = ds.layers_viewer(); frames = max(1, lv.frames_count())
    targets = {"Pelvis","Leg_L","Leg_R","Foot_L","Foot_R"}
    ratios = {}
    for lid in lv.all_layer_ids():
        layer = lv.layer(lid)
        nm = layer.header.name
        if nm in targets:
            keys = sum(1 for fr in range(frames) if layer.is_key(fr))
            ratios[nm] = round(keys/frames, 3)
    minr = min(ratios.values()) if ratios else 0.0
    dsm.save_current_scene()
    open(M,"w",encoding="utf-8").write(
        "saved=%s frames=%d min_bake_ratio=%.3f ratios=%s\n" % (asc.get_path_name(), frames, minr, ratios))
except Exception:
    open(M,"w",encoding="utf-8").write("FAIL\n"+traceback.format_exc())
