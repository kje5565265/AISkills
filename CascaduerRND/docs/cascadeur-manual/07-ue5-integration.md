---
title: Cascadeur ↔ Unreal Engine 5 연동 — Locomotion, 무기, 임포트/익스포트
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, ue5, locomotion, weapon-rigging, fbx-export, in-place, mixamo]
ue5_relevance: critical
---

# 07. UE5 연동 — Locomotion, 무기 애니메이션, FBX 파이프라인

Cascadeur 작업의 최종 목적지가 UE5인 Proto_NAVI에서 가장 중요한 매뉴얼. Mixamo 캐릭터로 워크/런/스프린트/점프 시리즈를 UE5 레디로 만드는 전 과정과 양손 검 무기 리깅 워크플로우.

## 1. 전체 파이프라인 개요

```
[외부 소스]                  [Cascadeur]                       [UE5]
Mixamo / Mocap     →    Import + Rig     →    Edit / Cleanup    →    FBX Export    →    Import
                              ↓                       ↓
                        Base Pose 저장          Per-Animation 저장
```

핵심 원칙:
- **Cascadeur 리그 컨트롤러는 UE5로 익스포트되지 않음** — 본 + 메시 + 애니메이션만 나감
- 따라서 UE5에서는 일반 FBX 애니메이션처럼 사용 (Animation Sequence)
- Cascadeur는 어디까지나 **모션을 만들고 다듬는 워크벤치**

## 2. Mixamo 기반 Locomotion Set 만들기

가장 일반적인 시나리오: Mixamo에서 캐릭터 + 워크/런 모션을 받아 UE5용 로코모션으로 정리.

### 2.1 Mixamo에서 다운로드
1. Mixamo에서 캐릭터 선택
2. 필요한 애니메이션:
   - **Walk**, **Run**, **Sprint**
   - **Jump Start**, **Jump Loop**, **Jump End**
   - **Idle** (선택)
3. **T-pose FBX 캐릭터 본체**도 다운로드
4. 별도 폴더에 정리

### 2.2 Cascadeur — Base Pose 씬 만들기
1. Cascadeur에 T-pose 캐릭터 FBX 드래그앤드롭
2. UE5 마네킹에서 가져온 무기 FBX 추가 임포트 (또는 다른 무기)
3. 무기의 루트 본을 부모해제 (UE5에서 다시 붙일 거라 Cascadeur에서는 분리 작업이 편함)
4. 무기 위치를 손 본 위치로:
   - 오른손 본 Global Position 복사
   - 무기 루트 본에 Paste
5. 무기 회전 보정 (90° 등): Scene Settings → Manipulators → **Fix Rotation Step** 사용
6. **Quick Rigging Tool** → Mixamo는 자동 인식 → 무기 본을 Weapon 슬롯에 드래그
7. 무기 포인트 컨트롤러 위치 보정
8. 무기 Rigid Body 크기 조정 (Outliner → Show Prototypes Inner Objects)
9. Rig Mode 종료
10. 잉여 키 삭제 (Alt+F)
11. **`Base_Pose.casc`로 저장**

### 2.3 Idle 애니메이션 작업
1. Base Pose 열기 → File → Import FBX → Idle 애니메이션 임포트
2. 팔꿈치 위치 이슈 시:
   - **Interval Edit Mode** ON
   - 모든 프레임 + 모든 본 선택 (펠비스 더블클릭)
   - **Shift+Z**로 활성화
   - 팔꿈치만 비활성화 → AutoPosing이 자연스러운 위치 추론
3. 무기 위치 보정 (Interval Edit Mode 사용)
4. 무기가 손을 따라가게:
   - 무기 트랙 찾기 (Right Arm 아래)
   - **인터폴레이션 → FK**
5. **Frame 0의 포즈를 마지막 프레임으로 복사** (루프용)
6. 다른 손이 무기를 따라가게:
   - Copy Tool 사용
   - 왼손 포인트 선택 → **Local Mode + Relative to Pivot ON**
   - 우클릭으로 무기를 피벗으로 설정
   - 모든 프레임 선택 → **Ctrl+Alt+V** (Paste into Interval)
7. **`Idle.casc`로 저장**

### 2.4 Walk 애니메이션 작업

#### In-Place 변환 (가장 중요한 트릭)
원본 Mixamo 워크는 캐릭터가 전진 → UE5 로코모션은 In-Place가 표준이므로 변환 필요:

