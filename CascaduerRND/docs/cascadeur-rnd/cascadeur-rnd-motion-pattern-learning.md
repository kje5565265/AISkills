# Motion Pattern Learning

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> 2026-06-18 현재 해석:
> 이 문서는 걷기, 회전, 방향 전환의 실제 움직임 패턴을 추출하고,
> 그 결과를 Codex가 가이드포즈 생성과 검증에 사용할 수 있는 규칙으로 축적하기 위한 R&D 노트다.
>
> 더 정확히는 Codex, Claude 같은 AI가 2족보행을 하는 인간형 캐릭터가 실제로 어떻게 움직이는지
> 이미 제작되어 있는 애니메이션 파일을 통해 학습하기 위한 문서다.
> 사용자의 언어 설명, 그림, 직관만으로 포즈를 상상하지 않고,
> 실제 제작된 모션에서 반복되는 발, 골반, 상체, COM, 무기 자세의 관계를 관찰하고 규칙화한다.
>
> 입력 자료는 특정 포맷으로 제한하지 않는다.
> 애니메이터가 만든 `.casc` 원본, UE/GASP `AnimSequence` 분석 결과,
> Cascadeur 자동 생성 결과, 사용자가 직접 수정한 참고 포즈를 모두 기록할 수 있다.

## 1. 배경

현재 R&D는 다음 흐름까지 진행되었다.

1. AI Inbetweening / AutoPhysics를 사용한 정면 걷기 생성은 어느 정도 가능성을 확인했다.
2. L/R/B 및 45도 회전 계열을 제작해봤다.
3. L 회전은 자연스럽게 잘 나왔다.
4. R 회전에서는 다리 겹침과 꼬임이 반복적으로 발생했다.
5. R 회전의 문제는 "중간 가이드포즈가 부족하다"는 쪽으로 결론이 났다.

문제는 그 다음 단계다.

사용자는 실제 몸으로 회전 동작을 테스트하고, 그림과 설명으로 필요한 발 위치, 발끝 방향, 골반과 상체 회전 의도를 전달했다. 하지만 Codex가 이를 사람의 움직임 직관처럼 바로 이해해 가이드포즈를 안정적으로 만드는 데 한계가 있었다.

따라서 앞으로는 "자연스러운 포즈를 상상해서 만든다"가 아니라, 실제 모션 자료에서 반복되는 움직임 패턴을 측정하고, 그 패턴을 규칙으로 축적한 뒤 가이드포즈 생성과 검증에 사용한다.

## 2. 핵심 방향

GASP/UE trajectory는 이동 의도와 타이밍 참고 자료로 사용한다.

전투 자세 포즈의 기준은 애니메이터가 만든 원본 모션과 우리가 검증한 Cascadeur 결과에서 추출한다.

중요한 구분:

- UE/GASP sequence: 이동 방향, 회전 구간, 속도 변화, 대략적인 접지 타이밍을 얻는 참고 데이터
- Animator source motion: 전투 자세에서 발, 골반, 상체, 무기의 실제 관계를 학습하는 기준 데이터
- Verified generated motion: AI Inbetweening / AutoPhysics 결과 중 실제로 좋았던 구간에서 재사용 가능한 패턴을 얻는 데이터
- Codex generated pose: 위 데이터에서 추출한 패턴과 규칙을 만족해야 하는 후보 데이터

이 R&D의 목표는 GASP 본 트랜스폼을 그대로 복사하는 것이 아니다.

목표는 여러 모션 자료에서 다음 규칙을 뽑는 것이다.

- 특정 방향 전환에서 어느 발이 지지발이 되는가
- 지지발과 스윙발의 상대 위치가 어떻게 바뀌는가
- 발끝 방향은 몸통/골반 회전보다 먼저 열리는가, 나중에 따라오는가
- COM/root/pelvis가 지지발 기준 어디를 지나가는가
- 다리가 겹치지 않는 swing path는 어떤 형태인가
- 회전이 끝나고 걷기로 이어질 때 어느 발이 앞에 있어야 자연스러운가

### 2.1 분석 관점

이 문서에서 분석하는 대상은 파일 포맷 자체가 아니다.

중요한 것은 실제 사람이 만든 인간형 모델의 애니메이션 동작이다. `.casc` 파일, UE/GASP `AnimSequence`, 검증된 생성 결과, 사용자가 수정한 참고 포즈는 모두 그 움직임을 관찰하기 위한 입력 자료다.

현재 R&D의 목표는 애니메이터가 만든 Cascadeur 포즈를 찾아서 복사하는 것이 아니다. 사람이 직접 만들어줘야 했던 중간 가이드포즈를 AI가 만들 수 있는지 검증하는 것이다.

따라서 각 자료에서 뽑아야 하는 것은 "이 프레임의 전신 포즈를 가져온다"가 아니라 다음과 같은 움직임 문법이다.

- 특정 상황에서 어느 발이 지지발이 되는가
- 스윙발이 몸 앞이나 옆을 어떤 경로로 지나가는가
- 발끝은 언제 열리고, 골반과 상체는 어느 순서로 따라오는가
- COM/root/pelvis는 지지발 기준 어디를 지나가는가
- 무기와 상체 방향은 회전 의도와 어떻게 분리되거나 결합되는가
- 회전이 끝난 뒤 다음 보행 phase로 어떻게 연결되는가

특히 0번 포즈나 시작 포즈가 항상 우리가 생성하려는 시작 상태와 같다고 가정하면 안 된다. 한 애니메이션 시퀀스의 특정 프레임 번호는 절대 규칙이 아니라, 그 샘플에서 관찰된 phase evidence로만 취급한다.

패턴으로 승격할 수 있는 것은 여러 자료에서 반복되는 구조뿐이다. 한 파일에서 얻은 `15f turn_exit` 같은 값은 곧바로 규칙이 아니라, 다른 L/R/180도/redirect/전투 보행 자료와 비교해야 하는 후보 관찰이다.

이 관점에서 입력 자료의 역할은 다음처럼 나눈다.

- UE/GASP `AnimSequence`: 이동 의도, 회전 타이밍, root yaw, 속도 변화, contact 후보, transition contract를 얻는다.
- Cascadeur `.casc`: 사람이 만든 인간형 전신 움직임에서 발, 무릎, 골반, 상체, COM, 무기 관계를 관찰한다.
- Verified generated motion: AI가 만든 결과 중 실제로 성공한 구간에서 재사용 가능한 조건과 검증 기준을 얻는다.
- User-edited reference pose: 사용자의 의도와 목표 발 위치 관계를 해석하는 참고 자료로만 사용한다.

가이드포즈 생성의 단위는 파일이나 프레임 번호가 아니라 다음 구조다.

```text
상황 -> 지지발 -> 스윙 경로 -> 골반/상체/무기 관계 -> 다음 phase 연결 조건
```

즉 Motion Pattern Learning은 포즈 데이터베이스를 복사하는 작업이 아니라, AI가 새 가이드포즈를 만들 때 만족해야 할 조건을 축적하는 작업이다.

## 3. 분석 자료

분석 자료는 다음 범주로 나눈다.

### 3.1 Animator Source Motion

애니메이터가 만든 원본 모션이다.

현재 확인된 대상:

- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_Combat_Walk_Loop_F.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_Combat_Turn_InPoint_L.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_Combat_Turn_InPoint_R.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_F.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_B.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_FL.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_FR.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_BL.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_BR.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_LL.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_CombatIdle_to_Walk_redirect_RR.casc`

### 3.2 UE/GASP Sequence Analysis

UE/GASP 원본 `AnimSequence` 또는 그 분석 결과다.

여기서 얻을 것은 포즈 정답이 아니라 이동 의도와 타이밍 힌트다.

- root trajectory
- facing direction
- speed curve
- angular velocity
- contact timing hint
- turn start/end frame
- direction mode

### 3.3 Verified Generated Motion

우리가 Cascadeur AI Inbetweening / AutoPhysics로 생성했고, 사용자가 실제로 "좋다"고 판단한 구간이다.

예시:

- 정면 걷기 v4의 0~60 구간
- L 회전 성공 구간
- 오른쪽 회전 의도가 잘 보였던 `right_turn_f012_guide_facing_structural_v10`

## 4. 추출할 데이터

각 모션 자료에서 가능한 범위 내에서 다음 값을 추출한다.

- Center of Mass 또는 pelvis 위치
- pelvis yaw 추정값
- torso/shoulder yaw 추정값
- left/right foot center
- left/right ball/toe 방향
- left/right foot 간격
- left/right leg segment 교차 여부
- 발바닥 ground penetration 여부
- 프레임 간 foot 이동량
- 프레임 간 pelvis/COM 이동량
- 지지발 추정
- 스윙발 추정
- 회전 진행률 추정

가능하면 다음 phase도 자동 또는 반자동으로 태깅한다.

- `walk_contact`
- `walk_passing`
- `turn_entry`
- `turn_commit`
- `turn_cross_guard`
- `turn_exit`
- `walk_resume`

## 5. 분석 결과 기록 형식

각 분석 결과는 이 문서에 요약하고, 원본 수치 로그는 `Local\Logs` 아래 JSON으로 남긴다.

기록 형식:

```text
## YYYY-MM-DD 분석: <source>

자료 종류:
- Animator source motion / UE-GASP sequence analysis / Verified generated motion

목적:
- 무엇을 배우려고 분석했는가

입력:
- 원본 파일 또는 분석 JSON
- 분석 프레임 구간

관찰:
- 프레임 N: 어떤 발이 지지하는가
- 프레임 N: 골반/상체/발끝 방향이 어떻게 변하는가
- 프레임 N~M: 다리 교차를 피하는 swing path가 어떻게 생겼는가

추출된 패턴:
- 패턴 1
- 패턴 2
- 패턴 3

가이드포즈 생성에 반영할 내용:
- 어떤 phase 포즈가 필요한가
- 해당 포즈가 만족해야 하는 조건

검증 기준:
- 생성 결과에서 반드시 체크할 값
```

## 6. R 회전 문제에 대한 현재 가설

현재 R 회전 실패는 다음처럼 본다.

- 시작 포즈와 종료 포즈만으로는 AI Inbetweening이 다리 swing path를 제대로 추론하지 못한다.
- 특히 5~17프레임 사이에서 오른발이 회전 방향으로 열리는 과정과 왼발이 앞으로 넘어오는 경로 사이에 `turn_cross_guard` 성격의 가이드포즈가 필요하다.
- 이 가이드포즈는 단순히 오른쪽을 바라보는 포즈가 아니다.
- 오른발은 회전 방향으로 충분히 열려 있고, 몸통/골반/시선은 오른쪽 회전 의도를 보여야 하며, 왼발은 오른발을 뚫지 않는 다음 보행 경로 위에 있어야 한다.

앞으로 이 가설을 애니메이터 원본 모션, UE/GASP sequence 분석, 검증된 생성 결과에서 교차 확인한다.

## 7. Codex 작업 규칙

이 문서 기반 R&D에서는 다음 규칙을 따른다.

- 이전 실패 포즈를 살짝 수정해서 새 포즈라고 부르지 않는다.
- 먼저 필요한 phase와 그 phase의 조건을 정의한다.
- 실제 모션 자료에서 같은 phase의 움직임 패턴을 찾는다.
- 생성 포즈는 해당 phase 조건을 만족하는지 데이터로 검증한다.
- UE/GASP trajectory는 포즈 정답이 아니라 이동 의도와 타이밍 힌트로만 사용한다.
- 사용자가 직접 만든 `NEW.casc` 같은 파일은 그대로 복사하지 않고, 사용자의 의도 설명과 목표 발 위치 관계를 해석하는 참고 자료로만 사용한다.

## 8. 다음 작업

1. `AS_M_Combat_Walk_Loop_F.casc`에서 정면 전투 걷기의 contact/passing/support 패턴을 추출한다.
2. `AS_M_Combat_Turn_InPoint_R.casc`에서 R 회전의 entry/commit/cross_guard/exit 패턴을 추출한다.
3. `AS_M_Combat_Turn_InPoint_L.casc`에서 L 회전 성공 패턴을 추출하고 R 회전과 비교한다.
4. UE/GASP R/L/반원 trajectory 분석 결과를 같은 문서 형식으로 추가한다.
5. 위 결과를 바탕으로 R 회전 가이드포즈 생성 조건을 다시 정의한다.
## 2026-06-18 분석: AS_M_Combat_Walk_Loop_F

자료 종류: Animator Source Motion

입력 파일:

- `C:\UE5\AnimAutomation\Cascadeur_Animater\AS_M_Combat_Walk_Loop_F.casc`

분석 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-AS_M_Combat_Walk_Loop_F-v1.json`

분석 범위:

- 0~100프레임

### 핵심 관찰

이 파일은 정면 전투 걷기 루프 원본으로 볼 수 있다.

가장 중요한 점은 발이 단순히 앞뒤로 교체되는 것이 아니라, 지지발이 비교적 낮은 속도로 버티고 있는 동안 반대발이 빠르게 지나가며 다음 접지 위치로 이동한다는 것이다.

프레임 구간은 다음처럼 반복된다.

- 0: 양발 접지 전환 또는 루프 시작점
- 1~5: 루프 seam / double contact 성격
- 6~16: 왼발 지지, 오른발 스윙
- 17~31: 오른발 지지, 왼발 스윙
- 32~45: 왼발 지지, 오른발 스윙
- 46: 양발 접지 전환
- 47~60: 오른발 지지, 왼발 스윙
- 61: 양발 접지 전환
- 62~75: 왼발 지지, 오른발 스윙
- 76~90: 오른발 지지, 왼발 스윙
- 91~96: 왼발 지지, 오른발 스윙
- 97~100: 후반 passing / airborne 성격으로 분석됨

따라서 이 소스에서 보이는 기본 보행 리듬은 대략 14~15프레임 단위로 지지발이 바뀐다.

### 발 거리와 passing

발 중심 간 거리는 다음 범위로 움직인다.

- 최소: 약 15.1cm
- 최대: 약 107.6cm
- 평균: 약 67.6cm

특히 53프레임과 68프레임은 발 중심 거리가 18cm 미만으로 가까워진다.

하지만 이 분석에서 `xzSegmentIntersectionCount`는 전체 구간에서 0이다.

즉, 이 소스 모션에서는 발이 가까워지는 passing 구간이 존재하지만, 우리가 R 회전 실패에서 봤던 것처럼 다리가 서로 뚫고 지나가는 교차로 해석되지는 않는다.

앞으로 검증할 때는 다음을 구분해야 한다.

- 발이 가까워지는 정상 passing
- 발 중심이 가까우면서 선분 교차 또는 좌우 순서 역전이 발생하는 꼬임

### 접지와 바닥 관통

위험 플래그는 다음처럼 잡혔다.

- 오른발 바닥 관통: 12, 39~42, 68~73
- 왼발 바닥 관통: 25~27, 54~58
- 발 중심 과밀: 53, 68

이 파일은 애니메이터 원본이지만, 발끝 또는 발 일부가 바닥 아래로 들어가는 프레임이 존재한다.

따라서 `발 minY < 0` 자체를 곧바로 실패로 보면 안 된다.

다만 다음 경우는 실패 후보로 본다.

- 바닥 관통이 여러 프레임 지속된다.
- 관통 중인 발이 실제 지지발처럼 보인다.
- 관통과 동시에 발 미끄러짐, 다리 교차, 골반 붕괴가 같이 발생한다.

### 보행 포즈 패턴

이 파일에서 정면 걷기 포즈를 판단할 때 사용할 수 있는 패턴은 다음과 같다.

- 지지발은 속도가 낮고, 스윙발은 15~22cm/frame 수준까지 빠르게 움직일 수 있다.
- passing 구간에서는 두 발의 거리가 15~40cm까지 가까워질 수 있다.
- 좋은 passing은 가까워져도 다리 선분이 교차하지 않는다.
- 접지 또는 넓은 스탠스에서는 두 발 거리가 80~105cm 정도까지 벌어진다.
- 루프 걷기에서는 지지발 전환이 대략 14~15프레임 단위로 반복된다.

### 앞으로의 사용 규칙

