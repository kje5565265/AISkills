---
description: Claude↔Codex 검토 사이클 — 대상 파일(문서 또는 코드)의 완성도를 최대한 끌어올린다. 관련 파일들의 정합성 검증이 필요한 경우 최소 편집 허용 (강제 가드 X). Phase 진입 안 함
argument-hint: <대상파일> [--start=claude|codex] [--cycles=N] [--note "..."]
---

# /codex-cycle — Claude↔Codex 검토 사이클

**용도 (사용자 결정 — 2026-05-12)**:
1. **대상 파일(문서 또는 코드)의 완성도를 최대한 끌어올린다.**
2. 완성도 향상을 위해 관련 파일들의 검토 및 정합성 검증이 반드시 필요한 경우에는 편집할 수 있지만 어디까지나 대상 파일의 완성도를 높이는 것이 해당 작업의 최종 목표이며, 이후 작업으로 작업의 단계(Phase)를 넘어가지는 않도록 한다.

본 슬래시 커맨드는 Claude(orchestrator)와 Codex(peer reviewer)가 대상 파일 1개 (문서 또는 코드 모두) 를 N회 번갈아 검토·수정하는 자동화 사이클을 운영한다. 부수 파일 편집은 audit-only 로 허용 (write set 외 변경도 abort 없이 audit log 만). Phase 2/3 (Codex 1차 구현 / 양측 구현 검토) 진입은 본 모드 스코프 외 — 코드 구현 작업이 필요하면 `/codex-cycle-coding` 사용. 동작 사양 = `docs/ai-infra/codex-cycle/coding-mode-spec.md` 두 모드 공통 spec. 매 Codex 턴은 `Bash("codex exec ...")` 직접 호출로 처리하여 codex:rescue subagent 오버헤드를 회피한다.

## 사양 cross-reference

본 절차는 다음 사양을 따른다. 절차 진행 중 의심 시 해당 파일을 Read 도구로 직접 조회:

- `docs/ai-infra/codex-cycle/coding-mode-spec.md` — **두 모드 공통 단일 출처** (§1.1 두 모드 정의 / Phase 1 절차 §5 / §10.2 codex-cycle 골격 / §5.4 cross-evaluation). 본 슬래시 본문은 thin orchestrator
- `docs/ai-infra/codex-cycle/preflight-guide.md` — 사전 환경 점검
- `docs/ai-infra/codex-cycle/codex-call-standard.md` — Codex 호출 표준 + 변경 범위 가드 (두 모드 공통)
- `docs/ai-infra/codex-cycle/log-template.md` — 런타임 로그 형식 + 슬러그 규칙
- `docs/ai-infra/codex-cycle/codex-turn-prompt-template.md` — Codex 턴 prompt 템플릿
- `docs/ai-infra/codex-cycle/session-lock.md` — 세션 lock 파일 형식 + 생애주기 (audit/coordination 메타데이터 — 2026-05-03 단순화 후 baseline 필터링 폐기)
- `docs/ai-infra/codex-cycle/parallel-operations-guide.md` — 같은 워크트리 동시 사용 가이드 + cycle 종료 후 검토 절차
- `docs/dev-plans/2026-05-01_codex-cycle-slash-command.md` — 부모 plan (2026-05-12 모드 통합 이후 일부 superseded — coding-mode-spec.md §11.2 참조)
- `docs/dev-plans/2026-05-02_codex-cycle-guard-precision.md` — Phase 1 hash 가드 강등 + Phase 2 세션 lock 통합 plan (2026-05-03 단순화 후 일부 폐기 표시)

## 시행착오 사전 회피 룰

cycle 시작 명령 발행 전 `.claude/rules/codex-cycle-pitfalls.md` 를 Read 도구로 1회 조회하고 §1 진입 전 체크리스트를 통과한다. 운영 중 §2 Known Pitfalls 에 없는 새 시행착오 발견 시 cycle 종료 후 `docs/ai-infra/custom-command-issues/` 에 기록한 뒤 §3 절차로 본 룰 파일에 흡수한다.

---

## 1. 인자 파싱

사용자가 호출한 인자에서 다음을 추출 (coding-mode-spec.md §2.1 + §2.2):

