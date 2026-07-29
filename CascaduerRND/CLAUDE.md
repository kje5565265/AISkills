# CLAUDE.md

이 저장소는 Cascadeur 기반 애니메이션 자동화 R&D와 팀 공유용 저장소다. Codex와 Claude는 이 파일을 기준으로 작업한다.

## 저장소 구성 (로직·문서 전용)

이 폴더(`CascaduerRND/`)는 **로직·스크립트·문서만** 담는다. `.casc`, `.fbx`,
pose-rich JSON 같은 **실데이터는 여기에 두지 않는다**. 데이터가 필요한 작업은
아카이브 저장소를 읽어서 수행하고, 산출물은 이 저장소의 `Local/` 아래에 만든다.

- 이 폴더에 있는 것: `docs/`, `Scripts/`, `.claude/`, `CLAUDE.md`, `AGENTS.md`
- 이 폴더에 **없는** 것(아카이브에 있음): `Cascadeur_Animater/`, `Cascadeur_Auto_Result/`,
  `Cascadeur_PoseDatabase/`, `UE_Sequence_Trajectory/`, `UE_Sequence_Trajectory_Rich/`,
  `private_defaultFiles/`, `FBX_for_Cascader/`, `FBX_for_UE/`
- 아카이브 저장소의 절대경로는 `AGENTS.local.md`의 `ANIM_DATA_ROOT` 에 있다.
- 이 폴더는 상위 git 저장소(`AISkills`)의 하위 디렉터리다. LFS 규칙(`.gitattributes`)은
  **상위 저장소 루트**에 있으므로 이 폴더에 따로 만들지 않는다.

## R&D 트랙 (A / B 공존)

이 저장소는 같은 목표(Cascadeur 로코모션 자동 생산 → UE)를 **두 방식**으로 R&D한다. 작업 시작 시 **어느 트랙인지 먼저 확인**하고, 두 트랙을 하나의 제작 규칙으로 **섞지 않는다**(상대 트랙 문서는 근거 인용만). 상세·문서 분류 = `docs/cascadeur-rnd-tracks.md`.

- **트랙 A** — AI Inbetweening + 가이드포즈 (AutoPhysics 현재 보류). 방법론·도구 = `.claude/skills/`.
- **트랙 B** — AutoPhysics 물리생성. 단일 진실원 = `docs/cascadeur-rnd-records/cascadeur-solved-solutions-registry.md`.
- 각 R&D 문서 최상단 `> R&D 트랙: A|B|공유` 배너로 소속을 표시한다. `docs/Pose-rnd/`는 애니메이터 제공 자료(비 R&D)다.

## 솔루션 우선 / 재시도 금지 (최우선 원칙)

한번 해결한 시행착오는 재발시키지 않는다. 이 원칙은 다른 모든 작업 규칙보다 우선한다.

- 작업(특히 모션 생성·Cascadeur 스크립팅) 시작 전, 반드시 아래 검증 자산을 먼저 확인하고 그대로 사용한다.
  - 해결 솔루션 인덱스(단일 진실원): `docs/cascadeur-rnd-records/cascadeur-solved-solutions-registry.md`
  - 검증 스크립트 레시피: `docs/cascadeur-manual/09-python-verified-recipes.md`
  - 검증 규칙: `docs/cascadeur-rnd-records/cascadeur-rnd-success-notes.md` / 금지 접근: `docs/cascadeur-rnd-records/cascadeur-rnd-fail-notes.md` / 생성 가드: `docs/cascadeur-rnd/cascadeur-generation-mistake-guard.md`
- 이미 해결되어 등재된 문제를 추측-확인(guess-and-check)으로 다시 도출하지 않는다. 검증된 산출물/스크립트가 있으면 그것을 사용하거나, 작동하는 파일에서 정확히 읽어 이식한다. "일단 돌려보고 판단"은 등재된 솔루션이 없을 때만 허용한다.
- 새 문제를 해결하면 즉시 실행 가능한 repo 산출물로 영속화하고(휘발성 GUI 콘솔 스크립트로 두지 않는다 — 생성기 유실 사고 재발 방지), 솔루션 레지스트리에 1행 등재한다.
- **트랙 범위:** 이 원칙(레지스트리 기반)은 **트랙 B(물리생성) 거버넌스**다. 트랙 A는 자체 검증 규칙(`cascadeur-rnd-success-notes.md`/`cascadeur-rnd-fail-notes.md`/`cascadeur-generation-mistake-guard.md`)을 따른다. 트랙 구분 = `docs/cascadeur-rnd-tracks.md`.