1. Base Pose 열기 → Walk FBX 임포트
2. **Joint View Mode** 진입
3. **모든 조인트 선택**
4. 모든 프레임 선택 → 첫 프레임으로 이동
5. **Copier Tool** → **Relative to Pivot Mode ON**
6. **Moving Pivot Mode 활성화** ★
7. **Edit → Copy Interval** (또는 Ctrl+Shift+C)
8. **Moving Pivot Mode 다시 OFF** ← 핵심
9. Scene Settings → **Copier 옵션에서 Z position만 활성**, X/Y는 비활성
   (캐릭터가 Z축으로 전진하는 경우. 게임마다 다름)
10. 첫 프레임으로 다시 이동
11. **Edit → Paste Interval** (Ctrl+Shift+V)
12. 결과: Z축 이동만 캔슬되고 X/Y는 유지 → In-Place 워크
13. **반드시 Copier 설정 리셋** (다음 작업 영향 방지)

#### 후속 작업
1. 팔꿈치 보정 (Idle과 동일 패턴)
2. 무기 위치를 Idle에서 복사:
   - Idle 씬에서 무기 모든 포인트 선택 → Local Mode → Copy
3. Walk 씬에서 무기 포인트 → Object Properties → **Point IK/FK Settings → FK**
4. 무기 트랙 → **인터폴레이션 FK**
5. 왼손 무기 따라가기 (Idle 절차 반복)
6. **`Walk.casc`로 저장**

### 2.5 Run / Sprint / Jump 시리즈
같은 패턴 반복:
1. Base Pose 열기
2. 애니메이션 임포트
3. 즉시 다른 이름으로 저장 (Base Pose 덮어쓰기 방지)
4. In-Place 변환 (이동 모션이라면)
5. 팔꿈치 + 무기 보정
6. 저장

#### Jump Start 추가 작업
- 첫 프레임의 포즈를 한 번 더 복사 (Idle → Jump Start 끊김 방지)
- 무기 위치 Idle에서 복사

### 2.6 FBX Export
- 각 씬을 FBX로 익스포트 → UE5에서 임포트
- 임포트 시 같은 스켈레톤 자산 지정 → Animation Sequence로 변환

## 3. 양손 검(Two-Handed Sword) 작업

검 무기의 리깅 + 양손 잡기 + 컨스트레인트.

### 3.1 검 임포트 + 본 생성
1. Rig Mode → File → Import → FBX Add Model
2. 단순 메시(본 없음)인 경우:
   - 메시명 확인 (예: `bottom_thing`)
   - **Commands → Add Joints** → 손잡이/칼날 경계에 첫 본 배치
   - 두 번째 본을 칼끝에 (Commands → Copy/Paste Objects → Duplicate Object)
   - 본 이름 변경
   - 검 메시를 첫 본의 자식으로 (Outliner에서 드래그)

### 3.2 스케일 조정
- 첫 본 선택 → Object Properties → Transform → **Local Scale**
- Y값을 수정해 길이 가늠 → 같은 값을 X/Z에 복사
- **S 키**로 View Mode 전환해 비례 확인

### 3.3 Rig Info에 본 추가
1. Animation Mode로 전환
2. Outliner에서 검 본 선택
3. **Rig Info를 Ctrl+클릭 다중 선택**
4. **Commands → Rig Info → Add Joints**
5. Rig Mode 들어가면 검이 보임

### 3.4 Quick Rigging으로 검 컨트롤러 생성
1. Quick Rigging Tool 다시 열기
2. **"기존 리그를 대체하지 않음" 옵션 활성화**
3. 검 본을 캐릭터의 Weapon 슬롯에 드래그
4. Add Rig Elements

### 3.5 추가 컨트롤러
- Main Point 컨트롤러 위치 복사 → Additional 컨트롤러에 Paste → 손잡이 한쪽에 배치
- Rigid Body의 Additional Action → **Add Point Controller** → 손잡이 다른 쪽
- 손잡이 끝에 또 하나 추가 → 양손 잡기에 활용

### 3.6 Rigid Body 위치 + Mass 조정
- **Show Prototypes Inner Objects ON** 후 Rigid Body만 선택 (다른 컨트롤러 영향 없음)
- Rigid Body를 손잡이 쪽으로 이동 (실제 검의 무게중심)
- Object Properties → Physics → **Mass** (5~15kg 권장. 100kg 이상이면 캐릭터가 무기에 끌려감)

## 4. 양손 잡기 컨스트레인트

