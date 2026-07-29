---
name: casc-to-ue-import
description: "Cascadeur .casc를 UE AnimSequence로 임포트. pelvis/COM에서 루트모션 bake(PathAware·signed projection) → FBX export → UE 임포트 → finalize(root motion flag·head/neck 고정·rhythmB 상체 스무딩·delta 검증). locomotion/upperpose 분기. strafe/walk/run loop 결과물 마감에 사용."
---

# Cascadeur → UE AnimSequence 임포트 (Phase 3)

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈 트랙의 도구. 트랙 구분: [docs/cascadeur-rnd-tracks.md](../../../docs/cascadeur-rnd-tracks.md)

Cascadeur에서 만든 `.casc`를 UE AnimSequence로 들여오는 단계. 루트모션 bake → FBX export → UE 임포트 → 후처리(finalize)까지.

> 파이프라인: ① `ue-trajectory-extract` → ② `trajectory-to-casc` → **③ 이 스킬(UE 임포트)**.

## When to Use

- Cascadeur `.casc` 로코모션을 UE AnimSequence로 마감할 때
- 루트모션 bake가 필요한 locomotion(walk/run/strafe loop)
- 루트모션 없는 upperpose/combat overlay 임포트
- 손목/검 떨림 등 UE 구운 트랙 후처리(rhythmB)

## When NOT to Use

- CASC 생성 자체 → `trajectory-to-casc`
- trajectory 추출 → `ue-trajectory-extract`
- 일반 UE 에셋 임포트/자동화 → `ue5-python-editor-scripting`
- 바이너리 자산 버전관리/LFS → `ue5-version-control`

## 핵심 개념 — locomotion vs upperpose 분기

| | locomotion (walk/run/strafe) | upperpose/combat overlay |
|---|---|---|
| 루트모션 bake | **함** (pelvis→root) | **안 함** (direct joints export) |
| export | `bake_root_motion_from_pelvis.py` | `export_casc_to_fbx_joints.py` |
| UE `EnableRootMotion` | `false` (capsule-relative, GASP) | `false` (overlay) |
| pelvis delta | 작음 (root가 이동) | ~0 (전진이 root에) |

> 분기 기준은 **최종 UE 경로**: `Locomotion/Walk·Run`·`LoopedRM/` → locomotion / `UpperPose`·`CombatLocomotion/` → upperpose. 파일명 키워드 아님.

## 절차

1. **타입 결정** — locomotion(루트모션 bake) vs upperpose(direct export).
2. **루트모션 bake** (Cascadeur) — `bake_root_motion_from_pelvis.py`. PathAware, IncludeZ=0, Sway=0, signed projection(strafe 왕복). upperpose는 이 단계 skip.
3. **FBX export** — bake가 FBX까지 내보냄. (또는 upperpose는 `export_casc_to_fbx_joints.py`)
4. **UE 임포트** — skeleton `SK_Ho_Body_Final`, physics asset 없음, bone names 매칭. (UE 에디터 수동 또는 UELLMToolkit MCP)
5. **finalize** (UE) — `finalize_imported_anim_sequence.py`: root motion flag + head/neck 프레임0 고정 + rhythmB 상체 스무딩 + root/pelvis delta 검증.
6. **Persona 검증** — 미끄럼/플로팅 없음, 발 접지, 루프 이음새, head/neck 안정, 의도대로 보임.

> 통합 진입점: `Scripts/Cascadeur/Automation/run_cascadeur_to_ue_anim_pipeline.ps1` (bake+export+import+finalize).

## 코어 코드

