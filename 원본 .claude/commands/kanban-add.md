# /kanban-add — NAVI Proto1 Issue Kanban 표준 이슈 등록

`Proto1 Polishing Issue` 시트에 이슈 1건을 등록한다. 모든 멤버 공용 표준 등록 방법.

내부적으로 `Tools/kanban/kanban_add_issue.py` (Sheets API append) 를 호출한다.
상세 문서: [`docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md`](../../docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md)

## 사용법

**(A) 인자 없이** — 현재 세션의 작업 주제를 그대로 등록:

```
/kanban-add
```

**(B) 이슈를 직접 서술** — `/kanban-add` 뒤에 자연어로:

```
/kanban-add 보스 2페이즈 진입 시 카메라가 튄다. 버그, 우선순위 높음. 재현: HP 50% 이하로 낮춰 페이즈 전환 유도
```

## 이 명령 진입 시 Claude 절차

0. **`$ARGUMENTS` 가 비어 있으면 (인자 없이 `/kanban-add` 만 호출)** → **현재 세션의 작업 주제를 그대로 이슈로 등록**한다:
   - 제목 = 이번 세션의 핵심 작업 주제 1줄 (여러 주제면 가장 중심 주제 하나, 나머지는 내용에).
   - 내용 = 세션에서 무엇을 했는지 + 남은 작업(있으면) 요약. 관련 사양/문서 경로가 있으면 포함.
   - 분류/우선순위/상태 = 작업 성격에 맞게 추정(버그성이면 Bug, 진행 중이면 상태 `진행중` 등). 애매하면 기본값(Task/2/Backlog).
   - 보고자 = 기본값(자동). 매핑 결과를 **1줄 확인** 후 등록.
1. `$ARGUMENTS` 가 있으면 그 이슈 서술을 아래 필드로 매핑한다. **미지정 필드는 기본값**을 쓰고, 제목만 필수다.
2. 매핑 결과를 **1줄 확인**으로 사용자에게 보여준 뒤(제목/분류/우선순위/상태/담당·보고), 바로 실행한다. 자명하면 확인 생략 가능.
3. 아래 명령을 Bash 로 실행 (한 줄):
   ```bash
   python Tools/kanban/kanban_add_issue.py --title "<제목>" [--category <분류>] [--priority <0|1|2|3>] [--status <상태>] [--content "<내용>"] [--repro "<재현/기획의도>"] [--reporter "<보고자>"] [--assignee "<담당자>"] [--start-date <YYYY-MM-DD>] [--due-date <YYYY-MM-DD>] [--work-note "<메모>"]
   ```
4. 출력의 `[ID]` 와 `updatedRange` 를 사용자에게 보고한다.
5. 실패 시(HTTP 4xx/설정 부족) 에러 메시지를 그대로 전달하고 문서의 "사전 준비" 를 안내한다.

## 필드 규약 (Code.gs 단일 출처)

- **우선 순위**: `0`=highest / `1`=high / `2`=medium / `3`=low. 기본 `2`. ("긴급/최상"→0, "높음"→1, "보통/미지정"→2, "낮음"→3)
- **상태**: `Backlog` / `Open` / `중요` / `진행중` / `완료`. 기본 `Backlog`. (등록 시 대부분 Backlog)
- **분류**: 자유 (예: `Task` / `Bug`). 기본 `Task`.
- **보고자/담당자**: 미지정 시 `KANBAN_DEFAULT_MEMBER` 환경변수 → `git config user.name` 순으로 자동. 담당자 미지정 시 보고자와 동일.

## 매핑 힌트 (자연어 → 인자)

- "버그" / "bug" / "안 돼요" / "크래시" → `--category Bug`
- "작업" / "기능" / "추가" → `--category Task`
- "긴급"/"최우선" → `--priority 0`, "높음" → `--priority 1`, "낮음"/"나중" → `--priority 3`
- "재현:" / "재현 방법" / "기획 의도" 뒤 문장 → `--repro`
- 나머지 설명 본문 → `--content`
- 날짜 언급("~까지") → `--due-date`

## 주의

- 기본으로 보드 write 라우트를 통해 `createIssue` 를 서버측 실행하여 **Slack 알림 / 트리아지 큐가 native 발화**한다. 단 **Apps Script 재배포가 선행돼야** 활성화되며(미배포 시 자동으로 직접 append 폴백 = 조용히 등록), 조용히 넣으려면 `--direct`. 상세: 문서 "자동화 발화" 절.
- 먼저 `--dry-run` 을 붙여 구성될 내용만 확인할 수 있다 (등록 안 함).
