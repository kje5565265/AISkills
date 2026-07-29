---
name: table-system
description: Proto_NAVI 테이블(데이터테이블) 시스템 작업 시 로드한다. 트리거 — (1) 구체 테이블 이름 언급: Character / Monster / NPC / NodeTable / AttackInfo / ComboTable / EnemyBTConfig / EnemyBehaviorWeight / _EnumType 또는 이들의 xlsx/CSV/DataTable 형태; (2) 테이블 구조 논의: "테이블 신설/추가/제거/병합/분리", "컬럼 추가/삭제/변경", "Row 추가/삭제", "외래 키", "캐릭터 테이블", "신규 테이블", "테이블 구조 재편" 등 한국어 표현; (3) 기술 키워드: xlsx/CSV/DataTable/Row 구조체/NaviTableImporter/`FNavi*Row`/`NaviData::*` 캐시 API/`FindByXXXID`/`GetDataByKey`/멀티시트(Hero/Enemy)/`AttackInfoID`·`NodeID`·`ComboID`·`MonsterID`·`EnemyBTId` 등 테이블 컬럼/`../GameDataTable/`/`ResultCSV/`/`DataTable .uasset`/`DefaultGame.ini` 테이블 등록; (4) 데이터 값 질문: 테이블 데이터 값을 묻거나 테이블에서 값을 읽는 코드를 작성·수정할 때; (5) lookup/조회/검색 단어 사용 감지 — 사용자가 이런 표현 쓰면 즉시 로드하여 "참조" 룰 자가 검증.
---

# Proto_NAVI 테이블 시스템 (데이터 파이프라인)

게임 개발에서 "테이블"이란 기획자가 Excel(xlsx)로 관리하는 게임 데이터를 의미한다. 프로그래머는 이 xlsx를 엔진 내부에서 CSV로 변환한 뒤 게임에서 불러와 사용한다.

## 용어 — "참조"

테이블에서 값을 가져오는 동작은 **"참조"** 로 통일해 부른다. `lookup`/`조회`/`검색` 같은 영어·다른 한국어 표현은 사용자 응답·코드 주석·문서에서 사용 금지. 일관된 한국어 용어 유지.

- O: "EnemyBTConfig 의 NodeID 컬럼을 참조한다"
- X: "EnemyBTConfig 의 NodeID 컬럼을 lookup 한다" / "조회한다"

본 프로젝트에서는 이 과정을 자동화한 **NaviTableImporter** 시스템이 구축되어 있다:
- **파이프라인**: `xlsx -> Python(openpyxl) -> CSV + Meta JSON -> NaviTableImporter -> Row 구조체 자동생성 + UDataTable .uasset`
- **xlsx 소스 경로**: `../GameDataTable/` (프로젝트 외부)
- **자동 생성물**: `FNavi{TableName}Row` 구조체, `NaviData::{TableName}` 캐시 접근 API, DataTable 에셋, Settings/Subsystem 등록
- **임포트 진입점** (3경로, 모두 `FNaviTableImporter::Execute` 단일 파이프라인 → 산출물 동일):
  - 에디터 메뉴 > 데이터 > 테이블 임포트 (또는 툴바 버튼) — 사람 클릭
  - **헤드리스 CLI 커맨드릿** — 에디터 닫은 상태 (아래 §헤드리스 임포트 — CI용)
  - **엔진 기동 중 in-editor UFUNCTION** — 에디터 켠 채로 AI 에이전트·스크립트 무인 트리거 (아래 §엔진 기동 중 in-editor 임포트)

## 임포트 워크플로우 (역할 분리)

| 작업 | 엔진 밖 (import_tables.bat) | 엔진 안 (임포트 버튼) |
|------|---------------------------|---------------------|
| 테이블 구조 변경 (컬럼/시트 추가삭제) | O -> 빌드 필수 | X |
| 데이터 수정 (값 변경) | X | O -> 빌드 불필요 |

- **엔진 밖 배치파일**: xlsx -> CSV + Meta -> Row 구조체 .h/.cpp + Settings/Subsystem 코드 생성
- **엔진 안 임포트 버튼**: CSV -> DataTable .uasset 생성 + DefaultGame.ini 업데이트만 (코드 변경 없음)

## 헤드리스 임포트 (CLI / AI 에이전트)

