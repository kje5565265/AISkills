---
title: Cascadeur 캐릭터 리깅 — Quick Rigging부터 커스텀까지
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, rigging, skeleton, joint, quick-rigging, ue5-import]
ue5_relevance: high
---

# 02. 캐릭터 리깅 — Quick Rigging부터 커스텀 본까지

Cascadeur에서 캐릭터를 임포트하고 리그 컨트롤러를 생성하는 전체 절차. UE5 캐릭터/Mixamo/MetaHuman/CC 등 표준 스켈레톤은 1분 내 자동, 비표준 캐릭터는 수동 매핑.

## 1. 사전 요구 사항

- 캐릭터는 **FBX 또는 DAE 포맷**으로 익스포트되어 있어야 함
- **Joint Skeleton + Skinned Mesh**: 메시가 본에 스킨되어 있어야 함 (Cascadeur는 스키닝 기능 없음)
- **T-pose 또는 A-pose**: 좌우 대칭 자세
- **로컬 스케일 = 1.0**: 가능하면 1로 익스포트할 것 (외부 DCC에서 단위 조정)
- **모델 크기**: 평균 인간 사이즈 (~1.7m). 너무 크거나 작으면 AutoPhysics 부정확

### Local Scale 확인 방법
- Outliner에서 루트 본 선택 → Object Properties → Transform 탭
- Local Scale이 1이 아니면 외부 DCC에서 익스포트 옵션 수정 권장
- Cascadeur에서 임시로 변경 가능하나, 다른 엔진과의 파이프라인에서 문제 가능

## 2. 표준 스켈레톤 (자동 인식)

다음은 Quick Rigging Tool이 자동 인식하는 표준 스켈레톤:
- **Unreal Engine** (UE4/UE5 마네킹)
- **Mixamo**
- **Character Creator**
- **MetaHuman**
- **Ready Player Me**
- **Rokoko Newton**
- **Move.ai**
- **Xsens**

### 자동 리깅 절차
1. File → Import → FBX/DAE Model
2. 다이얼로그에서 Rig Mode로 진입
3. Quick Rigging Tool 자동 실행
4. "Character fully recognized" 표시 → 모든 포인트가 파란색
5. **Add Rig Elements** 클릭
6. **Generate Rig** 클릭
7. 완료 — Animation Mode로 전환해 즉시 작업 가능

## 3. 비표준 스켈레톤 수동 매핑

### 절차
1. Rig Mode → Quick Rigging Tool
2. 일부 포인트가 회색(미인식) → 수동 매핑 필요
3. 좌측 조인트 리스트에서 본 이름 선택 → 우측 스킴의 해당 포인트로 **드래그앤드롭**
4. 매핑되면 포인트가 파란색으로 변함

### 매핑 순서 (권장)
1. Pelvis → Stomach → Chest → Neck → Head (Spine 체인)
2. 한쪽(예: Right) Clavicle → Shoulder → Forearm → Hand
3. 한쪽 Thigh → Shin → Foot → Toe
4. **Mirror로 반대쪽 자동 생성**

### 누락 가능한 포인트
- **Stomach / Neck / Clavicle**: 없어도 됨 (해당 포인트는 회색 유지)
- **Shoulder / Forearm**: **반드시 필요** (이름이 파란색으로 마킹됨 = 필수)
- **Head**: 없으면 AutoPosing 동작 안 함

### 척추(Spine) 본이 더 많은 경우
- Cascadeur 스킴은 Pelvis/Stomach/Chest 3개만 지원
- 가장 위치적으로 일치하는 본을 선택해 매핑
- 본을 viewport에서 회전시켜 메시 영향을 확인 후 (Ctrl+Z로 되돌림) 결정

## 4. Mirror 작업

한쪽만 매핑 후 반대편 자동 생성:
1. Quick Rigging Tool의 **Mirror 그룹** 탭
2. **Original**: 매핑한 쪽의 본 이름 prefix (예: `_R`, `Right_`)
3. **Mirrored**: 반대쪽 prefix (예: `_L`, `Left_`)
4. 대소문자 + 언더스코어 등 모든 문자 정확히 입력 (case sensitive)
5. **Create Mirror Objects**

## 5. 손가락 리깅

### Auto Posing for Fingers (Pro 전용)
- 손가락 슬롯에 본 매핑 → 표준 5손가락이면 자동 포징 활성화
- 손가락이 5개 미만이면 자동 포징 안 됨 → Box Controller 사용

### 손가락 본이 없는 경우
- Box Controller만으로 작업 가능
- 자동 포징은 비활성화되지만 수동 작업 가능

## 6. 무기 리깅

### Case A: 무기가 이미 본에 parent 되어 있는 경우
- 무기 본을 캐릭터의 Weapon 슬롯에 드래그앤드롭

### Case B: 별도 FBX로 무기를 임포트하는 경우
1. **Animation Mode**에서 File → Add → FBX/DAE Add Model
2. 무기의 본을 선택 → Outliner에서 `Rig Info`를 Ctrl+클릭하여 다중 선택
3. Commands → Rig Info → **Add Joints**
4. Rig Mode 진입 → 무기가 보임 → Quick Rigging으로 매핑