이 분석은 포즈를 그대로 복사하기 위한 것이 아니다.

이 파일에서 배울 것은 다음이다.

- 정면 걷기에서 지지발과 스윙발이 바뀌는 시간 폭
- passing 구간에서 허용되는 발 간격
- 발이 가까워져도 꼬이지 않는 조건
- 지지발은 느리고 스윙발은 빠르게 움직이는 속도 관계
- 좋은 걷기 루프에서 반복되는 접지 전환 구조

앞으로 정면 걷기 생성 결과를 검증할 때는 이 값을 기준으로 삼는다.

특히 R/L/B 회전 후 걷기로 이어지는 모션에서는 회전이 끝나는 지점의 발 상태가 이 정면 걷기 패턴에 자연스럽게 연결되는지 확인해야 한다.

## 2026-06-18 분석: MH_M_Neutral_Walk_Reface_Start_F_L_090

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Reface_Start_F_L_090.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Reface_Start_F_L_090.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Reface_Start_F_L_090-ue-summary-v1.json`

분석 범위:

- 0~150프레임
- 30fps, 5.0초

### 핵심 관찰

이 파일은 L 방향으로 방향 전환한 뒤 정면 걷기로 이어지는 UE AnimSequence다.

motion-analysis JSON 기준으로 전체 이동량은 약 1033.1cm이고, 평균 속도는 약 206.6cm/s, 보행 안정 구간의 속도는 약 214cm/s 수준이다.

`summary.directionMode`는 `strafe`로 기록되어 있지만, 이것은 초기 기준 방향에서 보면 이동 방향이 `left`라는 뜻에 가깝다. 실제 패턴 학습 관점에서는 0~15프레임 사이에 root yaw가 약 90도에서 0도로 변하면서 L 방향 회전 의도가 정면 보행 방향으로 정리되는 구간으로 본다.

프레임별 큰 흐름은 다음과 같다.

- 0~1: 양발 접지에 가까운 시작 구간
- 2~9: 오른발 지지, 왼발이 L 진행 방향으로 이동하기 시작
- 10~20: 왼발 지지, 오른발이 따라오며 회전 완료 후 보행으로 연결
- 24~35: 오른발 지지
- 38~49: 왼발 지지
- 53~64: 오른발 지지 성격이 강한 전환 구간
- 68~79: 왼발 지지
- 83~94: 오른발 지지
- 98~109: 왼발 지지
- 113~124: 오른발 지지
- 129~139: 왼발 지지
- 144~150: 오른발 지지

### 회전 타이밍

회전 의도는 초반에 매우 집중되어 있다.

- 0프레임: root yaw 약 90도
- 5프레임: root yaw 약 66.7도
- 10프레임: root yaw 약 23.3도
- 15프레임: root yaw 0도
- 17프레임 이후: root yaw 0도 유지

즉 이 파일에서 L 회전은 0~15프레임 사이에 거의 끝나고, 17프레임 이후는 정면 보행으로 이어지는 구조다.

앞으로 L 회전 후 정면 걷기 생성에서는 15~17프레임 근처를 `turn_exit` 또는 `walk_resume` 연결 계약 지점으로 볼 수 있다. 다만 이것은 UE trajectory의 의도와 타이밍 힌트이지, 전신 포즈를 그대로 복사해야 한다는 뜻은 아니다.

### 접지와 passing

contact 후보 중심 프레임은 다음처럼 반복된다.

- 왼발 contact center: 0, 15, 43, 73, 103, 134
- 오른발 contact center: 4, 29, 55, 62, 88, 118, 147

초반 회전 구간을 지난 뒤에는 대체로 28~31프레임 간격의 보행 리듬이 반복된다.

샘플 프레임 기준으로 발 중심 거리는 passing 구간에서 15~25cm 수준까지 가까워질 수 있다.

- 30프레임: 약 15.5cm
- 45프레임: 약 14.4cm
- 60프레임: 약 23.4cm
- 75프레임: 약 24.9cm
- 90프레임: 약 24.8cm
- 105프레임: 약 22.2cm
- 120프레임: 약 21.8cm
- 150프레임: 약 15.5cm

따라서 이 UE sequence에서도 "발이 가깝다" 자체는 실패 조건이 아니다. 실패 후보는 가까운 발 거리와 함께 다리 선분 교차, 지지발 미끄러짐, 골반 붕괴가 같이 나타나는 경우로 봐야 한다.

### 추출한 패턴

- `turn_entry`는 양발 접지에 가까운 상태에서 시작한다.
- `turn_commit`은 오른발 지지 상태에서 왼발이 L 진행 방향으로 먼저 열리며 진행된다.
- `turn_exit`는 15프레임 근처의 왼발 지지 상태로 볼 수 있다.
- `walk_resume`은 17~20프레임 이후 오른발이 따라오며 정면 보행 리듬으로 들어가는 구간이다.
- 회전 후 걷기에서는 회전이 끝난 직후 바로 큰 보폭을 요구하지 않고, 지지발을 기준으로 swing foot이 다음 보행 리듬에 합류한다.

### 가이드포즈 생성에 반영할 내용

L 방향 회전 후 정면 걷기에서는 0, 5, 10, 15, 20프레임에 해당하는 의미를 구분해야 한다.

- 0: 시작 contact / 방향 전환 준비
- 5: 회전이 이미 진행 중이며 지지발이 안정되어야 하는 지점
- 10: root yaw가 거의 절반 이상 풀리고, 다음 지지발 전환을 준비하는 지점
- 15: 회전 완료 계약 지점
- 20: 회전 포즈가 아니라 걷기 재개 포즈로 판단해야 하는 지점

이 패턴은 R 회전 문제와 비교할 때 중요하다. R 회전에서도 단순히 끝 방향을 바라보는 포즈 하나만 추가하는 것이 아니라, 0~15프레임 사이에 지지발을 유지하면서 swing foot이 회전 방향으로 안전하게 통과하는 중간 `turn_cross_guard`가 필요하다.

### 검증 기준

이 sequence를 참고할 때는 다음을 확인한다.

- 생성 결과의 root yaw가 0~15프레임 수준의 짧은 구간에서 회전 의도를 정리하는가
- 회전 완료 직후 support phase가 다음 걷기 리듬으로 자연스럽게 연결되는가
- passing에서 발 거리가 가까워지는 것을 즉시 실패로 보지 않고, 실제 다리 교차와 함께 판단하는가
- UE trajectory를 전신 포즈 정답으로 복사하지 않고, 이동 의도와 timing contract로만 사용하는가

## 2026-06-18 분석: MH_M_Neutral_Walk_Reface_Start_F_R_090

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Reface_Start_F_R_090.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Reface_Start_F_R_090-ue-summary-v1.json`

### 핵심 관찰

이 파일은 `F_L_090`의 R 방향 대응 샘플이다.

전체 길이와 이동량은 `F_L_090`과 거의 같다.

- 151프레임, 5.0초, 30fps
- 전체 이동량 약 1033.1cm
- 평균 속도 약 206.6cm/s
- 안정 보행 구간 속도 약 214cm/s

회전 타이밍은 0~15프레임에 집중된다.

- 0프레임: root yaw 약 -90도
- 5프레임: root yaw 약 -66.7도
- 10프레임: root yaw 약 -23.3도
- 12프레임: root yaw 약 -9.4도
- 15프레임: root yaw 0도
- 17프레임 이후: root yaw 0도 유지

초반 support 흐름은 다음과 같다.

- 0~1: 양발 접지
- 2~8: 왼발 지지
- 9~11: 오른발 지지 후보
- 12~20: 오른발 지지

따라서 R90에서는 12~17프레임이 중요한 `turn_cross_guard` 후보 구간이다. 이 구간에서는 root yaw가 거의 정리되고 있으며, support가 오른발로 넘어가고, 왼발은 다음 보행으로 들어갈 경로를 가져야 한다.

### 추출한 패턴

- R90도 L90과 마찬가지로 0~15프레임 사이에 회전 의도를 대부분 정리한다.
- L90의 `turn_exit`가 왼발 지지 쪽이었다면, R90의 `turn_exit`는 오른발 지지 쪽으로 나타난다.
- 12~20프레임의 오른발 지지는 R 회전 후 걷기 재개를 위해 중요한 계약 구간이다.
- 이후 보행 리듬은 기존 정면 걷기와 유사하게 28~31프레임 간격으로 반복된다.

### 가이드포즈 생성에 반영할 내용

R90 생성에서 단순히 끝 방향을 바라보는 포즈만 넣으면 부족하다.

필요한 것은 12~17프레임 사이에 다음 조건을 만족하는 중간 phase다.

- 오른발은 지지축처럼 안정되어야 한다.
- 왼발은 오른발을 뚫지 않는 경로로 다음 보행 위치로 넘어가야 한다.
- root yaw는 거의 0도에 가까워지지만, 몸 전체가 갑자기 정면 걷기 포즈로 붕괴하면 안 된다.
- 발 거리가 가까운 순간은 허용될 수 있지만, 다리 선분 교차와 함께 나타나면 실패 후보로 본다.

## 2026-06-18 분석: MH_M_Neutral_Walk_Reface_Start_F_R_180

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Reface_Start_F_R_180.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Reface_Start_F_R_180.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Reface_Start_F_R_180-ue-summary-v1.json`

### 핵심 관찰

이 파일은 R 방향 180도 reface 후 걷기 샘플이다.

기본 이동량과 속도는 R90/L90 계열과 같다.

- 151프레임, 5.0초, 30fps
- 전체 이동량 약 1033.1cm
- 평균 속도 약 206.6cm/s
- 안정 보행 구간 속도 약 214cm/s

R180은 R90보다 회전 정리 구간이 길다.

- 0프레임: root yaw 약 -180도
- 5프레임: root yaw 약 -151.9도
- 10프레임: root yaw 약 -90도
- 12프레임: root yaw 약 -63.4도
- 15프레임: root yaw 약 -28.1도
- 17프레임: root yaw 약 -10.9도
- 20프레임: root yaw 0도

초반 support 흐름은 다음과 같다.

- 0~1: 양발 접지
- 2~11: 왼발 지지
- 12: 양발 접지 또는 전환 계약 지점
- 13~16: 오른발 지지
- 17~20: 오른발 지지 후보

R180에서는 12프레임이 큰 의미를 가진다. 180도 회전 중반을 지나며 support가 왼발에서 오른발로 넘어가는 전환점으로 볼 수 있고, 이후 13~20프레임이 `turn_cross_guard`와 `turn_exit`를 겸한다.

### 추출한 패턴

- 90도 reface는 0~15프레임에 회전이 끝나지만, 180도 reface는 0~20프레임을 쓴다.
- 큰 회전에서는 중간에 양발 또는 전환 성격의 계약 지점이 더 중요하다.
- 12프레임의 전환 지점을 건너뛰면 AI가 13~20프레임에서 어떤 발을 지지축으로 삼아야 하는지 헷갈릴 가능성이 높다.
- R180은 R90보다 더 긴 `turn_cross_guard` 구간을 요구한다.

### 가이드포즈 생성에 반영할 내용

R180 계열에서는 0, 10, 12, 15, 20프레임 의미를 구분해야 한다.

- 0: 반대 방향 시작 contact
- 10: 회전량 절반 통과 지점
- 12: support 전환 계약 지점
- 15: 회전 완료 직전 cross-guard 지점
- 20: 걷기 재개 계약 지점

R 회전 실패를 고칠 때 180도 샘플은 "중간 가이드포즈가 왜 필요한가"를 보여준다. 회전량이 클수록 단순 시작/끝 보간이 아니라 중간 support 전환 지점을 명시해야 한다.

## 2026-06-18 분석: MH_M_Neutral_Walk_Reface_Start_F_L_180

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Reface_Start_F_L_180.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Reface_Start_F_L_180.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Reface_Start_F_L_180-ue-summary-v1.json`

### 핵심 관찰

이 파일은 L 방향 180도 reface 후 걷기 샘플이다. 이번 작업에서 UE MCP를 통해 새 motion-analysis JSON을 생성했다.

기본 이동량과 속도는 R180과 같다.

- 151프레임, 5.0초, 30fps
- 전체 이동량 약 1033.1cm
- 평균 속도 약 206.6cm/s
- 안정 보행 구간 속도 약 214cm/s

L180도 0~20프레임 사이에 회전이 정리된다.

- 0프레임: root yaw 약 180도
- 5프레임: root yaw 약 151.9도
- 10프레임: root yaw 약 90도
- 12프레임: root yaw 약 63.4도
- 15프레임: root yaw 약 28.1도
- 17프레임: root yaw 약 10.9도
- 20프레임: root yaw 0도

초반 support 흐름은 R180과 반대로 나타난다.

- 0~1: 양발 접지
- 2~5, 11: 오른발 지지
- 8~10: 왼발 지지 후보
- 12~21: 왼발 지지

즉 R180과 L180은 회전 방향이 바뀌면서 초반 지지발 구조가 좌우로 바뀐다. 이것은 프레임 번호를 그대로 복사하지 말고, "회전 방향 기준 지지발/스윙발 관계"로 해석해야 한다는 근거다.

### 추출한 패턴

- L180도 R180처럼 0~20프레임의 긴 회전 계약을 가진다.
- L180의 12~21프레임은 왼발 지지 기반의 `turn_exit` / `walk_resume` 연결 구간으로 볼 수 있다.
- R180과 L180의 공통점은 회전량 180도에서는 90도보다 긴 중간 전환 phase가 필요하다는 점이다.
- 차이점은 support side가 회전 방향에 맞춰 반전된다는 점이다.

### 가이드포즈 생성에 반영할 내용

180도 회전 가이드포즈는 좌우 프레임 번호를 기계적으로 반전해서 만들면 안 된다.

AI가 만들어야 하는 것은 다음 조건이다.

- 회전 중반에서 support 전환 계약 지점이 있어야 한다.
- 회전 방향에 따라 지지발과 스윙발 역할이 바뀌어야 한다.
- 20프레임 근처는 회전 포즈가 아니라 보행 재개 포즈로 판단해야 한다.
- R180/L180 비교를 통해 "방향별 support-side swap"을 명시적으로 검증해야 한다.

## 2026-06-18 비교: F_R_090 / F_R_180 / F_L_180

세 UE sequence의 공통점은 이동량과 보행 재개 리듬이 거의 같다는 점이다. 차이는 초반 회전 계약 구간에 있다.

- R90: 0~15프레임에 회전이 끝나고, 12~20프레임의 오른발 지지 구간이 중요하다.
- R180: 0~20프레임에 회전이 끝나며, 12프레임 전환 계약과 13~20프레임 오른발 지지/후보 구간이 중요하다.
- L180: 0~20프레임에 회전이 끝나며, 12~21프레임 왼발 지지 구간이 중요하다.

이 비교에서 얻은 가장 중요한 학습은 다음과 같다.

회전량이 커질수록 중간 phase가 더 중요해진다. 90도는 0~15프레임 안에서 빠르게 정리되지만, 180도는 0~20프레임과 12프레임 전후의 support 전환 계약을 필요로 한다.

또한 방향이 바뀌면 프레임 번호보다 지지발/스윙발 역할을 다시 해석해야 한다. `R180`과 `L180`은 같은 180도 구조를 가지지만, 핵심 support side가 반대로 나타난다.

따라서 R 회전 가이드포즈 생성에서 중요한 것은 특정 프레임의 포즈 복사가 아니라 다음 조건이다.

- 회전량에 맞는 중간 phase 개수
- 회전 방향에 맞는 support-side 선택
- swing foot이 지지발을 뚫지 않는 통과 경로
- 회전 완료 후 다음 걷기 cadence로 들어가는 `walk_resume` 계약

