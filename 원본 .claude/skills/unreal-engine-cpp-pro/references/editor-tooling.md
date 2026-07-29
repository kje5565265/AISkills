# UE5 C++ Editor Tooling 레퍼런스

> `unreal-engine-cpp-pro` 스킬의 에디터 자동화 도메인 상세 가이드.
> C++로 UE5 에디터를 확장하는 주요 패턴과 API를 다룬다.

---

## 1. 에디터 모듈 vs 런타임 모듈

### 핵심 원칙
에디터 전용 코드는 반드시 **Editor 모듈**에 격리해야 한다. Runtime 모듈에 에디터 코드가 섞이면 패키징 시 링크 에러 또는 불필요한 바이너리 팽창이 발생한다.

### 모듈 분리 패턴

```
Source/
├── MyGame/               # Runtime 모듈
│   ├── MyGame.Build.cs
│   └── ...
└── MyGameEditor/         # Editor 모듈
    ├── MyGameEditor.Build.cs
    └── ...
```

**MyGameEditor.Build.cs 핵심:**
```csharp
public class MyGameEditor : ModuleRules
{
    public MyGameEditor(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        // Editor 전용 의존성
        PrivateDependencyModuleNames.AddRange(new string[]
        {
            "MyGame",              // Runtime 모듈 참조
            "UnrealEd",
            "Slate",
            "SlateCore",
            "EditorStyle",
            "PropertyEditor",
            "DetailCustomizations",
            "AssetTools",
            "ContentBrowser",
            "EditorSubsystem",
            "ToolMenus",
        });
    }
}
```

### `#if WITH_EDITOR` 가드
Runtime 모듈에서 에디터 기능을 조건부로 사용해야 할 때:

```cpp
#if WITH_EDITOR
#include "Editor/UnrealEd/Public/Editor.h"
void AMyActor::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
    Super::PostEditChangeProperty(PropertyChangedEvent);
    // 에디터에서 프로퍼티 변경 시 로직
}
#endif
```

---

## 2. Detail Panel 커스터마이징

### IDetailCustomization — 클래스 전체 디테일 패널

특정 UObject/AActor 클래스의 디테일 패널 레이아웃을 완전히 재구성할 때 사용.

```cpp
#pragma once
#include "IDetailCustomization.h"

class FMyActorDetails : public IDetailCustomization
{
public:
    static TSharedRef<IDetailCustomization> MakeInstance();
    virtual void CustomizeDetails(IDetailLayoutBuilder& DetailBuilder) override;
};
```

```cpp
#include "MyActorDetails.h"
#include "DetailLayoutBuilder.h"
#include "DetailCategoryBuilder.h"
#include "DetailWidgetRow.h"

TSharedRef<IDetailCustomization> FMyActorDetails::MakeInstance()
{
    return MakeShareable(new FMyActorDetails);
}

void FMyActorDetails::CustomizeDetails(IDetailLayoutBuilder& DetailBuilder)
{
    // 카테고리 가져오기/생성
    IDetailCategoryBuilder& CombatCategory = DetailBuilder.EditCategory(
        "Combat", FText::GetEmpty(), ECategoryPriority::Important);

    // 기존 프로퍼티 배치 제어
    TSharedRef<IPropertyHandle> DamageHandle = DetailBuilder.GetProperty(
        GET_MEMBER_NAME_CHECKED(AMyActor, BaseDamage));

    CombatCategory.AddProperty(DamageHandle);

    // 커스텀 위젯 행 추가
    CombatCategory.AddCustomRow(FText::FromString("Custom"))
        .NameContent()
        [
            SNew(STextBlock).Text(FText::FromString("커스텀 라벨"))
        ]
        .ValueContent()
        [
            SNew(SButton)
            .Text(FText::FromString("실행"))
            .OnClicked_Lambda([]()
            {
                // 버튼 클릭 로직
                return FReply::Handled();
            })
        ];

    // 특정 프로퍼티 숨기기
    DetailBuilder.HideProperty(
        GET_MEMBER_NAME_CHECKED(AMyActor, InternalDebugValue));
}
```

