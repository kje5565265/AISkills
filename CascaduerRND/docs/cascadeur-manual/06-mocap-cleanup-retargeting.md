---
title: Cascadeur Mocap 정리 & 리타기팅 — Unbaking, Retargeting, 프로 워크플로우
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, mocap, unbaking, retargeting, rokoko, mixamo, cleanup]
ue5_relevance: high
---

# 06. Mocap 정리 & 리타기팅 — 외주/Mixamo/Rokoko 데이터 → 게임 레디

외주받은 모션캡처나 Mixamo/Rokoko 데이터를 Cascadeur에서 정리하고 다른 캐릭터로 리타기팅하는 전 과정. AAA 스튜디오(Vegillito Can)의 실전 워크플로우 포함.

## 1. Animation Unbaking — Mocap 키프레임 분리

### 왜 필요한가
- Mocap은 매 프레임이 키프레임인 **베이크된 상태** → 편집 어려움
- Unbaking으로 의미 있는 키프레임만 남기고 사이를 인터폴레이션으로 전환

### 사전 조건
1. 캐릭터에 리그 컨트롤러가 있어야 함 (없으면 Quick Rigging Tool로 생성)
2. 이전 버전에서 만든 리그라면 Rig Mode 들어갔다 나오기로 업데이트
3. **AutoPhysics ON**: Unbaking이 fulcrum 인식에 의존
4. **Fulcrum 검증**: 발이 닿는 모든 순간에 초록 표시 확인. 어긋나면 Object Properties → Fulcrum Point에서 Collision Radius / Max Speed 조정

### 절차
1. 모든 프레임 선택
2. **Animation Unbaking 버튼** 클릭
3. 자동으로 키프레임 + 최적 인터폴레이션 설정
4. 결과: 펠비스 떨림 같은 미세 노이즈도 제거됨 (보너스 효과)

### Unbaking 파라미터 (공식 매뉴얼 기준 수정)
- **Interpolation Difference** (기본 20): 원본 애니메이션에 대한 충실도. 낮을수록 원본에 가까움
- **Fingers Relative Difference** (기본 1): 손가락 위치 편차 최대값 (손가락 길이 대비)
- **AutoPosing Precision** (기본 1): 포즈 차이 허용 최대값
- **Adjust Fingers Lock State**: 손가락 Unbaking 토글

### 사전 조건 (공식 매뉴얼 추가)
- 수동 리깅 캐릭터의 경우 **Fulcrum Group**을 지면 접촉 Rigid Body마다 추가해야 함 (Rig Mode → Main Actions 탭)

### 3단계 분리 사용 (공식 매뉴얼 기준 수정)
Animation Unbaking은 3단계 툴바 버튼으로 개별 사용 가능:
1. **Prepare Keys by Fulcrums**: fulcrum 전환 지점에 키프레임 설정. 점프 궤적 정점에 자동 키 추가
2. **Adjust Keys and Interpolations**: 추가 키프레임 + 인터폴레이션 인터벌 + 키네마틱 타입 설정
3. **Adjust AutoPosing Lock State**: AutoPosing 포맷으로 변환하면서 잠긴(Active) 컨트롤러를 최소화

### 트랙별 Unbaking (2024.2+, 공식 매뉴얼 추가)
- 개별 Animation Track에 대해 선택적으로 Unbaking 적용 가능
- 부위별로 다른 Unbaking 강도 설정 가능

### Fulcrum Motion Cleaning Tool
- 옵션 도구. 발 슬라이딩과 노이즈 추가 정리
- Unbaking 전에 적용 가능

## 2. Animation Retargeting

### 사전 조건
- **Pro 라이선스 전용**
- 양쪽 캐릭터 모두 AutoPosing 리그 컨트롤러 보유 (Quick Rigging으로 생성)

