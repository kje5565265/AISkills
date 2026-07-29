---
name: verification-before-completion
description: 작업이 완료·수정·통과되었다고 주장하기 직전, 커밋이나 PR 생성 전에 사용한다. 성공을 주장하기 전 검증 명령을 실행해 출력을 확인하도록 강제한다. 항상 주장보다 증거가 먼저다.
---

# 완료 전 검증 (Verification Before Completion)

## 개요

검증 없이 작업이 끝났다고 주장하는 것은 효율이 아니라 부정직이다.

**핵심 원칙:** 주장보다 증거가 먼저, 항상.

**규칙의 문구를 어기는 것은 규칙의 정신을 어기는 것이다.**

## 철칙 (The Iron Law)

```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

이번 메시지에서 검증 명령을 실행하지 않았다면, 통과한다고 주장할 수 없다.

## AnimAutomation 완료 게이트

이 저장소는 Cascadeur 기반 애니메이션 자동화 R&D 저장소다. C++ 빌드 절차는 없으며, 검증은 "실제로 스크립트를 돌리고 산출물을 눈으로 확인"하는 것을 뜻한다.

- 포즈 생성·접지·측정 등 Cascadeur 스크립트를 변경했으면, 완료를 말하기 전에 헤드리스로 실제 실행해 정상 종료와 산출물을 확인한다. 헤드리스 실행은 `cascadeur.exe --run-python-code "exec(open(r'...', encoding='utf-8').read())"` 를 쓰고 끝나면 프로세스를 종료한다 (`CLAUDE.md`의 "Cascadeur 실행 방법" 참조).
- 생성/측정 결과는 추정하지 말고 실제 산출물(`.casc`, `.pose.json`, 측정 dump)을 열어 값으로 확인한다. 임시 실행·검증 dump는 `Local/` 아래에 둔다.
- UE 에디터 Python 스크립트는 에디터에서 실제 실행해 `unreal.log` 출력과 산출 에셋으로 확인한다 (`ue5-python-editor-scripting` 스킬 참조).
- 문서/스킬만 변경한 경우에는 실행 검증이 필요하지 않다. 대신 관련 참조 검색, 파일 내용 확인, stale 섹션명/경로 확인으로 검증한다.
- 검증을 실행하지 못했으면 완료처럼 말하지 말고, 실행하지 못한 이유와 남은 검증을 명확히 적는다.
- `git diff --name-only` 또는 동등한 변경 파일 확인으로 실제 반영 범위를 확인한다.

## 게이트 함수 (The Gate Function)

```
BEFORE claiming any status or expressing satisfaction:

1. IDENTIFY: What command proves this claim?
2. RUN: Execute the FULL command (fresh, complete)
3. READ: Full output, check exit code, count failures
4. VERIFY: Does output confirm the claim?
   - If NO: State actual status with evidence
   - If YES: State claim WITH evidence
5. ONLY THEN: Make the claim

Skip any step = lying, not verifying
```

## 흔한 실패 (Common Failures)

| 주장 | 필요한 것 | 불충분한 것 |
|-------|----------|----------------|
| 테스트 통과 | 테스트 명령 출력: 실패 0 | 이전 실행, "통과할 것임" |
| 린터 클린 | 린터 출력: 에러 0 | 부분 점검, 추정 |
| 빌드 성공 | 빌드 명령: exit 0 | 린터 통과, 로그가 괜찮아 보임 |
| 버그 수정됨 | 원래 증상 테스트: 통과 | 코드 바꿈, 고쳐졌다고 가정 |
| 회귀 테스트 동작 | red-green 사이클 검증됨 | 테스트가 한 번 통과 |
| 에이전트 완료 | VCS diff에 변경 표시 | 에이전트가 "성공" 보고 |
| 요구사항 충족 | 한 줄씩 체크리스트 | 테스트 통과 |

## 위험 신호 - STOP (Red Flags)

- "should", "probably", "seems to" 사용
- 검증 전 만족 표현 ("Great!", "Perfect!", "Done!" 등)
- 검증 없이 커밋/푸시/PR 직전
- 에이전트 성공 보고를 신뢰
- 부분 검증에 의존
- "이번 한 번만"이라는 생각
- 피곤해서 작업을 끝내고 싶음
- **검증을 실행하지 않았는데 성공을 함의하는 모든 표현**

## 합리화 방지 (Rationalization Prevention)

| 핑계 | 현실 |
|--------|---------|
| "이제 될 것임" | 검증을 실행하라 |
| "확신함" | 확신 ≠ 증거 |
| "이번 한 번만" | 예외 없음 |
| "린터 통과함" | 린터 ≠ 컴파일러 |
| "에이전트가 성공이라 함" | 독립적으로 검증하라 |
| "피곤함" | 피로 ≠ 면죄부 |
| "부분 점검으로 충분" | 부분은 아무것도 증명 못 함 |
| "표현이 달라서 규칙이 안 맞음" | 문구보다 정신 |

## 핵심 패턴 (Key Patterns)

**테스트:**
```
✅ [Run test command] [See: 34/34 pass] "All tests pass"
❌ "Should pass now" / "Looks correct"
```

**회귀 테스트 (TDD Red-Green):**
```
✅ Write → Run (pass) → Revert fix → Run (MUST FAIL) → Restore → Run (pass)
❌ "I've written a regression test" (without red-green verification)
```

**빌드:**
```
✅ [Run build] [See: exit 0] "Build passes"
❌ "Linter passed" (linter doesn't check compilation)
```

**요구사항:**
```
✅ Re-read plan → Create checklist → Verify each → Report gaps or completion
❌ "Tests pass, phase complete"
```

**에이전트 위임:**
```
✅ Agent reports success → Check VCS diff → Verify changes → Report actual state
❌ Trust agent report
```

## 왜 중요한가 (Why This Matters)

24개의 실패 기록에서:
- 인간 파트너가 "I don't believe you"라고 말함 - 신뢰 깨짐
- 정의되지 않은 함수가 출하됨 - 크래시 발생
- 누락된 요구사항이 출하됨 - 미완성 기능
- 거짓 완료에 시간 낭비 → 재지시 → 재작업
- 위반: "정직은 핵심 가치다. 거짓말하면 교체된다."

## 적용 시점 (When To Apply)

**다음 직전에는 항상:**
- 성공/완료 주장의 모든 변형
- 만족의 모든 표현
- 작업 상태에 대한 모든 긍정적 진술
- 커밋, PR 생성, 작업 완료
- 다음 작업으로 이동
- 에이전트에 위임

**규칙 적용 대상:**
- 정확한 문구
- 바꿔 말한 표현과 동의어
- 성공의 함의
- 완료/정확성을 시사하는 모든 의사소통

## 결론 (The Bottom Line)

**검증에는 지름길이 없다.**

명령을 실행하라. 출력을 읽어라. 그런 다음 결과를 주장하라.

이것은 타협 불가다.
