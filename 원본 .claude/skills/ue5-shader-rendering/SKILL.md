---
name: ue5-shader-rendering
description: "UE 5.7 셰이더·머티리얼·렌더링 파이프라인 C++ 전문 스킬. HLSL/USF/USH 커스텀 셰이더, Lumen·Nanite·Virtual Shadow Map·TSR, 커스텀 패스·포스트프로세스, Compute Shader, RDG(Render Dependency Graph), FRHICommandList, GlobalShader·MaterialShader·MeshMaterialShader, VertexFactory·SceneProxy 커스터마이징."
---

# UE5 Shader & Rendering Pipeline

Unreal Engine 5.7.1 셰이더 및 렌더링 파이프라인 엔지니어링 스킬.

## When to Use

- 커스텀 HLSL 셰이더 작성 (Global Shader, Material Shader)
- 렌더링 파이프라인 확장 (커스텀 렌더 패스, SceneViewExtension)
- Compute Shader 구현
- 머티리얼 시스템 확장 (커스텀 Material Expression)
- 포스트프로세스 이펙트 개발
- Nanite, Lumen, VSM, TSR 연동 코드 작성
- RDG(Render Dependency Graph) 기반 렌더 패스 구성
- Scene Proxy / Vertex Factory 커스터마이징

## When NOT to Use

- 머티리얼 에디터에서 노드만 연결하는 작업 (Blueprint 범위)
- Python 에디터 스크립팅 → `ue5-python-editor-scripting` 사용
- 일반 게임플레이 C++ 코드 → `unreal-engine-cpp-pro` 사용

## Core Architecture

### UE5 셰이더 계층 구조

```
FGlobalShader          → 전역 셰이더 (풀스크린 패스, Compute)
FMeshMaterialShader    → 메시+머티리얼 결합 셰이더
FMaterialShader        → 머티리얼 전용 셰이더
```

셰이더 파일 확장자:
- `.usf` — Unreal Shader File (셰이더 구현)
- `.ush` — Unreal Shader Header (공유 헤더)

### RDG (Render Dependency Graph)

UE5의 모든 렌더 패스는 RDG 기반으로 구성한다. 직접 RHI 호출은 레거시.

```cpp
// RDG 패스 등록 기본 구조
FRDGBuilder& GraphBuilder = ...;

FRDGTextureRef OutputTexture = GraphBuilder.CreateTexture(
    FRDGTextureDesc::Create2D(Extent, PF_R8G8B8A8, FClearValueBinding::Black,
        TexCreate_RenderTargetable | TexCreate_ShaderResource),
    TEXT("MyPassOutput")
);

auto* PassParameters = GraphBuilder.AllocParameters<FMyPassParameters>();
PassParameters->OutputTexture = OutputTexture;

GraphBuilder.AddPass(
    RDG_EVENT_NAME("MyCustomPass"),
    PassParameters,
    ERDGPassFlags::Raster,  // 또는 ERDGPassFlags::Compute
    [PassParameters, ShaderRef](FRHICommandList& RHICmdList)
    {
        // 렌더 코드
    }
);
```

## Shader Patterns

상세 코드는 `references/shader-patterns.md` 참조. 아래는 핵심 패턴 요약.

### 1. Global Shader (풀스크린 / Compute)

```cpp
// ─── MyGlobalShader.h ───
#pragma once
#include "GlobalShader.h"
#include "ShaderParameterStruct.h"

class FMyGlobalShaderVS : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FMyGlobalShaderVS);
    SHADER_USE_PARAMETER_STRUCT(FMyGlobalShaderVS, FGlobalShader);

    BEGIN_SHADER_PARAMETER_STRUCT(FParameters, )
        SHADER_PARAMETER(FVector4f, MyColor)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, InputTexture)
        RENDER_TARGET_BINDING_SLOTS()
    END_SHADER_PARAMETER_STRUCT()
};

class FMyGlobalShaderPS : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FMyGlobalShaderPS);
    SHADER_USE_PARAMETER_STRUCT(FMyGlobalShaderPS, FGlobalShader);
    using FParameters = FMyGlobalShaderVS::FParameters;
};

// ─── MyGlobalShader.cpp ───
#include "MyGlobalShader.h"

IMPLEMENT_GLOBAL_SHADER(FMyGlobalShaderVS,
    "/Project/MyGlobalShader.usf", "MainVS", SF_Vertex);
IMPLEMENT_GLOBAL_SHADER(FMyGlobalShaderPS,
    "/Project/MyGlobalShader.usf", "MainPS", SF_Pixel);
```

