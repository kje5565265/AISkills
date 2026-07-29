---
description: Claude↔Codex coding 모드 — 사양서 정합성 검토 → Codex 1차 구현 → 양측 구현 검토 3-phase 자동화
argument-hint: <사양서> [--cycles-spec=N] [--cycles-impl=M] [--build] [--note "..."]
---

# /codex-cycle-coding — Claude↔Codex coding 모드 3-phase 자동화

본 슬래시 커맨드는 단일 사양서 1개를 입력으로 받아 **Phase 1 (사양서 정합성 검토) → Phase 2 (Codex 1차 구현) → Phase 3 (구현 검토 사이클)** 3단계를 한 번의 호출로 끊김 없이 진행한다. Phase 2 시작 측 = Codex 고정 (1차 구현 책임). 사양서가 명시한 § 구현 파일 명세 표의 모든 파일이 write set 으로 확장된다.

**`/codex-cycle` 과의 차이 4가지** (2026-05-12 모드 정정 이후):
1. **입력 시그니처**: codex-cycle = 대상 파일 1개 (문서/코드 모두, 명세 표 미사용). codex-cycle-coding = 사양서 1개 + § 구현 파일 명세 표 (필수, Phase 1 → Phase 2 게이트)
2. **write set**: codex-cycle = 대상 파일 + audit-only 부수 파일 (강제 가드 X). codex-cycle-coding = 명세 표의 모든 파일 + 사양서 (Phase 2 진입 시 확장)
3. **Phase 흐름**: codex-cycle = Phase 1 만 (대상 파일 완성도 최대화, 이후 Phase 진입 안 함). codex-cycle-coding = Phase 1+2+3 (검토 → 1차 구현 → 양측 구현 검토)
4. **옵션 시그니처**: codex-cycle = `--cycles=N` + `--start=claude|codex`. codex-cycle-coding = `--cycles-spec=N` + `--cycles-impl=M` + `--build` (시작 측 phase 별 고정)

두 모드 동작 사양 = `docs/ai-infra/codex-cycle/coding-mode-spec.md` 단일 출처. 본 슬래시 본문은 thin orchestrator.

## 사양 cross-reference

본 절차는 다음 사양을 따른다. 절차 진행 중 의심 시 해당 파일을 Read 도구로 직접 조회:

- `docs/ai-infra/codex-cycle/coding-mode-spec.md` — **본 모드 단일 출처** (3-phase 흐름 / 명세 표 파싱 알고리즘 / 가드 정책 / 빌드 통합 / 이중 카운터)
- `docs/ai-infra/codex-cycle/codex-impl-prompt-template.md` — Phase 2 Codex 구현 턴 prompt 템플릿
- `docs/ai-infra/codex-cycle/codex-turn-prompt-template.md` — Phase 1 / Phase 3 검토 턴 prompt 템플릿 (`{MODE}=coding` + nested sentinel 활성)
- `docs/ai-infra/codex-cycle/codex-call-standard.md` — Codex 호출 표준
- `docs/ai-infra/codex-cycle/log-template.md` — 런타임 로그 형식
- `docs/ai-infra/codex-cycle/session-lock.md` — 세션 lock 파일 형식 (`current_phase` 선택 필드)
- `docs/ai-infra/codex-cycle/preflight-guide.md` — 사전 환경 점검
- `docs/ai-infra/codex-cycle/parallel-operations-guide.md` — 같은 워크트리 동시 사용 가이드

## 시행착오 사전 회피 룰

cycle 시작 명령 발행 전 `.claude/rules/codex-cycle-pitfalls.md` 를 Read 도구로 1회 조회하고 §1 진입 전 체크리스트를 통과한다. coding 모드의 명세 표 write set 확장 (§1.4 항목) 자가 검증도 본 단계에서 수행. 새 시행착오 발견 시 cycle 종료 후 `docs/ai-infra/custom-command-issues/` 기록 + §3 절차로 룰 파일 흡수.

---

## 1. 인자 파싱

사용자가 호출한 인자에서 다음을 추출:

