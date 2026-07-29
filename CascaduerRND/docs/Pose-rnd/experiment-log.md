# Pose R&D Experiment Log

> **애니메이터 제공 자료 (비 R&D)** — A/B 트랙과 무관. [트랙 구분](../cascadeur-rnd-tracks.md)

작성일: 2026-06-18  
실험일: 2026-06-17

## 1. 이미지 레퍼런스 직접 포즈화

### 목표

이미지 속 포즈를 `D-Ho_BasePose_Final_002.casc` 또는 `D-Ho_Test.casc`에 한 프레임 포즈로 적용한다.

### 주요 스크립트

```text
make_sword_guard_pose.py
make_image_pose_with_controls.py
make_image_pose_visible_controls_simple.py
make_image_pose_visible_controls_moderate.py
make_image_pose_silhouette_only.py
make_image_pose_sequential_controls.py
make_dho_test_silhouette_pose.py
```

### 결과

실패.

관찰:

- bone/local rotation만 조작하면 화면 변화가 거의 없었다.
- MainPoint/AutoPosing 계열 컨트롤을 직접 올리면 팔이 지나치게 올라가거나 팔다리가 꼬였다.
- Cascadeur solver가 여러 컨트롤을 동시에 맞추는 과정에서 예상과 다른 보정이 발생했다.

생성 파일 예:

```text
D-Ho_BasePose_Final_002_sword_guard_pose.casc
D-Ho_Test_sword_guard_pose.casc
TEST_single_hand_control_up.casc
```

## 2. Box 컨트롤 기반 시도

### 목표

AutoPosing/MainPoint보다 안정적인 Box 컨트롤을 사용해 큰 실루엣만이라도 레퍼런스에 가깝게 만든다.

### 주요 스크립트

```text
make_dho_test_boxmode_pose.py
make_dho_test_boxmode_sword_guard_pose_v2.py
make_dho_test_boxmode_sword_guard_pose_v3.py
```

### 결과

부분 실패.

관찰:

- 팔이 올라가는 등 일부 변화는 확인됐다.
- 하지만 손/팔/몸통/다리의 관계가 레퍼런스와 맞지 않았다.
- v3는 손 높이를 더 올렸지만 팔 컨트롤이 과하게 튀어 꼬임 가능성이 커졌다.

생성 파일 예:

```text
D-Ho_Test_boxmode_sword_guard_pose.casc
D-Ho_Test_boxmode_sword_guard_pose_v2.casc
D-Ho_Test_boxmode_sword_guard_pose_v3.casc
```

## 3. 기존 `.casc` 포즈 후보 스캔

### 목표

컴퓨터에 저장된 Cascadeur 작업 파일에서 양손이 높고 가까운 포즈를 찾아 후보로 사용한다.

### 주요 스크립트

```text
scan_upper_pose_frames.py
scan_animater_casc_hands.py
scan_pose_transfer_candidates.py
```

### 기준

점수화 기준:

- 양손의 최소 Y 높이
- 양손 평균 높이
- 양손 간 거리
- 손과 머리의 거리
- 발 벌림과 전후 깊이

### 주요 후보

```text
D:\work\project navi\3D\0427\Player-Attack01.casc frame 58
D:\work\project navi\3D\0616\AS_Ho_HC_NAttack01_To_NeutralIdle_Anim.casc frame 17
D:\work\project navi\3D\0616\AS_Ho_HC_NAttack04_To_NeutralIdle_Anim.casc frame 42
D:\work\project navi\3D\0423\003\Equip_Weapon.casc frame 92
D:\work\project navi\3D\0331\test\Unarm_Weapon.casc frame 17
```

## 4. 기존 포즈를 `D-Ho_Test.casc`에 이식

### 목표

기존 작업 파일의 포즈 컨트롤 좌표를 `D-Ho_Test.casc`에 적용한다.

### 주요 스크립트

```text
transfer_ranked_existing_poses_to_dho_test.py
transfer_ranked_existing_poses_lowlevel.py
```

