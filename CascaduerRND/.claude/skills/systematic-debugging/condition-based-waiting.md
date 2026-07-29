# 조건 기반 대기 (Condition-Based Waiting)

## 개요

불안정한(flaky) 테스트는 종종 임의의 지연으로 타이밍을 추측한다. 이는 경쟁 조건을 만들어, 빠른 머신에서는 통과하지만 부하가 걸리거나 CI에서는 실패한다.

**핵심 원칙:** 얼마나 걸릴지 추측하지 말고, 실제로 관심 있는 조건을 기다린다.

## 사용 시점 (When to Use)

```dot
digraph when_to_use {
    "Test uses setTimeout/sleep?" [shape=diamond];
    "Testing timing behavior?" [shape=diamond];
    "Document WHY timeout needed" [shape=box];
    "Use condition-based waiting" [shape=box];

    "Test uses setTimeout/sleep?" -> "Testing timing behavior?" [label="yes"];
    "Testing timing behavior?" -> "Document WHY timeout needed" [label="yes"];
    "Testing timing behavior?" -> "Use condition-based waiting" [label="no"];
}
```

**사용할 때:**
- 테스트에 임의 지연이 있음 (`setTimeout`, `sleep`, `time.sleep()`)
- 테스트가 불안정함 (가끔 통과, 부하 시 실패)
- 병렬 실행 시 테스트가 타임아웃
- 비동기 연산 완료를 기다림

**사용하지 말 때:**
- 실제 타이밍 동작을 테스트 (debounce, throttle 간격)
- 임의 타임아웃을 쓴다면 항상 이유를 문서화한다

## 핵심 패턴 (Core Pattern)

```typescript
// ❌ BEFORE: Guessing at timing
await new Promise(r => setTimeout(r, 50));
const result = getResult();
expect(result).toBeDefined();

// ✅ AFTER: Waiting for condition
await waitFor(() => getResult() !== undefined);
const result = getResult();
expect(result).toBeDefined();
```

## 빠른 패턴 (Quick Patterns)

| 시나리오 | 패턴 |
|----------|---------|
| 이벤트 대기 | `waitFor(() => events.find(e => e.type === 'DONE'))` |
| 상태 대기 | `waitFor(() => machine.state === 'ready')` |
| 개수 대기 | `waitFor(() => items.length >= 5)` |
| 파일 대기 | `waitFor(() => fs.existsSync(path))` |
| 복합 조건 | `waitFor(() => obj.ready && obj.value > 10)` |

## 구현 (Implementation)

범용 폴링 함수:
```typescript
async function waitFor<T>(
  condition: () => T | undefined | null | false,
  description: string,
  timeoutMs = 5000
): Promise<T> {
  const startTime = Date.now();

  while (true) {
    const result = condition();
    if (result) return result;

    if (Date.now() - startTime > timeoutMs) {
      throw new Error(`Timeout waiting for ${description} after ${timeoutMs}ms`);
    }

    await new Promise(r => setTimeout(r, 10)); // Poll every 10ms
  }
}
```

실제 디버깅 세션에서 나온 도메인 특화 헬퍼(`waitForEvent`, `waitForEventCount`, `waitForEventMatch`)를 포함한 완전한 구현은 이 디렉터리의 `condition-based-waiting-example.ts`를 참조한다.

## 흔한 실수 (Common Mistakes)

**❌ 너무 빠른 폴링:** `setTimeout(check, 1)` - CPU 낭비
**✅ 수정:** 10ms마다 폴링

**❌ 타임아웃 없음:** 조건이 영영 안 맞으면 무한 루프
**✅ 수정:** 항상 명확한 에러와 함께 타임아웃 포함

**❌ 낡은 데이터:** 루프 전에 상태를 캐시
**✅ 수정:** 루프 안에서 getter를 호출해 최신 데이터 확보

## 임의 타임아웃이 맞는 경우 (When Arbitrary Timeout IS Correct)

```typescript
// Tool ticks every 100ms - need 2 ticks to verify partial output
await waitForEvent(manager, 'TOOL_STARTED'); // First: wait for condition
await new Promise(r => setTimeout(r, 200));   // Then: wait for timed behavior
// 200ms = 2 ticks at 100ms intervals - documented and justified
```

**요건:**
1. 먼저 트리거 조건을 기다린다
2. 알려진 타이밍 기반 (추측 아님)
3. 이유를 설명하는 주석

## 실제 효과 (Real-World Impact)

디버깅 세션(2025-10-03) 기준:
- 3개 파일에 걸쳐 15개의 불안정 테스트 수정
- 통과율: 60% → 100%
- 실행 시간: 40% 단축
- 경쟁 조건 사라짐