- `<사양서>` (필수, 첫 positional 인자) — PROJECT_ROOT 기준 상대 경로 또는 절대 경로
- `--cycles-spec=N` — Phase 1 (사양서 정합성 검토) 최대 사이클 수. 기본 `5`. 1 이상 정수 필수
- `--cycles-impl=M` — Phase 3 (구현 검토 사이클) 최대 사이클 수. 기본 `5`. 1 이상 정수 필수
- `--build` (flag) — Phase 3 매 Claude 턴 종료 시 `Scripts/build.bat` 자동 실행. 기본 off
- `--note "..."` — 글로벌 노트. 빈 문자열이면 `(없음)` 처리. 모든 Phase prompt 에 포함

**`--start` 옵션 무시**: 사용자가 `--start=codex` 등 명시해도 슬래시 커맨드가 무시 + 콘솔 1줄 워닝 (`[codex-cycle-coding] WARN: --start option ignored — phase별 시작 측은 고정`) 후 정상 진행. Phase 1 시작 = Claude / Phase 2 시작 = Codex / Phase 3 시작 = Claude 모두 고정.

파싱 실패 (사양서 누락, 잘못된 옵션 형식 등) 시 사용자에게 사용법을 알리고 즉시 중단.

## 2. 사전 점검 (preflight)

기존 `/codex-cycle` §2 절차 그대로 + 본 모드 추가 점검:

1. `PROJECT_ROOT` 기록 — 본 프로젝트에서는 `D:/Github/Proto_NAVI/Proto_NAVI`
2. `git rev-parse --show-toplevel` 실행 — `GIT_TOPLEVEL` 기록. cwd 가 Git 작업 트리 밖이면 즉시 중단
3. 사양서가 PROJECT_ROOT 기준 경로로 존재하는지 확인. 절대 경로면 PROJECT_ROOT prefix 제거하여 정규화
4. `codex --version` 실행 — Codex CLI 인스톨 확인. 0.125.0 미만이면 중단
5. settings.json allowlist 의 `Bash(codex exec:*)` 패턴 검증은 별도 수행 안 함 — 첫 호출 시 권한 prompt 발생 여부로 자동 판정

**§ 구현 파일 명세 사전 검사**: 본 모드는 사양서가 진입 시점에 § 구현 파일 명세 표를 가질 필요 **없음** (Phase 1 사이클 중 양측이 작성하는 게 정상). 사전 점검에서 표 부재는 정상.

상세는 [`docs/ai-infra/codex-cycle/preflight-guide.md`](../../docs/ai-infra/codex-cycle/preflight-guide.md) 참조.

## 3. 사이클 초기화

### 3.1 슬러그 + 로그 파일 경로 결정

사양서 파일명 stem 에서 [`log-template.md`](../../docs/ai-infra/codex-cycle/log-template.md) §2.3 deterministic 알고리즘으로 슬러그 생성.

로그 파일 경로: `docs/dev-plans/{YYYY-MM-DD}_codex-cycle-coding-{슬러그}.md` (모드 prefix `coding-` 추가). 충돌 시 `-2`, `-3` 접미사.

### 3.2 `.navi-codex-cycle/` 폴더 보장 + .gitignore 등록 검증

기존 `/codex-cycle` §3.2 절차 그대로. cycle-N 산출물 슬롯 충돌 정책 + Write 도구 패턴 + .gitignore 등록 권장 모두 동일.

### 3.3 세션 lock 작성

[`session-lock.md`](../../docs/ai-infra/codex-cycle/session-lock.md) 사양 따름 + 본 모드 추가 필드:

1. **session_id 생성** — `{ISO 8601 timestamp with - separators}_{대상 슬러그}` 형식
2. **자기 `allowed_write_set` 계산** — 초기 (Phase 1) = `[<사양서>, <로그>]`. Phase 2 진입 시 § 구현 파일 명세 표 모든 경로 추가 (§5)
3. **자기 lock 원자적 publish** — 임시 파일 → flush/fsync → publish. 본 모드는 추가 필드 명시:
   - `current_phase: "phase-1"` (initial)
   - `mode: "coding"`
   - `cycles_spec: <N>`, `cycles_impl: <M>`, `build_enabled: <true|false>`
4. **활성 lock 스캔** — audit/coordination 자료
5. publish 실패 시 콘솔 경고만 출력 + cycle 정상 시작