### 결과

실패.

관찰:

- 일부 파일에서 컨트롤 좌표는 바뀌었다.
- 하지만 메쉬가 크게 깨졌다.
- 낮은 레벨 `RegularData` 방식은 저장 반영이 되지 않거나 기본 포즈로 남았다.

생성 파일 예:

```text
D-Ho_Test_from_01_PlayerAttack01_f058.casc
D-Ho_Test_from_02_HoHC_NAttack01_f017.casc
D-Ho_Test_from_03_HoHC_NAttack04_f042.casc
D-Ho_Test_from_04_EquipWeapon0423_003_f092.casc
D-Ho_Test_from_05_UnarmWeapon0331_f017.casc
D-Ho_Test_from_06_HoEquipWeapon001_f008.casc
```

결론:

`D-Ho_Test.casc`는 참고 소스들과 리그/메쉬/solver 상태가 달라 좌표 복사에 취약하다.

## 5. 기존 포즈를 `D-Ho_BasePose_Final_002.casc`에 이식

### 목표

`D-Ho_BasePose_Final_002.casc`는 참고 데이터와 더 가까운 리그일 가능성이 있으므로 다시 이식한다.

### 주요 스크립트

```text
transfer_existing_poses_to_dho_basepose.py
```

### 결과

실패.

관찰:

- 1~5번 후보는 화면상 기본 포즈처럼 보였다.
- 6번 후보는 메쉬가 깨졌다.
- 로그상 `applied=51`이더라도 실제 Cascadeur 화면에서는 최종 포즈 레이어에 반영되지 않는 경우가 있었다.

생성 파일 예:

```text
D-Ho_BasePose_from_01_GuardUpper_f000.casc
D-Ho_BasePose_from_02_WalkGuardUpper_f042.casc
D-Ho_BasePose_from_03_CombatUpper_f000.casc
D-Ho_BasePose_from_04_EquipWeapon0423_003_f092.casc
D-Ho_BasePose_from_05_UnarmWeapon0331_f017.casc
D-Ho_BasePose_from_06_PlayerAttack01_f058.casc
```

## 6. 소스 프레임 전체 베이크

### 목표

이식하지 않고, 기존 `.casc` 작업 파일의 특정 프레임 자체를 한 프레임 포즈 파일로 굽는다.

### 주요 스크립트

```text
bake_existing_source_pose_candidates.py
AnimAutomation\Scripts\Cascadeur\Automation\bake_pose_database_from_casc_frame.py
```

### 결과

가장 안정적.

생성 파일:

```text
D-Ho_SourceBaked_01_GuardUpper_f000.casc
D-Ho_SourceBaked_02_EquipWeapon0423_003_f092.casc
D-Ho_SourceBaked_03_UnarmWeapon0331_f017.casc
D-Ho_SourceBaked_04_PlayerAttack01_f058.casc
```

관찰:

- 1번, 2번은 로그상 정상 검증됐다.
- 4번은 공격 중간 프레임이라 메쉬가 깨졌다.
- 이 방식은 "대상 파일에 포즈를 이식"하는 것이 아니라 "소스 파일의 포즈를 그대로 단일 프레임 파일로 저장"하는 방식이다.

## 7. 베이크 파일끼리 상체/하체 조합

### 목표

1번 베이크 파일의 하체와 3번 베이크 파일의 상체를 조합한다.

### 주요 스크립트

```text
combine_source_baked_lower1_upper3.py
combine_source_baked_upper3_legs1.py
```

### 결과

실패.

생성 파일:

```text
D-Ho_SourceBaked_Combo_Lower01_Upper03.casc
D-Ho_SourceBaked_Combo_Upper03_Legs01.casc
```

관찰:

- 두 조합 모두 메쉬가 깨졌다.
- 상체/하체를 나누어 섞으면 골반, spine chain, IK/FK, corrective 계층이 서로 맞지 않아 깨지는 것으로 보인다.

