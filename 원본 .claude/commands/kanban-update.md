# /kanban-update — NAVI Proto1 Issue Kanban 이슈 진행/해결 처리

지정한 이슈의 상태를 바꾸고 작업 기록을 덧붙인다. `/kanban-add` · `/kanban-list` 와 페어.

내부: `Tools/kanban/kanban_update_issue.py` (변경 셀만 부분 업데이트, 수식/타 셀 보존).
상세 문서: [`docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md`](../../docs/ai-infra/google-apps-script-kanban/kanban-add-issue-cli.md)

## 사용법

```
/kanban-update 115 진행중 빌드 통과, PIE 검증 중
/kanban-update 115 완료 PIE 검증 통과, 커밋 완료
/kanban-update 115 우선순위 높음
```

첫 토큰은 **이슈 ID(필수)**, 그다음 상태/우선순위 키워드, 나머지는 작업 메모.

## 이 명령 진입 시 Claude 절차

1. `$ARGUMENTS` 파싱:
   - 첫 번째 토큰 = **이슈 ID** (필수). 없으면 사용자에게 ID를 묻거나 `/kanban-list` 로 찾도록 안내.
   - 상태 키워드 → `--status` (`진행/진행중`→`진행중`, `완료/해결/끝`→`완료`, `보류`→`Backlog`, `열림`→`Open`, `중요`→`중요`).
   - "우선순위 최상/높음/보통/낮음" → `--priority 0/1/2/3`.
   - 담당자 변경 언급 → `--assignee <이름>`.
   - 제목 변경/오타 수정 언급 → `--title "<새 제목>"`.
   - 나머지 서술 → `--note`.
2. 변경 요약을 **1줄 확인**으로 보여준 뒤 실행. 파괴적이지 않으나(부분 셀 업데이트) 상태/해결 처리는 의미가 크므로 확인 권장. `--dry-run` 으로 먼저 미리보기 가능.
3. 실행:
   ```bash
   python Tools/kanban/kanban_update_issue.py <ID> [--status <상태>] [--priority <0-3>] [--assignee <이름>] [--title "<새 제목>"] [--note "<메모>"] [--by "<처리자>"]
   ```
4. 결과(갱신 셀 수)를 보고. ID를 못 찾으면(2) `/kanban-list` 로 올바른 ID 확인을 안내.

## 참고

- 상태 enum: `Backlog`/`Open`/`중요`/`진행중`/`완료`. 우선순위: `0`=highest~`3`=low.
- 작업 기록에 `[시각] 처리자 - 상태: 이전 -> 새 / 메모` 형식 로그가 자동 append 되고, `최종 수정` 갱신.
- **자동화**: 상태 전이는 기본으로 보드 write 라우트(`updateStatus`)로 서버측 실행하여 **Slack 알림 · 트리아지 큐 · 타임라인이 native 발화**한다(Apps Script 재배포 선행 필요, 미배포 시 직접 갱신 폴백 = 조용히). `--direct` 로 조용히 강제. 우선순위/담당자/제목 변경은 라우트 미지원 → 직접 갱신(조용히).
