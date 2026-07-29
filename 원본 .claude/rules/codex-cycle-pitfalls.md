# codex-cycle 시행착오 사전 회피 룰

`/codex-cycle` 및 `/codex-cycle-coding` 호출 시 매 round 진입 직전 본 파일을 Read 로 1회 조회하고 §1 체크리스트를 통과한 뒤 cycle 을 시작한다. 본 파일은 운영 중 통계적으로 반복 발생한 시행착오를 *cycle 진입 시점에 사전 회피*하기 위한 단일 채널이다.

본 룰은 사양서 (`docs/ai-infra/codex-cycle/*.md`) 의 절차 정의와는 별개로, **운영 함정** (오답 사례) 만 다룬다.

---

## 1. cycle 진입 전 체크리스트

cycle 시작 명령 발행 전 다음 4개 항목을 자가 점검. 1개라도 미해소 시 사용자에게 1줄 확인 후 진행.

1. **같은 워크트리에서 다른 cycle 활성 여부** — `parallel-operations-guide.md` 절차에 따라 `.navi-codex-cycle/sessions/*.json` lock 존재 확인. legacy lock 발견 시 `feedback_codex-cycle-parallel-baseline-collision` 의 자동 진단 4단계 활용
2. **cycle log / dev-plan / 사양서 명명 정합** — cycle log = `{날짜}_codex-cycle-{대상}.md` (구분자 `_`) / dev-plan = `{날짜}-{topic}.md` (구분자 `-`) / 사양서 = 도메인 폴더. 신규 파일 신설 전 자가 검증 필수
3. **사용자 미명시 가정 ≥1건이면 질문 분리** — CLAUDE.md 의 "질문 우선" 룰. autonomous 모드 또는 1줄 수정/typo 등 자명 작업은 면제. defensive questioning 금지
4. **(codex-cycle-coding 한정) 사양서 명세 표 모든 파일 write set 확장 확인** — `coding-mode-spec.md §4.2` 명세 표 파싱 알고리즘으로 write set 사전 산출 (codex-cycle-coding 의 Phase 1 → Phase 2 게이트). 명세 표 누락 시 Phase 2 게이트 차단 + 사용자 보고 후 종료. `/codex-cycle` 모드는 명세 표 메커니즘 미사용 — 대상 파일 1개에 집중 + 부수 파일 audit-only (강제 가드 X)

---

## 2. Known Pitfalls (시행착오 통계 흡수)

운영 중 반복 발생한 시행착오. 각 항목은 1~2줄 핵심 + 회피 동작 명시. 신규 발견 누적 시 본 절을 갱신 (§3 라이프사이클).

### 2.1. Codex 발견 항목 severity 처리 — Low 무비판 패스/추적 모두 금지

- **함정**: Codex 검토 결과의 Low 항목을 무비판 모두 패스 또는 무비판 모두 추적 → 효율·안정성 한쪽 손실
- **회피**: High·Medium 무조건 반영. Low 는 항목별 ROI 분석 (해소 비용 / 파급 효과 / 운영 가치) 후 결정. 파급 효과 리스크 명백 시만 패스 + 사유 명시
- **보고 포맷**: "High/Medium N건 반영, Low M건 반영, Low K건 보류 (사유: ...)" 분리 보고
- 관련 memory: `feedback_codex-cycle-medium-only`

### 2.2. 병렬 cycle baseline false positive — Phase 1+2 자동 처리 후 잔여 케이스

- **함정**: 같은 PROJECT_ROOT 에서 두 cycle 동시 가동 시 baseline 가드가 서로의 산출물을 위반으로 false positive 보고. 처분 옵션 1 (전부 원복) 그대로 실행 시 병렬 산출물 폐기 위험
- **현재 상태 (2026-05-02 이후)**: Phase 1 hash 가드 warn-only 강등 + Phase 2 세션 lock 기반 baseline 필터링 으로 자동 처리됨
- **잔여 케이스 회피**: 가드 abort 발생 시 자동 진단 4단계 (mtime 비교 / active lock 매칭 / `apply_patch` 추적 / "lock 없는 기존 cycle" 경고 검색) 적용. legacy cycle 혼재 / race / unknown 분류 케이스만 사용자 수동 확인
- **금기**: 처분 옵션 1 (전부 원복) 적용 전 mtime/apply_patch 추적 누락 금지. 외부 영향 식별 없이 원복하면 병렬 cycle 산출물 폐기
- 관련 memory: `feedback_codex-cycle-parallel-baseline-collision`

### 2.3. cycle log / 사양서 / dev-plan 자가 모순 — 명명·내용 분리