### Case C: 본이 없는 메시(예: 단순 Sword)
1. Commands → Add Joints → 손잡이와 칼끝의 두 위치에 본 생성
2. 첫 본을 메시의 부모로 설정
3. 두 번째 본을 첫 본의 자식으로
4. 첫 본의 Local Scale로 무기 크기 조정 (Y값으로 길이 가늠 후 X/Z 동일값)
5. Rig Info에 본 추가 (Case B 절차 동일)

### 무기 Rigid Body 조정
- 무기의 Rigid Body 위치/크기는 캐릭터의 무게중심에 영향 → AutoPhysics에 직결
- Outliner에서 `Show prototypes/inner objects` ON
- Rigid Body만 선택해 위치 조정 가능 (다른 컨트롤러 영향 없이)
- **무게**: Object Properties → Physics → Mass. 기본 1kg. 무거운 무기면 5~20kg 정도. 100kg+로 설정하면 무게중심이 무기 쪽으로 완전히 쏠림.

### 무기 Center of Mass 시각화
- Mesh Mode → 무기 메시 + 캐릭터 메시 선택
- Posing Mode → 캐릭터 Center of Mass도 Shift 선택
- Commands → Center of Mass → **Snap Mesh to Center of Mass**
- 이후 Physics Assistant에서 무기 메시도 같이 표시됨

## 7. Rigid Body 일괄 조정 (예: 거대 로봇)

거대 캐릭터는 모든 Rigid Body의 mass·shape·size를 키워야 함:
1. 한쪽(예: Right Arm)만 먼저 조정
2. 다른 쪽 Rig Element를 **삭제** (림 base 더블클릭 → Delete Rig Elements)
3. 일반 Rigging 도구의 Mirror 그룹에서 평면·prefix 지정 후 **Create Mirror Object**
4. Quick Rigging Tool로 미러하면 안 됨 — 그러면 초기값으로 리셋되어 변경사항 손실

## 8. 추가 본 (귀, 꼬리, 망토 등)

### Box Controller (단순)
- Physics 영향 없음, 모양만 제어
- Add Rig Element → Box Controller만 체크
- Translate는 메시 변형 위험 → Rotate Manipulator(E) 사용 권장
- Local Tail Mode + 로컬 회전이 가장 자연스러움

### Physics Body가 필요한 경우 (예: Secondary Motion 적용할 귀)
- Box Controller 체크 해제 → 필요한 옵션 선택
- 추가 포인트 위치 조정 (방향 결정)
- AutoPosing이 머리만 제어하므로 귀가 IK처럼 고정됨 → **FK로 변경 필요**:
  - T-pose 복귀: Box Controller 전부 선택 → Commands → To T-Pose
  - Point Controller Mode → 귀 포인트 선택 → Point IK/FK Settings → **FK**
  - 이후 머리 회전 시 귀가 자연스럽게 따라감

## 9. End Point 위치 조정

End Point(체인 끝의 추가/방향 포인트)는 AutoPosing 동작에 영향을 줌:
- 체인 **중간** 포인트는 절대 이동 금지 (예측 불가 동작)
- **End Point만 이동** 가능
- 머리 위 Direction Point가 너무 낮으면 → Rig Mode에서 위로 늘림
- 손의 Direction Point는 새끼손가락 방향, Additional Point는 검지 방향이 표준
- 발: Direction Controller를 발끝까지 늘림. 단, 두 포인트가 만나는 경첩은 두 포인트를 함께 선택해 이동

## 10. Setting Up Character — 리타기팅 흐름 (Mocap Course 발췌)

리타기팅의 기본 흐름:
1. Tab 1: 리그가 생성된 **타겟 캐릭터** 씬 열기
2. Tab 2: Cascadeur 샘플의 **소스 스켈레톤** 씬 (Mixamo, Move.ai, Rokoko Newton, Xsens 등)
3. Tab 2에 Mocap FBX 임포트 → 트랙명 클릭으로 전 프레임 선택 → Edit → Retargeting → **Copy**
4. Tab 1로 전환 → 프레임 수를 소스보다 많거나 같게 늘림 → 모든 프레임 선택 → Edit → Retargeting → **Paste**
5. 새 이름으로 저장

### 리타기팅 제약
- **양쪽 캐릭터 모두 AutoPosing Rig 필요** (Quick Rigging으로 생성)
- **Pro 라이선스 전용 기능**
- 길이가 다른 인터벌도 가능 — 단 Paste 측에 충분한 프레임 확보 필요

## 11. 스타팅 씬 저장

리깅을 매번 다시 하지 않으려면:
1. 임포트 + 리깅 + 무기 + 컨스트레인트까지 끝낸 씬을 **Base Pose**로 저장
2. 새 애니메이션 작업 시 Base Pose를 열고 **다른 이름으로 저장**
3. 새 씬에서 Mocap 임포트 → 작업 → 저장

이 패턴은 다음 매뉴얼(06, 07)에서 핵심으로 사용됨.

## 12. 주의 사항

- **Cascadeur 리그 컨트롤러는 다른 소프트웨어로 익스포트되지 않음** — Cascadeur 안에서만 사용
- 리깅 후 캐릭터를 export 하면 본 + 메시 + 애니메이션만 나감 (rig 컨트롤러는 빠짐)
- 따라서 Cascadeur ↔ UE5 파이프라인은 항상 **본 단위 FBX**로 주고받음
