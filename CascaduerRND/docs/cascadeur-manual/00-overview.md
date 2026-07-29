# Cascadeur Workflow (Cascadeur DCC 워크플로우)

## Summary

[coverage: high — 9 sources]

Proto_NAVI 외부 모션 제작·정리 파이프라인의 기준 도구로 채택된 **Cascadeur**의 종합 워크플로우 가이드. NotebookLM "Cascadeur Masterclass" 노트북에 수집된 39개 공식·커뮤니티 영상을 8개 주제별 매뉴얼(`docs/references/cascadeur/`)로 재합성하여 인덱싱한다. 다루는 영역은 다음과 같다:

1. **UI/네비게이션 기초** — Viewport, Timeline, AutoPosing, 키프레임/인터폴레이션
2. **캐릭터 리깅** — Quick Rigging Tool, 표준/비표준 스켈레톤, 무기 본 추가, Twist
3. **AutoPhysics** — Fulcrum Points, 5종 물리 필터, Collision Objects, Pipeline
4. **Ragdoll & Pin Collision** — 피격 반응, 매달리기, 캐릭터 상호작용
5. **애니메이션 제작** — Walk Cycle, Root Controller, Inbetweening 2025.2, Tangents, Finger Posing
6. **Mocap 정리/리타기팅** — Animation Unbaking, Retargeting, Mocap Cleanup Course 4편, Better Scene Linking, Twist 정리
7. **UE5 연동** — Mixamo→UE5 Locomotion 파이프라인, 양손 검 리깅, **UE5 Live Link 2024.3**
8. **Python 스크립팅** — API, Modify Methods, Add-on, VS Code 통합, 외부 모듈 설치

UE5 측 애니메이션 시스템(GASP Motion Matching, Chooser Table)과의 관계는 명확히 분리되어 있다. **Cascadeur는 모션을 제작·정리하는 외부 워크벤치**이며, 출력물(FBX 또는 Live Link 녹화 결과)은 UE5의 일반 Animation Sequence로 임포트되어 [animation-system](./animation-system.md)의 ChooserTable/PSD에 등록되는 흐름이다. 본 토픽은 그 "Cascadeur 측" 부분만 다룬다.

본 폴더는 `docs/references/`의 외부 기술 참조에 해당하므로 **상시 자동 참조 대상이 아니며**, Cascadeur 작업이 실제로 필요한 상황(예: Mocap 외주 정리, 신규 무기 모션 제작, 보스 시그니처 모션 작업)에서 명시적으로 참조한다.

---

## Philosophy

[coverage: high — 9 sources]

### 1. 모션 전용 워크벤치
Cascadeur는 모델링/스키닝 도구가 아니다. ZBrush가 스컬프트 전용이듯, **Cascadeur는 애니메이션 전용**이다. 모델·스킨·머터리얼은 Blender/Maya/외주에서 끝내고 Cascadeur는 본/포즈/물리만 다룬다. Proto_NAVI에서는 MetaHuman 캐릭터를 메인으로 사용하므로 메시·스킨 작업은 메타휴먼/MHC에서 진행하고, Cascadeur는 모션 가공 단계에서만 진입한다.

### 2. AI 보조 + 물리 보조
Cascadeur의 핵심 가치는 두 가지 자동화 시스템에 있다:
- **AutoPosing**: 일부 컨트롤러만 잡으면 나머지는 사내 모션캡처 DB로 학습된 AI가 자연스러운 포즈를 추론
- **AutoPhysics**: Fulcrum Point 기반 무게중심 보정 + 5종 물리 필터(Smooth Trajectory, Smooth Rotation, Compensation Motion, Secondary Motion, Separation of Motion)로 키프레임만으로 물리적으로 자연스러운 모션 생성

이 두 시스템 덕분에 **키프레임 5~10개로 게임 레디 액션을 제작**할 수 있어, 외주 의존도를 낮추고 인하우스 빠른 이터레이션이 가능해진다.

