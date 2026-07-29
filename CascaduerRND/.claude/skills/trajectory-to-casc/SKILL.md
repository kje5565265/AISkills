---
name: trajectory-to-casc
description: "trajectory(rich-pose/motion-analysis) 기준으로 Cascadeur 로코모션 애니메이션 생성. AI가 적응형 키프레임에 가이드포즈를 직접 배치하고 COM 전진·팔검 IK·상체 고정·전부 AI 인비트윈으로 완성. strafe/walk/run loop·방향 변형 등 GASP 기반 로코모션 생성에 사용."
---

# Trajectory → Cascadeur 가이드포즈 애니메이션 (Phase 2)

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈 트랙의 도구. 트랙 구분: [docs/cascadeur-rnd-tracks.md](../../../docs/cascadeur-rnd-tracks.md)

UE에서 뽑은 trajectory/rich-pose를 입력으로, **AI(나)가 가이드포즈를 적응형 키프레임에 직접 배치**해서 Cascadeur 로코모션 애니메이션을 만드는 단계다. strafe·정면걷기 loop(Loop_F)·방향 변형 모두 **같은 방식**을 쓴다.

> 파이프라인 위치: ① `ue-trajectory-extract`(trajectory 뽑기) → **② 이 스킬(CASC 생성)** → ③ `casc-to-ue-import`(UE 임포트).

## When to Use

- UE trajectory/rich-pose에서 Cascadeur 로코모션 `.casc`를 생성할 때
- strafe(좌/우), 정면 걷기 loop, walk/run, 방향 변형(LL/RR/redirect) 생성
- GASP 원본 모션을 전투 상체(검 자세) 얹은 형태로 재생성

## When NOT to Use

- trajectory 추출 자체 → `ue-trajectory-extract`
- `.casc`를 UE로 임포트/루트모션 bake → `casc-to-ue-import`
- 손 떨림 등 UE 임포트 후 후처리 → UE 트랙 스무딩(별도)
- 포즈 라이브러리 수확/적재 → PoseDatabase 트랙

## 핵심 개념 — 이 방식의 정체

**고정 알고리즘이 아니라 AI 판단이다.** trajectory 분석(발 위상·방향·키프레임 후보)을 읽고, **필요한 가이드포즈를 적절한 키프레임에 직접 배치**한다. AI 인비트윈은 그 사이를 메우는 도구일 뿐, 나쁜 가이드 배치를 정상 모션으로 만들어주지 않는다.

- **입력 = rich-pose**: GASP 원본 AnimSequence에서 수확한 관절 world 위치/회전 + trajectory (`UE_Sequence_Trajectory_Rich/*.pose-rich.json`).
- **base = `private_defaultFiles/Ho_BasePose_Final_002.casc`** 복사본 (새 리깅 금지).
- 같은 방법을 strafe(`make_strafe_e2e_*`)와 Loop_F(`make_loop_e2e_sparse.py`)에 동일 적용했다.

## 절차

### 1. rich-pose 준비 (입력)
- `ue-trajectory-extract`로 뽑은 `*.pose-rich.json`을 입력으로 받는다 (GASP 관절 위치/회전 + COM/pelvis trajectory).
- base `.casc`를 작업 사본으로 복사.

### 2. 적응형 가이드 키프레임 선택 (greedy)
- 시작/끝 프레임을 키로 두고, **현재 키들의 선형보간 대비 실제 본 모션의 편차가 최대인 프레임**에 키를 추가한다.
- 중단 조건: 최대 편차 **< 2cm** 또는 `KEY_BUDGET`(기본 24) 도달.
- feature = `[다리 모양(foot/calf/thigh × L/R) + pelvis 상대위치, travel_delta]`.
- 결과: 콘택트당 ~1키 수준의 **sparse key** (랭크 헌법: 평균 간격 ≥30f 권장). 모든 프레임 키 금지.

