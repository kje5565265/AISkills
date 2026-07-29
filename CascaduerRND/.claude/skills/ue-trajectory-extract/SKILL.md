---
name: ue-trajectory-extract
description: "UE AnimSequence에서 rich-pose(trajectory + 전신 관절 world 위치/회전)를 unreal Python으로 추출해 *.pose-rich.json 저장. 프레임별 본을 component-space 샘플링. Cascadeur 가이드포즈 생성(trajectory-to-casc)의 입력 준비에 사용."
---

# UE AnimSequence → rich-pose 추출 (Phase 1)

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈 트랙의 도구. 트랙 구분: [docs/cascadeur-rnd-tracks.md](../../../docs/cascadeur-rnd-tracks.md)

UE AnimSequence에서 **프레임별 전신 관절의 world 위치/회전 + trajectory**를 뽑아 `*.pose-rich.json`으로 저장하는 단계. 이게 Cascadeur 가이드포즈 생성(②)의 입력이다.

> 파이프라인: **① 이 스킬(rich-pose 추출)** → ② `trajectory-to-casc`(CASC 생성) → ③ `casc-to-ue-import`(UE 임포트).

## When to Use

- GASP/UE 로코모션 AnimSequence를 Cascadeur 재생성의 입력으로 준비할 때
- strafe(좌/우)·walk·run·방향 모션의 관절 위치·trajectory가 필요할 때
- UE 에디터에서 `unreal` Python으로 시퀀스를 샘플링할 때

## When NOT to Use

- rich-pose로 CASC 생성 → `trajectory-to-casc`
- CASC를 UE로 임포트 → `casc-to-ue-import`
- 일반 UE 에셋 자동화(임포트/배치 등) → `ue5-python-editor-scripting`

## 핵심 개념

- **rich-pose = 프레임별 본의 component(world)-space 위치 + 회전(quat) + yaw.** Cascadeur가 world 다리 배치·COM 전진·발 레시피에 이 값을 그대로 쓴다.
- UE 에디터 안에서 `unreal` Python으로 실행한다 (게임 런타임 아님, 에디터 타임).
- **프레임 번호 = 출처 표시일 뿐, 가이드포즈 타이밍이 아니다.** 타이밍은 ②의 적응형 키 선택이 정한다.

## 절차

1. **UE 에디터 실행 + Python 가능 상태 확인** (UELLMToolkit MCP를 쓰면 `.ue-llm-toolkit-status.json`에서 실제 포트를 읽는다 — 3000 고정 아님).
2. **env 설정:** `NAVI_ANIMSEQUENCE_PATH`(소스 시퀀스 `/Game/...`), `NAVI_POSE_RICH_OUTPUT_DIR`(기본 `UE_Sequence_Trajectory_Rich`).
3. **UE Python으로 스크립트 실행** (에디터 Python 콘솔 또는 MCP `execute_script`).
4. **출력 검증** `<AssetName>.pose-rich.json` — `summary.sampledBones`에 pelvis·root·다리(thigh/calf/foot/ball)가 다 있는지, `missingBones` 비었는지, `frameCount`/`frameRate` 맞는지.

## 코어 코드 (재현용 — UE Python)

> `unreal` 모듈 기준. env: `NAVI_ANIMSEQUENCE_PATH`, `NAVI_POSE_RICH_OUTPUT_DIR`.

