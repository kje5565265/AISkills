---
name: unreal-engine-cpp-pro
description: "UE 5.7 C++ 전문 가이드. 런타임 도메인(UObject 위생, GC, 소프트 레퍼런스, 성능 패턴, Epic 코딩 규칙)과 에디터 도메인(Slate, IDetailCustomization, UFactory, Commandlet, UEditorSubsystem, FEdMode, Content Browser 확장)을 포괄한다. Python 에디터 스크립팅은 ue5-python-editor-scripting 사용."
---

# Unreal Engine C++ Pro

This skill provides expert-level guidelines for developing with Unreal Engine 5.7.1 using C++. It covers two domains:
1. **Runtime/Gameplay** — UObject hygiene, performance patterns, best practices
2. **Editor Tooling** — C++ 기반 에디터 자동화, 커스텀 에디터 UI, 에셋 파이프라인

## When to Use

Use this skill when:
- Developing C++ code for Unreal Engine 5.x projects
- Writing Actors, Components, or UObject-derived classes
- Optimizing performance-critical code in Unreal Engine
- Debugging memory leaks or garbage collection issues
- Implementing Blueprint-exposed functionality
- Following Epic Games' coding standards and conventions
- Working with Unreal's reflection system (UCLASS, USTRUCT, UFUNCTION)
- Managing asset loading and soft references
- **Building custom editor tools, panels, or extensions in C++**
- **Implementing IDetailCustomization / IPropertyTypeCustomization**
- **Creating custom asset types with dedicated editor UI**
- **Extending editor toolbar, menus, or content browser**
- **Writing Commandlets for batch processing / CI automation**
- **Developing Slate-based editor widgets (SNew, SWidget)**
- **Creating UEditorSubsystem or editor modes (FEdMode)**

Do not use this skill when:
- Working with Blueprint-only projects (no C++ code)
- Developing for Unreal Engine versions prior to 5.x
- Working on non-Unreal game engines
- The task is unrelated to Unreal Engine development
- **Python 에디터 스크립팅** → `ue5-python-editor-scripting` 스킬 사용

## Core Principles

1.  **UObject & Garbage Collection**:
    *   Always use `UPROPERTY()` for `UObject*` member variables to ensure they are tracked by the Garbage Collector (GC).
    *   Use `TStrongObjectPtr<>` if you need to keep a root reference outside of a UObject graph, but prefer `addToRoot()` generally.
    *   Understand the `IsValid()` check vs `nullptr`. `IsValid()` handles pending kill state safely.

2.  **Unreal Reflection System**:
    *   Use `UCLASS()`, `USTRUCT()`, `UENUM()`, `UFUNCTION()` to expose types to the reflection system and Blueprints.
    *   Minimize `BlueprintReadWrite` when possible; prefer `BlueprintReadOnly` for state that shouldn't be trampled by logic in UI/Level BPs.

3.  **Performance First**:
    *   **Tick**: Disable Ticking (`bCanEverTick = false`) by default. Only enable it if absolutely necessary. Prefer timers (`GetWorldTimerManager()`) or event-driven logic.
    *   **Casting**: Avoid `Cast<T>()` in hot loops. Cache references in `BeginPlay`.
    *   **Structs vs Classes**: Use `F` structs for data-heavy, non-UObject types to reduce overhead.

## Naming Conventions (Strict)

Follow Epic Games' coding standard:

*   **Templates**: Prefix with `T` (e.g., `TArray`, `TMap`).
*   **UObject**: Prefix with `U` (e.g., `UCharacterMovementComponent`).
*   **AActor**: Prefix with `A` (e.g., `AMyGameMode`).
*   **SWidget**: Prefix with `S` (Slate widgets).
*   **Structs**: Prefix with `F` (e.g., `FVector`).
*   **Enums**: Prefix with `E` (e.g., `EWeaponState`).
*   **Interfaces**: Prefix with `I` (e.g., `IInteractable`).
*   **Booleans**: Prefix with `b` (e.g., `bIsDead`).

## Common Patterns

### 1. Robust Component Lookup
Avoid `GetComponentByClass` in `Tick`. Do it in `PostInitializeComponents` or `BeginPlay`.

```cpp
void AMyCharacter::PostInitializeComponents() {
    Super::PostInitializeComponents();
    HealthComp = FindComponentByClass<UHealthComponent>();
    check(HealthComp); // Fail hard in dev if missing
}
```

### 2. Interface Implementation
Use interfaces to decouple systems (e.g., Interaction system).

```cpp
// Interface call check
if (TargetActor->Implements<UInteractable>()) {
    IInteractable::Execute_OnInteract(TargetActor, this);
}
```

### 3. Async Loading (Soft References)
Avoid hard references (`UPROPERTY(EditDefaultsOnly) TSubclassOf<AActor>`) for massive assets which force load orders. Use `TSoftClassPtr` or `TSoftObjectPtr`.

```cpp
UPROPERTY(EditAnywhere, BlueprintReadWrite)
TSoftClassPtr<AWeapon> WeaponClassToLoad;

void AMyCharacter::Equip() {
    if (WeaponClassToLoad.IsPending()) {
        WeaponClassToLoad.LoadSynchronous(); // Or use StreamableManager for async
    }
}
```

## Debugging

*   **Logging**: Use `UE_LOG` with custom categories.
    ```cpp
    DEFINE_LOG_CATEGORY_STATIC(LogMyGame, Log, All);
    UE_LOG(LogMyGame, Warning, TEXT("Health is low: %f"), CurrentHealth);
    ```
*   **Screen Messages**:
    ```cpp
    if (GEngine) GEngine->AddOnScreenDebugMessage(-1, 5.f, FColor::Red, TEXT("Died!"));
    ```
*   **Visual Logger**: extremely useful for AI debugging. Implement `IVisualLoggerDebugSnapshotInterface`.

## Editor Tooling (C++ 에디터 자동화)

에디터 확장 및 자동화를 위한 C++ 패턴. 상세 레퍼런스는 아래 파일 참조:

```
Read references/editor-tooling.md
```

### 주요 영역
- **Slate 위젯**: `SNew(SVerticalBox)` 등으로 에디터 패널/창 구성
- **디테일 패널 커스터마이징**: `IDetailCustomization`, `IPropertyTypeCustomization`
- **커스텀 에셋 타입 + 에디터**: `UFactory`, `FAssetTypeActions_Base`
- **에디터 모듈**: `IModuleInterface`, `StartupModule()` 에서 메뉴/툴바 확장
- **Commandlet**: `UCommandlet` 상속으로 배치 처리 / CI 자동화
- **에디터 서브시스템**: `UEditorSubsystem` 으로 에디터 라이프사이클 관리
- **에디터 모드**: `FEdMode` 으로 커스텀 편집 모드 구현
- **Content Browser 확장**: `FContentBrowserModule` 훅으로 우클릭 메뉴 추가

## Checklist before PR

- [ ] Does this Actor need to Tick? Can it be a Timer?
- [ ] Are all `UObject*` members wrapped in `UPROPERTY`?
- [ ] Are hard references (TSubclassOf) causing load chains? Can they be Soft Ptrs?
- [ ] Did you clean up verified delegates in `EndPlay`?
- [ ] (에디터 코드) Editor 모듈에만 의존하는 코드가 Runtime 모듈에 포함되지 않았는가?
- [ ] (에디터 코드) `#if WITH_EDITOR` 가드가 필요한 곳에 누락되지 않았는가?
