# 02. Cascadeur 씬을 UE AnimSequence로 만들기

> 대상 독자: 애니메이터  
> 목적: Cascadeur에서 작업이 끝난 `.casc` 씬을 root motion까지 적용한 뒤 UE `AnimSequence`로 임포트한다.  
> Codex 사용 목적: 애니메이터가 이 문서를 Codex에게 읽게 한 뒤, 로컬 PC 환경에 맞춰 실행 명령을 만들고 UE 안에 애니메이션 시퀀스를 생성하게 한다.  
> 표준 흐름: `Cascadeur .casc -> Root Motion Bake -> FBX Export -> UE AnimSequence Import -> Finalize`

공통 전제와 문서 색인은 [00. Cascadeur 실전 가이드 공통 정보](./00-cascadeur-use-guides-common-info.md)를 먼저 확인한다.

---

## 핵심 정리

이 방향의 작업에서는 **Bake / Export / Import / Finalize**가 모두 들어간다.

```text
Cascadeur .casc
  -> Cascadeur에서 root motion bake
  -> FBX export_joints
  -> UE로 AnimSequence import
  -> Skeleton / Root Motion / Head-Neck 안정화 / 로그 검증
```

현재 표준 진입점은 아래 스크립트다.

```text
Scripts/Cascadeur/Automation/run_cascadeur_to_ue_anim_pipeline.ps1
```

이 스크립트는 내부에서 다음 작업을 순서대로 수행한다.

| 단계 | 내부 스크립트 | 역할 |
|------|---------------|------|
| Root Motion Bake + FBX Export | `bake_root_motion_from_pelvis.py` | `.casc`를 열고 `pelvis` 또는 `Center of mass` 이동을 `root`에 굽고 FBX로 내보낸다 |
| UE AnimSequence Import | UELLMToolkit `asset_import` | 생성된 FBX를 UE의 지정 경로에 애니메이션 시퀀스로 임포트한다 |
| Finalize | `finalize_imported_anim_sequence.py` | Root Motion 플래그, head/neck 안정화, root/pelvis delta 로그, 저장을 처리한다 |

---

## 1. 준비물

### Cascadeur 작업 씬

애니메이터가 작업을 끝낸 `.casc` 파일이 필요하다.

예:

```text
<CASCADEUR_CASC_OUTPUT_DIR>/AS_Ho_Combat_Run_F.casc
```

또는 프로젝트 안에 공유된 기준/작업 씬을 사용할 수 있다.

```text
<HO_BASE_POSE_CASC_PATH>
```

### UE 출력 정보

UE 안에 만들어질 `AnimSequence` 이름과 경로를 정한다.

예:

```text
OutputName:
AS_Ho_Combat_Run_F

DestPath:
/Game/Actors/Heroes/00_Shared/Animations/CombatLocomotion/LoopedRM/Combat/Run
```

최종 UE 애셋 경로는 다음이 된다.

```text
/Game/Actors/Heroes/00_Shared/Animations/CombatLocomotion/LoopedRM/Combat/Run/AS_Ho_Combat_Run_F
```

### Skeleton / Preview Mesh

Ho 기준 기본값은 아래를 사용한다.

```text
SkeletonPath:
/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final

PreviewMeshPath:
/Game/MetaHumans/Ho_20260406/SKM_Ho_Body_Final
```

### UE Editor

이 파이프라인은 UE Editor의 UELLMToolkit MCP가 켜져 있어야 한다.

```text
현재 URL:
<UE_TOOLKIT_URL>
```

Codex가 작업할 때는 `.ue-llm-toolkit-status.json`을 확인해 현재 포트를 사용하게 한다. 포트 3000을 무조건 고정값으로 가정하지 않는 것이 안전하다.

---

## 2. Codex에게 작업시키는 방법

애니메이터는 Codex에게 이 문서를 먼저 읽게 한 뒤 아래 정보를 준다.

```text
docs/animation/cascadeur-use-guides/02-cascadeur-scene-to-ue-animsequence-guide.md 문서를 읽고,
아래 Cascadeur 씬을 UE AnimSequence로 만들어줘.

InputCasc:
<CASCADEUR_CASC_OUTPUT_DIR>/AS_Ho_Combat_Run_F.casc

OutputName:
AS_Ho_Combat_Run_F

DestPath:
/Game/Actors/Heroes/00_Shared/Animations/CombatLocomotion/LoopedRM/Combat/Run

Frame:
0-60

Root Motion:
일반 지상 이동. PathAware, IncludeZ false, IncludeLateralSway false.
```