- `<대상파일>` (필수, 첫 positional 인자) — PROJECT_ROOT 기준 상대 경로 또는 절대 경로. anchor 파일 1개 (문서 또는 코드 모두 — 확장자 무관)
- `--start=claude|codex` — 첫 턴 담당. 기본 `claude`
- `--cycles=N` — 최대 사이클 수. 기본 `5`. 1 이상 정수 필수
- `--note "..."` — 글로벌 노트. 빈 문자열이면 `(없음)` 처리

파싱 실패 (대상 파일 누락, 잘못된 옵션 형식 등) 시 사용자에게 사용법을 알리고 즉시 중단.

## 2. 사전 점검 (preflight)

다음을 순서대로 확인. 실패 시 사용자에게 안내하고 중단:

1. `PROJECT_ROOT` 기록 — `/codex-cycle`을 실행한 현재 Claude 세션의 cwd. 본 프로젝트에서는 `D:/Github/Proto_NAVI/Proto_NAVI`
2. `git rev-parse --show-toplevel` 실행 — `GIT_TOPLEVEL` 기록. Git 내부인지 확인하는 용도이며 경로 기준으로 쓰지 않음. cwd가 Git 작업 트리 밖이면 즉시 중단 (`/codex-cycle`은 git tracked 프로젝트 내에서만 운영)
3. 대상 파일이 PROJECT_ROOT 기준 경로로 존재하는지 확인. 절대 경로로 들어왔으면 PROJECT_ROOT 의 prefix 인지 확인 후 prefix 제거하여 PROJECT_ROOT 상대 경로로 정규화
4. `codex --version` 실행 — Codex CLI 인스톨 + Bash 도구 환경 PATH 확인. 0.125.0 미만이거나 버전 판정이 불명확하면 `codex exec --help`에서 `--full-auto` 지원 여부를 확인하고, 미지원 시 중단 (preflight-guide.md §2 와 정합 — 1회성 사전 점검은 거기, 매 호출 시 가벼운 자동 점검은 본 단계)
5. settings.json allowlist에 `Bash(codex exec:*)` 패턴 존재 여부는 별도 검증 안 함 — 첫 `codex exec` 호출 시 권한 prompt 발생 여부로 자동 판정 (사용자가 prompt를 보면 Esc로 중단 후 `/update-config` 권장)

상세는 `docs/ai-infra/codex-cycle/preflight-guide.md` 참조.

## 3. 사이클 초기화

### 3.1 슬러그 + 로그 파일 경로 결정

대상 파일명 stem에서 `log-template.md` §2.3 deterministic 알고리즘으로 슬러그 생성:

1. ASCII 영숫자 + dash + underscore만 남기고 나머지는 dash로 치환
2. 연속 dash → 1개로 압축, 양 끝 dash 제거
3. 결과가 빈 문자열이거나 3자 미만이면 → 원본 stem을 UTF-8 인코딩한 표준 SHA1의 첫 8자 fallback (`git hash-object` 사용 금지)
4. 60자 초과면 앞 60자만, 모두 소문자화

로그 파일 경로: `docs/dev-plans/{YYYY-MM-DD}_codex-cycle-{슬러그}.md`. 동일 경로 파일이 이미 존재하면 `-2`, `-3` 접미사로 충돌 회피.

### 3.2 `.navi-codex-cycle/` 폴더 보장 + .gitignore 등록 검증

PROJECT_ROOT 기준 `.navi-codex-cycle/` 폴더가 없으면 생성 (`mkdir -p` — 폴더 자체는 절대 삭제·재생성 금지).

**cycle-N 산출물 슬롯 충돌 정책**: `cycle-{N}-prompt.txt` / `output.txt` / `stdout.txt` / `stderr.txt` 등 cycle-N 슬롯 파일은 본 cycle 진행 시 매 turn 새로 작성되며, **다른 세션 또는 이전 cycle 의 cycle-N 산출물이 같은 슬롯에 남아있어도 정상적으로 덮어쓴다**. 슬롯 점유 충돌은 사용자에게 폐기 옵션을 묻지 않는다 (가드 단순화 후 동시 진입 차단 메커니즘 자체가 폐기됨 — 사용자가 5초 점검으로 자가 인지).

