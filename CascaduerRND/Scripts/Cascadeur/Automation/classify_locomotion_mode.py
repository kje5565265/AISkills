# -*- coding: utf-8 -*-
"""로코모션 모드 분류기 (Strafe vs Turn&Move-forward 절대 구분, Codex 교차검토 정식화).
body-frame 분해: heading(pelvis Y-yaw) / course(COM 속도 yaw) / v_body(forward,side) / turn_rate / speed.
출력: 프레임별 메트릭 + 세그먼트 라벨 + dominant 모드. 측정 기반(눈대중 금지).
헤드리스: cascadeur.exe --run-python-code "exec(open(r'...').read())"  (env NAVI_INSPECT_INPUT/OUT)
"""
import os, json, math, traceback
import csc

INPUT = os.environ.get("NAVI_INSPECT_INPUT", r"D:\CascadeurTest\Ho_StepGen_D119_FK.casc")
OUT = os.environ.get("NAVI_INSPECT_OUT", r"C:\UE5\AnimAuto\AnimAutomation\Local\Logs\classify-mode.json")

def yaw_xz(x, z):
    return math.degrees(math.atan2(x, z))  # forward=+Z, right=+X 가정. ground=XZ, up=Y.

def norm180(a):
    while a > 180: a -= 360
    while a < -180: a += 360
    return a

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    app = csc.app.get_application()
    dsm = app.get_data_source_manager()
    dsm.load_scene(INPUT.replace("\\", "/"))
    ds = app.get_scene_manager().current_scene().domain_scene()
    mv = ds.model_viewer(); bv = ds.behaviour_viewer(); dv = ds.data_viewer()

    def obj(name):
        o = mv.get_objects(name)
        return o[0] if o else None
    com = obj("Center of mass") or obj("pelvis")
    thL = obj("thigh_l"); thR = obj("thigh_r")
    com_pos_id = bv.get_behaviour_data(bv.get_behaviour_by_name(com, "Transform"), "global_position")
    thL_id = bv.get_behaviour_data(bv.get_behaviour_by_name(thL, "Transform"), "global_position")
    thR_id = bv.get_behaviour_data(bv.get_behaviour_by_name(thR, "Transform"), "global_position")

    # 프레임 범위
    boundary = app.get_scene_manager().current_scene().animation_boundary()
    f0, f1 = int(boundary.first_frame), int(boundary.last_frame)

    def com_xz(fr):
        v = dv.get_data_value(com_pos_id, fr)
        return float(v[0]), float(v[2]), float(v[1])  # x, z(forward), y(up)
    def heading(fr):
        # 기하학적: 엉덩이 우축(thigh_r - thigh_l)에 수직 = 바디 forward. 쿼터니언 규약 무관.
        l = dv.get_data_value(thL_id, fr); rr = dv.get_data_value(thR_id, fr)
        rx = float(rr[0]) - float(l[0]); rz = float(rr[2]) - float(l[2])   # right axis (XZ)
        h = norm180(math.degrees(math.atan2(rx, rz)) - 90.0)  # forward = right - 90deg
        return h, (rx, 0.0, rz)

    res = {"input": INPUT, "frames": [f0, f1], "per_frame": [], "diag": {}}
    # frame0 진단(forward 로컬축 캘리브레이션 확인용)
    try:
        h0, fv0 = heading(f0); res["diag"]["frame0_pelvis_fwd_localZ_world"] = fv0; res["diag"]["frame0_heading"] = round(h0,1)
    except Exception as e:
        res["diag"]["heading_err"] = repr(e)

    prev = None
    for fr in range(f0, f1 + 1):
        try:
            x, z, y = com_xz(fr)
            h, _ = heading(fr)
        except Exception:
            continue
        rec = {"f": fr, "x": round(x,2), "z": round(z,2), "heading": round(h,1)}
        if prev is not None:
            vx = x - prev["x"]; vz = z - prev["z"]
            speed = math.hypot(vx, vz)
            course = yaw_xz(vx, vz) if speed > 1e-6 else None
            # body-frame: v_body = R(-heading) * v_world  (yaw about Y)
            hr = math.radians(h)
            fwd_s = vx*math.sin(hr) + vz*math.cos(hr)   # forward component
            side_s = vx*math.cos(hr) - vz*math.sin(hr)  # right component
            turn_rate = norm180(h - prev["heading"])
            beta = norm180(course - h) if course is not None else None
            rec.update(speed=round(speed,2), course=(round(course,1) if course is not None else None),
                       fwd=round(fwd_s,2), side=round(side_s,2), turn_rate=round(turn_rate,2),
                       beta=(round(beta,1) if beta is not None else None))
        res["per_frame"].append(rec); prev = rec

    # dominant 모드 요약 (moving 프레임 기준)
    SP=1.0  # speed 임계(cm/frame)
    mov=[r for r in res["per_frame"] if r.get("speed",0)>=SP]
    def avg(k):
        xs=[r[k] for r in mov if r.get(k) is not None]; return round(sum(xs)/len(xs),2) if xs else None
    tot_turn=sum(abs(r.get("turn_rate",0) or 0) for r in res["per_frame"])
    res["summary"]={"moving_frames":len(mov),"avg_fwd":avg("fwd"),"avg_side":avg("side"),
                    "avg_speed":avg("speed"),"total_heading_change_deg":round(tot_turn,1),
                    "avg_abs_beta":(round(sum(abs(r["beta"]) for r in mov if r.get("beta") is not None)/max(1,len([r for r in mov if r.get("beta") is not None])),1) if mov else None)}
    # 판정
    af=res["summary"]["avg_fwd"]; asd=res["summary"]["avg_side"]; thc=res["summary"]["total_heading_change_deg"]
    verdict="unknown"
    if af is not None:
        if abs(asd)<abs(af)*0.5 and af>0.3: verdict=("turn+move_forward" if thc>30 else "move_forward(straight)")
        elif abs(asd)>=abs(af)*0.5: verdict="strafe(or diagonal)"
        elif af<-0.3: verdict="backpedal"
    res["summary"]["verdict"]=verdict
    res["summary"]["note"]="heading 크게 변하며(total_heading_change 큼) fwd 우세 = turn+forward; heading 고정+side 우세 = strafe"
    with open(OUT,"w",encoding="utf-8") as f: json.dump(res,f,indent=1,ensure_ascii=False)

try: main()
except Exception:
    with open(OUT,"w",encoding="utf-8") as f: f.write(traceback.format_exc())
