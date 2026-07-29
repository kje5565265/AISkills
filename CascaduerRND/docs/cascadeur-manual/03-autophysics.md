---
title: Cascadeur AutoPhysics — Fulcrum Points부터 Sliders까지
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, autophysics, fulcrum-points, physics-filters, collision]
ue5_relevance: medium
---

# 03. AutoPhysics — Fulcrum Points, Sliders, Filters, Collision

Cascadeur의 핵심 기능. 키프레임만 잡으면 AI가 물리적으로 자연스러운 트랜지션을 생성. UE5에 가져갈 모션의 무게감/관성/반동을 결정하는 단계.

## 1. AutoPhysics가 하는 일

- **Center of Mass 궤적 보정**: 키프레임 사이의 무게중심이 물리적 곡선(탄도 곡선 등)을 그리도록
- **Fulcrum Point 추적**: 발이 땅에 닿아 있는지/공중에 있는지 판정하여 Balance 유지
- **Secondary Motion**: 팔/허리/머리의 오버랩
- **Compensation**: 균형 유지를 위한 보조 동작
- **Smooth Trajectory / Smooth Rotation**: 부드러운 호와 회전

물리 적용 결과는 **Ghost**로 시각화됨. Ghost 색상: **초록**=정상(물리적으로 적합), **빨강**=물리적으로 정확한 해결 불가, **파랑**=재계산 필요(Freeze 상태). `Snap to AutoPhysics`로 베이크. Snap 시 6종 보조 도구가 동시 적용됨: Compensation Motion, Smooth Rotation, Secondary Motion, Restore Unbound, Smooth Trajectory, Separation of Motion.

## 2. Fulcrum Points (가장 중요한 개념)

### 정의
- 캐릭터의 어떤 포인트(주로 발)가 표면과 접촉해 무게를 지탱하는지 결정하는 시스템
- AutoPhysics가 점프인지/스탠드인지/걷기인지 구분하는 근간

### 시각 표시
- 초록색 외곽선: 해당 포인트가 fulcrum (지지점). 기본 비활성 → 툴바의 "Show fulcrum points" 버튼으로 활성화
- 타임라인 위 줄무늬 (공식 매뉴얼 기준):
  - **초록**: fulcrum 포인트가 많음 (안정)
  - **노랑**: fulcrum 포인트가 적음 (약한 인터벌)
  - **주황**: fulcrum 없음 → AutoPhysics가 **점프(탄도 비행)**로 판정
  - **회색**: AutoPhysics 미적용 프레임

### Fulcrum 설정 (Object Properties → Fulcrum Point)
- **Collision Radius**: 표면으로부터 이 거리 이내에 있으면 fulcrum으로 인정 (기본 5cm)
- **Max Speed**: 한 프레임 내 포인트가 이동할 수 있는 거리. 이 값을 초과하면 fulcrum 인정 안 됨
- 두 값 모두 **키프레임마다 다른 값** 가능 (Animated)
- 다중 프레임 일괄 적용: **Apply on Selected Interval** ON 후 값 입력

### 강제 모드 (3-state 버튼)
1. **Auto**: 위 두 값 기준으로 판정 (기본)
2. **Enforce**: 조건과 무관하게 강제로 fulcrum 인정 (예: 발이 분명히 땅에 있는데 인식 안 될 때)
3. **Not Fulcrum**: 강제로 fulcrum 아님 처리

### 흔한 함정
- **In-place 워크/런 애니메이션**: 발이 살짝씩 움직이는데 위치는 거의 같은 경우, Max Speed가 낮으면 fulcrum 미인식 → 캐릭터가 점프함
- **해결**: 발 포인트 선택 → Max Speed를 5~10으로 증가
- **계단/언덕**: Collision Radius를 단순히 키우지 말고 별도 **Collision Object**(매뉴얼 03 §4)로 처리

## 3. Physics Filters (5종)

`Physics Settings` 탭에서 토글. 각각 슬라이더로 0~100 강도 조절. 모두 Animated 가능.

### 3.1 Physics Corrector (기본)
- 가장 기본적인 필터. 켜져 있어야 다른 필터가 의미 있음
- Center of Mass의 탄도 궤적을 자동 계산
- 점프 높이는 **공중 체류 프레임 수**에 비례 — 더 높이 뛰려면 프레임을 더 추가

