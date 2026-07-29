---
title: Cascadeur Manual Index
source: NotebookLM "Cascadeur Masterclass: AutoPhysics, Walk Cycles, and Weapon Rigging"
notebook_url: https://notebooklm.google.com/notebook/f5139b55-2408-4573-b435-a9b6694aa690
created: 2026-04-11
last_updated: 2026-04-11 (39 sources)
total_sources: 39
---

# Cascadeur 매뉴얼 인덱스

NotebookLM에 수집된 39개 Cascadeur 공식/커뮤니티 튜토리얼 영상을 주제별 매뉴얼로 재정리한 문서 모음. Proto_NAVI의 UE5 애니메이션 파이프라인 보조용 참고 자료.

## 사용 원칙

- 본 폴더는 `docs/references/`의 외부 기술 참조에 해당 → **상시 자동 참조 대상 아님**
- Cascadeur로 애니메이션 작업이 필요한 상황(예: Mocap 정리, UE5 리타기팅, 무기 애니메이션 제작)에서 명시적으로 참조
- 위키 인덱싱 후에는 `wiki/INDEX.md`의 `cascadeur-workflow` 토픽을 통해 자동 검색됨

## 매뉴얼 목록

| # | 주제 | 파일 | UE5 연관도 | 핵심 키워드 |
|---|------|------|-----------|------------|
| 01 | 시작하기/UI/Viewport | [01-getting-started.md](./01-getting-started.md) | 낮음 | UI, Viewport, Timeline 단축키, AutoPosing, Hiding Objects |
| 02 | 캐릭터 리깅 | [02-rigging-character-setup.md](./02-rigging-character-setup.md) | **높음** | Quick Rigging, Joint, T-pose, Local Scale, Mirror, Twists |
| 03 | AutoPhysics | [03-autophysics.md](./03-autophysics.md) | 중간 | Fulcrum Points, Sliders, Smooth Trajectory, Compensation, Collision |
| 04 | 래그돌 & 핀 충돌 | [04-ragdoll-pin-collision.md](./04-ragdoll-pin-collision.md) | 중간 | Ragdoll, Pin Collision, 캐릭터 상호작용, 매달리기 |
| 05 | 애니메이션 제작 | [05-animation-creation.md](./05-animation-creation.md) | 중간 | Walk Cycle, Root Controller, Inbetweening 2025.2, Tangents, Finger Posing |
| 06 | Mocap 정리/리타기팅 | [06-mocap-cleanup-retargeting.md](./06-mocap-cleanup-retargeting.md) | **높음** | Unbaking, Retargeting, Scene Linking, Twist 정리, Splitting |
| 07 | UE5 연동 | [07-ue5-integration.md](./07-ue5-integration.md) | **최상** | Locomotion, FBX export, Two-handed Sword, **Live Link 2024.3** |
| 08 | Python 스크립팅 | [08-python-scripting.md](./08-python-scripting.md) | 중간 | API, modify methods, Add-on, VS Code 통합, 외부 모듈 |

## 원본 소스 매핑 (39개)

### 01-getting-started
- Get Started in Cascadeur | Your First Animation Tutorial
- How to Use Control Picker
- How To Jump From Blender To Cascadeur
- Combining Inbetweening with Classic Interpolation in 2025.3 (일부)
- **Cascadeur UI - Timeline Explained** ★ NEW
- **How to Customise the Viewport** ★ NEW
- **Viewport in Cascadeur Explained by Gribkov** ★ NEW
- **Hiding Objects in Cascadeur** ★ NEW

### 02-rigging-character-setup
- Character Rigging in Cascadeur | A Complete Guide
- Setting Up the Character for Animation Import and Retargeting

### 03-autophysics
- Cascadeur - AutoPhysics Sliders | Simplified Workflow
- Physics Pipeline | Everything You Need to Know about AutoPhysics
- Cascadeur - All You Need to Know about Fulcrum Points
- Cascadeur AutoPhysics | Interact with Environment
- Separation of Motion | Cascadeur AutoPhysics Update

### 04-ragdoll-pin-collision
- Using Ragdoll Physics in Cascadeur
- Character Interaction Using Ragdoll in Cascadeur
- Using Pin Collision to Create Swinging Animation

### 05-animation-creation
- Creating a Walk Cycle in Cascadeur [UPDATED]
- Creating a Root Controller in Cascadeur
- Combining Inbetweening with Classic Interpolation in 2025.3
- Posing Fingers in Cascadeur | AutoPosing for Fingers
- **How to Use Inbetweening in Cascadeur 2025.2** ★ NEW
- **Tangents and Trajectories in Cascadeur 2025.2** ★ NEW

### 06-mocap-cleanup-retargeting
- Cascadeur - Animation Unbaking | Mocap Cleanup
- Animation Retargeting in Cascadeur
- Rokoko Mocap | Cleanup and Editing in Cascadeur
- Mocap Cleanup in Cascadeur by Vegillito Can Studio Part 01
- Mocap Editing in Cascadeur by Vegillito Can Studio Part 02
- **Best Tools for Mocap Cleanup | Mocap Cleanup Course** ★ NEW
- **Working with Keys, Tracks and Interpolation | Mocap Cleanup Course** ★ NEW
- **Splitting Longer Mocap Animations into Segments | Mocap Cleanup Course** ★ NEW
- **Fixing Limb Direction Controllers and Twists | Mocap Cleanup Course** ★ NEW
- **Better Scene Linking in Cascadeur 2024.2** ★ NEW

### 07-ue5-integration
- Getting Locomotion Animations Ready for UE5 in Cascadeur
- Working with Weapons | Two Handed Swords
- (참조: Setting Up the Character — 리타기팅 부분)
- **UE5 Live Link | Cascadeur 2024.3** ★ NEW

### 08-python-scripting (신규)
- **Introduction to scripting in Cascadeur with Python** ★ NEW
- **Animate with Python in Cascadeur - [modify methods]** ★ NEW
- **5 Tips for creating Cascadeur add-ons** ★ NEW

## Proto_NAVI 작업 시 우선 참조 가이드

| 작업 상황 | 우선 참조 매뉴얼 |
|----------|-----------------|
| Mocap 데이터(외주/Mixamo)를 받아 UE5에 넣기 전 정리 | 06 → 07 |
| Hero/Boss용 신규 공격 모션 제작 | 02 → 05 → 03 → 07 |
| 무기(검/액스) 애니메이션 작업 | 02 → 07 |
| 적 피격/래그돌 연출 | 04 → 03 |
| MetaHuman/UE5 캐릭터 직접 임포트 | 02 → 07 |
| 워킹/러닝 등 로코모션 베이스 제작 | 05 → 07 |
| 리타기팅(다른 스켈레톤 → Proto_NAVI 캐릭터) | 02 → 06 |
| **빠른 이터레이션 (Cascadeur ↔ UE5 실시간)** | **07 §11 (Live Link)** |
| **외주 Mocap 다수 일괄 처리 자동화** | **08 → 06** |
| Mocap 트위스트/팔꿈치 점프 정리 | 06 §6.6 |
| 여러 캐릭터 시퀀스 작업 | 06 §6.5 (Scene Linking) |

## 변경 이력

| 날짜 | 변경 내용 |
|------|----------|
| 2026-04-11 | 최초 작성 (24개 소스 → 7개 매뉴얼) |
| 2026-04-11 | 15개 소스 추가 → 39개. 매뉴얼 5개 보강 + 신규 매뉴얼 08 (Python) 추가 |