### 루트모션 bake 설정 (Cascadeur — `bake_root_motion_from_pelvis.py`)
```text
NAVI_CASCADEUR_INPUT_CASC            # 입력 .casc
NAVI_CASCADEUR_OUTPUT_FBX            # 출력 FBX
NAVI_CASCADEUR_START_FRAME / _END_FRAME
NAVI_CASCADEUR_MOTION_SOURCE_NAME = "pelvis"   # 표준. 복잡 경로는 "Center of mass"
NAVI_CASCADEUR_BAKE_PATH_MODE     = "PathAware"  # 직선/곡선 자동
NAVI_CASCADEUR_INCLUDE_Z          = "0"          # 루트에 Z 안 넣음 (지면 보행)
NAVI_CASCADEUR_INCLUDE_LATERAL_SWAY = "0"        # pelvis 좌우 흔들림은 루트 아님 → pelvis에 남김
NAVI_CASCADEUR_MONOTONIC_PROGRESS = "0"          # 부호 있는 투영(strafe 왕복 보존). 1=전진-only 레거시(금지)
NAVI_CASCADEUR_PATH_KEY_FRAMES    = "0,<mid>,<end>"  # 곡선 path 키 (trajectorySegments 에서)
```
- **PathAware:** 직선 path(키 2개)=전진축 투영, 곡선(키 3+)=KeySpline 곡선 투영. lateral sway는 루트에서 빼 pelvis에 남기고, root Z=0.
- **strafe/pivot은 `MONOTONIC_PROGRESS=0`(기본 부호 투영) 필수** — 좌→중→우→중 같은 왕복 path를 올바로 누적(net 0 포함). `1`(레거시 단조증가)은 방향 반전 없는 순수 전진 전용.
- 실행: `cascadeur.exe --run-python-code "exec(open(r'...bake_root_motion_from_pelvis.py', encoding='utf-8').read())"`.

### finalize — head/neck 프레임-0 고정 (UE — `finalize_imported_anim_sequence.py`)
```python
import unreal
HEAD_NECK_BONES = ["neck_01", "neck_02", "head"]   # MetaHuman head/neck 백방향 발산 방지
controller = anim.controller
num = unreal.AnimationLibrary.get_num_frames(anim)
for bone_name in HEAD_NECK_BONES:
    bone = unreal.Name(bone_name)
    if not unreal.AnimationLibrary.does_bone_name_exist(anim, bone): continue
    base = unreal.AnimationLibrary.get_bone_pose_for_frame(anim, bone, 0, False)
    base_rot = base.rotation
    pos_keys, rot_keys, scale_keys = [], [], []
    for f in range(num):
        p = unreal.AnimationLibrary.get_bone_pose_for_frame(anim, bone, f, False)
        pos_keys.append(p.translation); rot_keys.append(base_rot); scale_keys.append(p.scale3d)  # 회전만 frame-0 고정
    controller.open_bracket(f"Stabilize {bone_name}")
    try: controller.set_bone_track_keys(bone, pos_keys, rot_keys, scale_keys, True)
    finally: controller.close_bracket()
```
> head/neck 안정화는 **Cascadeur가 아니라 UE 임포트 후**에 한다 (casc 단계 고정은 rig/root track 손상).

### finalize — rhythmB 상체 스무딩 (UE 구운 트랙)
```python
# 손목/검 떨림 = 몸(root/pelvis/spine) "위치 jerk"가 든 팔을 흔드는 것 (팔 자체 아님).
# Cascadeur에선 못 고침(IK hand가 rig 재계산) → UE 구운 트랙을 이동평균 스무딩.
SMOOTH_W_ARM   = 12   # 팔 회전 강하게  (clavicle~hand + weapon_l/r + arm twists)
SMOOTH_W_SPINE = 4    # 척추 회전 적당히 (pelvis, spine_01~05 — sway 리듬 보존)
SMOOTH_W_POS   = 4    # 위치 적당히     (root/pelvis/spine/clavicle/arm — body jerk 제거, bob 보존)

def smooth_quats(quats, w):                 # window 이동평균 (헤미스피어 정렬 후 평균+정규화)
    a = [list(q) for q in quats]
    for i in range(1, len(a)):
        if sum(a[i][k]*a[i-1][k] for k in range(4)) < 0: a[i] = [-c for c in a[i]]
    out = []
    for i in range(len(a)):
        lo, hi = max(0,i-w), min(len(a), i+w+1)
        m = [sum(a[j][k] for j in range(lo,hi))/(hi-lo) for k in range(4)]
        n = (sum(c*c for c in m))**0.5 or 1.0
        out.append(unreal.Quat(*[c/n for c in m]))
    return out
```
> **rhythmB의 핵심:** 강도를 다르게 — 팔 회전 강(W12), 척추 회전·위치 중(W4). 척추를 약하게 둬서 **걷기 sway/bob 리듬은 살리고 고주파 jerk만 깎는다.** (강하게 밀면 리듬까지 죽음 — `trajectory-to-casc`의 상체 끄덕 실패 노트 참고.)

