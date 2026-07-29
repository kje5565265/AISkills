# Kimodo Guard Locomotion Generation Sequence

작성일: 2026-07-06

이 문서는 Kimodo로 우리 게임용 가드 로코모션을 자동 생성할 수 있는지 검증하기 위한 작업 시퀀스다. Claude가 진행 중인 FBX 브릿지 개발과 같이 보기 위한 문서이며, 최종 목적은 단일 멋진 클립이 아니라 Motion Matching에 넣을 수 있는 가드 자세 기반 이동 세트를 대량생산할 수 있는지 확인하는 것이다.

## 목표

궁극적으로 만들고 싶은 세트는 두 가지다.

1. 가드 자세 자유이동
   - Idle
   - 전진 걷기
   - 후진 걷기
   - 대각 이동
   - 이동 방향과 몸 방향이 대체로 일치하는 타입

2. 가드 스트레이프 걷기
   - 좌/우 스트레이프
   - 전/후 대각 스트레이프
   - root는 이동하지만 torso/root heading은 상대 방향을 유지하는 타입

중요한 전제는 GASP 걷기 애니메이션을 발놀림 소스로 쓰지 않는다는 것이다. GASP에서 가져올 것은 root trajectory, 속도, 길이, 회전 타이밍 같은 이동 계약이고, 실제 가드 발놀림과 풀바디 자세는 Kimodo가 생성해야 한다.

## 전체 파이프라인

```text
UE GASP trajectory 추출
  -> trajectory 정규화 및 Kimodo root2d 변환
  -> 가드 key pose 준비
  -> Kimodo prompt + constraints 생성
  -> seed sweep / sample batch 생성
  -> Kimodo 출력 검사
  -> FBX 브릿지 변환
  -> UE AnimSequence import
  -> Motion Matching 기준 검증
  -> 통과 클립만 승격
```

## 1. UE에서 GASP Trajectory 추출

GASP trajectory는 Kimodo에 "이동 경로"를 주기 위한 입력으로만 사용한다.

추출할 최소 데이터:

- frame index
- time 또는 fps
- root world position
- root local/world heading
- 이동 속도
- 클립 길이
- 방향 태그
  - idle
  - forward
  - backward
  - left
  - right
  - forward_left
  - forward_right
  - backward_left
  - backward_right

Kimodo 입력으로 넘기기 전에는 UE 좌표계를 Kimodo root2d ground plane 좌표로 변환해야 한다. Kimodo 문서 기준 root2d는 ground plane의 `[x, z]` meter 좌표다. UE cm 단위 root 위치는 meter 단위로 변환한다.

주의:

- GASP foot phase를 정답으로 쓰지 않는다.
- GASP pelvis pose를 가드 자세 정답으로 쓰지 않는다.
- trajectory 길이와 평균 속도만 재사용한다.
- 스트레이프에서는 이동 방향과 heading을 분리해서 보존한다.

## 2. Trajectory 정규화

Kimodo에 넘길 root2d는 frame 0을 원점으로 둔다.

```text
root2d[0] = [0.0, 0.0]
root2d[i] = extracted_world_root[i] - extracted_world_root[0]
unit = meter
```

자유이동에서는 heading이 이동 방향을 따라가도 된다.

스트레이프에서는 root2d는 좌/우/대각으로 움직이되, global root heading은 전방 또는 상대 방향으로 고정한다.

예시:

```text
Forward free move:
- root2d: forward path
- global_root_heading: follows movement direction

Left strafe:
- root2d: moves left
- global_root_heading: fixed forward

Backward-right strafe:
- root2d: moves backward-right
- global_root_heading: fixed forward
```

## 3. Guard Key Pose 준비

프롬프트만으로 가드 자세를 유지시키면 실패할 가능성이 높다. 가드 자세는 full-body key pose constraint로 잡는다.

최소 key pose 배치:

```text
frame 0   : guard stance key pose
frame mid : guard stance key pose, small natural variation allowed
frame end : guard stance key pose
```

90 frame 클립 예시:

```text
frame 0
frame 45
frame 89
```

150 frame 클립 예시:

```text
frame 0
frame 75
frame 149
```

가드 key pose에 포함되어야 하는 의도:

- 무릎이 약간 굽은 낮은 무게중심
- 골반/하체가 일반 걷기보다 전투 stance에 가까움
- 양손이 올라와 있음
- 상체만 가드가 아니라 full-body guard stance
- 발 간격이 너무 좁지 않음
- idle과 이동 클립 사이에서 비슷한 기본 stance 유지

## 4. Kimodo Prompt 작성 규칙

프롬프트는 짧고 명확하게 쓴다. 자세 세부사항은 프롬프트가 아니라 key pose constraint에 맡긴다.

좋은 키워드:

```text
defensive fighting guard stance
controlled footwork
low center of gravity
hands raised
facing forward
keeping the torso facing forward
```

초기 실험에서 피할 키워드:

```text
boxing
sword fighting
holding a weapon
attacking
dodging
jumping
combat roll
```

이유는 공격/회피/무기 동작이 섞이면 Motion Matching용 기본 이동 세트가 아니라 액션 클립처럼 변할 수 있기 때문이다.

## 5. 1차 Prompt Set

Idle:

```text
A person stands in a defensive fighting guard stance, shifting weight subtly while staying ready.
```

Forward free move:

```text
A person advances in a defensive fighting guard stance with controlled footwork and a low center of gravity.
```

Backward free move:

```text
A person retreats in a defensive fighting guard stance, keeping balance and hands raised.
```

Left strafe:

```text
A person sidesteps left in a defensive fighting guard stance, keeping the torso facing forward.
```

Right strafe:

```text
A person sidesteps right in a defensive fighting guard stance, keeping the torso facing forward.
```

Forward-left strafe:

```text
A person strafes diagonally forward-left while maintaining a defensive fighting guard stance and facing forward.
```

Forward-right strafe:

```text
A person strafes diagonally forward-right while maintaining a defensive fighting guard stance and facing forward.
```

Backward-left strafe:

```text
A person strafes diagonally backward-left while maintaining a defensive fighting guard stance and facing forward.
```

Backward-right strafe:

```text
A person strafes diagonally backward-right while maintaining a defensive fighting guard stance and facing forward.
```

## 6. Kimodo Constraint 구성

각 생성 요청은 prompt 하나와 constraints 하나를 가진다.

공통 constraints:

- root2d path
- optional global root heading
- full-body guard key poses
- frame length
- fps
- seed
- output skeleton target, 예: SOMA 또는 SMPL-X

자유이동 예시:

```text
Prompt:
A person advances in a defensive fighting guard stance with controlled footwork and a low center of gravity.

Constraints:
- full-body guard pose at frame 0
- full-body guard pose at frame 45
- full-body guard pose at frame 89
- root2d path from extracted GASP forward trajectory
- global root heading follows movement direction
- length: 90 frames
- fps: 30
```

스트레이프 예시:

```text
Prompt:
A person sidesteps right in a defensive fighting guard stance, keeping the torso facing forward.

Constraints:
- full-body guard pose at frame 0
- full-body guard pose at frame 45
- full-body guard pose at frame 89
- root2d path moves right, converted from GASP trajectory scale
- global root heading remains forward
- length: 90 frames
- fps: 30
```

Idle 예시:

```text
Prompt:
A person stands in a defensive fighting guard stance, shifting weight subtly while staying ready.

Constraints:
- full-body guard pose at frame 0
- full-body guard pose at frame 45
- full-body guard pose at frame 89
- root2d remains near [0, 0]
- global root heading remains forward
- length: 90 frames
- fps: 30
```

## 7. Batch 생성 전략

처음부터 한 클립을 고르지 말고 seed sweep으로 본다.

추천 1차 배치:

```text
directions:
- idle
- forward
- backward
- left_strafe
- right_strafe

samples per direction:
- 8 to 16 seeds

length:
- 90 frames first
- 150 frames second if 90 frame result is promising

fps:
- 30
```

1차에서 볼 것:

- Kimodo가 로컬 GPU에서 정상 실행되는지
- guard stance가 frame 전체에서 유지되는지
- root2d trajectory를 대체로 따라가는지
- foot skating이 심하지 않은지
- 스트레이프에서 torso heading이 무너지지 않는지
- FBX 브릿지로 UE까지 들어갈 수 있는지