### 3. 출력물 호환성 우선
Cascadeur의 리그 컨트롤러 자체는 다른 DCC로 익스포트되지 않는다. 출력은 항상 **본 + 메시 + 애니메이션 FBX** 형태이며, 이 점이 UE5 ↔ Cascadeur 양방향 호환성을 보장한다. UE4/UE5 마네킹, Mixamo, MetaHuman, Character Creator, Ready Player Me, Rokoko Newton, Move.ai, Xsens 모든 표준 스켈레톤이 Quick Rigging Tool로 자동 인식된다.

### 4. 작업 흐름은 사양서 기반, 코드는 명시적 요청 시
본 토픽의 모든 매뉴얼은 **참조 문서**이며 직접 실행 가능한 코드/스크립트가 아니다. Cascadeur 작업이 실제 진행될 때 사용자가 명시적으로 요청한 범위 안에서 본 토픽을 참조하고, 필요 시 작업 보조 또는 직접 실행을 수행한다. (사용자 메모리: "프로젝트 코드"라는 단어 명시 시에만 실제 소스 수정)

### 5. UE5 측 시스템과의 경계
- **Cascadeur 책임**: 모션 제작, 클리닝, 무게감 표현, 무기 동기화, 양손 컨스트레인트
- **UE5 책임**: Animation Sequence 등록, IK Retargeter, Motion Matching DB 등록, ChooserTable 분기, AnimNotify, GAS Ability와의 결합
- **경계 침범 금지**: Cascadeur에서 만든 래그돌 시뮬레이션 결과는 "사전 제작된 시그니처 모션"용이고, 런타임 래그돌은 UE5 PhysicsAsset이 담당

---

## Architecture

[coverage: high — 9 sources]

### 폴더 구조

```
docs/references/cascadeur/
├── INDEX.md                          # 주제별 매뉴얼 인덱스 + 작업 상황별 우선 참조 가이드
├── 01-getting-started.md             # UI, Viewport, Timeline, AutoPosing 기초
├── 02-rigging-character-setup.md     # Quick Rigging, 비표준 매핑, Mirror, Twist 추가
├── 03-autophysics.md                 # Fulcrum, 5종 필터, Collision Objects
├── 04-ragdoll-pin-collision.md       # Ragdoll, Per-Point 설정, Pin Collision
├── 05-animation-creation.md          # Walk Cycle, Root Controller, Inbetweening 2025.2, Tangents
├── 06-mocap-cleanup-retargeting.md   # Unbaking, Retargeting, Cleanup Course, Scene Linking
├── 07-ue5-integration.md             # Mixamo→UE5, 양손 검, Live Link 2024.3
└── 08-python-scripting.md            # API, modify methods, Add-on, VS Code 통합
```

### 핵심 시스템 매핑

| Cascadeur 시스템 | 매뉴얼 위치 | UE5 측 대응 |
|------------------|------------|------------|
| Quick Rigging Tool | 02 | UE5 Skeleton Asset (자동 인식) |
| AutoPosing AI | 01, 03 | (UE5 측 대응 없음 — 작업 시 활용) |
| Fulcrum Points + AutoPhysics | 03 | Animation Sequence 베이크 결과로 흡수 |
| Animation Unbaking | 06 | (Mocap 정리 후 FBX export) |
| Retargeting (Pro) | 02 §10, 06 §2 | UE5 IK Retargeter (UE5 측은 별도 도구) |
| Constraint System (양손 잡기 등) | 07 §3~4 | UE5 Animation Sequence에 베이크된 결과 |
| Inbetweening 2025.2 | 05 §7 | (Cascadeur 전용 — 결과만 흡수) |
| Live Link Plugin | 07 §11 | Live Link Plugin (UE5 측), Live Link Pose 노드 |
| Python API | 08 | (외부 자동화 — UE5 EditorUtility와 별개) |
| Ragdoll Physics | 04 | UE5 PhysicsAsset (런타임 래그돌은 UE5 담당) |

### 표준 워크플로우 (Mocap → UE5)

