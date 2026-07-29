# Cascadeur R&D Guide Pose Generation

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> 작성일: 2026-06-19
>
> 목적: AI/Codex가 Cascadeur 가이드포즈를 만들 때 무엇을 입력으로 보고, 어떤 구조로 포즈를 만들고, 어떻게 검증해야 하는지 정리한다.
>
> 관련 문서:
>
> - [Motion Pattern Learning](./cascadeur-rnd-motion-pattern-learning.md)
> - [AI Inbetweening Loop Harvest Plan](./cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md)
> - [UniMotion 분석](../cascadeur-rnd-reference/cascadeur-rnd-arxiv-unimotion-analysis.md)
> - [Generation Mistake Guard](./cascadeur-generation-mistake-guard.md)
> - [가이드포즈 자동화 R&D 기록](./cascadeur-rnd-guidepose-automation-journey.md) — 이 문서의 개념을 *실제로 어떻게 만들었나*(추출·좌표·발 레시피·IK/FK·UE 스무딩·파이프라인·코어 스크립트)

이 문서는 Plan 문서가 아니다. (이 문서 = 가이드포즈 **설계 개념·계약**, journey 문서 = **구체 실행·파이프라인**.)

이 문서는 현재 R&D에서 "AI가 사람이 만들던 중간 가이드포즈를 직접 만들 수 있는가"를 검증하기 위한 제작 규칙 문서다.

## 1. 현재 가이드포즈의 의미

현재 R&D에서 guide pose는 단순한 1프레임 포즈 복사가 아니다.

guide pose는 다음을 AI Inbetweening / AutoPhysics에 알려주는 sparse contract다.

```text
이 프레임에서 캐릭터는
- 어떤 방향으로 움직이는 중인가
- 어디를 보고 있는가
- 어느 발이 지지발인가
- 어느 발이 스윙 중인가
- 발이 바닥에 붙어야 하는가
- 골반/상체/무기는 어떤 균형을 가져야 하는가
- 다음 프레임들로 어떤 속도와 의도를 이어가야 하는가
```

즉 guide pose는 "멋진 정지 자세"가 아니라 "움직임 중 한 순간의 의도 계약"이다.

## 2. 현재까지의 실패에서 배운 것

### 2.1 기존 PoseDatabase 포즈만 가져오면 한계가 있다

PoseDatabase 포즈는 유용한 재료지만, 그대로 가져오는 것만으로는 새 모션이 자동으로 성립하지 않는다.

특히 strafe, arc, turn, pivot처럼 진행 방향과 facing 방향이 다르거나 계속 변하는 동작에서는 포즈 복사만으로 다음 문제가 생긴다.

- 다리가 벌어졌지만 실제 strafe처럼 보이지 않는다.
- 발 폭 수치가 좋아도 골반/상체가 lateral balance를 만들지 못한다.
- weapon / hand / torso 흐름이 동작 의도와 맞지 않는다.
- 파일명이나 source frame 번호를 배치 timing으로 쓰면 구시대 방식으로 돌아간다.

### 2.2 foot-only numeric correction은 guide pose가 아니다

발 위치, foot span, ball Y만 맞추는 보정은 guide pose가 아니다.

2026-06-19 strafe 실험에서 다음이 확인됐다.

- `v8`은 foot span / ball Y / key count 수치상 `v9`, `v10`보다 나았다.
- 그러나 사용자의 viewport 리뷰에서 strafe로 보이지 않았다.
- 따라서 `v8`은 success reference가 아니라 실패한 guide-pose attempt다.

결론:

```text
숫자가 좋아도 motion intent가 읽히지 않으면 실패다.
```

### 2.3 COM/pelvis/root는 guide pose의 장난감이 아니다

guide pose 생성 중 COM, pelvis, root를 함부로 key하거나 지우면 안 된다.

현재 책임 분리는 다음과 같다.

```text
COM position:
  trajectory와 이동량을 담당한다.

COM rotation:
  facing을 담당한다.

guide pose:
  발/골반/상체/무기의 motion intent와 support/swing 구조를 담당한다.

pelvis:
  trajectory 주체가 아니다.
  guide pose에서 전신 균형 일부로 다뤄질 수 있지만, 이동/회전 controller처럼 쓰면 안 된다.
```

### 2.4 direct global control write는 신뢰하지 않는다

Cascadeur 스크립트 실험에서 `Center of mass`나 `MainPoint`의 global position을 직접 쓰는 방식은 callback 내부 readback에서는 맞아 보여도 저장 후 재오픈하면 유지되지 않는 경우가 있었다.

반면 실제 skeleton bone의 local transform 수정은 저장 후 재오픈 기준으로 유지됐다.

따라서 guide pose 생성에서 현재 신뢰하는 기본 채널은 다음이다.