- **함정**: cycle log 명명 (`{날짜}_codex-cycle-...md`) 인데 내용은 dev-plan (phase 분할 + 결정 포인트) 으로 작성. 갱신 주기·역할 모순 → 미래 검토자가 단일 출처 추적 불가
- **회피**:
  - cycle log = `{날짜}_codex-cycle-{대상}.md` (구분자 `_`, codex-cycle- 접두사 필수). 사이클 iteration 자체 기록 전용. 사이클 종료 후 read-only
  - dev-plan = `{날짜}-{topic}.md` (구분자 `-`). round 진행에 따라 갱신
  - 사양서 = 도메인 폴더의 단일 출처. 갱신 가능
  - dev-plan 본문에 cycle iteration 기록 끼워 넣지 말 것. cycle 검토를 받으려면 별도 cycle log 파일 신설
  - 명명/내용 자가 모순 발견 시 즉시 rename 또는 분리
- 관련 memory: `feedback_cycle-log-vs-spec-separation`

### 2.4. cycle log 흡수 후 폐기 — commit 직전 일괄 삭제

- **함정**: cycle log 의 발견 갭 / 결정 / 정정이 사양서·dev-plan·코드에 흡수 완료된 뒤에도 commit 에 cycle log 파일을 포함 → git history 에 중복 정보 영구 보존, 미래 검토자가 단일 출처 혼란
- **회피 (트리거 시점)**:
  - 1-phase `/codex-cycle`: cycle 의 마지막 turn 이 "no further changes" 수렴 시그널 명시 + grep verify (모든 발견 갭/결정이 사양서·dev-plan·코드 에 record 됨) 후 commit 직전 일괄 삭제
  - 3-phase `/codex-cycle-coding`: Phase 1 + Phase 2 + Phase 3 **모두** 수렴 + 정합 완료 후 일괄 삭제. Phase 단위 진행 중 폐기 금지
- **폐기 절차**: 단순 파일 삭제 (`rm docs/dev-plans/{날짜}_codex-cycle-{slug}.md`). untracked 면 staging 자연 제외, tracked 면 `git rm`. dev-plan 의 commit 포함 파일 list / commit 메시지 본문 "cycle log N건" 표현 동시 제거
- **보존 예외**: in-flight cycle / 사양서 흡수 안 된 후속 작업 / 시행착오 패턴 자체 보존 가치 (명시적 결정 시)
- 관련 memory: `feedback_cycle-log-discard-after-absorption`

### 2.5. AI 양측 defensive redundancy 가드 same blind spot

- **함정**: `/codex-cycle-coding` 사이클에서 Claude / Codex 양측이 같은 defensive 본능 ("한 번 더 가드하면 안전") 으로 **같은 invariant 를 두 번 enforce 하는 가드 코드** 를 자동 생성. cycle 정합성 검토는 통과하나 의미적 중복이 사양서·코드에 잔존. 동작에 영향 X 라 PIE / 빌드 검증도 catch 못 함 — 정적 simplicity 시각이 필요한 영역
- **회피 (Phase 1 사양 작성 시점)**:
  - 사양서 의사 코드에 가드 / 분기 조건 작성 시 자가 검증 1줄 추가 — "이 조건이 이전 단계의 invariant 와 겹치는가? 겹치면 단일 source of truth 만 enforce 하고 후속 단계는 그 invariant 의존 명시"
  - 같은 cycle turn 에 단계 N + 단계 N+M 의 가드를 동시 작성할 때는 두 가드의 **mutual exclusivity** (서로 catch 하는 케이스가 disjoint) 또는 **redundancy** (같은 케이스 catch) 명시적 평가
- **회피 (Phase 3 검토 시점, 2026-05-21 prompt 강제 자동화)**:
  - `codex-turn-prompt-template.md` 의 `<!-- CODING_PHASE3_ONLY_*-->` sentinel 블록 안 `§코드 simplicity / 의미적 중복 검토` 가 매 Phase 3 turn 본문에 포함 → 양측 자가 검증 의무. 항목: "(1) 같은 invariant 를 두 곳에서 enforce 하는 가드 (2) 같은 사실을 두 번 비교하는 조건 (3) 단계 분리 후 redundant 가 된 조건 (4) defensive redundancy 본능 자기 검출"
  - 양측이 같은 시각 (defensive 본능) 공유하는 영역이라 cycle 횟수 늘려도 catch 안 됨 — prompt 자가 검증 항목으로 강제 시각 전환