```python
import unreal, os, json

ASSET_PATH = os.environ["NAVI_ANIMSEQUENCE_PATH"]
OUTPUT_DIR = os.environ.get("NAVI_POSE_RICH_OUTPUT_DIR", r"C:\UE5\AnimAutomation\UE_Sequence_Trajectory_Rich")

# 샘플할 본: 다리 + 발/발가락(발 레시피용) + 상체/팔(전투 자세) + root/pelvis(trajectory)
PRIMARY_BONES = ("root","pelvis","spine_01","spine_02","spine_03","neck_01","head",
                 "clavicle_l","upperarm_l","lowerarm_l","hand_l","clavicle_r","upperarm_r","lowerarm_r","hand_r",
                 "thigh_l","calf_l","foot_l","ball_l","thigh_r","calf_r","foot_r","ball_r",
                 "bigtoe_01_l","bigtoe_02_l","bigtoe_01_r","bigtoe_02_r")

def make_pose_options():
    o = unreal.AnimPoseEvaluationOptions()
    o.evaluation_type = unreal.AnimDataEvalType.RAW          # 압축 전 raw 포즈
    o.extract_root_motion = False
    o.incorporate_root_motion_into_pose = True               # 루트모션을 포즈에 합쳐 world 위치 그대로
    return o

def sample_component_transform(anim, pose, bone):            # local 변환을 root 까지 누적 = component(world)
    t = unreal.Transform()
    path = unreal.AnimationLibrary.find_bone_path_to_root(anim, bone)
    for b in reversed([str(x) for x in path]):
        lt = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.LOCAL)
        t = unreal.MathLibrary.compose_transforms(lt, t)
    return t

anim = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
n = int(anim.get_editor_property("number_of_sampled_keys"))
play = float(anim.get_play_length()); fr = (n - 1) / play
opts = make_pose_options()

samples = []
for f in range(n):
    time_v = play if f == n - 1 else f / fr
    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, time_v, opts)
    bones = {}
    for b in PRIMARY_BONES:
        tf = sample_component_transform(anim, pose, b)
        loc, q = tf.translation, tf.rotation
        bones[b] = {
            "position": [round(loc.x,6), round(loc.y,6), round(loc.z,6)],
            "rotation": [round(q.x,6), round(q.y,6), round(q.z,6), round(q.w,6)],  # world quat — 발/발가락 roll·pitch 복원에 필수
        }
    samples.append({"frame": f, "time": round(time_v,9), "bones": bones})

name = ASSET_PATH.rstrip("/").split("/")[-1].split(".")[0]
out = os.path.join(OUTPUT_DIR, name + ".pose-rich.json")
os.makedirs(OUTPUT_DIR, exist_ok=True)
with open(out, "w", encoding="utf-8") as h:
    json.dump({"sourceAssetPath": ASSET_PATH, "samples": samples}, h, ensure_ascii=False, indent=2)
unreal.log(f"[PoseRich] wrote {out}")
```

## 검증된 규칙 / gotcha

- **eval = `AnimDataEvalType.RAW`**, `extract_root_motion=False`, `incorporate_root_motion_into_pose=True`.
- **component(world)-space 회전 `[x,y,z,w]` 필수** — yaw만으론 발/발가락 roll·pitch를 복원 못 한다 (2026-06-19 추가).
- 본 world 변환 = local 변환을 `find_bone_path_to_root` 체인 따라 `compose_transforms`로 누적.
- **프레임 번호 ≠ 가이드포즈 타이밍** (출처 표시일 뿐).
- 본이 스켈레톤에 없으면 `missingBones`에 기록되고 skip — 출력에서 꼭 확인.

## 스크립트

| 용도 | 경로 | 상태 |
|---|---|---|
| rich-pose 샘플러 (UE Python) | `Scripts/Cascadeur/Automation/extract_animsequence_pose_rich.py` | **승격됨 (공용)** · 코어는 위 "코어 코드"에도 내장 |
| (구) trajectory/footPhase/directionMode 메타데이터 | `Content/Python/analyze_animsequence_motion_metadata.py` | UE 프로젝트측 |

> rich-pose가 현재 주력 입력이다. (구) motion-analysis는 footPhase/directionMode 메타데이터가 따로 필요할 때만.

## Checklist

- [ ] `NAVI_ANIMSEQUENCE_PATH` / `NAVI_POSE_RICH_OUTPUT_DIR` 설정?
- [ ] eval RAW + `incorporate_root_motion_into_pose=True`?
- [ ] 출력 `summary.missingBones` 비었는가 (다리·pelvis·root 다 샘플됐는가)?
- [ ] 회전이 world quat `[x,y,z,w]`로 들어갔는가 (yaw만 아님)?
- [ ] `frameCount`/`frameRate`가 원본 시퀀스와 일치?
