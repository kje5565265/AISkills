# 04. Codex를 활용한 Cascadeur 애니메이션 보정 스크립트 작업 예시

> 목적: Cascadeur에서 손으로 반복 조정하기 애매한 애니메이션 보정을 Codex와 Python 스크립트로 처리하는 방법을 정리한다.  
> 예시 작업: `upperarm_l`, `upperarm_r` 두 컨트롤을 함께 선택한 것처럼, 전체 키프레임에 대해 글로벌 Y축 회전을 일정 각도로 추가 적용한다.

---

## 1. 왜 스크립트 보정이 필요한가

Cascadeur에서 특정 컨트롤을 직접 잡고 회전하면 눈으로 보면서 빠르게 포즈를 잡을 수 있다. 하지만 다음과 같은 작업은 수작업만으로는 정확하게 반복하기 어렵다.

- 여러 컨트롤을 하나의 그룹처럼 함께 회전한다.
- 매 프레임이 아니라 타임라인에 이미 찍혀 있는 키프레임에만 보정을 넣는다.
- 전체 애니메이션에 동일한 각도 값을 누적 적용한다.
- 같은 보정을 여러 버전 파일에 반복 적용한다.
- 결과가 마음에 들면 추가로 `-10도`, `-20도`처럼 수치 기반으로 더 보정한다.

이런 경우 Codex가 Cascadeur Python API를 사용해 보정용 스크립트를 만들고, Cascadeur를 headless 방식으로 실행해 `.casc` 파일을 자동 저장할 수 있다.

---

## 2. 이번에 성공한 실제 사례

작업 대상 파일:

```text
D:\work\project navi\3D\0611\MH_M_Neutral_Stand_Walk_Loop_Combat-Upper.casc
```

요청 내용:

```text
arm_l, arm_r 두 컨트롤을 같이 잡고 글로벌 축으로 일정 각도씩 돌리고 싶다.
Y축으로 -10도씩 적용하되, 전체 프레임에 베이크하지 말고 타임라인에 찍혀 있는 키프레임에만 넣고 싶다.
```

실제 Cascadeur Transform 이름 확인 결과:

```text
Outliner에서 어깨처럼 보이는 선택 부위는 arm_l, arm_r로 보였지만,
스크립트에서 접근 가능한 Transform 이름은 upperarm_l, upperarm_r이었다.
```

따라서 최종 보정 대상 컨트롤은 다음과 같이 정했다.

```text
upperarm_l
upperarm_r
```

첫 번째 결과:

```text
MH_M_Neutral_Stand_Walk_Loop_Combat-Upper_UpperArmLR_GlobalYMinus10_TEST.casc
```

추가 보정 요청:

```text
현재 각도에서 -20도를 추가로 적용
```

최종 결과:

```text
MH_M_Neutral_Stand_Walk_Loop_Combat-Upper_UpperArmLR_GlobalYMinus30_TEST.casc
```

즉, 원본 기준으로는 약 `-30도`가 누적 적용된 버전이다.

---

## 3. 스크립트가 처리한 핵심 로직

이번 보정 스크립트는 선택한 두 컨트롤을 각각 따로 돌린 것이 아니라, 두 컨트롤의 현재 위치 평균을 피벗으로 삼아 그룹 회전처럼 처리했다.

처리 순서:

1. 입력 `.casc` 파일을 출력 경로로 복사한다.
2. Cascadeur에서 복사본 씬을 연다.
3. 지정한 Transform 이름을 찾는다.
4. 타임라인에 존재하는 키프레임 목록만 수집한다.
5. 각 키프레임마다 두 컨트롤의 글로벌 위치 평균을 피벗으로 계산한다.
6. 각 컨트롤의 글로벌 위치를 피벗 기준으로 회전시킨다.
7. 각 컨트롤의 글로벌 회전에 지정한 축/각도 회전을 곱한다.
8. 해당 프레임에만 키를 다시 찍는다.
9. 씬을 저장한다.

중요한 점:

- 전체 프레임을 베이크하지 않는다.
- 기존 키가 있는 프레임에만 보정 값을 넣는다.
- `upperarm_l`, `upperarm_r`를 하나의 그룹처럼 회전시키기 위해 두 컨트롤의 평균 위치를 피벗으로 사용한다.
- 결과가 약하면 같은 출력 파일을 다시 입력으로 사용해 추가 각도를 누적 적용할 수 있다.

