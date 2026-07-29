---
title: Cascadeur 애니메이션 제작 — 워크 사이클·루트·인비트위닝·손가락
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, walk-cycle, root-controller, inbetweening, finger-posing]
ue5_relevance: medium
---

# 05. 애니메이션 제작 — 워크 사이클, Root Controller, Inbetweening, 손가락

키프레임 애니메이션 제작 워크플로우. 워크 사이클을 처음부터 만드는 절차, In-place 모션을 이동 모션으로 바꾸는 Root Controller, 2025.3 신기능 Inbetweening, 손가락 포징.

## 1. 워크 사이클 만들기 (전체 절차)

### 1.1 셋업
- 캐릭터 임포트 및 리깅 완료
- 두 개의 뷰포트로 분할 (Front + Side) — 측면에서 보행 호 트래킹

### 1.2 Frame 0 — Contact Pose (앞다리 접지)
1. AutoPosing 모드에서 한쪽 발(예: 오른발)을 앞으로 이동
2. **머리/허리 Direction Point를 Shift+Z로 잠금** → 캐릭터 본체가 발 따라 회전하지 않게
3. 다른 발을 뒤로 이동 (뒷꿈치 들기 위해 토 컨트롤러로 살짝 들어 올림)
4. **팔은 다리와 반대 방향**: 오른발 앞이면 왼팔 앞, 오른팔 뒤
5. 토르소를 앞다리 쪽으로 살짝 회전, 힙은 뒷다리 쪽으로 살짝 회전 → 자연스러운 트위스트
6. **무릎 각도 주의**: 180°(완전 펴짐) 금지, 75° 정도 굽힘

### 1.3 Frame 12 (또는 중간 키) — Mirrored Contact
1. 새 키 프레임 생성 (F)
2. 펠비스 더블클릭으로 캐릭터 전체 선택
3. **Mirror Tool → YZ plane → Mirror on current frame**
4. 결과: 첫 포즈가 좌우 대칭으로 복사됨

### 1.4 인터폴레이션 + 인터미디어트 키
1. 첫 키와 두 번째 키 사이 모든 프레임 선택 → **Bezier Clamped**
2. **팔 트랙**의 인터폴레이션을 **FK**로 변경 → 호 궤적 생김
3. Frame 6쯤에 새 키 추가 (Passing Pose)
4. 발 끝의 포인트를 Shift+Z로 비활성 → 발이 자동으로 바닥에 안착
5. 들리는 발은 살짝 위로
6. Frame 3과 Frame 9 정도에 추가 키로 디테일 조정 (앞다리 들리기 시작, 착지 직전 등)

### 1.5 Trajectory Pin
- 발을 선택하고 **궤적 핀** ON → 발 궤적이 viewport에 표시됨
- 자연스러운 발 궤적은 **물방울(raindrop) 모양** — 뒤쪽 끝이 뾰족
- 궤적이 그에 가깝게 발 위치 미세 조정

### 1.6 Second Step (반대쪽)
1. 프레임 수를 두 배로 늘림 (Shift + 휠로 인터벌 늘리기)
2. 첫 사이클의 키들을 복사 (펠비스 더블클릭으로 전체 선택 → 모든 프레임 선택)
3. **두 번째 반쪽에 Mirror** (단, **Pin 버튼이 OFF여야** — Pin이 ON이면 Fixed Interpolation으로 들어감)
4. Mirror Plane 지정 후 적용
5. 전체 사이클 완성

### 1.7 Cycle 만들기 + 확장
1. 마지막 프레임 제외 모든 프레임 선택 → **Create Cycle 버튼**
2. 사이클 프레임은 핑크 외곽선으로 표시
3. 마지막 프레임 드래그로 사이클 확장 (3사이클 권장 — AutoPhysics 블렌딩 마진)

### 1.8 AutoPhysics 적용
1. AutoPhysics ON → 발이 fulcrum 인식 안 되어 캐릭터가 점프함
2. **모든 발 포인트 선택 → Object Properties → Fulcrum Point → Max Speed = 10** (또는 그 이상)
3. 이제 발이 fulcrum으로 인식됨
4. **Smooth Trajectory** 추가 (점프/아크용)
5. **Secondary Motion** 추가 (팔 자연스러운 흔들림)
6. Snap to AutoPhysics → 베이크
7. **3사이클 중 가운데 1사이클만 추출**해서 사용 (양 끝은 블렌딩 영향)