## 저장소 루트 기준 경로

- 모든 공통 경로는 저장소 루트 기준 상대경로로 작성한다.
- 문서, 스크립트, 예제 명령에 개인 PC 절대경로를 새로 추가하지 않는다.
- 개인 PC마다 달라지는 실행 파일 경로, 외부 UE 프로젝트 경로, 개인 도구 경로만 `AGENTS.local.md`에 둔다.
- 저장소 내부 출력 경로는 `AGENTS.local.md`에 기록하지 않는다.

## 중요 폴더 정책

아래 데이터 폴더는 이 저장소가 아니라 **아카이브 저장소(`ANIM_DATA_ROOT`) 안에** 있다.
읽기 전용 입력으로 참조하고, 이 저장소로 복사해 오지 않는다.

- `Cascadeur_Animater/`: 애니메이터가 전달한 원본 `.casc` 파일을 보관한다. 자동화 기준 입력으로 사용한다.
- `Cascadeur_Auto_Result/`: Cascadeur 자동화 파이프라인이 생성한 실제 결과물 폴더다. Git 추적 대상이며 `.gitignore`에 추가하지 않는다.
- `Cascadeur_PoseDatabase/`: **파이프라인이 생성·수확한 재사용 포즈 라이브러리**다. (구 역할인 "애니메이터 원본 추출 → 조립 소스"는 폐기. 현재 방향은 GASP rich-pose에서 직접 수확하므로 이 폴더가 조립 소스가 아니다.) **랭크 통과 + 재사용 가치가 있는 포즈만** 메타데이터(방향·보폭·속도·발위상·콘택트 COM 속도·facing·출처 클립/frame·랭크 결과)와 함께 적재한다. 구조는 `.casc` + `.pose.json` + `pose-database-index*.json`. Git 추적 대상. 애니메이터 원본 `.casc`는 `Cascadeur_Animater/`에 보존(재생성 기반). 기존 적재분 정리·삭제는 사용자가 직접 한다(Claude/Codex는 이 폴더에서 삭제하지 않는다).
- `UE_Sequence_Trajectory/`: UE AnimSequence에서 추출한 공식 trajectory/transition 분석 데이터를 보관한다.
- `private_defaultFiles/`: 현재는 레거시 이름을 유지하는 기준 `.casc` 파일 폴더다. 기준 파일 교체나 폴더명 변경은 사용자 확인 후 진행한다.

아래 폴더는 **이 저장소 안에** 있다.

- `Scripts/`: 검증되어 팀원이 재사용해야 하는 자동화 스크립트를 보관한다. Git 추적 대상이다.
- `docs/`: Cascadeur R&D 문서와 사용 가이드를 보관한다.
- `Local/`: 개인 PC 전용 작업 폴더다. Git ignore 대상이다.

## Local 폴더 정책

- Codex와 Claude가 새로 만드는 임시 Python 스크립트, 테스트 스크립트, 분석 JSON, 로그, 검증 dump, one-off runner는 모두 `Local/` 아래에 생성한다.
- `Local/` 밖에 생성하는 파일은 기본적으로 팀 공유 대상이라고 간주한다.
- 검증된 스크립트를 `Local/` 밖의 `Scripts/`로 승격할 때는 사용자 확인을 받는다.
- `Local/` 안의 파일은 팀 공유 대상으로 보지 않는다.

## 공유 스크립트 정책

- 이미 검증되어 팀원이 그대로 재사용해야 하는 스크립트는 `Scripts/` 아래에 둔다.
- Cascadeur 공유 스크립트는 `Scripts/Cascadeur/` 아래에 둔다. 임시 실행, 검증 dump, one-off runner는 `Local/Scripts/` 아래에 둔다.
- 새 임시 스크립트는 위 폴더가 아니라 루트 `Local/Scripts/` 아래에 만든다.
- `Scripts/` 아래 스크립트는 저장소 루트 기준 상대경로를 기본으로 사용한다.

## Cascadeur 실행 방법