### 3. 가이드포즈 배치 (pure skeleton, 각 키프레임)
- **발(foot recipe): 위치 = GASP world-space, 관절 = base.** (위치만 GASP에서 가져오고 발목/발가락 관절은 base 자세)
- **다리(thigh/calf):** pelvis 상대로 GASP 다리 모양에 맞춤 (world-space 배치).
- **상체(spine/neck/head): frame-0 전투 자세로 고정** — 다리 리듬을 따라가지 않는다. 키프레임마다 상체 레이어 전체에 키를 박아 유지.
- **팔(clavicle~hand) + `Weapon_*` 컨트롤러: IK.** 두 손이 칼에 붙어 같이 움직여야 검이 안 떤다. `SM_Katana` 메시는 **FK**.
- **제외:** root, `Center of mass`(다음 단계), `ik_*`/`fk_*`/rig/helper, mesh/scale 채널.

### 4. COM 전진 (trajectory)
- `Center of mass` 위치를 매 프레임 GASP 전진 trajectory로 설정 (좌표변환: UE world → Casc).
- 각 프레임 set 후 **`run_update`로 solver 전파** 필수 (안 하면 전진이 포즈에 반영 안 됨).
- COM이 이동을 책임진다. pelvis는 이동 컨트롤러가 아니다(포즈 요소).

### 5. AI 인비트윈
- 키 사이를 **전부 AI 보간**(`csc.layers.layer.Interpolation.AI`)으로 채운다. 하체=AI+IK, 상체=AI 또는 Clamped Bezier+FK.
- **`ml.editable_animation.run(scene)` 금지** — sparse section을 폭증시킨다. 기존 interval의 interpolation만 바꾼다.

### 6. AutoPhysics (옵션, 최종 settle)
- 발 접지·무게중심 물리 정착용. **나쁜 가이드포즈를 고쳐주지 않는다**(garbage in = garbage out).
- **라이브 인터랙티브 GUI 콘솔에서만 동작한다.** 헤드리스/배치(`--run-script`)는 비동기 `call_action` 이벤트 루프를 못 돌려 안 됨. 동기 API 없음.

### 7. 검증 + 저장
- loop seam(loop 자산만): **pelvis delta < 1cm, foot ≤ 0.5cm, frame간 변위 ≤ 인접평균×2**.
- 발 미끄럼 없음, 모션이 의도대로 읽힘(strafe면 측면 보행으로 보임). **수치 통과 ≠ 비주얼 통과** — 반드시 뷰포트 육안 검사.
- `.casc` 저장. (저장 파일이 GUI에 열려있으면 저장이 조용히 실패하니 닫고 빌드.)

## 코어 코드 (재현용 — `Local/` R&D 스크립트가 사라져도 이걸로 복원)

> 출처: `make_loop_e2e_sparse.py` / `make_strafe_e2e_v5.py` (동일 계열). 로깅·env 플러밍 생략한 핵심만.
> 컨텍스트: `es`=edit state(`es.me/lv/le.unwrap()`), `om={name:obj}`, `TransformUpdate=pycsc.TransformUpdate`,
> `by_frame`=rich-pose 샘플(`{frame:{bone:{position,rotation}}}`), `pel0`=frame0 pelvis, `model=es.me.unwrap()`,
> `layer_id(node)=es.lv.unwrap().layer_id_by_obj_id(node.raw_id)`.

### ① 좌표 변환 (UE world → Cascadeur world)
```python
import numpy as np
P = np.array([[1.0,0,0],[0,0,1.0],[0,1.0,0]])          # 축 스왑 행렬
def M(p): return np.array([p[0], p[2], p[1]])           # UE(x,y,z) -> Casc (idx1=up, idx2=fwd, idx0=side)
def foot_frame(foot, ball, bigtoe):                     # 발 로컬 좌표계 (rigid helper 이동용)
    x = ball - foot; x /= np.linalg.norm(x) + 1e-9
    n = np.cross(x, bigtoe - foot); n /= np.linalg.norm(n) + 1e-9
    return np.column_stack([x, np.cross(n, x), n])
# 회전: Rc = P @ quat_to_mat(ue_quat) @ P  ->  csc.math.Rotation.from_quaternion(Quaternion(w,x,y,z))
```

