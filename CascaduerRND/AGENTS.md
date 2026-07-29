# AGENTS.md

이 저장소는 `CLAUDE.md`와 `AGENTS.local.md`를 따른다.

`CLAUDE.md`는 기본 공유 규칙 파일이다.

`AGENTS.local.md`는 개인 PC 전용 로컬 규칙 파일이며 Git에 올리지 않는다.

우선순위는 다음과 같다.

1. 시스템/개발자 지침
2. `CLAUDE.md`
3. `AGENTS.local.md`

## 솔루션 우선 / 재시도 금지 (최우선)

한번 해결한 시행착오는 재발시키지 않는다. 작업 시작 전 `docs/cascadeur-rnd-records/cascadeur-solved-solutions-registry.md`(해결 솔루션 단일 진실원)와 `docs/cascadeur-manual/09-python-verified-recipes.md`를 먼저 확인하고, 등재된 문제는 추측-확인(guess-and-check)으로 재도출하지 않는다. 검증 산출물이 있으면 사용하거나 작동 파일에서 이식한다. 새 해결책은 즉시 실행 가능한 repo 산출물로 영속화한다. 상세는 `CLAUDE.md` "솔루션 우선 / 재시도 금지" 참조.

## `.claude/skills` 참조 규칙

`.claude/skills`는 Claude Code용 스킬 저장소이지만, Codex도 참조 가능한 프로젝트 로컬 스킬로 읽을 수 있다.

- 작업을 시작하기 전 `.claude/skills/*/SKILL.md`의 frontmatter `description`과 아래 매핑을 기준으로 관련 스킬이 있는지 확인한다.
- 관련 스킬이 있으면 해당 `SKILL.md`만 먼저 읽고, 참조 파일은 필요한 것만 선별해 읽는다.
- Codex 시스템 스킬보다 우선하지 않으며, 시스템/개발자 지침과 충돌하면 상위 지침을 따른다.
- 모든 스킬을 한 번에 읽지 않는다.
- Claude slash command는 Codex에서 직접 실행되지 않는다. Codex에서는 해당 `SKILL.md`를 문서로 참고하고 절차를 적용한다.
- 스킬이 없거나 파일을 읽을 수 없으면 그 사실을 짧게 말하고, `AGENTS.md`, `CLAUDE.md`, 현재 코드/문서 직접 검증으로 대체한다.

### Codex용 프로젝트 로컬 스킬 트리거

- 커밋, 푸시, "올려줘", "깃에 올리자", 커밋 메시지 작성/검토, git 커밋·푸시 절차: `.claude/skills/commit-message-rules/SKILL.md`
- UE 프로젝트 버전 관리, Git LFS, 바이너리 파일 충돌/잠금, `.casc`, `.fbx`, `.uasset`, `.umap`, 영상 파일, typemap 작업: `.claude/skills/ue5-version-control/SKILL.md`

### Codex 스킬 참조 절차

1. 사용자의 요청에서 도메인과 작업 유형을 먼저 분류한다.
2. 위 트리거와 `.claude/skills/*/SKILL.md` frontmatter `description`을 기준으로 관련 스킬을 고른다.
3. 선택한 스킬의 `SKILL.md`를 읽고, 그 안에서 직접 지시한 참조 파일만 필요한 만큼 추가로 읽는다.
4. 스킬 내용은 실행 지침으로 사용하되, 실제 사실 판단은 현재 코드/문서/로그/산출물을 직접 확인해서 검증한다.
5. 스킬 지침과 `AGENTS.md`, `CLAUDE.md`, 시스템/개발자 지침이 충돌하면 상위 지침을 우선한다.

## Git 워크플로우

- 커밋 메시지는 한국어로 작성한다.
- 커밋 메시지 작성 규칙과 커밋→푸시 절차의 단일 진실원은 `.claude/skills/commit-message-rules/SKILL.md`다. 커밋, 푸시, "올려줘", "깃에 올리자", 커밋 메시지 작성/검토 요청을 받으면 이 스킬을 먼저 읽고 적용한다.
- Git LFS, 바이너리 파일 충돌, `.casc`, `.fbx`, `.uasset`, `.umap`, 영상 파일 잠금/머지 판단은 `.claude/skills/ue5-version-control/SKILL.md`를 먼저 읽고 적용한다.
- 커밋은 사용자 명시 지시가 있을 때만 진행한다. 작업 완료 후 자동으로 커밋하지 않는다.
- AI가 커밋 또는 푸시 절차를 진행해야 할 때는 먼저 "이 절차 진행할까요?"라고 확인한 뒤 실행한다.
- `git pull`은 rebase를 사용하지 않고 merge commit 방식으로 진행한다.
- 바이너리 파일 충돌은 AI가 임의로 처리하지 않는다. `.casc`, `.fbx`, `.uasset`, `.umap`, 영상 파일 등 Git LFS 대상 파일에서 충돌이 발생하면 항상 사용자에게 머지를 맡긴다.
- 커밋 전에 `git status`로 변경 범위를 확인하고, 사용자 요청과 무관한 파일은 커밋 대상에 포함하지 않는다.

개인 PC마다 다른 Cascadeur 실행 파일 경로, 외부 Unreal Engine 프로젝트 경로, 개인 도구 경로만 `AGENTS.local.md`에 둔다.

저장소 내부 공식 경로나 공유 스크립트 기본 출력 경로는 `AGENTS.local.md`에 넣지 않는다.
