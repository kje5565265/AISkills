---
title: Cascadeur 래그돌 & 핀 콜리전 — 피격 반응과 매달리기
source: NotebookLM Cascadeur Masterclass
topics: [cascadeur, ragdoll, pin-collision, hit-reaction, character-interaction]
ue5_relevance: medium
---

# 04. Ragdoll Physics & Pin Collision

물리적으로 풀린 캐릭터(래그돌)와 매달리기·잡기(Pin) 시뮬레이션. 피격 리액션, 사망 모션, 봉/체인 매달리기 등에 사용. Proto_NAVI의 Hit Reaction이나 Boss 사망 연출에 응용 가능.

## 1. Ragdoll 기본

### 활성화
1. 리그가 최신인지 확인 (Collision Capsule 포함되어야 함). 오래된 리그면 Quick Rigging Tool로 재생성.
2. Physics Settings → **Ragdoll** 탭 → ON
3. 켜면 다른 Physics Filter가 자동 비활성화됨 → **순차 사용** 또는 **다른 인터벌에서 사용**
4. Green Ghost로 시뮬레이션 결과 표시

### Ragdoll Slider (전역 강도)
- **Stiffness slider** (0~100, 기본 100): 시뮬레이션 경직도
- 일반 Hit Reaction은 **30~60** 정도가 보기 좋음 (포즈 일부 + 풀림 일부)
- 사망 모션은 **80~100**

### 글로벌 설정 (공식 매뉴얼 추가)
- **With gravity**: 중력 적용 여부 (기본 ON)
- **Stiffness multiplier**: 전체 경직도 스케일
- **Damping multiplier**: 전체 감쇠 스케일
- **Free simulation**: root Joint 로컬 모션 비활성 (기본 ON)
- **Floor friction**: 지면 마찰 계수
- **Floor bounciness**: 지면 바운스 계수
- **Constraint touch points**: 캐릭터 상호작용 시 접촉점 보존

### Angle Constraints (2025.2+, 공식 매뉴얼 추가)
- 관절 회전 제한 설정 가능 (비현실적 꺾임 방지)
- Rig Mode: RigElement의 "Default Physics Values" behavior에서 설정
- Animation Mode: Point Controller의 "Angle Constraints" behavior에서 설정
- 2025.2 이전 리그는 재생성 필요

### 키프레임 영향
- 래그돌이라도 키프레임 포즈는 영향을 줌
- 단, Slider가 높을수록 포즈 영향이 줄어듦
- 즉, "포즈는 유지하면서 살짝 흔들리는" 정도부터 "완전히 풀려서 무너지는" 정도까지 스펙트럼

## 2. Per-Point Ragdoll 설정

특정 부위만 더 뻣뻣하게/더 풀리게 만들기:
- 포인트 선택 → Object Properties → **Ragdoll** 탭
- Quick Rigging으로 만든 리그는 부위별 프리셋 값이 들어 있음

### 주요 파라미터
- **Local Stiffness**: 로컬 좌표계 기준 포즈 유지 강도. 높이면 그 부위는 원래 포즈를 잘 보존
- **Global Stiffness**: 글로벌 좌표계 기준 포즈 유지 강도
- **Local Damping**: 진동/바운스 감쇠. 높이면 빠르게 멈춤
- **Muscle Friction**: 로컬 관절 속도 감소 (공식 매뉴얼 추가)
- **Air Friction**: Rigid Body 이동 속도 감소 (공식 매뉴얼 추가)
- **Global Pin**: 시뮬레이션 중 포인트의 글로벌 좌표 고정 (공식 매뉴얼 추가)

### 활용 예
- 매달린 캐릭터: 손 포인트의 Local Stiffness를 매우 높여 봉을 놓치지 않게
- 손에 든 무기: 무기 Rigid Body의 Local Damping을 낮춰 자연스러운 흔들림

## 3. 단순 사용 예 — 캐릭터가 쓰러지기

1. 짧은 키프레임 2개로 서있는 포즈 만들기
2. AutoPhysics ON
3. Ragdoll ON → 슬라이더 100
4. 캐릭터가 그 자리에서 풀어져 무너짐
5. 포즈 변경 시 그에 맞춰 무너지는 방향 달라짐

## 4. 충돌 사용 예 — 큐브가 캐릭터를 침

1. Commands → Add Cube → 새 레이어
2. 키프레임으로 큐브를 프레임 0~20 사이에 캐릭터로 향해 이동
3. **Mesh Mode** → 큐브 선택 → Commands → Collision → **Add Box**
4. 큐브 속도를 조절하려면 마지막 프레임 가까이에 **추가 키프레임** 삽입 (Bezier 감속 방지)
5. 충돌 인터벌 선택 → Physics Settings → Work on Interval ON
6. AutoPhysics ON → Ragdoll ON
7. 큐브가 캐릭터를 강타 → 캐릭터가 날아감
8. 큐브 속도가 빠를수록(프레임 사이 거리가 멀수록) 더 멀리 날아감

