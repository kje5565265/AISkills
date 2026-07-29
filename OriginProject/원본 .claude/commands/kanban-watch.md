# /kanban-watch — Kanban 정밀 트리아지 background polling 진입

본 슬래시 명령은 Apps Script 큐를 background polling 하다가 항목 발생 시에만 `/kanban-deep-triage` 를 호출하는 long-running watcher 를 시작합니다. **idle 상태 (큐 비어있음) 에서 Claude conversation turn 을 소비하지 않습니다.**

사양서: [`docs/ai-infra/google-apps-script-kanban/kanban-claude-code-triage-spec.md`](../../docs/ai-infra/google-apps-script-kanban/kanban-claude-code-triage-spec.md) §2.2 / §4.8

## 본 명령 진입 시 절차

다음 단계를 정확히 순서대로 수행:

### 0. `.env` 자동 load (sub-shell 환경변수 상속 부재 회피, 2026-05-07 신설)

**Claude Code 의 Bash/PowerShell tool 매 호출 = 새 sub-shell spawn → 부모 세션의 환경변수 상속 안 됨**. 즉 사용자가 본인 PowerShell 터미널에서 `.env` load 했어도 본 슬래시의 PowerShell tool 호출 sub-shell 에서는 환경변수 미발견. 따라서 본 슬래시 본문이 매 PowerShell 호출 시 `.env` 자동 load 패턴 적용 의무.

**`.env` 파일 존재 검증**:

```powershell
Test-Path "D:/Github/Proto_NAVI/Proto_NAVI/Tools/kanban/kanban-watch.env"
```

부재 시 사용자에게 다음 안내 + 종료 (단계 §1 진입 안 함):

```
[kanban-watch] .env 파일 부재: Tools/kanban/kanban-watch.env
.env.example 템플릿 복사 + 9 변수 채움 후 재진입 부탁드립니다.
```

존재 시 단계 §1 진입.

### .env load 묶음 패턴 (단계 §1 ~ §6 모든 PowerShell 호출에서 적용)

본 슬래시의 모든 PowerShell tool 직접 호출은 다음 prefix 1줄을 포함한 묶음 명령으로 진행한다 (sub-shell 매 호출 새 spawn 정합):

```powershell
Get-Content "D:/Github/Proto_NAVI/Proto_NAVI/Tools/kanban/kanban-watch.env" -ErrorAction SilentlyContinue | ForEach-Object { if ($_ -match '^([^=#]+)=(.*)$') { Set-Item -Path "Env:$($matches[1].Trim())" -Value $matches[2].Trim() } };
<실제 명령>
```

또는 `;` 대신 PowerShell scriptblock `&{ ... }` 으로 묶어도 동일 효과. 패턴 핵심 = 같은 sub-shell 안에서 .env load → 환경변수 사용. 부모 세션 환경변수 의존 X.

### 1. 환경변수 검증 (9건)

`.env` load 후 다음 환경변수가 모두 설정되어 있는지 확인. 누락된 변수가 있으면 즉시 사용자에게 안내 + 종료:

- `KANBAN_TRIAGE_QUEUE_WEB_APP_URL` — Apps Script Web App URL
- `KANBAN_TRIAGE_QUEUE_AUTH_TOKEN` — Web App 호출 인증 토큰 (shared-secret)
- `GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON_PATH` — Google Sheets API 서비스 계정 JSON 파일 절대 경로
- `AZURE_DEVOPS_PAT` — Azure DevOps Personal Access Token
- `SLACK_WEBHOOK_URL` — Slack incoming webhook URL
- `KANBAN_SHEET_ID` — Spreadsheet ID
- `AZURE_DEVOPS_ORG` — Azure DevOps 조직 이름
- `AZURE_DEVOPS_PROJECT` — Azure DevOps 프로젝트 이름
- `AZURE_DEVOPS_REPOSITORY_ID_OR_NAME` — Azure DevOps Git repository 식별자

`PowerShell` 도구로 위 .env load 묶음 패턴 + 환경변수 검증 실행. 예:

```powershell
Get-Content "D:/Github/Proto_NAVI/Proto_NAVI/Tools/kanban/kanban-watch.env" -ErrorAction SilentlyContinue | ForEach-Object { if ($_ -match '^([^=#]+)=(.*)$') { Set-Item -Path "Env:$($matches[1].Trim())" -Value $matches[2].Trim() } };
$vars = @('KANBAN_TRIAGE_QUEUE_WEB_APP_URL','KANBAN_TRIAGE_QUEUE_AUTH_TOKEN','GOOGLE_SHEETS_SERVICE_ACCOUNT_JSON_PATH','AZURE_DEVOPS_PAT','SLACK_WEBHOOK_URL','KANBAN_SHEET_ID','AZURE_DEVOPS_ORG','AZURE_DEVOPS_PROJECT','AZURE_DEVOPS_REPOSITORY_ID_OR_NAME');
foreach ($v in $vars) { $val = [Environment]::GetEnvironmentVariable($v); if ([string]::IsNullOrEmpty($val)) { Write-Output "$v=MISSING" } else { Write-Output "$v=SET(len=$($val.Length))" } }
```