```
[외부 소스]              [Cascadeur]                          [UE5]
Mixamo / 외주 Mocap   →  1. Import + Rig                  →   FBX Import
                          (Quick Rigging Tool)                  ↓
                         2. Unbaking + Fulcrum 검증            Animation Sequence
                         3. Cleanup (Twist, 슬라이딩)            ↓
                         4. Edit / Polish                      ChooserTable / PSD 등록
                         5. AutoPhysics 패스                    ↓
                         6. FBX Export                         Motion Matching DB
                          또는
                          Live Link 실시간 → 즉시 녹화
```

### 워크플로우 단축 경로 (Live Link)

```
Cascadeur (작업 중)
   ↕ Message Bus (Live Link)
UE5 Editor
   - Skeleton Preview (실시간 포즈 동기화)
   - Animation Blueprint Live Link Pose 노드 (Play 모드 동기화)
   - Create Asset → Animation Current Pose → Record (즉시 Animation Sequence 생성)
```

이 경로는 FBX export/import 라운드트립을 제거하여 모션 이터레이션 시간을 대폭 단축한다.

### Reimport Hot Reload 파이프라인 ★ (Proto_NAVI 채택, 2026-04-11 검증)

Live Link보다 더 견고한 in-place 이터레이션 경로. UELLMToolkit `asset_import reimport` 명령으로 디스크 경유 갱신을 활용한다.

```
[1회 셋업]
UE5 → SKM export → D:/CascadeurTest/Ho_Body_Final.fbx
   ./Scripts/ue-tool.sh call asset_import \
     '{"operation":"export","asset_path":"/Game/.../SKM_Ho_Body_Final","output_path":"D:/CascadeurTest/Ho_Body_Final.fbx"}'

Cascadeur 임포트 + Quick Rigging + 무기 매핑 → Base Pose 씬 저장

[작업 사이클 — N회 반복]
1. Cascadeur 작업 → 같은 FBX 경로로 export (덮어쓰기)
2. UE5 reimport (한 줄):
   ./Scripts/ue-tool.sh call asset_import \
     '{"operation":"reimport","asset_path":"/Game/CascadeurTest/Ho_Walk"}'
3. Persona 열어둔 상태로 즉시 Hot Reload (별도 조작 불필요)
```

핵심 장점:
- **참조 무결성**: ChooserTable, AnimMontage, BehaviorTree 등 다른 자산이 참조 중이어도 끊기지 않음
- **에디터 안정성**: Live Link처럼 네트워크 의존 없음, 큰 씬 부담 없음
- **Hot Reload**: Persona가 열려 있어도 reimport 즉시 갱신
- **명시적 갱신 시점**: 사용자가 의도한 시점에만 동기화 (Live Link는 무의식적 변경 위험)

자세한 검증 결과: [develop-history/2026-04-11_cascadeur-metahuman-pipeline-verified.md](../../develop-history/2026-04-11_cascadeur-metahuman-pipeline-verified.md)

### Proto_NAVI 작업 상황별 매뉴얼 우선순위

| 작업 상황 | 우선 참조 매뉴얼 |
|----------|----------------|
| Mocap 외주 정리 → UE5 임포트 | 06 → 07 |
| Hero/Boss 신규 공격 모션 제작 | 02 → 05 → 03 → 07 |
| 무기(검/액스) 애니메이션 작업 | 02 → 07 |
| 적 피격/래그돌 연출 | 04 → 03 |
| MetaHuman/UE5 캐릭터 직접 임포트 | 02 → 07 |
| 워킹/러닝 등 로코모션 베이스 | 05 → 07 |
| 리타기팅 (다른 스켈레톤 → Proto_NAVI) | 02 → 06 |
| 빠른 이터레이션 (실시간 동기화) | 07 §11 (Live Link) |
| 외주 Mocap 다수 일괄 처리 자동화 | 08 → 06 |
| Mocap Twist/팔꿈치 점프 정리 | 06 §6.6 |
| 여러 캐릭터 시퀀스 작업 | 06 §6.5 (Scene Linking) |

---

## Current State