이 패턴을 응용해 펀치/킥/검 충돌을 처리할 수 있음.

## 5. 캐릭터 ↔ 캐릭터 상호작용 (펀치 반응)

기본 사용 예:
1. 공격 캐릭터 + 펀치 애니메이션 준비
2. 두 번째 캐릭터(반응 캐릭터)를 별도 씬에서 리깅 후 File → Import → Import Scene to Current
3. **두 캐릭터 모두 리그 최신 상태**여야 함
4. 펀치 컨택트 직전 프레임에서 두 번째 캐릭터에 키 추가
5. 마지막 프레임에도 키 추가 (래그돌 후 안정화 자리)
6. 두 번째 캐릭터의 모든 프레임 선택 (펀치 직전부터)
7. Physics Settings → Work on Interval ON → Ragdoll ON
8. **두 번째 캐릭터의 Center of Mass만 선택** (그래야 두 번째 캐릭터에만 물리 적용)
9. 인터폴레이션 프레임이 없으면 미리 생성 후 **Fixed Interpolation**
10. Snap to Physics → 두 번째 캐릭터가 펀치에 반응

### 핵심 팁
- Ghost Offset 비활성으로 더 잘 보이게
- 한 씬에 두 캐릭터일 때 Track명 우클릭으로 이름 구분
- 키프레임이 키프레임 모드에서 자꾸 리셋되면 키프레임 위에 있는지 확인

## 6. Pin Collision (매달리기)

봉/난간/링 등을 잡는 동작용. Surface Collision과 다른 종류.

### 절차
1. 봉(예: 실린더) 메시 추가 → 위치 조정
2. **Mesh Mode** → 봉 선택 → Commands → Collision → **Add Capsule** (또는 Box)
3. Object Properties → Capsule Collision → 크기/회전 조정
4. **Collision Material → Surface가 아닌 `Pin`으로 변경** ★ 핵심
5. 캐릭터의 손(또는 잡을 부위)이 봉 가까이 가면 자동으로 fulcrum으로 인식

### 시각 표시
- Surface와 동일하게 초록 외곽선
- 손이 잡으면 타임라인에 초록 줄, 한 손만이면 노랑

### 조정
- Object Properties → Fulcrum Point → Collision Radius / Max Speed (Surface와 같은 파라미터)
- 매달려 있는 동안 안정성 위해 **Compensation Motion + Secondary Motion** 조합 권장

### 활용 예
- 봉/링/난간 매달리기
- 나뭇가지 잡기
- 두 캐릭터 손잡기 (한쪽 손에 Pin Collision 적용)
- 무빙 오브젝트 잡기 (체인/스윙)

## 7. Ragdoll + Pin 결합

매달려 있는 캐릭터가 풀어지는 동작:
1. Pin Collision으로 봉 잡기 설정
2. 캐릭터 포즈 키프레임 작성
3. Ragdoll 켜기 → 캐릭터가 손은 봉을 잡고 몸은 풀어짐
4. Local Stiffness를 손 포인트에서만 매우 높게 설정 → 손 안 놓침

## 8. Proto_NAVI 적용 시사점

### Hit Reaction 보강
- 현재 UHR(Ultimate Hit Reaction)을 사용 중이지만, **시그니처 사망 모션**이나 **특수 처형 반응** 같은 것은 Cascadeur 래그돌로 사전 제작 후 FBX 익스포트해 가져올 수 있음
- Per-Point Ragdoll로 부위별 강도 조정 가능 → 머리는 풀고 다리는 유지하는 식의 디테일

### Boss 무기 충돌 연출
- 거대 무기 충격 → 큐브 충돌 패턴으로 충격 방향 설정 → 래그돌 → 베이크 → UE5
- 시네마틱 처형 모션의 베이스 모션 제작에 적합

### 한계
- Cascadeur 래그돌은 **런타임 시뮬레이션이 아니고 사전 제작용** — UE5에서는 베이크된 일반 애니메이션으로 처리
- UE5의 PhysicsAsset 래그돌이 따로 있으므로, **사전 제작된 래그돌 모션은 "게임 안에서 사용할 시그니처 모션"** 용도로 한정

### 워크플로우 예
1. Cascadeur에서 보스 사망 모션 키프레임 5~6개 (피격 자세 → 무릎 꿇음 → 옆으로 쓰러짐)
2. Ragdoll 30 + Compensation Motion으로 자연스러움 추가
3. Snap → FBX export
4. UE5 import → AnimMontage로 사용
5. 사망 후 일정 시간 후 PhysicsAsset 래그돌로 전환
