# /kanban-list — NAVI Proto1 Issue Kanban 현황 조회

`Proto1 Polishing Issue` 시트의 이슈 현황을 Claude Code 에서 바로 조회한다. `/kanban-add` · `/kanban-update` · `/kanban-show` (단일 이슈 상세) 와 페어.

내부: `Tools/kanban/kanban_list_issues.py` (Sheets API 읽기).
상세 문서: [`docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md`](../../docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md)

## 사용법

```
/kanban-list                 내 활성 이슈 (완료 제외)
/kanban-list 진행중            특정 상태만
/kanban-list 전체              모든 담당 + 완료 포함
/kanban-list P1 마감 지난 것    우선순위·마감 필터
/kanban-list 진행중 상세히       필터 결과를 전체 컬럼으로
```

## 이 명령 진입 시 Claude 절차

1. `$ARGUMENTS` 를 필터로 해석한다:
   - 상태 단어(`Backlog`/`Open`/`중요`/`진행중`/`완료`/`종료`) → `--status`
   - "내"/"나"/명시 없음 → `--mine`, "전체"/"모두"/"all" → (mine 없이) `--all`
   - 사람 이름 → `--assignee <이름>`, "보고자 <이름>" → `--reporter <이름>`
   - `P0`/`P1` 등 우선순위 → `--priority 0,1`
   - "마감 지난"/"기한 초과" → `--overdue`, "마감 N일 이전/이후" → `--due-before`/`--due-after` (YYYY-MM-DD)
   - "최근 수정"/"N일 이후 수정" → `--modified-since` (YYYY-MM-DD)
   - "상세히"/"전체 컬럼"/"내용까지" → `--full` (전체 21컬럼, 빈 컬럼 생략)
2. 기본은 **내 담당 + 완료 제외**로 조회한다 (`--mine`). "전체"류 요청이면 `--mine` 빼고 필요 시 `--all`. 완료 판정은 `완료`/`종료` 두 표기 모두.
3. 실행:
   ```bash
   python Tools/kanban/kanban_list_issues.py [--mine] [--all] [--status <상태>] [--assignee <이름>] \
       [--reporter <이름>] [--priority <0,1>] [--due-before <날짜>] [--due-after <날짜>] [--overdue] \
       [--modified-since <날짜>] [--full] [--limit <N>]
   ```
4. 출력(ID/상태/우선순위/제목/담당/마감, `--full` 이면 전체 컬럼 블록)을 사용자에게 그대로 정리해 보여준다. 단일 이슈를 지목하면 `/kanban-show <ID>` 로 안내. 필요하면 후속으로 `/kanban-update <ID>` 를 제안.

## 참고

- 우선 순위 표기: `P0`=highest / `P1`=high / `P2`=medium / `P3`=low.
- 읽기 전용 — 시트 변경 없음.
