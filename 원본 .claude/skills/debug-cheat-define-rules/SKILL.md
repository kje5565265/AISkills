---
name: debug-cheat-define-rules
description: Proto_NAVI 디버그/치트 코드의 빌드 구성별 심볼 수명(#if 가드) 규칙. 트리거 — 디버그 CVar(`CVarDebug*`/`NaviDebugCVars`/`TAutoConsoleVariable`)·치트 커맨드(`FAutoConsoleCommand`)·CVar 제어 상주 디버그 로그·디버그 드로우(`DrawDebug*`) 코드를 작성·수정하거나, `#if ENABLE_DRAW_DEBUG`/`UE_BUILD_SHIPPING`/`UE_BUILD_TEST`/`WITH_EDITOR` 가드를 선택·검토하거나, `ECVF_Cheat`/쉬핑·Test 빌드 컴파일 안전성/패키징 심볼 수명을 다룰 때 자동 로드한다. 원인 특정 후 제거할 임시 `UE_LOG` 만 추가하는 경우는 제외한다.
---

# 디버그/치트 코드 #define 가드 규칙 (단일 진실원)

이 스킬은 디버그/치트 코드(콘솔 CVar · 디버그 로그 · 디버그 드로우 · 치트 커맨드)를 작성·수정할 때
적용하는 **빌드 구성별 심볼 수명 규칙**의 단일 출처다. 결정 여정·반려 옵션·QA 변형 스케치는
`DH:shipping-symbol-lifetime` (`docs/develop-history/2026-07-16-shipping-symbol-lifetime.md`) 참조.

> **왜 스킬로 분리했나** — 이 규칙은 디버그 코드를 만지는 그 순간에만 필요하다. 위반의 발현 지점이
> 쉬핑/Test 빌드라 에디터·Development 에서는 무증상이고(최초 쉬핑 빌드에서 미가드 18곳 C2065 일괄
> 발현, 2026-07-16), 작성 시점에 규칙이 컨텍스트에 없으면 사고를 만든다. 트리거 로드로 그 순간
> 재투입한다.

---

## 0. 디버그 코드 작성 직후 자가 점검 3줄

1. 새 디버그 CVar/코드의 **사용처 전부**가 **선언부와 같은 `#if` 가드** 안에 있는가
2. 가드로 유일 호출부가 사라진 **파일 스코프 static 헬퍼의 정의부도 대칭 가드**했는가 (심볼 수명 일치)
3. **쉬핑 타깃 컴파일**을 돌렸는가 — Development green ≠ Shipping green (§5 명령)

## 1. 핵심 원칙

- **디버그/치트 코드는 사용처에 `#if` 직접 가드.** "중앙 접근자 함수로 감싸고 사용처는 가드 없이"
  구조는 반려됨(2026-07-16 사용자 결정) — ① 접근자가 쉬핑에서 false 하드코딩 → 향후 QA 치트 봉쇄
  ② 사용처에서 `#if` 가 안 보여 IDE 딤드(비활성 코드 표시) 이점 상실.
- **표준 쉬핑에서는 바이너리 물리 제거가 목표.** 본 프로젝트(PC/스팀)의 최우선은 **역공학 차단** —
  `#if` 는 텍스트를 전처리에서 제거해 치트 커맨드명(`navi.debug.*`)이 바이너리에 안 남는다.
  `if (false)` 는 문자열이 남으므로 다름. 세키로류 하드코어에서 치트명 노출 = 밸런스 붕괴.
- **가드는 선언부와 동일하게 맞춘다.** 선언이 `#if ENABLE_DRAW_DEBUG` 면 사용처도 같은 매크로.
  임의로 `!UE_BUILD_SHIPPING` 을 쓰면 Test 빌드에서 선언은 없는데 사용처는 살아남아 또 깨진다.
- **임시 디버그 로그와 상주 디버그 도구를 구분한다.** 원인 특정 후 제거할 임시 로그(Log-First 진단)는
  가드 대상이 아니라 **제거 대상**이다 (CLAUDE.md 임시 코드 룰 — `[키워드]` + `// TODO: 제거 예정`).
  본 스킬의 가드 규칙은 **상주하는 디버그 도구**(콘솔 CVar · 디버그 드로우 · 치트)에 적용된다.
  임시 로그를 제거하지 않고 상주 전환하기로 결정한 순간부터 §2 가드 표를 적용한다.

## 2. 가드 선택 표

| 상황 | 가드 | 이유 |
|------|------|------|
| `CVarDebug*` (NaviDebugCVars) 사용처 | `#if ENABLE_DRAW_DEBUG` | 선언부가 이 가드. 동일 매칭 필수 |
| 새 디버그 CVar/치트 선언 | `#if ENABLE_DRAW_DEBUG` (기존 NaviDebugCVars 합류) | 단일 가드 축 유지 |
| `DrawDebug*` 호출 블록 | `#if ENABLE_DRAW_DEBUG` | 기본 설정에는 no-op 스텁이 있지만 인자는 평가됨. 코드·문자열 물리 제거 + `SHIPPING_DRAW_DEBUG_ERROR=1` 호환 |
| 에디터 전용 코드 (에디터 모듈/프리뷰) | `#if WITH_EDITOR` | 빌드 구성과 별개 축. 패키징에서 링크 에러 방지 |
| 쉬핑만 빼고 남기고 싶은 코드 | 원칙적으로 지양 | `!UE_BUILD_SHIPPING` 은 Test 에선 살아남음을 인지하고 쓸 것 |
| 임시 디버그 로그 (Log-First 진단) | 가드 불필요 | 제거가 원칙 (CLAUDE.md 임시 코드 룰). 상주 전환 결정 시 본 표 적용 |

## 3. 엔진 실측 사실 (UE 5.7 소스 grep 재확인, 2026-07-23)

- `ENABLE_DRAW_DEBUG` = `!(UE_BUILD_SHIPPING || UE_BUILD_TEST) || WITH_EDITOR` — 비-Editor
  Shipping/Test 게임 타깃에서 0 (Shipping 전용 아님). 에디터/Development 에선 1이라 무증상
  (`EngineDefines.h` → `DrawDebugHelpers.h`).
- `DrawDebugLine/Sphere/String` 등은 쉬핑/Test 에서 기본적으로 **빈 no-op 인라인 스텁 제공**.
  단 `SHIPPING_DRAW_DEBUG_ERROR=1` 이면 스텁 대신 선언 자체가 사라져 미가드 호출이 컴파일 에러가 된다.
  스텁 경로도 함수 인자의 평가·부작용까지 없애지는 않으므로 호출 블록은 §2처럼 직접 가드한다
  (`DrawDebugHelpers.h`).
- NaviDebugCVars 의 CVar/커맨드는 전부 `ECVF_Cheat`. 쉬핑에서 `DISABLE_CHEAT_CVARS=1` 이고
  `IConsoleObject::IsEnabled()` 가 false 를 반환해 **콘솔 조회·변경·실행 경로를 차단**한다.
  등록 심볼/문자열 제거 또는 C++ 직접 참조 제거는 아니므로 `#if` 물리 제거와 별개
  (`Build.h`, `IConsoleManager.h`, `ConsoleManager.cpp`).
- Launcher 설치 엔진에서 `bUseConsoleInShipping`/`CustomConfig`/`GlobalDefinitions` 같은
  `[RequiresUniqueBuildEnvironment]` 값을 기본 타깃과 다르게 바꾸면 Unique 환경이 필요하지만,
  설치 엔진은 Unique 타깃 빌드를 거부한다. `ProjectDefinitions` 는 이 속성이 없고
  `!bTreatAsEngineModule` 모듈에만 주입된다 (`TargetRules.cs`, `RulesAssembly.cs`, `UEBuildModuleCPP.cs`).

## 4. 함정 카탈로그 (실사고 기반)

1. **static 헬퍼 대칭 가드** — 사용처를 가드해서 파일 스코프 static 함수의 유일 호출부가 사라지면,
   **정의부도 같은 가드로 감쌀 것**. 심볼 수명을 맞추고 다른 컴파일러/경고 정책의 미사용 함수 진단을
   피한다. UE 5.7 Windows/MSVC 는 현재 C4505 를 비활성화하므로 이를 UHT 에러라고 설명하지 않는다.
   (대칭 정리 사례: `PostureLog_StaminaActionName`, 2026-07-20)
2. **`#if UE_BUILD_SHIPPING return; #endif` 금지** — 뒤 코드가 도달 불가(C4702)로 쉬핑에서 에러.
   **함수 본문 전체를 `#if !UE_BUILD_SHIPPING ... #endif` 로 감싸** 빈 함수를 남길 것.
   C4702 는 UHT 가 아니라 UE Windows/MSVC 컴파일러 설정에서 에러로 승격된다.
   (사례: `NaviAIWatchdogComponent::Record` 쉬핑 무력화 실험 중 실측, 2026-07-20 — 원인 배제 실험용
   임시 가드였고 실험 종료 후 원복되어 현재 코드·git 이력에는 없음. 쉬핑 컴파일 에러 → 본문 전체
   감싸기로 재컴파일 통과까지 세션에서 실측한 사례)
3. **Development green ≠ Shipping green** — 가드 위반은 에디터/Development 에서 절대 안 드러난다.
   디버그 코드를 추가·수정한 세션은 §5 쉬핑 컴파일을 1회 돌려 종결할 것. 통과시킨 빌드 구성이
   결함 발현 조건을 배제하는 "잘못된 oracle" 패턴 (unity-build-mask 와 동류).
4. **가드 범위에 정상 로직 혼입 금지** — 디버그 출력과 함께 계산하던 정상 상태 갱신·반환값까지
   `#if` 안으로 옮기면 Shipping/Test 의 실제 게임 동작이 바뀐다. 디버그 전용 인자 계산·출력만
   가드하고, 정상 로직은 가드 밖에 유지한다.

## 5. 쉬핑 컴파일 검증 명령 (게임 타깃, 에디터 안 끄고 가능)

```powershell
& "C:\Program Files\Epic Games\UE_5.7\Engine\Build\BatchFiles\Build.bat" `
  Proto_NAVI Win64 Shipping "C:\UE5\Proto_NAVI\Proto_NAVI\Proto_NAVI.uproject" -WaitMutex -NoHotReloadFromIDE
```

- 게임 타깃 쉬핑 컴파일은 에디터 DLL 과 별개 산출물이라 에디터 켜진 채 실행 가능.
- UHT 의 `-WarningsAsErrors` 는 리플렉션 헤더 분석 경고에만 적용된다. `.cpp` 의 C++ 경고는
  컴파일러 단계 소관이며, UE Windows 컴파일러 설정은 C4702 등 다수 경고를 개별 에러로 승격한다.
  따라서 UHT 통과가 아니라 **게임 타깃 Shipping 전체 컴파일 성공**을 완료 근거로 삼는다.

## 6. 지금 안 하기로 한 것 (재론 시 DH 참조)

- **QA 쉬핑 치트 변형** (`NAVI_DEBUG_CHEATS` 별도 매크로 축) — 요구만 확인, 미착수 (사용자 결정).
- **CI 쉬핑 게이트 / 정적 감사 스크립트** — 안 함.

## 관련

- 결정 여정·반려 옵션 단일 출처: `DH:shipping-symbol-lifetime`
- 패키징 일반 원칙(생성자 런타임 호출 금지 등): `CLAUDE.md` §C++ 코딩 규칙 "패키징/쿠킹 안전성"
- 빌드 절차: `build-procedure` 스킬
