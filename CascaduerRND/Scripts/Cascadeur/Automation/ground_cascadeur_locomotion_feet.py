# -*- coding: utf-8 -*-
"""Grounding pass on v5: per guide frame, measure lowest foot contact point and lift
the whole character (COM + all leg controllers) so the lowest point sits at TARGET.
Pose shape / travel / upper body preserved (upper follows COM)."""
import os, shutil, hashlib, traceback
import csc, numpy as np, pycsc

SRC=os.environ.get("NAVI_CASCADEUR_INPUT_CASC", r"C:/UE5/AnimAutomation/Local/Generated/StrafeE2E_Pivot_LL_RL_v5_PreAutoPhysics.casc")
OUT=os.environ.get("NAVI_CASCADEUR_OUTPUT_CASC", r"C:/UE5/AnimAutomation/Local/Generated/StrafeE2E_Pivot_LL_RL_v6_Grounded.casc")
_ROOT=os.environ.get("NAVI_PROJECT_ROOT") or os.getcwd()
LOG=os.environ.get("NAVI_LOG_PATH") or os.path.join(_ROOT,"Local","Logs","ground_strafe_e2e_v6.txt")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
TARGET=0.5  # lowest contact point sits 0.5cm above ground
LOWER_KW=["thigh","calf","foot","ball","toe","knee","shin","heel"]

def log(m):
    with open(LOG,"a",encoding="utf-8") as f: f.write(str(m)+"\n")
def nm(o):
    try: return o.name
    except Exception: return str(o)
def md5(p): return hashlib.md5(open(p,"rb").read()).hexdigest()
try:
    open(LOG,"w").close()
    shutil.copy2(SRC,OUT); h0=md5(OUT)
    app=csc.app.get_application(); sm=app.get_scene_manager(); dsm=app.get_data_source_manager()
    dsm.load_scene(OUT); aps=sm.current_scene(); py=pycsc.wrap(aps.domain_scene())
    om={nm(o):o for o in py.get_scene_objects(with_behaviour="Transform")}
    com_obj=None
    for o in py.get_scene_objects(with_behaviour="Transform"):
        if nm(o).lower()=="center of mass": com_obj=o; break
    # contact = real foot/ball/toe joints (exclude MainPoint/ik/rigid controllers for measuring)
    contacts=[n for n in om if (n in ("foot_l","foot_r","ball_l","ball_r") or ("toe" in n.lower() and n.lower().endswith(("_l","_r")))) and not any(x in n.lower() for x in ["mainpoint","ik","rigid"])]
    # lift targets = COM + all LOWER controllers that carry global position
    lift_names=[n for n in om if any(k in n.lower() for k in LOWER_KW)]

    def cb(es):
        model=es.me.unwrap(); lv=es.lv.unwrap(); de=model.data_editor()
        # guide frames = where foot_l has keys
        gkeys=sorted(list(lv.layer(lv.layer_id_by_obj_id(pycsc.TransformUpdate(om["foot_l"],es).raw_id)).key_frame_indices()))
        log("guide frames=%s"%gkeys)
        com_node=pycsc.TransformUpdate(com_obj,es)
        com_pos=com_node.local_pos_data if com_node.local_pos_data is not None else com_node.global_pos_data
        for KF in gkeys:
            # 1) measure lowest contact (resolved)
            lo=1e9; who=None
            for n in contacts:
                gp=pycsc.TransformUpdate(om[n],es).global_pos_data
                if gp is None: continue
                y=float(gp.value(KF)[1])
                if y<lo: lo=y; who=n
            lift=TARGET-lo
            if abs(lift)<0.05: log("KF%-3d lowest=%.1f(%s) lift=0"%(KF,lo,who)); continue
            ids=set()
            # 2) lift COM
            v=np.array(com_pos.value(KF),dtype=np.float64); v[1]+=lift
            de.set_data_value(com_pos.raw_id,KF,np.array(v,dtype=np.float32))
            model.layers_editor().set_fixed_interpolation_or_key_if_need(lv.layer_id_by_obj_id(com_node.raw_id),KF,True)
            ids.add(com_pos.raw_id)
            # 3) lift all leg controllers (global pos) that have a key at KF
            for n in lift_names:
                node=pycsc.TransformUpdate(om[n],es); gp=node.global_pos_data
                if gp is None: continue
                lid=lv.layer_id_by_obj_id(node.raw_id)
                if KF not in lv.layer(lid).key_frame_indices(): continue
                v=np.array(gp.value(KF),dtype=np.float64); v[1]+=lift
                de.set_data_value(gp.raw_id,KF,np.array(v,dtype=np.float32))
                model.layers_editor().set_fixed_interpolation_or_key_if_need(lid,KF,True)
                ids.add(gp.raw_id)
            es.su.handle.run_update(ids,KF)
            log("KF%-3d lowest=%.1f(%s) lift=%+.1f lifted=%d"%(KF,lo,who,lift,len(ids)))
    py.edit("ground",cb)
    sr=dsm.save_current_scene()
    log("save=%s hash_changed=%s"%(sr,h0!=md5(OUT)))
    log("DONE")
except Exception:
    log("FAILED"); log(traceback.format_exc())
