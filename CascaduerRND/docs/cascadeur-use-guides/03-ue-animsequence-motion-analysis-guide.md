# 03. UE AnimSequence 분석 메타데이터 생성

> 대상 독자: 애니메이션 R&D 작업자 / Codex 작업자  
> 목적: UE `AnimSequence`에서 PoseDatabase 자동생산에 필요한 motion analysis JSON을 만든다.  
> 표준 흐름: `UE AnimSequence -> raw sample 추출 -> motion summary 생성 -> pose selection metadata 생성`

공통 전제와 문서 색인은 [00. Cascadeur 실전 가이드 공통 정보](./00-cascadeur-use-guides-common-info.md)를 먼저 확인한다.

---

## 결과물

이 절차는 UE `AnimSequence` 하나를 분석해 아래 JSON을 만든다.

```text
<UE_SEQUENCE_TRAJECTORY_DIR>/<AnimSequenceName>.motion-analysis.json
```

이 JSON은 이후 AI가 PoseDatabase에서 후보 포즈를 고를 때 사용하는 입력 데이터다.

최상위 구조:

```text
sourceAssetPath
planFields
summary
poseSelectionMetadata
samples
```

---

## 생성되는 정보

### 1. Plan 원천 데이터

`planFields`는 R&D Plan에서 정의한 9개 원천 데이터가 추출됐는지 확인한다.

```text
rootTrajectory
facingDirection
speedCurve
angularVelocity
footContactCandidates
leftRightSupportPhase
motionType
loopAndLoopSeam
directionMode
```

모두 `ok`이면 PoseDatabase 자동생산의 1차 입력으로 사용할 수 있다.

### 2. Motion Summary

`summary`는 전체 애니메이션 단위의 요약이다.

```text
frameCount
playLengthSec
frameRate
totalDisplacementCm
totalDistance2dCm
averageSpeedCmPerSec
maxSpeedCmPerSec
pathEfficiency
netYawDeg
moveDirection
startMoveDirection
endMoveDirection
directionMode
motionType
isLoopCandidate
loopRootGap2dCm
loopPelvisGap2dCm
leftContactCandidateFrames
rightContactCandidateFrames
supportPhaseCounts
```

`pathEfficiency`는 경로가 직선인지 곡선인지 판단하는 보조값이다. 예를 들어 순이동은 forward처럼 보여도 실제 이동 경로가 크게 꺾이면 `directionMode`가 `curve`로 잡힐 수 있다.

### 3. Pose Selection Metadata

`poseSelectionMetadata`는 AI가 매번 raw curve를 다시 해석하지 않도록 만든 판단용 메타데이터다.

```text
trajectorySegments
footPhaseEvents
pelvis
keyFrameCandidates
frameRoleHints
```

용도:

- `trajectorySegments`: 애니메이션을 구간별 이동 방향과 속도로 나눈다.
- `footPhaseEvents`: 좌/우 발 contact, toe off, passing 후보 프레임을 정리한다.
- `pelvis`: pelvis lateral range, height range, weight shift peak를 정리한다.
- `keyFrameCandidates`: PoseDatabase 후보 포즈를 배치할 가능성이 높은 핵심 프레임 목록이다.
- `frameRoleHints`: 각 핵심 프레임의 support phase, segment, speed, angular velocity를 한 번에 읽기 위한 축약 정보다.

---

## 사용 스크립트

공유 스크립트:

```text
Content/Python/analyze_animsequence_motion_metadata.py
```

이 스크립트는 UE 에디터 Python에서 실행한다. 일반 Python으로 직접 실행하지 않는다.

출력 폴더는 `AGENTS.local.md`의 `UE_SEQUENCE_TRAJECTORY_DIR` 값을 사용한다. Codex가 이 값을 환경변수 `NAVI_MOTION_ANALYSIS_OUTPUT_DIR`에 넣고 스크립트를 실행한다.

---

## UE 에디터 실행 필요

이 분석은 UE의 `AnimPoseExtensions.get_anim_pose_at_time()`을 사용해 실제 `AnimSequence`를 샘플링한다. 따라서 Codex가 이 작업을 수행하려면 해당 UE 프로젝트 에디터가 켜져 있어야 한다.

Codex는 작업 전에 다음을 확인한다.

```text
1. UE 프로젝트 에디터가 켜져 있는가
2. UELLMToolkit MCP가 응답하는가
3. 분석할 AnimSequence 경로가 /Game/ 경로인가
```

---

## Codex에게 요청하는 예시

```text
docs/animation/cascadeur-use-guides/03-ue-animsequence-motion-analysis-guide.md 문서를 읽고,
아래 UE AnimSequence의 motion analysis JSON을 만들어줘.

UE AnimSequence:
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Run/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot
```

Codex는 엔진이 꺼져 있으면 먼저 켜고, 켜져 있으면 바로 분석을 진행한다.

---

## 실행 예시

MCP `execute_script`로 실행할 때는 환경변수 `NAVI_ANIMSEQUENCE_PATH`에 대상 AnimSequence를 넣고, 공유 스크립트를 실행한다.

```python
import os

os.environ["NAVI_ANIMSEQUENCE_PATH"] = "/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Run/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot"
os.environ["NAVI_MOTION_ANALYSIS_OUTPUT_DIR"] = "<UE_SEQUENCE_TRAJECTORY_DIR>"

exec(open(
    r"<PROJECT_ROOT>/Content/Python/analyze_animsequence_motion_metadata.py",
    encoding="utf-8"
).read())
```

성공하면 UE Output Log에 아래 형식의 로그가 남는다.

```text
[ANIM_MOTION_ANALYSIS] wrote <UE_SEQUENCE_TRAJECTORY_DIR>/<AnimSequenceName>.motion-analysis.json
```

---

## 결과 확인

생성된 JSON에서 먼저 `planFields`를 확인한다.

```json
{
  "rootTrajectory": "ok",
  "facingDirection": "ok",
  "speedCurve": "ok",
  "angularVelocity": "ok",
  "footContactCandidates": "ok",
  "leftRightSupportPhase": "ok",
  "motionType": "ok",
  "loopAndLoopSeam": "ok",
  "directionMode": "ok"
}
```

그 다음 `summary.directionMode`, `summary.motionType`, `poseSelectionMetadata.trajectorySegments`, `poseSelectionMetadata.footPhaseEvents`, `poseSelectionMetadata.keyFrameCandidates`를 확인한다.

---

## 현재 검증된 예시

입력:

```text
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Run/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot
```

출력:

```text
<UE_SEQUENCE_TRAJECTORY_DIR>/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot.motion-analysis.json
```

요약:

```text
frameCount: 90
frameRate: 30
motionType: run
directionMode: curve
startMoveDirection: forward_right
endMoveDirection: forward_left
averageSpeedCmPerSec: 525.57
```

---

## 주의사항

- 이 JSON은 PoseDatabase 자동생산을 위한 분석 입력이다. Cascadeur `.casc`를 직접 만들지는 않는다.
- `footContactCandidates`는 후보값이다. 최종 contact 확정은 실제 결과와 비교하며 보정한다.
- `directionMode`는 파일명만 보지 않고 trajectory와 경로 효율을 함께 본다.
- 머리, 무기, 소켓 기준 정보는 현재 분석 범위에 넣지 않는다.

---

## 변경 이력

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-05-29 | 김재우 / Codex | UE AnimSequence motion analysis JSON 생성 절차와 공유 스크립트 사용법 문서화 |
| 2026-06-01 | 김재우 / Codex | 파일명 넘버링에 맞춰 제목과 공통 문서 링크를 갱신 |
