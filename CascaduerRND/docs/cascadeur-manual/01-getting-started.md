---
title: Cascadeur 시작하기 — UI, 네비게이션, AutoPosing 기초
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, basics, ui, autoposing, interpolation]
ue5_relevance: low
---

# 01. 시작하기 — UI, 네비게이션, AutoPosing 기초

Cascadeur를 처음 접하는 사람을 위한 기본 조작/뷰포트/AutoPosing 워크플로우. Blender 사용자를 위한 마이그레이션 가이드 포함.

## 1. 핵심 개념

- **Cascadeur는 애니메이션 전용 도구**: 모델링·웨이트 페인팅은 Blender/Maya 등에서 끝내고 옴. ZBrush가 스컬프트 전용이듯, Cascadeur는 애니메이션 전용.
- **One-size-fits-all 리그**: 임포트 즉시 IK 기반 표준 컨트롤러가 자동 생성됨. 사용자가 커스텀 리그 컨트롤러를 만들 수는 없으나, 휴머노이드 스켈레톤이라면 거의 모든 캐릭터가 즉시 애니메이션 가능.
- **AutoPosing AI**: 일부 조인트만 움직이면 나머지는 AI가 자연스러운 포즈를 추론. 사내 모션캡처 DB로 학습됨.

## 2. 뷰포트 네비게이션

| 조작 | 키 |
|------|---|
| 카메라 회전 | Alt + 좌클릭 |
| 카메라 이동 | Alt + 휠클릭 |
| 줌 | Alt + 우클릭 |
| 뷰 모드 전환 | 화면 상단 모드 버튼 (View / AutoPosing / Joint / Box / Mesh / Rig) |

뷰 모드별로 표시되는 요소가 다름:
- **View 모드**: 메시만 표시 (재생 확인용)
- **AutoPosing 모드**: 파란 컨트롤러 점 표시 (작업 메인 모드)
- **Joint 모드**: 본 스켈레톤 표시
- **Box / Point 모드**: 박스 컨트롤러 / 포인트 컨트롤러
- **Rig 모드**: 리깅 작업 모드

## 3. AutoPosing 핵심 동작

### Active vs Inactive 포인트
- **Active(파란색)**: 사용자가 명시적으로 위치를 지정한 포인트. AutoPosing이 건드리지 않음.
- **Inactive(초록색)**: AI가 자동으로 추론하는 포인트. (공식 매뉴얼 기준 — 버전에 따라 회색으로 보일 수도 있음)
- 포인트를 움직이면 자동으로 Active 됨.
- **Shift+Z**: Active 토글 (선택 해제)
- **R**: 포즈 잠금 (Lock) — 빨간 외곽선 표시. 다른 포즈 변경 시에도 위치 유지

### 선택 단축키
- 더블클릭: 자식 노드 모두 선택 (예: 손 더블클릭 → 손가락 전체 선택)
- Shift+클릭: 추가 선택
- 박스 드래그: 영역 선택

### 매니퓰레이터
- **W**: Translate / **E**: Rotate
- Global vs Local 모드 전환 가능 (림 회전 시 Local 강력 추천)
- **Alt + 우클릭**: 임의 포인트를 피벗으로 설정 (회전 중심 변경)

## 4. 키프레임 & 인터폴레이션

- **F**: 현재 프레임에 키 생성/삭제 토글 (구간 선택해도 현재 프레임만 적용)
- **Alt + F**: 선택 구간 전 프레임 키 일괄 토글 — 키 일괄 생성뿐 아니라 일괄 삭제에도 사용 (2026-06-12 실측)
- 타임라인 위 인터폴레이션 박스에서 종류 선택:
  - **Bezier Clamped** (가장 일반적)
  - **Linear**
  - **Step (Fixed)**
  - **Inbetweening** (2025.3+ AI 보간)
- 중간 클릭(Middle drag): 키 이동
- Shift + 중간 클릭: 키 복사

### IK vs FK
- 인터폴레이션 바 우측에 **IK/FK 토글**이 별도로 존재 (키 자체용 + 인터벌용 두 개)
- 팔 스윙처럼 호 궤적이 필요한 경우 → **FK**
- 손이 무엇을 잡고 있어야 하는 경우 → **IK**
- 검 스윙(Sword Slash) 같은 동작은 FK 인터폴레이션이 자연스러움

### Mirror 도구
- 더블클릭으로 펠비스 → 전체 선택
- Mirror 도구에서 평면(YZ 등) 선택 → "Mirror on current frame"
- `Mirror Pelvis Position` 옵션:
  - **OFF**: 그 자리에서 포즈만 거울 (워크 사이클 두 번째 스텝 만들 때)
  - **ON**: 글로벌 공간 기준 거울

## 5. 타임라인 트랙 관리