## 8. FBX Bridge와의 계약

Claude가 개발 중인 FBX 브릿지는 Kimodo 출력물을 UE 검증 가능 형태로 넘기는 역할이다.

브릿지 입력으로 필요한 것:

- Kimodo raw output motion file
- skeleton type, 예: SOMA 또는 SMPL-X
- fps
- frame count
- root transform track
- joint transform tracks
- metadata json
  - prompt
  - direction
  - seed
  - source trajectory path
  - constraints path
  - Kimodo version/checkpoint

브릿지 출력으로 필요한 것:

- FBX file
- optional preview file
- conversion log
- warning/error summary
- UE import notes

FBX 파일명 예시:

```text
guard_strafe_left_seed0007_90f_soma.fbx
guard_forward_seed0012_90f_soma.fbx
guard_idle_seed0003_90f_soma.fbx
```

메타데이터 파일명 예시:

```text
guard_strafe_left_seed0007_90f_soma.meta.json
```

## 9. 검증 기준

단일 클립이 보기 좋다는 이유만으로 성공 처리하지 않는다.

Kimodo 단계 통과 기준:

- 프롬프트 의도와 실제 동작이 맞음
- full-body guard stance가 유지됨
- 상체만 가드처럼 보이는 것이 아님
- root2d trajectory를 크게 이탈하지 않음
- 스트레이프 heading이 유지됨
- 발 미끄러짐이 후처리 가능한 수준임

FBX/UE 단계 통과 기준:

- UE AnimSequence로 정상 import됨
- root motion 방향과 속도가 유지됨
- skeleton retarget 후 자세가 붕괴하지 않음
- 30fps 기준 frame count가 유지됨
- Motion Matching 후보로 넣을 수 있을 정도의 cadence가 있음

Motion Matching 후보 기준:

- 같은 세트 안에서 보행 주기와 위상이 비슷함
- 최소 3 cycle steady loop 가능성이 있음
- idle/forward/back/strafe 사이 stance 차이가 과하지 않음
- 가드 이동 속도 기준에 맞출 여지가 있음

## 판단 근거

이 시퀀스는 아래 이유 때문에 `GASP trajectory + Kimodo constraints + FBX bridge` 구조로 잡았다.

### GASP trajectory를 쓰는 이유

UE 안에서 이미 GASP 로코모션 걷기의 trajectory를 뽑을 수 있으므로, Kimodo에게 완전히 자유 생성만 맡길 필요가 없다. 우리가 필요한 것은 GASP의 맨손 걷기 자세가 아니라, 게임 안에서 이미 검증된 이동 거리, 속도감, 방향 전환, root path의 계약이다.

따라서 GASP 데이터는 다음 용도로만 사용한다.

- root 이동 경로
- 평균 속도
- 클립 길이
- 방향별 이동 스케일
- 자유이동과 스트레이프의 heading 차이

반대로 다음 용도로는 쓰지 않는다.

- 가드 발놀림 정답
- 골반/하체 자세 정답
- Motion Matching용 최종 pose source

이렇게 분리하는 이유는 `CLAUDE.md`의 핵심 전제와 같다. GASP는 맨손 로코모션이고, 가드는 하체와 골반 stance 자체가 달라지는 full-body 자세라서 GASP 발놀림을 그대로 따라가면 소스 미스매치가 생긴다.

### 프롬프트를 짧게 잡는 이유

Kimodo는 텍스트만으로 세부 골반 각도, 무릎 굽힘, 발 간격, 손 위치를 안정적으로 고정하는 도구라기보다는 텍스트와 제약을 같이 쓰는 생성기다. 그래서 프롬프트에는 행동 의도만 넣고, 자세 디테일은 full-body key pose constraint로 고정하는 쪽이 낫다.

프롬프트가 길어질수록 `guard stance`, `walk`, `strafe`, `facing forward` 같은 핵심 신호가 흐려질 수 있다. 특히 `boxing`, `attacking`, `dodging`, `weapon` 같은 단어를 섞으면 Kimodo가 Motion Matching용 기본 이동이 아니라 액션 클립을 만들 가능성이 커진다.