**Write 도구 패턴**: Claude Code 의 Write 도구는 기존 파일 존재 시 안전을 위해 Read 우선 요구하므로, 슬래시 커맨드 구현 시 cycle-{N}-*.txt 작성 직전에 **(1) 기존 파일 존재 시 Read 1회 (limit=5 정도로 빠르게) → (2) Write 로 덮어쓰기** 패턴 적용. 기존 파일이 없으면 바로 Write. 사용자 확인 없이 자동 처리.

**`.gitignore` 등록 권장**: `.navi-codex-cycle/` 가 `.gitignore`에 등록되어 있지 않으면 `git ls-files --others --exclude-standard` 결과에 `cycle-{N}-*.txt` 산출물이 잡혀 baseline 에 들어간다. 가드는 audit-only 라 abort 안 되지만 audit log 가 spam 되어 검토 비용이 늘어나므로 `.gitignore` 등록 권장.

검증 절차:
1. `git -C "{PROJECT_ROOT}" check-ignore -q .navi-codex-cycle/.placeholder` (혹은 `.navi-codex-cycle/test`) 실행 — exit 0이면 무시 패턴 적용 중, exit 1이면 미적용
2. 미적용 시 사용자에게 `.gitignore`에 `.navi-codex-cycle/` 라인 추가 권장. 사용자 동의 시 슬래시 커맨드가 `.gitignore`에 한 줄 append (이 추가는 baseline 캡처 *전*에 수행 — `.gitignore` 변경이 사이클 baseline에 들어가지 않도록)
3. 사용자 거부 시 사이클 시작 안 함 (baseline 오염 방지)

### 3.2.5 세션 lock 작성 (audit/coordination 메타데이터)

본 단계는 baseline 캡처(§3.3) 직전에 수행된다. [`session-lock.md`](../../docs/ai-infra/codex-cycle/session-lock.md) 사양 따름. **가드 단순화 (audit-only) 후 Lock 시스템은 audit/coordination 메타데이터로만 사용** — baseline 필터링 / write-set 충돌 사전 차단 모두 폐기.

1. **session_id 생성** — `{ISO 8601 timestamp with - separators}_{대상 슬러그}` (예: `2026-05-02T11-23-00_31-telegraph-system`). `:` → `-` 치환. 동일 timestamp 충돌 시 `-2`, `-3` 접미사
2. **자기 `allowed_write_set` 계산** — `<대상파일>` + 로그 파일. 부수 파일 편집은 audit-only 로 허용 (write set 외 변경도 abort 없이 audit log 만 — anchor 완성을 위한 최소 타 파일 편집 가능, 강제 가드 X). `.navi-codex-cycle/**` 하위는 강제 exclude 대상이라 `allowed_write_set` 에 넣지 않고 `runtime_artifacts` 로만 기록. lock JSON 에 `mode: "cycle"` 필드 명시 (codex-cycle-coding 의 `mode: "coding"` 과 구분)
3. **자기 lock 원자적 publish** — 임시 파일(`.{session-id}.tmp.{pid}.{uuid}`)에 JSON 전체 작성 → flush/fsync → `{session-id}.json` 으로 덮어쓰기 없는 publish. 동일 session_id 충돌 시 `-2`, `-3` 접미사로 재시도. status=`active`, current_cycle=1
4. **활성 lock 스캔 (audit/coordination 용도)** — `.navi-codex-cycle/sessions/*.json` 의 active 세션 (status=`active` + last_heartbeat 4시간 이내) 정보를 audit log 의 attribution 자료로 기록. baseline 필터링 / 충돌 차단 입력 아님
5. publish 실패 시 (디렉터리 부재 / 권한 부족 / 디스크 등) 콘솔 경고만 출력하고 cycle 정상 시작 (audit log 만 결손, 가드 abort 와 무관)

### 3.3 dirty tree baseline 캡처 + 사용자 확인 (audit-only 입력)

다음을 실행하여 baseline 캡처:

```bash
git -c core.quotepath=false -C "{PROJECT_ROOT}" diff --relative --name-only HEAD -- .
git -c core.quotepath=false -C "{PROJECT_ROOT}" ls-files --others --exclude-standard -- .
```

각 baseline 파일에 대해:
- 상태(`tracked` / `untracked`) 기록
- 파일 존재 시 `git -C "{PROJECT_ROOT}" hash-object -- "<파일>"` → `entry_hash`. 부재 시 `entry_hash = "missing"`

