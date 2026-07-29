# Cascadeur 가이드포즈 애니메이션 자동화 R&D 기록

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> **이 문서의 목적**: GASP 트랜잭토리 데이터로 전투 로코모션 애니메이션을 자동 생성하려는 R&D의 **여정과 의사결정 기록**이다.
> 무엇을 시도했고, 무엇이 실패했고, **왜 지금의 방식으로 정했는지**를 남긴다.
> 각 결정에는 **기술 상세(B)**를 부속으로 달고, 끝에 **최종 파이프라인**과 **코어 스크립트 스니펫**을 정리한다 — 미래의 AI/팀원이 자동화할 때 코어 로직을 그대로 참조할 수 있도록.
>
> 작성: 2026-06-23 (진행중 — '미해결 과제' 섹션 참조)

---

## 0. 배경과 목표

- **프로젝트**: Sekiro 풍 전투 게임(Proto_NAVI). 전투 로코모션 애니메이션 **300~400편 양산**이 목표.
- **비전**: AI가 **GASP 트랜잭토리/rich-pose**를 보고 적절한 프레임에서 **가이드 포즈를 추출·배치**하고, Cascadeur의 **AI 인비트위닝**으로 그 사이를 채워서 **애니메이션 1편을 자동 생성**한다.
  - **상체 = 우리 전투 포즈**(검 든 스탠스)
  - **하체 = GASP 로코모션**(걸음/스트레이프/피벗)
- **테스트 클립**: `MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot` (GASP Walk Pivot, 스트레이프 피벗 턴)
  - 원본 UE 경로: `/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Walk/MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot`
  - rich-pose 추출본: `UE_Sequence_Trajectory_Rich/MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot.pose-rich.json` (182프레임 / 30fps / 본별 position+rotation)

---

## 1. 실험 단계 — 트랜잭토리로 "한 프레임짜리 가이드 포즈" 만들기

### 1.1 무엇을 했나 (A)

먼저 전체 애니가 아니라 **단일 프레임 포즈**를 만들어 격리 테스트했다. rich-pose JSON에서 특정 프레임(예: f37)의 하체 본 데이터를 읽어, base `.casc`(검 든 전투 스탠스)에 GASP 다리/발을 얹는 실험.

목적: "트랜잭토리 데이터로 가이드 포즈를 만들 수 있는가"를 가장 작은 단위에서 확인.

> **가이드포즈의 개념적 정의·설계 계약**(무엇을 가이드포즈로 볼 것인가 = 움직임 의도 계약, 검증 규율, `GuidePoseContract` 스키마)은 별도 문서 [Guide Pose Generation](./cascadeur-rnd-guide-pose-generation.md) 참조. 본 문서는 그 개념을 **실제로 어떻게 만들었나(구체 실행)**를 다룬다.

### 1.2 트랜잭토리에서 어떤 데이터를 가져왔나 — rich-pose 추출 (B)

가이드 포즈를 만들려면 **트랜잭토리(motion-analysis)만으로는 부족하다.** 트랜잭토리엔 루트 궤적·접지 후보만 있고 **관절 포즈가 없다.** 관절 위치·회전이 담긴 **rich-pose**가 필요하다.

