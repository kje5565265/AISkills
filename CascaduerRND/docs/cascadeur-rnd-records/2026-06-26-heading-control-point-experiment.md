# heading 제어점 실험 — root vs COM (조남영 트랙 B, 2026-06-26)

> **R&D 트랙: B** — AutoPhysics 물리생성. [트랙 구분](../cascadeur-rnd-tracks.md)

> 목적: "캐릭터 facing(heading)을 어디에 부여해야 AutoPhysics가 존중하는가"를 데이터로 확정.
> 배경: 생성물 root=0 발견 → heading은 측정이 아니라 생성 시 부여하는 입력([[strafe-vs-moveforward-heading-course-slip]]). "어느 채널에 부여하나"가 핵심 질문.

## 결론 (한 줄)

**heading 입력 제어점 = COM(Center of mass). root가 아니다.** COM rotation = heading, COM position = course. 둘 독립 → strafe(facing≠course) 표현 가능. AutoPhysics가 COM heading을 존중·보존. 단 strafe 품질엔 발 스텝 포즈도 heading 정렬 필요. root는 전파 안 되는 export 출력 채널.

## 실험 설계

- 소스: `D:\CascadeurTest\Ho_StepGen_D119_FK.casc` (1-step, COM course +Z 119, 53f).
- 검증 패턴: `Local/Scripts/probe_root_inject_yaw.py`(root rot 주입), `probe_com_inject_yaw.py`(COM rot 주입, position=course 유지), `probe_root_motion.py`(root/pelvis/attach/COM 전프레임 pos_range·yaw 측정), `ap_drive.ps1`(AutoPhysics 무인).
- 측정 = global_rotation yaw(quat forward) + global_position range.

## 결과 데이터

### 실험 1: root에 yaw +45° 주입 → AutoPhysics

| 노드 | AP 전 | AP 후 |
|---|---|---|
| root yaw | 90.0 | **90.0 (보존)** |
| pelvis yaw | -134.88 | **-134.88 (불변)** |
| attach yaw | 89.04 | 89.04 |

### 실험 2: COM에 yaw +90° 주입(course 유지) → AutoPhysics

| 노드 | AP 전 | AP 후 |
|---|---|---|
| pelvis yaw | -44.88 (=−134.88+90) | **-44.88 (보존)** |
| COM course(z) | 0→116 | **0→116 (유지)** |
| pelvis y_range | 4.16 | **33.07** |
| (대조: forward riy AP 후 pelvis y_range) | — | 4.29 |

## 확정 가설

- **H1 ✓** AutoPhysics는 root 키를 지우지 않고 보존한다.
- **H3 ✗** root는 입력 제어점이 아니다. root 회전이 바디로 전파되지 않음 — pelvis는 컨트롤러(pelvis_MainPoint)로 독립 구동, `attach`(순수 FK 자식)만 root 추종. **root = export 출력 채널**(UE root motion은 export 시 bake).
- **H4 ✓ COM이 facing 입력 제어점.** COM rotation +90° → pelvis(전신) facing 정확히 +90° 회전.
- **H5 ✓** AutoPhysics가 COM heading을 존중·보존(AP 후 facing 유지) — 강제 아닌 레버([[quality-via-loose-harness-not-forcing]]).
- **H6 ✓** facing(COM rot)+course(COM pos) 분리 = strafe 구조가 AP를 통과해 유지.
- **H7 ⚠️** facing만 돌리고 발 스텝을 forward로 두면 AP 붕괴(pelvis 상하 출렁 4→33, forward 대비 8배). **strafe 품질 = 발 스텝 포즈도 heading 정렬 필요.** (y 출렁이 진짜 붕괴인지 viewport(조남영) 최종 판정.)

## 파이프라인 함의

- "A(생성 입력으로 heading 부여, AP 존중)"는 **동작 가능 — 단 root가 아니라 COM 채널로.**
- course = COM position(현행 StepGen이 이미 설정), heading = COM rotation(신규 부여 지점).
- strafe 정규 생산 = COM heading 부여 + **발 스텝 포즈를 heading 방향으로 정렬**(미구현, H7) → AutoPhysics.
- root는 export 단계에서 COM→root bake(`bake_root_motion_from_pelvis` 확장: position+rotation)로 채움.

## 산출물 (Local/Generated)

- `riy_D119_AP_001.casc` — root yaw 주입+AP. root 보존되나 바디 전파 X(실험1 증거).
- `ciy_D119_AP_001.casc` — COM heading +90 strafe seed. facing≠course 분리 됨, 단 스텝 불일치로 상하 출렁(H7, viewport 검증 대상).

## 다음

1. **viewport(조남영)로 `ciy_D119_AP_001` 확인** — H7(스텝 불일치 출렁) 최종 판정.
2. strafe면 발 스텝 포즈를 heading 방향으로 정렬하는 생성 단계 추가 → COM heading + 정렬 스텝 → AP → 제대로 된 strafe.
3. export bake에 rotation(heading) 부여 확장.

## 2026-06-27 후속 — strafe heading은 별도 난제로 보류 (/goal 우선순위)

mover 주입 접근이 전면 실패함을 확정. forward-F 게이트가 strafe(fan-out)보다 우선이므로 보류:
- **COM 통째 회전 = pelvis 고관절 인체 불가능각 → f30 snap** (viewport 확인, 조남영). "strafe seed / H6" **철회** — 수치상 facing≠course 분리됐어도 동작은 고관절 파괴. f30 직전 pelvis가 불가능 각도로 가다 한 프레임에 정상 snap.
- **pelvis blade는 heading 0%(root만)도 100%(COM통째)도 아닌 동역학 출력** (사용자 원칙). 두 극단 모두 실패 — root 주입은 전파X(pelvis 불변), COM 주입은 pelvis 100% 강제(고관절 파괴).
- **mover(root/COM)에 heading 회전을 주입하는 로직 자체가 실패.**
- **흉부 spine = Spline IK 구동**(`spline_ik(0)`: SplineIk=joints+points, 마디별 spline position helper/offset box). spine local_rotation 직접 주입·spline position helper rotation 주입 **모두 spine global yaw 무효**(spine_04 -137 불변). 상체 facing을 단순 본/helper 회전으로 못 줌.
- 단 **발 디딤(접지 순서·위치)·course는 AutoPhysics가 이상적으로 생성**(사용자 viewport) — strafe 핵심 일부는 동역학으로 성공.
- 부수: euler 시계열은 gimbal/wrap으로 신뢰 불가(viewport가 오라클).
→ **별도 난제 "Spline IK 흉부 facing 제어"로 보류. forward-F 정규 프로세스 확정 후 재개**(strafe = forward-F viewport 통과 후 fan-out 단계).