가드 단순화 후 baseline 은 §4.4.2 Hash 가드 audit 비교 입력으로 사용 (abort 입력 아님). `.navi-codex-cycle/**` 하위 파일은 `.gitignore` 와 무관하게 raw baseline 에서 강제 제외 (lock JSON / runtime artifact 가 audit log 를 spam 하지 않도록).

baseline이 비어있지 않으면 사용자에게 출력하고 진행 의사 확인:

```
진입 시 dirty 파일이 있습니다 (baseline 으로 기록, audit 정보만 — abort 안 함):
- <파일 1> [tracked] hash: <entry_hash>
- <파일 2> [untracked] hash: <entry_hash>
- <파일 3> [tracked] missing (삭제 상태)

사이클 중 허용 write set 밖 baseline 파일 변경 / 신규 파일 등장 모두 audit log 에만 기록됩니다 (cycle continue). 계속 진행하시겠습니까?
```

사용자가 명시적으로 진행 의사 표시할 때까지 중단. Esc 또는 부정 답변 시 사이클 시작 안 함 (이 경우 §3.2.5 에서 publish 한 lock 의 status=`aborted` 로 갱신).

### 3.4 로그 파일 초기 작성

`log-template.md` §3 스켈레톤 그대로 사용하여 로그 파일 생성. 메타 섹션 채움:

- anchor 파일 경로, 시작 일시 (ISO 8601), 시작 측, 최대 사이클, 글로벌 노트
- 호출자 git user (`git config user.name`)
- 슬래시 커맨드 버전 (본 파일의 git short SHA — `git log -n 1 --format=%h -- .claude/commands/codex-cycle.md`. 결과가 비어있으면(본 파일 자체가 untracked이거나 첫 커밋 전) `blob {git hash-object의 첫 8자} (untracked, working tree 기준)` 형식으로 fallback 기록)
- "진입 시 dirty tree baseline" 표 — 3.3에서 캡처한 파일들. 종료 hash 컬럼은 사이클 종료 시 채움
- `PROJECT_ROOT`, `GIT_TOPLEVEL`

baseline이 비어있으면 표 대신 "진입 시 작업 트리 깨끗함" 한 줄 명시.

## 4. 사이클 루프

`--start` 측부터 시작하여 양측 번갈아 진행. 최대 `--cycles` 회 또는 조기 종료 조건까지.

### 4.1 매 턴 진입 가드 스냅샷

```bash
git -c core.quotepath=false -C "{PROJECT_ROOT}" diff --relative --name-only HEAD -- .
git -c core.quotepath=false -C "{PROJECT_ROOT}" ls-files --others --exclude-standard -- .
```

두 출력을 합쳐 **턴 진입 스냅샷** 보존. 모든 경로는 PROJECT_ROOT 기준 상대 경로.

**Lock heartbeat 갱신 (audit/coordination)**: 본 스냅샷 캡처 직후 자기 lock 의 `last_heartbeat` 를 원자적으로 갱신. 활성 cycle 식별 자료로 audit log 에 attribute 됨. 다른 active 세션과 write-set 겹침 검사는 폐기 (가드 단순화 후 사전 차단 메커니즘 자체가 사라짐). lock 갱신 절차는 [`session-lock.md`](../../docs/ai-infra/codex-cycle/session-lock.md) §4.2 참조.

### 4.2 Claude 턴 절차

본 턴이 Claude면:

1. 직전 사이클 로그의 Codex 섹션 (있을 경우) 읽음
2. 우선 처리 항목 식별: Codex의 "다음 차수 (Claude) 요청 사항" + 사용자 인터젝션 (있을 경우) + 글로벌 노트
3. 거부 항목 재제기 차단: 직전 Codex 섹션의 "거부한 직전 Claude 지적" 목록 확인 — 동일/유사 지적은 새 근거 없는 한 재제기 안 함
4. anchor 파일 Read → 검토 → 갭/모순/개선점 식별
5. 수정 적용: Edit 도구로 anchor 파일 직접 수정. 부수 파일 편집은 audit-only 로 허용 — anchor 완성을 위한 최소 타 파일 편집 가능 (강제 가드 X)
6. **로그 작성**: `log-template.md` §3 사이클 섹션 형식대로 본 턴 섹션 append (변경 요지 / 수용·거부 지적 / 사용자 인터젝션 / 다음 차수 요청 / 변경 범위 가드 결과 / 수렴 시그널)
7. **마지막 cycle cross-evaluation** (조건부 — `CYCLE_NUM == --cycles` 일 때만): 본 턴이 마지막 cycle 의 Claude 턴이면, 로그 본 턴 섹션 끝에 6번째 sub-section `### 상대 측 시행착오 평가 + 개선안` 추가 작성. 평가 대상 = **Codex** 측 시행착오 (다른 Model 다른 시각, `coding-mode-spec.md §5.4` 단일 출처). 자기 평가 금지. 항목 형식 = `codex-turn-prompt-template.md §3` 출력 형식 본문의 6번째 섹션 정의 따름 (시행착오 식별 / 개선안 (a)/(b)/(c) / trigger 추천)
8. **턴 종료 가드** (4.4)