### 3.2 Smooth Trajectory
- 무게중심 궤적을 부드러운 호로 만듦
- **점프/아크로바틱 동작에 가장 효과적**
- 높은 값 → 점프 전에 더 깊이 앉고, 착지 후에 더 많이 반동
- 너무 높이면 포즈가 과장됨 (Stiff vs Lively 트레이드오프)

### 3.3 Smooth Rotation
- 급격한 회전을 부드럽게 만듦
- 캐릭터가 회전 전에 미리 몸을 비틀어 모멘텀을 얻고, 회전 끝에서 관성으로 살짝 더 돌아감
- **빠른 턴/스핀 동작에서만 의미 있음**

### 3.4 Compensation Motion
- 균형 유지를 위한 팔다리 보조 동작
- 캐릭터가 떨어지지 않으려고 팔을 휘젓는 것 같은 동작
- 너무 높이면 포즈 자체가 깨질 수 있음
- **포인트별 개별 설정 가능**: Object Properties → Compensation Motion. Muscle Stiffness가 높을수록 변경 적음
- 기본은 팔과 다리만 사용

### 3.5 Secondary Motion
- 가장 "생기"를 부여하는 필터
- 팔/머리/허리 등의 오버랩과 자연스러운 잔동작 추가
- **포인트별 개별 설정 가능**: Object Properties에서
  - **Local Blending**: 100 = 원본 유지(오버랩 비활성), 0 = 최대 오버랩
  - **Damping**: 바운스 횟수/감쇠. 낮으면 너무 많이 튐, 높으면 빨리 멈춤
  - **Air Friction**: 공기 저항. 높으면 동작이 느려지고 약간 뒤로 처짐

### 3.6 (보너스) Separation of Motion
- 별도 필터. 각운동량(angular momentum)을 부드럽게
- 회전 시 몸의 각 부위가 시차를 두고 회전 → 더 자연스러운 360 회전
- **머리 보정**: 머리 포인트는 기본적으로 글로벌 회전을 유지하려 함 → 회전 시 부자연스러우면 Object Properties → AutoPhysics Apply → **Reduce Global Rotation = 0**으로 설정해 목 회전을 따르게
- **카트휠/360 스핀** 같이 큰 회전에 효과적

## 4. Collision Objects (환경 상호작용)

기본은 그라운드 플레인만 fulcrum 표면. 박스/캡슐/슬로프 등을 추가하려면:

### 큐브/박스 추가
1. Commands → Add → Cube (또는 외부 메시 임포트)
2. **Mesh Mode**에서 큐브 선택
3. Commands → Collision → **Add Box**
4. Object Properties → Box Collision → Collision Active 확인
5. 이제 캐릭터의 fulcrum point가 이 박스와 상호작용

### Collision 종류
- **Surface (기본)**: 표면 접촉 — 발이 닿거나 점프 착지 등
- **Pin**: 매달리기/잡기 — 손이 봉을 잡는 동작에 사용 (매뉴얼 04 참조)

### 한계
- 현재는 fulcrum 보정만 영향 (Center of Mass 보정)
- **포즈 자체는 영향 받지 않음** — 몸이 메시를 통과해도 충돌 안 함
- 캐릭터끼리 충돌은 현재 미지원 (향후 캡슐 충돌 도입 예정)
- **베스트 유스케이스**: 계단 오르기, 박스 점프, 벽 점프, 슬로프 이동

### Center of Mass 시각화
- Mesh Mode → 큐브 메시 + 캐릭터 메시 다중 선택
- Posing Mode → Center of Mass 추가 선택
- Commands → Center of Mass → **Snap Mesh to Center of Mass**

## 5. 표준 워크플로우 (Physics Pipeline)

### Phase 1 — Blocking
1. 키프레임만 찍기 (Reference 영상 보면서)
2. 발이 땅에 닿는 순간/공중에 뜨는 순간/공중 정점 → 이런 순간들이 키 후보
3. 이 단계는 "초안" — 디테일은 나중에

