# Cascadeur Pose Composition R&D - 2026-06-18

> **애니메이터 제공 자료 (비 R&D)** — A/B 트랙과 무관. [트랙 구분](../cascadeur-rnd-tracks.md)

## 목적

기존 Cascadeur 작업 파일에서 특정 프레임의 포즈/모션 정보를 추출한 뒤, 기본형 파일 `D-Ho_BasePose_Final_002.casc`에 붙여 넣어 여러 모션을 조합할 수 있는지 검증했다.

특히 다음 가설을 확인했다.

- 조합용 파일의 `COM` 또는 `pelvis` 기준 좌표를 기본형과 맞춘다.
- 같은 이름의 본/컨트롤 정보를 기본형 파일의 특정 프레임에 복사한다.
- 여러 소스 파일에서 뽑은 포즈를 기본형의 여러 프레임에 배치하면 조합 애니메이션의 기반이 될 수 있다.

## 사용한 기본 파일

- 기본형 파일:
  - `D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_Final_002.casc`

- 출력 폴더:
  - `D:\work\project navi\3D\[01] Work_Base\Study\0618\02`

- 소스 후보 범위:
  - `D:\work\project navi\3D`
  - 단, `[01] Work_Base`, `[01] Casaduer_Ani` 폴더는 제외

## 시도 1 - 랜덤 포즈 5개를 각각 별도 파일로 생성

생성 스크립트:

- `D:\work\project navi\3D\[01] Casaduer_Ani\random_pose_transfer_to_0618_02.py`

출력 파일:

- `D-Ho_BasePose_RandomPoseTransfer_01_...casc`
- `D-Ho_BasePose_RandomPoseTransfer_02_...casc`
- `D-Ho_BasePose_RandomPoseTransfer_03_...casc`
- `D-Ho_BasePose_RandomPoseTransfer_04_...casc`
- `D-Ho_BasePose_RandomPoseTransfer_05_...casc`

방식:

- 랜덤으로 `.casc` 파일 5개를 선택했다.
- 각 파일에서 랜덤 프레임 하나를 선택했다.
- 주요 51개 Transform의 위치값을 수집했다.
- 소스 `pelvis`와 타깃 `pelvis` 차이를 오프셋으로 계산했다.
- 타깃 기본형 파일 복사본의 0프레임에 위치값을 적용했다.

결과:

- `.casc` 파일은 생성됐다.
- Manifest와 log도 생성됐다.
- 그러나 사용자가 확인한 결과, 파일명만 다를 뿐 실제 자세 차이가 거의 없었다.

판단:

- 첫 프레임 또는 기본 자세에 가까운 프레임이 선택될 가능성이 컸다.
- 별도 파일 5개 방식은 프레임 이동으로 차이를 확인하기 어렵다.
- 위치값 중심 전송만으로는 실제 포즈 조합 실험으로 부족했다.

## 시도 2 - 기본형 파일에 0~150프레임 키를 만들고 5개 포즈 삽입

생성 스크립트:

- `D:\work\project navi\3D\[01] Casaduer_Ani\random_mid_pose_sequence_to_0618_02.py`

