# /kanban-deep-triage — Kanban 정밀 트리아지 dispatch

본 슬래시 명령은 단일 이슈에 대해 정밀 트리아지 (룰 R-5/R-8/R-9/R-10/R-11 평가) 를 수행하고 Slack 발송 + 시트 라벨 write back 을 수행합니다.

사양서: [`docs/ai-infra/google-apps-script-kanban/kanban-claude-code-triage-spec.md`](../../docs/ai-infra/google-apps-script-kanban/kanban-claude-code-triage-spec.md) §4.6 / §4.7

## 인자

- `<issueId>` (필수, 첫 positional 인자) — 예: `PP-123`
- `--event-type <eventType>` — `updated` / `status_changed` / `created` / `edit_direct` / `retry`. 큐 dispatch 시 `/kanban-watch` 가 전달
- `--priority <highest|high|medium|low>` — 큐 priority 4단계 enum (사양 cycle 4 정합 2026-05-07 — 기존 high/normal 2단계에서 변경). dispatch 시 `/kanban-watch` 가 전달
- `--r11-trigger <true|false>` — R-11 트리거 플래그 (사양 cycle 4 정합 2026-05-07). `true` = P0 진입 시점 (신규 P0 생성 / non-P0 → P0 토글) → R-11 분기 진입 (LLM 호출 없음). `false` = 일반 R-5~R-10 LLM 분석 분기. 미지정 시 default `false`. dispatch 시 `/kanban-watch` 가 큐 항목의 `r11Trigger` 필드를 전달
- `--dedupe-fingerprint <hash>` — 큐 ack 시 매칭 키. 없으면 큐 ack 생략 (manual 트리거)
- `--retry-count <int>` — lock 충돌 재시도 카운트 (default 0)

## 진입 경로

- **`/kanban-watch` dispatch** — `TRIGGER:{issueId}:{eventType}:{priority}:{r11Trigger}:{dedupeFingerprint}:{retryCount}` 라인 parse 후 자동 호출 (모든 인자 전달, 사양 정합)
- **manual 직접 호출** — 가동자가 IDE 에 `/kanban-deep-triage PP-123` 직접 입력. `--dedupe-fingerprint` 없으면 큐 ack 생략. `--r11-trigger` 미지정 시 시트 `우선 순위` 컬럼 read 로 자체 판정 fallback

## 본 명령 진입 시 절차

### 1. 환경변수 read

`/kanban-watch` §1 환경변수 9건 사용. manual 호출 시에도 동일 검증.

### 2. R-11 분기 (`--r11-trigger=true`)

R-11 (수동 P0 진입 시점) 은 LLM 호출 없이 즉시 처리. 진입 조건:

- **`/kanban-watch` dispatch 경로**: `--r11-trigger=true` 인자 (큐 항목의 `r11Trigger=true` 직접 전달)
- **manual 직접 호출 경로**: `--r11-trigger` 미지정 시 fallback = 시트 `우선 순위` 컬럼 = `'0'` 인지 확인 (`'0'` 이면 R-11 분기, 아니면 R-5~R-10 분기로)

본 분기 진입 후:

1. Google Sheets API (Service Account) 로 issue row read + **`members` 탭 함께 read** (Member 매핑 §9.5.4 정합 — 본명 ↔ Slack ID dict context 첨부)
2. (manual fallback 케이스만) `우선 순위` 값이 `'0'` 인지 확인 (false 면 일반 R-5~R-10 분기로 — dispatch 경로는 본 step skip)
3. 시트 라벨 write (snapshot hash lock + retry 최대 3회):
   - `AI 분석` = `(수동 표시: 즉시 팀 주목 필요)`
   - `Critical Block 라벨` = `R-11 수동 P0`
   - `마지막 분석 시각` = 현재 시각 (Asia/Seoul, `YYYY-MM-DD HH:MM:SS`)
4. Slack incoming webhook 발송 — Member 매핑 §9.5.4 정합 — 담당자/보고자 본명 → Slack mention (`<@SLACK_ID>`) 변환. 미매핑 / Slack ID 빈 값 시 본명 텍스트 fallback (mention 생략):
   ```
   🚨 [HIGH] [{ID}] 수동 P0 표시 — {제목}

   수동 표시: 즉시 팀 주목 필요
   담당자: {<@SLACK_ID> 또는 본명} / 보고자: {<@SLACK_ID> 또는 본명}

   보드 링크: {webapp URL}
   ```
5. `--dedupe-fingerprint` 있으면 큐 ack POST → return

### 3. R-5/R-8/R-9/R-10 분기 (LLM 분석)

#### 3-A. 컨텍스트 수집

- 시트 read = 대상 issue row + 모든 미해결 이슈 (R-5/R-9 그래프)
- Azure DevOps API (PAT) = 최근 30일 commit / PR (R-10 매핑)
  - commit endpoint: `GET /{org}/{project}/_apis/git/repositories/{repo}/commits?searchCriteria.fromDate=...&...`
  - PR endpoint: `GET /{org}/{project}/_apis/git/repositories/{repo}/pullrequests?...`
  - 로컬에서 `\b{issueId}\b` / `{issueId}:` / linked work item id 매칭
