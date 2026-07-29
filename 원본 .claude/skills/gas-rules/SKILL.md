---
name: gas-rules
description: Proto_NAVI GAS(Gameplay Ability System) 작업 시 로드한다. 트리거 — 사용자가 GameplayAbility/`GA_*`/ASC/AbilitySystemComponent/AttributeSet/`AbilitySetData`/`AssetTags`/`ActivationOwnedTags`/`ActivationBlockedTags`/`CancelAbilitiesWithTag`/`BlockAbilitiesWithTag`/`LooseGameplayTag`/`UE_DEFINE_GAMEPLAY_TAG`/`UE_DECLARE_GAMEPLAY_TAG_EXTERN`/`NaviGameplayTags::*`/`State_*` 태그/`Ability_*` 태그/어빌리티 활성·캔슬·블락 로직을 언급하거나, GA 클래스(`UNaviGA_*`/`UGameplayAbility`) / GameplayEffect / FGameplayTag 코드를 작성·수정할 때.
---

# Proto_NAVI GAS 규칙

## 태그 관리 원칙

**모든 어빌리티 태그는 C++ 코드에서만 관리** — BP 태그 필드는 수정하지 않아야 함 (BP 저장값이 C++ 값을 덮어쓰는 문제 방지)

- AssetTags: `SetAssetTags(FGameplayTagContainer)` 사용 (생성자 한정)
- ActivationOwnedTags: 생성자에서 `ActivationOwnedTags.AddTag(...)`로 직접 등록
  - **AssetTags에 등록한 태그는 반드시 ActivationOwnedTags에도 함께 등록** (어빌리티 활성 중 자기 식별 태그가 ASC에 자동 부여되도록)
  - **어빌리티와 생명주기가 동일한 State.* 태그도 ActivationOwnedTags에 등록** (예: GA_Dodge → State_Dodging, GA_Knockdown → State_Knockdown)
- ActivationBlockedTags / CancelAbilitiesWithTag / BlockAbilitiesWithTag: 생성자에서 관리
- LooseGameplayTag: 어빌리티 생명주기와 무관한 상태 태그(예: 다른 GA로 전이되며 유지되는 State_Downed/State_Dead)에만 수동 제어 사용

## 태그 정의 — `UE_DEFINE_GAMEPLAY_TAG_COMMENT` 매크로 사용

**모든 네이티브 게임플레이 태그는 [NaviGameplayTags.h](../../../Source/Proto_NAVI/Public/NaviGameplayTags.h) / [.cpp](../../../Source/Proto_NAVI/Private/NaviGameplayTags.cpp)에 매크로로 정의**할 것.

```cpp
// 헤더 (NaviGameplayTags.h)
namespace NaviGameplayTags
{
    UE_DECLARE_GAMEPLAY_TAG_EXTERN(Ability_Action_Dodge);
}

// 정의 (NaviGameplayTags.cpp)
namespace NaviGameplayTags
{
    UE_DEFINE_GAMEPLAY_TAG_COMMENT(Ability_Action_Dodge, "Ability.Action.Dodge", "어빌리티: 회피");
}

// 사용 (어떤 .cpp에서든)
assetTags.AddTag(NaviGameplayTags::Ability_Action_Dodge);
```

- C++ 식별자는 underscore (`Ability_Action_Dodge`), 태그 문자열은 점 hierarchy (`"Ability.Action.Dodge"`) — 부모/자식 매칭 유지
- `FNativeGameplayTag`는 `operator FGameplayTag()` 암묵 변환을 제공하므로 `FGameplayTagContainer::AddTag()`에 그대로 사용 가능

## Blocking 태그 분류

- **캔슬 오버라이드가 필요한 Blocking 태그**: BP ActivationBlockedTags에 넣지 말고 C++ CanActivateAbility로만 처리 (17-cancel-override-system.md 참조)
- 캔슬 오버라이드 불필요한 태그: C++ ActivationBlockedTags에 추가
- **BlockAbilitiesWithTag**: 반드시 어빌리티 AssetTag를 넣어야 함 — 상태 태그(State.*)를 넣으면 동작 안 함

## LooseGameplayTag 카운트 충돌 주의

여러 시스템이 같은 태그를 Add/Remove할 때 충돌 가능. 두 가지 규칙:

1. **단순 1회 제거** (`RemoveLooseGameplayTag`): 해당 시스템이 Add한 1개만 제거할 때 사용
2. **전량 제거** (`GetTagCount` 후 `RemoveLooseGameplayTag(tag, count)`): 특정 시스템(콤보 노드 등)이 누적 Add한 것을 한 번에 정리할 때 사용

다른 시스템이 붙인 카운트를 건드리면 안 되는 경우(예: 그로기 중 ResetCombo)에는 상태 태그를 먼저 체크하고 제거 여부를 판단할 것

## 재사용 GAS 인프라 인벤토리 (포인터)

새 GAS 코드를 작성하기 전에 아래 재사용 자산의 존재를 먼저 확인할 것 — 같은 목적의 로직을 새로 만들면 중복 구현이다. 본 절은 **존재 인지용 포인터** (이름 / 위치 / 한 줄 용도) 만 담는다. 동작 상세·최신 상태의 권위는 헤더 주석 + 위키 `gas-ability-infrastructure` 토픽 (`wiki/topics/gas-ability-infrastructure.md`) — 스킬 본문에 상세를 복사하지 않는다 (갱신 사이클이 없는 스킬에 내용을 담으면 드리프트가 재발하므로).

- **GA Refresh (soft restart) — `TryRefresh(Payload)`**: [NaviGameplayAbility.h](../../../Source/Proto_NAVI/AbilitySystem/Abilities/NaviGameplayAbility.h) virtual base. 활성 중인 GA 를 재시작·갱신하는 표준 채널 (`FNaviAbilityRefreshPayload` 상속 페이로드 + `TConstStructView`). 활성 GA 갱신 로직을 새로 만들지 말고 본 virtual 을 override 할 것.
- **태그 기반 활성/Refresh 통합 — `TryRefreshAbilitiesByTag` / `TryActivateOrRefreshAbilitiesByTag`**: [NaviAbilitySystemComponent.h](../../../Source/Proto_NAVI/AbilitySystem/NaviAbilitySystemComponent.h). AssetTag 매칭 spec 을 "활성이면 Refresh / 비활성이면 Activate" 단일 루프로 처리하는 통합 헬퍼. 호출부에서 Refresh 실패 → Activate 폴백 패턴을 직접 조립하지 말 것.
- **쿨다운 SetByCaller 일반화 — `GetCooldownSetByCallerPair()`**: [NaviGameplayAbility.h](../../../Source/Proto_NAVI/AbilitySystem/Abilities/NaviGameplayAbility.h). 서브클래스는 본 함수만 override 하면 베이스 `ApplyCooldown` 이 SetByCaller 값을 자동 주입 — GA 별 쿨다운 GE / `ApplyCooldown` override 별도 제작 금지 (적용 예: `NaviGA_Dodge`).
- **슈퍼아머 실효 레벨 — `ResolveEffectiveSuperArmorLevel(ASC)`**: [NaviCharacterUtils.h](../../../Source/Proto_NAVI/Utility/NaviCharacterUtils.h). 슈퍼아머 레벨 판정 단일 진입점 — `State.Vulnerable` 중 억제 (None 반환) 까지 캡슐화. raw 레벨 조회 + Vulnerable 태그 직접 체크 조합을 호출부에 새로 쓰지 말 것.
- **`State.Vulnerable` LooseTag 상태 머신**: `NaviGameplayTags` 정의, 수명 관리는 Hit/Groggy 계열 GA 가 소유. 소비 측은 위 `ResolveEffectiveSuperArmorLevel` 경유 — 태그 직접 분기 신설 금지.

## 관련 개발 이력

GAS 시스템의 설계 배경, 시행착오, 핵심 결정은 아래 develop-history 원본 참조:

- [02 GAS Ability System](../../../docs/develop-history/02-gas-ability-system.md) — GAS 시스템 전반: ASC/AttributeSet 구조, AbilitySetData 도입 배경
- [17 Cancel Override System](../../../docs/develop-history/17-cancel-override-system.md) — 캔슬 오버라이드 시스템 + Blocking 태그를 ActivationBlockedTags에서 분리한 사유
- [36 Blocked Tag Removal Plan](../../../docs/develop-history/36-blocked-tag-removal-plan.md) — Blocking 태그 정리 계획: 어떤 태그가 왜 제거됐는지
- [65 Gameplay Tags Macro Migration](../../../docs/develop-history/65-gameplay-tags-macro-migration.md) — `UE_DEFINE_GAMEPLAY_TAG_COMMENT` 매크로 도입 이력
