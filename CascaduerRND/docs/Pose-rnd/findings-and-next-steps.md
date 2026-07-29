# Pose R&D Findings And Next Steps

> **애니메이터 제공 자료 (비 R&D)** — A/B 트랙과 무관. [트랙 구분](../cascadeur-rnd-tracks.md)

작성일: 2026-06-18

## 핵심 결론

현재 Cascadeur 자동화 접근에서 안정적으로 가능한 것은 다음 하나다.

```text
기존 .casc 파일의 특정 프레임 전체를 단일 프레임 포즈 파일로 베이크한다.
```

다음 방식들은 실사용 품질로 실패했다.

- 이미지 레퍼런스를 직접 좌표/회전으로 해석해 포즈 생성
- AutoPosing/MainPoint 컨트롤을 다수 직접 이동
- Box 컨트롤만으로 레퍼런스 포즈 구성
- 다른 `.casc`에서 컨트롤 좌표만 복사
- 같은 계열 `.casc`라도 상체/하체를 부분 조합

## 왜 실패했는가

### 1. 좌표와 최종 포즈는 같은 것이 아니다

Cascadeur의 화면 포즈는 단순한 컨트롤 위치의 합이 아니다.

영향 요소:

- solver 상태
- AutoPosing 계산
- Box/MainPoint/DirectionPoint 관계
- IK/FK 상태
- local/global transform 관계
- hidden corrective/bulge/twist controls
- animation layer/key state

따라서 특정 컨트롤의 `global_position`을 바꿔도 최종 메쉬가 그대로거나, 반대로 메쉬가 심하게 깨질 수 있다.

### 2. 리그 이름이 같아도 내부 상태가 다를 수 있다

`hand_l`, `pelvis`, `spine_04`, `hand_Box_l` 같은 이름이 같아도 다음이 다르면 포즈 이식 품질이 보장되지 않는다.

- 캐릭터 비율
- mesh binding
- solver graph
- controller hierarchy
- corrective controller 수와 연결
- animation layer 구성

### 3. 부분 조합은 특히 위험하다

상체와 하체를 나누어 조합하면 다음 기준점들이 어긋난다.

- pelvis 기준
- spine chain 기준
- COM 기준
- IK root 기준
- weapon/hand root 기준

그 결과 상체가 아래로 꺼지거나, 팔/다리/메쉬가 깨지는 현상이 발생했다.

## 현재 유지할 만한 방식

### Source frame bake

가장 안정적인 방식:

```text
bake_pose_database_from_casc_frame.py
```

이 방식은 source `.casc` 파일 자체를 복사한 뒤, 지정 프레임의 local position/rotation/scale을 target frame 0에 굽고 다른 키를 제거한다.

장점:

- 원본 리그/메쉬/solver 관계를 유지한다.
- 메쉬가 깨질 가능성이 가장 낮다.
- 한 프레임 포즈 라이브러리 구축에 적합하다.

한계:

- 대상 캐릭터 파일로 포즈를 이식하는 것은 아니다.
- 소스 파일의 캐릭터/메쉬/무기 상태를 그대로 사용한다.
- 공격 중간 프레임처럼 과격한 포즈는 원본에서도 보기 어려울 수 있다.

## 다음 접근 제안

### 권장 1. PoseDatabase를 먼저 구축한다

이미 존재하는 안정적인 `.casc` 프레임을 단일 포즈 파일로 굽는다.

권장 대상:

- Guard
- Equip Weapon
- Unarm Weapon
- Combat idle
- Walk guard
- Attack anticipation

피해야 할 대상:

- 공격 impact 중간 프레임
- root motion이 크게 튀는 프레임
- 팔/다리가 이미 비정상적으로 접힌 프레임

### 권장 2. 자동 retarget보다 "후보 검색 + 수동 선택"으로 쓴다

자동화는 후보를 찾는 데 사용한다.

예:

```text
1. .casc 파일들을 스캔한다.
2. 손 높이, 손 간격, 발 벌림 기준으로 후보 프레임을 점수화한다.
3. 상위 후보를 source frame bake로 굽는다.
4. 사람이 Cascadeur에서 보고 쓸 후보를 고른다.
```

### 권장 3. 수동 보정은 단일 소스 파일 안에서만 한다

다른 파일끼리 섞지 말고, 하나의 베이크 결과 안에서만 소폭 보정한다.

비교적 안전한 보정:

- 손 위치 약간 이동
- 발 위치 약간 이동
- 무기 위치/회전 약간 조정
- camera/view 확인용 컨트롤 정리

위험한 보정:

- pelvis와 spine을 서로 다른 소스에서 섞기
- 상체/하체를 다른 파일에서 부분 결합
- corrective/twist/bulge 컨트롤 직접 복사
- 여러 MainPoint를 동시에 강제 이동

## 실무 규칙

1. 원본 `.casc`를 직접 덮어쓰지 않는다.
2. 결과 파일명에 source와 frame을 남긴다.
3. 로그에는 source, frame, output, verify 결과를 남긴다.
4. 좌표가 바뀌었다는 것만으로 성공 판단하지 않는다.
5. 반드시 Cascadeur에서 시각 확인한다.
6. 메쉬가 깨진 결과는 재사용 후보에서 제외한다.

## 관련 생성 파일

실험 중 생성된 주요 파일:

```text
D-Ho_SourceBaked_01_GuardUpper_f000.casc
D-Ho_SourceBaked_02_EquipWeapon0423_003_f092.casc
D-Ho_SourceBaked_03_UnarmWeapon0331_f017.casc
D-Ho_SourceBaked_04_PlayerAttack01_f058.casc
D-Ho_SourceBaked_Combo_Lower01_Upper03.casc
D-Ho_SourceBaked_Combo_Upper03_Legs01.casc
```

실패 후보:

```text
D-Ho_Test_from_*.casc
D-Ho_BasePose_from_*.casc
D-Ho_Test_boxmode_sword_guard_pose*.casc
D-Ho_Test_sword_guard_pose.casc
D-Ho_BasePose_Final_002_sword_guard_pose.casc
```

## 재개 시 첫 작업

다음에 이어서 작업한다면 다음 순서를 권장한다.

1. `SourceBaked` 방식으로 안정 후보를 더 많이 굽는다.
2. 후보별 썸네일 또는 스크린샷을 수동으로 남긴다.
3. 깨진 후보와 쓸 수 있는 후보를 파일명 또는 별도 manifest로 구분한다.
4. 이후 레퍼런스 이미지와 가까운 후보 하나를 선택해 같은 파일 안에서만 소폭 보정한다.