그래서 1차 프롬프트는 다음 요소만 남겼다.

- defensive fighting guard stance
- controlled footwork
- low center of gravity
- hands raised
- facing forward 또는 keeping the torso facing forward

### full-body guard key pose가 필요한 이유

가드는 상체 overlay가 아니라 하체와 골반까지 바뀌는 stance다. 그러므로 프롬프트에 `guard stance`라고 쓰는 것만으로는 부족하다. Kimodo가 일반 걷기 위에 손만 올린 결과를 만들면 이 R&D의 핵심 문제를 해결하지 못한다.

따라서 frame 0, 중간 frame, 마지막 frame에 full-body guard pose를 넣는다. 목적은 Kimodo가 이동을 생성하되, stance가 일반 걷기로 풀리지 않게 하는 것이다.

특히 확인해야 하는 지점은 다음이다.

- 골반과 무게중심이 가드 stance로 유지되는가
- 무릎 굽힘과 발 간격이 유지되는가
- 양손만 올라간 일반 걷기로 퇴화하지 않는가
- idle, forward, strafe 사이 기본 stance가 같은 세트처럼 보이는가

### root2d와 heading을 분리하는 이유

자유이동과 스트레이프는 게임 의미가 다르다.

자유이동은 이동 방향과 몸 방향이 대체로 일치해도 된다. 예를 들어 forward는 앞으로 보고 앞으로 가고, backward는 뒤로 물러나는 이동으로 처리할 수 있다.

하지만 스트레이프는 root 이동 방향과 몸이 보는 방향이 분리되어야 한다. 좌우로 움직여도 몸은 상대 방향 또는 전방을 유지해야 한다. 그러므로 스트레이프에서는 root2d path만 주면 부족하고, global root heading을 고정하거나 전방 유지 조건을 같이 줘야 한다.

이 때문에 문서의 constraint 구조를 다음처럼 나눴다.

```text
Free move:
- root2d follows GASP-like movement path
- heading follows movement direction or authored rotation

Strafe:
- root2d moves left/right/diagonal
- heading remains forward
```

### seed sweep을 먼저 하는 이유

Kimodo 결과는 prompt와 constraint가 같아도 seed에 따라 품질이 달라질 수 있다. 단일 seed에서 좋아 보이는 클립 하나를 고르는 것은 대량생산 가능성 검증이 아니다.

우리의 성공 조건은 다음에 가깝다.

- 같은 조건에서 일정 비율 이상 쓸 만한 샘플이 나오는가
- 방향별 결과가 같은 locomotion set처럼 보이는가
- 실패 유형이 후처리나 constraint 수정으로 줄어드는가
- FBX 브릿지를 거쳐 UE까지 반복 가능하게 들어가는가

그래서 1차는 방향별 8~16 seed를 권장했다.

### 90 frame을 먼저 보는 이유

Motion Matching용 이동 세트는 보행 주기와 위상이 중요하다. 너무 긴 클립부터 만들면 실패 원인을 보기 어렵고, 너무 짧으면 안정된 gait를 확인하기 어렵다.

1차 90 frame은 30fps 기준 약 3초라서 다음을 빠르게 확인하기 좋다.

- stance 유지
- root path 추종
- foot skating
- heading 유지
- FBX 변환 가능성

90 frame이 가능성이 있으면 150 frame 이상으로 늘려 3 cycle steady loop 가능성과 세트 정합성을 확인한다.

### FBX 브릿지 계약을 문서에 넣은 이유

현재 Claude가 FBX 브릿지를 개발 중이므로, Kimodo 실험 문서가 단순 prompt 목록으로 끝나면 협업 포인트가 비어버린다. Kimodo 출력이 UE에서 검증 가능한 AnimSequence가 되려면 브릿지가 어떤 입력과 메타데이터를 받아야 하는지 먼저 맞춰야 한다.

그래서 문서에 다음 계약을 넣었다.

- raw motion file
- skeleton type
- fps / frame count
- root transform track
- joint transform tracks
- prompt / direction / seed / constraints metadata
- FBX output path
- conversion log

이 정보가 있어야 Kimodo 결과가 실패했을 때 원인이 prompt인지, constraint인지, skeleton 변환인지, FBX export인지, UE import인지 나눠볼 수 있다.