- **trigger 시점 — 외부 third reviewer**: AI cycle 만으로 본 패턴 catch 불가능. 사용자 코드 read 단계가 본질적 third 시각. cycle 종료 후 사용자가 명시적으로 "redundant 검토" 요청 시 대응 절차 — retrospective 분석 + 단계별 invariant 추적 + single source of truth 명시
- 관련 이슈: `docs/ai-infra/custom-command-issues/2026-05-21-redundant-defensive-guard-blind-spot.md`

### 2.6. UE 엔진 내부 API 의미를 grep verify 없이 이름 직관으로 추론

- **함정**: 설계 근거가 되는 UE 엔진 API (enum 값 / 함수명 / abort 모드 / activation 모드 등) 의 의미를 grep verify 없이 이름 직관으로 추론하여 사양 확정. 이름이 직관과 매핑이 반대인 경우 (예: `EBTDecoratorAbortRequest::ConditionPassing` 은 `bRequestEvenIfExecuting=true` 로 이어지는 *강제 재시작* 이지 진입 no-op 이 아님) 설계 방향이 정반대로 고정됨. 2026-05-27 telegraph cancel-window 2회차·3회차 cycle 1 양쪽에서 연속 발생 → 일회성 아닌 "엔진 API 의미를 이름으로 추정하는 경향" 으로 확정 (severity P1, Codex cross-evaluation 평가)
- **회피 (Phase 1 사양 작성 시점, "설계 근거가 되는 핵심 API" 한정)**:
  - **식별 기준** — "이 API 의 동작이 잘못 추론되면 사양 메커니즘 자체가 반대로 동작하는가?" 가 yes 면 핵심 API. 단순 helper / util / getter 는 면제. 모든 API grep 은 cycle 속도 저하 → 범위 한정 필수
  - **절차** — enum 정의 + 호출 함수 본문 + 실제 분기 구현 라인 (`bRequest*=true|false` 같은 결정 라인) 을 `rg` 로 대조하고 근거 함수명·파일명·라인을 사양/dev-plan 의 해당 절에 명기. 이름만 보고 추론 금지
- **회피 (Phase 3 검토 시점)**: 양측 sentinel 블록 자가 검증 항목으로 "설계 근거 API 의 grep verify 흔적 (사양에 함수명·파일명·라인 명기) 존재 여부" 확인 추가. 흔적 없으면 핵심 API 식별 누락으로 본문 보강 요청
- **trigger 시점**: 사양/dev-plan 본문이 UE 엔진 API 의미를 근거로 분기 / abort / activation / 우선순위 등 사양 메커니즘의 본질 결정을 정의할 때. 단순 API 호출 (util) 은 면제 — 의미가 설계의 본질에 들어갈 때만
- 관련 이슈: `docs/ai-infra/custom-command-issues/2026-05-27-ue-api-grep-verify-before-spec-confirm.md`

### 2.7. cycle 빌드 검증 adaptive 증분 → unity-only 컴파일 에러 미검출 (codex-cycle-coding 한정)

- **함정**: Phase 3 빌드 검증이 `Scripts/build-debug.bat`(adaptive 비-unity 빌드)로 수행되면, git working-set(미커밋 수정 중) 파일이 unity blob 에서 제외돼 **격리 컴파일**된다. 익명 namespace 헬퍼 중복(C2084) / `.cpp` 파일 스코프 `using namespace` 누설(C2668) / static 중복 / 매크로 충돌 같은 **unity-only 에러**가 가려져 "빌드 성공"으로 보고되고, 커밋 후(working-set clear) 사용자 환경에서 처음 발현. 2026-06-22 보스 전투 §5 cycle 에서 신규 BTTask 4파일이 같은 익명 헬퍼(`HasBlackboardKey`/`GetEnemy` 등)를 복붙 → unity blob(`Module.Proto_NAVI.13.cpp`) 충돌, cycle 은 통과 보고 후 사용자가 빌드 에러 발견 (severity P1, evaluated_by self)
- **회피 (Phase 3 빌드 검증 / 종료 게이트)**: **신규 `.cpp` ≥ 2개를 추가하는 cycle** 은 종료 전 unity 포함 빌드를 1회 강제한다. (a) 검증 직전 신규/수정 `.cpp` 를 `touch` 후 빌드(working-set clean 일 때 unity 포함, 2026-06-22 실증), 또는 (b) 커밋 후 clean 빌드. **격리 증분 통과 ≠ unity 통과** — 빌드 로그에 `[Adaptive Build] Excluded from unity file` 이 보이면 그 빌드는 충돌을 검증하지 못한 것
- **회피 (Phase 2/3 prompt / 구현)**: 여러 신규 `.cpp` 가 공유하는 헬퍼는 익명 namespace 복붙 금지 → 공유 헤더 단일 정의. `.cpp` 파일 스코프 `using namespace` 금지(unity 누설) → 명시적 정규화 또는 함수 스코프 using
- 관련 이슈: `docs/ai-infra/custom-command-issues/2026-06-22-codex-cycle-coding-adaptive-unity-build-mask.md`