```text
신뢰 가능:
  skeleton bone local_pos / local_rot / local_scale

주의:
  Center of mass / MainPoint global_pos 직접 write

분리:
  COM trajectory/facing은 별도 final pass 또는 검증된 생성기로 처리
```

> **정정 노트(2026-06-23)**: "skeleton bone local transform은 유지됨"은 대체로 맞으나 **예외 — IK 체인 끝 본(hand, foot)은 리그가 IK 컨트롤러에서 회전을 재계산해 `local_rot` 키도 무시한다** ([journey 3장](./cascadeur-rnd-guidepose-automation-journey.md)). 반대로 IK 끝 *아래* 자식 본(ball, toe)의 local은 유지됨 — 발 레시피가 볼 로컬 회전을 base로 박는 게 이 덕분. 즉 "본 local은 신뢰" 규칙은 **IK 끝 본만 예외**다. 또 발 회전·발가락은 가이드 단계에서 해결 가능(발 레시피)하며 "AutoPhysics가 정리"는 폐기(GUI 전용).

`cascadeur-rnd-arxiv-unimotion-analysis.md`에서 정리한 것처럼, UniMotion 모델 자체는 우리 파이프라인에 바로 도입할 수 없다.

하지만 모션 1프레임을 표현할 때 다음 4종 정보를 함께 쓰는 관점은 guide pose 생성에 바로 적용할 가치가 있다.

```text
1. 관절 위치
2. 관절 회전
3. 관절 속도
4. 발 접지 상태
```

우리 식으로 바꾸면 다음이다.

| 표현 | Cascadeur guide pose에서의 의미 |
|---|---|
| 관절 위치 | point cloud / controller 위치. 포즈가 공간에서 어떻게 읽히는지 확인한다. |
| 관절 회전 | bone local rotation. 최종 CASC에 저장되는 주된 pose shape 채널이다. |
| 관절 속도 | 이 포즈가 어디로 움직이는 중인지 나타낸다. 같은 모양이라도 올라가는 중/내려오는 중/옆으로 미는 중을 구분한다. |
| 발 접지 상태 | 어떤 발이 바닥에 고정되어야 하는지 명시한다. AI가 support foot을 마음대로 미끄러뜨리지 않게 한다. |

중요한 결론:

```text
위치와 회전만 있는 포즈는 정지 조각이다.
속도와 접지까지 있어야 움직임 중 guide pose가 된다.
```

## 4. Guide Pose Contract Schema

앞으로 AI/procedural guide pose를 만들 때는 최소한 아래 정보를 contract로 만든다.

```text
GuidePoseContract:
  targetFrame:
    Cascadeur에 guide pose를 넣을 프레임

  motionType:
    forward_walk / back_walk / strafe_left / strafe_right / turn / arc / pivot / start / stop

  trajectoryIntent:
    worldDirection
    localDirection
    pathCurvature
    targetSpeedCmPerSec
    comVelocity

  facingIntent:
    faceWorldYaw
    faceTrajectoryYaw
    shouldFaceMoveDirection
    shouldKeepFrontFacing

  footState:
    supportFoot
    swingFoot
    leftContact
    rightContact
    leftFootVelocity
    rightFootVelocity
    desiredFootSpacing
    noCrossing
    noJump

  bodyBalance:
    pelvisBias
    torsoCounterBalance
    shoulderYaw
    weaponDirection
    handStability

  poseChannels:
    jointPositions
    jointRotations
    jointVelocities
    footContactFlags

  validation:
    expectedVisualRead
    numericGates
    sourceEvidence
```

이 contract는 사람이 보기 위한 문서 구조이자, 나중에 JSON/CSV/스크립트 입력으로 바꿀 수 있는 기준이다.

## 5. Guide Pose 생성 절차

### 5.1 목표 동작 분류

먼저 목표 모션을 분류한다.

예:

```text
forward_walk:
  이동 방향과 facing이 거의 같다.

strafe_left / strafe_right:
  이동 방향과 facing이 다르다.
  정면 facing을 유지하면서 좌/우로 이동한다.

arc:
  이동 방향과 facing이 계속 부드럽게 변한다.
  cadence와 속도 유지가 중요하다.

turn / pivot:
  support foot과 회전 commit frame이 중요하다.
```

이 분류 없이 "왼쪽으로 이동" 같은 말만 보고 guide pose를 만들면 실패한다.

### 5.2 실제 소스 모션에서 pattern을 가져온다

guide pose를 만들기 전에 다음을 본다.

- UE/GASP AnimSequence trajectory
- Motion Pattern Learning 문서의 같은 계열 분석
- foot contact / support / swing phase
- root yaw와 facing 변화
- COM velocity와 cadence
- weapon/hand/torso 안정성

원본 프레임 번호는 출처 추적용 provenance로만 쓴다.
배치 간격이나 pose timing rule로 직접 쓰지 않는다.