- **추출 스크립트**: `Local/Scripts/analyze_animsequence_pose_rich_metadata_v1.py` (UE 에디터 Python). 샘플 항목 = `position` + 전체 회전 `rotation:[x,y,z,w]`(컴포넌트/월드) + 발가락 본(bigtoe_01/02 L/R).
- **실행** (UE 에디터 꺼져 있어도 headless commandlet):
  ```powershell
  # PowerShell 로 실행 (git-bash 는 /Game 경로를 멋대로 변환함)
  $env:NAVI_ANIMSEQUENCE_PATH   = "/Game/.../MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot"
  $env:NAVI_POSE_RICH_OUTPUT_DIR = "C:/UE5/AnimAutomation/UE_Sequence_Trajectory_Rich"
  & "C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" `
    "C:/UE5/Proto_NAVI/Proto_NAVI/Proto_NAVI.uproject" `
    -run=pythonscript -script="C:/UE5/AnimAutomation/Local/Scripts/analyze_animsequence_pose_rich_metadata_v1.py" `
    -unattended -nosplash -nullrhi -nopause
  ```
  - 출력 `UE_Sequence_Trajectory_Rich/<assetName>.pose-rich.json` (엔진 로드 포함 ~1-2분, `-nullrhi`로 GPU 없이). 성공 확인: `sourceAssetPath`가 `/Game/...`(변환 안 됨), 발 본에 `rotation` 존재.
- **읽는 본**: `thigh_l/r, calf_l/r, foot_l/r, ball_l/r, bigtoe_01/02_l/r, pelvis` — `samples[frame].bones[name]`의 `position`/`rotation`.

> **철학**: 포즈는 발명하지 않고 **실제 데이터에서 수확**한다. 손으로 각도를 추측하면 반드시 어긋난다.

### 1.3 facing 축 확정 — 측정으로 (가장 중요한 단계) (B)

가장 흔한 실패: **`pelvisYaw`를 facing으로 착각하는 것.** `pelvisYaw`는 facing(몸이 바라보는 방향)이 아니라 **골반 비틀림**이다. 스트레이프처럼 몸은 한 방향 보면서 옆으로 가는 동작에선 골반이 자연스레 비틀려 있고, 그건 포즈의 일부지 facing이 아니다. 이걸 facing으로 보고 다리를 역회전하면 포즈가 훼손되고 좌우가 뒤집힌 듯 보인다.

진짜 facing은 **두 독립 증거로 교차검증**한다:
- **증거 A (motion-analysis)**: root yaw + moveDirection. 예) moveDirection=left, root delta=UE+X → "왼쪽 이동"=UE+X, facing(정면)은 이동에 수직=UE+Y. root yaw=0이면 제거할 facing 회전 없음(pelvisYaw 역회전 불필요).
- **증거 B (ground truth)**: "어느 발이 앞인가" 같은 사람이 아는 사실로 재확인. 예) foot_l의 UE+Y가 foot_r보다 크고 "왼발 앞"이면 facing=+Y 확정.

> facing 축은 **클립마다 다르다.** strafe/pivot은 facing과 이동이 분리, Reface/Turn은 root yaw가 변함. 매 클립 root yaw + moveDirection으로 다시 확정.

### 1.4 좌표 매핑 + 미러 검산 (B)

facing이 정해지면 UE→Cascadeur 매핑이 결정된다.
- **Cascadeur 규약**: +Z=정면, +X=왼쪽, +Y=위.
- **예제 클립(facing=UE+Y)**: `Casc = (UE_X, UE_Z, UE_Y)` (Casc+Z 정면=UE+Y facing / Casc+Y 위=UE+Z / Casc+X 왼쪽=UE+X 이동). UE는 왼손, Cascadeur는 오른손 → Y-Z 스왑은 반사(det=−1).
- 관절 위치 = pelvis 기준 상대벡터 → 매핑 → base pelvis 위치에 더해 글로벌 타깃.

**미러(좌우 부호) 검산은 힙(thigh)으로**: 힙은 골반에 거의 고정이라 어떤 포즈에서도 왼힙 X>0(왼쪽), 오른힙 X<0이어야 한다. 어긋나면 매핑 부호 수정. 이 검산 덕에 "발 교차(왼발이 몸 오른쪽)"가 **미러 버그가 아니라 실제 cross-step 포즈**임을 구분한다 — 측정 없이 보고 뒤집으면 다른 클립에서 또 틀린다.

### 1.5 베이스 포즈에 적용 — 다리는 포인트 위치 (B)

포즈는 JOINT 로컬 회전이 아니라 **POINT 컨트롤러(MainPoint)의 global position**으로 준다. autoposing이 포인트에서 몸을 재구성하는 권위 채널이기 때문.
```
thigh_MainPoint, calf_MainPoint, foot_MainPoint, ball_MainPoint  <- 매핑된 글로벌 타깃
```

### 1.6 발가락이 이상해지는 문제 → 발 레시피 (A + B) [⚠️ 초기 결론 정정됨]

만든 포즈에서 **발가락이 트위스트되고 말려 들어갔다**(키 프레임 발가락 로컬 회전 60° 가까이 꺾임).

> **초기엔 "autoposing 하드 한계 → 가이드 단계에서 포기하고 AutoPhysics가 정리"라고 결론냈지만, 이건 틀렸다(2026-06-23 정정).**

**결정적 실험**: 발가락을 **아예 배치 안 하면**(notoes) base처럼 곧고(5~14°), **배치하면** 말렸다(54~60°). 즉 솔버가 아니라 **내 배치 코드가 원인.**

**원인(B)**: GASP foot·ball·bigtoe **3점으로 발 회전(foot_frame R)을 역산**했는데, GASP 삼각형이 base 발 비율과 안 맞아 R이 관절을 **과회전**(작은 위치오차→큰 각도오차 증폭, 발 본 작아 더 심함). 또 초기엔 "autoposing이 발 회전은 유지하니 회전으로 발 방향 제어"라 했으나, 후속 **norot 실험에서 autoposing이 발 회전도 덮어씀** 확인 → 발은 **위치만** 신뢰.

**발 레시피(해결)**:
| 무엇을 | 어디서 |
|---|---|
| 발 위치 / 발목 피치 | **GASP** |
| 볼·발가락 회전(발 안쪽 관절 모양) | **base** |

구현: ①bigtoe·기타 발가락 placement 스킵(발가락 로컬 회전=base 유지) ②foot 회전 블록 비활성 ③각 가이드 KF에서 **볼 로컬 회전을 base값으로** `data_editor.set_data_value`+키.

> **핵심 교훈**: 발·손 세부 관절은 **애니 위치로 회전을 역산하지 말 것.** 위치는 GASP, 관절 회전은 base. (그리고 "발가락·접지는 AutoPhysics가 정리"는 폐기 — AutoPhysics는 GUI 전용이라 자동화 불가. 3장 참조.)

### 1.7 단일 프레임으로 정리 + 저장 함정 (B)

base `.casc`가 긴 루프(예: 0~186)를 가지면 한 프레임만 건드려도 나머지는 원본 루프가 재생된다. 단일 포즈로:
1. 포즈는 frame 0에 적용.
2. `layers_editor.unset_section`으로 frame 0 외 키 제거 + `normalize_sections`.
3. `animation_boundary()` first/last/visible를 0-0으로 축소.
4. `data_source_manager.save_current_scene()`로 저장.

> **저장 함정**: `save_scene_as(scene, path)`는 헤드리스에서 **조용히 실패**(편집은 세션 반영, 디스크는 그대로). `save_current_scene()`을 쓴다. 저장 확인은 mtime이 아니라 **파일 해시**로(copy2가 mtime 보존하므로 무효).

### 1.8 autoposing 권위 / 한계 (제어 가능 vs 불가) (B)

| 대상 | autoposing 거동 | 제어 방법 |
|---|---|---|
| 발목 위치 | foot_MainPoint 따름 | 포인트 global position |
| 무릎 위치 | thigh+foot로부터 풀림 | 포인트 위치 + 다리 평면 |
| 발/발가락 위치 | 재구성(set 무시) | 위치로 직접 제어 불가 |
| 발 방향(roll/pitch) | **재구성/덮어씀** | 발목·볼 **위치**로 간접 결정 (회전 set은 덮임 — 정정) |
| 발가락 모양 | 배치 안 하면 base 로컬 회전 유지 | **발 레시피**: 배치 스킵 + 볼 회전=base |
| 접지(높이) | 그대로(뜬 채) | 가이드 단계 밖 → 접지 스크립트(3·4장) |

### 1.9 워크드 예제 — `MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot` frame 9 (B)

- 소스: 좌측 스트레이프 피벗, frame 9 (facing=UE+Y, moveDirection=left).
- 검증 수치: 발 간격 2D 원본 81.6/결과 ~84.6, 전후(Casc Z) foot_l +16.6(앞)/foot_r −19.0(뒤)=왼발 앞(원본 일치), 힙 좌우(Casc X) thigh_l +3.2/thigh_r −3.5=미러 아님, 저장 해시 변경·removed_keys=3348·boundary 0-0.
- 진행 이력: 코덱스(각도 손추측→발 98cm 스플릿 실패) → v1(수확 도입, pelvisYaw 착각) → v3(facing 규명+힙 미러검산) → v7(UE 회전 추출+적용). *단 발 회전 제어는 후에 발 레시피(1.6)로 대체됨.*

---

## 2. 완성본 단계 — 전신 가이드포즈 배치 + 보간/IK 결정

### 2.1 무엇을 했나 (A)

적응형으로 뽑은 키 프레임(예: 0, 9, 24, 30, 37, ...)에 **전신 가이드 포즈**를 배치:
- **상체**: frame-0 전투 포즈를 모든 가이드 프레임에 키잉(hold)
- **하체**: 그 프레임의 GASP 포즈 + 발 레시피
- **COM**: GASP pelvis 이동량만큼 travel

그 다음 키 사이를 **보간**으로 채우는데, 어떤 보간이 best인지 여러 가지를 시도했다.

### 2.1.1 가이드 키를 어떤 기준으로 뽑았나 (B)

가이드 프레임은 **greedy 적응형 선택**으로 뽑는다(`make_strafe_e2e_v5_footfix.py`):
- **특징벡터** = 다리 모양(foot/calf/thigh ×L/R, pelvis 상대 위치) + travel(pelvis, frame-0 상대). 상체는 frame-0 고정이라 선택에 안 들어감.
- 키 = {첫·끝 프레임}에서 시작 → **현재 키들 사이를 선형보간했을 때 실제 모션이 가장 많이 어긋나는 프레임**을 하나씩 추가 → 예산(24개) 차거나 최대편차 2.0cm 밑이면 정지.
- **+ REFINE**: 이전 빌드의 AI 결과가 실제 GASP에서 벗어난 구간을 수동으로 프레임 지정해 추가.

한 줄: **"선형보간으로 재현 안 되는 곳에 키"** = 기하학적 재현오차 기준.

> **한계(중요)**: 선택 기준은 *선형보간* 오차인데 실제로 채우는 건 *AI(비선형)*라 **기준과 채움 주체가 불일치**한다. ①선형으론 어긋나도 AI는 자연스럽게 통과할 수 있고 그 반대도 가능, ②최소·최대 gap 제약이 없어 급변 구간엔 키가 몰리고(AI 여유 거의 없음) 다른 덴 긴 공백이 생겨(164-181 drift, 2.2 참조) greedy가 못 막고 REFINE으로 사후 수동 패치, ③예산 24·임계 2.0은 손으로 정한 값(AI 특성에서 유도한 게 아님). 즉 **"AI를 충분한 프레임으로 채운다"가 선택 기준에 들어가 있지 않다.** 올바른 방향은 5장.

### 2.2 보간 트라이 — 인비트위닝(AI) vs Bezier (A)

| 시도 | 결과 |
|---|---|
| **Bezier**(팔에 적용) | 손목 떨림은 줄지만(2.2°→0.78°), **가이드 포즈가 없는 긴 공백 구간(164-181)에서 팔이 드리프트**(최대 18cm/20°)하고 상체가 문워크처럼 뻣뻣해짐 |
| **전부 AI(인비트위닝)** | 손목 미세 떨림은 남지만 **연결이 매끄럽고 공백도 자연스럽게 채움** |

> **결정: 보간은 전부 AI.** Bezier는 듬성듬성한 키 사이를 곡선으로 잇다가 긴 공백에서 오버슈트/드리프트한다(앵커가 없어서). AI는 그 구간을 자연스럽게 채운다. (떨림은 별도로 UE에서 잡는다 — 3장.)

**기술 상세(B)** — 보간/IK는 섹션 단위로 설정:
```python
section.interval.interpolation = csc.layers.layer.Interpolation.AI
section.interval.common.ik_fk   = csc.layers.layer.IkFk.IK
# le.change_section(section_pos, layer_id, callback) 로 적용
```

### 2.3 IK vs FK 트라이 (A + B)

핵심 질문: **"이 체인의 끝이 특정 위치/물체에 고정돼야 하나?"** → 그러면 IK, 자유 스윙이면 FK.

| 부위 | 결정 | 이유 |
|---|---|---|
| 다리·발 | **IK** | 디딘 발이 안 미끄러지게 고정 |
| 팔(검 잡은) + **Weapon_\* 컨트롤러** | **IK** | 두 손이 칼에 붙어 같이 움직임 → 검 안정. FK는 어깨 회전이 손끝에서 증폭돼 더 떨림 |
| 머리 | FK | 자유 |
| 척추·골반 | 리그 기본 IK 유지 | 강제 FK는 리그 오작동 위험 |

> **함정(B)**: `set_all_ai`는 보간(AI)만 바꾸고 **IK/FK는 안 건드린다.** 빌드에서 상체=FK로 잡혀 있으면 팔이 AI+FK가 됨. 팔 체인 레이어를 **따로 IK로** 세팅해야 함. 특히 **Weapon_\* 컨트롤러가 FK면 검이 독립적으로 떤다**(타임라인 "M" 마커 = FK 표시). katana 메시는 이미 IK여도 Weapon 컨트롤러가 FK면 떪.

**데이터 지속성 핵심(B)** — 멀티프레임 키는 반드시 `data_editor.set_data_value`:
```python
model.data_editor().set_data_value(node.global_pos_data.raw_id, frame, value)   # 영속 (저장됨)
model.layers_editor().set_fixed_interpolation_or_key_if_need(lid, frame, True)  # 그 다음 키
# node.set_value(...) 는 transient — 저장 시 frame-0으로 날아감. 절대 쓰지 말 것.
```

### 2.4 우리끼리 정한 결론 (A)

**전부 AI 보간 + 발·손·검 IK + 머리 FK + 발 레시피.** 이게 여러 시도 끝에 가장 자연스러운 결과를 냈다.

---

## 3. Cascadeur 내부에서 잡으려다 실패 → UE 안에서 해결

### 3.1 무엇을 했나 (A)

all-AI는 **잡고 있는 팔/발에 미세 떨림**을 만든다(인게임에서 검이 수전증처럼, 지지발이 흐물흐물). 이걸 **Cascadeur 내부에서** 잡으려고 여러 번 시도했지만 **전부 실패**했다. 결국 **UE로 export한 뒤 구워진 트랙에서** 잡았다.

### 3.2 왜 casc 내부로는 안 됐나 (B)

손목 떨림의 진짜 원인은 팔 자체가 아니라 **몸(척추/골반)이 들썩이며 팔을 들고 흔드는 것**이었다. 그런데 손/발의 회전을 casc에서 고치려 해도:

> **손·발은 IK 체인의 끝(IK 타겟)이라, 리그가 그 회전을 IK 컨트롤러에서 다시 계산한다.** 본의 `local_rot`에 키를 박아도(심지어 FK로 전환하고 dense-key해도) **새로 로드하면 jitter가 그대로**다(2.195° 변화 없음). 발 회전이 autoposing에 덮이던 것과 같은 벽.

검증 함정도 있었다: **헤드리스로 읽은 값(저장 데이터)이 GUI/export(autoposing 재계산)와 다르다.** "측정상 고쳐졌다"가 실제로는 안 실리는 경우가 많았다.

### 3.3 UE 구운 트랙에서 해결 (A + B)

UE export된 애님시퀀스는 **리그가 없는 구워진 본 트랙**이라, 거기서 스무딩하면 **무조건 먹힌다.**

**손목 떨림 → 상체 스무딩(B)**: 떨림은 몸 위치 들썩임이 원인 → 회전(강) + 위치(중) 이동평균.
- 팔 회전(clavicle~hand+weapon) **W=12** (손목 매끈)
- 척추 회전(pelvis~spine_05) **W=4** (sway 리듬 살림 — 더 풀면 척추 jitter로 팔이 이상하게 움직이고, 더 조이면 상체 리듬이 죽어 "하체만 춤추는" 느낌)
- 위치(root~hand) **W=4** (몸 들썩임 제거 — W=3은 안 줄고 W=6은 리듬 죽음)
- 이 균형점을 **rhythmB** 레시피라 부름.

**지지발 흐물흐물 → 다리 스무딩(B)**: 디딘 발의 *월드 위치*가 원본 GASP보다 3~8배 떨림(다리 thigh/calf/foot 회전이 jitter라 발이 월드에서 흔들림). 다리 회전 스무딩(W=3)으로 발 월드 흔들림 −72%.

> **검증 교훈(B)**: 발/손 떨림은 **평균 jitter가 아니라 컴포넌트(체인 누적) 월드 위치 jitter로** 검증해야 한다. 로컬 회전만 보면 "고쳐졌다"고 착각한다. (UE에서 root→pelvis→leg→foot 변환을 `compose_transforms`로 누적해 측정.)

**바닥 관통 → per-frame 접지(B) — 시도했으나 폐기**: 기존 접지는 가이드 프레임만 올려서, AI 인비트윈에서 볼/발가락이 바닥 −3.2cm까지 뚫음(82프레임). 매 프레임 발 최저접점을 재서 내려간 발 클러스터만 올려 clamp하면 관통은 82→11프레임으로 줄지만, **발/볼 클러스터를 0~181 전 프레임에 하드 키로 박아 발의 AI 인비트윈을 통째로 죽인다.** 하필 인비트윈이 제일 중요한 발(로코모션)을. 핵심 룰(sparse 가이드 키 + AI 채움) 정면 위반이라 **폐기.** 관통 숫자는 좋아져도 방법이 틀린 전형(1.7·1.8의 "숫자 ≠ 검증"과 동일 함정). → **바닥 관통은 룰 안에서는 미해결**(5장).

**안 쓰기로 한 것(B)**:
- **AutoPhysics**: API 재조사 결과 GUI 전용. `AutoPhysicsTool.editor()`에 `turn_off`만 있고 apply/run/bake 없음 — 실시간 인터랙티브 솔버(Physics Assistant ghost → Snap to Physics)라 헤드리스 배치 불가. + 엔진에서 미적용이 더 자연스러움 → **기본 안 씀.**
- **Collision Penetration Cleaning**: 같은 물리 도구군, GUI 전용. 자동화 불가. (per-frame 접지 스크립트로 대체하려 했으나 인비트윈 룰 위반으로 폐기 — 3.3·5장.)

---

## 4. 최종 파이프라인 (우리가 만든 것)

```
[Cascadeur — casc 내부]
  make_strafe_e2e_v5_footfix.py   빌드 + 발 레시피(위치 GASP / 관절 base)   → v5ff
        ↓
  ground_v6ff.py                  가이드프레임 접지                          → v6ff
        ↓
  set_all_ai_v7ff.py              전부 AI 보간                              → v7ff_AllAI
        ↓
  make_v7ff_final.py              팔체인 + Weapon_* 를 IK로                  → v7ff_Final  ← casc 최종
        ↓
  (perframe_ground.py = 폐기. 발 클러스터 전 프레임 하드 키로 인비트윈 룰 위반 — 3.3·5장.
   v7ff_Final_PFGround.casc 는 버려도 되는 실험 산출물.)