출력 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_RandomMidPoseSequence_0_150.casc`

방식:

- 기본형 파일을 복사했다.
- 0~150프레임까지 키를 생성했다.
- 타깃 프레임은 `30, 60, 90, 120, 150`으로 설정했다.
- 각 소스 파일에서 첫 프레임과 마지막 프레임을 제외한 중간 프레임을 랜덤으로 골랐다.
- 각 소스 포즈를 타깃 프레임에 적용했다.
- 적용 방식은 여전히 `pelvis` 기준 위치 오프셋 + Transform 위치값 복사였다.

적용된 소스:

- Target 30:
  - `D:\work\project navi\3D\0611\Old_MH_M_Neutral_Stand_Walk_Loop_Combat-Upper.casc`
  - source frame 16

- Target 60:
  - `D:\work\project navi\3D\0528\MH_M_Neutral_Run_Start_F_Rfoot_CbtStart_Full_Baked.casc`
  - source frame 53

- Target 90:
  - `D:\work\project navi\3D\0423\003\Equip_Weapon.casc`
  - source frame 27

- Target 120:
  - `D:\work\project navi\3D\0528\AS_M_Combat_Turn_InPoint_045_R.casc`
  - source frame 44

- Target 150:
  - `D:\work\project navi\3D\0427\Unarm_Weapon.casc`
  - source frame 3

결과:

- 타임라인 키는 생성됐다.
- 0~150프레임 길이도 만들어졌다.
- 하지만 Cascadeur 화면에서 실제 애니메이션 변화는 보이지 않았다.

판단:

- `global_position` 또는 위치 기반 값 변경은 Cascadeur가 실제 포즈 애니메이션으로 평가하는 데이터 경로가 아니었다.
- 키 섹션이 생성되는 것과 캐릭터 포즈가 실제로 바뀌는 것은 별개의 문제였다.

## 시도 3 - local_pos / local_rot / local_scale 복사

생성 스크립트:

- `D:\work\project navi\3D\[01] Casaduer_Ani\random_mid_local_transform_sequence_to_0618_02.py`

출력 파일:

- `D:\work\project navi\3D\[01] Work_Base\Study\0618\02\D-Ho_BasePose_RandomMidLocalTransformSequence_0_150.casc`

방식:

- 기본형 파일을 복사했다.
- 키 프레임은 `0, 30, 60, 90, 120, 150`에만 만들었다.
- 각 소스 파일에서 첫/마지막을 제외한 중간 프레임을 랜덤 선택했다.
- 같은 이름의 Transform에 대해 `local_pos`, `local_rot`, `local_scale` 값을 복사했다.

적용된 소스:

- Target 30:
  - `D:\work\project navi\3D\0331\test\Motion_Cas\klaudy.casc`
  - source frame 15
  - applied objects 50, applied properties 127

- Target 60:
  - `D:\work\project navi\3D\0528\AS_M_Combat_Turn_InPoint_045_R.casc`
  - source frame 41
  - applied objects 50, applied properties 127

- Target 90:
  - `D:\work\project navi\3D\0423\003\Equip_Weapon.casc`
  - source frame 53
  - applied objects 50, applied properties 127

- Target 120:
  - `D:\work\project navi\3D\0528\Etc\sample_neutral_walk_start_f_rfoot.casc`
  - source frame 24
  - applied objects 48, applied properties 123

- Target 150:
  - `D:\work\project navi\3D\0528\AS_M_Combat_Turn_InPoint_180_R.casc`
  - source frame 12
  - applied objects 50, applied properties 127

결과:

- 파일은 생성됐다.
- Manifest와 log 기준으로는 값 쓰기 작업이 성공한 것으로 기록됐다.
- 그러나 사용자가 Cascadeur 화면에서 확인한 결과, 여전히 키만 생성되고 실제 애니메이션 변화는 없었다.

판단:

- `pycsc.TransformUpdate`의 `local_pos/local_rot/local_scale`에 값을 직접 쓰는 방식도 실제 Cascadeur 애니메이션 트랙에 유효한 포즈 키를 생성하지 못했다.
- 즉, 데이터 노드 값 쓰기와 GUI에서 보이는 실제 애니메이션 키/포즈 생성은 같은 일이 아니다.

## 현재까지의 결론

실패한 접근:

- Transform `global_position` 직접 쓰기
- Transform `local_pos/local_rot/local_scale` 직접 쓰기
- layer key 생성 후 data node 값 변경
- `pelvis` 또는 `COM` 오프셋 정렬만으로 포즈 조합

성공한 부분:

- 후보 `.casc` 파일 탐색
- 소스 파일 중간 프레임 선택
- 기본형 복사본 생성
- 0~150프레임 타임라인 생성
- 키 섹션 생성
- Manifest/log 기록
- Cascadeur headless `--run-python-code` 실행 파이프라인 확인

실패한 부분:

- 실제 캐릭터 포즈 변화
- 실제 애니메이션으로 평가되는 키 생성
- 소스 프레임 포즈를 타깃 프레임에 유효하게 붙여넣기

핵심 판단:

> COM 정렬 + 본/컨트롤 복사 아이디어 자체는 여전히 가능성이 있지만, 지금 사용한 Cascadeur API 경로는 실제 애니메이션 생성 경로가 아니다.

## 다음 진행 순서

### 1. Cascadeur의 실제 Copy Pose / Paste Pose / Set Key 명령 API 탐색

우선 GUI에서 사람이 하는 다음 작업과 같은 명령을 스크립트로 호출할 수 있는지 찾아야 한다.

- 현재 프레임의 전체 포즈 선택
- Copy Pose
- 다른 파일 또는 다른 프레임으로 이동
- Paste Pose
- Set Key

찾아야 할 API 후보:

- command manager
- scene command
- action manager
- menu command
- clipboard 또는 pose clipboard
- keyframe editor command
- selector / object selection API

이 경로가 성공하면 직접 data node를 쓰지 않고 Cascadeur의 정식 명령 경로로 포즈를 굽게 된다.

### 2. `.casc` 내부 애니메이션 구조 비교

1번이 실패하면, 다음은 `.casc` 파일 내부 비교로 넘어간다.

비교 대상:

- 기본형 파일
- GUI에서 수동으로 포즈를 바꾸고 키를 찍은 파일
- 스크립트로 키만 생성된 실패 파일
- 실제 애니메이션이 있는 기존 작업 파일

비교 목표:

- 실제 애니메이션 값이 저장되는 노드/트랙/섹션 구조 찾기
- 단순 Transform data node가 아닌, Cascadeur 평가 시스템이 참조하는 키 데이터 위치 찾기
- 소스 프레임의 해당 구조를 타깃 프레임으로 복제할 수 있는지 확인

## 주의

이번 R&D에서 생성된 파일들은 모두 실험 산출물이며, 실제 사용 가능한 애니메이션 결과로 판단하면 안 된다.

특히 아래 파일들은 “키는 있지만 애니메이션이 없는 실패 결과”로 분류한다.

- `D-Ho_BasePose_RandomMidPoseSequence_0_150.casc`
- `D-Ho_BasePose_RandomMidLocalTransformSequence_0_150.casc`