---

## 4. 사용한 환경 변수 예시

보정 스크립트는 값을 코드에 고정하지 않고 환경 변수로 받도록 구성했다. 그래서 다음 작업에서 축, 각도, 입력 파일, 출력 파일만 바꿔 재사용할 수 있다.

```powershell
$env:NAVI_GROUP_ROT_INPUT_CASC = "D:\work\project navi\3D\0611\MH_M_Neutral_Stand_Walk_Loop_Combat-Upper.casc"
$env:NAVI_GROUP_ROT_OUTPUT_CASC = "D:\work\project navi\3D\0611\MH_M_Neutral_Stand_Walk_Loop_Combat-Upper_UpperArmLR_GlobalYMinus10_TEST.casc"
$env:NAVI_GROUP_ROT_LOG_PATH = "D:\work\project navi\3D\0611\group_global_rotation_upperarm_y_minus10.log"
$env:NAVI_GROUP_ROT_CONTROLS = "upperarm_l,upperarm_r"
$env:NAVI_GROUP_ROT_AXIS = "Y"
$env:NAVI_GROUP_ROT_DEGREES = "-10"
```

Cascadeur 실행 예시:

```powershell
& "C:\Program Files\Cascadeur\cascadeur.exe" --run-python-code "exec(open(r'D:\work\project navi\3D\[01] Casaduer_Ani\AnimAutomation\Local\apply_group_global_rotation_to_controls.py', encoding='utf-8').read())"
```

추가로 `-20도`를 더 넣을 때는 입력 파일을 방금 만든 `-10도` 결과물로 바꾸고, 각도를 `-20`으로 지정한다.

```powershell
$env:NAVI_GROUP_ROT_INPUT_CASC = "D:\work\project navi\3D\0611\MH_M_Neutral_Stand_Walk_Loop_Combat-Upper_UpperArmLR_GlobalYMinus10_TEST.casc"
$env:NAVI_GROUP_ROT_OUTPUT_CASC = "D:\work\project navi\3D\0611\MH_M_Neutral_Stand_Walk_Loop_Combat-Upper_UpperArmLR_GlobalYMinus30_TEST.casc"
$env:NAVI_GROUP_ROT_DEGREES = "-20"
```

---

## 5. Codex에게 요청할 때 좋은 표현

다음과 같이 요청하면 Codex가 스크립트 보정으로 처리하기 쉽다.

```text
이 casc 파일에서 upperarm_l, upperarm_r를 같이 잡은 것처럼
글로벌 Y축 기준으로 -10도 회전 보정을 넣어줘.
전체 프레임 베이크는 하지 말고, 현재 타임라인에 찍혀 있는 키프레임에만 적용해줘.
결과 파일명은 _UpperArmLR_GlobalYMinus10_TEST를 붙여서 저장해줘.
```

컨트롤 이름이 확실하지 않을 때는 이렇게 요청한다.

```text
Outliner에서는 arm_l, arm_r처럼 보이는데,
스크립트에서 실제 접근 가능한 Transform 이름을 먼저 찾아보고
어깨/상완에 해당하는 컨트롤에만 보정을 적용해줘.
```

추가 보정이 필요할 때는 이렇게 요청한다.

```text
방금 만든 결과에서 같은 조건으로 Y축 -20도를 추가 적용해줘.
기존 결과를 입력으로 쓰고, 새 파일명에는 누적 각도 -30도가 보이게 저장해줘.
```

---

## 6. 주의할 점

Cascadeur의 화면상 선택 이름과 Python API에서 찾는 Transform 이름이 항상 같지는 않을 수 있다. 이번 사례에서도 사용자는 `arm_l`, `arm_r`로 보고 있었지만 실제 보정에는 `upperarm_l`, `upperarm_r`가 사용되었다.

그룹 회전은 선택 컨트롤의 평균 위치를 피벗으로 계산하는 방식이므로, Cascadeur UI에서 보이는 조작 피벗과 완전히 동일하다고 단정하면 안 된다. 다만 이번 어깨/상완 보정처럼 좌우 컨트롤을 함께 일정 각도로 돌리는 용도에는 충분히 재사용 가능했다.

