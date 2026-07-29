# -*- coding: utf-8 -*-
"""루프 빌더 (S02 5단계, 2026-06-28): 베이크된 연속걷기에서 깨끗한 1 cycle을 읽어 3× 복제(전진 offset 누적)
→ N cycle 루프 casc 생성. 전신 Point 클라우드 키잉(gen_walk 검증 패턴). AutoPhysics 마감·export는 별도(ap_drive/export).
원리: cycle 데이터(global pos) 프레임 [C0, C0+PERIOD) 읽기 → out frame = i + PERIOD*k, pos = data[i] + (0,0,ADV*k).
위상정렬: PERIOD=한 cycle, ADV=pelvis z(C0+PERIOD)-z(C0). 90프레임(3×30) → wrap 연속.
env: NAVI_LOOP_INPUT, NAVI_LOOP_OUTPUT, NAVI_LOOP_C0, NAVI_LOOP_PERIOD, NAVI_LOOP_NCYCLES, NAVI_LOOP_LOG
"""
import os, shutil, traceback
import numpy as np
import csc, pycsc

INPUT = os.environ.get("NAVI_LOOP_INPUT", r"D:\CascadeurTest\Ho_GenWalk_fwd_combat_RstanceDown_AP_001.casc")
OUTPUT = os.environ.get("NAVI_LOOP_OUTPUT", r"D:\CascadeurTest\Ho_GenWalk_fwd_combat_loop3.casc")
C0 = int(os.environ.get("NAVI_LOOP_C0", "91"))
PERIOD = int(os.environ.get("NAVI_LOOP_PERIOD", "30"))
NCYC = int(os.environ.get("NAVI_LOOP_NCYCLES", "3"))
LOG = os.environ.get("NAVI_LOOP_LOG", r"C:\UE5\AnimAuto\AnimAutomation\Local\Logs\build_loop.txt")

LOWER_TOKENS = ("foot_", "ball_", "calf_", "thigh_", "pelvis_")

def _log(s):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(LOG, "a", encoding="utf-8").write(str(s) + "\n")

def main():
    open(LOG, "w", encoding="utf-8").write("BUILD_LOOP START\n")
    shutil.copy2(INPUT, OUTPUT)
    app = csc.app.get_application()
    sm = app.get_scene_manager()
    dsm = app.get_data_source_manager()
    dsm.load_scene(OUTPUT.replace("\\", "/"))
    py = pycsc.wrap(sm.current_scene().domain_scene())
    nf = int(py.get_animation_size())
    _log("input anim_size=%d  cycle=[%d,%d) period=%d ncyc=%d" % (nf, C0, C0 + PERIOD, PERIOD, NCYC))

    pts = {}
    for o in py.get_scene_objects(with_behaviour="Transform"):
        if "Point" in o.name:
            pts[o.name] = o
    _log("Point objects=%d" % len(pts))
    out_frames = PERIOD * NCYC

    state = {"ok": False}
    def cb(es):
        try:
            model = es.me.unwrap()
            le = model.layers_editor()
            lv = es.lv.unwrap()
            layer_ids = list(lv.all_layer_ids())

            # 1) cycle 데이터 읽기 (global pos) frames [C0, C0+PERIOD], + offset 기준 pelvis
            data = {}
            for n, o in pts.items():
                tn = pycsc.TransformUpdate(o, es)
                if tn.global_pos_data is None:
                    continue
                arr = []
                for i in range(PERIOD):
                    v = tn.global_pos_data.value(C0 + i)
                    arr.append(np.array([float(v[0]), float(v[1]), float(v[2])], dtype=np.float64))
                data[n] = arr
            # offset = pelvis z(C0+PERIOD) - z(C0)
            ptn = pycsc.TransformUpdate(pts["pelvis_MainPoint"], es)
            z_end = float(ptn.global_pos_data.value(C0 + PERIOD)[2])
            z_beg = float(ptn.global_pos_data.value(C0)[2])
            ADV = z_end - z_beg
            _log("read %d points, cycle advance ADV=%.2f cm" % (len(data), ADV))

            # 2) 애니메이션 크기 = out_frames 로 (확장/축소)
            owner_cache = {}
            def owner(o):
                k = id(o)
                if k not in owner_cache:
                    try: owner_cache[k] = lv.layer_id_by_obj_id(o.unwrap())
                    except Exception: owner_cache[k] = None
                return owner_cache[k]

            # 3) 키 쓰기: out_frame = i + PERIOD*k, pos = data[i] + (0,0,ADV*k)
            written = 0
            for k in range(NCYC):
                for i in range(PERIOD):
                    of = i + PERIOD * k
                    changed = set()
                    for n, arr in data.items():
                        if n not in pts:
                            continue
                        tn = pycsc.TransformUpdate(pts[n], es)
                        if tn.global_pos_data is None:
                            continue
                        ow = owner(pts[n])
                        if ow is not None:
                            le.set_fixed_interpolation_or_key_if_need(ow, of, True)
                        val = arr[i].copy()
                        val[2] += ADV * k
                        tn.global_pos_data.set_value(val.astype(np.float32), of)
                        changed.add(tn.global_pos_data.raw_id)
                        written += 1
                    if changed:
                        es.su.handle.run_update(changed, of)
            _log("wrote %d point-keys over %d frames" % (written, out_frames))

            # 4) 보간: 하체 AI / 그 외 BEZIER
            def ai_mod(s): s.interval.interpolation = csc.layers.layer.Interpolation.AI
            def bz_mod(s): s.interval.interpolation = csc.layers.layer.Interpolation.BEZIER
            lower_layers = set()
            for n, o in pts.items():
                if any(t in n for t in LOWER_TOKENS):
                    ow = owner(o)
                    if ow is not None: lower_layers.add(ow)
            for lid in layer_ids:
                mod = ai_mod if lid in lower_layers else bz_mod
                for of in range(0, out_frames, 1):
                    try: le.change_section(of, lid, mod)
                    except Exception: pass

            # 5) 꼬리(out_frames..nf) 키 제거 → 크기를 out_frames로 축소
            cleared = 0
            for lid in layer_ids:
                for f in range(out_frames, nf):
                    try:
                        le.unset_section(f, lid); cleared += 1
                    except Exception:
                        pass
            try:
                default_layer = lv.default_layer_id()
                le.set_section(csc.layers.layer.Section(), out_frames, default_layer)
            except Exception as e:
                _log("set_section size err %r" % e)
            try:
                model.fit_animation_size_by_layers()
            except Exception as e:
                _log("fit_animation_size err %r" % e)
            _log("tail cleared=%d, size after fit=%d" % (cleared, int(es.lv.unwrap().frames_count())))

            es.sess.unwrap().set_current_frame(0)
            state["ok"] = True
        except Exception:
            _log("CB EXC:\n" + traceback.format_exc())
            raise

    py.edit("build loop", cb)
    if not state["ok"]:
        raise RuntimeError("build loop edit failed")

    dsm.save_current_scene()
    _log("saved: %s  final_size=%d" % (OUTPUT, int(py.get_animation_size())))
    _log("BUILD_LOOP DONE")

try:
    main()
except Exception:
    _log("BUILD_LOOP FAILED\n" + traceback.format_exc())