### 기본 절차
1. 소스 씬에서 리타기팅할 인터벌 선택 (트랙명 클릭으로 전체 선택 빠름)
2. **Edit → Retargeting → Copy**
3. 타겟 씬으로 전환
4. 타겟 씬의 프레임 수를 소스보다 같거나 많게 늘림
5. 같은 수의 프레임 선택
6. **Edit → Retargeting → Paste**

### 핵심 포인트
- 양쪽 캐릭터의 비율(키, 팔 길이 등)이 달라도 됨
- Cascadeur가 자동으로 본 비율을 보정
- 부분 리타기팅도 가능 (인터벌 지정해서 일부만 복사)
- 인터벌 길이가 정확히 같을 필요는 없음 — Paste 측이 충분하면 됨

### Mocap 시스템별 소스 스켈레톤
샘플 씬에 미리 준비된 스켈레톤:
- **Mixamo**
- **Move.ai**
- **Rokoko Newton**
- **Xsens**

이런 시스템에서 받은 Mocap이라면 해당 샘플 씬을 소스로 사용하면 됨.

## 3. Rokoko Mocap 정리 워크플로우 (Rokoko 비디오 종합)

### 임포트
1. FBX 드래그앤드롭 → Rig Mode 진입
2. Rokoko Newton 캐릭터는 자동 인식됨 → Add Rig Elements + Generate Rig
3. Collision Capsule, Fulcrum Group 등 자동 생성

### 같은 사람이 녹화한 여러 Mocap 처리 팁
1. 첫 파일을 임포트 + 리깅
2. **모든 프레임 선택 → Alt+F로 키 삭제** → T-pose만 남김
3. 이 T-pose 씬을 **템플릿으로 저장**
4. 이후 다른 Mocap 임포트 시 템플릿을 열고 **Animation Preset**으로 임포트 → 리깅 생략

### Fulcrum 검증
- Show Fulcrum Points 활성화
- 접지 순간에 초록 외곽선 확인
- 부정확하면 Object Properties → Fulcrum Point 조정

### 리타기팅 후 무기 처리
1. 리타기팅 후 무기가 손을 따라가지 않을 수 있음
2. 무기 포인트 모두 선택 → Object Properties → **Point IK/FK Settings → FK**
3. 인터폴레이션도 **FK 강제**

### 점프 구간 편집 (예시)
1. 점프 인터벌 선택 → Animation Unbaking
2. AutoPhysics ON + **Work on Interval ON** (인터벌 양 끝은 변경 안 됨)
3. 큐브 추가 + Box Collision → 캐릭터가 점프할 표면
4. 인터벌 선택 후 캐릭터 Center of Mass를 박스 위로 이동 (Interval Edit Mode + Step)
5. **Fix Interpolation OFF** 상태 유지
6. Physics Corrector → 탄도 보정
7. 점프 높이 조정: 인터벌 길이 변경 (`+`/`-` 키)
8. Smooth Trajectory 추가
9. **Fix Interpolation ON** → Snap to AutoPhysics → 모든 프레임 베이크
10. 다시 Animation Unbaking으로 키프레임 추출 → 추가 폴리싱

### 발 슬라이딩 / 표면 관통 정리
- **Fulcrum Motion Cleaning Tool** 사용
- Fulcrum이 정확할수록 효과 좋음

### 무기 무게 영향
- 무기 Rigid Body Mass 변경 → 캐릭터 무게중심에 즉시 반영
- 100kg 같은 극단 값으로 시각 확인 후 적당한 값(5~15kg)으로 조정

### Priority Frames로 핵심 포즈 보존
- 절대 보존하고 싶은 포즈 → Priority Frame 마킹
- 다른 필터들이 그 프레임을 해치지 않음

### 슬래시 모션 조정
1. Interval Edit Mode + Bezier로 호 궤적 수정
2. **Moving Pivot Mode** 활성화 → 손의 로컬 위치/회전 조정
3. 같은 평면 안에서 슬래시가 일어나도록 정렬

### Ragdoll로 마무리
- 마지막 인터벌에 Ragdoll 추가 → 자연스러운 이완
- Slider로 강도 조절, 인터벌별 다른 값 가능

