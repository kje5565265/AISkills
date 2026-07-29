# RDG (Render Dependency Graph) Guide

## Table of Contents
1. [RDG Overview](#rdg-overview)
2. [Resource Creation](#resource-creation)
3. [Pass Types](#pass-types)
4. [Parameter Binding](#parameter-binding)
5. [Resource Transitions](#resource-transitions)
6. [Common Pitfalls](#common-pitfalls)
7. [Integration with Existing Passes](#integration-with-existing-passes)

---

## RDG Overview

RDG는 UE5의 Frame Graph 시스템이다. 모든 렌더 리소스의 생명주기와 동기화를 자동으로 관리한다.

핵심 원칙:
- 리소스는 `FRDGBuilder`를 통해서만 생성
- 패스 간 의존성은 파라미터 구조체의 리소스 참조로 자동 추론
- 실제 GPU 실행은 `Execute()` 시점에 한 번에 발생 (deferred)
- 리소스 배리어/트랜지션은 RDG가 자동 삽입

```
GraphBuilder.CreateTexture() → Declare Resource
GraphBuilder.AddPass()       → Declare Work + Dependencies
GraphBuilder.Execute()       → Compile Graph → Insert Barriers → Execute GPU
```

---

## Resource Creation

### Texture

```cpp
FRDGTextureDesc Desc = FRDGTextureDesc::Create2D(
    FIntPoint(Width, Height),
    PF_FloatRGBA,
    FClearValueBinding::Transparent,
    TexCreate_RenderTargetable | TexCreate_ShaderResource
);
Desc.NumMips = FMath::FloorLog2(FMath::Max(Width, Height)) + 1;

FRDGTextureRef MyTexture = GraphBuilder.CreateTexture(Desc, TEXT("MyTexture"));
```

### Buffer

```cpp
FRDGBufferDesc BufferDesc = FRDGBufferDesc::CreateStructuredDesc(
    sizeof(FMyStruct),  // Stride
    NumElements         // Count
);

FRDGBufferRef MyBuffer = GraphBuilder.CreateBuffer(BufferDesc, TEXT("MyBuffer"));

// SRV / UAV 생성
FRDGBufferSRVRef MySRV = GraphBuilder.CreateSRV(MyBuffer);
FRDGBufferUAVRef MyUAV = GraphBuilder.CreateUAV(MyBuffer);
```

### External Resource 등록

이미 존재하는 RHI 리소스를 RDG에 등록:

```cpp
// Pooled Render Target → RDG
FRDGTextureRef RDGTexture = GraphBuilder.RegisterExternalTexture(
    PooledRenderTarget, TEXT("ExternalTexture")
);

// RDG → Pooled (패스 종료 후 추출)
TRefCountPtr<IPooledRenderTarget> ExtractedTarget;
GraphBuilder.QueueTextureExtraction(RDGTexture, &ExtractedTarget);
```

---

## Pass Types

### Raster Pass (Draw)

```cpp
auto* Parameters = GraphBuilder.AllocParameters<FMyRasterPassParameters>();
Parameters->RenderTargets[0] = FRenderTargetBinding(
    OutputTexture, ERenderTargetLoadAction::EClear
);
Parameters->RenderTargets.DepthStencil = FDepthStencilBinding(
    DepthTexture,
    ERenderTargetLoadAction::EClear,
    ERenderTargetLoadAction::ENoAction,
    FExclusiveDepthStencil::DepthWrite_StencilNop
);

GraphBuilder.AddPass(
    RDG_EVENT_NAME("MyRasterPass"),
    Parameters,
    ERDGPassFlags::Raster,
    [Parameters, ViewportSize, ShaderRef](FRHICommandList& RHICmdList)
    {
        RHICmdList.SetViewport(0, 0, 0.0f,
            ViewportSize.X, ViewportSize.Y, 1.0f);
        
        FGraphicsPipelineStateInitializer PSOInit;
        RHICmdList.ApplyCachedRenderTargets(PSOInit);
        PSOInit.BlendState = TStaticBlendState<>::GetRHI();
        PSOInit.RasterizerState = TStaticRasterizerState<>::GetRHI();
        PSOInit.DepthStencilState = TStaticDepthStencilState<false, CF_Always>::GetRHI();
        PSOInit.BoundShaderState.VertexDeclarationRHI = GFilterVertexDeclaration.VertexDeclarationRHI;
        PSOInit.BoundShaderState.VertexShaderRHI = VertexShader.GetVertexShader();
        PSOInit.BoundShaderState.PixelShaderRHI = PixelShader.GetPixelShader();
        PSOInit.PrimitiveType = PT_TriangleList;
        
        SetGraphicsPipelineState(RHICmdList, PSOInit, 0);
        SetShaderParameters(RHICmdList, PixelShader, PixelShader.GetPixelShader(), *Parameters);
        
        DrawRectangle(RHICmdList,
            0, 0, ViewportSize.X, ViewportSize.Y,
            0, 0, 1, 1,
            ViewportSize, FIntPoint(1, 1),
            VertexShader, EDRF_Default);
    }
);
```

### Compute Pass

```cpp
auto* Parameters = GraphBuilder.AllocParameters<FMyComputeShader::FParameters>();
Parameters->NumElements = NumElements;
Parameters->InputBuffer = InputSRV;
Parameters->OutputBuffer = OutputUAV;

FComputeShaderUtils::AddPass(
    GraphBuilder,
    RDG_EVENT_NAME("MyComputePass"),
    ComputeShader,
    Parameters,
    FIntVector(
        FMath::DivideAndRoundUp(NumElements, 64u),
        1, 1
    )
);
```

### Copy Pass

```cpp
AddCopyTexturePass(GraphBuilder, SourceTexture, DestTexture);

// 또는 Resolve
AddResolvePass(GraphBuilder, SourceTexture, DestTexture);
```

### Clear Pass

```cpp
AddClearRenderTargetPass(GraphBuilder, OutputTexture, FLinearColor::Black);
AddClearUAVFloatPass(GraphBuilder, OutputUAV, 0.0f);
```

---

## Parameter Binding

### Shader Parameter Struct ↔ HLSL 매핑

C++ 측:
```cpp
BEGIN_SHADER_PARAMETER_STRUCT(FParameters, )
    SHADER_PARAMETER(FVector4f, MyColor)              // float4
    SHADER_PARAMETER(float, MyScalar)                  // float
    SHADER_PARAMETER(FMatrix44f, MyMatrix)             // float4x4
    SHADER_PARAMETER(FIntPoint, MySize)                // int2
    
    SHADER_PARAMETER_TEXTURE(Texture2D, MyTexture)     // Texture2D (Bound)
    SHADER_PARAMETER_SAMPLER(SamplerState, MySampler)  // SamplerState
    
    SHADER_PARAMETER_RDG_TEXTURE(Texture2D, InputTex)  // RDG Texture
    SHADER_PARAMETER_RDG_TEXTURE_UAV(RWTexture2D<float4>, OutputTex) // RDG UAV
    SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<FMyData>, DataSRV)
    SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<FMyData>, DataUAV)
    
    RENDER_TARGET_BINDING_SLOTS() // Raster 패스에서 렌더 타겟 슬롯 선언
END_SHADER_PARAMETER_STRUCT()
```

HLSL 측:
```hlsl
float4 MyColor;
float MyScalar;
float4x4 MyMatrix;
int2 MySize;

Texture2D MyTexture;
SamplerState MySampler;

Texture2D InputTex;
RWTexture2D<float4> OutputTex;
StructuredBuffer<FMyData> DataSRV;
RWStructuredBuffer<FMyData> DataUAV;
```

C++과 HLSL의 변수명이 정확히 일치해야 한다. 불일치 시 셰이더 컴파일은 성공하지만 바인딩 실패로 GPU 크래시 발생.

---

## Common Pitfalls

### 1. 리소스 라이프타임 초과 접근
```cpp
// WRONG: 람다에서 RDG 리소스를 직접 캡처하면 Execute 시점에 무효
FRDGTextureRef Tex = GraphBuilder.CreateTexture(...);
GraphBuilder.AddPass(..., [Tex](...) {
    // Tex는 여기서 FRHITexture*로 자동 변환되어야 함
    // RDG 리소스 자체를 직접 사용하면 안 됨
});

// RIGHT: Parameters 구조체를 통해 전달
auto* Params = GraphBuilder.AllocParameters<FMyParams>();
Params->MyTex = Tex;
GraphBuilder.AddPass(..., Params, ..., [Params](...) {
    // Params->MyTex.GetRHI() 로 접근
});
```

### 2. UAV Read-After-Write 순서 미보장
RDG가 의존성을 자동 추론하므로 명시적 배리어 삽입 불필요. 단, 같은 리소스를 같은 패스에서 Read+Write하면 정의되지 않은 동작.

### 3. 텍스처 포맷 불일치
Render Target과 셰이더의 출력 포맷이 불일치하면 유효성 검증 레이어에서 경고. `PF_FloatRGBA`(RGBA16F)와 `float4` SV_Target이 일반적으로 안전.

### 4. Compute Dispatch 크기 0
`NumElements`가 0일 때 `DivideAndRoundUp`은 0을 반환 → Dispatch(0,1,1) → GPU NOP이지만 일부 드라이버에서 경고. 사전 체크 필요.