- 트랙 펼치기 버튼으로 캐릭터 부위별 트랙 표시 (Pelvis, Right Arm, Left Arm, ...)
- 트랙별로 인터폴레이션을 다르게 설정 가능
- **Add Track / Remove Track**: 트랙 추가·제거 (예: 무기 별도 트랙)
- 트랙별 키프레임 수동 비활성화 가능

## 6. Inbetweening (2025.3 신기능)

- 인터폴레이션 종류 중 하나로 통합됨 (실시간 갱신)
- 다른 인터폴레이션 방식과 혼용 가능
- 두 키프레임 사이에 AI가 자연스러운 동작을 자동 생성
- 키프레임의 IK/FK 속성도 매우 중요:
  - **Default IK 키프레임**: 글로벌 공간 기준 → 캐릭터가 회전·이동할 때 포즈가 깨질 수 있음
  - **FK 키프레임**: 부모 기준 상대 공간 → 캐릭터가 움직여도 포즈가 따라옴 (예: 술 마시는 모션을 유지하면서 걷기)
- **사용 팁**: 상체는 FK 키프레임으로 보존, 하체는 Inbetweening으로 자동 생성 → 워크/런 자동 생성에 강력

## 7. Blender → Cascadeur 마이그레이션 핵심

| Blender 기능 | Cascadeur 대응 |
|-------------|---------------|
| 커스텀 리그 (Rigify 등) | 임포트 즉시 자동 생성됨 |
| Shape Keys / Modifiers | 사용 불가 — Blender에서 끝내고 옴 |
| FK/IK 토글 | 인터폴레이션 단위로 토글 |
| 본 부모-자식 관계 | 컨스트레인트(Commands → Constraint)로 대체 |
| 베지어 그래프 에디터 | 인터폴레이션 박스 + 트랙 분리 |

### Tween Machine
- 특정 본을 이전/다음 키프레임의 위치로 보간
- 발이 움직이면 안 되는 구간(앵커)에서 매우 유용 — 일일이 복붙하지 않고 슬라이더로 이동

### Parent Constraint 설정
- Point 모드에서 자식 포인트 더블클릭 → 부모 포인트 Shift 클릭
- Commands → Constraints → Points
- 우측 패널 Constraints 탭에서 활성화
- **중요**: 키프레임마다 + 인터폴레이션 인터벌마다 따로 활성화 필요

## 8. Control Picker

- Window → Control Picker
- 자주 쓰는 컨트롤러 선택을 버튼으로 등록
- 복잡한 리그에서 특정 그룹(예: 양손 + 무기)을 한 번에 선택할 때 효율적
- 버튼 색상/이름/크기 커스터마이즈 가능
- 북마크 기능으로 카테고리 분류

## 9. 워크플로우 요약 (가장 단순한 예시)

1. 캐릭터 임포트 → Quick Rigging Tool로 리그 생성 (별도 매뉴얼 02 참조)
2. Frame 0에서 첫 포즈 (AutoPosing 사용)
3. 다음 키프레임으로 이동 → 새 키 생성 → 다음 포즈
4. 모든 키프레임 선택 → Bezier Clamped 인터폴레이션 적용
5. AutoPhysics 켜기 → 슬라이더 조정 (별도 매뉴얼 03 참조)
6. Snap to AutoPhysics → 베이크
7. 필요 시 Animation Unbaking으로 키프레임 다시 분리해서 폴리싱
8. FBX Export

## 10. 일반 팁

- **Center of Mass 점**: 캐릭터 전체 이동·회전에 사용. 단, 발도 같이 움직임. 발 고정하려면 펠비스 위에서 더블클릭 후 펠비스 Shift 클릭.
- **Reference Video 임포트**: 메뉴 → 메시 모드에서 비디오를 씬에 배치 가능. 모션 참고용.
- **타임라인 프레임 수 조정**: 두 키 사이에서 `+`/`-` 키로 프레임 수 늘리기/줄이기. 동작 속도 미세조정.
- **키프레임 일괄 편집**: 키 선택 후 **Interval Edit Mode 활성화** → 변경 사항이 선택된 모든 프레임에 동시 적용. (가장 강력한 기능 중 하나)
- **Apply on Selected Interval**: Object Properties의 값(예: Fulcrum 설정)을 다중 프레임에 일괄 적용할 때 사용.

---

## 11. Timeline 심화 (Timeline Explained 영상)

### 단축키 모음
| 동작 | 키 |
|------|---|
| 프레임 이동 | A / D |
| 키프레임 이동 | Shift + A / D |
| 토글 (Invert Frame Indicator) | 위 두 동작 반전 |
| 첫 프레임 이동 | Z |
| 재생/정지 | X 또는 Space |
| 프레임 추가/삭제 (현재 인터벌) | + / - |
| 키 생성/삭제 (현재 프레임 한정 토글 — 구간 선택 무시) | F |
| 선택 구간 키 일괄 토글 (생성/삭제 모두, 2026-06-12 실측) | Alt + F |
| 키 이동 | 중간 클릭 드래그 |
| 키 복사 | Shift + 중간 클릭 |
| 키프레임 그룹 이동 | Ctrl + Shift + A/D |
| 영역 선택 종료 | F6 |
| 인터벌 확장 | Ctrl + ←/→ |
| 트랙 모든 프레임 선택 | 트랙명 클릭 |
| 한 프레임의 모든 트랙 선택 | 프레임 우클릭 |