[UE — export 파이프라인]
  run_cascadeur_to_ue_anim_pipeline.ps1
    → bake root motion (Cascadeur 헤드리스)
    → FBX import to UE
    → finalize_imported_anim_sequence.py
         · neck/head frame-0 고정
         · 상체 스무딩 자동 (팔W12 / 척추W4 / 위치W4 = rhythmB)
         · (다리 스무딩도 통합 예정)
    → AS_..._최종 애님시퀀스
```

- **base**: `private_defaultFiles/Ho_BasePose_Final_002.casc`
- **스무딩 강도 조절**: 환경변수 `NAVI_UE_SMOOTH_W_ARM` / `_SPINE` / `_POS`, 끄려면 `NAVI_UE_SMOOTH_UPPER=0`
- 결과 한 클립당: 발 곧음 + 검 안정 + 손목 떨림 제거 (바닥 관통은 룰 안에서 미해결 — 5장)

---

## 5. 미해결 과제

1. **걷는 느낌이 약하다.** 원본 `MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot`은 엔진에서 누가 봐도 걷는데, 우리 건 walk 느낌이 약함.
   - 가설: **상체 스무딩(rhythmB)이 너무 많이 들어가 walk 다이내믹(torso sway/bounce)을 죽임.**
   - 본질: **떨림 제거(스무딩 필요) ↔ walk 느낌(스무딩 줄여야)** trade-off. 다음 조율 대상.
2. **바닥 관통.** per-frame 접지로 숫자(82→11프레임)는 줄였으나, 발/볼 클러스터를 전 프레임 하드 키로 박아 발의 AI 인비트윈을 죽이는 **인비트윈 룰 위반**이라 폐기(3.3). **룰을 지키면서 접지하는 해법은 미해결.** (발가락은 autoposing 제어라 lift도 −1.2cm 잔여로 끝까지 안 따라와 더 까다로움.)
3. **facing 축 자동화**(1.3). 지금은 클립의 facing을 root yaw + moveDirection + 사람의 ground truth로 확정한다. 완전 자동화하려면 클립 종류(strafe/turn/reface/arc)별로 root yaw + moveDirection만으로 facing을 산출하는 규칙을 검증해 굳혀야 한다. (본 절차는 방향·프레임·시퀀스에 무관하게 일반화되며, 클립마다 바뀌는 것은 facing 축과 그에 따른 매핑/회전 변환 P 뿐이다.)
4. **적응형 키 선택을 AI 오차 기준으로**(2.1.1). 지금은 *선형보간* 재현오차로 키를 뽑는데, 실제 채움은 AI(비선형)라 기준이 어긋난다. 올바른 루프: 빌드 → AI 채움 → 실제 GASP 대비 *AI* 오차 측정 → 고오차 gap에 키 추가 → 수렴까지 반복(+ 최소 gap 제약으로 키 뭉침/과공백 방지). 지금은 이 루프가 자동이 아니라 REFINE 수동·1회에 그쳐, "AI를 충분한 프레임으로 채운다"가 설계에 안 들어가 있다.

---

## 6. 지향 설계 — 랭크 기반 자동 수렴 루프 (아직 미구현)

지금까지(1~4장)는 **사람이 종료조건인 반자동 1패스**다: 적응형(선형오차) 키 → AI 채움 → 산발 지표 + 사람 눈으로 합·부 판정 → 수동 REFINE. 원래 의도한 것은 **데이터가 종료조건인 자동 수렴 루프**다.

목표 루프:

```text
트랜잭토리 → (적절 포즈 검색, 없으면 가이드포즈 생성) → 배치 → AI로 빈 곳 채움
  → [전 프레임 데이터 회수] → "어색함 랭크"로 채점
  → 어색하면 원인 진단 → 가이드 배치를 양방향으로 조정
        · drift/관통  = 키 추가 (인비트윈 단축)
        · 뻣뻣/linear = 키 제거 (AI에 공간 ↑)
        · 포즈 자체 불량 = 가이드 재선택
  → 데이터상 "완성" 임계 도달까지 반복 → 최종 CASC 제출