Codex가 해야 할 일:

1. `.casc` 파일이 실제로 존재하는지 확인한다.
2. UE Editor와 UELLMToolkit MCP가 열려 있는지 확인한다.
3. 현재 PC의 프로젝트 경로, Cascadeur 실행 파일 경로, FBX 임시 출력 폴더를 확인한다.
4. `run_cascadeur_to_ue_anim_pipeline.ps1` 실행 명령을 로컬 경로에 맞춰 만든다.
5. 실행 후 UE에 `AnimSequence`가 생성됐는지 확인한다.
6. 로그에서 Skeleton, 프레임 수, root/pelvis delta, Root Motion 플래그를 확인한다.
7. 최종 UE 애셋 경로와 중간 FBX 경로를 애니메이터에게 알려준다.

Codex에게 맡길 때 애니메이터가 최소로 알려줘야 하는 값:

| 값 | 예시 |
|----|------|
| 입력 `.casc` | `<CASCADEUR_CASC_OUTPUT_DIR>/AS_Ho_Combat_Run_F.casc` |
| UE 출력 이름 | `AS_Ho_Combat_Run_F` |
| UE 출력 폴더 | `/Game/Actors/Heroes/.../Run` |
| 프레임 범위 | `0-60` |
| Root Motion 성격 | 지상 이동 / 점프 / 곡선 이동 / 특수 연출 |

---

## 3. 기본 실행 예시

지상 걷기/달리기처럼 XY root motion만 필요한 경우의 기본값이다.

```powershell
powershell.exe -ExecutionPolicy Bypass `
  -File "<PROJECT_ROOT>\Scripts\Cascadeur\Automation\run_cascadeur_to_ue_anim_pipeline.ps1" `
  -InputCasc "<CASCADEUR_CASC_OUTPUT_DIR>\AS_Ho_Combat_Run_F.casc" `
  -OutputName "AS_Ho_Combat_Run_F" `
  -DestPath "/Game/Actors/Heroes/00_Shared/Animations/CombatLocomotion/LoopedRM/Combat/Run" `
  -StartFrame 0 `
  -EndFrame 60 `
  -BakePathMode PathAware `
  -IncludeZ $false `
  -IncludeLateralSway $false `
  -SkeletonPath "/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final" `
  -PreviewMeshPath "/Game/MetaHumans/Ho_20260406/SKM_Ho_Body_Final" `
  -OutputFbxDir "<CASCADEUR_FBX_DIR>"
```

기본 결과:

| 항목 | 결과 |
|------|------|
| root XY | 진행 방향 root motion으로 굽힘 |
| root Z | 제외 |
| pelvis 좌우 흔들림 | pelvis/포즈에 유지 |
| pelvis 상하 움직임 | pelvis/포즈에 유지 |
| 중간 FBX | `OutputFbxDir` 아래 생성 |
| UE AnimSequence | `DestPath/OutputName`에 생성 |

---

## 4. Root Motion 옵션 선택

### 일반 지상 이동

걷기, 달리기, 방향 전환 같은 일반 로코모션은 기본값을 쓴다.

```text
BakePathMode = PathAware
IncludeZ = false
IncludeLateralSway = false
MotionSourceName = pelvis
```

### 점프 / 낙하 / 공중 액션

상하 이동이 gameplay root motion에 필요하면 Z를 포함한다.

```powershell
-IncludeZ $true
```

### 곡선 이동 / S-curve

곡선 경로는 `PathKeyFrames`를 명시한다. `PathAware`는 path key가 3개 이상이면 내부적으로 KeySpline 방식으로 처리한다.