## 2026-06-18 분석: MH_M_Neutral_Walk_Turn_R_090_Lfoot

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Turn_R_090_Lfoot.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Turn_R_090_Lfoot.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Turn_R_090_Lfoot-ue-summary-v1.json`

### 핵심 관찰

이 파일은 R90 `Reface_Start`처럼 시작하자마자 방향을 정리하는 샘플이 아니다. 전체 루트 yaw 변화량은 약 +90도지만, 0프레임부터 바로 회전하지 않고 초반 보행 phase를 유지한 뒤 중반에서 회전을 커밋한다.

- 141프레임, 약 4.67초, 30fps
- 평균 속도 약 213.6cm/s
- 전체 2D 이동 거리 약 996.7cm
- net root yaw 약 +90도
- 이동 모드는 `curve`

support 흐름은 다음처럼 읽을 수 있다.

- 0: 양발 접지 성격
- 1~12: 왼발 지지
- 14~15: 오른발 지지 후보
- 16~28: 오른발 지지
- 29~30: 왼발 지지 후보
- 31~36: 왼발 지지/후보 혼합
- 38~49: 오른발 지지 중심
- 50~63: 왼발 지지로 정리

루트 yaw는 초반에 거의 0도를 유지하다가 29프레임 이후부터 강하게 변한다.

- 29프레임: root yaw 약 0.4도
- 35프레임: root yaw 약 14.9도
- 38프레임: root yaw 약 34.9도
- 43프레임: root yaw 약 73.9도
- 45프레임: root yaw 약 84.6도
- 50프레임: root yaw 약 90도

즉 이 샘플의 중요한 학습 포인트는 `turn_start`가 파일 시작점이 아니라는 점이다. 실제 가이드포즈 생성에서는 0프레임부터 회전 자세를 만들면 이 애니메이션의 의도와 다르게 보일 수 있다. Lfoot 변형에서는 왼발 지지로 보행을 시작하고, 오른발 지지 구간에서 회전을 본격적으로 커밋한 다음, 50프레임 근처부터 왼쪽 방향 보행으로 안정화된다.

### 추출된 패턴

- `Turn_R_090_Lfoot`는 R90이지만 `Reface_Start_F_R_090`보다 회전 커밋이 늦다.
- 초반 1~12프레임의 왼발 지지는 회전 준비라기보다 기존 보행 cadence 유지에 가깝다.
- 실제 회전 커밋은 대략 35~50프레임이며, 이 구간에서 root yaw가 약 15도에서 90도까지 정리된다.
- 50프레임 이후는 `turn_exit`가 아니라 이미 새 방향 보행으로 들어간 상태로 봐야 한다.
- 최소 발 중심 거리는 103프레임 근처 약 13.4cm로 매우 가깝지만, 후반 정상 passing 후보이며 그 자체로 다리 꼬임 실패가 아니다.

### 가이드포즈 생성에 반영할 내용

이 샘플은 "R90 회전"이라도 항상 초반 0~15프레임에 끝나는 것은 아니라는 반례다.

AI가 Turn 계열 가이드포즈를 만들 때는 다음을 먼저 결정해야 한다.

- 이 동작이 즉시 방향 전환인지, 걷다가 늦게 회전하는 `turn_commit`인지
- 시작 지지발이 회전 방향을 바로 만들고 있는지, 아니면 기존 cadence를 유지하고 있는지
- yaw 변화가 집중되는 구간에서 지지발이 바뀌는지, 아니면 한쪽 지지 위에서 몸통이 돌아가는지
- 새 방향으로 정착한 뒤에도 같은 보행 속도와 cadence가 유지되는지

## 2026-06-18 분석: MH_M_Neutral_Walk_Turn_R_090_Rfoot

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Turn_R_090_Rfoot.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Turn_R_090_Rfoot.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Turn_R_090_Rfoot-ue-summary-v1.json`

### 핵심 관찰

이 파일도 R90 곡선 회전 보행이지만, Lfoot 변형보다 더 앞으로 진행한 뒤 왼쪽 방향으로 휘어 들어가는 성격이 강하다.

- 142프레임, 약 4.7초, 30fps
- 평균 속도 약 213.6cm/s
- 전체 2D 이동 거리 약 1003.8cm
- net root yaw 약 +90도
- 이동 모드는 `curve`
- 시작 이동 방향은 `forward`, 종료 이동 방향은 `left`

support 흐름은 다음처럼 읽을 수 있다.

- 0~10: 왼발 지지
- 11~13: 오른발 지지 후보
- 14~25: 오른발 지지
- 26~28: 왼발 지지 후보
- 29~39: 왼발 지지
- 40~47: 오른발 지지/후보 혼합
- 48~55: 왼발 지지/후보 혼합
- 57~67: 오른발 지지

루트 yaw는 Lfoot 변형보다 조금 더 늦게 강하게 변한다.

- 35프레임: root yaw 약 -0.2도
- 43프레임: root yaw 약 27.9도
- 45프레임: root yaw 약 40.9도
- 50프레임: root yaw 약 63.5도
- 55프레임: root yaw 약 80.3도
- 60프레임: root yaw 약 90.3도

또 하나 중요한 점은 초반에도 발 중심 거리가 매우 가까워지는 정상 passing 후보가 있다는 것이다.

- 5프레임: 발 중심 거리 약 14.2cm, 왼발 지지
- 20프레임: 발 중심 거리 약 15.7cm, 오른발 지지
- 최소 발 중심 거리: 105프레임 근처 약 11.8cm

따라서 이 계열에서도 발 중심이 10~15cm대로 가까워지는 것만으로 실패 판정하면 안 된다. 실제 실패 판정은 발 중심 거리, 다리 segment 교차, 지지발 미끄러짐, 골반 붕괴를 함께 봐야 한다.

### 추출된 패턴

- `Turn_R_090_Rfoot`는 시작 직후 왼발 지지로 cadence를 유지하고, 오른발 지지 phase를 거친 뒤, 40~60프레임에서 회전을 강하게 커밋한다.
- Lfoot 변형의 주요 회전 커밋이 35~50프레임이었다면, Rfoot 변형은 40~60프레임으로 더 늦다.
- Rfoot 변형은 시작 이동 방향이 더 `forward`에 가깝고, 이후 `left` 방향으로 휘어 들어간다.
- close passing은 초반과 후반 모두 나타나며, 정상 보행 phase 안에 포함될 수 있다.

### 가이드포즈 생성에 반영할 내용

R 회전 실패를 막기 위해서는 "오른쪽으로 돌린다"는 문장만으로 중간 포즈를 만들면 부족하다. 이 파일은 회전 커밋 전까지 보행 cadence를 충분히 유지한 뒤, 지지발 phase에 맞춰 yaw를 누적하는 샘플이다.

AI가 참고해야 할 조건은 다음이다.

- Rfoot/Lfoot 이름은 단순 파일명이 아니라 회전이 어느 발 phase에 걸려 정리되는지 알려주는 힌트로 본다.
- Rfoot 변형은 강한 yaw 정리가 40~60프레임에 늦게 나타나므로, 초반 포즈를 과하게 비틀면 안 된다.
- close passing이 있어도 무릎/발목 선이 서로 뚫지 않고, 지지발이 안정적이면 정상 후보로 남긴다.
- 새 방향으로 들어가는 시점은 root yaw가 90도에 도달한 프레임이 아니라, support phase와 이동 방향이 함께 안정화되는 지점으로 판단한다.

## 2026-06-18 분석: MH_M_Neutral_Walk_Arc_F_Small_R

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Arc_F_Small_R.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Arc_F_Small_R.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Arc_F_Small_R-ue-summary-v1.json`

### 핵심 관찰

이 파일은 짧은 reface나 특정 순간의 turn commit이 아니라, 전체 클립에 걸쳐 계속 휘어 걷는 작은 arc 보행이다.

- 111프레임, 약 3.67초, 30fps
- 평균 속도 약 214.3cm/s
- 전체 2D 이동 거리 약 785.6cm
- net root yaw 약 -178.9도
- 이동 모드는 `curve`
- 시작 이동 방향은 `forward_left`, 중간은 `left`, 종료는 `back` 성격

구간별 이동 방향은 다음처럼 나뉜다.

- 0~37: forward-left 성격, 이동 각도 약 -40.9도
- 37~73: left 성격, 이동 각도 약 -101.0도
- 73~110: back 성격, 이동 각도 약 -161.0도

support 흐름은 일반 걷기 cadence에 가깝게 계속 교대한다.

- 0: 양발 접지 성격
- 2~10: 왼발 지지
- 15~25: 오른발 지지
- 29~38: 왼발 지지
- 42~52: 오른발 지지/후보 혼합
- 57~65: 왼발 지지
- 70~80: 오른발 지지
- 84~93: 왼발 지지
- 98~109: 오른발 지지

이 샘플은 회전을 "완료할 특정 프레임"으로 보기 어렵다. root yaw와 이동 방향이 클립 전체에서 계속 변하며, 속도는 거의 일정하게 유지된다.

### 추출된 패턴

- Arc 계열은 `turn_exit`를 찾는 샘플이 아니라, COM/root 경로가 곡선을 타면서 cadence를 유지하는 샘플이다.
- root yaw 변화가 특정 0~15 또는 0~20프레임에 집중되지 않고 전체 클립에 분산된다.
- 발 중심 최소 거리는 76프레임 근처 약 9.8cm까지 내려가지만, 곡선 보행의 close passing 후보로 볼 수 있다.
- 회전 중에도 평균 속도가 거의 214cm/s로 유지되므로, arc 보행의 핵심은 "포즈를 크게 비트는 것"보다 "속도와 발 교대를 유지하며 방향만 계속 바꾸는 것"이다.

### 가이드포즈 생성에 반영할 내용

Arc 샘플은 R 회전 꼬임을 직접 고치는 cross-guard 샘플이라기보다, 자연스러운 곡선 보행을 만들 때 필요한 연속성 샘플이다.

AI가 Arc 계열에서 배워야 할 것은 다음이다.

- 한두 개 중간 포즈로 회전을 해결하려 하지 말고, 매 phase마다 이동 방향과 facing 방향을 조금씩 갱신한다.
- support foot cadence는 일반 걷기처럼 유지하되, 골반과 상체는 다음 이동 방향을 향해 점진적으로 따라간다.
- 발이 가까워지는 passing을 실패로 단정하지 말고, 곡선 경로 안에서 swing foot이 지지발 바깥쪽/앞쪽으로 어떻게 빠지는지 본다.
- `Reface_Start`는 짧은 방향 정렬, `Turn`은 지연된 회전 커밋, `Arc`는 지속 곡선 보행으로 분리해서 학습해야 한다.

## 2026-06-18 비교: Turn_R_090_Lfoot / Turn_R_090_Rfoot / Arc_F_Small_R

이번 3개 샘플은 모두 방향이 바뀌는 보행이지만, 같은 종류의 문제로 묶으면 안 된다.

- `Turn_R_090_Lfoot`: 초반 cadence 유지 후 35~50프레임에 회전 커밋
- `Turn_R_090_Rfoot`: 초반 forward 이동이 더 강하고 40~60프레임에 회전 커밋
- `Arc_F_Small_R`: 특정 커밋 프레임 없이 전체 클립에서 지속적으로 휘어 걷기

즉 R 방향 동작을 만들 때 먼저 판단해야 하는 것은 "몇 도 도는가"가 아니라 "회전을 어떤 방식으로 처리하는가"다.

- `Reface_Start`: 시작 직후 방향을 빠르게 정렬하고 보행을 재개한다.
- `Turn`: 기존 보행 cadence를 유지하다가 특정 support phase에서 yaw를 집중적으로 정리한다.
- `Arc`: 보행 속도와 cadence를 유지하며 전체 경로를 곡선으로 만든다.

이 구분은 R 회전 다리 꼬임 문제를 해결할 때 중요하다. `Reface_Start`처럼 0~15프레임에 급히 정리해야 하는 상황과, `Turn`처럼 35~60프레임에 늦게 커밋하는 상황과, `Arc`처럼 계속 휘어야 하는 상황은 필요한 가이드포즈 밀도와 검증 기준이 다르다.

따라서 다음 R&D 단계의 검증 기준은 다음처럼 분리한다.

- 짧은 reface: turn_exit 전후 support 전환, walk_resume 프레임 안정성
- turn commit: yaw 변화가 집중되는 support phase의 다리 교차 방지
- arc walk: 속도 유지, cadence 유지, close passing과 실제 교차의 구분

이번 분석에서 다시 확인한 중요한 규칙은 다음이다.

발 중심 거리가 10~15cm까지 가까워지는 것은 정상 애니메이션에서도 반복된다. 그러므로 AI 결과 검증은 `foot distance` 단독 기준이 아니라, `support foot stability`, `swing path`, `leg segment crossing`, `pelvis/COM continuity`를 함께 봐야 한다.

## 2026-06-18 분석 배치: R 계열 추가 5개 중 중복 처리

요청 대상:

- `MH_M_Neutral_Walk_Turn_R_090_Lfoot`
- `MH_M_Neutral_Walk_Turn_R_090_Rfoot`
- `MH_M_Neutral_Walk_Reface_Start_F_R_180_backstep`
- `MH_M_Neutral_Walk_Turn_R_180_Lfoot`
- `MH_M_Neutral_Walk_Arc_F_Small_R`

이 중 다음 3개는 이미 이번 문서에 분석을 누적했으므로 중복 분석하지 않았다.

- `MH_M_Neutral_Walk_Turn_R_090_Lfoot`
- `MH_M_Neutral_Walk_Turn_R_090_Rfoot`
- `MH_M_Neutral_Walk_Arc_F_Small_R`

이번 배치에서 새로 분석한 대상은 다음 2개다.

- `MH_M_Neutral_Walk_Reface_Start_F_R_180_backstep`
- `MH_M_Neutral_Walk_Turn_R_180_Lfoot`

## 2026-06-18 분석: MH_M_Neutral_Walk_Reface_Start_F_R_180_backstep

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Reface_Start_F_R_180_backstep.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Reface_Start_F_R_180_backstep.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Reface_Start_F_R_180_backstep-ue-summary-v1.json`

### 핵심 관찰

이 파일은 이름에 `Reface_Start_F_R_180`이 들어가지만, 일반적인 "회전 후 정면 보행 재개"로 보면 안 된다. 분석 결과 이동 방향은 시작부터 끝까지 `back`이고, `directionMode`도 `backward`다.

- 161프레임, 약 5.33초, 30fps
- 평균 속도 약 207.1cm/s
- 안정 보행 구간 속도 약 214cm/s
- 전체 이동 거리 약 1104.5cm
- net root yaw 약 180도
- 이동 방향: `back`
- 시작 이동 방향: `back`
- 종료 이동 방향: `back`

초반 yaw는 0~30프레임에서 빠르게 정리된다.

- 0프레임: root yaw 약 -180도, 양발 접지 성격
- 5프레임: root yaw 약 -166.7도, 오른발 지지
- 10프레임: root yaw 약 -133.3도, 오른발 지지
- 12프레임: root yaw 약 -116.6도, 왼발 지지
- 15프레임: root yaw 약 -90도, 왼발 지지
- 20프레임: root yaw 약 -46.7도, 왼발 지지
- 22프레임: root yaw 약 -31.6도, 양발 접지 성격
- 25프레임: root yaw 약 -13.3도, 오른발 지지
- 30프레임: root yaw 0도, 오른발 지지

support 흐름은 다음처럼 읽을 수 있다.

- 0: 양발 접지 성격
- 1~10: 오른발 지지
- 11~21: 왼발 지지
- 22: 양발 접지 성격
- 23~30: 오른발 지지
- 35~45: 왼발 지지
- 49~60: 오른발 지지
- 이후 일반적인 후방 걷기 cadence로 반복

발 중심 거리는 다음처럼 정상 passing 범위까지 가까워진다.

- 최소: 70프레임 근처 약 11.8cm, 왼발 지지
- 평균: 약 59.0cm
- 40프레임: 약 14.4cm, 왼발 지지
- 55프레임: 약 13.1cm, 오른발 지지
- 160프레임: 약 14.4cm, 왼발 지지

### 추출된 패턴

- `backstep`은 R180 reface의 단순 변형이 아니라, 후방 보행으로 이어지는 별도 locomotion contract다.
- root yaw는 0~30프레임에 정리되지만, 이동 방향은 시작부터 계속 `back`이다.
- 30프레임 이후는 정면 보행 재개가 아니라 안정 후방 보행으로 봐야 한다.
- 발이 가까워지는 passing은 후방 보행에서도 반복되며, close distance 자체를 실패로 보면 안 된다.

