# /kanban-show — NAVI Proto1 Issue Kanban 이슈 상세 조회

지정한 이슈의 **시트 전체 컬럼**(내용 / 기획 의도 및 재현 방법 / 작업 기록 / AI 분석 등 21컬럼)을 Claude Code 에서 바로 조회한다. `/kanban-list` (목록) 의 상세 페어.

내부: `Tools/kanban/kanban_list_issues.py --id <ID> --full` (Sheets API 읽기, list 와 CLI 공유).
상세 문서: [`docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md`](../../docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md)

## 사용법

```
/kanban-show B68           지정 이슈 전체 컬럼 상세
/kanban-show B68,125       복수 이슈 한 번에
```

## 이 명령 진입 시 Claude 절차

1. `$ARGUMENTS` 에서 이슈 ID 를 추출한다 (`B68`, `125` 형태, 쉼표/공백 구분 복수 허용). ID 가 없으면 어떤 이슈인지 1줄 질문.
2. 실행:
   ```bash
   python Tools/kanban/kanban_list_issues.py --id <ID[,ID...]> --full
   ```
   - ID 지정 조회는 완료(종료) 이슈도 포함하며 다른 필터를 무시한다.
   - 구조화 처리가 필요하면 `--format json` (전체 컬럼이 헤더명 키로 나옴).
3. 출력을 사용자에게 정리해 보여준다 — `내용`/`기획 의도 및 재현 방법` 은 요약하지 말고 온전히 전달하고, 빈 컬럼은 생략된 상태 그대로 둔다.
4. 필요하면 후속으로 `/kanban-update <ID>` (진행/해결 처리) 를 제안.

## 참고

- 우선 순위 표기: `P0`=highest / `P1`=high / `P2`=medium / `P3`=low.
- 읽기 전용 — 시트 변경 없음.