### 4.1 기본 잡기
- 검 메인 포인트 더블클릭 → 검 전체 포인트 선택
- 손에 검을 놓기:
  - 손 포인트들 선택
  - **우클릭으로 검 메인 포인트를 피벗으로 설정**
  - **Local Mode** 활성화
  - 손 위치 조정 → 검 손잡이를 따라 이동/회전 가능

### 4.2 양손으로 잡기
- 한 손 더블클릭 + Shift + 다른 손 더블클릭 → 양손 + 검 동시 제어
- **선택 그룹 저장**: 모든 점 선택 → Ctrl + 숫자 키 → 다음에 숫자 키만 누르면 같은 그룹 선택

### 4.3 두 번째 손이 검을 따라가게 (Constraint)
1. **Point Controller Mode**
2. Outliner 검색에서 `triangle` 검색 → 검 triangle 선택
3. 두 번째 손 포인트를 Shift 선택
4. **Commands → Constraint → Points**
5. 손 포인트 → Object Properties → Constraints 탭 → **활성화**

### 4.4 인터폴레이션 충돌 해결
- 활성화 후에도 손이 따라가지 않는 경우:
- 트랙 펼치기 → 두 번째 손의 인터폴레이션 확인
- IK일 가능성 → **Step**으로 변경 또는 IK 유지
- **컨스트레인트는 키프레임마다 + 인터폴레이션 인터벌마다 따로 활성화**해야 함
- Apply on Selected Interval ON → 모든 프레임에 일괄 활성

### 4.5 검 트랙 인터폴레이션
- 검 트랙 → **FK로 설정** → 부모(오른손) 따라가기
- 팔 인터폴레이션이 IK여도 검은 따라감

### 4.6 팔 늘어남 (Stretch) 방지
- 두 키 사이가 너무 멀면 팔이 늘어남 (포인트 사이 빨간 선 표시)
- 사이에 추가 키프레임 삽입 + 포즈 보정

## 5. 검 컨트롤 팁

- 검 메인 포인트 = `self point` (수동 생성)
- 회전을 결정하는 포인트 = `additional point` (자동 생성)
- 다른 포인트들은 피벗으로 활용 가능 (예: 칼끝을 피벗으로 손잡이 회전)

### 칼끝으로 검 제어 시 주의
- 칼끝만 움직이면 검이 손에서 벗어날 수 있음
- 메인 포인트를 **R 키로 잠금** → 칼끝만 움직여도 검이 안 빠짐
- 손 위치가 좋은 프레임에서:
  - 손 포인트 전체 선택
  - 검 메인 포인트를 피벗으로
  - **Relative to Pivot + Local Mode**
  - Ctrl+C 후 다른 프레임에서 Ctrl+V → 손이 검에 대해 같은 위치로 복귀

## 6. UE5 임포트 시 체크 포인트

### Skeleton 호환성
- Cascadeur에서 작업 후 익스포트한 FBX는 **원본 스켈레톤과 동일** (본 추가/제거 없으면)
- UE5에서 import할 때 같은 Skeleton 자산을 지정

### Root Motion
- Cascadeur Root Controller로 만든 모션은 첫 본(또는 별도 root) 트랜스폼에 들어감
- UE5에서 Animation Sequence import 시 **Root Motion 옵션 활성화**
- Mixamo는 root가 hip에 합쳐져 있어서 별도 처리가 필요할 수 있음 → Mixamo Converter나 UE5 Retargeting 사용

### Animation Retargeting (UE5 측)
- Cascadeur에서 캐릭터 A로 작업 후 UE5에서 캐릭터 B로 리타기팅:
  - UE5의 IK Retargeter 사용 권장
  - Cascadeur 리타기팅과 별도 도구
- Proto_NAVI는 MetaHuman 기반이므로 MH 스켈레톤 표준 준수 시 자동 매칭

### FPS 통일
- Cascadeur 기본 30fps. 60fps Mocap이면 프레임 수 2배 처리
- UE5 import 시 Sample Rate 옵션 확인
- Proto_NAVI 표준 fps에 맞게 조정 (Animation Sequence 내 Sample Rate)

### FBX Export/Import 주의사항 (공식 매뉴얼 기준 추가)
- **Binary FBX만 지원** (ASCII 불가)
- 커스텀 캐릭터 Import 시 **"Force Front XAxis" 비활성** 필요
- 모델 Import 시: Skeleton=None, Import Only Animations=OFF, Import Animations=OFF
- 애니메이션 Import 시: 커스텀 Skeleton 선택, Import Mesh=OFF, Convert Scene=OFF
- 회전이 잘못된 경우: Import Rotation 값 조정 또는 임포트 후 Reimport로 수정
- **회전 축은 모델마다 다름** — 개별 확인 필요