---

## 3. 신규 시행착오 기록 절차

cycle 운영 중 §2 에 없는 새 시행착오 발견 시 다음 4단계로 흡수.

### 3.1 발견 입력 — 두 채널

본 절차에 들어오는 *발견 입력* 은 두 채널을 통해 들어온다:

1. **Claude orchestrator 의 자기 관찰** — cycle 운영 중 또는 종료 시 Claude 가 직접 식별. 이는 *self-observation* 이라 same blind spot 위험 (Claude 가 Claude 시행착오를 못 봄 가능성). 본 채널만으로는 다른 Model 시각 부재
2. **마지막 사이클 cross-evaluation 결과** (`coding-mode-spec.md §5.4` 단일 출처) — cycle 마지막 사이클의 양측 turn 6번째 섹션 `### 상대 측 시행착오 평가 + 개선안` 산출. Claude 가 Codex 시행착오 평가 / Codex 가 Claude 시행착오 평가. **다른 Model 다른 시각** 의 peer review 가 본 채널의 가치 — same blind spot 회피. **본 채널이 본 라이프사이클의 핵심 입력**

### 3.2 흡수 절차

1. **발견 즉시 기록** — `docs/ai-infra/custom-command-issues/` README §템플릿 따라 새 이슈 파일 작성. 트리거 = 동일 패턴 2회 이상 반복, 또는 1회라도 명백한 단일 결함, 또는 잠복 위험 명백 시. **`evaluated_by` 필드** = 평가한 측 (`claude` / `codex` / `self`). cross-evaluation 결과인 경우 평가한 측 명시 (다른 Model peer review 인지 추적 가능). `self` = Claude 가 자기 자신 관찰 (자기 관찰 채널). cross-evaluation 채널은 `claude` (Claude 가 Codex 평가) 또는 `codex` (Codex 가 Claude 평가)
2. **issue rising** — round 마무리 시점 또는 사용자 명시 시 사용자에게 1줄 보고 + status `open` → `raised` 전환. 보고 시 `evaluated_by` 명시 — 다른 Model 의 peer review 결과인지 자기 관찰인지 사용자가 식별 가능
3. **본 룰 파일 §2 흡수** — 다음 조건 충족 시 본 §2 에 신규 Pitfall 추가 (1~2줄 핵심 + 회피 동작)
   - 발생 빈도 2회 이상 누적 또는 severity P0/P1
   - 슬래시 본문 (`.claude/commands/codex-cycle*.md`) 의 가드 코드로는 즉시 흡수 어려움 (운영 룰 수준에서 회피 가능)
   - **cross-evaluation 결과 우대**: 다른 Model peer review 산출은 같은 잘못 반복 방지 가치 ↑. 1회 발생이라도 *반복 가능 패턴* 가설이 명백하면 흡수 검토. 자기 관찰 (`evaluated_by: self`) 만 우대 안 함 (same blind spot 위험 ↑)
4. **슬래시 본문 영구 흡수 시 본 파일에서 제거** — 슬래시 본문에 가드 코드 통합되어 운영 정착 (1~2주 재발 0건 확인) 시 본 §2 의 해당 Pitfall 항목 제거 + 변경 이력에 흡수 시점 명시. 본 룰 파일 = "아직 코드 가드로 흡수 안 된 운영 룰" 만 보유

---

## 4. 라이프사이클 (시행착오 → 룰 → 슬래시)

```
[발견 입력 — 두 채널 (§3.1)]
   │
   ├─ (A) Claude orchestrator 자기 관찰              → evaluated_by: self
   │     (same blind spot 위험)
   │
   └─ (B) 마지막 cycle cross-evaluation              → evaluated_by: claude | codex
         (다른 Model peer review, §5.4 단일 출처)        (다른 Model 다른 시각, 본 라이프사이클 핵심 입력)
   │
   ▼
docs/ai-infra/custom-command-issues/{날짜}-{슬러그}.md   (status: open, evaluated_by 명시)
   │
   ▼ issue rising
   │
   ▼ status: raised → in-progress
   │
   ├─→ 슬래시 가드 코드 통합 가능 → 직접 .claude/commands/codex-cycle*.md 패치 → status: resolved
   │
   └─→ 운영 룰 수준 회피만 가능 → 본 룰 파일 §2 Known Pitfalls 추가 → status: in-progress (운영 정착 추적)
                                  │
                                  ▼ 1~2주 재발 0건 + 슬래시 가드 통합 완료
                                  │
                                  ▼ 본 §2 에서 제거 + 변경 이력 기록 → status: resolved
```

