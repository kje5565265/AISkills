# Kimodo 걷기 → UE AnimSequence 파이프라인 히스토리 (2026-07-06)

> 첫 실증: NVIDIA Kimodo로 걷기 모션을 생성해 UE5 안에서 게임 캐릭터(Ho)용 AnimSequence까지 얹은 전체 과정.
> CLAUDE.md §7(재현 가능 기록) 준수. 프롬프트·제약·시드·게이트 통과/탈락·크래시 교훈 포함.

## TL;DR

`Kimodo(텍스트→모션) → BVH → bpy 스킨드 FBX → UE GUI 임포트(SOMA 스켈레톤) → IK 리타겟(SOMA→Ho MetaHuman 바디) → RTG_HoBody_first_walk_skinned_Anim(루트모션 ON)`

- **성공**: 걷기 1클립이 BP_Hero_Ho의 실제 바디 스켈레톤 위에 똑바로 서서 전진하는 애님으로 올라감. **CLAUDE.md §5.1 리타겟 게이트 통과.**
- **알려진 품질 이슈**: 발이 미끄러지며 "둥실둥실" 뜸. 원인 = Kimodo가 준 foot_contacts 미사용 + 스무딩된 루트 + FK 전용 리타겟. 프롬프트 문제 아님. → 후처리(발 고정/Cascadeur) 필요.

---

## 0. 환경 (실측)

| 항목 | 값 |
|---|---|
| GPU | NVIDIA RTX 5070 Ti, VRAM 16GB, **sm_120(Blackwell)** |
| 드라이버 | 581.57 / CUDA 13.0 런타임 |
| OS | Windows 11 |
| 메인 venv | `Local/venv` — Python 3.12.10 + **torch 2.11.0+cu128** |
| 변환 venv | `Local/venv311` — Python 3.11.9 + **bpy 5.0.1**(Blender 모듈) |
| Kimodo | 1.0.0 (`nv-tlabs/kimodo`, 코드 Apache 2.0) |
| UE | **5.7** (`C:\Program Files\Epic Games\UE_5.7`), 프로젝트 `Proto_NAVI` |
| UE 브리지 | UELLMToolkit 플러그인 HTTP `localhost:3000`, `Scripts/ue-tool.sh` |

### 게이트 판정 요약
- **sm_120(하드웨어)**: 통과. torch cu128 휠이 sm_120 네이티브 지원 → HY-Motion 때의 CPU 우회 문제 우회. `get_device_capability()==(12,0)`, GPU matmul 정상.
- **VRAM**: 조건부 통과. 풀GPU 생성 ~17GB 필요 > 16GB → **`TEXT_ENCODER_DEVICE=cpu` 필수**(텍스트 인코딩만 CPU, VRAM <3GB).
- **라이선스**: SOMA 변형 사용(상용 계열 NVIDIA Open Model License). SMPL-X는 비상용이라 배제.
- **HF 인증**: 텍스트 인코더가 gated **Llama 3 8B** 의존 → HF 계정(`hans-dontcry`) + Llama 승인 + Read 토큰 필요. 토큰은 `Local/hf_token.md`(git 미포함).

---

## 1. Kimodo 설치

```powershell
# torch 먼저 (sm_120)
Local/venv/Scripts/python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
# 네이티브 빌드 대비
Local/venv/Scripts/python -m pip install cmake ninja "numpy==1.26.4"
# Kimodo 코어 (MotionCorrection 네이티브 빌드는 스킵 — Docker 공식 방식)
$env:SKIP_MOTION_CORRECTION_IN_SETUP="1"
Local/venv/Scripts/python -m pip install "kimodo @ git+https://github.com/nv-tlabs/kimodo.git" --no-build-isolation
```

- 함정: kimodo `setup.py`가 MotionCorrection(발보정 C++)을 CMake로 빌드하려다 실패 → `SKIP_MOTION_CORRECTION_IN_SETUP=1`로 우회(Docker 공식도 동일). 발보정 필요해지면 나중에 별도 빌드.
- CLI 생성됨: `kimodo_gen`, `kimodo_demo`, `kimodo_convert`, `kimodo_textencoder`.

---

## 2. 모션 생성

```powershell
$env:TEXT_ENCODER_DEVICE="cpu"
$env:HF_HOME="C:\UE5\AISkills\KimodoRND\Local\hf_cache"
Local/venv/Scripts/kimodo_gen.exe "a person walks forward" `
  --model Kimodo-SOMA-RP-v1 --duration 2 --no-postprocess --bvh --seed 42 `
  --output Local/out/first_walk.npz
```

- **프롬프트**: `"a person walks forward"` · **모델**: `Kimodo-SOMA-RP-v1`(상용 가능 SOMA) · **duration** 2s · **seed** 42 · `--no-postprocess`(스킵한 MotionCorrection 의존 회피) · `--bvh`(SOMA는 BVH 익스포트 지원).
- 생성: GPU 확산 100스텝 ~2초(46 it/s). 텍스트 인코더(Llama 8B)는 CPU 로드.
- **출력** `Local/out/`:
  - `first_walk.npz` — 60프레임(=2s@30fps), **77관절 SOMA(somaskel77)**. keys: `local/global_rot_mats(60,77,3,3)`, `posed_joints(60,77,3)`, `root_positions`, **`smooth_root_pos`**(발미끄럼억제 루트), **`foot_contacts(60,6)`**, `global_root_heading`.
  - `first_walk.npz.bvh` — ROOT + 77 JOINT, 60프레임.