### ② 적응형 키 선택 (greedy: 선형보간 편차 max 프레임에 키 추가, <2cm 중단)
```python
KEY_BUDGET = 24
LEGS = ["foot_l","foot_r","calf_l","calf_r","thigh_l","thigh_r"]
def coff(b, bone):                                      # pelvis 상대 다리 모양 (Casc)
    p = b[bone]["position"]; pe = b["pelvis"]["position"]
    return M([p[i]-pe[i] for i in range(3)])
def feat(f):
    b = by_frame[f]
    v = [coff(b, n) for n in LEGS]                                      # 다리 모양 (L/R foot·calf·thigh)
    v.append(M([b["pelvis"]["position"][i]-pel0[i] for i in range(3)])) # 전진량
    return np.concatenate(v)
F = {f: feat(f) for f in frames}
keys = {frames[0], frames[-1]}
while len(keys) < KEY_BUDGET:
    ks = sorted(keys); best, bestd = None, -1
    for i in range(len(ks)-1):
        a, c = ks[i], ks[i+1]
        for f in range(a+1, c):
            t = (f-a)/(c-a); interp = F[a]*(1-t) + F[c]*t
            dev = float(np.linalg.norm(F[f]-interp))
            if dev > bestd: bestd, best = dev, f
    if best is None or bestd < 2.0: break               # 편차 <2cm 면 중단 (콘택트당 ~1키)
    keys.add(best)
KEY = sorted(keys)                                      # Loop_F 처럼 KEY 를 수동 지정해 override 도 가능
```

### ③ 하체/상체 레이어 분리 — 전투 상체 frame-0 고정
```python
LOWER_KW = ["thigh","calf","foot","ball","toe","knee","shin","heel"]
anim_objs = [om[n] for n in om if any(k in n.lower() for k in LOWER_KW)] + [com_obj]
anim_lids = {layer_id(TransformUpdate(o, es)) for o in anim_objs}   # 하체 + COM = 애니메이트
upper_lids = set(lv.all_layer_ids()) - anim_lids                    # 팔/손/척추/머리/무기/pelvis = frame-0 고정
KEYSET = set(KEY)
for lid in anim_lids:                                   # 하체+COM: KEY 프레임만 남김
    for f in sorted(lv.layer(lid).key_frame_indices()):
        if f not in KEYSET: le.unset_section(f, lid)
for lid in upper_lids:                                  # 상체: frame 0 만 남김 (전투 자세 hold)
    for f in sorted(lv.layer(lid).key_frame_indices()):
        if f != 0: le.unset_section(f, lid)
le.normalize_sections(es.unwrap())
```

