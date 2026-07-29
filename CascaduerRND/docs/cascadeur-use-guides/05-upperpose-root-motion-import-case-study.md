# 05. UpperPose Cascadeur 임포트와 Root Motion Bake 분기 사례

> 목적: `Combat-Upper`, `UpperPose` 계열 Cascadeur 작업 파일을 Unreal AnimSequence로 임포트할 때, root motion bake를 적용하면 안 되는 사례를 기록한다.  
> 핵심 결론: UpperPose/상체 오버레이 계열은 root motion을 새로 베이크하지 말고, Cascadeur joints FBX direct export로 임포트한다.

---

## 1. 발생한 문제

대상 파일:

```text
D:\work\project navi\3D\0611\MH_M_Neutral_Stand_Walk_Loop_Combat-Upper.casc
```

임포트 대상:

```text
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/UpperPose/AS_M_Neutral_Stand_Walk_Loop_Combat-Upper
```

처음에는 기존 Cascadeur -> UE AnimSequence 파이프라인을 사용했다.

```text
casc
  -> bake_root_motion_from_pelvis.py
  -> FBX export
  -> UE AnimSequence import
  -> finalize
```

그 결과 Unreal Persona에서 프레임이 진행될수록 캐릭터가 크게 무너지는 문제가 발생했다.

증상:

- 프레임 중간부터 몸이 접히거나 크게 말려 들어감
- 상체/하체 포즈가 정상적인 애니메이션 흐름을 유지하지 못함
- 루트 경로와 pelvis 관계가 비정상적으로 보임

---

## 2. 로그로 확인한 원인

문제가 있던 root bake 임포트 로그:

```text
[CascadeurPipelineFinalize] root:
  delta=(x=3.229, y=-2.988, z=0.000) dist=4.399

[CascadeurPipelineFinalize] pelvis:
  delta=(x=-3.751, y=687.727, z=7.835) dist=687.782
```

`pelvis`가 약 `687cm` 이동한 것으로 기록되었다.  
이 파일은 상체/UpperPose 성격의 데이터였기 때문에 pelvis가 이렇게 크게 움직이면 안 된다.

즉 문제의 직접 원인은 다음이다.

```text
UpperPose 성격의 .casc 파일에 pelvis 기반 root motion bake를 적용했다.
```

`bake_root_motion_from_pelvis.py`는 이동 애니메이션에서 pelvis 또는 motion source의 궤적을 root에 재분배하기 위한 용도다.  
하지만 이번 파일처럼 상체 포즈/오버레이 성격이 강한 데이터에 적용하면 root와 pelvis의 관계가 꼬이고, UE에서 포즈가 무너질 수 있다.

---

## 3. 해결 방법

root bake를 제거하고, Cascadeur에서 joints FBX를 직접 export했다.

사용한 방식:

```text
casc
  -> export_casc_to_fbx_joints.py
  -> FBX export_joints
  -> UE AnimSequence import
  -> finalize
```

해결 후 로그:

```text
[CascadeurDirectFinalize] root:
  delta=(x=0.000, y=857.061, z=-0.000) dist=857.061

[CascadeurDirectFinalize] pelvis:
  delta=(x=0.005, y=-0.005, z=0.069) dist=0.069
```

이 상태는 정상으로 판단했다.

의미:

```text
root 본의 이동 트랙은 살아 있음
pelvis는 root 기준으로 거의 제자리
```

따라서 direct export는 root motion 데이터를 제거한 것이 아니다.  
문제가 생긴 pelvis 기반 재베이크 과정을 생략했을 뿐이다.

---

## 4. 스크린샷에서 보인 검은 점선

Unreal Persona에서 캐릭터 아래에 보이는 검은 점선은 root 본의 이동 경로, 즉 root motion path로 볼 수 있다.

이번 수정 후에도 해당 선이 보였고, 로그상 root 이동도 다음처럼 남아 있었다.

```text
root delta dist=857.061
```

따라서 다음처럼 구분한다.

```text
애니메이션 데이터 안의 root 이동 트랙: 있음
UE AnimSequence 설정의 Enable Root Motion: 꺼져 있을 수 있음
```

데이터에 root track이 있는 것과, UE가 그 AnimSequence를 실제 root motion으로 소비하는 것은 별개의 문제다.

---

## 5. 문서 기준으로 본 판단

`D:\Proto_NAVI\Proto_NAVI\Docs` 문서 확인 결과, 프로젝트 정책은 다음처럼 해석된다.

### Locomotion 원본 소스

GASP/Motion Matching 계열 문서에서는 locomotion AnimSequence에 root motion이 중요하다고 정리되어 있다.

해당되는 예:

```text
Walk
Run
Start
Stop
Pivot
Turn
Jump / Land
Slide
```

이런 파일은 root motion을 임의로 없애면 안 된다.  
다만 root motion을 새로 추정해서 베이크할 때는 반드시 원본 UE root track 또는 검증된 trajectory와 비교해야 한다.

### PSD / UpperPose / 상체 오버레이

Combat/Guard 포즈 레이어링 문서에서는 GASP 최종 포즈 위에 `Layered Blend per Bone`으로 상체 포즈를 얹는 구조가 사용된다.

이런 데이터는 실제 캐릭터 이동을 만드는 주체가 아니다.

해당되는 예:

```text
UpperPose
Combat-Upper
Guard upper body pose
상체 오버레이
전투 자세 포즈
```

이 계열은 root motion bake를 적용하지 않는다.  
root 본 이동 트랙이 들어 있더라도, 새로 pelvis 기반 root motion을 계산해서 덮어쓰지 않는다.

---

## 6. 작업 분기 규칙

앞으로 Cascadeur `.casc`를 UE AnimSequence로 임포트할 때는 먼저 애셋 성격을 판단한다.