```

**어색함 랭크 (채점 축)** — 채점 기준의 단일 진실원은 [애니메이션 품질 랭크](./cascadeur-rnd-animation-quality-rank.md)(게이트 G1~G7·키 헌법·모션 인지형 채점). 아래는 요약:

| 축 | 측정 | 진단 |
|---|---|---|
| 접지 | 디딘 발 월드 슬라이드, 관통/뜸, COM이 지지면 안 | 접지 위반 구간 |
| 매끄러움 | 본별 속도·가속·jerk 스파이크 | drift/overshoot/떨림 |
| 관절 타당성 | 각도 한계·트위스트(발가락·볼 과회전) | 포즈 깨짐 |
| 정합 | (레퍼런스 있으면) GASP 대비 편차 / (없으면) PoseDatabase 분포까지 거리 | "이 포즈가 그럴듯한가" |
| 인비트윈 적정성 | **gap별** AI 채움이 그럴듯한 경로 안인가 | 길면 drift, 짧으면 뻣뻣 |

**현재와의 핵심 갭**:
- 키 선택 기준이 *선형오차*인데 채움은 *AI(비선형)* → 기준을 **AI 채움 오차**로 바꿔야 함(2.1.1·5장 #4)
- 조정이 **한 방향(densify)**뿐 → AI에 공간 주려 **키를 빼는 방향**이 없음
- 종료조건이 **사람 눈** → 통일된 랭크 임계가 아님

이 루프(랭크 분석기 + 적응형 재배치)를 구현하는 것이 다음 작업이다.

---

## 부록 — 코어 스크립트 스니펫 (미래 AI 자동화 참조용)

> 미래에 다른 클립을 자동화할 때, 아래 코어 로직을 그대로 가져다 쓰면 된다. 전체 스크립트는 `Local/Scripts/`(임시·검증용)와 `Scripts/Cascadeur/Automation/`(공유)에 있다.

### A. pycsc 씬 편집 기본 패턴
```python
import csc, pycsc
app = csc.app.get_application(); sm = app.get_scene_manager()
app.get_data_source_manager().load_scene(path)          # 헤드리스 로드 (GUI 안 뜸)
py  = pycsc.wrap(sm.current_scene().domain_scene())
om  = {o.name: o for o in py.get_scene_objects(with_behaviour="Transform")}
def cb(es):
    model = es.me.unwrap(); lv = es.lv.unwrap(); le = es.le.unwrap(); de = model.data_editor()
    node  = pycsc.TransformUpdate(om["foot_l"], es)
    pos   = node.global_pos_data.value(frame)            # 읽기
    # ... 편집 ...
    es.su.handle.run_update(ids, frame)                  # 평가 전파