### finalize — root/pelvis delta 검증
```python
def inspect(anim, bone):                     # 시작↔끝 변위 = bake 의도 확인
    L = anim.get_play_length()
    s = unreal.AnimationLibrary.get_bone_pose_for_time(anim, bone, 0.0, False).translation
    e = unreal.AnimationLibrary.get_bone_pose_for_time(anim, bone, L, False).translation
    d = e - s; unreal.log(f"[Finalize] {bone}: delta=(x={d.x:.3f},y={d.y:.3f},z={d.z:.3f})")
# locomotion: root delta=이동거리/방향, pelvis delta 작음(loop면 <1cm)
# upperpose : root delta=전진 전부,   pelvis delta ~0 (포즈에 남음)
```

## UE 임포트 설정

- **skeleton:** `/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final` (Ho 표준), preview mesh `SKM_Ho_Body_Final`
- **physics asset:** 생성 안 함
- **bone names:** 매칭 (Cascadeur가 본 이름으로 export)
- **EnableRootMotion:** locomotion/upperpose 둘 다 기본 `false` (특수 루트모션 소비 능력만 예외)

## 검증된 규칙 / gotcha

- **분기는 최종 UE 경로로** (파일명 아님). locomotion=루트bake, upperpose=direct export.
- **strafe는 signed projection(`MONOTONIC_PROGRESS=0`) 필수.** 레거시 단조증가는 방향 반전 버그.
- **루트 `IncludeZ=0`, `IncludeLateralSway=0`** — Z·좌우흔들림은 pelvis/pose에 남긴다.
- **head/neck 안정화는 UE 임포트 후** (casc 단계 금지 — `rig_not_a_dag`·root track 손상).
- **`EnableRootMotion` 기본 false** — Persona가 capsule-relative로 미리보기. 게임 루트모션 소비가 명시적으로 필요할 때만 true.
- **rhythmB는 강도 차등** — 팔 강, 척추·위치 중(리듬 보존). 균일하게 세게 밀지 말 것.
- 수치(delta) 통과 ≠ 비주얼 통과 — Persona 육안 검사 필수.

## 스크립트 (전부 승격됨 — `Scripts/Cascadeur/Automation/`)

| 용도 | 경로 |
|---|---|
| 루트모션 bake (pelvis→root, FBX) | `bake_root_motion_from_pelvis.py` |
| upperpose direct joints export | `export_casc_to_fbx_joints.py` |
| finalize (root flag·head/neck·rhythmB·delta) | `finalize_imported_anim_sequence.py` |
| 통합 진입점 (bake+export+import+finalize) | `run_cascadeur_to_ue_anim_pipeline.ps1` |

## Checklist

- [ ] 타입 분기 맞나 (최종 UE 경로 기준 locomotion/upperpose)?
- [ ] (locomotion) bake `PathAware`·`IncludeZ=0`·`Sway=0`·`MONOTONIC_PROGRESS=0`?
- [ ] UE 임포트 skeleton `SK_Ho_Body_Final`, physics 없음?
- [ ] finalize: `EnableRootMotion` 의도대로 + head/neck 프레임0 고정?
- [ ] rhythmB 상체 스무딩 강도 차등(팔 W12 / 척추·위치 W4)?
- [ ] root/pelvis delta 로그가 bake 의도와 일치 (loop면 pelvis <1cm)?
- [ ] Persona 육안 — 미끄럼/플로팅/이음새/head 안정?