### 가이드포즈 생성에 반영할 내용

AI가 이 샘플을 참고할 때 가장 조심해야 할 점은 `Reface_Start_F_R_180`이라는 이름만 보고 "정면으로 다시 걷는다"고 해석하지 않는 것이다.

이 샘플의 가이드포즈 조건은 다음이다.

- 회전 완료 후 `walk_resume`이 forward가 아니라 backward locomotion으로 연결된다.
- support는 오른발 지지에서 시작해 왼발 지지, 양발 전환, 오른발 지지로 정리된다.
- 0~30프레임은 회전 정렬 구간이지만, 이동 의도는 계속 후방으로 유지된다.
- 후방 보행에서는 상체/골반이 진행 방향과 다르게 보일 수 있으므로, root yaw와 move direction을 분리해서 봐야 한다.

## 2026-06-18 분석: MH_M_Neutral_Walk_Turn_R_180_Lfoot

자료 종류: UE/GASP sequence analysis

입력 파일:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Turn_R_180_Lfoot.uasset`

분석 입력 JSON:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Turn_R_180_Lfoot.motion-analysis.json`

분석 요약 산출물:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-MH_M_Neutral_Walk_Turn_R_180_Lfoot-ue-summary-v1.json`

### 핵심 관찰

이 파일은 `Turn_R_090_Lfoot`와 같은 Turn 계열이지만, 회전량이 180도라 구조가 더 분명하다. 시작 이동 방향은 `forward`, 종료 이동 방향은 `back`이고, `directionMode`는 `curve`다.

- 150프레임, 약 4.97초, 30fps
- 평균 속도 약 205.9cm/s
- 안정 보행 구간 속도 약 214cm/s
- 전체 이동 거리 약 1022.7cm
- net root yaw 약 180도
- 시작 이동 방향: `forward`
- 종료 이동 방향: `back`
- 이동 모드: `curve`

trajectory segment는 다음처럼 나뉜다.

- 0~50: `forward`, 평균 속도 약 141.7cm/s
- 50~99: `back`, 평균 속도 약 214.3cm/s
- 99~149: `back`, 평균 속도 약 214.3cm/s

root yaw는 0~40프레임까지 -180도 근처를 유지하다가 43~60프레임에서 빠르게 정리된다.

- 0~40프레임: root yaw 약 -180도 유지
- 43프레임: root yaw 약 -150.2도, 왼발 지지
- 45프레임: root yaw 약 -114.6도, 왼발 지지
- 47프레임: root yaw 약 -83.4도, 왼발 지지 후보
- 50프레임: root yaw 약 -46.5도, 오른발 지지
- 53프레임: root yaw 약 -23.3도, 오른발 지지
- 55프레임: root yaw 약 -12.5도, 오른발 지지 후보
- 60프레임: root yaw 약 -0.1도, 왼발 지지 후보
- 64프레임 이후: root yaw 0도, 보행 안정화

support 흐름은 다음처럼 읽을 수 있다.

- 0~9: 오른발 지지
- 10~12: 왼발 지지 후보
- 13~24: 왼발 지지
- 25~27: 오른발 지지 후보
- 28~36: 오른발 지지
- 37~39: 왼발 지지 후보
- 40~46: 왼발 지지
- 47: 왼발 지지 후보
- 48~49: 오른발 지지 후보
- 50~53: 오른발 지지
- 54~58: 오른발 지지 후보
- 59~63: 왼발 지지 후보
- 64~73: 왼발 지지

발 중심 거리도 일반 보행처럼 크게 벌어졌다가 가까워지는 흐름을 보인다.

- 최소: 19프레임 근처 약 13.5cm, 왼발 지지
- 평균: 약 61.4cm
- 35프레임: 약 23.6cm, 오른발 지지
- 53프레임: 약 26.3cm, 오른발 지지
- 55프레임: 약 29.8cm, 오른발 지지 후보

### 추출된 패턴

- `Turn_R_180_Lfoot`는 즉시 reface가 아니라 지연된 180도 turn commit 샘플이다.
- 초반 0~40프레임은 root yaw가 거의 변하지 않으며, 기존 forward 성격의 진행을 유지한다.
- 실제 회전 정리는 43~60프레임 사이에 몰려 있다.
- 50프레임을 기준으로 trajectory segment가 `forward`에서 `back`으로 바뀌고, 64프레임 이후는 후방 보행으로 안정화된다.
- `Turn_R_090_Lfoot`의 35~50프레임 커밋보다 더 긴 준비 구간과 더 큰 yaw 정리 구간이 필요하다.

### 가이드포즈 생성에 반영할 내용

이 샘플은 R180 회전을 만들 때 0~20프레임에 모든 것을 정리하는 `Reface_Start`식 접근만으로는 부족하다는 근거다.

AI가 이 동작을 만들 때 필요한 조건은 다음이다.

- 초반에는 회전 포즈를 억지로 만들지 않고 기존 cadence를 유지한다.
- 40프레임 전후의 왼발 지지에서 몸통 회전이 시작되고, 50프레임 전후 오른발 지지로 넘기며 yaw가 크게 줄어든다.
- 59~63프레임의 왼발 지지 후보 구간은 `turn_exit` 직전 안정화 구간으로 볼 수 있다.
- 새 방향 보행은 root yaw가 0도에 가까워진 뒤, 64프레임 이후 왼발 지지에서 더 안정적으로 읽힌다.

## 2026-06-18 비교: Reface_Start_F_R_180_backstep / Turn_R_180_Lfoot

두 파일 모두 R180 계열이지만 서로 다른 종류의 학습 샘플이다.

- `Reface_Start_F_R_180_backstep`: 시작부터 끝까지 후방 이동이며, 0~30프레임에 yaw가 빠르게 정리된다.
- `Turn_R_180_Lfoot`: 처음에는 forward 진행을 유지하다가, 43~60프레임에 yaw를 늦게 정리하고 이후 back 방향으로 들어간다.

따라서 같은 R180이라도 다음 두 질문을 먼저 해야 한다.

- 회전 완료 후 forward로 걷는가, back으로 걷는가?
- yaw 정리가 시작 직후 일어나는가, 기존 cadence를 유지하다가 중반 support phase에서 일어나는가?

이 구분은 가이드포즈 밀도를 결정한다.

- `backstep`은 0~30프레임에 빠른 방향 정렬과 후방 보행 연결을 확인해야 한다.
- `Turn_R_180_Lfoot`은 40~60프레임 사이에 더 촘촘한 중간 가이드포즈가 필요하다.
- 두 샘플 모두 close passing이 정상 범위에 들어오므로, 발 중심 거리 단독 검증은 여전히 위험하다.

이번 배치에서 얻은 가장 큰 학습은 다음이다.

`R180`이라는 라벨은 충분하지 않다. AI는 `immediate reface`, `delayed turn commit`, `backward locomotion contract`를 먼저 구분해야 한다. 이 구분 없이 단순히 180도 회전 포즈를 만들면, 특히 R 방향에서 다리 꼬임이나 잘못된 보행 재개 방향이 생길 가능성이 높다.

## 2026-06-18 추가 배치 분석: R 계열 후보 확장

점심 시간 동안 R 계열 후보를 넓게 수집하고, 이미 분석한 파일은 제외한 뒤 UE motion-analysis를 추가 생성했다.

후보 인벤토리:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-r-candidate-inventory-2026-06-18-v1.json`

추가 배치 분석 요약:

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-r-batch-analysis-summary-2026-06-18-v1.json`

이번 추가 배치에서 새로 분석한 파일 수는 39개다.

- `Turn`: 9개
- `Reface_Start`: 10개
- `Arc`: 2개
- `Pivot`: 18개

세부 per-file 요약은 다음 형식으로 `Local\Logs`에 저장했다.

- `C:\UE5\AnimAutomation\Local\Logs\motion-pattern-<AnimSequenceName>-ue-summary-v1.json`

### 추가 분석 대상 분류

Turn 계열:

- `MH_M_Neutral_Walk_Turn_R_045_Lfoot`
- `MH_M_Neutral_Walk_Turn_R_045_Rfoot`
- `MH_M_Neutral_Walk_Turn_R_135_Lfoot`
- `MH_M_Neutral_Walk_Turn_R_135_Rfoot`
- `MH_M_Neutral_Walk_Turn_R_180_Rfoot`
- `MH_M_Relaxed_Walk_Turn_090_R_Lfoot`
- `MH_M_Relaxed_Walk_Turn_090_R_Rfoot`
- `MH_M_Relaxed_Walk_Turn_180_R_Lfoot`
- `MH_M_Relaxed_Walk_Turn_180_R_Rfoot`

Reface_Start 계열:

- `MH_M_Neutral_Walk_Reface_Start_B_R_090`
- `MH_M_Neutral_Walk_Reface_Start_B_R_180`
- `MH_M_Relaxed_Walk_Reface_Start_090_R_Lfoot`
- `MH_M_Relaxed_Walk_Reface_Start_090_R_Rfoot`
- `MH_M_Relaxed_Walk_Reface_Start_180_R_Lfoot`
- `MH_M_Relaxed_Walk_Reface_Start_180_R_Rfoot`
- `MH_M_Relaxed_Walk_Reface_Start_B_090_R_Lfoot`
- `MH_M_Relaxed_Walk_Reface_Start_B_090_R_Rfoot`
- `MH_M_Relaxed_Walk_Reface_Start_B_180_R_Lfoot`
- `MH_M_Relaxed_Walk_Reface_Start_B_180_R_Rfoot`

Arc 계열:

- `MH_M_Neutral_Walk_Arc_F_Tight_R`
- `MH_M_Neutral_Walk_Arc_F_Wide_R`

Pivot 계열:

- `MH_M_Neutral_Walk_Pivot_BL_FR_Lfoot`
- `MH_M_Neutral_Walk_Pivot_BL_FR_Rfoot`
- `MH_M_Neutral_Walk_Pivot_BR_FL_Lfoot`
- `MH_M_Neutral_Walk_Pivot_BR_FL_Rfoot`
- `MH_M_Neutral_Walk_Pivot_B_F_Rfoot`
- `MH_M_Neutral_Walk_Pivot_FL_BR_Lfoot`
- `MH_M_Neutral_Walk_Pivot_FL_BR_Rfoot`
- `MH_M_Neutral_Walk_Pivot_FR_BL_Lfoot`
- `MH_M_Neutral_Walk_Pivot_FR_BL_Rfoot`
- `MH_M_Neutral_Walk_Pivot_F_B_Rfoot`
- `MH_M_Neutral_Walk_Pivot_LL_RL_Lfoot`
- `MH_M_Neutral_Walk_Pivot_LL_RL_Rfoot`
- `MH_M_Neutral_Walk_Pivot_LR_RR_Lfoot`
- `MH_M_Neutral_Walk_Pivot_LR_RR_Rfoot`
- `MH_M_Neutral_Walk_Pivot_RL_LL_Lfoot`
- `MH_M_Neutral_Walk_Pivot_RL_LL_Rfoot`
- `MH_M_Neutral_Walk_Pivot_RR_LR_Lfoot`
- `MH_M_Neutral_Walk_Pivot_RR_LR_Rfoot`

### 추가 배치에서 얻은 Turn 규칙

Turn 계열은 Neutral/Relaxed 모두에서 공통적으로 "초반 cadence 유지 후 중반 yaw commit" 구조가 반복된다.

대표 yaw commit window:

- `Neutral Turn_R_045_Rfoot`: 41~55프레임, forward -> forward_left
- `Neutral Turn_R_045_Lfoot`: 44~55프레임, forward -> forward_left
- `Neutral Turn_R_135_Lfoot`: 40~49프레임, forward -> back_left
- `Neutral Turn_R_135_Rfoot`: 40~51프레임, forward -> back_left
- `Neutral Turn_R_180_Rfoot`: 31~46프레임, forward -> back
- `Relaxed Turn_090_R_Lfoot`: 42~56프레임, forward -> left
- `Relaxed Turn_090_R_Rfoot`: 41~56프레임, forward -> left
- `Relaxed Turn_180_R_Lfoot`: 40~55프레임, forward -> back
- `Relaxed Turn_180_R_Rfoot`: 41~56프레임, forward -> back

이 배치에서 보강된 규칙은 다음이다.

- Turn 계열은 회전 각도가 달라도 대체로 40프레임 전후까지 기존 보행을 유지한다.
- `R045`, `R090`, `R135`, `R180`은 목표 방향만 다르며, "중반 support phase에서 yaw를 커밋한다"는 구조는 유지된다.
- `R180_Rfoot`처럼 일부는 31~46프레임으로 더 빠르게 커밋된다. 따라서 180도라고 항상 더 늦는 것은 아니다.
- Lfoot/Rfoot 차이는 회전 창의 시작/종료를 몇 프레임 바꾸지만, 큰 구조를 바꾸지는 않는다.
- R 보간 포즈 생성에서 Turn 샘플을 쓰려면 0~20프레임에 급하게 비틀지 말고, 35~60프레임 사이에 중간 가이드포즈 밀도를 높이는 쪽이 맞다.

### 추가 배치에서 얻은 Reface_Start 규칙

Reface_Start 계열은 Turn보다 훨씬 빠르게 yaw를 정리한다.

대표 yaw commit window:

- `Neutral Reface_Start_B_R_090`: 3~12프레임, strafe, left -> left
- `Neutral Reface_Start_B_R_180`: 5~20프레임, forward -> forward
- `Relaxed Reface_Start_090_R_Lfoot`: 4~16프레임, strafe, right -> right
- `Relaxed Reface_Start_090_R_Rfoot`: 4~16프레임, strafe, right -> right
- `Relaxed Reface_Start_180_R_Lfoot`: 6~24프레임, backward, back -> back
- `Relaxed Reface_Start_180_R_Rfoot`: 6~24프레임, backward, back -> back
- `Relaxed Reface_Start_B_090_R_Lfoot`: 4~16프레임, strafe, left -> left
- `Relaxed Reface_Start_B_090_R_Rfoot`: 4~16프레임, strafe, left -> left
- `Relaxed Reface_Start_B_180_R_Lfoot`: 6~24프레임, forward -> forward
- `Relaxed Reface_Start_B_180_R_Rfoot`: 11~29프레임, forward -> forward

이 배치에서 보강된 규칙은 다음이다.

- Reface_Start는 대체로 3~24프레임 안에서 yaw 정리가 끝난다.
- 시작 방향이 `B`인 Reface_Start는 같은 R 회전이라도 결과 이동 방향이 forward/strafe/backward로 달라질 수 있다.
- 따라서 `R090`, `R180`보다 `start direction`과 `resume direction`을 먼저 읽어야 한다.
- Relaxed 계열도 Neutral 계열과 같은 빠른 reface 구조를 유지한다.
- R 보간 포즈 생성에서 Reface_Start 샘플을 쓸 때는 0~30프레임 안에 turn_exit/walk_resume 계약을 검증해야 한다.

### 추가 배치에서 얻은 Arc 규칙

`Arc_F_Tight_R`와 `Arc_F_Wide_R`는 모두 특정 순간의 turn_exit보다 지속적인 곡선 이동을 보여준다.

- `Arc_F_Tight_R`: yaw 변화가 약 11~99프레임에 넓게 분산된다.
- `Arc_F_Wide_R`: yaw 변화가 약 12~100프레임에 넓게 분산된다.

이 배치에서 보강된 규칙은 다음이다.

- 곡률이 Tight/Wide로 달라도 yaw 변화는 거의 전체 클립에 걸쳐 분산된다.
- Arc 계열은 R 회전 중간 가이드포즈의 "짧은 교차 방지"보다, COM/root 경로를 부드럽게 이어가는 참고자료로 써야 한다.
- Arc 샘플을 Reface_Start나 Turn 샘플처럼 특정 frame commit으로 해석하면 안 된다.

### 추가 배치에서 얻은 Pivot 규칙

Pivot 계열은 `root yaw commit window` 단독 기준으로 잘 설명되지 않았다. 분석 요약에서 많은 Pivot 파일의 yaw commit window가 `null` 또는 낮은 root yaw delta로 잡혔다.

이것은 실패가 아니라 Pivot 계열의 성격 차이로 봐야 한다.

- Pivot은 root yaw를 길게 누적하는 Turn이 아니라, 이동 방향과 발 지지 기준이 바뀌는 짧은 방향 전환 샘플이다.
- Pivot은 R 보간 포즈의 yaw 각도를 학습하기보다, support foot 고정, swing foot 통과, 방향 전환 순간의 발 교차 방지 기준을 학습하는 데 더 적합하다.
- Pivot 계열에서는 `root yaw`보다 `startMoveDirection`, `endMoveDirection`, support range, foot distance minimum을 함께 봐야 한다.
- 추가 Pivot 18개에서도 최소 발 중심 거리는 대체로 13~22cm 범위까지 내려갔다. 즉 Pivot에서도 close passing은 정상 후보일 수 있다.

### 추가 배치 후 R 포즈 생성 판단

현재까지 누적된 R 계열 분석을 기준으로, R 보간 포즈를 만들 때 먼저 해야 할 분류는 다음이다.

1. `Immediate Reface`
   - 0~30프레임 안에서 yaw 정리
   - turn_exit/walk_resume 계약이 핵심

2. `Delayed Turn Commit`
   - 35~60프레임 사이에서 yaw 집중 정리
   - 초반 cadence를 유지한 뒤 중간 가이드포즈 밀도를 높여야 함

3. `Continuous Arc`
   - 거의 전체 클립에 yaw 변화 분산
   - COM/root 경로 연속성이 핵심

4. `Pivot`
   - root yaw보다 발 지지와 이동 방향 전환이 핵심
   - crossing guard와 support foot stability 검증용

5. `Backward/Backstep Contract`
   - 회전 후 forward가 아니라 backward/strafe로 이어질 수 있음
   - 파일명보다 `startMoveDirection` / `endMoveDirection`을 우선한다

따라서 다음 실제 R 보간 포즈 생성에서는 "R 회전"이라는 한 종류의 규칙을 쓰면 안 된다. 먼저 목표 동작이 위 다섯 분류 중 어디에 속하는지 정하고, 그 분류에 맞는 guide pose timing과 검증 기준을 따로 적용해야 한다.

## 2026-06-18 생성 실험: Reface_FR90_MotionPattern_v1

분석 누적 결과를 바탕으로 `MH_M_Neutral_Walk_Reface_Start_F_R_090`을 `Immediate Reface` 계열로 분류하고, 첫 R90 CASC 생성 실험을 진행했다.

입력 motion analysis:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-analysis.json`

