# -*- coding: utf-8 -*-
"""rich-pose 기준 Cascadeur 로코모션 생성 (공용 — strafe / walk·run loop / 방향).
trajectory rich-pose -> 적응형 sparse 가이드 키 + world-space 다리 배치(발 레시피) + COM 전진
+ 전투 상체 frame-0 hold + 전부 AI 인비트윈.  스킬: trajectory-to-casc.
입력: NAVI_POSE_RICH_JSON(env) / 출력: OUT_CASC(env) / base: NAVI_BASE_CASC(env).
주의: 상체/검집 회전 강제 실험(A)은 실패라 제거됨 (상체 끄덕, 리듬 죽음).
       docs/cascadeur-rnd-records/cascadeur-rnd-fail-notes.md 2026-06-25 참조."""
import os, json, shutil, hashlib, traceback
import csc, numpy as np, pycsc

RICH = os.environ.get("NAVI_POSE_RICH_JSON", r"C:/UE5/AnimAutomation/UE_Sequence_Trajectory_Rich/MH_M_Neutral_Walk_Loop_F.pose-rich.json")
BASE = os.environ.get("NAVI_BASE_CASC", r"C:/UE5/AnimAutomation/private_defaultFiles/Ho_BasePose_Final_002.casc")
import os as _os
APPLY_AI = _os.environ.get("APPLY_AI","1")=="1"
SUF = "" if APPLY_AI else "_noAI"
OUT  = _os.environ.get("OUT_CASC") or (r"C:/UE5/AnimAutomation/Local/Generated/locomotion_from_pose_rich%s.casc"%SUF)
LOG  = _os.environ.get("NAVI_LOG_PATH") or (r"C:/UE5/AnimAutomation/Local/Logs/create_cascadeur_locomotion_from_pose_rich%s.txt"%SUF)
KEY_BUDGET = 24
STRIDE = float(_os.environ.get("STRIDE","1.0"))  # 보폭 스케일 (1.0=원본 GASP, <1=축소 실험)

P = np.array([[1.0,0,0],[0,0,1.0],[0,1.0,0]])
def log(m):
    with open(LOG,"a",encoding="utf-8") as f: f.write(str(m)+"\n")
def nm(o):
    try: return o.name
    except Exception: return str(o)
def md5(p): return hashlib.md5(open(p,"rb").read()).hexdigest()
def M(p): return np.array([p[0],p[2],p[1]],dtype=np.float64)  # UE world -> Casc world
def foot_frame(foot,ball,bigtoe):
    x=ball-foot; x/=(np.linalg.norm(x)+1e-9)
    n=np.cross(x,bigtoe-foot); n/=(np.linalg.norm(n)+1e-9)
    return np.column_stack([x,np.cross(n,x),n])
def quat_to_mat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def mat_to_quat(R):
    t=np.trace(R)
    if t>0: s=np.sqrt(t+1)*2; w=.25*s; x=(R[2,1]-R[1,2])/s; y=(R[0,2]-R[2,0])/s; z=(R[1,0]-R[0,1])/s
    elif R[0,0]>R[1,1] and R[0,0]>R[2,2]: s=np.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; w=(R[2,1]-R[1,2])/s; x=.25*s; y=(R[0,1]+R[1,0])/s; z=(R[0,2]+R[2,0])/s
    elif R[1,1]>R[2,2]: s=np.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; w=(R[0,2]-R[2,0])/s; x=(R[0,1]+R[1,0])/s; y=.25*s; z=(R[1,2]+R[2,1])/s
    else: s=np.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; w=(R[1,0]-R[0,1])/s; x=(R[0,2]+R[2,0])/s; y=(R[1,2]+R[2,1])/s; z=.25*s
    return [x,y,z,w]
def ue_quat_to_casc_rot(q):
    Rc=P@quat_to_mat(q)@P; x,y,z,w=mat_to_quat(Rc)
    from csc.math import Quaternion,Rotation
    return Rotation.from_quaternion(Quaternion(w,x,y,z))