## 7. Proto_NAVI 적용 체크리스트

신규 모션 작업 시 권장 절차:

1. **목적 확인**: Hero/Boss/Mob? 이동 모션? 공격 모션? 피격 모션?
2. **베이스 자산**: Proto_NAVI MetaHuman 스켈레톤 T-pose FBX 준비
3. **Cascadeur Base Pose 씬 1회 작성**: 한 번 만들어두면 모든 후속 작업에 재사용
4. **소스 모션 임포트**: Mocap/Mixamo/직접 키프레임
5. **Mocap이면**:
   - Animation Unbaking
   - Fulcrum 검증
   - 큰 이슈 일괄 처리 (Interval Edit Mode)
   - 디테일 정리 (Shift+C 패턴)
6. **무기 모션이면**:
   - 무기 본 추가 + Rigid Body Mass 조정 (Proto_NAVI 무기 카탈로그 기준)
   - 양손 잡기 컨스트레인트
   - 무기 트랙 FK
7. **이동 모션이면**:
   - In-Place 변환 (Z축 이동 캔슬)
8. **AutoPhysics 패스** (필요 시):
   - Smooth Trajectory 약하게
   - Secondary Motion (Boss는 좀 더, Hero는 적게)
9. **FBX Export** → Proto_NAVI 표준 폴더(`Content/Actors/Heroes/...` 또는 적/Boss 폴더)
10. **UE5 Import**:
    - 기존 Skeleton 자산 지정
    - Root Motion 옵션 (필요 시)
    - Sample Rate 확인
11. **에디터에서 검증**: Animation Sequence 재생 → Persona에서 확인

## 8. 흔한 함정

| 증상 | 원인 | 해결 |
|------|------|------|
| UE5 임포트 후 캐릭터가 T-pose | 스켈레톤 미스매치 | 같은 Skeleton 자산 지정 또는 Retargeting |
| 본은 움직이는데 메시가 안 움직임 | 스킨 웨이트 누락 | Cascadeur는 스킨 못 함 → Blender에서 재스킨 |
| 발이 미끄러짐 | In-place 변환 부정확 | Copier 설정 재확인, Z축만 캔슬 |
| 무기가 손에서 분리됨 | 컨스트레인트/FK 누락 | 무기 트랙 FK 강제 + 양손이면 Constraint 활성 |
| 점프 모션이 평범해 보임 | AutoPhysics 적용 안 됨 | Smooth Trajectory + Secondary Motion 패스 |
| Mocap 손가락이 떨림 | 글러브 노이즈 | 손가락 본 선택 → 인터벌 → Shift+C |
| 캐릭터가 무기에 끌림 | 무기 Mass 과다 | 5~15kg로 조정 |
| 인터폴레이션이 잠겨 안 움직임 | 베이크 상태 | Animation Unbaking |

## 9. 향후 적용 가능 영역 (Proto_NAVI)

- **Hero 신규 무기 콤보 모션 제작**: 02 + 05 + 07 + 03 조합
- **Boss 시그니처 공격 모션**: 02 + 05 + 03 (특히 Smooth Trajectory + Separation of Motion)
- **Boss 사망 시퀀스**: 04 (Ragdoll) + 03 (보정)
- **Mocap 외주 정리**: 06 + 07 (가장 자주 쓸 워크플로우)
- **MetaHuman ↔ Cascadeur 양방향**: 02의 Setting Up Character 절차 + UE5 IK Retargeter

## 10. 주의사항

- Cascadeur에서 만든 애니메이션은 **상대적으로 짧은 클립** 단위로 작업하고 익스포트하는 게 좋음 (긴 시퀀스는 파일 크기/관리 부담)
- Proto_NAVI의 **Combat Locomotion 시스템(Motion Matching, ChooserTable)**과 통합하려면 UE5 측 Animation Sequence가 MM DB에 정상 등록되어야 함 — 본 매뉴얼은 Cascadeur 측만 다룸
- **MetaHuman은 ControlRig과의 호환성**이 중요 → Cascadeur에서 작업 후 UE5에서 ControlRig 적용 단계 필요할 수 있음
- 본 문서는 NotebookLM에 수집된 영상의 내용을 정리한 것으로, **Cascadeur 공식 문서나 최신 버전 변경사항과 차이가 있을 수 있음**. 의심되는 절차는 Cascadeur 공식 채널 재확인 권장.