### 성공 판정을 보수적으로 잡은 이유

이 R&D의 목표는 보기 좋은 클립 하나가 아니라 Motion Matching용 세트 생산 가능성이다. 그래서 통과 기준을 다음처럼 나눴다.

- Kimodo 단계: prompt와 constraints를 지키는가
- FBX/UE 단계: 깨지지 않고 들어오는가
- Motion Matching 단계: 같은 세트로 정합 가능한가

이렇게 나누면 실패해도 다음 조치가 분명해진다. 예를 들어 자세가 풀리면 key pose 문제이고, UE에서 무너지면 FBX/retarget 문제이고, 방향별 cadence가 제각각이면 batch 조건이나 loop 설계 문제다.
## 10. 실패 유형과 다음 조치

| 실패 유형 | 의미 | 다음 조치 |
| --- | --- | --- |
| 가드 자세가 풀림 | prompt만으로 stance 유지 실패 | guard key pose 수를 늘리거나 constraint weight 조정 |
| 상체만 가드가 됨 | full-body stance가 약함 | pelvis/leg pose가 포함된 key pose 사용 |
| 스트레이프가 몸을 돌려버림 | heading 제약 부족 | global root heading 고정 |
| root path를 무시함 | trajectory constraint 약함 | root2d sampling/scale/weight 확인 |
| foot skating 심함 | 생성 또는 후처리 문제 | postprocess 확인, speed/length 조정 |
| UE import 후 자세 붕괴 | retarget/FBX 브릿지 문제 | skeleton mapping, rest pose, unit, root transform 확인 |
| cadence가 제각각 | MM 세트로 부적합 | 같은 길이/속도/phase 조건으로 재생성 |

## 11. 실험 기록 템플릿

```markdown
# Experiment: guard_forward_seed_sweep_001

Date: 2026-07-06
Gate: stance / direction / FBX bridge / Motion Matching integration

Kimodo:
- repo/version:
- checkpoint:
- skeleton:
- fps:
- length:

Prompt:

Constraints:
- root2d source:
- heading:
- key poses:
- seed range:

Outputs:
- raw output:
- FBX output:
- preview:
- metadata:

Result:
- pass/fail:
- reason:
- visual notes:
- root path notes:
- foot contact notes:
- UE import notes:

Next:
```

## 베이스라인 비교 원칙

이 R&D에서는 처음부터 설계된 제약 기반 생성만 믿지 않는다. 사용자가 많은 배경 정보와 제약 조건을 제공했기 때문에, 그 정보가 실제로 품질을 올리는지 아니면 Kimodo의 자연스러운 생성 능력을 과하게 묶는지 반드시 비교한다.

따라서 모든 주요 방향은 가능하면 두 트랙으로 생성한다.

### Track A: 최소 정보 베이스라인

목적은 Kimodo가 거의 자체 능력만으로 가드 로코모션을 얼마나 잘 만드는지 확인하는 것이다.

특징:

- 짧은 prompt만 사용
- full-body guard key pose 없음 또는 최소화
- root2d 없음 또는 약한 waypoint만 사용
- heading constraint 없음 또는 최소화
- Kimodo의 자연스러운 footwork를 관찰

예시 prompt:

```text
A person walks forward in a defensive fighting guard stance.
```

```text
A person sidesteps left in a defensive fighting guard stance, facing forward.
```

```text
A person stands in a defensive fighting guard stance, shifting weight subtly.
```

Track A에서 볼 것:

- Kimodo가 `defensive fighting guard stance`를 스스로 이해하는가
- 프롬프트만으로 하체/골반 stance가 바뀌는가
- 일반 걷기 위에 손만 올리는 결과로 퇴화하는가
- 이동 방향과 스트레이프 heading을 자연스럽게 구분하는가
- seed에 따른 품질 편차가 어느 정도인가

### Track B: 게임 제약 기반 생성

목적은 게임에 넣을 수 있는 형태로 통제 가능한 가드 로코모션을 만들 수 있는지 확인하는 것이다.

특징:

- prompt 사용
- GASP에서 추출한 root2d trajectory 사용
- 스트레이프에서는 heading 고정
- full-body guard key pose 사용
- seed sweep으로 방향별 안정성 확인
- FBX 브릿지와 UE import까지 연결