### 5.3 guide pose를 4채널로 만든다

포즈를 만들 때는 다음 순서로 생각한다.

1. foot contact / support foot을 먼저 정한다.
2. COM velocity와 이동 방향을 정한다.
3. facing을 정한다.
4. pelvis/torso/shoulder counter-balance를 정한다.
5. swing foot이 다음 위치로 이동하는 의도를 만든다.
6. weapon/hand가 전투 자세로 읽히는지 맞춘다.
7. skeleton bone local transform으로 저장 가능한 형태로 변환한다.

이때 "발을 수치상 넓힌다"는 생각으로 시작하면 안 된다.

## 6. Strafe Guide Pose 기준

현재 가장 중요한 실패 사례는 strafe다.

좋은 strafe guide pose는 다음처럼 보여야 한다.

```text
facing:
  정면을 유지한다.

movement:
  COM은 좌/우로 이동 중이다.

support:
  한 발은 lateral 이동을 버티는 지지발이다.

swing:
  반대발은 옆으로 이동하거나 회수 중이다.
  forward walk처럼 앞뒤로만 교대하면 안 된다.

pelvis/torso:
  골반은 이동 방향으로 살짝 실리지만,
  상체는 전투 정면을 유지한다.

weapon/arms:
  손과 무기는 정면 전투 자세 또는 strafe 전투 자세로 읽혀야 한다.
```

실패 판정:

- 다리만 벌어지고 몸통은 멈춘 자세처럼 보인다.
- 발 폭은 넓지만 lateral stepping intent가 없다.
- 캐릭터가 정면을 보지 않거나 이동 방향으로 돌아서 버린다.
- support foot과 swing foot 역할이 보이지 않는다.
- 중간에 점프하거나 두 발이 동시에 떠 보인다.
- weapon/hand가 걷기 또는 붕괴 포즈처럼 보인다.

## 7. 최종 검증 기준

guide pose는 숫자와 눈 검증을 모두 통과해야 한다.

### 7.1 Numeric check

최소 확인:

- key frame list
- COM/root delta
- foot / ball height
- foot span
- plant drift
- left/right contact flag
- support foot velocity
- swing foot velocity
- pelvis vertical amplitude
- torso / weapon 기준점 이동

### 7.2 Visual motion check

반드시 viewport에서 확인한다.

질문:

```text
이 포즈가 목표 동작으로 읽히는가?
정면 걷기인가, strafe인가, turn인가, arc인가?
support foot과 swing foot이 보이는가?
상체와 무기가 목표 동작에 맞는가?
AI Inbetweening이 이 포즈 사이를 연결하면 자연스러울 여지가 있는가?
```

numeric check가 통과해도 visual motion check가 실패하면 guide pose 실패다.

## 8. 현재 R&D 상의 최종 목표

최종 목표는 AI가 다음을 할 수 있게 만드는 것이다.

```text
입력:
  UE/GASP trajectory
  Motion Pattern Learning notes
  base pose
  현재 PoseDatabase 후보
  target motion type

출력:
  sparse guide pose contract
  skeleton local transform edits
  foot contact / support / velocity metadata
  validation gates

생성:
  Cascadeur AI Inbetweening + AutoPhysics가 풀 수 있는 CASC
```

즉 AI는 "포즈를 상상해서 그리는 도구"가 아니라, 실제 모션 분석을 바탕으로 Cascadeur가 풀기 좋은 guide pose contract를 설계하는 도구가 되어야 한다.

## 9. 다음 작업에 바로 적용할 규칙

다음 guide pose 제작부터는 아래를 따른다.

1. 먼저 `GuidePoseContract`를 글로 작성한다.
2. motion type, support foot, swing foot, facing, velocity를 확정한다.
3. 기존 PoseDatabase 포즈를 그대로 쓰는지, AI/procedural 수정이 필요한지 분리한다.
4. procedural 수정은 foot-only가 아니라 pelvis/torso/weapon intent까지 포함한다.
5. COM trajectory/facing과 guide pose shape를 섞지 않는다.
6. 생성 후 numeric check와 visual motion check를 모두 한다.
7. 둘 중 하나라도 실패하면 success-notes에 올리지 않고 fail/learning으로 기록한다.

## 10. 문서 갱신 규칙

guide pose 생성에서 새 사실이 발견되면 다음 위치에 나눠 기록한다.

```text
Motion Pattern Learning:
  실제 소스 모션에서 배운 패턴

Guide Pose Generation:
  AI/procedural guide pose를 만드는 규칙과 schema

Generation Mistake Guard:
  다시 반복하면 안 되는 실수

Success Notes:
  검증 완료된 재사용 규칙

Fail Notes:
  실패로 확정된 접근
```

특히 "숫자는 좋았지만 눈으로 실패"한 경우는 반드시 Guide Pose Generation 또는 Mistake Guard에 남긴다.