### 4.3 Codex 턴 절차

본 턴이 Codex면:

1. **prompt 파일 작성**:
   - `docs/ai-infra/codex-cycle/codex-turn-prompt-template.md`를 Read 도구로 읽음
   - `<!-- BEGIN PROMPT TEMPLATE -->`와 `<!-- END PROMPT TEMPLATE -->` 사이의 본문 추출
   - 작성 직전 `.navi-codex-cycle/cycle-{N}-prompt.txt` 가 이미 존재하면 (다른 세션 leftover 또는 본 세션 직전 cycle 산출물) Read 1회 (limit=5) 수행 후 Write 로 덮어쓰기 (§3.2 cycle-N 산출물 슬롯 충돌 정책 — 폐기/스킵 옵션 사용자에게 묻지 않음). 부재 시 바로 Write
   - §2 변수 치환 (`codex-turn-prompt-template.md §2` 표 정의 따름):
     - `{CYCLE_NUM}`, `{MAX_CYCLES}`
     - `{TARGET}` (anchor 파일 경로)
     - `{GLOBAL_NOTE}` (없으면 `(없음)`)
     - `{PREV_CLAUDE_LOG}` — 직전 사이클 로그의 Claude 섹션 본문. 없으면 `(첫 사이클이며 시작 측이 Codex입니다. 직전 Claude 작업 없음. anchor 파일 자체를 검토 출발점으로 하십시오)`. 10KB 초과 시 마지막 10KB만 유지 + 앞에 `(... 직전 섹션 본문 일부 생략 ...)` 한 줄 삽입. 본문에 `--- PREV_CLAUDE_LOG START ---` / `--- PREV_CLAUDE_LOG END ---` sentinel 줄이 포함되면 `(escaped)` 접미사로 치환
     - `{LOG_FILE}` (현재 사이클 로그 파일 경로)
     - `{MODE}` = `default` (codex-cycle 모드, codex-cycle-coding 호출 시는 `coding`)
     - `{CODING_PHASE}` = 빈 문자열 (codex-cycle 모드는 phase 구분 없음)
     - `{IS_LAST_PHASE1_CYCLE}` = 빈 문자열 (codex-cycle 모드는 coding 모드 Phase 1 분기 미적용)
     - **`{IS_LAST_CYCLE}` = `true` if `CYCLE_NUM == --cycles 옵션 값`, else `false`** — 마지막 cycle 의 Codex 턴 prompt 에만 6번째 섹션 `### 상대 측 시행착오 평가 + 개선안` sentinel (`<!-- LAST_CYCLE_ONLY_BEGIN -->` ~ `<!-- LAST_CYCLE_ONLY_END -->`) 활성화. 다른 cycle 은 sentinel 블록 제거. cross-evaluation 메커니즘 (`coding-mode-spec.md §5.4` 단일 출처)
     - **`{SPEC_GAP_CHECKLIST}`** (`codex-turn-prompt-template.md §4.6` 규칙) — `{TARGET}` 이 `.md` 사양서면 `docs/ai-infra/spec-quality/spec-gap-checklist.md` 를 Read 하여 `<!-- CODEX_INJECT_BEGIN -->` ~ `<!-- CODEX_INJECT_END -->` 사이 본문(마커 줄 제외)을 추출하여 치환. 코드 등 비-사양서면 `(대상이 사양서가 아니므로 본 절 생략 — 코드 대상)` placeholder. 추출 본문에 `--- SPEC_GAP_CHECKLIST START/END ---` 정확한 줄이 우연히 포함되면 `(escaped)` 접미사로 치환
   - sentinel 블록 처리 순서 (`codex-turn-prompt-template.md §4` 강제):
     1. 모든 `{...}` 변수 먼저 치환
     2. `<!-- CODING_MODE_ONLY_*-->` 외곽 sentinel — `{MODE}=coding` 일 때만 포함. codex-cycle 모드는 항상 제거
     3. `<!-- LAST_CYCLE_ONLY_*-->` — `{IS_LAST_CYCLE}=true` 일 때만 포함, 그 외 제거
   - 결과를 Write 도구로 `.navi-codex-cycle/cycle-{N}-prompt.txt` 저장