**등록 (Editor 모듈의 StartupModule):**
```cpp
void FMyGameEditorModule::StartupModule()
{
    FPropertyEditorModule& PropertyModule =
        FModuleManager::LoadModuleChecked<FPropertyEditorModule>("PropertyEditor");

    PropertyModule.RegisterCustomClassLayout(
        AMyActor::StaticClass()->GetFName(),
        FOnGetDetailCustomizationInstance::CreateStatic(&FMyActorDetails::MakeInstance));
}

void FMyGameEditorModule::ShutdownModule()
{
    if (FModuleManager::Get().IsModuleLoaded("PropertyEditor"))
    {
        FPropertyEditorModule& PropertyModule =
            FModuleManager::GetModuleChecked<FPropertyEditorModule>("PropertyEditor");
        PropertyModule.UnregisterCustomClassLayout(AMyActor::StaticClass()->GetFName());
    }
}
```

### IPropertyTypeCustomization — 특정 구조체 프로퍼티

`USTRUCT`의 표시 방식을 커스터마이징할 때 사용.

```cpp
class FMyStructCustomization : public IPropertyTypeCustomization
{
public:
    static TSharedRef<IPropertyTypeCustomization> MakeInstance();

    virtual void CustomizeHeader(
        TSharedRef<IPropertyHandle> PropertyHandle,
        FDetailWidgetRow& HeaderRow,
        IPropertyTypeCustomizationUtils& Utils) override;

    virtual void CustomizeChildren(
        TSharedRef<IPropertyHandle> PropertyHandle,
        IDetailChildrenBuilder& ChildBuilder,
        IPropertyTypeCustomizationUtils& Utils) override;
};
```

**등록:**
```cpp
PropertyModule.RegisterCustomPropertyTypeLayout(
    FMyStruct::StaticStruct()->GetFName(),
    FOnGetPropertyTypeCustomizationInstance::CreateStatic(
        &FMyStructCustomization::MakeInstance));
```

---

## 3. 커스텀 에셋 타입

### UFactory — 에셋 생성

```cpp
UCLASS()
class UMyDataAssetFactory : public UFactory
{
    GENERATED_BODY()

public:
    UMyDataAssetFactory();

    virtual UObject* FactoryCreateNew(
        UClass* InClass,
        UObject* InParent,
        FName InName,
        EObjectFlags Flags,
        UObject* Context,
        FFeedbackContext* Warn) override;

    virtual bool ShouldShowInNewMenu() const override { return true; }
};

// 구현
UMyDataAssetFactory::UMyDataAssetFactory()
{
    SupportedClass = UMyDataAsset::StaticClass();
    bCreateNew = true;
    bEditAfterNew = true;
}

UObject* UMyDataAssetFactory::FactoryCreateNew(
    UClass* InClass, UObject* InParent, FName InName,
    EObjectFlags Flags, UObject* Context, FFeedbackContext* Warn)
{
    return NewObject<UMyDataAsset>(InParent, InClass, InName, Flags);
}
```

### FAssetTypeActions_Base — Content Browser 통합

```cpp
class FAssetTypeActions_MyData : public FAssetTypeActions_Base
{
public:
    virtual FText GetName() const override
    {
        return FText::FromString("My Data Asset");
    }
    virtual FColor GetTypeColor() const override { return FColor::Cyan; }
    virtual UClass* GetSupportedClass() const override
    {
        return UMyDataAsset::StaticClass();
    }
    virtual uint32 GetCategories() override
    {
        return EAssetTypeCategories::Gameplay;
    }

    // 더블클릭 시 커스텀 에디터 열기
    virtual void OpenAssetEditor(
        const TArray<UObject*>& InObjects,
        TSharedPtr<IToolkitHost> EditWithinLevelEditor) override;
};
```

**등록:**
```cpp
void FMyGameEditorModule::StartupModule()
{
    IAssetTools& AssetTools = FModuleManager::LoadModuleChecked<FAssetToolsModule>(
        "AssetTools").Get();
    AssetTools.RegisterAssetTypeActions(
        MakeShareable(new FAssetTypeActions_MyData));
}
```

---

## 4. 에디터 툴바 / 메뉴 확장 (ToolMenus)

UE5에서는 `UToolMenus` 시스템을 사용하여 메뉴와 툴바를 확장한다.

