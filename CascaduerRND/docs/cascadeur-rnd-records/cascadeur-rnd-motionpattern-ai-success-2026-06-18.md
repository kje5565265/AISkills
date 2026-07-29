# 2026-06-18 MotionPattern AI Success Record

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

이 문서는 기존 `docs/cascadeur-rnd-records/cascadeur-rnd-success-notes.md`를 대체하거나 수정하지 않는다.

기존 성공문서에는 UE 시퀀스와 Cascadeur 사이의 데이터 왕복, root motion bake, PoseDatabase 적용, Bezier 기반 보간 등 여러 기술 성공 기록이 섞여 있다. 이번 기록은 그 위에 새로 도출된 현재 R&D 기준의 성공 패턴을 별도 문서로 남긴다.

## 결론

현재까지의 결과 기준으로, `UE/GASP trajectory + 방향별 PoseDatabase guide pose + Cascadeur AI Inbetweening / AutoPhysics` 조합은 기존 Bezier 중심 제작 방식보다 상위 개념의 제작 방식으로 본다.

핵심은 AI가 텍스트 상상으로 사람 움직임을 만드는 것이 아니다. 실제 UE/GASP AnimSequence와 PoseDatabase에서 얻은 움직임 패턴을 기준으로, Cascadeur 안에서 sparse guide pose 사이를 AI Inbetweening과 물리 보정으로 풀어내는 방식이다.

즉 현재 성공 패턴은 다음과 같다.

- UE/GASP trajectory는 COM 이동 방향, 거리, 회전 의도를 제공한다.
- PoseDatabase는 발 지지, 스윙, 골반/상체/무기 자세, 방향별 redirect pose를 제공한다.
- Cascadeur의 AI Inbetweening / AutoPhysics는 guide pose 사이의 몸 균형, 접지, 보간을 채운다.
- Bezier는 메인 제작 방식이 아니라 보조 보정 또는 fallback 도구로 본다.

## 왜 새 기록으로 분리했는가

기존 성공 기록은 여전히 중요하다. 특히 UE 시퀀스와 Cascadeur 사이의 데이터 교환, root motion bake, PoseDatabase 적용 검증 같은 내용은 현재 방식의 기반이다.

하지만 기존 문서를 직접 수정하면 과거의 성공 맥락과 현재의 상위 제작 방식이 섞여 혼란이 생긴다. 따라서 이번 결과는 별도 성공 기록으로 분리한다.

이 문서의 목적은 다음이다.

- 현재 R&D가 어떤 과정을 거쳐 MotionPattern 기반 제작 방식에 도달했는지 남긴다.
- 기존 Bezier/수동 곡선 방식과 현재 AI Inbetweening/AutoPhysics 기반 방식의 차이를 명확히 한다.
- 최근 L/R/BL/BR 제작에서 검증된 규칙을 다음 생성 작업의 기준으로 남긴다.

## 도달 과정

### 1. 정면 전투 걷기 분석

초기에는 애니메이터가 제작한 정면 전투 걷기 파일을 분석했다.

분석 대상:

- `Cascadeur_Animater/AS_M_Combat_Walk_Loop_F.casc`

이 분석에서 얻은 핵심은 포즈를 그대로 복사하는 것이 아니라, 보행 패턴을 분리해서 봐야 한다는 점이었다.

- 지지발과 스윙발은 대략 14~15프레임 단위로 교대된다.
- passing 구간에서 양발 중심 거리가 가까워질 수 있다.
- 하지만 정상 passing과 다리 꼬임/교차는 구분해야 한다.
- 발 일부가 바닥 아래로 내려간다고 해서 곧바로 실패로 보면 안 된다.
- 실패 후보는 지속적인 바닥 관통, 지지발 미끄러짐, 다리 교차, 골반 붕괴가 함께 나타나는 경우다.

이 단계에서 얻은 것은 "사람이 만든 포즈를 복사하자"가 아니라, "발/골반/상체/COM/무기 자세가 어떤 상황에서 어떻게 움직이는지 학습하자"였다.

### 2. UE/GASP 회전 후 걷기 분석

이후 UE/GASP AnimSequence의 trajectory 분석으로 확장했다.

중요한 분석 대상:

- `MH_M_Neutral_Walk_Reface_Start_F_L_090.uasset`
- `MH_M_Neutral_Walk_Reface_Start_F_R_090.uasset`
- `MH_M_Neutral_Walk_Reface_Start_F_R_180.uasset`
- `MH_M_Neutral_Walk_Reface_Start_F_L_180.uasset`
- `MH_M_Neutral_Walk_Turn_R_090_Lfoot.uasset`
- `MH_M_Neutral_Walk_Turn_R_090_Rfoot.uasset`
- `MH_M_Neutral_Walk_Turn_R_180_Lfoot.uasset`
- `MH_M_Neutral_Walk_Arc_F_Small_R.uasset`

이 단계에서 중요한 관점 전환이 있었다.