py.edit("edit name", cb)
sm.get_data_source_manager().save_current_scene()        # 저장
```
> **헤드리스 규약 함정**: `DataSourceManager`는 `app.get_data_source_manager()`로 얻는다(매뉴얼의 `tools()` 루프 방식은 outdated → None 반환). domain scene은 view scene이 아니라 `pycsc.wrap(application_scene.domain_scene())`. 저장은 `save_current_scene()`만 — `save_scene_as`는 헤드리스에서 조용히 실패. 실행 전 Cascadeur 프로세스 0개 확인, 출력은 로그/해시로 검증. 호출: `cascadeur.exe --run-python-code "exec(open(r'...', encoding='utf-8').read())"`.

### B. 멀티프레임 키 = 영속 쓰기 (transient 금지)
```python
de.set_data_value(node.global_pos_data.raw_id, frame, np.array(value, dtype=np.float32))  # 영속
model.layers_editor().set_fixed_interpolation_or_key_if_need(lid, frame, True)             # 그 다음 키
# node.set_value(...) 는 저장 시 날아감 — 쓰지 말 것
```

### C. 좌표 변환 (UE → Cascadeur)
```python
import numpy as np
def M(p): return np.array([p[0], p[2], p[1]], dtype=np.float64)   # UE world -> Casc world (Y-Z swap)
# 회전(P·R·P)은 발에선 autoposing이 덮어쓰므로 무관. 위치만 신뢰.
```

### D. 발 레시피 — 가이드프레임마다 (make_strafe_e2e_v5_footfix.py 코어)
```python
# 1) 빌드 시작 전, base 씬에서 볼 로컬 회전 캡처
base_ball_rot = {}
for side in ["l","r"]:
    bn = "ball_%s" % side
    base_ball_rot[bn] = pycsc.TransformUpdate(om[bn], es).local_rot_data.value(0)