```cpp
void FMyGameEditorModule::StartupModule()
{
    UToolMenus::RegisterStartupCallback(
        FSimpleMulticastDelegate::FDelegate::CreateRaw(
            this, &FMyGameEditorModule::RegisterMenus));
}

void FMyGameEditorModule::RegisterMenus()
{
    // 메인 메뉴에 항목 추가
    UToolMenu* Menu = UToolMenus::Get()->ExtendMenu("LevelEditor.MainMenu.Window");
    FToolMenuSection& Section = Menu->FindOrAddSection("MyTools");

    Section.AddMenuEntry(
        "MyToolEntry",
        FText::FromString("My Custom Tool"),
        FText::FromString("커스텀 툴 설명"),
        FSlateIcon(),
        FUIAction(FExecuteAction::CreateLambda([]()
        {
            // 메뉴 클릭 시 실행할 로직
            UE_LOG(LogTemp, Log, TEXT("커스텀 툴 실행"));
        }))
    );

    // 툴바에 버튼 추가
    UToolMenu* ToolbarMenu = UToolMenus::Get()->ExtendMenu(
        "LevelEditor.LevelEditorToolBar.PlayToolBar");
    FToolMenuSection& ToolbarSection = ToolbarMenu->FindOrAddSection("MyToolbar");

    ToolbarSection.AddEntry(FToolMenuEntry::InitToolBarButton(
        "MyToolbarButton",
        FUIAction(FExecuteAction::CreateLambda([]()
        {
            // 툴바 버튼 클릭
        })),
        FText::FromString("My Button"),
        FText::FromString("툴팁 설명"),
        FSlateIcon(FAppStyle::GetAppStyleSetName(), "Icons.Plus")
    ));
}
```

---

## 5. Commandlet — 배치 처리 / CI 자동화

에디터 UI 없이 커맨드라인에서 실행하는 배치 작업.

```cpp
UCLASS()
class UMyBatchCommandlet : public UCommandlet
{
    GENERATED_BODY()

public:
    virtual int32 Main(const FString& Params) override;
};

int32 UMyBatchCommandlet::Main(const FString& Params)
{
    UE_LOG(LogTemp, Log, TEXT("배치 작업 시작: %s"), *Params);

    // 에셋 레지스트리로 에셋 순회
    FAssetRegistryModule& AssetRegistryModule =
        FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry");
    IAssetRegistry& AssetRegistry = AssetRegistryModule.Get();

    TArray<FAssetData> AssetDataList;
    AssetRegistry.GetAssetsByClass(
        UMyDataAsset::StaticClass()->GetClassPathName(), AssetDataList);

    for (const FAssetData& AssetData : AssetDataList)
    {
        UMyDataAsset* Asset = Cast<UMyDataAsset>(AssetData.GetAsset());
        if (Asset)
        {
            // 에셋별 처리 로직
        }
    }

    UE_LOG(LogTemp, Log, TEXT("배치 작업 완료. 처리된 에셋: %d"), AssetDataList.Num());
    return 0;
}
```

**실행:**
```bash
UnrealEditor-Cmd.exe MyProject.uproject -run=MyBatch -Params="옵션"
```

---

## 6. UEditorSubsystem — 에디터 라이프사이클 관리

에디터가 살아있는 동안 유지되는 싱글턴 서브시스템.

```cpp
UCLASS()
class UMyEditorSubsystem : public UEditorSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

    UFUNCTION(BlueprintCallable, Category = "MyEditor")
    void DoEditorWork();

private:
    FDelegateHandle OnMapOpenedHandle;
};

void UMyEditorSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);

    // 에디터 이벤트 구독
    OnMapOpenedHandle = FEditorDelegates::OnMapOpened.AddUObject(
        this, &UMyEditorSubsystem::OnMapOpened);
}

void UMyEditorSubsystem::Deinitialize()
{
    FEditorDelegates::OnMapOpened.Remove(OnMapOpenedHandle);
    Super::Deinitialize();
}
```

---

## 7. Slate 기초 패턴

### 윈도우 생성

```cpp
TSharedRef<SWindow> MyWindow = SNew(SWindow)
    .Title(FText::FromString("커스텀 툴"))
    .ClientSize(FVector2D(800, 600))
    [
        SNew(SVerticalBox)
        + SVerticalBox::Slot()
        .AutoHeight()
        .Padding(8.f)
        [
            SNew(STextBlock)
            .Text(FText::FromString("헤더 텍스트"))
            .Font(FCoreStyle::GetDefaultFontStyle("Bold", 16))
        ]
        + SVerticalBox::Slot()
        .FillHeight(1.f)
        .Padding(8.f)
        [
            SNew(SScrollBox)
            + SScrollBox::Slot()
            [
                SNew(STextBlock)
                .Text(FText::FromString("스크롤 가능한 내용"))
                .AutoWrapText(true)
            ]
        ]
        + SVerticalBox::Slot()
        .AutoHeight()
        .HAlign(HAlign_Right)
        .Padding(8.f)
        [
            SNew(SButton)
            .Text(FText::FromString("확인"))
            .OnClicked_Lambda([]()
            {
                return FReply::Handled();
            })
        ]
    ];

FSlateApplication::Get().AddWindow(MyWindow);
```