---

## 11. UE5 Live Link (공식 매뉴얼 기준 업데이트 2026-04-21)

Cascadeur → UE5 **단방향** 실시간 연동. FBX export/import 없이 포즈/애니메이션을 즉시 전송.

> **라이선스 요구**: Indie, Pro, 또는 Teams 유료 플랜 필요 (무료 버전 불가)
> **플랫폼**: Windows 빌드만 지원
> **엔진 호환**: UE 5.5~5.7 + Cascadeur 2026.1 이상 (이전 버전은 기능 제한)

### 11.1 플러그인 설치 (2026.1+ 필수)
1. Cascadeur 사이트에서 UE 버전에 맞는 **Cascadeur Live Link 플러그인** 다운로드
2. ZIP을 `C:\Program Files\Epic Games\UE_5.X\Engine\Plugins\Editor`에 압축 해제
3. UE 프로젝트 열기 → Edit → Plugins → "Cascadeur Live Link" 검색 → 활성화
4. 에디터 재시작
- 또는 **FAB Marketplace**에서 "Cascadeur Live Link" 검색하여 설치

### 11.2 모델 요구사항 (공식 매뉴얼 추가)
- **Joint 이름/계층 구조 동일**: 이름 매칭 기반으로 동작
- **Root 방향**: Cascadeur에서 root joint 회전이 -90/0/0이어야 UE 축 방향과 일치
- **스케일 1/1/1**: 양쪽 모두 기본 스케일 1/1/1 필요

### 11.3 셋업 (2026.1+)
1. UE 프로젝트 + Cascadeur 둘 다 실행
2. Cascadeur에서 **Synchronization → Live Link** 선택
3. UE에서 **Window → Virtual Production → Live Link** 열기
4. **Add Source → Casc Live Link → Cascadeur** 선택
5. Unreal Engine Link 창에서: Cascadeur Root, UE Skeleton, UE Animation 선택
6. **Start Live Link** 클릭

### 11.3-legacy 이전 셋업 (2024.3~2025.3)
1. Cascadeur에서 **Synchronization 탭** → **Live Link 활성화**
2. UE에서 Edit → Plugins → **Live Link** 검색 → 활성화 → 재시작
3. Window → Virtual Production → **Live Link**
4. **Add Source** → **Message Bus Source** → Cascadeur 선택

### 11.3 캐릭터에 Live Link 연결 (Preview 모드)
1. 캐릭터의 **Skeleton 자산** 열기
2. Skeleton Settings → Animation → **Preview Controller**: Live Link
3. **Live Link Subject**: Skeleton 선택
4. 이제 Skeleton 프리뷰 창이 Cascadeur와 실시간 연동됨
5. Cascadeur에서 포즈 변경 → UE5 프리뷰에 즉시 반영
6. Cascadeur에서 Play → UE5 프리뷰에서도 애니메이션 재생

### 11.4 애니메이션 녹화
1. Live Link 프리뷰가 작동 중일 때 → **Create Asset → Create Animation → Current Pose**
2. 새 애니메이션 자산 이름과 경로 지정
3. 자산에 다시 **Live Link Controller 활성화**
4. **Record** 버튼 → 경로 지정 → 녹화 시작
5. Cascadeur에서 재생 → UE5에 녹화됨
6. 정지 → Animation Sequence 생성 완료

### 11.5 Play 모드 (게임 내 실시간 연동)
1. 캐릭터의 **Animation Blueprint** 생성
2. AnimGraph에 **Live Link Pose** 노드 추가
3. **Live Link Subject Name**: Skeleton 선택
4. 노드 출력을 **Output Pose**(Result)에 연결
5. UE5 Play 모드 → Cascadeur에서 재생 → 게임 뷰포트에 실시간 표시

### 11.6 Proto_NAVI 적용 시사점

#### 워크플로우 단축
- 기존: Cascadeur 작업 → FBX export → UE5 import → Animation Sequence 생성 → Persona 검수 → 수정 → 반복
- Live Link: Cascadeur 작업 → UE5 프리뷰 즉시 확인 → 만족 시 녹화 → Animation Sequence 즉시 확보