# 2) 각 가이드 프레임 KF: 발/볼 위치는 GASP로 배치, 발가락 placement는 스킵, foot rotation 블록 비활성
#    (위치 set_pt = data_editor.set_data_value + 키)

# 3) run_update 후, 볼 로컬 회전을 base로 되돌림 (= 발 레시피 핵심)
ids2 = set()
for side in ["l","r"]:
    bn = "ball_%s" % side
    bnode = pycsc.TransformUpdate(om[bn], es)
    de.set_data_value(bnode.local_rot_data.raw_id, KF, base_ball_rot[bn])   # 위치는 GASP, 회전만 base
    model.layers_editor().set_fixed_interpolation_or_key_if_need(blid, KF, True)
    ids2.add(bnode.local_rot_data.raw_id)
es.su.handle.run_update(ids2, KF)
```

### E. 팔/검 IK + 전부 AI (make_v7ff_final.py 코어)
```python
ARM_KW = ["clavicle","upperarm","lowerarm","hand"]; WEAPON_KW = ["weapon"]
IK = csc.layers.layer.IkFk.IK; AI = csc.layers.layer.Interpolation.AI
for name in arm_and_weapon_objects:
    lid = lv.layer_id_by_obj_id(pycsc.TransformUpdate(om[name], es).raw_id)
    for spos in lv.layer(lid).sections.keys():
        def chg(section):
            section.interval.common.ik_fk = IK
            section.interval.interpolation = AI    # 팔은 AI 유지, 무기는 interp 안 건드림(STEP)
        le.change_section(spos, lid, chg)