- 미리보기(참고): `tools`가 아닌 scratchpad 스크립트로 스틱피겨 GIF 렌더 → 똑바로 걷는 것 육안 확인.

---

## 3. FBX 브리지 (BVH → FBX)

UE는 BVH 네이티브 임포트 불가, `kimodo_convert`도 FBX 출력 없음 → **bpy(headless)로 변환.**

- Python 3.12용 bpy 휠 없음 → **Python 3.11 별도 설치**(winget) + `Local/venv311`에 `pip install bpy`(5.0.1).
- 도구: **`tools/bvh2fbx_skinned.py`**
  ```powershell
  Local/venv311/Scripts/python tools/bvh2fbx_skinned.py Local/out/first_walk.npz.bvh Local/out/first_walk_skinned.fbx
  ```
- 왜 "스킨드": UE는 **메시 없는 애니-only FBX를 스켈레톤 없이 임포트 못 함** → 각 본에 3cm 박스를 rigid 스킨한 프록시 메시를 붙여, UE가 SkeletalMesh+Skeleton+Anim을 한 번에 생성하게 함.
- 결과 FBX: 78본(Root+77, leaf bone 제거), 60f@30fps, **센티미터·Z-up = UE 네이티브 좌표**(Hips 높이 ~97cm). bpy 재임포트로 스킨 변형 확인(max deform 13.73).
- 함정: BVH 임포트 후 씬 frame_end가 Blender 기본값 250으로 남아 60프레임이 250으로 베이크됨 → 실제 액션 frame_range로 씬 범위 clamp(도구에 반영).
- 참고: `tools/bvh2fbx.py`(프록시 없는 애니-only 버전)도 있음 — 기존 스켈레톤이 있을 때용.

### 루트모션 관찰
BVH/FBX에서 전진 이동이 **`Root` 본이 아니라 `Hips`(골반)에 실림**(Root는 원점 고정). UE 임포트/리타겟 후 `set_root_motion`으로 처리.

---

## 4. UE 임포트 (SOMA 소스 생성)

- **브리지**: 에디터 열려 있어야 UELLMToolkit HTTP 서버(:3000) 응답. `bash Scripts/ue-tool.sh status`로 확인.
- **⚠ 크래시 2회 & 교훈**: `execute_script`(플러그인 파이썬)로 **동기 FBX 임포트**(레거시 `AssetImportTask`·네이티브 `InterchangeManager.import_asset` 둘 다)를 돌리면 **UE5.7 크래시**. 콜스택: `ImportAsset→WaitUntilDone→ProcessTasksUntilIdle` → `Assertion ++RecursionGuard==1 [TaskGraph.cpp:689]`. 원인: 플러그인 태스크큐 스레드에서 태스크그래프 동기 대기 → 재진입. **→ execute_script로 FBX 임포트 금지.**
- **해결 = UE GUI 임포트(1회 수동)**: 콘텐츠 브라우저 `_Test/Kimodo`에 `first_walk_skinned.fbx` 드래그 → Import. 게임 스레드에서 실행돼 안전, 기본 Interchange가 skinned FBX를 skeletal로 자동 감지.
- 생성 4종: **SkeletalMesh** `first_walk_skinned`, **Skeleton** `first_walk_skinned_Skeleton`(79본), **AnimSequence** `first_walk_skinned_Anim`, PhysicsAsset.
- 검증: 본 뷰에서 똑바로 선 사람 형상 확인(프록시 박스라 메시는 안 보임 — 정상). 루트에 -90°X(Blender→UE 좌표변환, upright 유지되므로 정상).

---

## 5. 리타겟 (SOMA → Ho)

### 스켈레톤 미스매치 (§5.1 실증)
- **Kimodo SOMA-77**: Mixamo 계열 이름 — Root/Hips/Spine1/Spine2/Chest/Neck1/2/Head, LeftLeg(허벅지)/LeftShin/LeftFoot/LeftToeBase, LeftShoulder/Arm/ForeArm/Hand.
- **Ho 스켈레톤**: UE5 매니킨 계열 — root/pelvis/spine_01~05/neck_01/2/head, thigh/calf/foot_l, clavicle/upperarm/lowerarm/hand_l.
- 본 이름 **0개 일치** → 직접 임포트 불가, **IK 리타겟 필수**.