### 3.4 dirty tree baseline 캡처 + 사용자 확인

기존 `/codex-cycle` §3.3 그대로. baseline 캡처 + 사용자 진행 의사 확인. audit-only 정책 (abort 안 함).

### 3.5 글로벌 카운터 초기화

본 모드는 [`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §9.0 의 **이중 카운터** 사용:

- **글로벌 카운터 N** = `.navi-codex-cycle/cycle-{N}-*.txt` 산출물 파일명. 1부터 단조 증가, Phase 무관
- **Phase-local 카운터 K** = 로그 sub-section 헤더 `### 사이클 K — Claude/Codex` 의 K. Phase 별 1부터 카운트

cycle 시작 시 N=1, K=1, current_phase=phase-1 으로 초기화.

### 3.6 로그 파일 초기 작성

[`log-template.md`](../../docs/ai-infra/codex-cycle/log-template.md) §3 스켈레톤 + 본 모드 섹션 구조 ([`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §9.1 참조):

- 메타 표 (대상 사양서, 모드 = `coding`, --cycles-spec / --cycles-impl / --build / --note 등)
- 진입 시 dirty tree baseline 표
- `## Phase 1 — 사양서 정합성 검토` 헤더 (이후 사이클 섹션이 본 헤더 아래에 추가됨)

---

## 4. Phase 1 — 사양서 정합성 검토 루프

`--cycles-spec` 도달 또는 양측 연속 "no further changes" 수렴 + 명세 표 파싱 성공 시 종료.

### 4.1 매 턴 진입 가드 스냅샷

기존 `/codex-cycle` §4.1 그대로. tracked + untracked 두 출력 합쳐 진입 스냅샷 보존. lock heartbeat 갱신.

### 4.2 Claude 턴 절차 (Phase 1)

본 턴이 Claude 면 (사이클 1 Claude / 사이클 K Claude):

1. 직전 사이클 로그의 Codex 섹션 (있을 경우) 읽음
2. 우선 처리 항목 식별: Codex 의 "다음 차수 (Claude) 요청 사항" + 사용자 인터젝션 + 글로벌 노트
3. 거부 항목 재제기 차단
4. 사양서 Read → 검토 → 갭 / 모순 / 개선점 식별
5. **§ 구현 파일 명세 강제 (3단계)** 적용 ([`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §5):
   - 사이클 1 ~ 마지막-1: 가벼운 안내 (사양서에 표 없으면 검토 우선순위에 추가)
   - 마지막 사이클 (K == cycles-spec): 표 부재 시 본 turn 에서 직접 추가 + 형식 검증
6. 수정 적용: Edit 도구로 사양서 직접 수정
7. **로그 작성**: 본 turn 섹션 append (`### 사이클 K — Claude — <ISO 시각>` 헤더 + 변경 요지 / 수용·거부 지적 / 사용자 인터젝션 / 다음 차수 요청 / 변경 범위 가드 결과 / 수렴 시그널)
8. **턴 종료 가드** (4.4)

### 4.3 Codex 턴 절차 (Phase 1)

본 턴이 Codex 면 (사이클 K Codex):

1. **prompt 파일 작성**:
   - [`codex-turn-prompt-template.md`](../../docs/ai-infra/codex-cycle/codex-turn-prompt-template.md) Read → BEGIN/END 마커 사이 본문 추출
   - 변수 치환: `{CYCLE_NUM}` = K, `{MAX_CYCLES}` = cycles-spec, `{TARGET}` = 사양서, `{GLOBAL_NOTE}` = `--note`, `{PREV_CLAUDE_LOG}` = 직전 Claude 섹션 (10KB cap), `{LOG_FILE}` = 로그 파일
   - **`{SPEC_GAP_CHECKLIST}`** (`codex-turn-prompt-template.md §4.6`) — coding 모드 anchor 는 항상 사양서이므로 항상 주입: `docs/ai-infra/spec-quality/spec-gap-checklist.md` 의 `<!-- CODEX_INJECT_BEGIN -->` ~ `<!-- CODEX_INJECT_END -->` 구간(마커 줄 제외) 추출하여 치환
   - **본 모드 추가 변수**: `{MODE}` = `coding`, `{CODING_PHASE}` = `phase-1`, `{IS_LAST_PHASE1_CYCLE}` = `true` (K == cycles-spec) / `false`
   - **`{IS_LAST_CYCLE}` (cross-evaluation 분기)** = **Phase 1 은 항상 `false`** (`coding-mode-spec.md §5.4.4` 의도된 비대칭 — Phase 3 마지막 사이클에서 한 번에 평가). Phase 1 prompt 에 `<!-- LAST_CYCLE_ONLY_*-->` sentinel 항상 제거
   - **변수 치환 → sentinel 블록 제거 순서 강제**: (1) 모든 `{...}` 변수 먼저 치환 → (2) 변수 값에 따라 sentinel 블록 포함/제거 (외곽 `<!-- CODING_MODE_ONLY_BEGIN -->` 부터, 그 다음 nested `<!-- CODING_PHASE1_ONLY_*-->` / `<!-- CODING_PHASE1_LAST_CYCLE_*-->`, 마지막 `<!-- LAST_CYCLE_ONLY_*-->`)
   - 결과를 Write 도구로 `.navi-codex-cycle/cycle-{N}-prompt.txt` 저장 (글로벌 카운터 N 사용)

2. **codex exec 호출** ([호출 표준](../../docs/ai-infra/codex-cycle/codex-call-standard.md) §2.1 그대로 — Bash timeout 1800000ms / 30분):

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

3. **응답 검증**: exit code / output.txt 부재 / 50KB 초과 / 5섹션 헤더 누락 / stderr 에러 키워드 — 비정상 시 cycle 중단

4. **응답을 로그에 정리**: cycle-{N}-output.txt Read → 5섹션 추출 → 로그 sub-section append

5. **턴 종료 가드** (4.4)

### 4.4 변경 범위 가드 (audit-only)

[`codex-call-standard.md`](../../docs/ai-infra/codex-cycle/codex-call-standard.md) §4.4 + [`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §8 그대로:

- 파일명 set 가드 (audit): write set 안 / 밖 N건. 밖 발견 시 audit log + 콘솔 1줄 요약. **abort 안 함**
- Hash 가드 (audit): baseline 변경 시 audit log 기록. **abort 안 함**

Phase 1 write set = `[<사양서>, <로그>, .navi-codex-cycle/cycle-{N}-*.txt]`.

### 4.5 Phase 1 종료 조건 (수렴 시그널 게이트)

종료 조건:
- 사이클 한도 (`--cycles-spec`) 도달
- 양측이 **연속으로** "no further changes" 출력 + 사양서 § 구현 파일 명세 파싱 성공
- Bash timeout 30분 초과 / Codex 출력 50KB 초과 / 사용자 Esc / codex exec 비정상 — 모두 사이클 중단

**수렴 시그널 게이트**: 양측 연속 "no further changes" 출력 시점에 슬래시 커맨드가 사양서를 immediate 파싱 (§5 알고리즘):
- 표 부재 / 파싱 실패 → 수렴 시그널 무시 + 추가 사이클 진입 (사이클 한도 도달까지)
- 한도 도달 시점에도 표 부재 → Phase 2 진입 차단 + 사용자 보고 후 종료. lock `status="aborted"` + 종료 사유 `"Phase 1 한도 도달 + § 구현 파일 명세 부재"` 기록

---

## 5. Phase 1 → Phase 2 게이트 — § 구현 파일 명세 파싱

[`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §4.2 의 **결정적 알고리즘 11단계** 그대로 따름:

1. **fenced code block 제외**: ``` / `~~~` fence 내부 라인 제외 (CommonMark 0.30: leading whitespace 0~3개 / fence char 일치 / 종료 fence char 개수 시작 이상)
2. **헤더 grep**: 정규식 `^##\s+(\d+\.\s+)?구현\s+파일\s+명세\s*$` (NFC 정규화 후 매칭, 숫자 prefix optional)
3. **헤더 중복**: 첫 매치만 사용 + 콘솔 워닝
4. **헤더 ~ 표 시작 사이 본문 허용**: 본문 텍스트 (cross-ref / 설명 / 인용 등) 허용. 표 시작 = step 5 정규식 매칭 첫 라인. 거리 cap 100라인 (또는 다음 `^#` 헤더 도달 시 파싱 실패)
5. **표 시작 판정**: 헤더 라인 정규식 `^\|\s*경로\s*\|\s*분류\s*\|\s*의도\s*\|\s*$` + separator 정규식 `^\|\s*:?-{3,}:?\s*\|\s*:?-{3,}:?\s*\|\s*:?-{3,}:?\s*\|\s*$`
6. **표 끝 판정**: 빈 라인 1개 또는 다음 `^#` 헤더 또는 EOF
7. **행 파싱**: `|` split → 양 끝 빈 토큰 제거 → 3 토큰 검증
8. **분류 컬럼**: `신규` / `수정` / `삭제` 정확 일치 enum
9. **경로 컬럼**: PROJECT_ROOT 기준 정규화 + escape / 다른 드라이브 / Windows reserved name 차단
10. **중복 행**: 마지막 행만 채택 + 워닝
11. **빈 표**: 행 0개면 파싱 실패

파싱 실패 시:
- 사용자에게 실패 사유 명시 + Phase 2 진입 안 하고 종료
- lock `status="aborted"` + 종료 사유 `"§ 구현 파일 명세 파싱 실패"` 기록
- Phase 1 결과 (사양서 변경) 는 보존

파싱 성공 시:
- 모든 경로를 Phase 2 / Phase 3 **공통 write set** 에 추가
- lock `allowed_write_set` 갱신 (사양서 + 로그 + 명세 표 모든 경로)
- lock `current_phase = "phase-2"` 갱신 + heartbeat 갱신 (3개 필드 원자적)
- 콘솔 1줄 알림: `[codex-cycle-coding] Phase 2 진입 — write set: <N> files. Codex 1차 구현 시작 (timeout 30분, 중단 = Esc)`

**사용자 Esc 안전판** ([`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §3): 별도 인터럽트 API 안 만듦. 콘솔 알림 직후부터 다음 장기 작업 (codex exec / Scripts/build.bat) 완료 전까지 사용자가 Claude Code 일반 Esc / 명시적 중단 시 orchestrator 가 Phase 진입/호출 중단 + lock `status="aborted"` 후 종료.

---

## 6. Phase 2 — Codex 1차 구현 (단일 턴)

### 6.1 글로벌 카운터 증분

Phase 1 마지막 글로벌 N 다음 값을 Phase 2 단일 턴 cycle 번호로 사용. 예: Phase 1 cycle 1~6 (글로벌 N=1~6) 후 Phase 2 = N=7.

### 6.2 prompt 파일 작성

[`codex-impl-prompt-template.md`](../../docs/ai-infra/codex-cycle/codex-impl-prompt-template.md) Read → BEGIN/END 마커 사이 본문 추출 → §2 변수 8종 치환:

- `{CYCLE_NUM}` = 글로벌 N
- `{SPEC_FILE}` = 사양서 경로
- `{GLOBAL_NOTE}` = `--note`
- `{SPEC_BODY}` = 사양서 전체 본문 (25KB cap)
- `{IMPL_TABLE}` = §5 파싱 결과를 정규화된 표 형식으로 (codex-impl-prompt-template.md §4.4 참조)
- `{PHASE1_LAST_CLAUDE}` = Phase 1 마지막 Claude 턴 본문 (5KB cap)
- `{PHASE1_LAST_CODEX}` = Phase 1 마지막 Codex 턴 본문 (5KB cap)
- `{LOG_FILE}` = 로그 파일 경로

총 prompt 크기 50KB cap. 초과 시 SPEC_BODY → PHASE1_LAST_* 순으로 truncate.

결과를 Write 도구로 `.navi-codex-cycle/cycle-{N}-prompt.txt` 저장.

### 6.3 codex exec 호출

[호출 표준](../../docs/ai-infra/codex-cycle/codex-call-standard.md) §2.1 그대로. Bash timeout 1800000ms (30분).

### 6.4 응답 검증

- exit code 비정상 → Phase 3 진입 안 하고 종료, 사유 "Phase 2 codex exec 비정상 종료"
- output.txt 부재 또는 50KB 초과 → 종료, 사유 "Phase 2 출력 임계 초과" 또는 "응답 형식 오류"
- 5섹션 헤더 (`### 구현 요지` / `### 신규 파일` / `### 수정 파일` / `### 미구현 / 부분 구현` / `### 다음 차수 (Claude) 요청 사항`) 중 하나라도 누락 → 종료, 사유 "Phase 2 응답 형식 오류"
- stderr 에러 키워드 — 정상 세션 echo 무시, 명시적 panic/error 만 1줄 요약 로그 기록

### 6.5 응답을 로그에 정리

cycle-{N}-output.txt Read → 5섹션 추출 → 로그에 `## Phase 2 — Codex 1차 구현 (단일 턴)` + `### Phase 2 — Codex` sub-section append.

### 6.6 Phase 3 자동 진입

종료 시점에 명세 표의 모든 파일이 working tree 에 존재하지 않아도 abort 안 함 (Codex 미구현 항목은 Phase 2 응답의 `### 미구현 / 부분 구현` 에 보고됨, Phase 3 Claude 턴이 후속 작업).

자동 전환 콘솔 알림: `[codex-cycle-coding] Phase 3 진입 — 구현 검토 사이클 시작 (cycles 한도: M, --build: <on|off>)`.

lock `current_phase = "phase-3"` 갱신 + heartbeat (allowed_write_set 유지).

---

## 7. Phase 3 — 구현 검토 사이클 루프

### 7.1 흐름

1. Phase 2 종료 직후 자동 진입
2. **시작 측 = Claude** (Phase 2 산출 코드 첫 검토 책임)
3. 기존 검토 사이클과 거의 동일. 차이점:
   - **write set 확장**: Phase 2 와 동일 (명세 표 모든 파일 + 사양서 + 로그 + cycle 산출물)
   - **검토 대상**: 사양서 + 코드 양측 (Claude 턴은 Phase 2 산출 코드를 사양서와 대조하면서 갭 / 회귀 / 코딩 규칙 위반 식별)
   - **사양 ↔ 코드 cross-check 가드 자동 활성** ([`codex-turn-prompt-template.md`](../../docs/ai-infra/codex-cycle/codex-turn-prompt-template.md) §"사양 ↔ 코드 cross-check 가드")

### 7.2 매 턴 절차

- Phase-local K = 1 부터 매 사이클 증분
- 글로벌 N = Phase 2 N + 1 부터 매 turn (Claude / Codex 모두) 증분
- Claude 턴: 기존 codex-cycle.md §4.2 + 본 모드 추가 단계 (7.3 빌드 통합)
- Codex 턴: 기존 codex-cycle.md §4.3 + prompt 변수 `{MODE}=coding` + `{CODING_PHASE}=phase-3`
- **`{IS_LAST_CYCLE}` (cross-evaluation 분기)** = `true` if `K == cycles-impl` (Phase 3 마지막 사이클), else `false`. 마지막 사이클의 양측 turn 모두 prompt 6번째 섹션 `### 상대 측 시행착오 평가 + 개선안` 활성 — Codex 가 Claude 시행착오 평가 (Codex 턴), Claude 가 Codex 시행착오 평가 (Claude 턴, 로그 sub-section 직접 작성). cross-evaluation 메커니즘 = `coding-mode-spec.md §5.4` 단일 출처. 응답 검증도 마지막 cycle 만 6섹션 헤더 확인 (codex-cycle.md §4.3 응답 검증 sentinel 분기 그대로 적용)

### 7.3 빌드 통합 (`--build`)

[`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §7.2 그대로:

- 활성 시: 매 **Claude 턴 종료 가드 통과 직후 ↔ 다음 Codex prompt 작성 직전** 빌드 실행
  - 명령: `powershell.exe -Command .\Scripts\build.bat`
  - timeout: **3600000ms (60분)** — `codex exec` 30분과 별개
  - 결과 저장: `.navi-codex-cycle/cycle-{N}-build.log` (stdout + stderr combined)
  - lock `runtime_artifacts` 에 build log 경로 추가

- 빌드 실패 시 다음 Codex prompt 의 `## 직전 빌드 에러` 절 생성 알고리즘:
  1. combined log 에서 에러 키워드 정규식 `(?i)(error\s+(C\d+|MSB\d+|LNK\d+|UHT\d+)|fatal error|LINK : fatal|AutomationTool exiting with ExitCode|Build failed|FAILED:)` 매칭 라인
  2. 매칭 라인 + 앞뒤 2줄 context, 최대 40개
  3. combined log 마지막 80줄
  4. 전체 12KB cap, 초과 시 앞부분에 `(... 빌드 로그 일부 생략 ...)`
  5. 키워드 매칭 0개여도 마지막 80줄 포함

- 빌드 성공 시: 다음 Codex prompt 에 `## 직전 빌드: 성공` 1줄만 기록. 에디터 launch 안 함

- 빌드 실패 N회 연속 시 자동 종료: **현재 사양 미정** ([`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §12.2 후속 운영 항목). 현재 default = audit-only 계속

### 7.4 Phase 누적 diff ledger

[`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §8.2 그대로:

- 기준 스냅샷: Phase 2 진입 직전 write set 의 각 파일 상태/hash
- 매 턴 종료 스냅샷: Phase 2 종료 후 + Phase 3 매 턴 종료 후
- 두 종류 diff: `직전 턴 대비 변경` + `Phase 2 진입 대비 누적 변경`
- snapshot id: `phase2-entry` / `phase2-exit` / `phase3-{K}-{side}-exit` / `build-{N}-pre`
- 변경 없는 파일 row 생략. 모두 변경 없음 시 `(변경 없음)` 1줄로 압축
- `.navi-codex-cycle/**` runtime artifact + build log 는 ledger 에서 제외

### 7.5 Phase 3 종료

- 양측 연속 "no further changes" 또는 `--cycles-impl` 도달
- Phase 1 종료 사유 enum 그대로 적용 (codex exec 비정상 / 응답 형식 오류 / 출력 임계 / Bash timeout / 사용자 Esc)

---

## 8. 종료 처리

[`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) §9.1 + 기존 `/codex-cycle` §5 종료 처리 통합:

1. **baseline 표 종료 hash 컬럼 채움** — baseline 24개 (또는 진입 시 캡처한 N개) 모두에 hash-object 재실행
2. **Phase 누적 diff ledger 최종 정리** — Phase 2 진입 ~ Phase 3 마지막 턴 누적 변경 1회 정리하여 로그 끝에 append
3. **로그 종료 요약 작성**:
   - 종료 사유 (양측 합의 수렴 / cycles 도달 / 사용자 중단 / 빌드 실패 / 기타)
   - 총 실행 사이클 수 (Phase-local Phase 1 + Phase 3, 총 turn = N) + 글로벌 카운터 N 최종값
   - 변경 라인 수 (사양서 기준 + 명세 표 파일 별)
   - 빌드 최종 상태 (Phase 3 마지막 빌드 성공/실패, --build off 면 "off")
   - 가드 audit 요약 (write set 밖 변경 N건 / Hash 변경 M건)
   - 핵심 결정 사항
   - 후속 작업 제안
4. **Lock status 갱신**: 정상 종료 → `"completed"` / 비정상 종료 → `"aborted"` + `current_phase` 마지막 값 유지 + last_heartbeat 갱신
5. **사용자에게 결과 요약 출력**:
   - 종료 사유 + 사이클 수 (Phase 별)
   - 로그 파일 경로
   - lock 파일 경로
   - 후속 작업 옵션 제안 (커밋 / 추가 사이클 / 다른 사양서)

6. **(mandatory) cycle log 흡수 검토 + 폐기** — Phase 1 + Phase 2 + Phase 3 모두 양측 수렴 + 정합 verify 완료 시점에 적용:
   - log 본문 critical review — "본 cycle 외 이후 작업에서 참고할 만한 내용 중 사양서에 흡수되지 않은 항목" 식별 (옵션 비교·반려 사유 / 사용자 결정 인용 / 정밀 운영 정책 등. process audit·write-set 가드·hash 비교는 흡수 대상 아님)
   - 흡수 가능 항목 발견 시 → 해당 사양서에 추가 (§ 위치 정합)
   - 사양서 grade 가 아닌 후속 작업 핸드오프 (smoke test pending / commit 분리 / 별도 결정 항목 등) → MEMORY.md 핸드오프 또는 별도 dev-plan 으로 이전
   - log 파일 폐기 (`rm docs/dev-plans/{date}_codex-cycle-coding-{slug}.md`). `.navi-codex-cycle/cycle-*-*.txt` 런타임 산출물은 폐기 대상 아님 (이미 gitignored)
   - 상세 룰 → `~/.claude/projects/D--Github-Proto-NAVI/memory/feedback_cycle-log-discard-after-absorption.md` (사용자 정정 2026-05-10 — Phase 1+2+3 모두 완료 시점 적용 의무)

---

## 9. 핵심 룰 (매 턴 적용)

[`coding-mode-spec.md`](../../docs/ai-infra/codex-cycle/coding-mode-spec.md) + 기존 `/codex-cycle` §6 룰 통합:

1. **거부 항목 재제기 금지** — 새 근거 없으면 동일/유사 지적 다시 안 올림
2. **다음 차수 요청 우선** — 직전 측의 "다음 차수 요청 사항" 본 턴 최우선
3. **수렴 시그널 명시** — 매 검토 턴 종료 시 "no further changes" 또는 "continue" 표기 (Phase 2 단일 턴은 수렴 시그널 없음)
4. **로그 작성 의무** — 본인 측 사이클 섹션 작성 후에만 다음 턴
5. **글로벌 노트 준수** — `--note` 내용이 검토 초점 우선
6. **Phase 2 코딩 규칙 준수** — CLAUDE.md C++ 규칙 (Allman / Tab / 한국어 주석 / PascalCase·_camelCase / TObjectPtr / .generated.h 마지막 / if 블록 / 패키징/쿠킹 안전성) 모두 준수
7. **Phase 2 wiki/develop-history 참조 의무** — 기존 시스템 (GAS / NaviResourceSubsystem 등) 건드릴 때

---

## 10. 에러 처리 요약

| 에러 | 대응 |
|------|------|
| 인자 파싱 실패 | 사용법 안내 후 즉시 중단 |
| 사양서 부재 | 경로 확인 요청 후 중단 |
| codex 인식 실패 | preflight-guide.md §2 안내 후 중단 |
| Bash 권한 prompt 발생 | `/update-config` 로 `Bash(codex exec:*)` 추가 안내 후 중단 |
| Phase 1 codex exec exit code 비정상 | stderr 1줄 요약 + 종료, lock status=aborted |
| Phase 1 Codex 응답 형식 오류 | 누락된 5섹션 헤더 보고 + 종료 |
| Phase 1 Bash timeout 30분 초과 | 종료, `--cycles-spec` 축소 권장 |
| Phase 1 Codex 출력 50KB 초과 | 종료, output.txt 사용자 안내 |
| **Phase 1 한도 도달 + § 구현 파일 명세 부재** | Phase 2 진입 차단 + 종료 사유 "§ 구현 파일 명세 부재" + 사용자 보고 |
| **Phase 1 → Phase 2 게이트 § 구현 파일 명세 파싱 실패** | Phase 2 진입 차단 + 파싱 실패 사유 사용자 보고 + 종료 |
| Phase 2 codex exec 비정상 종료 | Phase 3 진입 차단 + 종료, lock status=aborted |
| Phase 2 응답 형식 오류 (5섹션 누락) | Phase 3 진입 차단 + 종료, 누락 섹션 보고 |
| Phase 2 Bash timeout 30분 초과 | Phase 3 진입 차단 + 종료, sub-spec 단위 분할 권장 |
| Phase 2 출력 50KB 초과 | Phase 3 진입 차단 + 종료, output.txt 안내 |
| Phase 3 codex exec / 응답 / timeout / 출력 임계 | Phase 1 동일 처리 |
| **Phase 3 빌드 timeout 60분 초과 (`--build`)** | 해당 빌드 결과 = "timeout" 으로 다음 Codex prompt 첨부 + 사이클 계속 |
| 사용자 Esc / 명시적 중단 | 종료 사유 "사용자 Esc" + lock status=aborted |
| 파일명 set 가드 / Hash 가드 audit | audit-only 정책 — abort 안 함. audit log + 콘솔 1줄 요약. 사용자 cycle 종료 후 `git diff` 로 직접 검토 |