"엔진 안 임포트 버튼" 단계를 **에디터 GUI 없이 커맨드릿으로** 실행할 수 있다. AI 에이전트가 테이블 임포트까지 무인 자동화할 때 사용. 버튼과 **같은 파이프라인**(`FNaviTableImporter::Execute`)이라 결과 동일.

```bash
# CSV -> DataTable .uasset + DefaultGame.ini + 소프트포인터 해소 (헤드리스)
"/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" \
  "<PROJECT>/Proto_NAVI.uproject" -run=NaviImportTables -unattended -nopause -nosplash
```

- **전 파이프라인 헤드리스**: 구조 변경 시 (1) xlsx 편집 → (2) `python -X utf8 Tool/generate_table_code.py`(엔진 밖, 코드 생성 — `.bat`은 `pause` 있어 직접 `.py` 호출) → **빌드** → (3) 본 커맨드릿(CSV→uasset). 데이터만 변경 시 (2) 빌드 생략하고 (3)만.
- `-unattended` 필수: `Execute()` 내부 `FMessageDialog`가 UI 없이 로그 처리돼 블록 안 됨.
- **최초 참조 테이블 caveat**: 캐릭터가 소프트 참조하는 신규 테이블(예: `ComboTable_Fodder`)을 처음 만들 때, 이름 순 임포트로 참조원(`Character`)이 먼저 처리되면 1회차에 `Failed to find object` 경고가 뜬다. soft path는 저장되고 **2회차 실행은 경고 없이 clean** — 신규 참조 테이블 최초 생성 시 커맨드릿을 2번 돌리면 확실.
- 구현·상세: [DH:headless-table-import](../../../docs/develop-history/2026-07-03-headless-table-import.md) (`UNaviImportTablesCommandlet`, 모듈 로딩 페이즈 `Default` 필요 이유 포함).

## 엔진 기동 중 in-editor 임포트 (UFUNCTION)

에디터를 **켠 채로** AI 에이전트·스크립트가 무인으로 임포트를 트리거한다. 헤드리스 커맨드릿은 에디터를 닫아야 하고 버튼은 사람 클릭이 필요한데, 이 경로는 엔진을 껐다 켜지 않고 반복 임포트가 가능하다. 툴킷 `execute_script`(python)로 얇은 UFUNCTION 래퍼를 반사 호출한다 — 로직은 헤드리스·버튼과 같은 `FNaviTableImporter::Execute` 단일 진실원.

```python
import unreal
unreal.NaviTableTools.import_tables()   # bShowDialogs=false 기본 — 모달 없이 로그로 처리
```

- **모달 억제 = 명시 인자**: `Execute(bool bShowDialogs)`. 에디터를 켠 상태 python 호출은 `-unattended`가 아니므로, `bShowDialogs=false`(기본)로 내부 `FMessageDialog`를 로그 처리해야 스크립트가 블록되지 않는다. 커맨드릿·버튼은 기본값 인자라 무변경.
- **`execute_script` 정책**: 툴킷이 `description` 파라미터(또는 `@Description` 헤더)를 필수로 요구한다. 누락 시 스크립트 실행 전 거부됨.
- **최초 참조 테이블 caveat**: 헤드리스와 동일 — 신규 소프트참조 테이블 최초 생성 시 1회차 `Failed to find object` 무해 경고, 2회 호출로 clean.
- **왜 툴킷 전용 MCP 툴을 안 만드나**: 임포트 로직은 Proto_NAVIEditor의 프로젝트 고유 정책이라, 제네릭 재사용 플러그인(`UELLMToolkit`)에 넣으면 의존 방향이 역전된다. `execute_script` + UFUNCTION 하나로 CLI 일관성이 확보되므로 전용 툴은 불필요 (여러 UE 프로젝트 재사용 파이프라인이 될 때만 정당 — Proto1 범위 밖).
- 구현·상세: [DH:in-editor-table-import](../../../docs/develop-history/2026-07-03-in-editor-table-import.md) (`UNaviTableTools` 래퍼, `bShowDialogs` 인자, 실측 검증 포함).

## 멀티 시트 규칙

- 하나의 xlsx에 여러 시트(Hero/Enemy 등)를 넣으면 **Row 구조체는 1개 공유**, **캐시는 시트별 분리**
- 시트 이름이 `!`로 시작하면 스킵 (참고용 시트)
- 시트가 1개면 기존과 동일하게 동작 (하위 호환)
- 멀티 시트 테이블의 캐시 접근: `NaviData::ComboTable::GetAllHero()` / `GetAllEnemy()`