### 자주 쓰는 Slate 위젯

| 위젯 | 용도 |
|------|------|
| `SVerticalBox` / `SHorizontalBox` | 수직/수평 레이아웃 |
| `STextBlock` | 텍스트 표시 |
| `SEditableTextBox` | 텍스트 입력 |
| `SButton` | 버튼 |
| `SCheckBox` | 체크박스 |
| `SComboBox` | 드롭다운 |
| `SListView` / `STreeView` | 리스트/트리 |
| `SScrollBox` | 스크롤 컨테이너 |
| `SSplitter` | 분할 패널 |
| `SNumericEntryBox<float>` | 숫자 입력 |
| `SColorPicker` | 색상 선택 |
| `SObjectPropertyEntryBox` | 에셋 참조 선택 |

---

## 8. Content Browser 확장

### 우클릭 컨텍스트 메뉴 추가

```cpp
void FMyGameEditorModule::StartupModule()
{
    // Content Browser 에셋 컨텍스트 메뉴 확장
    if (UToolMenu* Menu = UToolMenus::Get()->ExtendMenu(
        "ContentBrowser.AssetContextMenu"))
    {
        FToolMenuSection& Section = Menu->FindOrAddSection("MyActions");
        Section.AddDynamicEntry("MyDynamicEntry",
            FNewToolMenuSectionDelegate::CreateLambda(
                [](FToolMenuSection& InSection)
            {
                InSection.AddMenuEntry(
                    "MyAction",
                    FText::FromString("커스텀 액션"),
                    FText::FromString("선택된 에셋에 커스텀 작업 수행"),
                    FSlateIcon(),
                    FUIAction(FExecuteAction::CreateLambda([]()
                    {
                        // 선택된 에셋 가져오기
                        FContentBrowserModule& CBModule =
                            FModuleManager::LoadModuleChecked<FContentBrowserModule>(
                                "ContentBrowser");
                        TArray<FAssetData> SelectedAssets;
                        CBModule.Get().GetSelectedAssets(SelectedAssets);

                        for (const FAssetData& Asset : SelectedAssets)
                        {
                            // 에셋별 처리
                        }
                    }))
                );
            }));
    }
}
```

---

## 9. Editor Mode (FEdMode)

레벨 에디터에서 커스텀 편집 모드를 추가할 때 사용.

```cpp
class FMyEdMode : public FEdMode
{
public:
    const static FEditorModeID EM_MyEdMode;

    virtual void Enter() override;
    virtual void Exit() override;

    virtual bool HandleClick(
        FEditorViewportClient* ViewportClient,
        HHitProxy* HitProxy,
        const FViewportClick& Click) override;

    virtual void Render(
        const FSceneView* View,
        FViewport* Viewport,
        FPrimitiveDrawInterface* PDI) override;

    // 전용 툴킷 (Slate UI 패널)
    virtual TSharedPtr<SWidget> MakeOverlayWidget() override;
};

const FEditorModeID FMyEdMode::EM_MyEdMode = TEXT("EM_MyEdMode");
```

**등록:**
```cpp
FEditorModeRegistry::Get().RegisterMode<FMyEdMode>(
    FMyEdMode::EM_MyEdMode,
    FText::FromString("My Edit Mode"),
    FSlateIcon(),
    true   // bVisible
);
```

---

## 10. 에디터 코드 작성 시 주의사항

### DO
- Editor 모듈과 Runtime 모듈을 엄격히 분리
- `#if WITH_EDITOR` 가드를 Runtime 모듈의 에디터 훅에 사용
- `ShutdownModule()`에서 등록한 것을 반드시 해제
- Slate 위젯은 `TSharedPtr`/`TSharedRef`로 관리 (GC 대상 아님)
- Undo/Redo 지원: `GEditor->BeginTransaction()` / `EndTransaction()`

### DON'T
- Runtime 모듈의 `.Build.cs`에 `"UnrealEd"` 등 에디터 모듈 의존성 추가 X
- `WITH_EDITOR` 가드 없이 `GEditor`, `FEditorDelegates` 등 접근 X
- Commandlet 내에서 UI 표시 시도 X (headless 모드)
- Editor 서브시스템에 게임플레이 로직 배치 X