#### 권장 사용 영역
- **Hero/Boss 핵심 모션의 빠른 이터레이션**: 메탈휴먼 스켈레톤에 직접 프리뷰
- **시네마틱 시퀀스 작업**: Sequencer와 연계 가능
- **MetaHuman과의 호환 검증**: 비례/스케일 차이를 즉시 확인

#### 한계 (공식 매뉴얼 기준 업데이트)
- **단방향만 지원**: Cascadeur → UE만 가능. UE에서 타임라인 이동해도 Cascadeur에 영향 없음
- **단일 캐릭터** (2024.3~2025.3): 씬당 1개 모델만 지원
- **제스처/포즈 단위는 빠르나, MM(Motion Matching) DB 등록은 별도** — 녹화된 Animation Sequence를 ChooserTable/PSD에 수동 등록 필요
- **Indie 이상 유료 라이선스 필요**
- **전용 플러그인 설치 필수** (2026.1+)
- **Blender 모델**: 100x 스케일 이슈 가능 — 소켓 렌더링 확인 필요

#### 권장 전환 시점
- **Proto_NAVI 작업 흐름에 통합 권장도**: ★★★★ (높음)
- 신규 보스 모션 작업이나 모션 외주 검수 단계에서 큰 시간 절감 효과
- 단, 최종 출력은 여전히 FBX export → DataTable/Asset 등록 단계 필요

---

## 12. Reimport Hot Reload 파이프라인 ★ (2026-04-11 검증, Proto_NAVI 채택)

UELLMToolkit `asset_import reimport`를 활용한 in-place 이터레이션 경로. **Live Link보다 더 견고**하고 명시적 갱신 시점을 제공한다.

### 12.1 표준 이터레이션 절차

```bash
# [1회 셋업] UE5 SKM export
PYTHONIOENCODING=utf-8 ./Scripts/ue-tool.sh call asset_import \
  '{"operation":"export",
    "asset_path":"/Game/MetaHumans/Ho_20260406/SKM_Ho_Body_Final",
    "output_path":"D:/CascadeurTest/Ho_Body_Final.fbx"}'

# Cascadeur에서 임포트 + Quick Rigging + Base Pose 씬 저장

# [작업 사이클 첫 1회] UE5 import
PYTHONIOENCODING=utf-8 ./Scripts/ue-tool.sh call retarget \
  '{"operation":"import_fbx",
    "fbx_path":"D:/CascadeurTest/Ho_Walk.fbx",
    "dest_path":"/Game/CascadeurTest/",
    "skeleton_path":"/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final",
    "custom_sample_rate":30}'

# [이후 N회 이터레이션] Cascadeur 수정 → 같은 FBX 덮어쓰기 → 한 줄 reimport
PYTHONIOENCODING=utf-8 ./Scripts/ue-tool.sh call asset_import \
  '{"operation":"reimport","asset_path":"/Game/CascadeurTest/Ho_Walk"}'
```

### 12.2 Hot Reload 동작 원리
- `asset_import reimport`는 **메타데이터에 저장된 source path를 자동으로 따라감** — 사용자가 경로 재지정 불필요
- UE5 Persona가 해당 Animation Sequence를 열어둔 상태여도 **자동 갱신** (Hot Reload)
- 자산 경로 / 이름 / 다른 자산의 참조 모두 유지
- ChooserTable, AnimMontage, BehaviorTree 등 게임 시스템에서 이미 참조 중이어도 **참조 끊김 없음**

### 12.3 Live Link vs Reimport 비교

| 항목 | Live Link | Reimport Hot Reload |
|------|-----------|--------------------|
| 동기화 시점 | 실시간 (자동) | 명시적 (사용자 명령) |
| 네트워크 의존 | O | X |
| 큰 씬 부담 | 있음 | 없음 |
| 참조 무결성 | 녹화 후 별도 자산 생성 | 같은 자산 갱신, 참조 유지 |
| Persona Hot Reload | O | O ★ |
| 작업 단계 격리 | 어려움 (계속 동기화) | 명확 (의도한 시점만) |
| 본격 작업 추천도 | 빠른 프리뷰용 | **메인 워크플로우** ★ |

### 12.4 Health Diagnosis 포함 절차

```bash
# Reimport 후 자동 헬스체크
PYTHONIOENCODING=utf-8 ./Scripts/ue-tool.sh call retarget \
  '{"operation":"diagnose_anim","asset_path":"/Game/CascadeurTest/Ho_Walk"}'
```

