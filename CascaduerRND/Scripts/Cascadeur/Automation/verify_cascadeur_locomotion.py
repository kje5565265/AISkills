# -*- coding: utf-8 -*-
"""Verify built v2 vs real GASP: read built foot_l/foot_r/pelvis world pos at every
frame, compare to mapped GASP world (M(gasp)+O). Reports per-frame deviation —
tests AI-inbetween readability AND finds frames where result deviates from reality."""
import os, json, traceback
import csc, numpy as np, pycsc

RICH=os.environ.get("NAVI_POSE_RICH_JSON", r"C:/UE5/AnimAutomation/UE_Sequence_Trajectory_Rich/MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot.pose-rich.json")
SCN =os.environ.get("NAVI_CASCADEUR_INPUT_CASC", r"C:/UE5/AnimAutomation/Local/Generated/StrafeE2E_Pivot_LL_RL_v2.casc")
_ROOT=os.environ.get("NAVI_PROJECT_ROOT") or os.getcwd()
OUT =os.environ.get("NAVI_VERIFY_OUT") or os.path.join(_ROOT,"Local","Logs","verify_strafe_e2e_v2.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
KEY=[0,9,24,30,37,42,48,57,63,75,80,91,96,107,113,118,125,130,140,147,152,159,164,181]
def M(p): return np.array([p[0],p[2],p[1]],dtype=np.float64)
def nm(o):
    try: return o.name
    except Exception: return str(o)
try:
    d=json.load(open(RICH,encoding="utf-8"))
    bf={s["frame"]:s["bones"] for s in d["samples"]}
    pel0=bf[0]["pelvis"]["position"]
    app=csc.app.get_application(); sm=app.get_scene_manager()
    app.get_data_source_manager().load_scene(SCN)
    aps=sm.current_scene(); py=pycsc.wrap(aps.domain_scene())
    om={nm(o):o for o in py.get_scene_objects(with_behaviour="Transform")}
    res={"frames":[]}
    def cb(es):
        def g(name,f): return np.array(pycsc.TransformUpdate(om[name],es).global_pos_data.value(f),dtype=np.float64)
        base_pelvis=g("pelvis",0); O=base_pelvis-M(pel0)
        res["O"]=O.round(2).tolist()
        for f in sorted(bf.keys()):
            b=bf[f]
            row={"frame":f,"key":f in KEY}
            for bone in ["foot_l","foot_r","pelvis"]:
                built=g(bone,f); real=M(b[bone]["position"])+O
                row[bone]=round(float(np.linalg.norm(built-real)),2)
            res["frames"].append(row)
    py.edit("verify",cb)
    devs=[r["foot_l"] for r in res["frames"]]+[r["foot_r"] for r in res["frames"]]
    nonkey=[r for r in res["frames"] if not r["key"]]
    res["summary"]={
        "keyFrameMaxFootDev":round(max(max(r["foot_l"],r["foot_r"]) for r in res["frames"] if r["key"]),2),
        "nonKeyMaxFootDev":round(max(max(r["foot_l"],r["foot_r"]) for r in nonkey),2),
        "nonKeyMeanFootDev":round(float(np.mean([max(r["foot_l"],r["foot_r"]) for r in nonkey])),2),
        "worstNonKey":sorted(nonkey,key=lambda r:-max(r["foot_l"],r["foot_r"]))[:8],
    }
    json.dump(res,open(OUT,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("ok")
except Exception:
    json.dump({"error":traceback.format_exc()},open(OUT,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