## 4. Vegillito Can Studio 워크플로우 (AAA 실전)

### Part 01 — 핵심 패턴

#### 큰 문제부터 작은 문제로
- "가장 큰 이슈부터 — 캐릭터가 땅에 떠 있다 → 전체 인터벌에서 내림"
- Interval Edit Mode로 일괄 작업

#### Animation Unbaking 즉시 적용
- 임포트 즉시 Unbaking → 키프레임 분리 후 작업

#### 팔 비틀림 문제
- 원본 데이터 확인 (왜 저런지 이해)
- 깨진 부분만 식별 → 해당 프레임 선택 → Interval Edit Mode → 포인트를 **Shift+Z로 Inactive 전환** (AutoPosing이 자연스러운 위치 추론). 원본 영상에서 Shift+C로 설명했으나, 공식 단축키에서 Shift+C는 뷰 모드 전환임. 실제 동작은 Shift+Z(Inactive 전환)로 AutoPosing 재계산을 트리거하는 것
- 팔꿈치/어깨/손가락을 모두 고려해 자동 보정

#### 손가락 노이즈
- 심한 굽힘은 보통 글러브 노이즈
- 같은 패턴: 프레임 선택 → Shift+Z (Inactive 전환)
- 단, 손가락 동작은 미묘하므로 레퍼런스 영상과 대조

### Part 02 — 게임 레디 데이터 만들기

#### 세그먼트 추출
- 사용할 시작 프레임 식별
- 별도 캐릭터(이미 리깅된 T-pose 캐릭터) 가져오기
- 세그먼트 인터벌 선택 → **Edit → Retargeting → Copy** → 타겟 씬에 Paste
- FPS 차이가 있으면 프레임 수 조정 (30fps → 60fps이면 2배)

#### 그라운드 정렬
- Center of Mass 선택 → Interval Edit Mode → 발이 닿는 위치까지 내리기

#### 이슈 패턴별 대응
- **발 부유**: Interval Edit Mode + Step으로 일괄 내림
- **토 클립**: Shift+Z로 Inactive 전환 (AutoPosing 재계산)
- **헤드 클립**: 머리 본만 선택 + Interval Edit Mode + 위로 이동, 우클릭으로 회전 피벗 변경

#### 발 슬라이딩 검사
- **Shadow + Previous Frame Key 표시** 활성화 → 프레임 간 차이 시각화
- 발 회전 시 어느 점이 피벗인지 확인:
  - 발 뒤꿈치 회전 → Heel을 고정
  - 발 끝 회전 → Toe 고정
  - 무게중심 위치(weight point)를 피벗으로 두는 게 가장 자연스러움

#### 무기 클리핑 (검이 몸을 통과하는 경우)
1. 클리핑 시작 프레임 식별
2. 직전 프레임에 임시 키 추가
3. 손 본을 무기에 **Relative + Local Mode**로 위치 기록
4. **Relative + Local로 마지막 프레임에 Paste into Interval (Ctrl+Alt+V)**
5. 보간이 자연스러운 호로 들어감

#### 다중 프레임 클리핑
1. 클리핑이 일어나는 모든 프레임 식별
2. Interval Edit Mode + Linear 선택
3. 한 번의 이동으로 전체 프레임 보정

#### 트래젝토리 검사
- 발/무릎/어깨/손에 **Trajectory 표시 ON**
- 부자연스러운 곡선(중간에 꺾임 등)을 시각적으로 식별
- 모멘텀 변화 지점에서의 약간의 흔들림은 자연스러움 → 무시

#### 트랙 분리 작업
- 무기 트랙 별도 → 인터폴레이션 독립 제어
- 손가락 트랙 별도 → 손 본체와 다른 인터폴레이션

## 5. 실전 팁 모음