### A. UpperPose / 상체 오버레이

사용할 방식:

```text
export_casc_to_fbx_joints.py
```

권장 설정:

```text
Enable Root Motion = false
root bake 사용 안 함
direct joints export
필요 시 Force Root Lock 정책은 UE/GASP 등록 방식에 맞춰 별도 판단
```

검증 기준:

```text
pelvis delta가 root 기준으로 거의 제자리인가
손/무기 위치가 유지되는가
상체 레이어로 얹었을 때 하체 locomotion을 방해하지 않는가
```

### B. 실제 이동 Locomotion

사용할 방식:

```text
root motion 보존 또는 검증된 root motion bake 파이프라인
```

주의:

```text
root motion을 없애면 안 됨
pelvis에서 root motion을 새로 추정할 경우 원본 UE root track과 비교 필요
GASP/PSD 등록 정책에 따라 Force Root Lock 필요 여부 확인
```

검증 기준:

```text
root delta가 원본 UE AnimSequence와 같은 방향/거리인가
pelvis가 비정상적으로 튀지 않는가
foot sliding이 심해지지 않았는가
motion matching trajectory/curve와 충돌하지 않는가
```

---

## 7. 이번 사례의 최종 판단

이번 파일:

```text
MH_M_Neutral_Stand_Walk_Loop_Combat-Upper.casc
AS_M_Neutral_Stand_Walk_Loop_Combat-Upper
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/UpperPose
```

최종 판단:

```text
UpperPose / Combat-Upper 성격으로 처리한다.
root motion bake는 사용하지 않는다.
direct joints export가 맞다.
root 이동 트랙은 보존되지만 UE root motion 적용 설정은 꺼진 상태가 안전하다.
```

최종 성공 로그 기준:

```text
root delta dist=857.061
pelvis delta dist=0.069
```

이 결과는 다음을 의미한다.

```text
기본 root animation track은 FBX/AnimSequence 안에 남아 있다.
하지만 pelvis 기반 재베이크로 pose가 깨지는 문제는 제거되었다.
```

---

## 8. 다음 작업 시 체크리스트

작업 전에 확인할 것:

- 대상 경로가 `UpperPose`인가?
- 파일명에 `Upper`, `Combat-Upper`, `Guard`, `Pose` 성격이 있는가?
- 이 AnimSequence가 실제 캐릭터 캡슐 이동을 담당하는가?
- 원본 UE AnimSequence에서 Enable Root Motion이 필요한가?
- root/pelvis 시작-끝 delta가 정상 범위인가?

UpperPose라면:

```text
direct joints export 사용
root bake 금지
pelvis delta 확인
UE에서 상체 레이어로 확인
```

실제 이동 locomotion이라면:

```text
root motion 보존
root delta 원본 비교
trajectory/curve 검증
Force Root Lock / Enable Root Motion 정책 확인
```

---

## 9. 실수 방지 메모

이름에 `Walk_Loop`이 들어 있다고 무조건 root bake 대상은 아니다.  
이번 파일처럼 `Combat-Upper` 또는 `UpperPose` 경로에 들어가는 경우는, 이동 애니메이션에서 파생된 상체 포즈일 수 있다.

따라서 파일명보다 최종 사용처가 더 중요하다.

```text
Locomotion/Walk/...       -> 실제 이동 소스일 가능성 높음
Locomotion/UpperPose/...  -> 상체 오버레이일 가능성 높음
```

작업자는 경로와 AnimBP 사용 방식을 함께 확인한 뒤 파이프라인을 선택해야 한다.

---

## 10. 2026-06-23 추가 메모: Cascadeur 안에서 root 경로 확인 후 리임포트 판단

FBX로 뽑은 애니메이션을 다시 Cascadeur에서 열어보면 root 본의 이동 경로와 애니메이션 트랙을 직접 확인할 수 있다. 따라서 UE Persona에서만 root motion 이상 여부를 판단하지 말고, Cascadeur 단계에서도 다음을 확인한다.

- root 본의 경로가 의도한 이동 방향과 거리로 움직이는가
- pelvis가 root 기준으로 비정상적으로 멀리 튀지 않는가
- 새 프레임에 다른 포즈를 붙여 넣은 뒤 root/location 키가 같이 오염되지 않았는가
- Armature/Object origin처럼 보이는 오렌지색 기준점이 캐릭터에서 멀리 이동하지 않았는가

특히 다른 애니메이션 포즈를 붙여 넣을 때 오렌지색 점이 캐릭터 바깥으로 튀면, 포즈 자체보다 root 또는 object transform 키가 함께 복사된 상태일 가능성이 높다. 이 경우 리임포트 전에 Cascadeur 또는 Blender에서 `root`, `pelvis`, Armature Object transform 채널을 확인해야 한다.

HardRM/CombatLocomotion 계열처럼 실제 루트 이동이 필요한 애니메이션은 root 트랙을 0프레임에 고정하면 안 된다. 반대로 UpperPose/상체 오버레이 계열은 root motion bake를 새로 계산하지 않고 direct joints export를 우선 사용한다.

정리하면 다음 기준을 사용한다.

```text
HardRM / 실제 이동 공격:
  root 이동 보존
  Enable Root Motion = true
  Force Root Lock = false
  Cascadeur에서 root path 육안 확인 후 리임포트

UpperPose / 상체 오버레이:
  root bake 금지
  direct joints export 우선
  UE에서는 대체로 Enable Root Motion = false
```

이 메모는 `AS_Ho_HC_NAttack04_To_NeutralIdle_Anim.casc`를 FBX로 변환해 기존 AnimSequence에 리임포트하기 전, Cascadeur에서 root 경로와 애니메이션 수정 가능 여부를 확인한 결과를 반영한다.