UE/GASP trajectory는 완성 포즈 정답이 아니다. 특히 시작 포즈 데이터가 없거나, 0번 포즈가 현재 Cascadeur base pose와 다를 수 있다. 따라서 UE/GASP 분석 결과는 "이동/회전 의도와 타이밍"으로 사용하고, 실제 몸 자세는 PoseDatabase와 Cascadeur 보간으로 구성해야 한다.

### 3. Cascadeur 파일과 UE AnimSequence 분석의 차이 정리

Cascadeur `.casc` 파일 분석은 실제 rig/pose/COM/foot contact를 직접 볼 수 있다는 장점이 있다.

반면 UE AnimSequence 분석은 다음 성격이 강하다.

- trajectory, root motion, 방향 전환 의도 파악에 유리하다.
- 실제 시작 포즈나 full-body guide pose가 부족할 수 있다.
- GASP trajectory를 포즈 정답으로 보면 안 된다.

따라서 현재 R&D에서는 애니메이터가 만든 `.casc` 자체보다, 실제 인간형 모델의 애니메이션 동작과 UE/GASP trajectory를 함께 보고 "움직임 패턴"을 학습하는 쪽이 중요하다.

### 4. R 회전 실패와 COM 책임 분리

초기 R 회전 생성에서는 여러 문제가 반복됐다.

- 캐릭터가 오른쪽으로 충분히 이동하지 않았다.
- COM 데이터가 제대로 들어가지 않아 제자리에서 애니메이션만 재생됐다.
- 회전 후 진행 방향이 아니라 Front를 바라보며 걷는 문제가 있었다.
- 몸이 기울어진 상태로 걷거나, 걷는 중 상체가 불필요하게 흔들렸다.
- pelvis에 trajectory key를 박아 움직임 책임이 섞이는 문제가 다시 나타났다.

이 과정에서 현재 규칙이 다시 정리됐다.

- 이동 방향과 이동 거리는 COM이 담당한다.
- pelvis는 trajectory 운반자가 아니다.
- PoseDatabase의 COM 값은 최종 trajectory가 아니라 pose shape의 일부로 본다.
- COM 이동과 pose 배치는 분리해서 검증한다.
- 생성 후 plan pose id, COM 축, 회전 방향을 반드시 확인한다.

#### 2026-06-18 추가: 정면 trajectory와 COM facing은 별도 검증한다

`ForwardWalk_GaspLoop_ContactOnly_v2_FrontFacing_PostAutoPhysics.casc`에서는 COM position trajectory가 frame 0~60에 +Z 428.530cm로 정상 적용됐지만, COM rotation/facing이 뒤를 보면서 백스텝처럼 보였다. 즉 trajectory가 맞아도 facing이 맞는 것은 아니다.

같은 pose 배치와 같은 COM position trajectory를 유지하고 COM rotation policy만 `targetRootYaw=-90`에서 `targetRootYaw=+90`으로 바꾼 `ForwardWalk_GaspLoop_ContactOnly_v4_ComFacingFlip.casc`에서 정면 걷기로 확인됐다.

이번 케이스의 원인은 사용한 contact pose가 순수 애니메이터 정면 원본이 아니라 `Reface_FR90_MotionPattern_v8_RightFacingYaw_ComPoseCleanup.casc`에서 harvest한 포즈였다는 점이다. 따라서 forward reference COM rotation 자체가 방향성 있는 결과물의 흔적을 갖고 있었다.

추가 규칙:

- `targetRootYaw` 부호는 절대 규칙이 아니라 source pose / reference COM rotation에 종속된다.
- L/R 성공 사례의 `Left=+90`, `Right=-90` 규칙을 direction-specific harvest pose 기반 front loop에 그대로 적용하지 않는다.
- COM position은 실제 global delta가 목표 방향/거리로 들어갔는지 확인한다.
- COM rotation/facing은 이동 방향을 보고 걷는지, 이동 방향과 반대로 보며 backstep처럼 보이는지 별도로 확인한다.
- `targetRootYaw` 후보가 헷갈리면 `+90/-90` 중 하나를 추정으로 확정하지 말고, 짧은 후보 파일로 visual/facing 확인 후 확정한다.

### 5. 방향별 PoseDatabase 선택 규칙 확립

기존 실패 중 하나는 R 결과를 수정해서 L 결과를 만드는 식의 얕은 변형이었다.

대표적인 실패 결과:

- `Cascadeur_Auto_Result/Reface_FL90_FromFR90Pose_v1_LeftTrajectory_ComPoseCleanup.casc`

이 파일은 COM은 L 방향으로 움직였지만, 0~17프레임에 R 계열 pose인 `redirect_rr_*`가 들어가 있었다. 이것은 MotionPattern Learning 관점에서 잘못된 결과다. L trajectory에는 L 방향의 pose 판단이 다시 수행되어야 한다.

현재 규칙:

- `F_L_090`은 `redirect_ll_*` 계열을 사용한다.
- `F_R_090`은 `redirect_rr_*` 계열을 사용한다.
- `F_L_180`은 `redirect_bl_*` 계열을 사용한다.
- `F_R_180`은 `redirect_br_*` 계열을 사용한다.
- 이전 결과의 pose list를 그대로 복사해서 방향만 바꾸지 않는다.
- 매 생성마다 UE trajectory 분석, segment 판단, PoseDatabase 검색, COM/rotation policy, sanity check를 처음부터 다시 수행한다.

