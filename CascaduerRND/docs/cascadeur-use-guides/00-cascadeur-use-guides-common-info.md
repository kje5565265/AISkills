# 00. Cascadeur 실전 가이드 공통 정보

> 대상 문서: `docs/animation/cascadeur-use-guides/` 아래의 실전 사용 가이드  
> 목적: 애니메이터와 Codex가 Cascadeur 작업을 시작하기 전에 반드시 공유해야 하는 공통 전제와 문서 진입 순서를 정리한다.

---

## 1. 문서 색인

| 순서  | 문서                                                                                        | 역할                                                                               | 먼저 읽는 상황                           |
| --- | ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- | ---------------------------------- |
| 00  | [Cascadeur 실전 가이드 공통 정보](./00-cascadeur-use-guides-common-info.md)                        | 전체 공통 전제, Ho 기준 씬, 로컬 경로, 임시 스크립트 정책, 문서 색인                                      | Cascadeur 작업을 시작하기 전 항상 먼저 확인      |
| 01  | [UE AnimSequence를 Cascadeur 작업 씬으로 만들기](./01-ue-animsequence-to-cascadeur-scene-guide.md) | UE의 기존 `AnimSequence`를 FBX로 export한 뒤 Ho 기준 `.casc` 복사본에 붙여 Cascadeur 작업 파일을 만든다 | 기존 UE 애니메이션을 Cascadeur에서 수정하려는 경우  |
| 02  | [Cascadeur 씬을 UE AnimSequence로 만들기](./02-cascadeur-scene-to-ue-animsequence-guide.md)     | Cascadeur 작업 `.casc`를 root motion bake와 FBX export를 거쳐 UE `AnimSequence`로 임포트한다  | Cascadeur에서 만든 결과를 UE에 넣으려는 경우     |
| 03  | [UE AnimSequence 분석 메타데이터 생성](./03-ue-animsequence-motion-analysis-guide.md)              | UE `AnimSequence`를 샘플링해 PoseDatabase 자동생산용 motion analysis JSON을 만든다             | 포즈 후보 선택, 궤적 분석, R&D 메타데이터가 필요한 경우 |

빠른 선택:

- UE에 있는 애니메이션을 Cascadeur로 가져가 수정하려면 `01`을 읽는다.
- Cascadeur에서 끝낸 애니메이션을 UE로 가져오려면 `02`를 읽는다.
- Cascadeur 씬을 만들지 않고 UE 애니메이션 움직임만 분석하려면 `03`을 읽는다.
- 로컬 경로, Ho 기준 씬, 임시 스크립트 위치가 헷갈리면 이 `00` 문서로 돌아온다.

---

## 2. Ho 작업 기준 Cascadeur 씬

Ho 캐릭터 작업은 이미 리깅된 Ho Base Pose `.casc` 파일을 기준으로 한다.

이 파일은 현재 프로젝트에서 사용하는 Ho MetaHuman FBX를 Cascadeur에서 정상적으로 로드하고 리깅한 기준 씬이다.

따라서 Ho 애니메이션을 Cascadeur에서 새로 만들거나, UE `AnimSequence`를 Cascadeur로 가져와 수정할 때는 이 `.casc`를 기반으로 작업해야 한다.

중요:

- 이 파일을 단순 Base Pose가 아니라 리깅 기준 씬으로 취급한다.
- 빈 Cascadeur 씬에서 시작하지 않는다.
- 다른 FBX를 새로 import해서 리깅부터 다시 시작하지 않는다.
- UE AnimSequence를 FBX로 export해서 가져오는 경우에도 최종적으로는 이 `.casc` 복사본 위에 애니메이션을 import한다.

---

## 3. UE AnimSequence에서 FBX를 뽑는 이유

`UE AnimSequence -> Cascadeur` 작업에서는 UE의 기존 애니메이션 본 움직임을 Cascadeur로 가져오기 위해 FBX export 단계가 필요하다.

다만 Ho 캐릭터의 리깅 기준 자체는 이미 `Ho_BasePose_Final_002.casc`에 들어 있다.

즉 작업 의미는 다음과 같다.

```text
이미 리깅된 Ho Base Pose .casc
  + UE AnimSequence에서 export한 FBX 애니메이션
  -> Cascadeur에서 수정 가능한 작업 씬
```

FBX export는 리깅 기준 파일을 새로 만드는 단계가 아니라, 기존 UE 애니메이션 키를 가져오기 위한 입력 파일을 만드는 단계다.

---

## 4. 로컬 경로는 AGENTS.local.md에서 읽는다

Cascadeur 관련 가이드는 개인 PC의 실제 경로를 문서 본문에 직접 고정하지 않는다. Codex는 작업 시작 시 프로젝트 루트의 `AGENTS.local.md`를 확인하고, 아래 로컬 경로 키가 있으면 그 값을 사용한다.