검출 항목:
- **bone_pops**: 본 위치 점프 (1프레임 사이 50cm+ 이동) — 0이어야 정상
- **quaternion_flips**: 회전 부호 반전 — 시각적으론 무해할 수 있지만 일관성 위해 모니터링
- **root_motion_mismatches**: 루트 모션 불일치
- **trajectory_samples**: 루트 본 궤적 샘플

### 12.5 검증 결과 (SK_Ho_Body_Final, 358본)
- ✅ Round-trip 358본 보존
- ✅ Skeleton 자동 매칭
- ✅ Persona Hot Reload 정상
- ⚠️ 큰 회전 모션에서 quaternion flips 발생 가능 (시각적으로는 무해)

자세한 검증 절차: [develop-history/2026-04-11_cascadeur-metahuman-pipeline-verified.md](../../develop-history/2026-04-11_cascadeur-metahuman-pipeline-verified.md)

---

## 13. 역방향 워크플로우 — UE5 Animation Sequence → Cascadeur 편집 → Reimport (2026-04-11 정의)

이미 UE5에 존재하는 Animation Sequence를 Cascadeur에서 편집하고 다시 갱신하는 경로. 외주 Mocap 폴리싱, 기존 모션 수정, GASP 기본 모션을 Proto_NAVI 캐릭터에 맞게 다듬는 작업에 사용한다.

### 13.1 표준 절차

```bash
# [Step 1] UE5 Animation Sequence → FBX export
PYTHONIOENCODING=utf-8 ./Scripts/ue-tool.sh call asset_import \
  '{"operation":"export",
    "asset_path":"/Game/Animation/Hero/AS_HeroIdle",
    "output_path":"D:/CascadeurTest/AS_HeroIdle.fbx"}'

# [Step 2] Cascadeur 작업 (사용자 수동)
#   1. 미리 만들어둔 Base Pose 씬 열기 (Ho_BasePose_Final.casc)
#   2. File → Import → FBX → AS_HeroIdle.fbx
#      → Preset: Animation (메시 없이 본 + 애니메이션만)
#   3. (베이크된 경우) Ctrl+A → Animation Unbaking 1회 클릭
#   4. 편집/폴리싱/수정
#   5. File → Export → AS_HeroIdle.fbx 같은 경로 덮어쓰기
#      → Preset: Animation, Animations만 체크

# [Step 3] UE5 reimport (한 줄)
PYTHONIOENCODING=utf-8 ./Scripts/ue-tool.sh call asset_import \
  '{"operation":"reimport","asset_path":"/Game/Animation/Hero/AS_HeroIdle"}'

# [Step 4] (옵션) 헬스체크
PYTHONIOENCODING=utf-8 ./Scripts/ue-tool.sh call retarget \
  '{"operation":"diagnose_anim","asset_path":"/Game/Animation/Hero/AS_HeroIdle"}'
```

### 13.2 핵심 포인트

#### Base Pose 씬 활용 (필수)
- **새 씬에서 FBX를 직접 열지 말 것** — 메시·리그가 다시 잡히고 무기 매핑·컨스트레인트가 모두 사라짐
- 대신 **이미 리깅된 Base Pose 씬을 열고** → File → Import → **Animation Preset**으로 애니메이션만 임포트
- 그러면 기존 리그·무기 매핑·컨스트레인트 모두 유지된 상태에서 새 애니메이션이 적용됨
- Base Pose는 한 번만 만들어두면 N개 애니메이션 작업에 재사용 가능

#### Animation Unbaking이 핵심 수동 단계
- UE5에서 가져온 Animation Sequence는 보통 **베이크된 상태**(매 프레임 키프레임)
- 그대로 편집하면 키프레임 노이즈/충돌이 심함
- Cascadeur 임포트 직후 **모든 프레임 선택 → Animation Unbaking 버튼**
- 의미 있는 키프레임만 남고 사이는 인터폴레이션으로 변환됨
- 매뉴얼 06 §1 참조

#### Cascadeur Export 옵션
정방향과 동일:
- Preset: **Animation**
- Include: **Animations**만
- Settings: Binary / Apply euler filter ON / Bake animation ON / Y-up
- 같은 FBX 경로에 덮어쓰기

#### UE5 Reimport는 정방향과 100% 동일
- `asset_import reimport` + asset_path만
- Persona Hot Reload 동작 동일

### 13.3 수작업 단계 정리