### ④ 가이드포즈 배치 — world 다리 + 발 레시피 (위치 GASP / 관절 base)
```python
def set_pt(model, es, name, target, frame, ids):        # global 위치 강제 + 키
    if name not in om: return
    node = TransformUpdate(om[name], es)
    if node.global_pos_data is None: return
    model.data_editor().set_data_value(node.global_pos_data.raw_id, frame, np.array(target, np.float32))
    model.layers_editor().set_fixed_interpolation_or_key_if_need(layer_id(node), frame, True)
    ids.add(node.global_pos_data.raw_id)

O = base_pelvis - M(pel0)                               # GASP world -> base world anchor (rest=frame0 helper 위치 캐시)
for KF in KEY:
    b = by_frame[KF]; ids = set()
    for side in ["l","r"]:                              # 다리 MainPoint 를 GASP world 위치로
        for jb, ctrl in [("thigh","thigh_MainPoint"),("calf","calf_MainPoint"),
                         ("foot","foot_MainPoint"),("ball","ball_MainPoint")]:
            set_pt(model, es, f"{ctrl}_{side}", M(b[f"{jb}_{side}"]["position"]) + O, KF, ids)
    for side in ["l","r"]:                              # 발 rigid helper: foot_frame 회전으로 base 발 모양 이동
        f0, b0, t0 = rest[f"foot_MainPoint_{side}"], rest[f"ball_MainPoint_{side}"], rest[f"bigtoe_01_{side}"]
        fT = M(b[f"foot_{side}"]["position"])+O; bT = M(b[f"ball_{side}"]["position"])+O; tT = M(b[f"bigtoe_01_{side}"]["position"])+O
        R = foot_frame(fT, bT, tT) @ foot_frame(f0, b0, t0).T          # FOOTFIX: 발가락은 base 유지(직진)
        for name in [f"ball_DirectionPoint_{side}", f"ball_AdditionalPoint_{side}", f"foot_Self0Point_{side}"]:
            if name in rest: set_pt(model, es, name, fT + R@(rest[name]-f0), KF, ids)
    es.su.handle.run_update(ids, KF)                    # solver 전파 (autoposing 이 위치에서 발 회전 resolve)
```

### ⑤ COM 전진 (trajectory)
```python
for KF in KEY:
    pelvis_w = by_frame[KF]["pelvis"]["position"]
    com_t = com_base + M([pelvis_w[i] - pel0[i] for i in range(3)])    # GASP 전진량을 COM 로컬에
    model.data_editor().set_data_value(com_pos.raw_id, KF, np.array(com_t, np.float32))
    model.layers_editor().set_fixed_interpolation_or_key_if_need(com_lid, KF, True)
    es.su.handle.run_update({com_pos.raw_id}, KF)       # 필수 — 안 하면 전진이 포즈에 반영 안 됨
# (STRIDE env 로 전진축 idx2 를 frame-0 기준 압축 가능: com_t[2]=com_base[2]+STRIDE*(com_t[2]-com_base[2]))
```

### ⑥ 보간 (전부 AI) + 검 안정 IK
```python
AI = csc.layers.layer.Interpolation.AI
IK, FK = csc.layers.layer.IkFk.IK, csc.layers.layer.IkFk.FK
def set_interp(lid, interp, ikfk):
    for spos in sorted(lv.layer(lid).sections.keys()):
        def chg(s, _i=interp, _k=ikfk): s.interval.interpolation = _i; s.interval.common.ik_fk = _k
        le.change_section(spos, lid, chg)
for lid in anim_lids:  set_interp(lid, AI, IK)          # 하체 + COM = AI + IK
for lid in upper_lids: set_interp(lid, AI, FK)          # 상체 = AI + FK
# 검 안정(별도 refine 패스, set_all_ai_v7ff.py): 팔(clavicle~hand)+Weapon_* = IK (두 손이 칼에 붙어 검 안정).
ARM_WEAPON = ["clavicle","upperarm","lowerarm","hand","weapon"]
for name, o in om.items():                              # SM_Katana 메시는 제외(FK 유지)
    if any(k in name.lower() for k in ARM_WEAPON) and "katana" not in name.lower():
        lid = layer_id(TransformUpdate(o, es))
        if lid in upper_lids: set_interp(lid, AI, IK)
# 금지: ml.editable_animation.run(scene)  ->  sparse section 폭증 (interval interpolation 만 바꿀 것)
```

## Cascadeur 실행

- 헤드리스 빌드/측정: `cascadeur.exe --run-python-code "exec(open(r'<script>', encoding='utf-8').read())"` (끝나면 프로세스 종료).
- GUI 육안 검사: `Start-Process -FilePath "<cascadeur.exe>" -ArgumentList '"<casc 절대경로>"'`.
- exe 경로는 PC마다 다름 → `AGENTS.local.md` (기본 `C:\Program Files\Cascadeur\cascadeur.exe`).