## 2. Root Controller — In-Place를 Forward Motion으로

### 사용 시점
- In-place 워크 사이클을 만들었지만 실제 게임에서는 캐릭터가 전진해야 할 때
- 또는 단순히 Cascadeur 안에서 캐릭터를 일정 방향으로 이동시키고 싶을 때

### 절차
1. Commands → Add → Cube (또는 임의 transform 객체)
2. 별도 트랙으로 분리 (`root_controller`로 이름 변경)
3. 불필요한 키 제거 (Alt + F)
4. **모든 포인트 선택 → Cube Shift 선택 → Commands → Rig → Additional Constraint → Points**
5. 컨스트레인트 활성화 (Object Properties → Constraints)
6. 모든 프레임 선택 → **Apply on Selected Interval** ON
7. 마지막 프레임에서 root_controller를 앞으로 이동 → 캐릭터가 전진하는 것처럼 보임
8. 컨트롤러 위치 조정으로 보행 속도 변경

## 3. Inbetweening (2025.3+)

### 핵심 개념
- 인터폴레이션의 한 종류로 통합됨 — 실시간 갱신
- 두 키프레임 사이를 AI가 자동 생성
- 다른 인터폴레이션과 혼용 가능 (트랙별로 다르게 설정 가능)

### IK vs FK 키프레임 (매우 중요)
이번 업데이트의 핵심 변화:
- **IK 키프레임 (기본)**: 글로벌 공간에 포즈를 저장 → 캐릭터가 회전·이동하면 포즈가 깨짐
- **FK 키프레임**: 부모 기준 상대 공간 → 캐릭터가 어디로 가도 포즈가 따라옴
- 좌측 패널에서 키프레임 IK/FK 토글 가능 (Apply on Selected Interval로 다중 적용)
- 타임라인에 FK 키프레임은 별도 마킹

### 활용 예 1 — 술 마시는 캐릭터를 걷게 하기
1. 캐시가 술잔을 든 상태로 키프레임 작성 (상체 + 손)
2. 상체/팔/머리 트랙은 키 유지, 인터폴레이션 = **IK→FK 변경**
3. 하체/펠비스 트랙의 키를 모두 삭제 → **Inbetweening** 적용
4. 마지막에 캐릭터를 다른 위치로 이동 → 자동으로 걸어가는 모션 생성
5. 술잔 잡은 자세는 그대로 유지

### 활용 예 2 — Mocap 상체만 사용
1. Mixamo Mocap 임포트 → 리깅
2. 상체 트랙 키 → FK로 변경하여 보존
3. 하체 트랙 키 삭제 → Inbetweening
4. 마지막 프레임에서 캐릭터 이동 → 상체 액션 + 자동 보행

### 추가 키프레임 삽입
- Inbetweening 인터벌 안에 새 키를 추가해 특정 순간 포즈 강제 가능
- 예: 손이 테이블을 통과하지 않게 손 위치 보정

### Inbetweening + AutoPhysics
- Inbetweening으로 생성된 모션은 약간 뻣뻣할 수 있음
- AutoPhysics(특히 Secondary Motion)을 마지막에 적용 → 훨씬 살아남
- **권장 파이프라인**: Inbetweening 1차 → 미세 키프레임 보정 → AutoPhysics 패스 → Snap

### 컨스트레인트 (술잔 들기 예시)
1. Commands → Add Joint → 술잔 위치로 이동
2. 술잔 메시를 조인트 자식으로 설정
3. 100 프레임에서 조인트와 술잔에 키 설정
4. **조인트 → 손 본 Shift 선택 → Commands → Constrain Transform**
5. 부모 조인트 선택
6. 키프레임에서 Constraint Active ON
7. **인터폴레이션 인터벌에서도 별도로 ON 필요** (이 점이 함정)

## 4. Finger Posing