# 주의: Weapon_* 컨트롤러까지 IK로 해야 검이 안 떤다. SM_Katana 메시는 FK로 둠.
```

### F. per-frame 접지 (perframe_ground.py) — ⚠️ 폐기된 안티패턴, 재사용 금지
> 아래는 **그대로 쓰면 안 되는** 코드다. 관통 숫자(82→11프레임)는 줄지만 발/볼 클러스터를
> **전 프레임 하드 키**로 박아 발의 AI 인비트윈을 통째로 죽인다 = 핵심 룰 위반(3.3·5장).
> 기록으로만 남긴다. 룰을 지키는 접지 해법은 아직 미해결.
```python
# 각 발(side)마다:
#   contacts = foot/ball/toe 본,  cluster = foot/ball MainPoint + helpers (컨트롤러)
lowest = [min(bone Y for bone in contacts) for f in frames]
raw    = [max(0.0, -lo) for lo in lowest]                 # 바닥 밑이면 그만큼 올림
lift   = moving_average(raw, W=2)                          # lift 곡선 부드럽게(kink 방지)
for n in cluster:
    for f in frames:                                      # ← 문제: 전 프레임 루프
        v = gp.value(f); v[1] += lift[f]                  # 내려간 발만 Y로 올림 (COM 안 건드림)
        de.set_data_value(gp.raw_id, f, v); key(...)      # ← dense-key = 발 인비트윈 말살(룰 위반)