### 빠른 단축키
- **Shift+Z**: 선택 포인트를 Inactive로 전환하여 AutoPosing이 자연스러운 위치로 재계산. 원본 영상에서는 Shift+C로 설명되었으나, 공식 단축키에서 Shift+C는 뷰 모드 전환(Joint ↔ Mesh)임
- **Alt+F**: 선택 프레임 일괄 키 / 선택 프레임 키 삭제 (모드별)
- **Ctrl+Alt+V**: Paste into Interval (선택된 모든 프레임에 일괄 붙여넣기)
- **R**: 본 위치 잠금 (현재 프레임만)
- **Shift+Z**: 활성/비활성 토글

### 작업 순서 권장
1. 임포트 → Unbaking → Fulcrum 검증
2. 큰 이슈(부유, 슬라이딩) Interval Edit Mode로 일괄 처리
3. 디테일 이슈(클리핑, 비틀림) 한 프레임씩 또는 짧은 인터벌
4. 트래젝토리 검사 → 부자연스러운 호 보정
5. AutoPhysics 패스 (선택, 필요 시)
6. 마지막 사이클 추출 (사용할 부분만)
7. FBX Export

### Mocap의 흔한 함정
- **글러브 노이즈**: 손가락이 무작위 굽힘 → Shift+C로 정리
- **발 슬라이딩**: Fulcrum 인식 부족 → Max Speed 증가
- **점프 인식**: In-place 모션이 점프로 잘못 판정 → Fulcrum 강제(Enforce)
- **루트 본 미동작**: Mocap이 In-place 형태일 때 정상. Root Controller 추가 필요(매뉴얼 05 §2)

---

## 6. Mocap Cleanup Course 시리즈 핵심 정리

Cascadeur 공식 Mocap Cleanup Course (4편) 핵심 보강.

### 6.1 표준 파이프라인 (Course 핵심)
1. 캐릭터 씬 준비 (T-pose + 리깅 완료)
2. Mocap 애니메이션 임포트
3. **리타기팅** (필요 시) — 정리 전에 먼저 진행
4. 사용할 부분만 잘라내기 (Splitting)
5. 림 트위스트/방향 컨트롤러 정리
6. 누락 트랙 추가
7. **핵심 4 도구 적용**:
   - Fulcrum Motion Cleaning
   - Scene Linking (Pro)
   - Interval Edit Mode
   - Animation Unbaking

### 6.2 Keys, Tracks & Interpolation 기초

#### 인터폴레이션 유형 비교
- **Step**: 이전 키 위치 유지 (정지 효과)
- **Linear**: 직선 이동
- **Bezier**: 부드러운 곡선 + 가속/감속
- **Bezier Clamped**: 더 부드러운 변형 (인접 키 영향 약화)
- **Bezier Viscous**: 원본 베지어와 유사
- **Fixed**: 매 프레임 위치 저장 (베이크와 동일)

#### Bezier의 인접 키 영향
- 두 키만 있을 때: 단순 곡선
- 세 키 있을 때: 중간 키가 곡선에 영향
- **다섯 키 이상**: 양쪽 두 키가 차폐 효과 → 중간 키만 인터폴레이션에 영향

이 원리 때문에 Mocap 정리에서 키 삭제 시 양쪽에 "차폐용" 키를 남겨두면 의도한 구간만 영향 받음.

#### 트랙 사용
- 한 트랙에 여러 객체 가능 (Alt + 더블클릭으로 트랙의 모든 객체 선택)
- 트랙 분리 → 객체별 독립 편집
- **계층 트랙(폴더)**: 트랙을 다른 트랙 안으로 드래그
- 폴더 접으면 자식 트랙의 차이가 핑크로 표시

### 6.3 Best Tools for Mocap Cleanup (가장 중요한 4도구)

#### 1) Fulcrum Motion Cleaning
- **Show Fulcrum Points**로 색상 확인:
  - 진초록: 충분한 fulcrum
  - 주황: fulcrum 없음 (점프로 처리)