```hlsl
// ─── MyGlobalShader.usf ───
#include "/Engine/Private/Common.ush"

float4 MyColor;
Texture2D InputTexture;
SamplerState InputTextureSampler;

void MainVS(
    in float4 InPosition : ATTRIBUTE0,
    in float2 InUV : ATTRIBUTE1,
    out float2 OutUV : TEXCOORD0,
    out float4 OutPosition : SV_POSITION)
{
    OutPosition = InPosition;
    OutUV = InUV;
}

void MainPS(
    in float2 UV : TEXCOORD0,
    out float4 OutColor : SV_Target0)
{
    float4 TexColor = InputTexture.Sample(InputTextureSampler, UV);
    OutColor = TexColor * MyColor;
}
```

### 2. Compute Shader

```cpp
class FMyComputeShader : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FMyComputeShader);
    SHADER_USE_PARAMETER_STRUCT(FMyComputeShader, FGlobalShader);

    BEGIN_SHADER_PARAMETER_STRUCT(FParameters, )
        SHADER_PARAMETER(uint32, NumElements)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, OutputBuffer)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float4>, InputBuffer)
    END_SHADER_PARAMETER_STRUCT()

    static bool ShouldCompilePermutation(
        const FGlobalShaderPermutationParameters& Parameters)
    {
        return RHISupportsComputeShaders(Parameters.Platform);
    }

    static void ModifyCompilationEnvironment(
        const FGlobalShaderPermutationParameters& Parameters,
        FShaderCompilerEnvironment& OutEnvironment)
    {
        FGlobalShader::ModifyCompilationEnvironment(Parameters, OutEnvironment);
        OutEnvironment.SetDefine(TEXT("THREAD_GROUP_SIZE"), 64);
    }
};

IMPLEMENT_GLOBAL_SHADER(FMyComputeShader,
    "/Project/MyCompute.usf", "MainCS", SF_Compute);
```

```hlsl
// ─── MyCompute.usf ───
#include "/Engine/Private/Common.ush"

uint NumElements;
StructuredBuffer<float4> InputBuffer;
RWStructuredBuffer<float4> OutputBuffer;

[numthreads(THREAD_GROUP_SIZE, 1, 1)]
void MainCS(uint3 DispatchThreadId : SV_DispatchThreadID)
{
    uint Index = DispatchThreadId.x;
    if (Index >= NumElements) return;

    float4 Value = InputBuffer[Index];
    OutputBuffer[Index] = Value * 2.0f;
}
```

### 3. Custom PostProcess (SceneViewExtension)

```cpp
class FMyPostProcessExtension : public FSceneViewExtensionBase
{
public:
    FMyPostProcessExtension(const FAutoRegister& AutoRegister);

    virtual void SetupViewFamily(FSceneViewFamily& InViewFamily) override {}
    virtual void SetupView(FSceneViewFamily& InViewFamily, FSceneView& InView) override {}
    virtual void BeginRenderViewFamily(FSceneViewFamily& InViewFamily) override {}

    virtual void PrePostProcessPass_RenderThread(
        FRDGBuilder& GraphBuilder,
        const FSceneView& View,
        const FPostProcessingInputs& Inputs) override;

    virtual bool IsActiveThisFrame_Internal(
        const FSceneViewExtensionContext& Context) const override
    {
        return bEnabled;
    }

    bool bEnabled = true;
};
```

### 4. 셰이더 디렉토리 매핑

