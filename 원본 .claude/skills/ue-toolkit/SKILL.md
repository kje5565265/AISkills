UE LLM Toolkit 도메인 지식을 로드한다. (all | code | blueprints | assets | debug | tooling | meta | init)

## 파라미터

`$ARGUMENTS` — 로드할 도메인 이름. 비어있으면 `all`로 동작한다.

## 사용 가능한 도메인

- `all` — 아래 모든 도메인을 순서대로 로드 (기본값)
- `code` — C++ 게임플레이, TObjectPtr, CMC, 빌드 전략
- `blueprints` — 노드 조작, 스테이트 머신, AnimBP 생성
- `assets` — FBX 임포트, 리타겟, 에셋 검색
- `debug` — PIE 자동화, 입력 주입, 출력 로그, 시퀀스 빌드
- `tooling` — 플러그인 아키텍처, 확장 패턴
- `meta` — 도메인 시스템 개요, 로딩 가이드

## 실행 규칙

1. `$ARGUMENTS`가 비어있으면 `all`로 취급한다.
2. `all`이면 `code`, `blueprints`, `assets`, `debug`, `tooling`, `meta` 전체를 순서대로 로드한다.
3. `+`로 복합 요청 가능 (예: `/ue-toolkit code + debug`).
4. 각 도메인에 대해 아래 두 경로의 파일을 순서대로 읽는다:
   - **플러그인 도메인** (일반 UE 5.7 패턴): `Plugins/UELLMToolkit/Resources/domains/<domain>.md`
   - **프로젝트 도메인** (프로젝트 고유): `<프로젝트 루트>/domains/<domain>.md`
5. 두 파일 모두 존재하면 플러그인 도메인을 먼저, 프로젝트 도메인을 이어서 읽는다. 한쪽만 존재하면 존재하는 것만 읽는다.

## Proto_NAVI 안전 규칙

- 코드만 수정하는 작업은 일반 파일 편집과 빌드 절차를 우선하고, UE LLM Toolkit을 불필요하게 호출하지 않는다.
- 블루프린트, 에셋, 애니메이션, 레벨 등 에디터 자산 변경이 필요한 경우에만 toolkit/MCP 절차를 사용한다.
- 에디터 자산을 수정하기 전에는 변경 대상과 예상 결과를 짧게 설명하고 사용자 확인을 받는다.
- 에디터 실행이 필요하면 빌드 성공 여부를 먼저 확인하고, 프로젝트 표준 실행 스크립트를 우선 사용한다.
- MCP/툴킷 명령 전에는 연결 상태와 대상 자산 경로를 확인한다. (2026-07-06 부터 CLI/브릿지가 신원 가드로 오연결을 자동 차단한다 — `ue-tool.sh` 실행 시 `--port` 를 지정하지 말고 자동 해석에 맡길 것. 상세 `pitfalls.md` §8)
- 실패한 MCP/툴킷 명령은 반복 호출하지 말고, 실패 로그와 다음 조치가 필요한 지점을 보고한다.
- 모든 작업은 `CLAUDE.md`의 `행동 제약` 섹션 (변경 안전성 5종 + 빌드 절차 + 완료 전 검증 룰) 을 따른다.
- MCP/툴킷 사용 중 반복 발견된 함정 (BP CDO reset / BT 에디터 UI stale / 첫 PIE 실패 디버깅 등) 은 `pitfalls.md` 누적 참조. 새 함정 발견 시 같은 파일에 섹션 1개 추가.

## 초기화 (`/ue-toolkit init`)

`$ARGUMENTS`가 `init`이면, 아래 문서를 읽고 그대로 따를 것:

```
Plugins/UELLMToolkit/Resources/prep-init-guide.md
```

위 문서에 프로젝트 스캔, 플레이어 캐릭터 탐지, 도메인 파일 생성 절차가 모두 포함되어 있다. 임의로 변형하지 말 것.

## Instruction
아래 문서를 숙지할 것.
```
Plugins\UELLMToolkit\Instruction.md
```