`MISSING` 발견 시:

```
[kanban-watch] 환경변수 누락: {목록}
.env 파일 (Tools/kanban/kanban-watch.env) 의 해당 라인이 있는지 확인 + 형식 (`VAR=value` 한 줄, 공백 / 따옴표 없음) 점검 후 재진입 부탁드립니다.
```

### 2. Claude Code background/Monitor preflight (1회)

본격 진입 전 1회용 dummy poller 로 `Bash run_in_background: true` + `Monitor` 동작 검증.

- 임시 PowerShell 1줄 명령 (`Write-Output 'PING:1'; Start-Sleep -Seconds 2; Write-Output 'PING:2'`) 을 `Bash run_in_background: true` 로 spawn
- `Monitor` 도구로 stdout 의 `PING:` 라인 2개 수신 확인
- 실패 시 사용자에게 안내 + 종료 (`/loop` 또는 외부 supervisor fallback 검토 필요)

### 3. 좀비 background process 검사 + 정리

이전 세션 비정상 종료 잔존 process 검출 + 정리. 현재 프로젝트의 `Tools/kanban/kanban-watch-poller.ps1` 절대 경로를 계산한 뒤:

```powershell
$pollerPath = Resolve-Path "Tools\kanban\kanban-watch-poller.ps1"
Get-CimInstance Win32_Process | Where-Object {
  $_.CommandLine -and $_.CommandLine.Contains($pollerPath.Path)
} | ForEach-Object {
  Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}
```

다른 프로젝트의 같은 파일명 poller 는 정리하지 않습니다 (절대 경로 매칭).

### 4. 통제 파일 atomic 초기화

`.navi-codex-cycle/kanban-watch-control.json` 을 초기 상태로 atomic write (temp 파일 → rename):

```json
{
  "pollingIntervalSec": 60,
  "dispatchPaused": false,
  "reason": "normal",
  "lastUpdated": "<ISO 8601>"
}
```

**`reason` 어휘 enum** (사양 외 임의 어휘 진입 금지 — round H 보강 2026-05-08):

- `"normal"` — 정상 모드 (`dispatchPaused=false`, `pollingIntervalSec=60`)
- `"quota-exceeded"` — LLM quota 도달로 PAUSE (`dispatchPaused=true`, `pollingIntervalSec=900`)
- `"network-down"` — 네트워크 단절로 PAUSE (Phase 1.5+ 도입 후보, 현재 미사용)
- `"last-known-good"` — control file 부분 write / 손상 감지 시 `Read-ControlState` catch 경로 fallback. 마지막 정상 상태 (`$script:lastInterval` + `$script:pausedAnnounced`) 유지 + 사용자 인지용 어휘. control file 정합 회복 후 다음 정상 read 에서 자동 해제

`reason` enum 외 어휘는 발생 시 poller 측 `Read-ControlState` 정상 parse 경로의 `"normal"` fallback 처리 (control file 사양 외 진입 회피). catch 경로는 위 `"last-known-good"` 어휘 사용. watcher Claude 또는 사용자 manual 환원 시에도 본 enum 외 어휘 사용 금지.

### 5. Background PowerShell polling loop spawn

```
Bash(
  command: powershell.exe -NoProfile -ExecutionPolicy Bypass -File "Tools\kanban\kanban-watch-poller.ps1" -ProjectRoot "<현재 프로젝트 절대 경로>",
  run_in_background: true
)
```

spawn 결과의 background process ID 를 기록.

**`.env` 환경변수**: 본 spawn 은 Bash run_in_background 새 sub-shell 이라 §0 의 `.env` 자동 load 패턴 외부 — poller 스크립트 자체가 상단에서 `$ProjectRoot/Tools/kanban/kanban-watch.env` 를 직접 load 한다 (2026-05-09 신설). 따라서 슬래시 본문 측에서 §5 spawn 에 .env preload 가 없어도 정상 동작. poller 의 .env auto-load 블록을 제거하면 본 spawn 은 다시 ERROR:env-missing 으로 실패하므로 같이 갱신할 것.

### 6. Monitor wait loop

`Monitor` 도구로 background process stdout 의 `^(TRIGGER|ERROR|PAUSE|RESUME):` pattern 라인 수신 대기.

`consecutiveLlmFailures = 0` 카운터 보유.

라인 수신 시:

#### 6-A. `TRIGGER:` 라인

Format: `TRIGGER:{issueId}:{eventType}:{priority}:{r11Trigger}:{dedupeFingerprint}:{retryCount}`

라인 parse → `/kanban-deep-triage <issueId> --event-type <eventType> --priority <priority> --r11-trigger <r11Trigger> --dedupe-fingerprint <dedupeFingerprint> --retry-count <retryCount>` 호출.

**정상 모드** (control file `dispatchPaused=false`, `reason="normal"`):