2. **codex exec 호출** (호출 표준 — `codex-call-standard.md` §2.1):

   Bash 도구로 다음 정확한 형태:

   ```bash
   codex exec \
     --full-auto \
     --cd "{PROJECT_ROOT}" \
     -m gpt-5.6-sol \
     --enable fast_mode \
     -c model_reasoning_effort="xhigh" \
     -c service_tier="fast" \
     --output-last-message .navi-codex-cycle/cycle-{N}-output.txt \
     < .navi-codex-cycle/cycle-{N}-prompt.txt \
     > .navi-codex-cycle/cycle-{N}-stdout.txt \
     2> .navi-codex-cycle/cycle-{N}-stderr.txt
   ```

   Bash 도구 `timeout` 파라미터: **1800000 (30분)** 명시.

3. **응답 검증**:
   - exit code 비정상이면 사이클 중단, 종료 사유 "codex exec 비정상 종료" 기록
   - `cycle-{N}-output.txt` 파일 부재면 stderr 1줄 요약 후 사이클 중단
   - 파일 크기 50KB 초과면 사이클 중단, 종료 사유 "Codex 출력 임계 초과" 기록
   - 필수 출력 섹션 헤더 (`codex-turn-prompt-template.md` §3 본문의 출력 형식 코드블록에 정의된 정확한 `### ...` 헤더 텍스트 — 본 슬래시 커맨드는 그 헤더를 사양 단일 출처로 사용하며 별도 inline list 유지하지 않음, 헤더 drift 방지) 중 하나라도 누락되면 사이클 중단, 종료 사유 "Codex 응답 형식 오류" 기록. **검증 기준 sentinel 분기**:
     - 일반 cycle (`{IS_LAST_CYCLE}=false`): 5섹션 (변경 요지 / 수용 / 거부 / 다음 차수 요청 / 수렴 시그널)
     - 마지막 cycle (`{IS_LAST_CYCLE}=true`): 6섹션 (위 5섹션 + `### 상대 측 시행착오 평가 + 개선안`) — cross-evaluation 활성. 6번째 섹션 누락 시 종료 사유 "마지막 cycle cross-evaluation 섹션 누락" 기록 (별도 카운트, 일반 응답 형식 오류와 구분)
   - `cycle-{N}-stderr.txt` 비어있지 않더라도 codex CLI는 정상 세션 echo 를 stderr 로 흘리므로 (예: 본 호출 cycle-1-stderr.txt 163KB), exit code 0 + 에러 키워드(`error`, `panic`, `failed to`) 미포함이면 정상 처리 (사이클 계속). 에러 키워드 포함 시 1줄 요약을 로그 사이클 섹션에 경고 표기

4. **응답을 로그에 정리**:
   - `cycle-{N}-output.txt` Read
   - 5개 섹션을 `codex-turn-prompt-template.md` §3 본문의 정확한 헤더 기준으로 추출
   - 로그 파일에 Codex 사이클 섹션 append (`log-template.md` §3 형식)
   - 사이클 입출력 메타 4개 파일의 byte 수 + exit code + stderr 정상 여부 기록
   - **stdout 파일은 읽지 않음** (디버깅 자료)

5. **턴 종료 가드** (4.4)

### 4.4 변경 범위 가드 (매 턴 종료 시) — audit-only 정책

`codex-call-standard.md` §4.4 절차 그대로. **본 가드는 audit log 기록만 수행하고 abort 시키지 않는다** (2026-05-03 사용자 결정 — 가드 단순화 정책 정합).

#### 4.4.1 파일명 set 가드 (audit-only)

