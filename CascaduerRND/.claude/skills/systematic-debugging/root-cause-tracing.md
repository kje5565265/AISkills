# 근본 원인 역추적 (Root Cause Tracing)

## 개요

버그는 종종 콜 스택 깊은 곳에서 나타난다(잘못된 디렉터리에서 git init, 엉뚱한 위치에 파일 생성, 잘못된 경로로 DB 열기). 에러가 보이는 곳에서 고치고 싶은 본능이 들지만, 그건 증상을 치료하는 것이다.

**핵심 원칙:** 콜 체인을 역방향으로 추적해 최초 트리거를 찾고, 그 출처에서 고친다.

## 사용 시점 (When to Use)

```dot
digraph when_to_use {
    "Bug appears deep in stack?" [shape=diamond];
    "Can trace backwards?" [shape=diamond];
    "Fix at symptom point" [shape=box];
    "Trace to original trigger" [shape=box];
    "BETTER: Also add defense-in-depth" [shape=box];

    "Bug appears deep in stack?" -> "Can trace backwards?" [label="yes"];
    "Can trace backwards?" -> "Trace to original trigger" [label="yes"];
    "Can trace backwards?" -> "Fix at symptom point" [label="no - dead end"];
    "Trace to original trigger" -> "BETTER: Also add defense-in-depth";
}
```

**사용할 때:**
- 에러가 진입점이 아니라 실행 깊은 곳에서 발생
- 스택 트레이스가 긴 콜 체인을 보여줌
- 잘못된 데이터가 어디서 비롯됐는지 불명확
- 어떤 테스트/코드가 문제를 유발하는지 찾아야 함

## 추적 과정 (The Tracing Process)

### 1. 증상을 관찰한다
```
Error: git init failed in /Users/me/project/packages/core
```

### 2. 직접 원인을 찾는다
**어떤 코드가 이걸 직접 유발하나?**
```typescript
await execFileAsync('git', ['init'], { cwd: projectDir });
```

### 3. 묻는다: 무엇이 이걸 호출했나?
```typescript
WorktreeManager.createSessionWorktree(projectDir, sessionId)
  → called by Session.initializeWorkspace()
  → called by Session.create()
  → called by test at Project.create()
```

### 4. 위로 계속 추적한다
**어떤 값이 전달됐나?**
- `projectDir = ''` (빈 문자열!)
- 빈 문자열을 `cwd`로 주면 `process.cwd()`로 해석됨
- 그게 소스 코드 디렉터리다!

### 5. 최초 트리거를 찾는다
**빈 문자열은 어디서 왔나?**
```typescript
const context = setupCoreTest(); // Returns { tempDir: '' }
Project.create('name', context.tempDir); // Accessed before beforeEach!
```

## 스택 트레이스 추가 (Adding Stack Traces)

수동으로 추적할 수 없을 때 계측을 추가한다:

```typescript
// Before the problematic operation
async function gitInit(directory: string) {
  const stack = new Error().stack;
  console.error('DEBUG git init:', {
    directory,
    cwd: process.cwd(),
    nodeEnv: process.env.NODE_ENV,
    stack,
  });

  await execFileAsync('git', ['init'], { cwd: directory });
}
```

**중요:** 테스트에서는 `console.error()`를 쓴다 (logger는 안 보일 수 있음)

**실행 후 캡처:**
```bash
npm test 2>&1 | grep 'DEBUG git init'
```

**스택 트레이스 분석:**
- 테스트 파일 이름을 찾는다
- 호출을 유발한 줄 번호를 찾는다
- 패턴을 식별한다 (같은 테스트? 같은 파라미터?)

## 어느 테스트가 오염을 일으키는지 찾기

테스트 중에 뭔가(엉뚱한 `.git` 폴더 등)가 나타나는데 어느 테스트인지 모를 때:

테스트를 한 번에 하나씩 격리 실행하면서, 매 실행 직후 그 오염 대상이 생겼는지 확인한다. 처음 나타난 순간의 테스트가 범인이다.

```
대상이 없는 깨끗한 상태에서 시작
FOR EACH 테스트 파일:
  - 그 테스트 하나만 실행
  - 오염 대상이 생겼는지 확인
  - 생겼으면 → 이 테스트가 오염원, 멈춤
```

## 실제 예시: 빈 projectDir

**증상:** `.git`이 `packages/core/`(소스 코드)에 생성됨

**추적 체인:**
1. `git init`이 `process.cwd()`에서 실행됨 ← 빈 cwd 파라미터
2. WorktreeManager가 빈 projectDir로 호출됨
3. Session.create()이 빈 문자열을 전달
4. 테스트가 beforeEach 전에 `context.tempDir`에 접근
5. setupCoreTest()이 초기에 `{ tempDir: '' }`을 반환

**근본 원인:** 빈 값에 접근하는 최상위 변수 초기화

**수정:** tempDir를 beforeEach 전 접근 시 throw하는 getter로 변경

**defense-in-depth도 추가:**
- Layer 1: Project.create()이 디렉터리 검증
- Layer 2: WorkspaceManager가 비어있지 않음을 검증
- Layer 3: NODE_ENV 가드가 tmpdir 밖 git init 거부
- Layer 4: git init 전 스택 트레이스 로깅

## 핵심 원칙 (Key Principle)

```dot
digraph principle {
    "Found immediate cause" [shape=ellipse];
    "Can trace one level up?" [shape=diamond];
    "Trace backwards" [shape=box];
    "Is this the source?" [shape=diamond];
    "Fix at source" [shape=box];
    "Add validation at each layer" [shape=box];
    "Bug impossible" [shape=doublecircle];
    "NEVER fix just the symptom" [shape=octagon, style=filled, fillcolor=red, fontcolor=white];

    "Found immediate cause" -> "Can trace one level up?";
    "Can trace one level up?" -> "Trace backwards" [label="yes"];
    "Can trace one level up?" -> "NEVER fix just the symptom" [label="no"];
    "Trace backwards" -> "Is this the source?";
    "Is this the source?" -> "Trace backwards" [label="no - keeps going"];
    "Is this the source?" -> "Fix at source" [label="yes"];
    "Fix at source" -> "Add validation at each layer";
    "Add validation at each layer" -> "Bug impossible";
}
```

**에러가 보이는 곳에서만 고치지 마라.** 역추적해 최초 트리거를 찾는다.

## 스택 트레이스 팁 (Stack Trace Tips)

**테스트에서:** logger 말고 `console.error()`를 쓴다 - logger는 억제될 수 있음
**연산 전에:** 실패 후가 아니라 위험한 연산 전에 로깅한다
**컨텍스트 포함:** 디렉터리, cwd, 환경 변수, 타임스탬프
**스택 캡처:** `new Error().stack`이 전체 콜 체인을 보여준다

## 실제 효과 (Real-World Impact)

디버깅 세션(2025-10-03) 기준:
- 5단계 추적으로 근본 원인 발견
- 출처에서 수정 (getter 검증)
- 4개 방어 계층 추가
- 1847개 테스트 통과, 오염 0
