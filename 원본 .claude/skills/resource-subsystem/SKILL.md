---
name: resource-subsystem
description: Proto_NAVI 런타임 에셋 로드(NaviResourceSubsystem) 작업 시 로드한다. 트리거 — 사용자가 `NaviResourceSubsystem`/`UNaviResourceSubsystem`/`EResourceCategory`/`LoadMontage`/`LoadCAS`/`LoadSequence`/`LoadAsset`/`LoadAssetAsync`/`LoadObject`/`TryLoad`/`LoadSynchronous`/`FSoftObjectPath`/`TSoftObjectPtr`/카테고리 헤드경로/에셋 헤드경로 합성/`HeroMontage`·`EnemyMontage` 등 카테고리/Initialize 헤드경로 등록을 언급하거나, 런타임에 몽타주·CAS·시퀀스·SoftObjectPath 에셋을 로드하는 코드를 작성·수정할 때.
---

# Proto_NAVI 리소스 관리 (NaviResourceSubsystem)

모든 런타임 에셋 로드는 **NaviResourceSubsystem**을 경유해야 한다. `LoadObject()`, `TryLoad()`, `LoadSynchronous()` 등을 직접 호출하지 말 것.

## 카테고리 기반 로드 (테이블 연동)

- 테이블에서 에셋 경로를 읽어 로드할 때는 **카테고리 전용 함수** 사용
- 헤드경로는 `NaviResourceSubsystem.cpp`의 `Initialize()`에서 카테고리 + 경로로 지정
- 에셋명(`.AssetName`)은 자동 추가됨

```cpp
UNaviResourceSubsystem* resMgr = UNaviResourceSubsystem::Get(this);

// 카테고리 기반 (테이블 하위경로) — 몽타주/CAS/시퀀스
EResourceCategory cat = _bIsEnemy ? EResourceCategory::EnemyMontage : EResourceCategory::HeroMontage;
UAnimMontage* montage = resMgr->LoadMontage(cat, nodeData->ComboMontage);
```

## 전체경로 직접 로드 (TSoftObjectPtr 등)

```cpp
// 전체경로 직접 로드 (FSoftObjectPath, TSoftObjectPtr 지원)
UAnimMontage* montage = resMgr->LoadAsset<UAnimMontage>(path);

// 비동기 로드
resMgr->LoadAssetAsync<UAnimMontage>(path, [](UAnimMontage* Loaded)
{
    // 로드 완료 콜백
});
```

## 리소스 관리 규칙

- 새로운 에셋 로드 코드를 작성할 때 반드시 `NaviResourceSubsystem`을 사용할 것
- 테이블에서 에셋을 로드할 때는 **카테고리 전용 함수**(LoadMontage, LoadCAS, LoadSequence)를 우선 사용
- 카테고리 헤드경로 변경이 필요하면 `NaviResourceSubsystem.cpp`의 `Initialize()` 수정
- **예외**: `NaviTableSubsystem`의 DataTable 초기 로드 (서브시스템 초기화 순서 문제)
- 서브시스템을 가져올 수 없는 극초기 시점에서는 폴백으로 직접 로드 허용하되, `// TODO:` 주석으로 마이그레이션 대상 표시

## 전투 에셋 프리로딩 (포인터)

- **`PreloadAllCombatAssets()`**: [NaviResourceSubsystem.h](../../../Source/Proto_NAVI/Data/NaviResourceSubsystem.h). GameMode 시작 시 전투 에셋 일괄 프리로드 (메모리 적재까지 — Niagara GPU 워밍업은 별도, 헤더 주석 참조) 로 첫 사용 히치 방지. 새 프리로드 로직을 만들기 전에 본 함수 확장 여부부터 검토할 것. 상세·최신 상태의 권위는 위키 `resource-preloading-system` 토픽 — 스킬 본문에 상세를 복사하지 않는다.

## 관련 개발 이력

- [25 Subsystem](../../../docs/develop-history/25-subsystem.md) — NaviResourceSubsystem / NaviTableSubsystem 도입 배경, 서브시스템 초기화 순서, 카테고리 기반 로더 설계