### 인터폴레이션 단축키
- **Bezier**: B (선택 인터벌)
- **Alt + B**: 전체 인터벌
- 원리: `Alt + 단축키` = 전체 적용

### Time Factor
- 타임라인 Cog 아이콘 → Time Factor 설정
- **재생 속도만 느리게** (키프레임 위치/타이밍은 변경 없음)
- 복잡한 동작 디테일 검수에 유용

### 키프레임 색상
- **다크 블루**: 일반 키프레임
- **핑크**: 트랙별로 키/인터폴레이션이 다른 경우
- **빨간 라인 (위)**: Priority Frame (물리 보존 강제)
- **얇은 컬러 라인**: Fulcrum 상태 표시 (초록/노랑/주황)
- **흰색 모서리 마킹**: Fixed Trajectory 인터벌 (`/` 키로 토글)
- **핑크 점선**: 회전 포함 사이클
- **주황 점선**: 오프셋 사이클
- **검은 점**: Lock 마커 (`Alt + R` 토글). 락된 포인트 사이의 거리가 인터폴레이션에서 글루백되는 것 방지

### Set Key on Change
- 활성화하면 어떤 변경이든 발생하는 즉시 자동 키 생성
- 다른 색으로 표시 (트랙별 차이 시)

### Stretching Mode (Ctrl+T)
- 선택 프레임을 늘리거나 줄여 전체 타이밍 조정
- 자동으로 Fix Interpolation 적용됨 (안 그러면 깨짐)

## 12. Viewport 심화 (Viewport Explained / Customise)

### Viewport 분할
- **Shift + Space**: 2분할
- **Shift + Alt + Space**: 4분할
- 한 화면은 Front, 한 화면은 Side로 두면 워크 사이클 작업에 유리

### View Cube
- 우상단 큐브 → 클릭 시 해당 축 방향 직각투영 (orthographic)
- Ctrl + Alt 조합으로 인접 평면 전환

### 카메라 제어
- **Alt + 좌클릭**: 회전
- **Alt + 우클릭**: 줌
- **Alt + 휠 클릭**: 이동
- **우상단 자물쇠**: 모든 카메라 조작 잠금
- **T 키**: 선택 객체로 카메라 센터링

### Hot Keys (View 메뉴)
- **S**: View Mode ↔ 현재 모드 토글
- **C**: 현재 모드 ↔ Joint Mode
- **Shift + S**: Point Controller ↔ Box Mode
- **Shift + C**: Joint ↔ Mesh Mode
- **V**: 선택 객체 숨기기
- **Shift + V**: 선택 외 모두 숨기기
- **Alt + V**: 모든 숨김 해제
- **Y**: 선택 객체 trajectory 표시 고정

### Viewport 색상 커스터마이즈
- Settings → Settings Window → Visualizers
- 검색바로 빠른 찾기 (예: "sky")
- 다크/라이트 테마별로 별도 색상
- Grid Cell Size 기본 10cm, Grid 색상/범위 조정 가능
- 설정 export/import 지원 → 작업환경 백업

## 13. 객체 숨기기 (Hiding Objects)

### 트랙 단위 숨기기
- 트랙 메뉴 → 눈 아이콘 클릭으로 트랙 전체 숨김
- Quick Rigging이 만든 본 그룹 트랙도 동일하게 동작

### 객체 단위 숨기기
- 객체 선택 → **V**: 숨김 / **Alt + V**: 모두 표시
- 선택 상태에서는 숨겨진 객체도 보임 (작업 편의)

### Object Properties → Basic 가시성
- **Visible**: 항상 표시
- **Hidden**: V/Alt+V로 토글 가능
- **Invisible**: 선택했을 때만 표시 (영구 숨김 효과)

### 부분 숨김 시 IK 영향 주의
- 팔을 숨긴 상태에서 본체 움직이면 IK 때문에 팔 위치도 변경됨
- 방지: 팔 포인트 → Object Properties → Point IK/FK Settings → **FK**
- FK로 두면 본체만 움직임, 팔 위치는 잠김
- 작업 끝나면 IK로 복귀

### View Mode 커스터마이즈
- 우클릭으로 모드별 표시/선택 가능 객체 그룹 조정
- **Always Show Selected Objects**: 기본 ON. OFF면 다른 모드 전환 시 선택 객체 메시는 숨겨지고 매니퓰레이터만 표시