try:
    open(LOG,"w").close()
    d=json.load(open(RICH,encoding="utf-8"))
    by_frame={s["frame"]:s["bones"] for s in d["samples"]}
    frames=sorted(by_frame.keys()); END=frames[-1]
    pel0=by_frame[0]["pelvis"]["position"]
    # 발가락 본 유무 판정 (카탈로그 rich-pose 345/348은 발가락 없이 추출됨).
    # 없으면 rigid 발 헬퍼(foot_frame=foot->ball->bigtoe)를 스킵하고
    # 4개 MainPoint + autoposing 이 발을 resolve 한다 (기존 FOOTFIX 와 같은 방향).
    HAS_TOE = ("bigtoe_01_l" in by_frame[0]) and ("bigtoe_01_r" in by_frame[0])
    def coff(b,bone):  # pelvis-relative leg shape (Casc)
        p=b[bone]["position"]; pe=b["pelvis"]["position"]
        return M([p[i]-pe[i] for i in range(3)])
    # ---- SPARSE contact keys (랭크 문서 헌법: 콘택트당 ~1키, 평균 간격 >=30f) ----
    # env KEYS 로 조절 (랭크 루프가 부족한 gap 짚으면 키 추가/제거해 재실행). 항상 시작/끝 포함.
    _kraw=[x.strip() for x in _os.environ.get("KEYS","0,47,92,120").split(",") if x.strip()]
    keys=set(int(x) for x in _kraw if x.lstrip("-").isdigit())
    keys|={frames[0],frames[-1]}
    KEY=sorted(f for f in keys if f in by_frame)
    _gaps=[KEY[i+1]-KEY[i] for i in range(len(KEY)-1)]
    log("sparse keys (%d): %s | avg gap=%.1ff (헌법>=30) | HAS_TOE=%s"%(len(KEY),KEY,(sum(_gaps)/len(_gaps)) if _gaps else 0, HAS_TOE))

    os.makedirs(os.path.dirname(OUT),exist_ok=True)
    shutil.copy2(BASE,OUT); h0=md5(OUT)
    app=csc.app.get_application(); sm=app.get_scene_manager(); dsm=app.get_data_source_manager()
    dsm.load_scene(OUT); aps=sm.current_scene(); py=pycsc.wrap(aps.domain_scene())
    om={nm(o):o for o in py.get_scene_objects(with_behaviour="Transform")}
    com_obj=None
    for o in py.get_scene_objects(with_behaviour="Transform"):
        if nm(o).lower()=="center of mass": com_obj=o; break
    log("COM found=%s"%(com_obj is not None))

    def gp(es,name,f=0): return np.array(pycsc.TransformUpdate(om[name],es).global_pos_data.value(f),dtype=np.float64)
    def set_pt(model,es,name,target,frame,ids):
        if name not in om: return
        node=pycsc.TransformUpdate(om[name],es)
        if node.global_pos_data is None: return
        lid=es.lv.unwrap().layer_id_by_obj_id(node.raw_id)
        model.data_editor().set_data_value(node.global_pos_data.raw_id, frame, np.array(target,dtype=np.float32))  # persistent write
        model.layers_editor().set_fixed_interpolation_or_key_if_need(lid,frame,True)  # then key
        ids.add(node.global_pos_data.raw_id)

    def cb(es):
        model=es.me.unwrap()
        rest={}
        for side in ["l","r"]:
            for key in ["foot_MainPoint","ball_MainPoint","bigtoe_01","ball_DirectionPoint","ball_AdditionalPoint","foot_Self0Point"]:
                n="%s_%s"%(key,side)
                if n in om: rest[n]=gp(es,n,0)
            for tn in om:
                low=tn.lower()
                if "toe" in low and low.endswith("_"+side) and not low.startswith("bigtoe"): rest[tn]=gp(es,tn,0)
        base_ball_rot={}
        for side in ["l","r"]:
            bn="ball_%s"%side
            if bn in om and pycsc.TransformUpdate(om[bn],es).local_rot_data is not None:
                base_ball_rot[bn]=pycsc.TransformUpdate(om[bn],es).local_rot_data.value(0)
        base_pelvis=gp(es,"pelvis",0)
        O=base_pelvis-M(pel0)   # anchor GASP world -> base world
        log("base_pelvis=%s O=%s"%(base_pelvis.round(1).tolist(),O.round(1).tolist()))
        # COM base local
        com_node=pycsc.TransformUpdate(com_obj,es)
        com_pos=com_node.local_pos_data if com_node.local_pos_data is not None else com_node.global_pos_data
        com_base=np.array(com_pos.value(0),dtype=np.float64)
        log("com_base=%s"%com_base.round(1).tolist())

        # NO collapse — keep base multi-frame buffer. Upper body (전투 아이들) keeps all keys
        # -> animation buffer never shrinks -> leg/COM keys persist on save.
        lv=es.lv.unwrap(); le=es.le.unwrap()
        try:
            bd=aps.animation_boundary(); bd.first_frame=0; bd.last_frame=END
            bd.first_visible_frame=0; bd.last_visible_frame=END
        except Exception as e: log("bd %s"%e)
        # SPARSE everything (mistake-guard §2.2/§8.2: only guide frames keyed; AI/AutoPhysics own intervals)
        KEYSET=set(KEY)
        LOWER_KW=["thigh","calf","foot","ball","toe","knee","shin","heel"]
        anim_objs=[om[n] for n in om if any(k in n.lower() for k in LOWER_KW)]+[com_obj]
        anim_lids=set()
        for o in anim_objs:
            try:
                node=pycsc.TransformUpdate(o,es); anim_lids.add(es.lv.unwrap().layer_id_by_obj_id(node.raw_id))
            except Exception: pass
        all_lids=set(lv.all_layer_ids())
        upper_lids=all_lids-anim_lids   # arms/hands/spine/head/weapon/pelvis -> hold frame-0 combat pose
        cleared=0; uclr=0
        for lid in list(anim_lids):  # lower+COM: keep only KEY frames
            for f in sorted(list(lv.layer(lid).key_frame_indices())):
                if f in KEYSET: continue
                try: le.unset_section(f,lid); cleared+=1
                except Exception: pass
        for lid in list(upper_lids):  # upper: keep ONLY frame 0 (combat hold) -> not locked to idle
            for f in sorted(list(lv.layer(lid).key_frame_indices())):
                if f==0: continue
                try: le.unset_section(f,lid); uclr+=1
                except Exception: pass
        try: le.normalize_sections(es.unwrap())
        except Exception as e: log("norm %s"%e)
        log("lower_layers=%d cleared=%d | upper_layers=%d cleared=%d"%(len(anim_lids),cleared,len(upper_lids),uclr))

        # 짧은 base(1프레임 등) 대응 3-phase (api/model.md): KEY 프레임에 키 먼저 생성 → fit 으로
        # 애니 길이 확장 → 그래야 아래 placement 의 set_data_value 가 길이 안에서 동작.
        # (187 base 는 이미 길어 불필요했음. set_data_value 는 애니 길이 밖 프레임을 거부.)
        com_lid_pre=es.lv.unwrap().layer_id_by_obj_id(com_node.raw_id)
        for KF in KEY:
            model.layers_editor().set_fixed_interpolation_or_key_if_need(com_lid_pre,KF,True)
        model.fit_animation_size_by_layers()
        try: log("애니 길이 확장: size=%d (END=%d)"%(model.get_animation_size(),END))
        except Exception as e: log("size log fail: %s"%e)

        # per key: COM travel + world legs
        # STRIDE: 보폭(전진축 idx2)을 frame-0 기준으로 STRIDE배 압축 (COM+발 동일) → autoposing pelvis 끄덕 완화
        def sx(pos, bone):
            if STRIDE==1.0: return pos
            p0=M(by_frame[0][bone]["position"])+O
            pos=np.array(pos,dtype=np.float64); pos[2]=p0[2]+STRIDE*(pos[2]-p0[2]); return pos
        try:
          for KF in KEY:
            b=by_frame[KF]; ids=set()
            # COM travel
            pelvis_w=b["pelvis"]["position"]
            com_t=com_base + M([pelvis_w[i]-pel0[i] for i in range(3)])
            if STRIDE!=1.0: com_t[2]=com_base[2]+STRIDE*(com_t[2]-com_base[2])
            lid=es.lv.unwrap().layer_id_by_obj_id(com_node.raw_id)
            model.data_editor().set_data_value(com_pos.raw_id, KF, np.array(com_t,dtype=np.float32))  # persistent write
            model.layers_editor().set_fixed_interpolation_or_key_if_need(lid,KF,True)  # then key
            try: es.su.handle.run_update({com_pos.raw_id},KF)
            except Exception as e: log("COM update fail KF%d: %s"%(KF,e))
            # world legs
            for side in ["l","r"]:
                for jb,ctrl in [("thigh","thigh_MainPoint"),("calf","calf_MainPoint"),("foot","foot_MainPoint"),("ball","ball_MainPoint")]:
                    set_pt(model,es,"%s_%s"%(ctrl,side), sx(M(b["%s_%s"%(jb,side)]["position"])+O, "%s_%s"%(jb,side)), KF, ids)
                # FOOTFIX: skip bigtoe placement (toes stay base/straight)
                pass
            # rigid foot helpers + other toes (world) — needs toe bones (foot_frame=foot->ball->bigtoe).
            # fallback: rich-pose 에 발가락 없으면(카탈로그 추출) 스킵 → MainPoint+autoposing 이 발 resolve.
            if HAS_TOE:
              for side in ["l","r"]:
                f0=rest["foot_MainPoint_%s"%side]; b0=rest["ball_MainPoint_%s"%side]; t0=rest["bigtoe_01_%s"%side]
                fT=sx(M(b["foot_%s"%side]["position"])+O,"foot_%s"%side); bT=sx(M(b["ball_%s"%side]["position"])+O,"ball_%s"%side); tT=sx(M(b["bigtoe_01_%s"%side]["position"])+O,"bigtoe_01_%s"%side)
                R=foot_frame(fT,bT,tT)@foot_frame(f0,b0,t0).T
                names=["ball_DirectionPoint_%s"%side,"ball_AdditionalPoint_%s"%side,"foot_Self0Point_%s"%side]
                names+=[]  # FOOTFIX: skip other toes
                for name in names:
                    if name in rest: set_pt(model,es,name, fT+R@(rest[name]-f0), KF, ids)
            # foot rotation — FOOTFIX: DISABLED (autoposing resolves foot from positions)
            for side in []:
                for bone in ["foot_%s"%side,"ball_%s"%side]:
                    if bone not in om or bone not in b or not b[bone].get("rotation"): continue
                    node=pycsc.TransformUpdate(om[bone],es)
                    if node.global_rot_data is None: continue
                    lid=es.lv.unwrap().layer_id_by_obj_id(node.raw_id)
                    model.data_editor().set_data_value(node.global_rot_data.raw_id, KF, ue_quat_to_casc_rot(b[bone]["rotation"]))  # persistent write
                    model.layers_editor().set_fixed_interpolation_or_key_if_need(lid,KF,True)  # then key
                    ids.add(node.global_rot_data.raw_id)
            es.su.handle.run_update(ids,KF)
            # FOOTFIX: reset ball local rotation -> base AFTER solve (natural forefoot)
            ids2=set()
            for side in ["l","r"]:
                bn="ball_%s"%side
                if bn in base_ball_rot:
                    bnode=pycsc.TransformUpdate(om[bn],es)
                    blid=es.lv.unwrap().layer_id_by_obj_id(bnode.raw_id)
                    model.data_editor().set_data_value(bnode.local_rot_data.raw_id, KF, base_ball_rot[bn])
                    model.layers_editor().set_fixed_interpolation_or_key_if_need(blid,KF,True)
                    ids2.add(bnode.local_rot_data.raw_id)
            try: es.su.handle.run_update(ids2,KF)
            except Exception as e: log("ballfix update fail KF%d: %s"%(KF,e))
            # full-body guide pose: force a key on EVERY upper layer at this guide frame
            # (holds frame-0 combat pose) so each guide frame is a complete pose, not legs-only
            for ulid in upper_lids:
                try: model.layers_editor().set_fixed_interpolation_or_key_if_need(ulid,KF,True)
                except Exception: pass
        except Exception:
          log("KEYLOOP FAIL at KF=%s:\n%s"%(KF, traceback.format_exc()))
        log("placed keys done")
        # (A) 상체/검집 회전 강제 실험은 제거됨 - 실패(상체 끄덕, 몸 리듬에서 분리). fail-notes 2026-06-25 참조.
        def rb(tag):
            try:
                fmp=pycsc.TransformUpdate(om["foot_MainPoint_l"],es)
                lid_c=es.lv.unwrap().layer_id_by_obj_id(fmp.raw_id)
                kc=len(list(es.lv.unwrap().layer(lid_c).key_frame_indices()))
                log("  %s foot_MainPoint_l 키수=%d | frames_count=%d"%(tag,kc,es.lv.unwrap().frames_count()))
            except Exception as e: log("  %s keycount fail %s"%(tag,e))
            for f in [0,END//2,END]:   # 클립 범위 안에서만 (하드코딩 181은 strafe 잔재 → Loop서 throw+롤백)
                try:
                    fl=gp(es,"foot_l",f); pe=gp(es,"pelvis",f)
                    log("  %s f%-3d foot_l=%s pelvis=%s"%(tag,f,fl.round(1).tolist(),pe.round(1).tolist()))
                except Exception as e: log("  %s f%d read fail %s"%(tag,f,e))
        rb("PRE-AI ")
        # interpolation policy (ai-inbetweening-loop-harvest-plan): lower=AI+IK, upper=Clamped Bezier+FK
        AI=csc.layers.layer.Interpolation.AI
        try: BEZ=csc.layers.layer.Interpolation.CLAMPED_BEZIER
        except Exception:
            try: BEZ=csc.layers.layer.Interpolation.BEZIER
            except Exception: BEZ=None
        try: IK=csc.layers.layer.IkFk.IK; FK=csc.layers.layer.IkFk.FK
        except Exception: IK=FK=None
        def set_interp(lid,interp,ikfk):
            n=0
            for spos in sorted(list(lv.layer(lid).sections.keys())):
                def chg(section,_i=interp,_k=ikfk):
                    section.interval.interpolation=_i
                    if _k is not None: section.interval.common.ik_fk=_k
                try: le.change_section(spos,lid,chg); n+=1
                except Exception: pass
            return n
        changed=0
        UPPER_INTERP = AI if _os.environ.get("UPPER_AI","0")=="1" else BEZ  # 상체 보간: AI(민트) or Clamped Bezier
        if APPLY_AI:
            for lid in anim_lids: changed+=set_interp(lid,AI,IK)
            if UPPER_INTERP is not None:
                for lid in upper_lids: changed+=set_interp(lid,UPPER_INTERP,FK)
        _ui = "AI(민트)" if UPPER_INTERP is AI else ("CLAMPED_BEZIER" if BEZ else "skip")
        log("interp: lower=AI(IK) upper=%s(FK) sections=%d frames_count=%d"%(_ui,changed,lv.frames_count()))
        # FINAL sizing AFTER keys placed (else keys beyond size get truncated on save)
        try: le.normalize_sections(es.unwrap())
        except Exception as e: log("final norm %s"%e)
        try: model.fit_animation_size_by_layers()
        except Exception as e: log("final fit %s"%e)
        try:
            bd=aps.animation_boundary(); bd.first_frame=0; bd.last_frame=END
            bd.first_visible_frame=0; bd.last_visible_frame=END
        except Exception as e: log("final bd %s"%e)
        rb("POST-FIT")
    py.edit("e2e v2",cb)
    sr=dsm.save_current_scene()
    log("save=%s hash_changed=%s size=%d"%(sr,h0!=md5(OUT),os.path.getsize(OUT)))
    log("DONE")
except Exception:
    log("FAILED"); log(traceback.format_exc())