- 프로젝트 폴더 read (관련 키워드 매칭만):
  - `docs/combat-specs/**/*.md` (단, `reviews/**` / `references/**` 제외)
  - `docs/develop-history/**/*.md`

#### 3-B. snapshot hash 저장 (lock 메커니즘)

기존 14컬럼 사용자 편집 영역 (`ID` ~ `작업 기록`) 의 hash 저장. 신규 3컬럼 (`AI 분석` / `Critical Block 라벨` / `마지막 분석 시각`) 은 hash 에 포함하지 않음.

#### 3-C. LLM 분석

현재 Claude Code 세션의 LLM 에 다음 Structured JSON output 지시:

```json
{
  "matchedRules": [
    { "id": "R-5" | "R-8" | "R-9" | "R-10", "severity": "high" | "medium", "reason": "..." }
  ],
  "suggestedAction": "한국어 1~3 문장 자연어 추론"
}
```

별도 `ANTHROPIC_API_KEY` 사용 안 함 (Claude Code 자체 세션 LLM 사용).

LLM 호출 실패 (quota 초과 등) 시 `/kanban-watch` 에 LLM quota error 로 전달 → §6-A 의 3회 연속 실패 가드 트리거.

#### 3-D. 결과 처리

`matchedRules.length === 0`:
- `Critical Block 라벨` = 빈 문자열, `AI 분석` = 빈 문자열, `마지막 분석 시각` = 갱신
- 큐 ack → return

`matchedRules.length >= 1`:
- severity 우선순위 (R-11 > R-8 > R-5 > R-9 > R-10) 로 1개 선택 → `Critical Block 라벨` enum 값 결정
- deterministic mapper:
  - `R-5` → `R-5 차단 의존성`
  - `R-8` → `R-8 운영 차단`
  - `R-9` → `R-9 순환 의존성`
  - `R-10` → `R-10 commit 매핑`
- R-5/R-8/R-9/R-10 분석 결과에 P2/P3 의존 이슈가 등장하면 옵션 C 정책을 적용한다:
  - 후보 이슈별 대표 라벨 1개를 먼저 결정한다 (우선순위 R-8 > R-5 > R-9 > R-10, R-11 제외)
  - 후보 row 의 `Critical Block 라벨` 컬럼을 batch read 1회로 확인한다 (후보 1건 단건 read 허용, N건 N회 개별 read 금지)
  - 동일 라벨이면 skip, 라벨이 다르면 해당 P2/P3 row 에 라벨만 write 한다
  - P2/P3 이슈를 주체로 한 Slack 단독 발화는 하지 않는다
  - trigger 인 P0/P1 이슈의 Slack 본문에는 `AI 분석 자연어 추론` 뒤, `보드 링크` 앞에 다음 inline 블록을 삽입한다:
    ```
    P2/P3 의존 컨텍스트:
    - 차단 대상: PP-67 (P2) — {제목}
    ```
  - 의존 항목이 여러 개이면 bullet 을 반복한다
- 시트 라벨 write (lock 검증 + retry 최대 3회) — `AI 분석` = `suggestedAction` (500자 truncate)
- Slack 발송 — Member 매핑 §9.5.4 정합 — 담당자/보고자 본명 → Slack mention (`<@SLACK_ID>`) 변환. 미매핑 시 본명 텍스트 fallback:
  ```
  🚨 [{severity}] [{ID}] {매칭 룰 라벨} — {제목}

  {AI 분석 자연어 추론}
  {P2/P3 의존 컨텍스트 블록, 의존 항목이 있을 때만}
  담당자: {<@SLACK_ID> 또는 본명} / 보고자: {<@SLACK_ID> 또는 본명}

  보드 링크: {webapp URL}
  시트 라인: {시트 라인 링크}
  ```

### 4. lock 충돌 retry

write 직전 issue row 재 read 하여 14컬럼 hash 재계산. 불일치 시:
- `retryCount + 1` 로 큐 다시 push (`bypassDedupe: true`)
- 3회 재시도 실패 시 Slack 메시지에 `⚠️ {ID} 라벨 write 충돌 — 가동자 manual 처리 필요` 추가 + 큐 ack

### 5. 큐 ack

`--dedupe-fingerprint` 있으면 Apps Script Web App `?action=queueAck` 에 POST:

```json
{
  "issueId": "{issueId}",
  "dedupeFingerprint": "{hash}"
}
```

Apps Script Web App event 객체는 request header 직접 접근을 제공하지 않으므로, Phase 1 에서는 query param `?token={KANBAN_TRIAGE_QUEUE_AUTH_TOKEN}` 으로만 인증한다.

manual 트리거 (`--dedupe-fingerprint` 없음) 는 큐 ack 생략.

## 본 명령은 단발 실행

`/kanban-watch` 와 달리 본 명령은 단일 이슈 처리 후 종료. 다음 trigger 는 `/kanban-watch` 의 Monitor wait 가 받음.

## 의사 코드 cross-ref

본 명령 본문 의사 코드는 사양서 §4.6 (룰 평가) + §4.7 (lock 메커니즘) 을 그대로 따릅니다. 코드 작성 시 사양서 본문 절을 단일 출처로 사용.