- **GUI로 `.casc`를 띄워 사용자가 육안 검사**하게 할 때는 PowerShell `Start-Process`로 파일을 인자로 넘겨 실행한다. 이렇게 해야 실제 Cascadeur 창이 뜬다.
  - 예: `Start-Process -FilePath "<Cascadeur exe>" -ArgumentList '"<casc 절대경로>"'`
  - git-bash `nohup ... &` 나 `--run-python-code`의 `load_scene`으로 띄우면 프로세스만 뜨고 **GUI 창이 안 보인다**(헤드리스). GUI 검사 용도로는 쓰지 않는다.
- **헤드리스 스크립트 실행**(빌드/접지/측정/포즈 생성 등)은 `cascadeur.exe --run-python-code "exec(open(r'...', encoding='utf-8').read())"`를 쓴다. 끝나면 프로세스를 종료한다.
- Cascadeur 실행 파일 경로는 개인 PC마다 다를 수 있으므로 `AGENTS.local.md`에서 관리한다. 기본 설치 경로는 `C:\Program Files\Cascadeur\cascadeur.exe`.

## Cascadeur_Auto_Result 보호

- `Cascadeur_Auto_Result/`는 공유 자동화 결과물 폴더이며 ignore하지 않는다.
- Codex와 Claude는 기존 결과물을 임의 삭제하지 않는다.
- 오래된 실험 결과 정리, 대량 rename, 기준 버전 교체는 사용자 확인 후에만 수행한다.
- 기준 결과물, 실패 재현용 결과물, 최신 후보 결과물은 관련 문서에 계보를 남긴다.

## 문서 작업 규칙

- R&D 문서는 `docs/cascadeur-rnd/`에 둔다.
- 사용 가이드는 `docs/cascadeur-use-guides/`에 둔다.
- 새 문서에는 저장소 루트 기준 상대경로를 사용한다.
- 과거 이력 문서의 절대경로를 수정할 때는 실행 재현에 필요한 경로인지, 역사 기록인지 구분한다.

## Git 정책

- `.gitignore` 기준을 따른다. 이 폴더의 `.gitignore`는 하위 트리에만 적용된다.
- git 저장소 루트는 이 폴더가 아니라 **상위 `AISkills/`** 다. `git status` 결과에는
  형제 프로젝트(`OriginProject/`, `BuildCI/`, `KimodoRND/`)의 변경도 함께 나오므로,
  커밋 시 `CascaduerRND/` 경로만 명시적으로 스테이징한다.
- `.casc`, `.fbx`, `.uasset`, `.umap`, 영상 파일은 Git LFS로 관리한다. LFS 규칙은
  상위 저장소 루트의 `.gitattributes`에 있다. 이 폴더에 `.gitattributes`를 새로 만들지 않는다.
- 커밋은 사용자 명시 지시가 있을 때만 진행한다.

## `.claude/skills` 참조 규칙

`.claude/skills`는 Claude Code용 스킬 저장소이며, Codex도 프로젝트 로컬 스킬로 참고할 수 있다.

- 작업을 시작하기 전 `.claude/skills/*/SKILL.md`의 frontmatter `description`을 기준으로 관련 스킬이 있는지 확인한다.
- 관련 스킬이 있으면 해당 `SKILL.md`를 먼저 읽고 절차를 적용한다.
- 모든 스킬을 한 번에 읽지 말고, 현재 작업에 직접 관련된 스킬만 선별한다.
- 스킬 지침과 `CLAUDE.md`, `AGENTS.md`, 시스템/개발자 지침이 충돌하면 상위 지침을 우선한다.

### Git 관련 스킬

- 커밋 메시지 작성 규칙과 커밋→푸시 절차의 단일 진실원은 `.claude/skills/commit-message-rules/SKILL.md`다. 커밋, 푸시, "올려줘", "깃에 올리자", 커밋 메시지 작성/검토 요청을 받으면 이 스킬을 먼저 읽고 적용한다.
- UE 프로젝트 버전 관리, Git LFS, 바이너리 파일 충돌/잠금, `.casc`, `.fbx`, `.uasset`, `.umap`, 영상 파일, typemap 작업은 `.claude/skills/ue5-version-control/SKILL.md`를 먼저 읽고 적용한다.