발 고정, 골반만 낮추기, IK 접지 유지처럼 물리/IK/접촉 계산이 필요한 작업은 단순 Transform 키 수정만으로 원하는 결과가 나오지 않을 수 있다. 이런 작업은 Cascadeur의 IK, contact, pinning, auto-physics 관련 API를 별도로 찾아서 접근해야 한다.

---

## 7. 작업 결과 검증 기준

스크립트 보정 후에는 최소한 다음을 확인한다.

- 출력 `.casc` 파일이 새로 저장되었는지 확인한다.
- 로그에 `done`이 찍혔는지 확인한다.
- Cascadeur 프로세스가 남아 있지 않은지 확인한다.
- Cascadeur에서 결과 파일을 열어 보정된 포즈가 의도와 맞는지 확인한다.
- 각도가 약하면 결과 파일을 입력으로 삼아 추가 각도를 누적 적용한다.

이번 사례에서 검증된 키프레임 수는 `54`개였고, 전체 프레임 베이크 없이 해당 키프레임에만 보정이 들어갔다.

---

## 8. 재사용 가능한 작업 패턴

이 방식은 다음 종류의 보정에 확장할 수 있다.

- 양쪽 어깨를 함께 올리거나 내리는 보정
- 팔 벌림 각도를 전체 키프레임에 일정하게 추가하는 보정
- 무기 포즈에 맞춰 손/팔 컨트롤을 일정 축으로 회전하는 보정
- 상체 기울기나 목/머리 방향을 키프레임 단위로 일정하게 보정하는 작업
- 같은 보정을 여러 `.casc` 파일에 일괄 적용하는 배치 작업

다만 보정 대상 컨트롤 이름, 축, 피벗 방식, 적용 프레임 범위는 작업마다 달라질 수 있으므로, 첫 실행은 항상 `_TEST` 파일명으로 저장하고 Cascadeur에서 눈으로 확인한 뒤 최종 파일을 만든다.

---

## 9. 2026-06-23 실무 메모: FBX 포즈 붙여넣기와 오렌지색 점

Blender 또는 Cascadeur에서 FBX 애니메이션을 수정할 때 화면에 보이는 작은 오렌지색 점은 보통 선택된 오브젝트의 origin/pivot, 즉 Armature 또는 선택 오브젝트의 기준점이다. 본 자체라기보다 "현재 선택된 리그/오브젝트가 어느 기준점으로 움직이고 있는지"를 보여주는 표시로 본다.

새 프레임에 다른 애니메이션 포즈를 붙여 넣었을 때 이 오렌지색 점이 캐릭터에서 멀리 이동하면 다음 가능성을 먼저 의심한다.

- `root`, `pelvis`, `hips` 같은 루트 계열 위치 키가 포즈와 함께 붙었다.
- Armature Object 자체의 Location/Rotation/Scale 키가 같이 붙었다.
- Local pose가 아니라 global/world transform 값이 섞여 들어왔다.
- 손/상체 포즈만 붙이려 했지만 실제로는 전체 본 또는 오브젝트 트랜스폼까지 선택된 상태였다.

따라서 포즈 라이브러리나 다른 애니메이션에서 일부 포즈를 복사할 때는 다음 원칙을 따른다.

- 팔/상체 자세만 옮길 경우 `root` 위치 키와 Armature Object transform은 제외한다.
- 필요한 본의 rotation 위주로 복사하고, location은 작업 의도에 맞을 때만 포함한다.
- 포즈 붙여넣기 후 Dope Sheet/Graph Editor 또는 Cascadeur timeline에서 `root` location 키가 새로 생겼는지 확인한다.
- 오렌지색 점이 캐릭터 중심에서 멀리 튀면, 포즈 자체보다 루트/오브젝트 기준점 오염을 먼저 검사한다.

이번 확인 결과, FBX 데이터를 다시 Cascadeur로 열어도 root 본의 경로와 애니메이션 트랙을 직접 확인하고 수정할 수 있다. 즉 "UE에서만 root motion을 확인한다"가 아니라, Cascadeur 안에서 root 경로를 보며 포즈 붙여넣기 결과가 root/object transform을 오염시켰는지 사전 검증할 수 있다.