```powershell
-BakePathMode PathAware `
-PathKeyFrames "0,25,50,75,100"
```

### 방향 반전 이동 (strafe / pivot / 후진)

좌우 strafe나 pivot처럼 **이동 방향이 중간에 반대로 바뀌는** 클립도 별도 옵션이 필요 없다. 기본 `projected` 모드(PathAware + path key 2개)가 pelvis 이동을 순 이동축에 **부호 있는 투영**으로 굽기 때문에, 한쪽으로 갔다가 돌아오는 왕복 구간까지 root가 매 프레임 따라간다.

> 과거에는 진행량을 단조 증가로만 누적해서, 왕복 구간(예: 한쪽으로 245cm 갔다가 되돌아오는 부분)이 root에 안 실리는 버그가 있었다. 2026-06-23에 부호 투영을 기본값으로 바꿔 해결했다.

레거시 전진 전용(단조 증가) 동작이 꼭 필요하면 환경변수로 복원한다(일반 작업에서는 쓰지 않는다).

```powershell
$env:NAVI_CASCADEUR_MONOTONIC_PROGRESS = "1"
```

### Center of mass 기준 bake

Cascadeur 씬에서 `Center of mass`를 기준으로 이동 궤적을 잡아야 하는 경우:

```powershell
-MotionSourceName "Center of mass"
```

### 특수 연출

원본 pelvis 좌우 흔들림까지 root에 포함해야 하는 특수 연출이면:

```powershell
-IncludeLateralSway $true
```

일반 로코모션에서는 보통 쓰지 않는다.

---

## 5. EnableRootMotion 옵션

스크립트에는 `EnableRootMotion`과 `ForceRootLock` 옵션이 있다.

```powershell
-EnableRootMotion $true `
-ForceRootLock $false
```

주의:
- Motion Matching용 이동 애니메이션은 프로젝트 정책에 따라 `EnableRootMotion=False`로 둘 수 있다.
- 실제 root track은 FBX 안에 존재하더라도, UE `AnimSequence`의 `EnableRootMotion` 플래그를 켤지는 사용처에 따라 다르다.
- 몽타주나 능력에서 root motion을 직접 소비해야 하는 액션이면 켜는 쪽을 검토한다.

판단이 애매하면 Codex에게 “이 애니메이션이 Motion Matching용인지, 몽타주 root motion용인지 확인 후 옵션을 추천해줘”라고 요청한다.

---

## 6. 생성 결과 확인

실행이 끝나면 다음을 확인한다.

| 확인 항목 | 정상 기준 |
|----------|-----------|
| UE AnimSequence 생성 | `DestPath/OutputName`에 애셋이 존재 |
| Skeleton | `/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final` |
| 프레임 수 | `StartFrame-EndFrame` 범위와 일치 |
| root delta | 의도한 진행 방향과 거리로 기록 |
| pelvis delta | root로 넘긴 이동량이 빠지고 포즈 흔들림만 남음 |
| head/neck | 후처리 로그에서 안정화 확인 |
| Persona 프리뷰 | 캐릭터가 바닥에서 미끄러지거나 뒤집히지 않음 |

Finalize logs are checked in `Local/Logs` and UE Output Log.

대표 로그 접두사:

```text
[CascadeurPipelineFinalize]
```

---

## 7. 로컬 스크립트 / 임시 파일 관리

이 가이드를 따라 작업할 때 Codex가 PC별 경로에 맞춘 임시 Python / PowerShell / JSON을 만들 수 있다.

공유하지 않는 것:

| 파일 | 이유 |
|------|------|
| PC 절대 경로가 박힌 임시 PowerShell | 사용자별 프로젝트 / Cascadeur 경로가 다름 |
| 임시 Python 실행 파일 | 작업 1회성일 가능성이 높음 |
| 중간 FBX | 크고 재생성 가능 |
| 로컬 로그 | PC별 실행 결과 |

공유하는 것:

| 파일 | 이유 |
|------|------|
| 이 가이드 문서 | 작업 절차의 기준 |
| `run_cascadeur_to_ue_anim_pipeline.ps1` | 공통 파이프라인 진입점 |
| `bake_root_motion_from_pelvis.py` | 공통 bake 로직 |
| `finalize_imported_anim_sequence.py` | 공통 UE 후처리 로직 |

중간 FBX 기본 위치:

```text
<CASCADEUR_FBX_DIR>
```

이 폴더의 FBX는 커밋하지 않는다.

---

## 8. 자주 헷갈리는 지점

### export_joints와 export_fbx_scene

현재 표준은 `export_joints`다.

```text
export_joints: UE AnimSequence용 FBX
export_fbx_scene: 메쉬까지 포함될 수 있으므로 현재 파이프라인에서는 사용하지 않음
```

