# 다층 방어 검증 (Defense-in-Depth Validation)

## 개요

잘못된 데이터로 생긴 버그를 고칠 때, 한 곳에 검증을 추가하면 충분해 보인다. 하지만 그 단일 체크는 다른 코드 경로, 리팩터링, 목(mock)으로 우회될 수 있다.

**핵심 원칙:** 데이터가 지나가는 모든 계층에서 검증한다. 버그가 구조적으로 불가능하게 만든다.

## 왜 여러 계층인가 (Why Multiple Layers)

단일 검증: "버그를 고쳤다"
다중 계층: "버그를 불가능하게 만들었다"

계층마다 잡는 경우가 다르다:
- 진입 검증은 대부분의 버그를 잡는다
- 비즈니스 로직은 엣지 케이스를 잡는다
- 환경 가드는 컨텍스트별 위험을 막는다
- 디버그 로깅은 다른 계층이 실패할 때 돕는다

## 네 계층 (The Four Layers)

### Layer 1: 진입점 검증 (Entry Point Validation)
**목적:** API 경계에서 명백히 잘못된 입력을 거부

```typescript
function createProject(name: string, workingDirectory: string) {
  if (!workingDirectory || workingDirectory.trim() === '') {
    throw new Error('workingDirectory cannot be empty');
  }
  if (!existsSync(workingDirectory)) {
    throw new Error(`workingDirectory does not exist: ${workingDirectory}`);
  }
  if (!statSync(workingDirectory).isDirectory()) {
    throw new Error(`workingDirectory is not a directory: ${workingDirectory}`);
  }
  // ... proceed
}
```

### Layer 2: 비즈니스 로직 검증 (Business Logic Validation)
**목적:** 이 연산에 데이터가 타당한지 보장

```typescript
function initializeWorkspace(projectDir: string, sessionId: string) {
  if (!projectDir) {
    throw new Error('projectDir required for workspace initialization');
  }
  // ... proceed
}
```

### Layer 3: 환경 가드 (Environment Guards)
**목적:** 특정 컨텍스트에서 위험한 연산을 방지

```typescript
async function gitInit(directory: string) {
  // In tests, refuse git init outside temp directories
  if (process.env.NODE_ENV === 'test') {
    const normalized = normalize(resolve(directory));
    const tmpDir = normalize(resolve(tmpdir()));

    if (!normalized.startsWith(tmpDir)) {
      throw new Error(
        `Refusing git init outside temp dir during tests: ${directory}`
      );
    }
  }
  // ... proceed
}
```

### Layer 4: 디버그 계측 (Debug Instrumentation)
**목적:** 사후 분석을 위한 컨텍스트 캡처

```typescript
async function gitInit(directory: string) {
  const stack = new Error().stack;
  logger.debug('About to git init', {
    directory,
    cwd: process.cwd(),
    stack,
  });
  // ... proceed
}
```

## 패턴 적용 (Applying the Pattern)

버그를 찾으면:

1. **데이터 흐름을 추적한다** - 잘못된 값은 어디서 비롯되고 어디서 쓰이나?
2. **모든 체크포인트를 지도화한다** - 데이터가 지나가는 모든 지점을 나열
3. **각 계층에 검증을 추가한다** - 진입, 비즈니스, 환경, 디버그
4. **각 계층을 테스트한다** - Layer 1을 우회해 보고 Layer 2가 잡는지 확인

## 세션 예시 (Example from Session)

버그: 빈 `projectDir`이 소스 코드에서 `git init`을 유발

**데이터 흐름:**
1. 테스트 셋업 → 빈 문자열
2. `Project.create(name, '')`
3. `WorkspaceManager.createWorkspace('')`
4. `git init`이 `process.cwd()`에서 실행

**추가한 네 계층:**
- Layer 1: `Project.create()`이 비어있지 않음/존재/쓰기가능 검증
- Layer 2: `WorkspaceManager`가 projectDir 비어있지 않음 검증
- Layer 3: `WorktreeManager`가 테스트 중 tmpdir 밖 git init 거부
- Layer 4: git init 전 스택 트레이스 로깅

**결과:** 1847개 테스트 모두 통과, 버그 재현 불가

## 핵심 통찰 (Key Insight)

네 계층 모두 필요했다. 테스트 중 각 계층이 다른 계층이 놓친 버그를 잡았다:
- 다른 코드 경로가 진입 검증을 우회
- 목(mock)이 비즈니스 로직 체크를 우회
- 플랫폼별 엣지 케이스에 환경 가드가 필요
- 디버그 로깅이 구조적 오용을 식별

**검증 한 곳에서 멈추지 마라.** 모든 계층에 체크를 추가한다.