dispatch 결과:
- 성공: `consecutiveLlmFailures = 0` reset, Monitor wait 복귀
- LLM quota error: `consecutiveLlmFailures += 1`. **3회 연속 실패 시** 통제 파일 atomic write 로 `dispatchPaused=true`, `pollingIntervalSec=900` (15분), `reason="quota-exceeded"` 갱신 + 사용자 안내 메시지 출력 후 Monitor wait 복귀
- 그 외 error: 사용자 안내 + Monitor wait 복귀 (counter reset 안 함)

**PAUSE 모드** (control file `dispatchPaused=true`, `reason="quota-exceeded"`) — round H 자동 RESUME 정책 (2026-05-08):

PAUSE 모드 동안 watcher Claude 는 **수신한 TRIGGER 라인 1건만 dispatch 시도** (배치 dispatch 회피 + LLM quota 미회복 시 spam 회피 — 매 polling cycle 당 LLM call 1회 한정). 그 1건 결과:

- **성공** (LLM quota 회복 추정 자동 검증): 통제 파일 atomic write 로 `dispatchPaused=false`, `pollingIntervalSec=60`, `reason="normal"` 갱신 + `RESUME:polling normal interval=60s` 사용자 안내 + `consecutiveLlmFailures = 0` reset + Monitor wait 복귀. poller 정상 polling 재개 → 큐 backlog 자연 dispatch.
- **LLM quota error 재발생**: `consecutiveLlmFailures = 0` reset (3회 fail 카운트 트리거 회피 — 본 카운터는 정상 모드 진입 가드용이지 PAUSE 모드 재진입 가드 아님) + 통제 파일 `lastUpdated` 만 갱신 (PAUSE 모드 + interval=900 유지) + Monitor wait 복귀. 다음 polling cycle (15분 후) 자동 재시도.
- **그 외 error**: 사용자 안내 + Monitor wait 복귀 (PAUSE 모드 유지, counter reset).

PAUSE 모드 polling 1건 emit 정책은 `kanban-watch-poller.ps1` 측 책임 — `dispatchPaused=true` 감지 시 큐 polling 진행 + 첫 1건만 emit (또는 0건이면 sleep). 이 정책 부재 시 (poller 가 polling skip) watcher Claude 는 RESUME 시도 자체 불가능 (TRIGGER 라인 미수신).

#### 6-B. `ERROR:` / `PAUSE:` / `RESUME:` 라인

사용자에게 메시지 출력 + Monitor wait 복귀.

- `ERROR:network-down` — 네트워크 단절 안내
- `ERROR:queue-endpoint-status-{status}` — 큐 endpoint 인증 실패 / Web App 오류 JSON 응답. `KANBAN_TRIAGE_QUEUE_WEB_APP_URL` / `KANBAN_TRIAGE_QUEUE_AUTH_TOKEN` / 배포 2 최신화 여부 확인
- `PAUSE:quota-exceeded interval=900s` — LLM quota 도달, PAUSE 모드 진입 (15분 sleep 후 자동 1건 dispatch 시도). round H 정합 (2026-05-08).
- `RESUME:polling normal interval=60s` — 정상 모드 복귀 (PAUSE 모드 1건 dispatch 성공 후 자동 발화)

`PAUSE:` / `RESUME:` 라인은 watcher Claude 측 통제 파일 atomic write 직후 즉시 emit 책임이다. poller 도 process 생명주기 안에서 `dispatchPaused` 전이를 감지하면 동일한 안내 라인을 1회 emit 할 수 있으므로, 동일 전이에 대한 중복 `PAUSE:` / `RESUME:` 수신 시 watcher Claude 는 사용자 재안내 없이 Monitor wait 로 복귀한다. 본 라인은 사용자 인지용 안내이며 watcher 동작은 통제 파일 상태가 단일 출처.

### 7. 종료 처리 (try/finally)

Ctrl+C 또는 IDE 종료 시 try/finally 가 다음 정리 작업 수행:

```powershell
Stop-Process -Id <bgProcess.pid> -Force -ErrorAction SilentlyContinue
Remove-Item ".navi-codex-cycle\kanban-watch-control.json" -ErrorAction SilentlyContinue
```

graceful shutdown 한정. Task Manager kill / PC 강제 재부팅 시에는 다음 진입의 §3 좀비 검사가 정리.

## 동작 보장

- **idle 시 Claude conversation turn 0 소비** — Monitor wait 동안 turn 빌링 없음
- **trigger 발생 시에만 turn 소비** — `/kanban-deep-triage` dispatch 처리 동안 turn 사용
- **quota 도달 시 자동 dispatch pause** — 통제 파일 기반 polling 간격 동적 변경 + PAUSE 모드 15분당 1건 probe dispatch

## manual 트리거 (큐 우회)

특정 이슈를 즉시 트리아지하고 싶을 때 큐를 우회하여 `/kanban-deep-triage <issueId>` 직접 호출 가능. `/kanban-watch` 진입 없이도 작동합니다.