### Cascadeur 메뉴의 Root Motion 툴

Cascadeur UI의 Root Motion 툴은 사용하지 않는다. UE에 필요한 것은 FBX 안의 `root` 본 translation track이고, 현재 파이프라인은 Python으로 직접 root track을 작성한다.

### FullBody MetaHuman FBX

기존 R&D에서 FullBody MetaHuman FBX 기반 작업은 본/메쉬 꼬임 문제가 있었다. Ho 기준 작업은 `SK_Ho_Body_Final` / `SKM_Ho_Body_Final` 조합을 기준으로 한다.

---

## 9. 문제 해결

### UE MCP Toolkit에 연결할 수 없다고 나온다

UE Editor가 열려 있고 UELLMToolkit이 활성화되어 있는지 확인한다. Codex는 `.ue-llm-toolkit-status.json`에서 현재 포트를 확인해야 한다.

### Cascadeur 실행 파일을 찾을 수 없다고 나온다

PC마다 Cascadeur 설치 경로가 다를 수 있다. 기본값은 아래지만, 다르면 Codex가 로컬 경로를 찾아 명령의 `-CascadeurExe`를 바꿔야 한다.

```text
C:/Program Files/Cascadeur/cascadeur.exe
```

### FBX는 생성됐는데 UE AnimSequence가 안 생긴다

`DestPath`, `SkeletonPath`, UE MCP 연결 상태를 확인한다.

### 캐릭터가 떠 있거나 미끄러진다

`IncludeZ`, `IncludeLateralSway`, `BakePathMode`, `MotionSourceName` 선택이 맞는지 확인한다. 일반 지상 이동은 보통 `IncludeZ=false`, `IncludeLateralSway=false`, `BakePathMode=PathAware`다.

### 곡선 이동이 직선처럼 나온다

`PathKeyFrames`가 시작/끝 2개만 들어갔을 가능성이 있다. 곡선 경로는 의미 있는 중간 프레임을 3개 이상 넣는다.

### strafe/pivot인데 왕복 구간이 root에 안 실린다 (root가 제자리이거나 한 방향만 이동)

방향이 반전되는 구간을 root가 무시하는 증상이다. 과거 bake의 단조 증가 clamp 버그였고 2026-06-23에 부호 투영으로 수정됐다. 현재 스크립트는 기본값으로 해결되므로, 혹시 `NAVI_CASCADEUR_MONOTONIC_PROGRESS=1` 환경변수가 설정돼 있으면 해제한다. (로그의 `MonotonicProgress=` 값과 per-frame `alongFwd` 추이로 확인 가능.)

---

## 10. 관련 파일

| 용도 | 경로 |
|------|------|
| 전체 실행 진입점 | `Scripts/Cascadeur/Automation/run_cascadeur_to_ue_anim_pipeline.ps1` |
| Cascadeur root bake + FBX export | `Scripts/Cascadeur/Automation/bake_root_motion_from_pelvis.py` |
| UE AnimSequence 후처리 | `Scripts/Cascadeur/Automation/finalize_imported_anim_sequence.py` |
| 자동화 표준 근거 | `docs/animation/cascadeur-rnd/cascadeur-automation-guide.md` |
| 성공/실패 기록 | `docs/cascadeur-rnd-records/cascadeur-rnd-success-notes.md`, `docs/cascadeur-rnd-records/cascadeur-rnd-fail-notes.md` |

---

## 변경 이력

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-05-28 | 김재우 / Codex | Cascadeur `.casc` 씬을 root motion bake 후 UE AnimSequence로 임포트하는 애니메이터/Codex용 실전 가이드 최초 작성 |
| 2026-05-28 | 김재우 / Codex | 공통 정보 문서 링크 추가 |
| 2026-06-01 | 김재우 / Codex | 파일명 넘버링에 맞춰 제목과 공통 문서 링크를 갱신 |
| 2026-06-01 | 김재우 / Codex | 로컬 절대 경로 예시를 공통 경로 자리표시자 기준으로 정리 |
| 2026-06-23 | 김재우 / Claude | root motion bake가 방향 반전(strafe/pivot) 클립의 왕복 구간을 누락하던 버그 수정 반영 — 부호 투영 기본화, §4 방향 반전 이동·§9 문제 해결 항목 추가 |