생성 스크립트:

- `C:\UE5\AnimAutomation\Local\Scripts\create_reface_fr90_motion_pattern_v1.py`

생성 계획:

- `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-pattern-v1-plan.json`

생성 결과:

- `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v1.casc`

### 반영한 학습 규칙

- `F_R_090`은 `Immediate Reface`로 보고, 0~17프레임 안에서 방향 정리를 끝낸다.
- 12~17프레임은 R90 문제의 핵심 `turn_cross_guard` 구간으로 보고, `redirect_rr` 계열의 오른발 지지 / 왼발 스윙 포즈를 촘촘히 배치한다.
- 22~29프레임은 `right_passing_to_left -> left_contact` 연결로 보고, 회전 종료 후 곧바로 안정 보행으로 들어가게 한다.
- UE trajectory는 COM/root 이동 의도에만 사용하고, 전신 포즈는 PoseDatabase의 실제 `.casc` 분석 포즈에서 가져온다.

### 배치한 핵심 프레임

- 0: `redirect_rr_00_start_f000`
- 5: `redirect_rr_01_right_contact_f005`
- 8: `redirect_rr_03_right_contact_f007`
- 10: `redirect_rr_04_right_contact_f011`
- 12: `redirect_rr_06_right_contact_f013`
- 14: `redirect_rr_07_right_contact_f014`
- 15: `redirect_rr_08_right_contact_f015`
- 16: `redirect_rr_09_right_contact_f016`
- 17: `redirect_rr_10_end_f017`
- 22: `forward_walk_loop_right_passing_to_left_f026`
- 29: `forward_walk_loop_left_contact_f030`

### 검증 메모

생성 로그:

- `C:\UE5\AnimAutomation\Local\Logs\create_reface_fr90_motion_pattern_v1.txt`

확인된 내용:

- 출력 CASC 저장 완료
- placement 27개 적용
- root update 27개 적용
- `walk_source_style_upper_body_bezier` interpolation 적용
- sanity warning 없음

이 실험은 아직 시각 검수 전이므로 성공 판정은 아니다. 다만 기존처럼 단순 좌우 반전이나 숫자 치환이 아니라, 누적된 R90 `Immediate Reface` 패턴을 이용해 `right support / left swing cross-guard` 구간을 명시적으로 넣은 첫 생성 결과다.

## 2026-06-18 생성 실험 수정: Reface_FR90_MotionPattern_v2_ComFull_RightAxis

`Reface_FR90_MotionPattern_v1` 시각 확인 중 "오른쪽으로 가지 않음", "COM이 움직이지 않는 것처럼 보임", "회전이 들어가다가 갑자기 멈춘 느낌" 문제가 발견됐다.

### 원인 판단

- `F_R_090` UE motion analysis에서 root 이동은 `position=[0, +Y, 0]`이고 `moveDirection=right`다.
- v1의 `initial_facing_relative` 변환은 이 `+Y` right strafe를 Cascadeur lateral 음수 방향으로 해석할 수 있었다.
- v1은 COM/root trajectory를 pose placement가 있는 27개 프레임에만 적용했다.
- R90처럼 초반 yaw가 0~15프레임에 정리되고 이후 150프레임까지 right strafe walk가 이어지는 소스에서는, COM/root를 sparse placement frame에만 맡기면 Cascadeur 보간/레이어 상태에 따라 멈춤처럼 보일 수 있다.

### 수정

- 생성 스크립트:
  - `C:\UE5\AnimAutomation\Local\Scripts\create_reface_fr90_motion_pattern_v1.py`
- 공통 생성 헬퍼:
  - `C:\UE5\AnimAutomation\Local\Scripts\Archive\create_casc_from_pose_placement_plan.py`
- 출력:
  - `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v2_ComFull_RightAxis.casc`
- plan:
  - `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-pattern-v2-com-full-right-axis-plan.json`
- log:
  - `C:\UE5\AnimAutomation\Local\Logs\create_reface_fr90_motion_pattern_v2_com_full_right_axis.txt`

변경 사항:

- `initial_facing_relative_flip_lateral` 변환 모드를 추가했다.
- `NAVI_CASCADEUR_ROOT_KEY_MODE=all_samples`를 추가해 UE motion analysis의 전체 0~150프레임 COM/root 샘플을 적용했다.
- pose 최종 lock 이후 `final_root_lock`으로 COM/root를 다시 덮어써서 포즈 적용 단계가 trajectory를 훼손하지 않도록 했다.

검증 로그:

- `root_key_mode=all_samples`
- `position_conversion_mode=initial_facing_relative_flip_lateral`
- `root_updates=151`
- `final_root_lock=151`
- f0 target COM X approximately `0`
- f15 target COM X approximately `68.883`
- f150 target COM X approximately `1033.099`

학습 메모:

- UE/GASP trajectory를 쓸 때 "right"라는 의미는 파일별 좌표계에서 먼저 검증해야 한다. `moveDirection=right`라도 실제 root displacement 축은 `+Y`일 수 있다.
- R90 `Immediate Reface`는 회전이 0~15프레임에 끝나는 것이 정상일 수 있다. 다만 회전 완료 후에도 locomotion COM/root는 계속 진행해야 한다.
- guide pose는 sparse여도 되지만, COM/root trajectory는 sparse placement frame만으로 충분하다고 가정하면 안 된다.
- 포즈 생성 실패를 다리 포즈 문제로 보기 전에, 먼저 COM/root trajectory가 실제 output CASC에 프레임 단위로 들어갔는지 확인해야 한다.

## 2026-06-18 생성 실험 수정: Reface_FR90_MotionPattern_v3_ComFull_RightMinusX_Upright

v2 시각 확인 후 추가 문제가 확인됐다.

- Cascadeur에서 `+X`를 R로 가정했지만, 기존 파이프라인 자료 기준 `+X=L`, `-X=R`이었다.
- v2는 COM/root 위치를 `+X`로 보냈기 때문에 R 이동이 아니라 L 이동처럼 보일 수 있었다.
- v2는 UE root yaw를 COM rotation으로 전체 151프레임에 적용했기 때문에, 몸이 기울어진 상태로 걷는 문제가 생겼을 가능성이 있다.

확인 근거:

- `C:\UE5\AnimAutomation\Local\Scripts\create_walkpose_redirect_direction_batch_v1.py`
- `C:\UE5\AnimAutomation\Local\Scripts\create_walkpose_redirect_all_directions_timeline_v1.py`
- 두 스크립트 모두 기존 주석에서 `Source v54 frame 17 faces the left direction (+X)`라고 기록한다.
- 기존 L/R 분석 CSV에서도 L 진행은 `+X`, R 진행은 `-X` 계열로 나타난다.

수정:

- 출력:
  - `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v3_ComFull_RightMinusX_Upright.casc`
- plan:
  - `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-pattern-v3-com-full-right-minus-x-upright-plan.json`
- log:
  - `C:\UE5\AnimAutomation\Local\Logs\create_reface_fr90_motion_pattern_v3_com_full_right_minus_x_upright.txt`

변경 사항:

- `NAVI_CASCADEUR_POSITION_CONVERSION_MODE=initial_facing_relative`
- `NAVI_CASCADEUR_ROOT_KEY_MODE=all_samples`
- `NAVI_CASCADEUR_ROOT_ROTATION_MODE=preserve`
- R 이동을 Cascadeur `-X`로 적용한다.
- COM/root position은 전체 0~150프레임에 적용한다.
- COM/root rotation은 UE yaw로 덮지 않고 보존한다. 이는 v2에서 보인 전신 lean 가능성을 제거하기 위한 분리 실험이다.

검증 로그:

- `root_key_mode=all_samples`
- `root_rotation_mode=preserve`
- `position_conversion_mode=initial_facing_relative`
- `root_updates=151`
- `final_root_lock=151`
- 최종 pass 기준 f15 target COM X approximately `-68.883`
- 최종 pass 기준 f150 target COM X approximately `-1033.099`

학습 메모:

- 이 워크스페이스의 Cascadeur horizontal convention은 현재 `+X=L`, `-X=R`, `+Z=F`로 취급한다.
- R 회전/보행 생성에서 `right`라는 의미를 `+X`로 자동 변환하면 안 된다.
- UE root yaw를 COM rotation으로 직접 적용하면 전신 기울어짐이 생길 수 있다. 특히 guide pose가 이미 방향/상체/골반 회전을 포함하는 경우, COM rotation은 trajectory yaw가 아니라 pose policy 또는 보존 전략을 우선 검토해야 한다.

## 2026-06-18 생성 실험 수정: Reface_FR90_MotionPattern_v4_ComPlacement_RightMinusX_UprightSparse

v3 시각 확인 중 "왜 pelvis에 키를 다 박았는가" 문제가 제기됐다. 재검증 결과 이 지적이 맞았다.

v3의 의도는 COM/root trajectory를 전체 프레임에 넣어 이동감이 멈추지 않게 하는 것이었다. 하지만 Cascadeur 데이터 구조에서는 `Center of mass`가 단독 레이어가 아니라 `root`, `pelvis`, `thigh`, IK 컨트롤과 같은 key layer에 포함돼 있었다. 따라서 `NAVI_CASCADEUR_ROOT_KEY_MODE=all_samples`는 COM만 촘촘히 잡은 것이 아니라 pelvis/root/thigh 계열까지 0~150프레임 전체에 키를 찍는 결과가 됐다.

확인 근거:

- v3 key dump에서 `Center of mass`가 포함된 layer가 `root`, `pelvis`, `thigh_l`, `thigh_r`, `ik_foot_l`, `ik_foot_r` 등을 함께 포함했다.
- 해당 layer의 key list가 `[0, 1, 2, ... 150]` 형태로 전 프레임에 깔렸다.
- 즉 "COM trajectory를 조밀하게 보정한다"는 의도가 "하체/골반/루트 pose layer를 전 프레임 고정한다"로 변질됐다.

이전 FL90 성공 계열과의 차이:

- 기존 FL90 파이프라인은 `create_casc_from_pose_placement_plan.py`로 guide pose 배치를 만든 뒤 `patch_com_trajectory_final_pass.py`, `patch_com_rotation_by_pose_policy.py`, `patch_com_y_and_rotation_from_pose_plan.py`를 거치고 마지막에 `cleanup_casc_keys_to_pose_plan.py`로 pose plan 프레임만 남기는 구조였다.
- 즉 UE/GASP trajectory는 "포즈 정답"이 아니라 COM/root 의도와 검증 기준으로 사용됐고, 최종 CASC에는 불필요한 dense body keys를 남기지 않았다.
- 이번 v3는 그 마지막 cleanup 성격을 건너뛰고 all-samples COM 적용을 최종 산출물에 남겨서, 원래 잘 되던 원칙에서 벗어났다.

v4 수정:

- 출력:
  - `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v4_ComPlacement_RightMinusX_UprightSparse.casc`
- plan:
  - `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-pattern-v4-com-placement-right-minus-x-upright-sparse-plan.json`
- log:
  - `C:\UE5\AnimAutomation\Local\Logs\create_reface_fr90_motion_pattern_v4_com_placement_right_minus_x_upright_sparse.txt`
- key 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\verify_reface_fr90_v4_keyframes.json`
- layer dump:
  - `C:\UE5\AnimAutomation\Local\Logs\dump_reface_fr90_v4_pelvis_com_root_keys.txt`

변경 사항:

- `NAVI_CASCADEUR_POSITION_CONVERSION_MODE=initial_facing_relative`
- `NAVI_CASCADEUR_ROOT_KEY_MODE=placement_frames`
- `NAVI_CASCADEUR_ROOT_ROTATION_MODE=preserve`
- R 이동은 Cascadeur `-X`로 유지한다.
- COM/root position은 전체 샘플 프레임이 아니라 pose placement frame 27개에만 적용한다.
- COM/root rotation은 UE yaw로 덮지 않고 보존해 전신 lean을 피한다.

검증 로그:

- `root_key_mode=placement_frames`
- `root_rotation_mode=preserve`
- `position_conversion_mode=initial_facing_relative`
- `root_updates=27`
- `sections_changed=468`
- keyCount: `486`
- 최종 key frames: `[0, 5, 8, 10, 12, 14, 15, 16, 17, 22, 29, 38, 43, 52, 60, 70, 76, 85, 94, 100, 105, 114, 122, 132, 138, 147, 150]`
- `Center of mass`가 포함된 pelvis/root/thigh layer도 위 27개 frame에만 key가 있고, 0~150 전체 dense key는 없다.

학습 메모:

- 이동 방향과 회전 의도는 기본적으로 COM/root trajectory 문제다. 하지만 Cascadeur에서 `Center of mass` 조작이 실제로 어떤 key layer를 만드는지 반드시 dump로 확인해야 한다.
- `Center of mass`가 pelvis/root/thigh와 같은 layer에 묶여 있으면 all-samples keying을 최종 산출물에 남기면 안 된다.
- dense trajectory가 필요하다면 중간 보정 단계로만 쓰고, 최종 출력 전에는 pose plan frame 기준으로 cleanup해야 한다.
- R 방향 생성의 현재 기준은 `+X=L`, `-X=R`, `+Z=F`다. R 보행을 `+X`로 보내는 변환은 실패 규칙으로 기록한다.
- 몸이 기울어진 상태로 걷는 문제는 UE yaw를 COM rotation에 직접 덮는 순간 생길 수 있다. guide pose가 이미 회전 자세를 들고 있을 때는 COM rotation을 보존하거나 pose policy 기반으로만 제한적으로 적용한다.

## 2026-06-18 생성 실험 재검증: Reface_FR90_MotionPattern_v6_FinalGlobalCom_RightMinusX_UprightSparse

v4/v5 검증 방식 자체가 부족했다. 기존 검증은 key frame 목록과 생성 로그만 확인했고, 최종 `.casc` 안에 원본 R trajectory 값이 실제 저장됐는지는 확인하지 않았다. 사용자가 Cascadeur에서 확인한 결과 캐릭터가 제자리에서 애니메이션만 하고 있었고, 이후 CASC 내부 global position 값을 직접 뽑아보니 이 지적이 맞았다.

실패 확인:

- v4 출력:
  - `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v4_ComPlacement_RightMinusX_UprightSparse.casc`
- v4 실제 값 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fr90_v4_motion_values.json`
- v4의 `Center of mass` global X:
  - frame 0: `0.0`
  - frame 15: `-0.0`
  - frame 150: `-0.0485`