## 검증된 규칙 / Gotcha

- **발 레시피:** 위치 GASP / 관절 base.
- **상체:** frame-0 전투 자세 고정 (다리 안 따라감).
- **팔·검 IK:** 팔 + `Weapon_*` = IK, `SM_Katana` 메시 = FK.
- **보간:** 전부 AI.
- **AutoPhysics:** GUI 전용.
- **키:** sparse 적응형 (편차 기준). 모든 프레임 키 금지, `editable_animation.run` 금지.
- **COM이 이동 담당**, pelvis는 포즈 요소.

## 알려진 미해결 (R&D — 아직 production 아님)

- **상체 끄덕(autoposing pelvis over-pitch):** dense 프레임에서 pelvis가 과하게 pitch해 상체/검집이 끄덕인다. **상체·검집을 가이드 보간값으로 강제·스무딩하는 접근은 폐기** — 자연 리듬과 over-pitch가 같은 신호에 엉켜있어 둘 다 죽는다. 상세: [[loop-f-no-upper-forcing-to-guides]], `docs/cascadeur-rnd-records/cascadeur-rnd-fail-notes.md` 2026-06-25. 방향: 소스(autoposing) 진폭 축소 또는 UE 트랙 gentle 스무딩(미검증).
- **strafe 비주얼 품질:** `make_strafe_e2e_v1~v5`, `create_procedural_strafe_lr_loop_*_v1~v10` 반복했으나 "strafe로 안 보임"이 sticking point. 방법·수치는 검증됐으나 결과물은 R&D.

## 스크립트

| 용도 | 경로 | 상태 |
|---|---|---|
| **빌더 (rich-pose → 로코모션)** | `Scripts/Cascadeur/Automation/create_cascadeur_locomotion_from_pose_rich.py` | **승격됨 (공용)** |
| **접지 후처리 (발 ground 보정)** | `Scripts/Cascadeur/Automation/ground_cascadeur_locomotion_feet.py` | **승격됨 (공용)** |
| **검증 (발/pelvis vs GASP 편차)** | `Scripts/Cascadeur/Automation/verify_cascadeur_locomotion.py` | **승격됨 (공용)** |
| 원본 R&D (이력) | `Local/Scripts/make_*_e2e_*.py` 등 | Local/ |
| 포즈 배치 plan 빌드 | `Scripts/Cascadeur/Automation/build_pose_placement_plan.py` | 승격됨 |
| COM/trajectory 키 주입 | `Scripts/Cascadeur/Automation/inject_trajectory_keys.py` | 승격됨 |
| 방향 변형 생성 | `Scripts/Cascadeur/Automation/create_direction_from_front_com.py` | 승격됨 |

> **빌더는 `Scripts/Cascadeur/`로 승격됨**(공용 이름, git 추적 = 영구 기록). 입력 `NAVI_POSE_RICH_JSON`(env)로 어떤 rich-pose든 재사용한다. 코어 로직은 위 "코어 코드"에도 내장. `APPLY_A` 상체 강제 블록은 실패 실험이라 기본 off (fail-notes 2026-06-25).

## Checklist

- [ ] base = `Ho_BasePose_Final_002.casc` 사본인가 (새 리깅 아님)?
- [ ] 키가 sparse 적응형인가 (모든 프레임 키 아님)?
- [ ] 발 = 위치 GASP / 관절 base?
- [ ] 상체 frame-0 고정, 팔·`Weapon_*` IK, `SM_Katana` FK?
- [ ] COM 전진 + `run_update` 전파?
- [ ] 보간 전부 AI (`editable_animation.run` 안 씀)?
- [ ] loop seam pelvis <1cm / foot ≤0.5cm + 뷰포트 육안 검사?
- [ ] 저장 파일이 GUI에 안 열려있는가?