[coverage: medium — 2 sources]

### 자료 수집 상태

- **NotebookLM 노트북**: `f5139b55-2408-4573-b435-a9b6694aa690` (Cascadeur Masterclass)
- **수집 영상 수**: 39개 (24개 1차 수집 + 15개 추가 수집, 2026-04-11)
- **합성된 매뉴얼 수**: 8개 (INDEX 1 + 주제별 매뉴얼 7)
- **Cascadeur 버전 기준**: 영상 시점 혼재 — 2024.2 (Better Scene Linking), 2024.3 (Live Link), 2024.12 (Python `fit_animation_size_by_layers`), 2025.2 (Inbetweening, Tangents), 2025.3 (Inbetweening 통합)

### Proto_NAVI 통합 상태

- **현재 단계**: 참조 자료 인덱싱 완료. 실제 Cascadeur 워크플로우를 Proto_NAVI 프로덕션에 통합한 시점은 아직 없음
- **진행 가능 영역** (사용자 명시 요청 시):
  - 외주 Mocap 받았을 때 정리·리타기팅 보조
  - 신규 무기 모션 작업 시 리깅·컨스트레인트 가이드
  - 보스 시그니처 모션 제작 시 AutoPhysics 파라미터 안내
  - Live Link 셋업 보조 (UE5 측은 [animation-system](./animation-system.md) 참조)

### Cascadeur 라이선스 의존 기능

| 기능 | 라이선스 |
|------|---------|
| AutoPosing (전신) | Indie+ |
| AutoPosing for Fingers | **Pro 전용** |
| Animation Retargeting | **Pro 전용** |
| Scene Linking | **Pro 전용** |
| 기본 키프레임/AutoPhysics | Indie+ |
| Python API | 모든 라이선스 |
| Live Link | **Indie+** (공식 매뉴얼 기준 수정 — 무료 버전 불가) |

Pro 기능 의존 작업(특히 리타기팅, 손가락 자동 포징)은 라이선스 보유 여부 확인 필요.
Live Link는 2026.1부터 전용 플러그인 설치 필수 (UE 5.5~5.7).

---

## Key Decisions

[coverage: high — 9 sources]

### 1. NotebookLM → 매뉴얼 합성 채택
원본 영상 39개를 그대로 두지 않고 주제별 8개 매뉴얼로 재합성한 이유:
- 영상은 검색·참조에 부적합 (자막 텍스트만 추출되며 정보 밀도가 낮음)
- 동일 기능이 여러 영상에 분산되어 있어 단일 영상으로는 전체 그림을 얻기 어려움
- Markdown 매뉴얼은 위키 컴파일러로 자동 인덱싱 가능
- 옵션 B(원문 + 정리 합성)를 선택하여 충실성과 가독성 동시 확보

### 2. 주제 분류 7 + 1
원본 NotebookLM 분류와 다르게 Proto_NAVI 작업 흐름 기준 7개 주제 + Python 스크립팅 1개로 분할:
- UI/Viewport는 1개로 통합 (Timeline, Viewport Customise, Hiding Objects, Gribkov Viewport)
- Mocap 관련은 6개 영상이 한 매뉴얼로 통합 (Cleanup Course 4편 + Vegillito 2편 + Rokoko + Unbaking + Retargeting + Scene Linking)
- UE5 연동은 별도 분리 (가장 자주 쓸 영역이므로 우선순위 ★최상)
- Python은 별도 분리 (자동화 영역, 사용 시점이 다름)

### 3. References 폴더 배치
`docs/references/cascadeur/`에 배치한 이유:
- CLAUDE.md 규칙: `docs/references/`는 **상시 자동 참조 대상 아님**
- 외부 기술 참조이며 명시적 요청 시에만 열람
- 위키 인덱싱은 별도로 진행 (본 토픽 생성)

### 4. 토픽 분리 vs animation-system 통합 — 둘 다 채택
사용자 결정에 따라:
- **신규 토픽 `cascadeur-workflow` 생성** (본 문서) — 검색 시 "cascadeur" 키워드로 명확히 매칭
- **`animation-system` 토픽에 cross-reference 추가** — UE5 애니메이션 작업 시에도 외부 모션 제작 경로 인지