- 종료 스냅샷 - 진입 스냅샷 = 본 턴 변경 파일 set
- 허용 write set = `<대상파일>` + 로그 파일 + `.navi-codex-cycle/cycle-{N}-prompt.txt` + `cycle-{N}-output.txt` + `cycle-{N}-stdout.txt` + `cycle-{N}-stderr.txt`. 부수 파일 편집은 audit-only 허용 (write set 외 변경도 abort 없이 audit log 만 — anchor 완성을 위한 최소 타 파일 편집 가능)
- 변경 set 중 허용 write set 밖 파일이 있으면 audit log 에 기록 + 콘솔 1줄 요약. **abort 안 함**:
  ```
  [codex-cycle][AUDIT] out-of-scope changes: N file(s); files=<repo-relative 경로 최대 3개, 4개 이상은 ...(+M) 축약>; details=<로그 파일> §변경 범위 가드 결과
  ```
- 사이클은 계속 진행. 사용자가 cycle 종료 후 `git diff` 로 검토하여 의도하지 않은 변경 여부 직접 판정

#### 4.4.2 Hash 가드 (audit-only)

- baseline 안의 각 파일에 대해 종료 시점 `exit_hash` 산출 (파일 부재면 `"missing"`)
- 로그 baseline 표의 종료 hash 컬럼 채움
- `entry_hash != exit_hash` 인 경우 audit log 에 기록 + 콘솔 1줄 요약. **abort 안 함**:
  ```
  [codex-cycle][AUDIT] baseline hash changed: N file(s); files=<...>; details=<로그 파일> §변경 범위 가드 결과
  ```
- 변경 케이스 분류 (보고용): `hash → hash` (수정), `hash → missing` (삭제), `missing → hash` (신규 작성)

#### 4.4.3 가드 단순화 정책 근거 (2026-05-03)

이전 사양은 파일명 set 가드를 default fail-closed (abort) 로 운영했으나, 같은 워크트리에서 다른 cycle / 사용자 작업 / 외부 도구가 만든 파일까지 abort 시켜 사용자 작업 흐름을 끊는 false positive 가 반복 발생.

사용자 결정으로 **가드 = abort 차단** 모델을 폐기하고 **가드 = audit 기록** 모델로 단순화:

- 같은 워크트리 동시 사용 / 외부 도구 작업 / 의도하지 않은 부수 효과 모두 abort 안 함
- Codex 가 의도하지 않은 파일을 만들어도 자동 차단 안 됨 (사용자 명시적 수용)
- 사용자가 cycle 종료 후 `git diff` 로 직접 검토하여 폐기/채택 결정
- audit log 는 검토 자료로 활용

### 4.5 사이클 진행 + 종료 조건

종료 조건 (먼저 만족하는 것 적용):
- 사이클 N회 (`--cycles`) 도달
- 양측이 **연속으로** "no further changes" 출력 (조기 종료)
- Bash timeout 초과 (30분)
- Codex 출력 50KB 초과
- 사용자 Esc 또는 명시적 중단 요청
- (가드 위반은 종료 사유 아님 — audit log 기록만)

각 사이클 사이 사용자가 추가 메시지를 보내면 (인터젝션):
- 다음 핸드오프 prompt에 통합 (Claude 턴이면 자체 검토에 반영, Codex 턴이면 다음 prompt 파일 §글로벌 노트 옆에 "사용자 인터젝션" 절 추가)
- 로그 사이클 섹션 "사용자 인터젝션" 항목에 기록

## 5. 종료 처리

1. baseline 표의 모든 파일 종료 hash 컬럼이 채워져 있는지 확인 (사이클 정상 종료 시 4.4.2에서 매 턴 갱신됨)
2. 로그 파일 "종료 요약" 섹션 작성:
   - 종료 사유
   - 총 실행 사이클 수
   - 변경 라인 수 (anchor 파일 기준):
     - tracked 파일: `git -C "{PROJECT_ROOT}" diff --stat HEAD -- <대상파일>` 결과
     - untracked 파일: 진입 시점 working tree 사본을 사이클 시작 시 `.navi-codex-cycle/target-entry-snapshot.txt` 로 보존하고, 종료 시 `git diff --no-index --stat -- .navi-codex-cycle/target-entry-snapshot.txt <대상파일>` 으로 산출. 진입 hash 와 종료 hash 가 같으면 "변경 없음" 명시
     - 부수 파일 변경 (audit-only) = audit log §변경 범위 가드 결과 절에 별도 기록 (사용자가 cycle 종료 후 `git diff` 로 직접 검토)
   - 핵심 결정 사항 (사이클들을 거치며 확정된 주요 결정)