- 즉 로그에는 `target_pos=-1037` 계열 값이 있었지만, 최종 CASC의 실제 global COM 이동은 거의 없었다.

원인:

- `create_casc_from_pose_placement_plan.py`의 `_position_data()`가 `local_pos_data`를 `global_pos_data`보다 먼저 선택했다.
- 따라서 COM 이동을 넣었다고 기록된 값은 실제 시각 이동 기준인 global position이 아니라 local position 쪽에 들어갔다.
- 게다가 `final_pose_lock=all_placements`가 COM과 같은 layer에 묶인 pelvis/root/thigh 계열을 다시 keying하면서, 앞서 넣은 COM 보정이 최종 출력에서 사라졌다.
- 결론적으로 “COM만 건드린다”는 의도는 맞았지만, 실제 구현은 global COM 최종값 검증을 하지 않아 실패했다.

v6 수정:

- `_position_data()`는 `global_pos_data`를 먼저 선택한다.
- `placement_frames` 모드에서도 `final_pose_lock=all_placements` 이후 `final_root_lock`을 다시 실행한다.
- COM/root rotation은 여전히 `preserve`로 둔다.
- R 방향은 `-X`로 유지한다.
- dense all-samples keying은 쓰지 않고, pose placement frame 27개만 유지한다.

v6 출력:

- `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v6_FinalGlobalCom_RightMinusX_UprightSparse.casc`
- 생성 로그:
  - `C:\UE5\AnimAutomation\Local\Logs\create_reface_fr90_motion_pattern_v6_final_global_com_right_minus_x_upright_sparse.txt`
- 실제 값 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fr90_v6_motion_values.json`
- key 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\verify_reface_fr90_v6_keyframes.json`

v6 실제 CASC global position 검증:

- `Center of mass` global X:
  - frame 0: `0.0`
  - frame 15: `-68.883`
  - frame 150: `-1033.0984`
- `pelvis` global X:
  - frame 0: `0.8623`
  - frame 15: `-61.2996`
  - frame 150: `-1033.4316`
- `deltaXFromFrame0`:
  - `Center of mass`: `-1033.0984`
  - `pelvis`: `-1034.2939`
  - `pelvis_MainPoint`: `-1034.3314`

v6 key structure:

- keyCount: `486`
- frames: `[0, 5, 8, 10, 12, 14, 15, 16, 17, 22, 29, 38, 43, 52, 60, 70, 76, 85, 94, 100, 105, 114, 122, 132, 138, 147, 150]`
- 즉 R 원본 이동은 실제 global COM/body 값으로 들어갔고, 전 프레임 dense key 오염은 다시 만들지 않았다.

학습 메모:

- 생성 로그의 `target_pos`는 검증이 아니다. 최종 `.casc`를 다시 열어서 `Center of mass`, `pelvis`, `foot`의 global position 값을 뽑아야 한다.
- “COM만 건드리면 된다”는 규칙은 맞지만, Cascadeur API에서 local/global data node 선택이 틀리면 시각 결과는 제자리로 남는다.
- `final_pose_lock`이 있는 파이프라인에서는 COM/root trajectory 보정이 반드시 마지막 pass에 한 번 더 들어가야 한다.
- 앞으로 생성 후 최소 검증은 `key frames`, `layer dense 여부`, `actual global COM delta`, `actual pelvis delta`, `foot global delta`를 모두 포함해야 한다.

## 2026-06-18 생성 실험 수정: Reface_FR90_MotionPattern_v7_RightFacingYawPolicy

v6는 R 원본 trajectory의 실제 COM 이동을 최종 CASC에 넣는 데에는 성공했지만, 사용자가 Cascadeur에서 확인한 결과 redirect 이후 걷기 시작 구간부터 캐릭터가 진행방향 R이 아니라 Front를 보고 걸었다. 즉 v6의 문제는 "제자리 걷기"가 아니라 "이동 방향과 바라보는 방향의 분리 실패"였다.

v6 실패 해석:

- `Center of mass` global X는 frame 0 `0.0`에서 frame 150 `-1033.0984`까지 이동했다.
- 따라서 R 방향 위치 이동은 들어갔다.
- 하지만 forward walk 구간의 pose placement plan에서 `targetRootYaw=0.0`이 유지되어 있었다.
- `NAVI_CASCADEUR_ROOT_ROTATION_MODE=preserve` 상태였기 때문에 redirect가 끝난 뒤 steady walk pose가 Front 기준으로 이어졌다.
- 결과적으로 캐릭터는 Cascadeur 기준 R 방향인 `-X`로 이동하지만, 몸 방향은 Front로 돌아간 상태가 됐다.

v7 수정:

- 출력:
  - `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v7_RightFacingYawPolicy.casc`
- runner:
  - `C:\UE5\AnimAutomation\Local\Scripts\create_reface_fr90_motion_pattern_v1.py`
- plan:
  - `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-pattern-v7-right-facing-yaw-policy-plan.json`
- position 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fr90_v7_motion_values.json`
- rotation 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fr90_v7_rotation_values.json`

적용 정책:

- Cascadeur 좌표계 기준 현재 R 이동은 `-X`로 유지한다.
- redirect 구간은 UE/GASP R source trajectory의 baked direction을 참고한다.
- redirect 이후 forward walk 구간은 `targetRootYaw=-89.999985`를 명시한다.
- 기존 FL90 성공 계열이 `targetRootYaw=+89.999985`로 L-facing forward walk를 유지했던 것의 R 반대편 규칙이다.
- `patch_com_rotation_by_pose_policy.py`를 통해 forward reference pose 기준 회전 정책을 다시 적용한다.

v7 실제 CASC global position 검증:

- `Center of mass` global X:
  - frame 0: `0.0`
  - frame 15: `-68.883`
  - frame 17: `-83.2298`
  - frame 60: `-390.3027`
  - frame 100: `-675.9896`
  - frame 150: `-1033.0983`
- `pelvis` global X:
  - frame 0: `0.8624`
  - frame 150: `-1032.3716`

v6/v7 COM rotation 비교:

- v6 `Center of mass` rotation은 frame 22 이후 값이 계속 변한다.
  - frame 22: `[-2.832510, -1.738221, 1.226000]`
  - frame 60: `[-2.385198, -1.850767, 0.817882]`
  - frame 150: `[1.951550, -1.325755, 2.716313]`
- v7 `Center of mass` rotation은 frame 22 이후 거의 고정된다.
  - frame 22: `[-1.573823, 3.076725, 0.128637]`
  - frame 60: `[-1.573822, 3.076725, 0.128637]`
  - frame 150: `[-1.573822, 3.076723, 0.128636]`

학습 메모:

- 이동 방향 검증과 바라보는 방향 검증은 분리해야 한다.
- `actual global COM delta`가 맞아도 `actual COM rotation`이 틀리면 "옆으로 이동하지만 Front를 보는 걷기"가 된다.
- R 회전 후 R 방향 보행을 만들 때는 forward walk pose를 Front 기준으로 그대로 붙이면 안 된다.
- redirect 이후 steady walk pose에는 진행 방향과 같은 yaw policy가 반드시 들어가야 한다.
- 앞으로 최종 CASC 검증에는 최소한 `Center of mass` global position, `pelvis` global position, `Center of mass` rotation, key frame sparsity를 함께 본다.
- 수치상 rotation이 일정해도 시각적으로 어깨/골반/머리 실루엣이 자연스럽다는 보장은 아니므로, Cascadeur 시각 검증은 별도 필수다.

## 2026-06-18 생성 실험 수정: Reface_FR90_MotionPattern_v8_RightFacingYaw_ComPoseCleanup

사용자 확인 결과 v7은 회전 방향은 맞았지만, 걷는 중 몸이 흔들리는 문제가 남았다. 이는 예전 FL90 성공 계열에서 이미 겪었던 문제와 같은 계열로 판단했다. v7은 `patch_com_rotation_by_pose_policy.py`까지만 적용했고, 기존 성공 계열의 후속 단계인 `patch_com_y_and_rotation_from_pose_plan.py`와 `cleanup_casc_keys_to_pose_plan.py`를 거치지 않았다.

v8 수정:

- 출력:
  - `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FR90_MotionPattern_v8_RightFacingYaw_ComPoseCleanup.casc`
- runner:
  - `C:\UE5\AnimAutomation\Local\Scripts\create_reface_fr90_motion_pattern_v1.py`
- plan:
  - `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_R_090.motion-pattern-v8-right-facing-yaw-com-pose-cleanup-plan.json`
- position 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fr90_v8_motion_values.json`
- rotation 검증:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fr90_v8_rotation_values.json`
- layer key dump:
  - `C:\UE5\AnimAutomation\Local\Logs\verify_reface_fr90_v8_layer_dump.txt`

적용한 파이프라인:

- pose placement 생성
- right-facing yaw policy 적용
- pose plan 기준 COM Y/rotation restore 적용
- pose plan frame 기준 sparse cleanup 적용

추가 수정:

- `C:\UE5\AnimAutomation\Local\Scripts\Archive\patch_com_y_and_rotation_from_pose_plan.py`의 `_position_data()`도 `global_pos_data`를 먼저 선택하도록 바꿨다.
- 이유: v4/v5에서 이미 local/global data node 선택 오류 때문에 최종 CASC의 실제 COM 이동이 빠졌던 적이 있다. COM Y 복원 단계에서도 같은 실수를 반복하면 안 된다.

v8 실제 CASC global position 검증:

- `Center of mass` global X:
  - frame 0: `0.0`
  - frame 15: `-68.883`
  - frame 17: `-83.2298`
  - frame 60: `-390.3027`
  - frame 100: `-675.9895`
  - frame 150: `-1033.0983`
- `Center of mass` global Y:
  - frame 0: `90.3251`
  - frame 60: `89.7162`
  - frame 100: `96.2424`
  - frame 150: `93.8581`

v8 key structure:

- layer dump 기준 `Center of mass`, `pelvis`, `root`가 포함된 layer는 아래 27개 plan frame만 key로 가진다.
- `[0, 5, 8, 10, 12, 14, 15, 16, 17, 22, 29, 38, 43, 52, 60, 70, 76, 85, 94, 100, 105, 114, 122, 132, 138, 147, 150]`
- 따라서 이번 문제는 dense key 폭주보다는 COM Y/rotation restore 정책의 강도 또는 pose 자체의 상체/골반 리듬 문제로 봐야 한다.

주의점:

- v8은 흔들림을 줄이기 위해 COM Y와 rotation을 pose plan 기준으로 되살렸다.
- 그러나 v7에서 이미 회전 방향이 시각적으로 좋았다면, v8의 pose-plan rotation restore가 회전 안정성을 다시 흔들 수 있다.
- v8에서도 몸이 과하게 흔들리면 다음 수정은 `v7의 right-facing yaw는 유지`하고 `COM Y만 제한적으로 복원`하거나 `COM Y amplitude를 clamp/smooth`하는 v9가 되어야 한다.
- 즉 "회전은 v7 방식으로 고정, 몸 흔들림은 Y/cleanup/upper-body 보간으로만 완화"가 다음 안전한 실험 축이다.

## 2026-06-18 생성 실험: Reface_FL90_FromFR90Pose_v1_LeftTrajectory_ComPoseCleanup

사용자 지시로 v8 FR90 생성물의 포즈 배치를 그대로 유지하고, trajectory만 `MH_M_Neutral_Walk_Reface_Start_F_L_090`로 바꾼 L 이동 실험을 만들었다. 목적은 LL 포즈를 새로 고르는 것이 아니라, "v8의 0프레임 왼발-forward 시작 포즈와 같은 포즈 순서"를 L trajectory에 태웠을 때 COM/방향 정책이 정상 작동하는지 확인하는 것이다.

정정: 이 산출물은 0~17프레임 redirect 구간 검증 실패로 유효 생성물로 보지 않는다. runner가 v8 FR90 스크립트를 복사해서 수정하는 방식으로 만들어졌고, 그 결과 L trajectory에 `redirect_rr_*` 포즈 순서를 그대로 얹었다. L 원본의 0~17 접지/지지 흐름과 RR pose의 `right support / left swing` 흐름이 맞지 않으므로, 이는 "L trajectory 실험"이 아니라 "L trajectory 위에 R redirect 몸짓을 얹은 잘못된 실험"이다. 이 파일은 COM 방향 검증 참고로만 남기고, 포즈 품질 판단이나 다음 버전 기반으로 사용하지 않는다.

출력:

- `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FL90_FromFR90Pose_v1_LeftTrajectory_ComPoseCleanup.casc`

runner:

- `C:\UE5\AnimAutomation\Local\Scripts\create_reface_fl90_from_fr90_pose_motion_pattern_v1.py`

plan:

- `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_L_090.from-fr90-pose-v1-left-trajectory-plan.json`

검증:

- position:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fl90_from_fr90_pose_v1_motion_values.json`
- rotation:
  - `C:\UE5\AnimAutomation\Local\Logs\inspect_reface_fl90_from_fr90_pose_v1_rotation_values.json`

핵심 설정:

- 포즈 ID 순서는 v8 FR90과 동일하게 유지했다.
- motion analysis만 `F_L_090`로 바꿨다.
- Cascadeur 좌표계 기준 L 이동은 `+X`이므로, 최종 COM X가 양수로 가야 한다.
- forward walk 구간의 `targetRootYaw`는 `+89.999985`로 설정했다.

실제 CASC global position 검증:

- `Center of mass` global X:
  - frame 0: `0.0`
  - frame 15: `68.883`
  - frame 17: `83.2298`
  - frame 60: `390.3027`
  - frame 100: `675.9897`
  - frame 150: `1033.0983`
- `deltaXFromFrame0`:
  - `Center of mass`: `1033.0983`
  - `pelvis`: `1031.3573`
  - `pelvis_MainPoint`: `1031.9484`

학습 메모:

- 같은 포즈 배치라도 trajectory source와 yaw policy만 바꾸면 COM 이동 방향은 R `-X`에서 L `+X`로 정상 반전된다.
- 하지만 COM 이동 방향이 맞는 것과 0~17 redirect pose가 맞는 것은 별개다.
- 이번 실험은 검증된 v8 포즈 순서를 유지했다는 점이 오히려 실패 원인이다. L redirect는 R redirect의 단순 yaw 반전이나 trajectory 교체로 만들면 안 된다.
- 다음 L 생성은 `redirect_ll_*` 원본 pose semantics와 L motion-analysis의 0~17 contact/support 흐름을 먼저 다시 분석하고, 그 결과로 새 plan을 구성해야 한다.
- 즉 이 케이스는 "이전 R 산출물을 복사 수정해서 L로 바꾸는 방식 금지"의 실제 실패 사례로 기록한다.

## 2026-06-18 생성 실험: Reface_FL90_FromUE_NewRedirectPose_v54_AnimAutomationRegen

이번 생성은 이전 FR90 산출물을 복사 수정하지 않고, 기존에 계속 만들던 FL90 v54 계열의 L 전용 pose placement 흐름을 `C:\UE5\AnimAutomation` 기준 경로로 다시 묶어서 실행했다.

출력:

- `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\Reface_FL90_FromUE_NewRedirectPose_v54_AnimAutomationRegen.casc`

runner:

- `C:\UE5\AnimAutomation\Local\Scripts\create_reface_fl90_v54_animautomation_regen.py`

plan:

- `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_L_090.v54-animautomation-regen-plan.json`

검증:

- 생성 결과 CASC는 `Test-Path` 기준 실제 존재함.
- plan 검색 기준 `redirect_ll_00_start_f000`, `redirect_ll_01_right_contact_f006`, `redirect_ll_11_end_f017`가 포함됨.
- 같은 plan 검색에서 `redirect_rr`는 발견되지 않음.
- COM 이동 검증:
  - frame 0: `[-0.0, 90.3251, -0.0]`
  - frame 17: `[83.2298, 91.194, 0.0]`
  - frame 60: `[389.9683, 89.9832, 0.0505]`
  - frame 100: `[675.9897, 96.2424, 0.0002]`
  - frame 150: `[1033.0985, 93.8581, 0.0002]`
  - `deltaXFromFrame0.Center of mass`: `1033.0985`

학습 메모:

- 이 결과는 L trajectory에서 COM이 `+X`로 끝까지 이동하는 것을 확인했다.
- 0~17 redirect 구간은 R 산출물의 `redirect_rr_*`를 재사용하지 않고 `redirect_ll_*`를 사용했다.
- 따라서 이전 실패 사례인 `Reface_FL90_FromFR90Pose_v1_LeftTrajectory_ComPoseCleanup`와 달리, 이번 파일은 L trajectory 위에 L redirect support/contact 흐름을 얹은 생성물이다.
- 아직 시각 검수는 별도다. 수치상으로는 파일 존재, plan 방향성, COM 이동은 통과했지만 Cascadeur 뷰에서 상체 흔들림, 발 교차, 회전 후 보행 방향은 직접 확인해야 한다.

## 2026-06-18 생성 실험: Back 180 Reface BL/BR MotionPattern v1

이번 실험은 추출되어 있던 `MH_M_Neutral_Walk_Reface_Start_F_L_180`, `MH_M_Neutral_Walk_Reface_Start_F_R_180` motion-analysis를 사용했다. 두 파일 모두 summary 기준 `moveDirection = back`, `directionMode = backward`, 총 이동거리 약 `1033.0985cm`인 뒤쪽 180도 reface trajectory다.

생성 원칙:

- `F_L_180`은 `redirect_bl_*` pose를 사용한다.
- `F_R_180`은 `redirect_br_*` pose를 사용한다.
- `redirect_ll_*`, `redirect_rr_*`를 180도용으로 재사용하지 않는다.
- COM 이동은 UE trajectory를 `initial_facing_relative`로 변환해서 적용한다.
- 180도 뒤쪽 이동 결과는 Cascadeur global 기준 `Center of mass Z`가 음수 방향으로 진행한다.

출력:

- `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\FL180_BackLeftTurn_MotionPattern_v1.casc`
- `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\FR180_BackRightTurn_MotionPattern_v1.casc`

runner:

- `C:\UE5\AnimAutomation\Local\Scripts\create_reface_f180_back_motion_pattern_v1.py`

plans:

- `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_L_180.motion-pattern-back-180-v1-plan.json`
- `C:\UE5\AnimAutomation\Local\Logs\pose-placement-plans\MH_M_Neutral_Walk_Reface_Start_F_R_180.motion-pattern-back-180-v1-plan.json`

검증:

- 두 CASC 모두 `Test-Path` 기준 실제 존재함.
- `F_L_180` plan에는 `redirect_bl_00_start_f000`, `redirect_bl_12_end_f017`가 포함됨.
- `F_R_180` plan에는 `redirect_br_00_start_f000`, `redirect_br_10_end_f017`가 포함됨.
- 두 plan 검색에서 `redirect_ll`, `redirect_rr`는 발견되지 않음.
- `FL180_BackLeftTurn_MotionPattern_v1.casc` COM:
  - frame 0: `[-0.0, 90.3251, -0.0]`
  - frame 17: `[0.0, 91.2024, -83.2298]`
  - frame 60: `[0.0472, 91.8605, -389.5872]`
  - frame 100: `[-0.0, 95.4245, -675.9895]`
  - frame 150: `[-0.0, 89.5987, -1033.098]`
- `FR180_BackRightTurn_MotionPattern_v1.casc` COM:
  - frame 0: `[0.0, 90.3253, 0.0]`
  - frame 17: `[-0.0, 91.1904, -83.2298]`
  - frame 60: `[0.0501, 89.9835, -389.9678]`
  - frame 100: `[0.0, 96.2424, -675.9894]`
  - frame 150: `[0.0001, 93.8581, -1033.0977]`

학습 메모:

- 90도 L/R과 달리 180도 back reface는 이동축이 `X`가 아니라 `Z` 검증 대상이다.
- 동일한 시작 포즈에서 출발하더라도, 왼쪽으로 돌아 뒤로 가는 경우는 `BL`, 오른쪽으로 돌아 뒤로 가는 경우는 `BR` redirect 흐름을 써야 한다.
- `F_L_180`은 redirect 끝 이후 다음 주요 접지 후보가 right contact 쪽이라 `left_passing_to_right -> right_contact`로 이어붙였다.
- `F_R_180`은 redirect 끝 이후 left contact 쪽으로 이어져 `right_passing_to_left -> left_contact`로 이어붙였다.
- 아직 시각 검수는 별도다. 수치상으로는 파일 존재, 방향별 redirect pose, 뒤쪽 COM 이동은 통과했다.

## 2026-06-18 분석: GASP 정면 걷기 기준 시퀀스 2종

이번 분석은 FR90/R90/redirect 결과에서 수확한 포즈를 정면 걷기에 억지로 재해석하지 않기 위한 기준 확보 작업이다.

분석 입력:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Loop_F.uasset`
- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk\MH_M_Neutral_Walk_Start_F_Rfoot.uasset`

생성된 분석 파일:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Loop_F.motion-analysis.json`
- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Start_F_Rfoot.motion-analysis.json`

### MH_M_Neutral_Walk_Loop_F

- 순수 정면 walk loop 기준으로 사용 가능하다.
- frameCount: `121`
- playLengthSec: `4.0`
- frameRate: `30.0`
- totalDisplacementCm: `[0.0, 857.061096, 0.0]`
- averageSpeedCmPerSec: `214.265274`
- pathEfficiency: `1.0`
- netYawDeg: `0.0`
- moveDirection: `forward`
- directionMode: `forward`
- motionType: `walk`
- isLoopCandidate: `true`

학습 메모:

- UE 기준 정면 전진은 `+Y`, Cascadeur 변환 기준 정면 전진은 `+Z`로 본다.
- 이 파일은 회전/redirect 의도가 섞이지 않은 정면 steady walk 기준이다.
- 정면 걷기 루프 재생성에서는 FR90에서 수확한 포즈의 facing을 억지 보정하기보다 이 파일의 발 위상과 보폭/속도를 기준으로 삼는다.
- left contact 중심은 대략 `8, 37, 67, 97` 프레임에 반복된다.
- right contact 중심은 대략 `23, 49/56, 82, 112` 프레임에 반복된다.
- 전체 리듬은 약 30프레임 단위 left-contact 반복이며, 한 주기 이동량은 약 `214cm` 수준으로 볼 수 있다.

### MH_M_Neutral_Walk_Start_F_Rfoot

- idle/정지 상태에서 정면 걷기로 들어가는 start 기준으로 사용 가능하다.
- frameCount: `97`
- playLengthSec: `3.2`
- frameRate: `30.0`
- totalDisplacementCm: `[0.0, 646.889778, 0.0]`
- averageSpeedCmPerSec: `202.183204`
- pathEfficiency: `1.000149`
- netYawDeg: `0.0`
- moveDirection: `forward`
- directionMode: `forward`
- motionType: `walk`
- isLoopCandidate: `false`

학습 메모:

- 이 파일은 loop 정답이 아니라 idle에서 정면 보행으로 진입하는 시작 리듬을 보기 위한 파일이다.
- 초반에는 양발 접지 성격이 더 강하고, 이후 `Loop_F`와 유사한 정면 보행 접지 리듬으로 수렴한다.
- left contact 중심은 대략 `6, 37, 67, 93` 프레임이다.
- right contact 중심은 대략 `1, 22, 52, 81` 프레임이다.
- 정면 루프를 새로 만들 때는 `Loop_F`를 주 기준으로 쓰고, idle 시작 연결이 필요할 때만 `Start_F_Rfoot`의 초반 double-contact/start 리듬을 참고한다.

### 이번 분석에서 얻은 결론

- 최근 정면 걷기 생성 실패의 핵심 원인은 COM position 부재가 아니라, 순수 GASP 정면 걷기 기준 없이 FR90 수확 포즈를 정면 루프에 재사용한 것이다.
- 이제 정면 걷기용 trajectory 기준은 `MH_M_Neutral_Walk_Loop_F.motion-analysis.json`을 우선 사용한다.
- `ai_harvest_forward_walk_left_contact_fr90_v8_f029`와 `ai_harvest_forward_walk_left_contact_loop_close_fr90_v8_f060`은 같은 loop close 의미로 쓰기 전에 실제 차이를 다시 검증해야 한다. 육안상 거의 같은 포즈라면 loop close 전용 포즈로 큰 의미가 없을 수 있다.
- 24프레임 문제는 trajectory 문제가 아니라 right passing 포즈 또는 해당 포즈의 배치 위상 문제로 분리해서 본다.

## 2026-06-18 분석: GASP 자유이동 걷기 trajectory 144개 추가 추출

오늘 R/L/LB/RB 생성에서 UE/GASP trajectory 학습이 실제 품질 개선에 도움이 되는 것을 확인했기 때문에, 같은 Walk 폴더에서 strafe 전용이 아닌 자유이동 걷기 계열을 추가로 추출했다.

분석 대상 경로:

- `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk`

후보 선정 기준:

- 포함: `MH_M_(Neutral|Relaxed)_Walk_(Loop|Box|Diamond|Hourglass|Prism)` 계열
- 제외: `Circle_Strafe`, `Transition`, `Reface`, `Stop`, `Start`, `Turn`, `Pivot`, `Arc`, `Spin`, `Switch`
- 목적: 포즈 정답 추출이 아니라 자유 이동 중 COM/root trajectory, 시작/끝 이동 방향, curve/loop 성격을 학습하는 것

생성된 파일:

- 후보 목록: `C:\UE5\AnimAutomation\Local\Logs\gasp_free_walk_candidates_v1.json`
- 미추출 목록: `C:\UE5\AnimAutomation\Local\Logs\gasp_free_walk_candidates_missing_v1.txt`
- 배치 추출 요약: `C:\UE5\AnimAutomation\Local\Logs\batch_analyze_gasp_free_walk_candidates_v1.summary.json`
- trajectory 요약 CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_free_walk_trajectory_summary_v1.csv`
- trajectory 요약 JSON: `C:\UE5\AnimAutomation\Local\Logs\gasp_free_walk_trajectory_summary_v1.json`
- 전체 motion-analysis 출력: `C:\UE5\AnimAutomation\UE_Sequence_Trajectory`

추출 결과:

- 후보 총계: `144`
- 기존 존재: `1`
- 신규 추출: `143`
- 실패: `0`
- 재검증 결과: `missing=0`, `existing=144`

그룹별 요약:

| group | style | count | frame range | avg distance cm | avg speed cm/s | avg path efficiency | direction modes |
|---|---:|---:|---:|---:|---:|---:|---|
| Box | Neutral | 32 | 132-150 | 878.364 | 189.127 | 1.283 | curve:32 |
| Box | Relaxed | 16 | 158-180 | 993.433 | 175.828 | 1.252 | curve:16 |
| Diamond | Neutral | 32 | 137-150 | 838.005 | 179.604 | 1.65 | curve:32 |
| Hourglass | Neutral | 32 | 132-150 | 832.602 | 181.907 | 1.964 | curve:32 |
| Loop | Neutral | 14 | 112-122 | 761.789 | 193.604 | 1.0 | backward:1, diagonal:4, forward:3, strafe:6 |
| Loop | Relaxed | 10 | 116-139 | 720.032 | 176.767 | 1.0 | backward:1, diagonal:4, forward:1, strafe:4 |
| Prism | Neutral | 8 | 150-151 | 1069.972 | 214.173 | 1.062 | diagonal:4, forward:4 |

학습 메모:

- `Loop` 계열은 짧은 반복 보행 trajectory 기준으로 쓴다. 단, 분석 summary상 `directionMode = strafe`로 분류된 Loop도 있으므로 파일명만 보고 자유이동/스트레이프를 단정하지 않는다.
- `Box`, `Diamond`, `Hourglass`, `Prism` 계열은 대부분 `directionMode = curve`로 나왔다. 이들은 직선 보행 포즈 정답이 아니라 방향 전환 중 COM/root 경로 패턴 학습용이다.
- `Prism` 계열은 평균 이동거리와 속도가 가장 크고 pathEfficiency가 1에 가깝다. 부드러운 전방/대각선 이동 trajectory 참고로 우선 가치가 있다.
- `Hourglass` 계열은 평균 pathEfficiency가 가장 높다. 즉 실제 경로가 많이 꺾이는 편이므로 redirect/bridge 구간 연구에는 좋지만, 단순 정면 걷기 루프에는 직접 맞지 않는다.
- `Box`/`Diamond` 계열은 시작 방향과 끝 방향이 바뀌는 자유이동 곡선 샘플로 본다. R/L 회전 가이드포즈를 만들 때는 startMoveDirection과 endMoveDirection을 분리해서 본다.
- trajectory는 COM position / facing / segment contract 학습용이며, UE/GASP의 개별 프레임 포즈를 Cascadeur guide pose 정답으로 보지 않는다.
- 다음 R/L/RB/LB 생성에서는 먼저 이 144개 summary에서 목표 이동과 가장 비슷한 trajectory family를 찾고, 그 뒤 PoseDatabase에서 phase/support/contact가 맞는 포즈를 별도로 고른다.

## 2026-06-18 분석: GASP strafe trajectory 추가 추출

자유이동 걷기 추출에서 의도적으로 제외했던 명시적 strafe 파일과, analyzer가 `directionMode = strafe`로 판정한 기존 motion-analysis 파일을 함께 모아 strafe 학습 세트로 정리했다.

후보 선정 기준:

- 파일명에 `Strafe`가 들어간 명시적 strafe asset
- 또는 `C:\UE5\AnimAutomation\UE_Sequence_Trajectory` 안의 motion-analysis JSON에서 `summary.directionMode = strafe`인 asset

새로 추출한 파일:

- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Circle_Strafe_L.motion-analysis.json`
- `C:\UE5\AnimAutomation\UE_Sequence_Trajectory\MH_M_Neutral_Walk_Circle_Strafe_R.motion-analysis.json`

생성된 보조 산출물:

- 후보 목록: `C:\UE5\AnimAutomation\Local\Logs\gasp_strafe_candidates_v1.json`
- 배치 추출 요약: `C:\UE5\AnimAutomation\Local\Logs\batch_analyze_gasp_strafe_candidates_v1.summary.json`
- strafe trajectory 요약 CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_strafe_trajectory_summary_v1.csv`
- strafe trajectory 요약 JSON: `C:\UE5\AnimAutomation\Local\Logs\gasp_strafe_trajectory_summary_v1.json`

추출 결과:

- strafe 후보 총계: `19`
- 기존 존재: `17`
- 신규 추출: `2`
- 실패: `0`
- 재검증 결과: `missing=0`, `existing=19`

방향별 요약:

| directionMode | moveDirection | count | avg distance cm | avg speed cm/s | avg pathEfficiency |
|---|---|---:|---:|---:|---:|
| strafe | back_left | 2 | 716.166 | 184.8 | 1.0 |
| strafe | forward | 2 | 226.96 | 81.526 | 0.0 |
| strafe | forward_right | 2 | 771.352 | 184.803 | 1.0 |
| strafe | left | 7 | 778.746 | 179.461 | 1.0 |
| strafe | right | 6 | 751.167 | 183.302 | 1.0 |

명시적 `Circle_Strafe` 분석:

- `MH_M_Neutral_Walk_Circle_Strafe_L`
  - frameCount: `88`
  - totalDisplacementCm: `[0, 0, 0]`
  - totalDistance2dCm: `266.970247`
  - averageSpeedCmPerSec: `92.058703`
  - pathEfficiency: `0.0`
  - directionMode: `strafe`
  - isLoopCandidate: `true`
- `MH_M_Neutral_Walk_Circle_Strafe_R`
  - frameCount: `80`
  - totalDisplacementCm: `[0, 0, 0]`
  - totalDistance2dCm: `186.949866`
  - averageSpeedCmPerSec: `70.993617`
  - pathEfficiency: `0.0`
  - directionMode: `strafe`
  - isLoopCandidate: `true`

학습 메모:

- `Circle_Strafe_L/R`는 net displacement가 0이고 pathEfficiency가 0인 루프다. 즉 한 방향으로 계속 이동하는 lateral strafe가 아니라, 원형/제자리 순환성 strafe 기준으로 봐야 한다.
- `Loop_LL/LR/RL/RR` 계열은 pathEfficiency가 1인 직선 lateral strafe다. 실제 side-step 이동 trajectory를 만들 때는 이쪽이 더 직접적인 기준이다.
- `MH_M_Neutral_Walk_Reface_Start_F_R_090`과 `MH_M_Neutral_Walk_Reface_Start_F_L_090`도 analyzer 기준 `directionMode = strafe`다. 우리가 R/L 만들 때 도움이 됐던 이유는 이 파일들이 사실상 90도 reface 이후 lateral 진행을 담고 있기 때문이다.
- strafe trajectory는 facing과 이동 방향이 분리되는 성격이 강하다. 따라서 COM position 검증과 COM rotation/facing 검증을 반드시 별도로 한다.
- strafe 포즈를 forward walk guide pose로 재사용하면 facing reference가 섞일 수 있다. 정면 걷기 루프에는 strafe harvest pose를 직접 쓰지 않는다.
- R/L 생성에서는 strafe trajectory의 `moveDirection`, `moveAngleFromForwardDeg`, `netYawDeg`를 보고 COM 이동/회전 의도를 정하되, 전신 pose는 현재 방향과 support/contact가 맞는 PoseDatabase 후보에서 다시 고른다.

## 2026-06-18 분석: GASP Walk 폴더 전체 trajectory 추출 완료

자유이동 걷기와 strafe를 우선 추출한 뒤, `Walk` 폴더에 남아 있던 미추출 AnimSequence까지 모두 motion-analysis JSON으로 생성했다.

전체 기준 경로:

- UE 원본 폴더: `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk`
- 출력 폴더: `C:\UE5\AnimAutomation\UE_Sequence_Trajectory`

추출 결과:

- Walk `.uasset` 총계: `348`
- 기존 분석 존재: `196`
- 추가 추출: `152`
- 실패: `0`
- 최종 재검증: `missing=0`, `existing=348`

생성된 보조 산출물:

- 전체 후보/누락 목록: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_all_candidates_v1.json`
- 배치 추출 요약: `C:\UE5\AnimAutomation\Local\Logs\batch_analyze_gasp_walk_all_missing_v1.summary.json`
- 전체 coverage CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_all_coverage_summary_v1.csv`
- 전체 coverage JSON: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_all_coverage_summary_v1.json`

family별 개수:

| family | count |
|---|---:|
| Arc | 6 |
| Box | 48 |
| Circle_Strafe | 2 |
| Diamond | 32 |
| Hourglass | 32 |
| Loop | 24 |
| Pivot | 28 |
| Prism | 8 |
| Reface_Start | 26 |
| Reface_Stop | 8 |
| Shuffle | 6 |
| Spin | 36 |
| Start | 28 |
| Stop | 28 |
| Switch | 4 |
| Transition | 8 |
| Turn | 24 |

학습 메모:

- 이제 Walk 폴더에 대해서는 "분석 JSON이 없어서 trajectory를 모른다"는 상태가 아니다.
- 다음 생성에서는 필요한 파일을 새로 뽑는 대신 `C:\UE5\AnimAutomation\UE_Sequence_Trajectory`에서 목표 family / directionMode / moveDirection / startMoveDirection / endMoveDirection을 먼저 검색한다.
- 이 전체 추출은 pose 정답 데이터베이스가 아니라 trajectory 의도 데이터베이스다. COM/root 이동, facing, segment contract, start/stop/turn/strafe/loop 성격 판단에 사용한다.
- Start/Stop/Transition/Spin/Shuffle 계열은 정면 걷기 루프 포즈로 직접 쓰기보다, idle 연결부와 방향 전환 연결부의 COM 속도 변화와 endpoint contract 학습용으로 본다.

## 2026-06-18 분석: GASP Walk 348개 pose quality 1차/2차 전수 판정 시작

목표는 UE/GASP `Walk` 폴더의 348개 AnimSequence에서 발/골반/상체/무기 포즈를 guide pose 후보 관점으로 전수 판정하는 것이다. 이 판정은 원본 프레임 번호를 timing으로 쓰기 위한 것이 아니며, 각 프레임 번호는 출처 추적용 provenance로만 사용한다.

기준 경로:

- UE 원본 폴더: `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion\Walk`
- 기존 foot/pelvis trajectory 분석: `C:\UE5\AnimAutomation\UE_Sequence_Trajectory`
- 신규 rich pose 분석: `C:\UE5\AnimAutomation\UE_Sequence_Trajectory_Rich`

이번에 새로 만든 추출/판정 스크립트:

- rich pose sampler: `C:\UE5\AnimAutomation\Local\Scripts\analyze_animsequence_pose_rich_metadata_v1.py`
- rich pose batch runner: `C:\UE5\AnimAutomation\Local\Scripts\batch_analyze_animsequence_pose_rich_v1.py`
- UE 실행 wrapper: `C:\UE5\AnimAutomation\Local\Scripts\run_analyze_gasp_walk_pose_rich_v1.ps1`
- rich pose quality audit: `C:\UE5\AnimAutomation\Local\Scripts\audit_gasp_walk_rich_pose_quality_v1.ps1`

추출 결과:

- 대상 AnimSequence: `348`
- rich pose JSON 생성: `348`
- 실패: `0`
- 각 rich pose JSON은 `root`, `pelvis`, `spine_01`, `spine_02`, `spine_03`, `neck_01`, `head`, 양팔, 양손, 양다리, 양발, `weapon`, `weapon_l`, `weapon_r`, `ik_hand_gun`, `ik_hand_l`, `ik_hand_r`, `ik_foot_l`, `ik_foot_r`를 샘플링한다.

1차 foot/pelvis/contact/passing 판정 산출물:

- frame audit CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_pose_quality_frame_audit_v1.csv`
- file audit CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_pose_quality_file_audit_v1.csv`
- guide 후보 CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_guide_pose_candidates_v1.csv`
- 요약 JSON: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_pose_quality_audit_v1.json`

1차 결과:

- audited frame 후보: `16014`
- A: `11018`
- B: `3648`
- C: `917`
- D: `431`
- A/B guide 후보: `7746`

1차에서 D가 된 주요 이유:

- `feet_too_close`: `324`
- `feet_too_close;contact_high_foot`: `82`
- `feet_too_close;minor_foot_below_floor`: `19`

해석:

- 1차는 foot/pelvis 기준으로는 넓은 후보군이다.
- `feet_too_close`는 무조건 실패가 아니라, 발이 가까워지는 정상 passing인지 다리 꼬임/교차인지 추가 구분해야 한다.
- guide pose로 직접 가져올 때는 A를 우선 보고, B는 minor review 후보로만 본다.

2차 rich pose 판정 산출물:

- rich frame audit CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_rich_pose_quality_frame_audit_v1.csv`
- rich file audit CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_rich_pose_quality_file_audit_v1.csv`
- rich guide 후보 CSV: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_rich_guide_pose_candidates_v1.csv`
- rich 요약 JSON: `C:\UE5\AnimAutomation\Local\Logs\gasp_walk_rich_pose_quality_audit_v1.json`

2차 결과:

- audited frame 후보: `16014`
- `direct_guide_ok`: `236`
- `guide_ok_with_minor_review`: `158`
- `needs_manual_review`: `937`
- `do_not_use_directly`: `14683`
- contact/passing/toe_off 중 직접/보조 guide 후보: `283`

family별 2차 direct guide 후보:

| family | directGuideOk | minorReview | manualReview | doNotUse |
|---|---:|---:|---:|---:|
| Arc | 32 | 3 | 89 | 134 |
| Box | 39 | 3 | 136 | 2260 |
| Circle_Strafe | 4 | 4 | 16 | 26 |
| Diamond | 19 | 15 | 112 | 1364 |
| Hourglass | 20 | 13 | 84 | 1379 |
| Loop | 5 | 8 | 39 | 927 |
| Pivot | 18 | 5 | 75 | 1491 |
| Prism | 5 | 0 | 28 | 427 |
| Reface_Start | 9 | 8 | 20 | 1174 |
| Reface_Stop | 11 | 12 | 27 | 165 |
| Shuffle | 0 | 0 | 12 | 266 |
| Spin | 10 | 4 | 54 | 1857 |
| Start | 18 | 6 | 41 | 911 |
| Stop | 36 | 77 | 145 | 436 |
| Switch | 1 | 0 | 8 | 214 |
| Transition | 2 | 0 | 3 | 391 |
| Turn | 7 | 0 | 48 | 1261 |

현재 기준으로 guide pose 후보가 많은 파일:

- `MH_M_Neutral_Walk_Stop_F_Lfoot`: `9`
- `MH_M_Neutral_Walk_Stop_BR_Lfoot`: `7`
- `MH_M_Relaxed_Walk_Stop_B_Rfoot`: `6`
- `MH_M_Neutral_Walk_Diamond_BR_BL_Lfoot`: `6`
- `MH_M_Neutral_Walk_Arc_F_Tight_R`: `6`
- `MH_M_Neutral_Walk_Stop_LR_Lfoot`: `6`
- `MH_M_Neutral_Walk_Arc_F_Small_L`: `5`
- `MH_M_Neutral_Walk_Stop_LL_Rfoot`: `5`

중요한 해석:

- `do_not_use_directly`가 많다는 것은 애니메이션 자체가 나쁘다는 뜻이 아니다. 원본 애니메이션에서는 정상적인 연결/회전/감속 프레임이어도, 그 단일 프레임을 Cascadeur guide pose로 직접 가져오면 상체/손/weapon 상대 안정성이 깨질 수 있다는 뜻이다.
- `Spin`, `Pivot`, `Turn`, `Reface_Start`는 파일 단위로 좋은/나쁜 것이 아니라 프레임 단위로만 골라야 한다.
- `Loop` 계열은 전체가 루프 동작 학습에는 중요하지만, weapon/상체 기준을 엄격하게 걸면 직접 guide 후보가 적게 남는다. 정면 걷기용 guide pose는 `Loop`만 보지 말고 `Stop`, `Start`, `Arc`, `Diamond`, `Hourglass`에서 깨끗한 contact/passing을 보조 후보로 함께 본다.
- `Stop` 계열이 guide 후보를 많이 남긴 이유는 감속 후 포즈가 발/골반/상체/weapon 상대 안정성을 동시에 만족하는 프레임이 많기 때문이다. 단, stop 목적 포즈이므로 걷기 루프에 쓸 때는 trajectory timing을 가져오지 않고 자세 패턴만 가져온다.
- `weapon`, `weapon_l`, `weapon_r`, `ik_hand_gun`이 skeleton에 존재하므로, 앞으로 무기 자세 검증은 가능하다. 다만 현재 2차 audit는 파일 내부 median 대비 outlier screening이다. 사람이 보는 미학 판정과 같다고 주장하지 않고, 직접 guide pose로 가져오기 전 자동 필터로 사용한다.

앞으로의 사용 규칙:

- `direct_guide_ok` 프레임만 바로 guide pose 후보로 본다.
- `guide_ok_with_minor_review`는 보조 후보이며, 발 간격이 좁거나 바닥 접촉이 애매한 경우 Cascadeur에서 한 번 확인한다.
- `needs_manual_review`는 동작 학습에는 남기되 자동 guide pose로 쓰지 않는다.
- `do_not_use_directly`는 trajectory/패턴 학습용으로는 유지하지만 pose database harvest 대상에서는 제외한다.
- 원본 frame 번호는 파일 출처 확인용으로만 남긴다. pose spacing, loop timing, inbetween timing은 source frame delta에서 가져오지 않는다.

## 2026-06-19 제작 실험: MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot v1

목적:

- 반원/아크 보행은 현재 보유 포즈만으로도 비교적 자연스럽게 나왔으므로, 다음 난이도로 strafe/pivot 계열을 시험했다.
- 대상은 `MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot`.
- 최종 산출물은 AutoPhysics 적용본만 남겼고 UE import는 하지 않았다.

원본 motion pattern:

- frameCount: `182`
- totalDisplacementCm: `[-532.520386, 0.0, 0.0]`
- totalDistance2dCm: `1017.231888`
- netYawDeg: `0.0`
- moveDirection: `left`
- startMoveDirection: `right`
- endMoveDirection: `left`
- directionMode: `curve`

해석:

- root yaw는 거의 고정이고, COM이 먼저 오른쪽으로 이동한 뒤 45프레임 근처에서 pivot하여 왼쪽으로 길게 이동한다.
- 즉 회전 보행이 아니라 `정면 facing 유지 + lateral COM reversal + 좌우 지지발 교대`가 핵심이다.
- COM rotation을 크게 돌리면 안 되고, COM position만 오른쪽에서 왼쪽으로 전환되어야 한다.

v1 제작 방식:

- 초반 오른쪽 lateral 구간: `redirect_rr` 계열 전신 포즈 사용
- 후반 왼쪽 lateral 구간: `redirect_ll` 계열 전신 포즈 사용
- placement frames: `0,15,30,45,60,75,90,105,120,135,150,165,180`
- targetRootYaw는 UE yaw `0` 기준으로 모두 `90` 유지
- COM position은 `ue_world_xy`
- pose apply는 `pure_skeleton_no_pelvis`
- cleanup 후 AutoPhysics 적용

산출물:

- pose plan: `C:\UE5\AnimAutomation\Local\Plans\MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot.motion-pattern-test-v1-lateral-pivot-full-body.pose-plan.json`
- final CASC: `C:\UE5\AnimAutomation\Cascadeur_Auto_Result\MH_M_Relaxed_Walk_Pivot_LL_RL_Rfoot_Test_v1_LateralPivot_AutoPhysics.casc`
- analysis CSV: `C:\UE5\AnimAutomation\Local\Logs\relaxed_walk_pivot_ll_rl_rfoot_test_v1_autophysics_walk_frame_analysis.csv`

v1 sanity:

- COM position log 기준으로 `+172` 근처까지 오른쪽으로 이동했다가 `-354` 방향으로 넘어간다.
- AutoPhysics는 `[AutoPhysicsPass] done`으로 완료됐다.
- final CASC 기준 foot span min/max/avg: `0.04 / 96.23 / 39.56`
- support 추정은 `left 138`, `right 43`으로 왼쪽 지지 쪽에 치우쳤다.

중요한 한계:

- 현재 보유한 `redirect_rr`, `redirect_ll` 포즈는 strafe/pivot 전용이 아니라 redirect 전신 포즈다.
- 첫 결과는 COM pivot과 facing 유지 테스트로는 의미가 있지만, 지지발 균형은 이미 자동 분석에서 치우침이 보인다.
- 특히 foot span minimum `0.04`는 정상 passing일 수도 있지만, pivot/strafe에서는 다리 교차나 발 겹침 후보로 다시 봐야 한다.

다음 판단:

- 이 v1은 성공 판정이 아니라 strafe/pivot 제작의 첫 baseline이다.
- 사용자가 Cascadeur에서 확인한 뒤, 이상한 프레임을 기준으로 guide pose가 필요한지 판단한다.
- 다음 버전에서는 `UE_Sequence_Trajectory_Rich`의 Pivot direct guide 후보를 우선 검색하고, redirect pose를 그대로 쓰기보다 lateral support 의미가 맞는 포즈만 좁혀야 한다.