### 6. L/R/BL/BR 제작 성공

최근 생성에서 L/R 90도와 BL/BR 180도 계열이 실제로 동작하는 결과를 얻었다.

검증된 산출물:

- `Cascadeur_Auto_Result/Reface_FR90_MotionPattern_v8_RightFacingYaw_ComPoseCleanup.casc`
- `Cascadeur_Auto_Result/Reface_FL90_FromUE_NewRedirectPose_v54_AnimAutomationRegen.casc`
- `Cascadeur_Auto_Result/FL180_BackLeftTurn_MotionPattern_v1.casc`
- `Cascadeur_Auto_Result/FR180_BackRightTurn_MotionPattern_v1.casc`

중요한 검증 포인트:

- R 90도는 COM이 `-X` 방향으로 진행한다.
- L 90도는 COM이 `+X` 방향으로 진행한다.
- 180도 후방 계열은 COM이 `-Z` 방향으로 진행한다.
- L/R은 각각 `redirect_ll_*`, `redirect_rr_*` 계열을 사용해야 한다.
- BL/BR은 각각 `redirect_bl_*`, `redirect_br_*` 계열을 사용해야 한다.
- 뒤로 도는 동작은 17프레임에서 정확히 180도 정렬이 끝나지 않아도, 18~22프레임에서 남은 회전이 자연스럽게 흡수될 수 있다.

## 현재 방식이 기존 Bezier 방식보다 상위인 이유

기존 방식에서는 사람이 직접 곡선, key frame, 보간 형태를 설계하는 비중이 컸다.

현재 방식에서는 다음처럼 책임이 분리된다.

- UE/GASP trajectory: 어디로 얼마나 움직이고, 어느 방향을 향해야 하는지
- PoseDatabase: 그 상황에서 사람 몸이 어떤 지지/스윙/상체/무기 자세를 가져야 하는지
- Cascadeur AI Inbetweening / AutoPhysics: sparse guide pose 사이의 균형과 물리적인 연결
- Bezier: 필요할 때 특정 구간을 보정하는 보조 수단

따라서 현재 방식은 "Bezier를 더 잘 쓰는 방식"이 아니라, Bezier 중심 방식 위에 올라간 MotionPattern 기반 제작 방식이다.

## 현재 표준 제작 판단

새 CASC를 만들 때는 다음 순서를 따른다.

1. UE/GASP motion-analysis JSON에서 trajectory와 방향 의도를 확인한다.
2. redirect / bridge / steady walk 구간을 새로 판단한다.
3. 방향별 PoseDatabase 후보를 새로 검색한다.
4. 발 지지, lead foot, swing foot, pelvis yaw, weapon direction을 함께 본다.
5. COM position trajectory를 적용한다.
6. COM rotation / facing policy를 적용한다.
   - COM position이 맞아도 COM rotation/facing이 뒤집힐 수 있으므로 별도 검증한다.
   - direction-specific harvest pose를 forward reference로 사용할 때 `targetRootYaw` 부호는 source pose 기준 facing에 종속된다.
7. pelvis에 trajectory 책임을 넘기지 않는다.
8. sparse guide pose 사이를 Cascadeur AI Inbetweening / AutoPhysics로 풀도록 구성한다.
9. 생성 후 plan pose id, COM 축, 회전 방향, 다리 교차, 몸 기울기, 걷기 흔들림을 확인한다.

## 남은 한계

이번 결과는 대량 제작 완성 선언이 아니다.

현재 확인된 것은 다음이다.

- L/R/BL/BR 방향 생성 가능성이 실제로 열렸다.
- COM trajectory와 방향별 PoseDatabase를 분리하면 이전보다 안정적인 결과가 나온다.
- 긴 프레임에서도 Cascadeur 내부 보간을 활용할 수 있는 가능성이 보인다.

아직 남은 과제:

- 걷기 품질은 더 다듬어야 한다.
- 대량 400~500개 제작 가능성은 아직 검증 완료가 아니다.
- AutoPhysics/Snap 적용 여부는 각 산출물별 로그와 결과로 따로 확인해야 한다.
- UE/GASP trajectory와 Cascadeur guide pose 사이의 시작 포즈 차이는 계속 주의해야 한다.

## 다음 작업 기준

이후 R/L/RB/LB 또는 다른 방향 전환을 만들 때는 이 문서를 현재 성공 패턴의 기준 기록으로 본다.

다만 이 문서는 `MotionPattern Learning` 문서가 아니다. 실제 파일 분석에서 얻은 발/골반/상체/COM/무기 패턴은 계속 다음 문서에 누적한다.

- `docs/cascadeur-rnd/cascadeur-rnd-motion-pattern-learning.md`

이 문서는 그 학습 결과를 바탕으로 실제 CASC 제작이 성공한 과정을 기록하는 record 문서다.