```

### G. UE 구운 트랙 스무딩 (finalize_imported_anim_sequence.py 코어)
```python
import unreal, math
# 본별 per-frame pose 읽기
poses = [unreal.AnimationLibrary.get_bone_pose_for_frame(anim, bone, f, False) for f in range(num)]
quats = [[q.x,q.y,q.z,q.w] for q in (as_quat(p.rotation) for p in poses)]
# 헤미스피어 정렬 후 쿼터니언 이동평균(회전) + 벡터 이동평균(위치)
for i in range(1,len(quats)):
    if sum(quats[i][k]*quats[i-1][k] for k in range(4)) < 0: quats[i] = [-c for c in quats[i]]
rot_keys = [normalize(moving_avg(quats, W)) -> unreal.Quat(...)]
# 쓰기
controller.set_bone_track_keys(bone, pos_keys, rot_keys, scale_keys, True)
# 레시피: 팔W=12, 척추W=4, 위치W=4(상체) / 다리 회전W=3(지지발 흔들림)
```

### H. UE python 실행 (UE MCP)
```
POST http://127.0.0.1:3000/mcp/tool/execute_script
  body = { script_type: "python", script_content: "<UE python>", description: "..." }
  → task_id → POST /mcp/tool/task_status (폴링) → POST /mcp/tool/task_result
```

### I. 검증 교훈 (실수 방지)
- 헤드리스로 읽은 **저장 데이터 ≠ GUI/export(autoposing 재계산)**. 발/손 IK는 본 키가 무시될 수 있으니 **export 결과로 검증**.
- 발/손 떨림은 로컬 회전 말고 **컴포넌트(체인 누적) 월드 위치 jitter**로 봐야 진짜가 보인다.
- 특정 구간(예: 지지 페이즈)만 따로 측정 — 평균은 진짜 모션과 떨림을 섞어버린다.
- GUI 검사는 PowerShell `Start-Process`로 띄워야 창이 보임(헤드리스 `--run-python-code`는 빌드/측정 전용).