### Auto Posing for Fingers (Pro)
- Fingers 컨트롤러 표시 토글 버튼
- 인덱스 핑거가 다른 손가락에 영향 (가장 중요한 컨트롤러)
- 엄지의 위치가 손 전체 자세를 가장 잘 나타냄 → 엄지 포지션을 먼저 잡기
- Local 매니퓰레이터 모드 강력 추천
- 손가락 끝(tip)의 컨트롤러로 굽힘
- Phalange 컨트롤러로 마디별 미세 조정

### 주먹 → 검지 펴기 예
1. 주먹 만들기 (모든 손가락 굽힘)
2. 검지 외 손가락 Shift 선택 → **Shift+Z로 활성화** (현재 위치 유지)
3. 검지만 풀어서 펴기

### 손가락 잠금 (Lock)
- 포인트 선택 → **R 키** → 빨간 외곽선
- 활성화와 다름: 인터폴레이션에는 영향 없음, **현재 프레임의 포징**에만 영향

### Box Controller (표준판/비표준 손)
- 손가락이 5개 미만이면 자동 포징 안 됨 → Box Controller만 사용
- Translate 금지 (메시 변형) → **Rotate(E)만 사용**
- **Tail Mode + Local Mode** 권장
- 더블클릭으로 손가락 전체 자식 선택

### 손 자세 라이브러리
- 별도 씬에 자주 쓰는 손 자세(주먹, 가리키기, 잡기, 평펴기 등) 미리 만들기
- 다른 씬에서 손 본 더블클릭 → 손 본 Shift 클릭 해제 → Ctrl+C
- 작업 씬에서 같은 본 선택 → 모든 프레임 선택 → **Local 모드** → **Ctrl+Alt+V** (Paste into Interval)
- 한 줄로 손 자세 적용 가능

### 손가락 트랙 분리
- 트랙 추가로 손가락만 별도 트랙 → 인터폴레이션 독립 제어 가능

## 6. 인터벌 편집 모드 (Interval Edit Mode)

가장 강력한 편집 도구 중 하나 — 한 번 변경으로 다중 프레임 동시 적용:

### 사용법
1. 변경하고 싶은 프레임 범위 선택
2. **Interval Edit Mode 버튼 ON**
3. 모드 선택:
   - **Step**: 모든 프레임에 동일한 변화량 적용
   - **Bezier**: 시작/끝 영향 0, 중간 최대 (부드러운 가중)
   - **Linear**: 선형 가중
4. 변경 적용
5. 모드 OFF

### 활용 예
- 캐릭터 전체를 살짝 위로 (지면 띄우기)
- 손/팔의 회전 보정
- 무기 trajectory 일괄 수정
- Mocap 손 위치 일괄 조정

### 주의
- **Fix Interpolation 버튼 OFF** 권장 (ON이면 인터폴레이션이 잠겨 들어감)
- Apply on Selected Interval과 혼동 주의: Apply on Selected Interval은 Object Properties 값(예: Fulcrum 설정)을 다중 적용

## 7. Inbetweening 2025.2 심화

2025.2에서 Inbetweening이 추가 업데이트되어 자동 fulcrum 인식 + 스타일 옵션이 들어옴.

### Style 옵션
- Scene Settings → Inbetweening → **Style** 드롭다운
- **Walk / Run / Jump / 기타** — 동일 키프레임에서도 다른 동작 생성
- 첫 이터레이션이라 일부 스타일은 미완성 상태
- 키프레임 자체 + Timing(프레임 간격)이 결과에 가장 큰 영향

### Timing의 중요성
- 두 키프레임 사이 프레임 수 = 동작 시간
- **느리게 하려면 더 많은 프레임**, 빠르게 하려면 적게
- Style이 Walk인데 프레임이 너무 적으면 → AI가 자동으로 Run으로 처리
- Style이 Run인데 프레임이 너무 많으면 → 캐릭터가 어색하게 느려짐

### 스킵(Skipping) 현상
- 거리 대비 프레임이 부족하면 캐릭터가 끝 포즈로 "스킵"하는 현상
- 해결: 프레임 추가 또는 거리 축소

### Stretching Mode와 결합
- Inbetweening 결과의 속도만 바꾸고 싶을 때 Stretching Mode(Ctrl+T) 사용
- 동작 형태 유지, 시간만 변경