### ⚠ 타겟 스켈레톤 정정 (중요)
- Ho 폴더의 `SKM_Ho_Hanbok_Outfit`(423본)은 **BP_Hero_Ho가 실제로 쓰는 메시가 아님**(별도 아웃핏).
- **BP_Hero_Ho 실제 바디 = MetaHuman `MH_Ho101_004`** (`/Game/MetaHumans/MH_Ho101_004/Body/MH_Ho101_004_BodyMesh`, skeleton `MH_Ho101_004_BodyMesh_Skeleton`, 395본). 의상은 MetaHuman Dopo clothing 에셋들.
- → 리타겟 타겟은 반드시 **MetaHuman 바디**. (초기엔 한복 아웃핏에 했다가 BP 의존성 확인 후 정정.)

### 셋업 (ue-tool.sh `retarget` 오퍼레이션)
1. `create_ik_rig` **IK_Kimodo_SOMA** — mesh `first_walk_skinned`, retarget_root **Hips**, 체인 10개.
2. `create_ik_rig` **IK_Ho_Body** — mesh `MH_Ho101_004_BodyMesh`, retarget_root **pelvis**, **체인 이름 동일**(root/Spine/Neck/head/Left·RightClavicle/Left·RightArm/Left·RightLeg) → 자동 매핑.
3. `create_retargeter` **RTG_Kimodo_to_HoBody**(source_rig/target_rig) → `setup_ops`.
4. `batch_retarget` — `source_mesh_path`·`target_mesh_path` 필수. 산출물은 항상 `/Game/` 루트에 떨어짐 → `asset rename`으로 `_Test/Kimodo`로 이동.
5. `set_root_motion`(**asset_path 단수**, enable:true) — 자동 안 켜지므로 필수.

### 결과 검증 (본 실측)
`retarget sample_bones` — pelvis: f0 (2.6,−8,**100.8**) → f30 (−12.5,**172.6**,100.3) → f59 (−33.4,**343.6**,100.8).
- Z≈100cm 고정 = **똑바로 섬**. Y 0→343 = **앞으로 ~3.4m 전진 + 루트모션 정상.**
- MetaHuman 바디는 애님 프리뷰에서 손만 렌더됨(정상 quirk) → sample_bones 수치가 확실한 검증.

---

## 6. 최종 산출물 (`/Game/_Test/Kimodo`)

| 에셋 | 역할 |
|---|---|
| **RTG_HoBody_first_walk_skinned_Anim** | **본품** — Kimodo 걷기, Ho MetaHuman 바디용, 루트모션 ON |
| RTG_Kimodo_to_HoBody | IK Retargeter (다음 클립 재사용) |
| IK_Kimodo_SOMA / IK_Ho_Body | 소스/타겟 IK Rig (재사용) |
| first_walk_skinned (+Skeleton/Anim/PhysicsAsset) | SOMA 소스 |
| (잔재) RTG_first_walk_skinned_Anim / IK_Ho / RTG_Kimodo_to_Ho | 초기 한복-아웃핏 버전, 삭제 가능 |

---

## 7. 알려진 품질 이슈 — "둥실둥실 뜨는 느낌"

**프롬프트 부족 아님.** 원인(순서대로):
1. **발 고정 없음(1순위)**: Kimodo가 `foot_contacts(60,6)`를 줬음(접지 비율 [0.27,0.43,0.43,0.27,0.4,0.4], 50/60프레임 최소 한 발 접지) — 그런데 **파이프라인이 이 정보를 버림.** UE에 발 IK/lock 없어 발 미끄러짐.
2. **Kimodo 스무딩 루트**: 발미끄럼 최소화용 루트 스무딩의 부작용으로 무게이동·바운스 소실 → 미끄러지듯 뜸.
3. **FK 전용 리타겟 + 체형 불일치**: 발 IK 골 없음, SOMA≠Ho 체형 → 발이 지면 높이에 안 맞음.
4. **무게감 부재**(날 산출물) → CLAUDE.md §5-5 "Cascadeur 후처리 전제".

**개선 레버**: foot_contacts로 발 잠그기 / 리타겟 발 IK / Cascadeur 후처리. 프롬프트는 스타일만.

---

## 8. 다음 단계

1. BP_Hero_Ho에 직접 재생(레벨) — 실제 캐릭터 걷기 최종 확인.
2. 발 미끄러짐 정량화 + 발 고정 시도(Kimodo foot_contacts 활용).
3. **Gate 2 (가드 스탠스)** — 이 R&D 본론: 가드 풀바디 키포즈로 생성 → 같은 파이프라인으로 Ho에 얹기.
4. 폴리싱은 Cascadeur 단계에서 일괄(§5-5).

## 참고 (도구·스크립트)
- 생성: `Local/venv/Scripts/kimodo_gen.exe`
- 변환: `tools/bvh2fbx_skinned.py`(프록시 스킨), `tools/bvh2fbx.py`(애니-only)
- UE 브리지: `C:/UE5/Proto_NAVI/Proto_NAVI/Scripts/ue-tool.sh` (에디터 열려 있어야 함, `PYTHONIOENCODING=utf-8`)
- 미사용/실패 경로: `tools/ue_import_kimodo.py`, `tools/ue_import_interchange.py`, `tools/ue_remote_run.py` (execute_script 임포트=크래시, 참고용으로만 보존)