### Phase 2 — Interpolation
1. 모든 키 선택 → Bezier Clamped 적용 (또는 Auto Interpolation 버튼)
2. 트랙별 IK/FK 조정 (팔은 보통 FK, 잡고 있는 손은 IK)
3. 부족한 곳에 추가 키 삽입

### Phase 3 — Fulcrum 검증
1. AutoPhysics ON
2. 모든 발 접지 순간에 초록 외곽선 확인
3. 누락된 곳은 Fulcrum 설정값 조정 또는 Enforce

### Phase 4 — Filters 적용

> **공식 매뉴얼 참고**: Snap to AutoPhysics 시 6종 보조 도구(Compensation Motion, Smooth Rotation, Secondary Motion, Restore Unbound, Smooth Trajectory, Separation of Motion)가 **동시 적용**됨. 순차 적용은 영상 튜토리얼에서 권장하는 디버깅용 워크플로우.

1. **Physics Corrector** (기본 ON)
2. **Smooth Trajectory** — 궤적 보정
3. 한 번 **Snap to AutoPhysics** → 베이크
4. **Smooth Rotation** (필요 시)
5. **Compensation Motion** (필요 시)
6. **Secondary Motion** — 마지막에 잔동작 추가
7. 다시 Snap

각 필터를 한 번에 다 켜는 것보다 **순차적으로 켜고 베이크**하는 것이 디버깅 용이.

### Priority Frames
- 어떤 키프레임의 포즈를 절대 보존하고 싶다면 **Priority Frame**으로 마킹
- AutoPhysics는 그 프레임을 해치지 않으면서 다른 프레임을 조정
- 너무 많이 마킹하면 물리 자유도가 줄어듦

### Work on Interval
- Physics Settings → **Work on Interval** ON
- 선택한 인터벌의 첫/마지막 프레임은 변경 안 됨 (블렌딩 기준점)
- Mocap 일부분만 수정할 때 필수

## 6. 베이크 후 재편집

`Snap to AutoPhysics` → 모든 프레임이 키프레임이 됨 (Baked)
- 인터폴레이션 인터벌이 없어져서 더 이상 키만 수정해도 사이가 변하지 않음
- **재편집하려면 Animation Unbaking** (매뉴얼 06 §1)
- Unbaking은 키 일부만 남기고 사이를 다시 보간으로 변환

## 7. Fulcrum Motion Cleaning Tool

발 슬라이딩이나 표면 관통을 자동으로 정리:
- AutoPhysics 적용 후 발이 살짝 미끄러지거나 콜리전을 통과할 때
- 이 도구는 fulcrum 인식을 기반으로 발 위치를 보정
- **fulcrum이 정확할수록 효과 좋음**

## 8. 자주 보는 문제

| 증상 | 원인 | 해결 |
|------|------|------|
| 가만히 서 있는데 캐릭터가 점프함 | In-place 모션의 발이 fulcrum으로 인식 안 됨 | Fulcrum Max Speed 증가, 또는 Enforce |
| 점프 높이가 부족 | 공중 체류 프레임이 짧음 | 키 사이에 `+` 키로 프레임 추가 |
| 비행/플로팅 모션이 이상함 | Physics Corrector가 탄도로 보정 | Physics Corrector OFF |
| 회전 시 머리만 따로 도는 것 같음 | 머리 글로벌 회전 보존 | Reduce Global Rotation 값 낮춤 |
| 캐릭터가 무기 무게에 끌려감 | 무기 Rigid Body Mass가 너무 큼 | Mass 줄이거나 Compensation Motion으로 보정 |
| Snap 후 사이 프레임이 안 움직임 | 베이크되어 인터폴레이션 없음 | Animation Unbaking 사용 |

## 9. Proto_NAVI 적용 시사점

- **세키로 스타일 액션**의 무게감 표현에 Smooth Trajectory + Secondary Motion 조합이 매우 강력
- 무기 Mass를 너무 키우면 캐릭터가 끌려가는 인상 → 5~15kg 권장 (현실 검 무게 + 약간의 게임적 과장)
- Boss 큰 동작은 Separation of Motion을 살짝(20~30) 넣으면 부위별 시차로 무게감 강화
- Hero 빠른 동작은 Smooth Trajectory를 낮게(20 미만) 유지해 즉발성 보존