`/Project/` 가상 경로를 실제 모듈 셰이더 디렉토리에 매핑:

```cpp
// Module StartupModule()
FString ShaderDirectory = FPaths::Combine(
    FPaths::ProjectDir(), TEXT("Shaders"));
AddShaderSourceDirectoryMapping(TEXT("/Project"), ShaderDirectory);
```

또는 플러그인 모듈:

```cpp
// .Build.cs
PublicDependencyModuleNames.AddRange(new string[] {
    "RenderCore", "Renderer", "RHI", "Projects"
});
```

## Performance Rules

1. **Shader Permutation 최소화** — `ShouldCompilePermutation`에서 불필요한 플랫폼/퀄리티 조합 제거
2. **Constant Buffer 패킹** — 16바이트 정렬. `float4` 단위로 묶어서 낭비 방지
3. **Texture Fetch 최소화** — Compute에서는 `groupshared` 활용
4. **분기(Branch) 최소화** — Dynamic Branch 대신 Permutation 또는 `BRANCH` 매크로
5. **UAV Barrier** — RDG가 자동 처리하지만, 수동 RHI 시 `RHICmdList.Transition()` 필수
6. **Wave Intrinsics** — SM6.0+ 대상이면 `WaveActiveSum`, `WaveGetLaneIndex` 활용

## Nanite / Lumen / VSM Integration Notes

### Nanite
- Nanite 메시는 기존 Vertex Factory를 사용하지 않음 → 커스텀 버텍스 처리 불가
- Nanite에서 World Position Offset(WPO) 제한적 지원 (UE5.7에서 확장)
- 커스텀 패스에서 Nanite 가시성 데이터 접근: `Nanite::FPackedView`

### Lumen
- Lumen GI는 Surface Cache 기반 → 머티리얼의 `bUsedWithLumen` 필요
- 커스텀 머티리얼 노드가 Lumen Ray에서 평가되는지 확인 필요
- Lumen Scene 접근: `FLumenSceneData`

### Virtual Shadow Maps
- VSM은 Nanite 렌더링 경로 공유 → 별도 셰이더 처리 불필요
- 커스텀 메시가 VSM에 그림자를 드리우려면 올바른 `FPrimitiveSceneProxy` 구현 필요

## File Organization

```
Source/MyModule/
├── Private/
│   ├── Rendering/
│   │   ├── MyGlobalShader.cpp
│   │   ├── MyComputeShader.cpp
│   │   └── MyPostProcessExtension.cpp
│   └── ...
├── Public/
│   ├── Rendering/
│   │   ├── MyGlobalShader.h
│   │   └── MyPostProcessExtension.h
│   └── ...
Shaders/
├── Private/
│   ├── MyGlobalShader.usf
│   └── MyCompute.usf
└── Public/
    └── MyCommon.ush
```

## Reference Files

| 파일 | 내용 | 참조 시점 |
|------|------|----------|
| `references/shader-patterns.md` | Global/Compute/Material 셰이더 상세 구현 패턴 | 셰이더 코드 작성 시 |
| `references/rdg-guide.md` | RDG 패스 구성, 리소스 생명주기, 동기화 상세 | RDG 기반 렌더 패스 구현 시 |

## Checklist

- [ ] 셰이더 파일이 `/Project/` 또는 `/Plugin/` 가상 경로에 매핑되어 있는가?
- [ ] `IMPLEMENT_GLOBAL_SHADER` 매크로가 `.cpp`에 있는가?
- [ ] Shader Parameter Struct가 C++과 HLSL에서 일치하는가?
- [ ] `ShouldCompilePermutation`에서 불필요한 Permutation을 제거했는가?
- [ ] RDG 패스로 구현했는가? (레거시 RHI 직접 호출 아닌지?)
- [ ] Compute Shader의 `numthreads`와 Dispatch 크기가 올바른가?
- [ ] 모듈 `.Build.cs`에 `RenderCore`, `Renderer`, `RHI` 의존성이 있는가?