3. **Lock status 갱신 (audit/coordination 메타데이터)** — 자기 lock 의 status 를 결과에 따라 원자적으로 갱신:
   - 정상 종료 (cycles 도달 / 양측 합의 수렴 / 사용자 명시적 정상 종료) → `status=completed`
   - Bash timeout / Codex 출력 임계 초과 / 사용자 Esc 중단 / codex exec 비정상 → `status=aborted`
   - lock 파일은 자동 삭제하지 않는다 (감사 자료)
4. 사용자에게 결과 요약 출력:
   - 종료 사유 + 사이클 수
   - 로그 파일 경로
   - lock 파일 경로 (audit/coordination 메타데이터)
   - 후속 작업 옵션 제안 (커밋 / 추가 사이클 / 다른 대상)

5. **(mandatory) cycle log 흡수 검토 + 폐기** — 양측 수렴 + 정합 verify 완료 시점에 적용:
   - log 본문 critical review — "본 cycle 외 이후 작업에서 참고할 만한 내용 중 사양서에 흡수되지 않은 항목" 식별 (옵션 비교·반려 사유 / 사용자 결정 인용 / 정밀 운영 정책 등. process audit·write-set 가드·hash 비교는 흡수 대상 아님)
   - 흡수 가능 항목 발견 시 → 해당 사양서에 추가 (§ 위치 정합)
   - 사양서 grade 가 아닌 후속 작업 핸드오프 (smoke test pending / commit 분리 / 별도 결정 항목 등) → MEMORY.md 핸드오프 또는 별도 dev-plan 으로 이전
   - log 파일 폐기 (`rm docs/dev-plans/{date}_codex-cycle-{slug}.md`). `.navi-codex-cycle/cycle-*-*.txt` 런타임 산출물은 폐기 대상 아님 (이미 gitignored)
   - 상세 룰 → `~/.claude/projects/D--Github-Proto-NAVI/memory/feedback_cycle-log-discard-after-absorption.md` (사용자 정정 2026-05-10 — 양측 수렴 + 정합 완료 시점 적용 의무)

## 6. 핵심 룰 (부모 plan §6 — 매 턴 적용)

1. **거부 항목 재제기 금지** — 새 근거 없으면 동일/유사 지적 다시 올리지 않음
2. **다음 차수 요청 우선** — 직전 측의 "다음 차수 요청 사항"을 본 턴 최우선
3. **수렴 시그널 명시** — 매 턴 종료 시 "no further changes" 또는 "continue" 로그에 표기
4. **로그 작성 의무** — 본인 측 사이클 섹션 작성 후에만 다음 턴
5. **글로벌 노트 준수** — `--note` 내용이 검토 초점 우선

## 7. 에러 처리 요약

| 에러 | 대응 |
|------|------|
| 인자 파싱 실패 | 사용법 안내 후 즉시 중단 |
| 대상 파일 부재 | 경로 확인 요청 후 중단 |
| codex 인식 실패 | preflight-guide.md §2 안내 후 중단 |
| Bash 권한 prompt 발생 | 사용자에 `/update-config`로 `Bash(codex exec:*)` 추가 안내 후 중단 |
| codex exec exit code 비정상 | stderr 1줄 요약 + 종료 사유 "codex exec 비정상 종료" |
| Codex 응답 형식 오류 | 누락된 필수 섹션 헤더 목록 보고 + 종료 사유 "Codex 응답 형식 오류" |
| Bash timeout 초과 (30분) | 종료 사유 "Bash timeout 초과" + 사용자에 `--cycles` 축소 또는 prompt 분할 권장 |
| 출력 50KB 초과 | 종료 사유 "Codex 출력 임계 초과" + Codex 응답 내용을 `cycle-{N}-output.txt`로 사용자에 안내 |
| 파일명 set 가드 / Hash 가드 audit | audit-only 정책 (2026-05-03) — abort 안 함. audit log 기록 + 콘솔 1줄 요약 (`[codex-cycle][AUDIT] ...`). 사용자가 cycle 종료 후 `git diff` 로 직접 검토 |