- 발 슬라이딩 자동 정리 + 발이 지면 아래일 때 자동 보정
- **자연스러운 발 회전(피벗)은 보존됨** — 측면 시프트만 정리
- 큰 시프트의 일부가 마이크로 스텝으로 인식되면 Fulcrum 설정 조정 필요
- **부분 적용 권장**: 큰 씬에서는 작은 인터벌별로 단계 적용 후 결과 확인

#### 2) Scene Linking (Pro 전용)
- 다른 씬의 객체를 현재 씬에서 시각적으로 표시
- 작업 비교, 누락 검증, 환경 객체 참조에 유용
- 색상 + offset 조정 가능 (현재 씬 좌표계 유지)
- 자세한 사용은 §6.5 참조

#### 3) Interval Edit Mode (3 모드)
- **Step**: 모든 프레임 동일 변화량 (전체 일괄 이동)
- **Linear**: 현재 프레임에 최대 효과, 양 끝으로 갈수록 0
- **Bezier**: Linear와 같으나 곡선 가중 (양 끝 보존)

#### 회전 모드
- **Fixed Pivot**: 현재 프레임을 피벗으로 전체 트래젝토리 회전 (→ 동작 방향 변경)
- **Moving Pivot**: 매 프레임 별 객체가 피벗 → 트래젝토리 형태 보존하면서 회전 (→ 머리/손 자체 회전 보정)

#### 잘못된 글로벌 회전 함정
- Fixed Pivot에서 머리만 글로벌 회전하면 인접 프레임 위치가 어긋나 동작이 깨짐
- **머리 회전은 반드시 Moving Pivot 모드** 사용

#### 4) Animation Unbaking — 3단계 분리 사용
1. **Fulcrum 키프레임만 설정 모드**: fulcrum 변경 지점에만 키, 사이는 Fixed Interpolation
2. **추가 키프레임 + 인터폴레이션 선택 모드**: 더 많은 키 + 적절한 인터폴레이션
3. **AutoPosing 활성/비활성 조정 모드**: 포즈 단순화

각 단계를 별도 도구로 사용 가능 — 디버깅·세밀 작업 시 유용.

### 6.4 Splitting Longer Mocap (긴 Mocap 잘라 쓰기)

#### 두 가지 방법

**방법 1 — Copy/Paste (여러 조각 추출 시 권장)**:
1. Tab 1: 빈 캐릭터 씬 (T-pose + 리깅)
2. Tab 2: Mocap 씬
3. Mocap 씬에서 사용할 인터벌 식별
4. **Joint View Mode** → 모든 조인트 선택
5. **트랙명 클릭**으로 인터벌 전체 프레임 선택
6. **Edit → Copy**
7. Tab 1에서 같은 수의 프레임 확보 → 모든 조인트 선택 → **Edit → Paste**
8. Save As

**방법 2 — Trim (단일 조각만 필요할 때)**:
1. Mocap 씬에서 불필요한 인터벌 드래그 선택
2. **F 키로 프레임 삭제**
3. 남은 인터벌을 중간 클릭 + 드래그로 타임라인 시작 위치로 이동
4. Save As

#### 루프 구간 만들기 팁
- 첫 프레임과 마지막 프레임 포즈가 가능한 비슷해야 함
- 시작 후보 키 선택 → **A/D 키**로 마지막 후보와 비교
- **Set Label** 컬러 마킹으로 후보 표시
- 시작/끝 포즈 차이가 가장 작은 곳 선정

### 6.5 Better Scene Linking (2024.2)

#### 다중 씬 링크
- **Shift + 클릭**으로 여러 씬을 한 번에 링크 가능
- 각 링크된 씬을 우클릭 → 색상/위치/회전 offset/Frame Shift 설정
- 객체 정렬: 마우스 휠로 점진 조정 또는 XYZ 직접 입력

#### 씬 간 이동
- 링크된 씬 더블클릭 → **씬 간 매끄러운 전환** (그리드가 회전하며 원래 좌표계 유지)
- 각 씬을 독립적으로 작업하면서 전체 환경 미리보기