```text
HO_BASE_POSE_CASC_PATH
Ho 작업 기준 Base Pose .casc 파일

CASCADEUR_EXE
Cascadeur 실행 파일

UE_FBX_DIR
UE에서 export한 FBX를 저장하는 폴더

CASCADEUR_CASC_OUTPUT_DIR
Cascadeur .casc 작업 결과물을 저장하는 폴더

CASCADEUR_FBX_DIR
Cascadeur에서 export한 FBX를 저장하는 폴더

UE_SEQUENCE_TRAJECTORY_DIR
UE AnimSequence에서 추출한 trajectory / motion analysis JSON을 저장하는 폴더
```

작업자의 `AGENTS.local.md` 예:

```md
## Cascadeur 로컬 경로

- `HO_BASE_POSE_CASC_PATH`: `<작업자 PC의 Ho Base Pose .casc 파일>`
- `CASCADEUR_EXE`: `<작업자 PC의 Cascadeur 실행 파일>`
- `UE_FBX_DIR`: `<작업자 PC의 UE FBX 출력 폴더>`
- `CASCADEUR_CASC_OUTPUT_DIR`: `<작업자 PC의 Cascadeur casc 결과 폴더>`
- `CASCADEUR_FBX_DIR`: `<작업자 PC의 Cascadeur FBX 출력 폴더>`
- `UE_SEQUENCE_TRAJECTORY_DIR`: `<작업자 PC의 UE AnimSequence trajectory 분석 결과 폴더>`
```

Codex 작업 규칙:

1. `AGENTS.local.md`에 위 6개 경로가 모두 있으면 그 경로를 사용한다.
2. 경로가 없거나 파일이 없으면 작업자에게 필요한 경로를 질문한다.
3. 작업자가 경로를 알려주면 `AGENTS.local.md`에 저장한 뒤 이후 작업에서 재사용한다.
4. 팀 공유 문서에는 개인 PC의 실제 절대 경로를 쓰지 않고 `<HO_BASE_POSE_CASC_PATH>`, `<CASCADEUR_EXE>`, `<UE_FBX_DIR>`, `<CASCADEUR_CASC_OUTPUT_DIR>`, `<CASCADEUR_FBX_DIR>`, `<UE_SEQUENCE_TRAJECTORY_DIR>` 자리표시자를 사용한다.

---

## 5. Codex / AI 임시 스크립트 위치

Codex가 시스템상 필요한 임시 Cascadeur Python 진단 / 실험 / 1회성 접근 스크립트를 만들 때는 아래 폴더에 둔다.

```text
Local/Scripts/
```

이 폴더는 git ignore 정책상 `README.md`만 공유하고, 내부 임시 스크립트는 커밋하지 않는다.

현재 `.gitignore` 정책:

```gitignore
!Local/Scripts/
Local/Scripts/*
!Local/Scripts/README.md
```

용도:

- Cascadeur API 확인
- 특정 `.casc` 구조 진단
- 한 번만 실행할 변환 / 검증 스크립트
- 실패 가능성이 높은 R&D 접근

공유 대상으로 승격할 만한 스크립트는 `Local/`에 계속 두지 않고, 검증 후 아래 공용 폴더로 옮긴다.

```text
Scripts/Cascadeur/Automation/
```

---

## 6. 공유하는 것과 공유하지 않는 것

공유하는 것:

| 종류 | 위치 |
|------|------|
| 실전 가이드 | `docs/animation/cascadeur-use-guides/` |
| 검증된 공용 자동화 | `Scripts/Cascadeur/Automation/` |
| Cascadeur 메뉴 add-on | `Scripts/Cascadeur/proto_navi/` |

공유하지 않는 것:

| 종류 | 이유 |
|------|------|
| `Automation/Local/` 안의 임시 스크립트 | PC별 실험 / 진단용 |
| `pending_import.json` 실제 파일 | PC별 경로 포함 |
| 중간 FBX | 재생성 가능하고 용량이 큼 |
| 로컬 실행 로그 | PC별 실행 결과 |
| 개인 PC 절대 경로가 박힌 PowerShell / Python | 다른 PC에서 그대로 동작하지 않음 |

---

## 변경 이력

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-05-28 | 김재우 / Codex | Cascadeur 실전 가이드 공통 정보 문서 최초 작성. Ho 기준 `.casc` 파일과 AI 임시 스크립트 위치를 명시 |
| 2026-05-29 | 김재우 / Codex | Cascadeur 로컬 경로를 `AGENTS.local.md`에서 읽는 공통 규칙 추가 |
| 2026-06-01 | 김재우 / Codex | 문서 파일명 넘버링에 맞춰 공통 정보 안에 색인을 추가하고, `HO_BASE_POSE_CASC_PATH` / `CASCADEUR_EXE` 로컬 경로 키를 공통 규칙에 추가 |