### 자동 Fulcrum (2025.2 핵심)
- Inbetweening 결과 프레임에 대해 **fulcrum이 자동 설정됨**
- 키프레임이 없는 사이 프레임도 fulcrum 인식 → 즉시 Physics Assistant로 보정 가능
- 이전 버전에서는 수동 fulcrum 마킹 필요했음

### 점프 보정 워크플로우
1. Style = Jump, 중간 키프레임에 공중 포즈 추가
2. Inbetweening 생성 → 탄도 궤적이 어색할 수 있음
3. **Center of Mass trajectory 표시**로 속도 변화 확인
4. AutoPhysics 켜기 → Physics Corrector가 탄도를 자동 보정
5. Snap → 폴리싱

## 8. Tangents and Trajectories 2025.2

2025.2에서 트래젝토리 직접 편집 기능이 강화됨.

### Trajectory 표시 제어
- 포인트 선택 + 프레임 선택 → 자동으로 트래젝토리 표시
- 다중 선택 시 계층 최상위 포인트의 트래젝토리만 기본 표시
- **모드 옵션**:
  - All Trajectories
  - Edges (선만)
  - Edges + Trajectories
  - 키프레임에서만 표시

### Trajectory 고정 (Lock)
- 자물쇠 아이콘으로 현재 트래젝토리 화면에 고정
- 다른 객체 선택해도 고정된 트래젝토리는 계속 표시
- 우클릭 메뉴 또는 **Shift + 우클릭**으로 고정 셋에 추가/제거
- **인터벌 고정**: 현재 선택 인터벌만 트래젝토리 표시

### Trajectory Edit Mode
- 트래젝토리 편집 모드 토글 → 색상 변경
- 키프레임 위치에 컨트롤러 표시 → 직접 이동
- 한 객체 이동이 다른 객체에 영향 줄 수 있음 주의

### Scale 도구
- 트래젝토리 전체 포인트 선택 → Scale 도구 → 동작 범위 확대/축소
- 피벗 위치 변경 가능

### Tangent 편집 (2025.2 신기능)
- Trajectory Edit Mode + 키프레임 → **탄젠트 핸들** 표시
- Bezier 곡선 직접 조정
- 핸들은 기본적으로 짝으로 동작 (대칭) → 토글로 독립 가능
- 탄젠트 변경된 키프레임은 타임라인에 마커 표시

### IK vs FK 인터벌
- **FK 인터벌에서는 탄젠트 편집 불가** — 핸들 1개만 표시 (이전 IK 인터벌의 종료 핸들)
- IK로 바꿔야 양쪽 탄젠트 사용 가능

### Direction Point 탄젠트
- 머리/팔 등의 Direction Point는 부모 기준 회전이 핵심
- **Mode 전환 버튼** → "Directional"로 → 부모 상대 트래젝토리 표시
- 이 모드에서 탄젠트 편집 → 부모 상대 회전 보간 조정

### AutoPosing 포인트와도 호환
- 동일한 탄젠트 편집 방식 사용 가능

## 9. Graph Editor

> **공식 매뉴얼 확인 (2026-04-21)**: 캐스캐디어에 Graph Editor가 존재함. Window 메뉴에서 열기 가능. 단, 쿼터니언 기반이라 일반 DCC(블렌더/마야)와 달리 제한이 많음 — 키 포인트 타이밍(좌우) 변경 불가, 채널 독립 추가/삭제 불가. 대부분의 경우 Trajectory Tangent 편집이 더 권장됨.

편집 가능한 추천 값:
- **Main Point**: Vector Length, Swing, Spherical Vector Normalized (XYZ)
- **Directional Point**: IK Direction (XYZ)
- **Additional Point**: Twist
- **LimbDir**: Position (XYZ)

## 10. Tween Machine

특정 본을 인접 키프레임 위치로 이동:
- 발이 한 위치에 고정되어야 하는 구간에서 매우 유용
- 이전 키와 같은 위치 → Tween Machine 슬라이더를 -100으로
- 다음 키와 같은 위치 → +100으로
- 일일이 복붙할 필요 없음
