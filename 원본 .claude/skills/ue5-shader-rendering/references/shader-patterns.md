# UE5 Shader Patterns Reference

## Table of Contents
1. [Custom Material Expression Node](#custom-material-expression-node)
2. [SceneCapture + Custom Shader Pipeline](#scenecapture--custom-shader-pipeline)
3. [Indirect Draw / GPU-Driven Rendering](#indirect-draw--gpu-driven-rendering)
4. [Custom Stencil Outline Postprocess](#custom-stencil-outline-postprocess)
5. [Shader Permutation Management](#shader-permutation-management)
6. [Structured Buffer Readback (GPU→CPU)](#structured-buffer-readback)

---

## Custom Material Expression Node

머티리얼 에디터에서 사용 가능한 커스텀 노드를 C++로 구현.

### Header

```cpp
// UMaterialExpressionMyCustomNode.h
#pragma once
#include "Materials/MaterialExpression.h"
#include "UMaterialExpressionMyCustomNode.generated.h"

UCLASS(collapsecategories, hidecategories=Object,
    meta=(DisplayName="My Custom Node"))
class UMaterialExpressionMyCustomNode : public UMaterialExpression
{
    GENERATED_UCLASS_BODY()

    UPROPERTY()
    FExpressionInput InputA;

    UPROPERTY()
    FExpressionInput InputB;

    UPROPERTY(EditAnywhere, Category="Settings",
        meta=(ClampMin="0", ClampMax="1"))
    float BlendFactor = 0.5f;

    //~ UMaterialExpression interface
    virtual int32 Compile(
        class FMaterialCompiler* Compiler,
        int32 OutputIndex) override;
    virtual void GetCaption(TArray<FString>& OutCaptions) const override;
#if WITH_EDITOR
    virtual FName GetInputName(int32 InputIndex) const override;
    virtual uint32 GetInputType(int32 InputIndex) override;
    virtual uint32 GetOutputType(int32 OutputIndex) override;
#endif
};
```

### Implementation

```cpp
// UMaterialExpressionMyCustomNode.cpp
#include "UMaterialExpressionMyCustomNode.h"
#include "MaterialCompiler.h"

UMaterialExpressionMyCustomNode::UMaterialExpressionMyCustomNode(
    const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer)
{
    // Output 0 = Float3
    Outputs.Reset();
    Outputs.Add(FExpressionOutput(TEXT("Result")));
}

int32 UMaterialExpressionMyCustomNode::Compile(
    FMaterialCompiler* Compiler, int32 OutputIndex)
{
    int32 A = InputA.GetTracedInput().Expression
        ? InputA.Compile(Compiler)
        : Compiler->Constant3(0, 0, 0);

    int32 B = InputB.GetTracedInput().Expression
        ? InputB.Compile(Compiler)
        : Compiler->Constant3(1, 1, 1);

    int32 Factor = Compiler->Constant(BlendFactor);

    // Lerp(A, B, Factor)
    return Compiler->Lerp(A, B, Factor);
}

void UMaterialExpressionMyCustomNode::GetCaption(
    TArray<FString>& OutCaptions) const
{
    OutCaptions.Add(FString::Printf(
        TEXT("MyBlend (%.2f)"), BlendFactor));
}

#if WITH_EDITOR
FName UMaterialExpressionMyCustomNode::GetInputName(int32 InputIndex) const
{
    switch (InputIndex)
    {
        case 0: return TEXT("A");
        case 1: return TEXT("B");
        default: return NAME_None;
    }
}

uint32 UMaterialExpressionMyCustomNode::GetInputType(int32 InputIndex)
{
    return MCT_Float3;
}

uint32 UMaterialExpressionMyCustomNode::GetOutputType(int32 OutputIndex)
{
    return MCT_Float3;
}
#endif
```

---

## Custom Stencil Outline Postprocess

Custom Stencil 값 기반 아웃라인 포스트프로세스. SceneViewExtension으로 구현.

### HLSL

```hlsl
// OutlinePostProcess.usf
#include "/Engine/Private/Common.ush"
#include "/Engine/Private/PostProcessCommon.ush"
#include "/Engine/Private/ScreenPass.ush"

float4 OutlineColor;
float OutlineThickness;
int StencilValue;

Texture2D SceneColorTexture;
SamplerState SceneColorSampler;
Texture2D<uint2> CustomStencilTexture;

float2 TexelSize;

void MainPS(
    in noperspective float4 UVAndScreenPos : TEXCOORD0,
    out float4 OutColor : SV_Target0)
{
    float2 UV = UVAndScreenPos.xy;
    float4 SceneColor = SceneColorTexture.Sample(SceneColorSampler, UV);

    // Stencil 값 읽기
    int2 PixelPos = int2(UV * View.ViewSizeAndInvSize.xy);
    uint CenterStencil = CustomStencilTexture.Load(int3(PixelPos, 0)).g;

    if (CenterStencil != (uint)StencilValue)
    {
        // 이웃 픽셀 검사
        bool isEdge = false;
        for (int x = -1; x <= 1; x++)
        {
            for (int y = -1; y <= 1; y++)
            {
                if (x == 0 && y == 0) continue;
                int2 Offset = int2(x, y) * (int)OutlineThickness;
                uint NeighborStencil = CustomStencilTexture.Load(
                    int3(PixelPos + Offset, 0)).g;
                if (NeighborStencil == (uint)StencilValue)
                {
                    isEdge = true;
                    break;
                }
            }
            if (isEdge) break;
        }

        OutColor = isEdge
            ? lerp(SceneColor, OutlineColor, OutlineColor.a)
            : SceneColor;
    }
    else
    {
        OutColor = SceneColor;
    }
}
```

---

## Shader Permutation Management

셰이더 Permutation 폭발을 방지하는 패턴.

### Static Switch 정의

```cpp
class FMyShader : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FMyShader);
    SHADER_USE_PARAMETER_STRUCT(FMyShader, FGlobalShader);

    // Permutation 차원 정의
    class FUseNormalMapDim : SHADER_PERMUTATION_BOOL("USE_NORMAL_MAP");
    class FQualityLevelDim : SHADER_PERMUTATION_RANGE_INT("QUALITY_LEVEL", 0, 2);
    class FLightingModelDim : SHADER_PERMUTATION_ENUM_CLASS(
        "LIGHTING_MODEL", ELightingModel);

    using FPermutationDomain = TShaderPermutationDomain<
        FUseNormalMapDim,
        FQualityLevelDim,
        FLightingModelDim
    >;

    static bool ShouldCompilePermutation(
        const FGlobalShaderPermutationParameters& Parameters)
    {
        FPermutationDomain PermutationVector(Parameters.PermutationId);

        // 불필요한 조합 제거 (Permutation 수 줄이기)
        // 예: 낮은 퀄리티에서 노말맵 비활성
        if (PermutationVector.Get<FQualityLevelDim>() == 0
            && PermutationVector.Get<FUseNormalMapDim>())
        {
            return false;
        }

        return true;
    }
};
```

### 사용 시 Permutation 선택

```cpp
FMyShader::FPermutationDomain PermutationVector;
PermutationVector.Set<FMyShader::FUseNormalMapDim>(bUseNormalMap);
PermutationVector.Set<FMyShader::FQualityLevelDim>(QualityLevel);
PermutationVector.Set<FMyShader::FLightingModelDim>(LightingModel);

TShaderMapRef<FMyShader> Shader(GetGlobalShaderMap(GMaxRHIFeatureLevel),
    PermutationVector);
```

---

## Structured Buffer Readback

GPU에서 계산한 결과를 CPU로 읽어오는 패턴. 프레임 지연(1~2프레임) 발생.

```cpp
void FMySystem::ReadbackGPUResults(FRDGBuilder& GraphBuilder)
{
    // 1. GPU 버퍼 생성
    FRDGBufferRef ResultBuffer = GraphBuilder.CreateBuffer(
        FRDGBufferDesc::CreateStructuredDesc(sizeof(FMyResult), NumResults),
        TEXT("ResultBuffer")
    );

    // 2. Compute 패스에서 결과 기록 (생략)

    // 3. Readback 요청
    FRHIGPUBufferReadback* Readback = new FRHIGPUBufferReadback(
        TEXT("MyReadback"));

    AddEnqueueCopyPass(GraphBuilder, Readback, ResultBuffer,
        NumResults * sizeof(FMyResult));

    // 4. 다음 프레임에서 결과 확인
    // (별도 Tick이나 Timer에서)
    if (PendingReadback && PendingReadback->IsReady())
    {
        const FMyResult* Data = static_cast<const FMyResult*>(
            PendingReadback->Lock(NumResults * sizeof(FMyResult))
        );

        // CPU에서 결과 사용
        for (int32 i = 0; i < NumResults; ++i)
        {
            ProcessResult(Data[i]);
        }

        PendingReadback->Unlock();
        delete PendingReadback;
        PendingReadback = nullptr;
    }
}
```

핵심 주의사항:
- Readback은 비동기 — `IsReady()` 체크 필수
- 매 프레임 새 Readback 생성하지 말 것 → 더블 버퍼링 패턴 사용
- 대용량 데이터는 Staging Buffer 경유가 효율적