이 이중 등록은 사용자가 두 가지 진입점 모두에서 본 자료를 발견할 수 있게 한다.

### 5. Live Link를 권장도 ★★★★로 평가
07 §11에서 Live Link 통합을 강력 권장. 이유:
- FBX export/import 라운드트립 제거 → 모션 이터레이션 시간 대폭 단축
- 메탈휴먼 비례/스케일 호환을 즉시 검증 가능
- 시네마틱 시퀀스 작업과 직접 연계 가능
- 단점(MM DB 등록은 별도, 큰 씬에서 성능 부담)이 작음

### 6. Python 자동화는 외주 처리 시점에 도입
08 매뉴얼에 Proto_NAVI 활용 시나리오 명시:
- 외주 Mocap 일괄 처리 (50~100 파일 단위)
- 무기 본 표준화 Add-on
- 무기 Mass 카탈로그 자동 적용
- 리타기팅 일괄 처리

이런 작업이 실제로 발생할 때 도입 시점 결정.

### 7. 옵션 B (원문 + 정리) 형식 채택
사용자 결정에 따라 단순 원문 보관이 아니라 영상 내용을 매뉴얼 형태로 재구성. 시간 비용은 들지만 검색·참조 가치가 훨씬 높음.

---

## Open Issues

[coverage: medium — 2 sources]

### 1. Cascadeur 라이선스 미확정
Proto_NAVI 팀이 Cascadeur Pro 라이선스를 확보했는지 미확인 상태. Pro 전용 기능(Retargeting, Scene Linking, Finger AutoPosing) 의존 워크플로우 도입 전 확인 필요.

### 2. UE5 Live Link 셋업 미검증
07 §11에 셋업 절차는 정리했으나 Proto_NAVI 환경(UE 5.7.1 + MetaHuman 스켈레톤)에서 실제 셋업·동작 검증은 미진행. 첫 시도 시 추가 트러블슈팅 가능성.

### 3. MetaHuman ↔ Cascadeur 호환성 ✅ **검증 완료 (2026-04-11)**
- ✅ Quick Rigging Tool 자동 인식 — "Character fully recognized" (358본 SK_Ho_Body_Final)
- ✅ Local Scale 약 192cm (9등신) — AutoPhysics 정상 동작
- ✅ ControlRig 정보는 Cascadeur로 가져가지 않음 (의도된 동작)
- ✅ AutoPosing AI / AutoPhysics 5종 필터 / Center of Mass / Fulcrum 모두 정상
- ✅ Round-trip FBX (Cascadeur → UE5) 358본 보존, AnimSequence 생성 정상
- ✅ **Reimport Hot Reload 검증** — Persona 열어둔 상태로도 갱신 (§ Architecture 신규 섹션 참조)
- 자세한 결과: [develop-history/2026-04-11_cascadeur-metahuman-pipeline-verified.md](../../develop-history/2026-04-11_cascadeur-metahuman-pipeline-verified.md)

### 4. Motion Matching DB 등록 자동화 부재
Cascadeur에서 만든 Animation Sequence를 UE5 측 Motion Matching DB(PoseSearchDB), ChooserTable, Combat Locomotion 시스템에 등록하는 과정은 본 토픽 범위 밖이며 수동 작업. 향후 표준 절차 문서화 필요 ([combat-locomotion-system](./combat-locomotion-system.md), [animation-system](./animation-system.md) 참조).

### 5. 영상 시점 혼재로 인한 버전 차이
수집된 39개 영상은 Cascadeur 2024.2 ~ 2025.3에 걸쳐 있어 일부 절차/UI가 최신 버전과 차이 가능. 특히:
- Inbetweening은 2025.2와 2025.3에서 동작 방식이 달라짐 (실시간 통합)
- Python API는 2024.12에서 `fit_animation_size_by_layers` 추가
- 의심되는 절차는 Cascadeur 공식 Discord/문서 재확인 권장