전체 사이클에서 사람이 직접 클릭해야 하는 단계 (Base Pose 씬 1회 셋업 후):
1. UE5 export — **CLI 한 줄** (스크립트 가능)
2. Cascadeur Base Pose 열기 + Animation Preset import (3 클릭)
3. Animation Unbaking (1 클릭)
4. 편집 + Export (작업 본문)
5. UE5 reimport — **CLI 한 줄** (스크립트 가능)

### 13.4 일괄 처리 — 외주 Mocap 다수 일괄 작업

여러 애니메이션을 한 번에 처리할 때:

```bash
# UE5에서 여러 자산 → 디렉토리로 export (현재 단일만 지원, 루프 필요)
for asset in AS_HeroWalk AS_HeroRun AS_HeroIdle; do
  ./Scripts/ue-tool.sh call asset_import \
    "{\"operation\":\"export\",
      \"asset_path\":\"/Game/Animation/Hero/$asset\",
      \"output_path\":\"D:/CascadeurTest/Edited/$asset.fbx\"}"
done

# Cascadeur에서 각 FBX를 Base Pose에서 import → Unbake → 편집 → Export
# (이 단계는 Cascadeur Python Add-on으로 자동화 가능 — 매뉴얼 08 §6 참조)

# UE5 batch reimport — 폴더 단위 일괄 import
./Scripts/ue-tool.sh call retarget \
  '{"operation":"batch_import_fbx",
    "fbx_directory":"D:/CascadeurTest/Edited",
    "dest_path":"/Game/Animation/Hero/",
    "skeleton_path":"/Game/MetaHumans/Ho_20260406/SK_Ho_Body_Final"}'
```

### 13.5 추가 자동화 옵션 (장기)

#### Cascadeur Python Add-on
매뉴얼 08 §6 참조. Cascadeur Python 스크립트로:
- 임포트 → Unbaking → 저장을 한 번에 실행하는 Add-on 작성
- 외주 Mocap 50~100개 일괄 처리 시나리오에 적합
- 프로젝트 스탠다드 fulcrum 설정/필터 강도 자동 적용 가능

#### UELLMToolkit 확장 (검토 단계)
UELLMToolkit에 `cascadeur_pipeline` 신규 도구 추가 검토:
- export → 외부 호출 → 결과 reimport를 한 명령으로
- Cascadeur 자체는 GUI 도구이므로 작업 본문은 자동화 불가 (사용자가 클릭해야 함)
- Cascadeur 종료 감지 후 자동 reimport 트리거 정도까지는 가능

### 13.6 정방향 vs 역방향 비교

| 항목 | 정방향 (Cascadeur 신규 모션 제작) | 역방향 (UE5 모션 편집) |
|------|------------------------------|----------------------|
| 출발점 | 빈 캐릭터 또는 Mocap 외부 파일 | 이미 UE5에 등록된 AnimSequence |
| Cascadeur 임포트 | 드래그앤드롭 | Base Pose 씬 + Animation Preset import |
| 베이크 처리 | 불필요 (키프레임 작성) | Animation Unbaking 필수 |
| 첫 UE5 진입 | retarget import_fbx (1회) | 이미 존재 |
| 이후 갱신 | asset_import reimport | asset_import reimport |
| 사용 시기 | 신규 모션 / 무기 모션 | 외주 Mocap 정리 / 기존 모션 폴리싱 / GASP 모션 커스텀 |

### 13.7 Base Pose 씬 작성 우선순위

역방향 워크플로우는 **Base Pose 씬 품질**이 곧 작업 효율을 결정한다. 본격 작업 전에 다음을 모두 포함한 Base Pose를 작성해야 한다:

1. **표준 리깅 완료** (Quick Rigging Tool)
2. **무기 본 매핑** — Weapon_l/r 또는 katana_l/r를 Cascadeur Weapon Slot에 드래그
3. **양손 카타나 컨스트레인트** — Left hand가 Right hand의 무기를 따라가는 컨스트레인트 셋업 (07 §4 참조)
4. **무기 Rigid Body Mass 조정** — 카타나 5~10kg 권장
5. **손가락 자세 라이브러리** (선택) — 검 잡기, 펀치, 평펴기 등 자주 쓰는 자세를 별도 씬에 미리 작성
6. **Default Frame 0 = T-pose** — 임포트 시 충돌 방지
7. 저장 경로: `D:/CascadeurTest/Ho_BasePose_Final.casc`

이 Base Pose 씬을 한 번 만들어두면 이후 모든 작업에서 **Step 2(Cascadeur 셋업)**가 1초로 단축된다.