## 테이블 데이터 조회 규칙

- 테이블 데이터에 어떤 값이 들어있는지 물어보면, `../GameDataTable/ResultCSV/` 폴더의 해당 CSV 파일을 읽어서 실제 데이터 기반으로 대답할 것
- 테이블 데이터가 궁금할 때 사용자에게 묻지 말고, `../GameDataTable/ResultCSV/`의 CSV를 직접 읽어서 확인할 것

## 테이블 데이터 접근 규칙

- 테이블에서 데이터를 검색하는 함수는 반드시 해당 테이블 Row 헤더의 **`[커스텀 선언 시작/끝]` 마커 안**에 구현할 것 (예: `NaviData::NodeTable::FindByNodeIDHero()`)
- 일반 코드(Component, GA 등)에서는 `GetAll()`로 직접 순회하지 말고, 위에서 만든 검색 함수를 호출할 것
- 멀티 시트 테이블은 시트별 검색 함수를 만들 것 (예: `FindByNodeIDHero()` / `FindByNodeIDEnemy()`)

## 테이블에서 리소스 로드 시 규칙

- 테이블에 에셋 경로가 들어있으면 반드시 **NaviResourceSubsystem**의 카테고리 기반 함수로 로드할 것
- 테이블에는 **하위경로만** 기입 (예: `/Normal/AM_Katana_L1_1`), 헤드경로는 NaviResourceSubsystem이 카테고리별로 합산
- Hero/Enemy 구분이 필요한 경우 `_bIsEnemy`로 카테고리를 분기하여 `LoadMontage(Category, path)` 호출

```cpp
// 올바른 방식 — 카테고리 기반 몽타주 로드
EResourceCategory category = _bIsEnemy ? EResourceCategory::EnemyMontage : EResourceCategory::HeroMontage;
UAnimMontage* montage = resMgr->LoadMontage(category, nodeData->ComboMontage);
```

## XXXID 컬럼 패턴 (외래 키)

테이블 컬럼 이름이 `XXXID` 형태이면, **다른 테이블에서 같은 이름의 컬럼 값으로 데이터를 찾아오라는 의미**다.

- 예: `NodeTable.AttackInfoID = "ATK_Katana_L1_1"` -> `AttackInfo` 테이블에서 `AttackInfoID` 컬럼 값이 `"ATK_Katana_L1_1"`인 행을 찾아옴
- `GetDataByKey()`는 DataTable의 **Row Name** 기준 검색이므로 절대 사용하지 말 것 — Row Name은 기획자가 구분용으로 넣은 숫자(`1`, `2`, `3`...)이며 의미없는 값임
- 반드시 **컬럼 값 기반 검색 함수** `FindByXXXID(const FString&)`를 해당 테이블의 커스텀 영역에 추가하고, 그 함수를 호출할 것

```cpp
// 잘못된 방식 (Row Name으로 찾으므로 항상 실패)
NaviData::AttackInfo::GetDataByKeyHero(FName(*nodeData->AttackInfoID));

// 올바른 방식 (AttackInfoID 컬럼 값으로 검색)
NaviData::AttackInfo::FindByAttackInfoIDHero(nodeData->AttackInfoID);
```

## 관련 개발 이력

테이블 시스템의 설계 배경, 시행착오, 확장 결정은 아래 develop-history 원본 참조:

- [16 테이블 임포트 시스템](../../../docs/develop-history/16-table-import-system.md) — NaviTableImporter 파이프라인 도입 이력 (xlsx → CSV → Row 구조체 자동생성)
- [33 테이블 익스포트 / 동기화 시스템](../../../docs/develop-history/33-table-export-sync-system.md) — 멀티 시트 / 익스포트 동기화 확장 이력
- [DH:headless-table-import](../../../docs/develop-history/2026-07-03-headless-table-import.md) — 헤드리스 CLI 커맨드릿 (에디터 닫은 상태 무인 임포트)
- [DH:in-editor-table-import](../../../docs/develop-history/2026-07-03-in-editor-table-import.md) — 엔진 기동 중 in-editor UFUNCTION 래퍼 (에디터 켠 채 무인 임포트)