### 6. 외주 Mocap 일괄 처리 Add-on 미작성
08 매뉴얼에 시나리오만 정의되어 있고 실제 Add-on 코드는 없음. Proto_NAVI에서 외주 Mocap이 다수 발생하는 시점에 작성 필요.

### 7. Cascadeur 자체 한계 인지
- **스키닝 불가**: 메시 스킨 작업은 항상 외부 DCC 필요
- **Cascadeur 리그 컨트롤러 비호환**: Cascadeur 안에서만 사용, 외부로 익스포트 안 됨
- **캐릭터 ↔ 캐릭터 충돌 미지원**: Pin Collision은 fulcrum 단위만, 메시 충돌 아님
- 본 한계들은 작업 분담 시 항상 인지

---

## Sources

[coverage: high — 9 sources]

| 원본 파일 | 유형 | 기여 |
|-----------|------|------|
| [INDEX.md](./INDEX.md) | 인덱스 | 39개 NotebookLM 소스 → 8개 매뉴얼 매핑, 작업 상황별 우선 참조 가이드 |
| [01-getting-started.md](./01-getting-started.md) | 매뉴얼 | UI, Viewport, Timeline 단축키, AutoPosing 기초, Inbetweening, Blender→Cascadeur 마이그레이션, Hiding Objects |
| [02-rigging-character-setup.md](./02-rigging-character-setup.md) | 매뉴얼 | Quick Rigging Tool, 표준/비표준 스켈레톤 매핑, Mirror, 무기 본 추가, Twist 추가, Rigid Body 조정 |
| [03-autophysics.md](./03-autophysics.md) | 매뉴얼 | Fulcrum Points 시스템, 5종 물리 필터, Collision Objects, Physics Pipeline, Separation of Motion |
| [04-ragdoll-pin-collision.md](./04-ragdoll-pin-collision.md) | 매뉴얼 | Ragdoll 기본/Per-Point, 캐릭터 충돌, Pin Collision (매달리기), Proto_NAVI 적용 시사점 |
| [05-animation-creation.md](./05-animation-creation.md) | 매뉴얼 | Walk Cycle 전체 절차, Root Controller, Inbetweening 2025.2 (Style/자동 fulcrum), Tangents 2025.2, Finger Posing, Interval Edit Mode |
| [06-mocap-cleanup-retargeting.md](./06-mocap-cleanup-retargeting.md) | 매뉴얼 | Animation Unbaking 3단계, Retargeting, Rokoko/Vegillito 워크플로우, Mocap Cleanup Course 4편, Better Scene Linking, Limb Twist 정리 |
| [07-ue5-integration.md](./07-ue5-integration.md) | 매뉴얼 | Mixamo→UE5 Locomotion (In-Place 변환), 양손 검 리깅, **UE5 Live Link 2024.3** 셋업 (Preview/Play/Record), Proto_NAVI 적용 체크리스트 |
| [08-python-scripting.md](./08-python-scripting.md) | 매뉴얼 | Python API, Modify Methods, Add-on 개발, VS Code 통합, 외부 모듈 설치, Proto_NAVI 자동화 시나리오 |

### NotebookLM 원본 영상 매핑 (39개)

본 매뉴얼들이 합성한 NotebookLM 영상 소스 목록은 [INDEX.md](./INDEX.md)의 "원본 소스 매핑" 섹션 참조.

### 관련 토픽
- [animation-system](./animation-system.md) — UE5 측 GASP Motion Matching, Chooser Table 시스템
- [combat-locomotion-system](./combat-locomotion-system.md) — Cascadeur로 만든 로코모션이 등록되는 UE5 측 시스템
- [hit-reaction-system](./hit-reaction-system.md) — Cascadeur Ragdoll로 사전 제작 가능한 시그니처 피격 모션의 런타임 시스템
- [weapon-montage-trail](./weapon-montage-trail.md) — Cascadeur로 작업한 무기 몽타주의 UE5 측 활용