예시 구성:

```text
Prompt:
A person sidesteps left in a defensive fighting guard stance, keeping the torso facing forward.

Constraints:
- root2d from converted GASP trajectory
- global root heading fixed forward
- full-body guard key pose at frame 0
- full-body guard key pose at frame 45
- full-body guard key pose at frame 89
```

Track B에서 볼 것:

- GASP root path를 따르는가
- heading 제약이 스트레이프에서 유지되는가
- full-body guard pose가 이동 중 풀리지 않는가
- constraint가 footwork를 부자연스럽게 만들지 않는가
- FBX/UE까지 반복 가능한 파이프라인이 되는가

### 비교 판정

두 트랙을 비교해서 다음처럼 판단한다.

| 결과 | 해석 | 다음 조치 |
| --- | --- | --- |
| Track A가 더 좋음 | 제약이 너무 강하거나 잘못 설계됨 | root2d/key pose/heading 제약을 약화하거나 단순화 |
| Track B가 더 좋음 | 제공한 정보와 제약이 실제로 품질을 개선함 | Track B 구조를 기준 파이프라인으로 승격 |
| 둘 다 나쁨 | Kimodo 적합성 또는 retarget/pose 설계 자체를 재검토 | prompt, skeleton, key pose, 출력 포맷을 다시 검증 |
| A는 자연스럽고 B는 통제됨 | A를 참고해 B의 제약 강도를 조정 | natural baseline에서 cadence/footwork 힌트를 추출 |
| A는 예쁘지만 UE 기준 불합격 | 보기 좋은 샘플과 게임용 샘플의 차이가 큼 | UE/Motion Matching 기준을 우선 |

### 문서화 규칙

실험 기록에는 반드시 Track A와 Track B를 구분해서 남긴다.

```text
track: A_minimal_baseline
track: B_game_constrained
```

두 트랙을 같은 방향, 같은 길이, 같은 seed range로 비교할 수 있으면 가장 좋다.

예시:

```text
direction: left_strafe
length: 90 frames
fps: 30
seed range: 0-7
Track A prompt-only result: 2/8 usable
Track B constrained result: 5/8 usable
Decision: keep Track B, reduce heading constraint strength next batch
```

이 비교군을 넣는 이유는 결론 편향을 막기 위해서다. 많은 배경 정보가 실험 설계를 더 정확하게 만들 수 있지만, 동시에 Kimodo가 원래 잘할 수 있는 방식을 과하게 제한할 수도 있다. 그러므로 베이스라인을 먼저 또는 병렬로 뽑아서, 제약 기반 설계가 실제 개선인지 항상 확인한다.
## 12. 1차 실행 순서

1. UE에서 GASP forward, backward, left/right movement trajectory를 추출한다.
2. 추출 결과를 Kimodo root2d meter 좌표로 변환한다.
3. guard idle key pose를 하나 준비한다.
4. idle, forward, right strafe 세 방향만 먼저 생성한다.
5. 각 방향 8 seeds를 생성한다.
6. Kimodo preview에서 stance 유지와 root path 추종을 본다.
7. 가장 덜 망가진 샘플 2개씩 FBX 브릿지로 넘긴다.
8. UE AnimSequence import를 확인한다.
9. 실패 유형을 표로 기록한다.
10. 다음 배치에서 prompt, key pose, heading, root2d scale을 조정한다.

## 참고 출처

아래 자료는 2026-07-06 기준 확인한 공개 자료다. 실제 설치/API/체크포인트는 작업 시점에 다시 확인한다.

- NVIDIA Kimodo project page: https://research.nvidia.com/labs/sil/projects/kimodo/
- Kimodo GitHub: https://github.com/nv-tlabs/kimodo
- Kimodo constraints docs: https://research.nvidia.com/labs/sil/projects/kimodo/docs/key_concepts/constraints.html
- Kimodo constraint JSON guide: https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/constraints.html
- Kimodo CLI guide: https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/cli.html
- Kimodo limitations / best practices: https://research.nvidia.com/labs/sil/projects/kimodo/docs/key_concepts/limitations.html