본 라이프사이클의 핵심 비대칭 — **채널 (B) cross-evaluation 우대**. 같은 Model 이 자기 시행착오를 평가하면 same blind spot 재발 위험. 다른 Model peer review 가 *같은 잘못 반복 방지* 의 진정한 해소 채널. 사용자 결정 (2026-05-12) — "같은 잘못 반복 방지 = 다른 Model 다른 시각".

본 라이프사이클은 단일 시행착오가 임시 대응 → 운영 룰 → 코드 가드 의 3단계로 흡수 깊이가 점진적으로 깊어지도록 설계. 본 룰 파일은 *중간 단계* 만 보유하며, 양 끝 (이슈 트래커 / 슬래시 본문) 은 다른 위치가 단일 출처.

---

## 변경 이력

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-05-12 | 조남영 | 최초 작성. memory feedback 4건 (`codex-cycle-medium-only` / `codex-cycle-parallel-baseline-collision` / `cycle-log-vs-spec-separation` / `cycle-log-discard-after-absorption`) §2 흡수 + §3/§4 라이프사이클 정의 |
| 2026-05-12 | 조남영 / Claude | **cross-evaluation 입력 채널 신설** — §3.1 발견 입력 두 채널 분리 (자기 관찰 vs cross-evaluation), §3.2 흡수 절차에 `evaluated_by` 필드 명시 + cross-evaluation 우대 정책, §4 라이프사이클 다이어그램 채널 분리 + 핵심 비대칭 명시. 같은 Model 이 자기 시행착오 평가 시 same blind spot 재발 회피 — 다른 Model peer review 가 같은 잘못 반복 방지의 핵심 채널. `coding-mode-spec.md §5.4` 와 cross-ref |
| 2026-05-21 | 이호범 / Claude | §2.5 신설 — AI 양측 defensive redundancy 가드 same blind spot. 작업 4b Phase B 의 `StartHitMontagePlayback` 단계 4 + 단계 7 의 같은 invariant 두 번 enforce 패턴 사례. cycle 정합성 검토 통과 + PIE / 빌드 미catch + 사용자 코드 read 단계에서 외부 third reviewer 시각으로 발견. 회피 (Phase 1 / Phase 3) + 외부 third reviewer trigger 절차 명시. 관련 이슈 = `2026-05-21-redundant-defensive-guard-blind-spot.md` |
| 2026-05-21 | 이호범 / Claude | §2.5 회피 (Phase 3) 절을 옵션 A 적용 반영으로 갱신 — `codex-turn-prompt-template.md` 의 PHASE3 sentinel 블록에 `§코드 simplicity / 의미적 중복 검토` 신설로 자가 검증 4 항목 매 Phase 3 turn 강제. 관련 이슈 status raised → in-progress 전환. cycle 1~2 운영 후 효과 데이터 누적 시 `resolved` 전환 검토 |
| 2026-05-28 | 이호범 / Claude | §2.6 신설 — UE 엔진 내부 API 의미를 grep verify 없이 이름 직관으로 추론. 옵션 A 채택 + "설계 근거가 되는 핵심 API 만" 한정 (cycle 속도 저하 회피). 식별 기준 + Phase 1 절차 + Phase 3 자가 검증 항목 명시. 관련 이슈 = `2026-05-27-ue-api-grep-verify-before-spec-confirm.md` status raised → in-progress 전환. cycle 1~2 운영 후 효과 데이터 누적 시 `resolved` 전환 검토 |
| 2026-06-22 | 이호범 / Claude | §2.7 신설 — cycle 빌드 검증이 adaptive 증분 빌드라 unity-only 컴파일 에러(익명 namespace 중복 C2084 / 파일 스코프 using-namespace 누설 C2668)를 못 잡음. 보스 전투 §5 cycle 에서 신규 BTTask 4파일 익명 헬퍼 복붙 → unity 충돌, 통과 보고 후 커밋 시 사용자 발견. 회피 = 신규 .cpp ≥2 cycle 종료 전 강제 unity 빌드(touch/clean) + Phase 2/3 공유 헤더·파일 스코프 using 금지. evaluated_by self, P1. 관련 이슈 = `2026-06-22-codex-cycle-coding-adaptive-unity-build-mask.md` status raised |