#### Frame Shift
- 링크된 씬의 시작 프레임을 음수로 설정 → 그 시점부터 재생
- 다중 캐릭터가 시간차를 두고 동작하는 시퀀스 작업에 유용

#### 활용 예
- 여러 캐릭터의 합주/전투 시퀀스
- 환경 객체를 별도 씬에서 관리하면서 작업 씬에 참조
- 작업 결과를 원본과 비교 (Course Mocap 비디오에서 노란 색으로 원본 링크)

#### RAM 한계
- 기본 6GB → Settings → Application → **Max RAM Usage** (MB 단위, 최대 256000)
- 링크 가능한 씬 수는 RAM에 비례

### 6.6 Limb Direction Controllers & Twists 정리

이 영상은 매우 자주 발생하는 Mocap 결함을 다룸.

#### Direction Controllers
- **Point Controller Mode**에서 보이는 팔꿈치/무릎 fold의 컨트롤러
- 림이 거의 펴졌을 때 자동 추론이 실패 → 반대편으로 점프하거나 진동
- 별도 본 없음 — 리그가 자동 계산

#### Twists
- 팔/다리에 위치한 보조 컨트롤러 (Box Mode에서만 보임)
- 팔뚝 비틀기 같은 메시 디포메이션을 자연스럽게
- 캐릭터에 따라 0~여러 개
- UE5 마네킹은 보통 4개

#### 새 Twist 추가 방법
1. Rig Mode → 트위스트 조인트 선택
2. **Box Controller만** 체크 → 큰 사이즈로 Add
3. Box + 팜(palm) 조인트 다중 선택
4. **Main Actions → 회전 축 지정** (예: X)
5. **회전 강도** (Rotation Strength) 입력 (예: 0.5)
6. Mirror로 반대편 자동 생성 (먼저 기존 반대편 삭제 후)
7. Animation Mode → Object Properties → Twist 탭에서 Strength 미세조정 (0이면 비활성)
8. **Use Color** 옵션으로 박스 색상 변경 (트위스트 식별 편의)

#### Twist/Direction 정리 워크플로우
1. **별도 트랙 생성**: 트위스트/방향 컨트롤러를 일반 트랙과 분리 → 독립 편집
2. **Direction Controller 정리**:
   - 좋은 방향이 있는 키 찾기 → 그 키와 다음 좋은 키 사이의 잘못된 키 모두 삭제
   - Bezier Clamped로 인터폴레이션 → 점프/진동 제거
3. **Twist 정리**:
   - **반드시 Local Manipulator Mode**에서 회전 (Global이면 트위스트 조인트 자체가 시프트되어 메시 파괴)
   - 좋은 키에서 트위스트 위치를 **Local 모드로 복사** → 망가진 키에 붙여넣기
   - 또는 잘못된 키 삭제 + Bezier Clamped 보간

#### Trajectory 시각화
- Direction Controller 선택 → 인터벌 선택 → trajectory 표시
- 큰 점프/꺾임이 보이면 그 구간 키 삭제

### 6.7 Mesh 작업 안 보이게
- Trajectory 정리 작업 중 Rigid Body가 시야 방해 → **View Mode 우클릭 → 선택 가능 객체에서 Rigid Body 제외**
- 정리 끝나면 다시 활성화

### 6.8 작업 씬 명명 규칙 (Course 권장)
- 같은 애니메이션을 다른 리그 버전으로 작업할 때 파일명에 버전 표기
- 예: `Walk_v01.casc`, `Walk_v02_with_twists.casc`
- 작업 단계가 늘면 파일명만으로 식별 가능

### 6.9 리그 변경 후 애니메이션 이전
- 새 리그 씬 + 기존 애니메이션 씬을 모두 열기
- **Joint View Mode**로 모든 조인트 선택 → Copy
- 새 리그 씬에 Paste
- 또는 애니메이션을 FBX export 후 새 씬에 import
- 또는 Rig Mode에서 **리그 자체를 export/import**
