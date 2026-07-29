# 01. UE AnimSequence를 Cascadeur 작업 씬으로 만들기

> 대상 독자: 애니메이터 / 테크니컬 애니메이터 / Codex 작업자
> 목적: UE의 기존 `AnimSequence`를 Ho MetaHuman 리깅이 준비된 Cascadeur `.casc` 작업 파일로 만든다.
> 핵심 흐름: `UE AnimSequence -> UE FBX Export -> Ho_BasePose_Final_002.casc 복사 -> Cascadeur import_animation() -> .casc 저장`

공통 전제와 문서 색인은 [00. Cascadeur 실전 가이드 공통 정보](./00-cascadeur-use-guides-common-info.md)를 먼저 확인한다.

---

## 핵심 결론

이 방식은 **Ho_BasePose_Final_002.casc를 반드시 베이스로 사용**한다.

`Ho_BasePose_Final_002.casc`에는 현재 게임에서 쓰는 Ho MetaHuman FBX가 Cascadeur 안에서 정상적으로 로드되고 리깅된 데이터가 들어 있다. 따라서 빈 Cascadeur 씬이나 새 FBX import에서 시작하지 않고, 이 파일을 복사한 뒤 UE에서 export한 애니메이션 FBX를 `import_animation()`으로 붙인다.

검증된 입력:

```text
UE AnimSequence:
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Run/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot

UE FBX output:
<UE_FBX_OUTPUT_PATH>

Cascadeur output:
<CASCADEUR_OUTPUT_CASC_PATH>
```

Cascadeur 로그에서 다음 메시지를 확인했다.

```text
Import animation: animation pasted on frames from 0 to 89
```

---

## 로컬 경로 규칙

이 문서에는 개인 PC의 실제 로컬 경로를 직접 고정하지 않는다. Cascadeur 작업용 로컬 경로는 공통 문서의 `AGENTS.local.md` 규칙을 따른다.

먼저 아래 문서를 확인한다.

```text
docs/animation/cascadeur-use-guides/00-cascadeur-use-guides-common-info.md
```

Codex는 `AGENTS.local.md`에 필요한 Cascadeur 로컬 경로가 있으면 그 값을 사용하고, 없으면 작업자에게 물어본 뒤 `AGENTS.local.md`에 저장한다.

---

## Codex에게 요청하는 예시

작업자는 자기 PC의 Codex에게 다음처럼 요청한다.

```text
docs/animation/cascadeur-use-guides/01-ue-animsequence-to-cascadeur-scene-guide.md 문서를 읽고,
아래 UE AnimSequence를 Ho_BasePose_Final_002 기반 Cascadeur 작업 파일로 만들어줘.

UE AnimSequence:
/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Run/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot

Ho Base Pose:
<HO_BASE_POSE_CASC_PATH>

Cascadeur 로컬 경로는 AGENTS.local.md 값을 사용해줘.
```

작업자가 위 경로를 주지 않았다면 Codex는 반드시 질문해야 한다.

---

## 절차

### 1. 경로 확인

Codex는 아래 파일이 실제로 존재하는지 확인한다.

```text
Ho Base Pose:
<HO_BASE_POSE_CASC_PATH>
```

UE AnimSequence는 UE 에디터 또는 UELLMToolkit의 asset 검색 정보로 확인한다.

### 2. UE 에디터 실행 상태 확인

LLM/Codex 도구로 UE AnimSequence를 FBX로 export하려면 해당 UE 프로젝트 에디터가 켜져 있어야 한다. UELLMToolkit은 실행 중인 UE 에디터에 붙어서 에셋 export를 수행하기 때문이다.

Codex는 export 전에 다음을 확인한다.

```text
1. UE 프로젝트 에디터가 켜져 있는가
2. UELLMToolkit MCP URL이 응답하는가
3. `<UE_TOOLKIT_URL>` 값이 현재 PC의 실제 포트와 맞는가
```

엔진이 꺼져 있거나 UELLMToolkit이 응답하지 않으면 Codex는 바로 export를 시도하지 않는다. 작업자에게 UE 프로젝트를 먼저 열어달라고 요청하거나, 프로젝트 규칙에 맞는 에디터 실행 절차를 따른다.

### 3. UE AnimSequence를 FBX로 export

UE 에디터의 UELLMToolkit이 켜져 있다면 `asset_import` 도구의 `export` operation을 사용한다.

PowerShell 예:

```powershell
$body = @{
	operation = 'export'
	asset_path = '/Game/Actors/Heroes/00_Shared/Animations/Locomotion/Run/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot'
	output_path = '<UE_FBX_DIR>/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot.fbx'
} | ConvertTo-Json -Compress

Invoke-RestMethod `
	-Uri '<UE_TOOLKIT_URL>' `
	-Method Post `
	-ContentType 'application/json' `
	-Body $body
```

성공하면 다음 형태의 메시지가 나온다.

```text
Exported MH_M_Neutral_Run_Diamond_FL_FR_Lfoot to <UE_FBX_DIR>/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot.fbx
```

### 4. 문서의 Python 스크립트를 로컬 파일로 생성

이 가이드에 Python 스크립트를 넣은 이유는 디자이너 PC의 Codex가 같은 스크립트를 보고 로컬에서 만들어 실행할 수 있게 하기 위해서다.

따라서 아래 경로는 **저장소에 커밋된 공유 스크립트 경로가 아니다.** Codex가 이 문서의 `사용한 Python 스크립트` 코드 블록을 읽고, 작업자 PC에서 임시 로컬 파일로 생성해야 하는 경로다.

```text
<PROJECT_ROOT>/Local/Scripts/create_animsequence_to_cascadeur_scene.py
```

`Automation/Local/`은 ignored 폴더이므로 작업자 PC마다 따로 생성된다. 실제 파일이 저장소에 없다고 해서 오류가 아니다.

### 5. Ho Base Pose 복사본에 FBX 애니메이션 적용

Cascadeur를 `--run-python-code`로 실행하고, 4번에서 생성한 로컬 Python 스크립트를 사용한다.

PowerShell 예:

```powershell
$env:NAVI_ANIMSEQ_TO_CASC_BASE_CASC = '<HO_BASE_POSE_CASC_PATH>'
$env:NAVI_ANIMSEQ_TO_CASC_INPUT_FBX = '<UE_FBX_DIR>\MH_M_Neutral_Run_Diamond_FL_FR_Lfoot.fbx'
$env:NAVI_ANIMSEQ_TO_CASC_OUTPUT_CASC = '<CASCADEUR_CASC_OUTPUT_DIR>\MH_M_Neutral_Run_Diamond_FL_FR_Lfoot_Full_Baked.casc'
$env:NAVI_ANIMSEQ_TO_CASC_LOG_PATH = '<PROJECT_ROOT>\Local\Logs\cascadeur_create_MH_M_Neutral_Run_Diamond_FL_FR_Lfoot_Full_Baked.txt'

& '<CASCADEUR_EXE>' --run-python-code `
	"exec(open(r'<PROJECT_ROOT>\Local\Scripts\create_animsequence_to_cascadeur_scene.py', encoding='utf-8').read())"
```

### 6. 결과 확인

아래 파일이 생성되는지 확인한다.

```text
<CASCADEUR_CASC_OUTPUT_DIR>/MH_M_Neutral_Run_Diamond_FL_FR_Lfoot_Full_Baked.casc
```

로그에는 아래 흐름이 있어야 한다.

```text
[AnimSeqToCasc] copy base scene
[AnimSeqToCasc] load working scene
[AnimSeqToCasc] import animation FBX
[AnimSeqToCasc] save imported scene
[AnimSeqToCasc] save_result=None
[AnimSeqToCasc] done
```

Cascadeur 자체 로그에는 다음 메시지가 포함될 수 있다.

```text
Import animation: animation pasted on frames from 0 to 89
```

---

## 사용한 Python 스크립트

아래 스크립트는 이번 검증에 실제로 사용한 Cascadeur Python 스크립트다. 이 파일이 저장소에 커밋되어 있어야 하는 것은 아니다. 디자이너 PC의 Codex는 이 코드 블록을 복사해 `Automation/Local/` 아래 로컬 스크립트로 만든 뒤 실행한다.

권장 로컬 생성 경로:

```text
<PROJECT_ROOT>/Local/Scripts/create_animsequence_to_cascadeur_scene.py
```

```python
"""Create a Cascadeur scene from a UE AnimSequence FBX."""

import os
import shutil
import traceback

import csc
from csc import fbx


BASE_CASC = os.environ.get(
	"NAVI_ANIMSEQ_TO_CASC_BASE_CASC",
	"<HO_BASE_POSE_CASC_PATH>",
).replace("\\", "/")
INPUT_FBX = os.environ.get(
	"NAVI_ANIMSEQ_TO_CASC_INPUT_FBX",
	"<UE_FBX_OUTPUT_PATH>",
).replace("\\", "/")
OUTPUT_CASC = os.environ.get(
	"NAVI_ANIMSEQ_TO_CASC_OUTPUT_CASC",
	"<CASCADEUR_OUTPUT_CASC_PATH>",
).replace("\\", "/")
LOG_PATH = os.environ.get(
	"NAVI_ANIMSEQ_TO_CASC_LOG_PATH",
	"<PROJECT_ROOT>/Local/Logs/cascadeur_create_animsequence_to_cascadeur_scene.txt",
).replace("\\", "/")


def _log(message):
	os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
	with open(LOG_PATH, "a", encoding="utf-8") as log_file:
		log_file.write(message + "\n")
	print(message)


def main():
	with open(LOG_PATH, "w", encoding="utf-8") as log_file:
		log_file.write("")

	_log("[AnimSeqToCasc] start")
	_log(f"[AnimSeqToCasc] base: {BASE_CASC}")
	_log(f"[AnimSeqToCasc] fbx: {INPUT_FBX}")
	_log(f"[AnimSeqToCasc] output: {OUTPUT_CASC}")

	if not os.path.exists(BASE_CASC):
		raise FileNotFoundError(BASE_CASC)
	if not os.path.exists(INPUT_FBX):
		raise FileNotFoundError(INPUT_FBX)

	app = csc.app.get_application()
	scene_manager = app.get_scene_manager()
	tools_manager = app.get_tools_manager()
	data_source_manager = app.get_data_source_manager()

	_log("[AnimSeqToCasc] copy base scene")
	os.makedirs(os.path.dirname(OUTPUT_CASC), exist_ok=True)
	shutil.copy2(BASE_CASC, OUTPUT_CASC)

	_log("[AnimSeqToCasc] load working scene")
	data_source_manager.load_scene(OUTPUT_CASC)
	scene = scene_manager.current_scene()
	if scene is None:
		raise RuntimeError("No current Cascadeur scene.")

	_log("[AnimSeqToCasc] import animation FBX")
	fbx_loader = tools_manager.get_tool("FbxSceneLoader").get_fbx_loader(scene)
	settings = fbx.FbxSettings()
	settings.up_axis = fbx.FbxSettingsAxis.Z
	fbx_loader.set_settings(settings)
	fbx_loader.import_animation(INPUT_FBX)

	_log("[AnimSeqToCasc] save imported scene")
	save_result = data_source_manager.save_current_scene()
	_log(f"[AnimSeqToCasc] save_result={save_result}")
	_log("[AnimSeqToCasc] done")


try:
	main()
except Exception:
	_log("[AnimSeqToCasc] failed")
	_log(traceback.format_exc())
	raise
```

---

## 주의사항

- `Ho_BasePose_Final_002.casc` 원본은 직접 수정하지 않는다.
- 새 `.casc`는 항상 원본을 복사해서 만든다.
- UE에서 export한 FBX는 최종 산출물이 아니라 Cascadeur에 애니메이션을 전달하기 위한 중간 파일이다.
- FBX 출력 위치와 `.casc` 출력 위치는 작업자 PC마다 다를 수 있으므로 Codex가 반드시 `AGENTS.local.md`에서 확인해야 한다.
- `Automation/Local/` 아래 Python 스크립트는 ignored 로컬 파일이다. 공유 저장소에 실제 파일이 없을 수 있다.
- `save_result=None`은 이번 검증에서는 정상 저장 케이스로 확인됐다. 파일 크기와 Cascadeur 로그를 함께 확인한다.
- Cascadeur 로그에 `No object with id SKM_Ho_Body_Final was found in import data`가 함께 나올 수 있지만, 이번 검증에서는 이어서 `Import animation: animation pasted on frames from 0 to 89`가 출력되고 정상 저장됐다.

---

## 문제 해결

### FBX 파일이 없다고 나온다

`NAVI_ANIMSEQ_TO_CASC_INPUT_FBX`가 실제 파일을 가리키는지 확인한다. 권장 위치는 다음이다.

```text
<UE_FBX_DIR>/
```

### Cascadeur 결과 파일이 베이스 파일과 같은 크기다

스크립트가 `import animation FBX` 이후 저장까지 가는지 로그를 확인한다. 정상 적용 뒤에는 보통 `.casc` 파일 크기가 베이스 파일보다 커진다.

### 캐릭터가 깨진다

빈 Cascadeur 씬이나 다른 캐릭터 씬에 import했을 가능성이 있다. 반드시 `Ho_BasePose_Final_002.casc` 복사본에 import해야 한다.

### 로컬 스크립트 파일이 저장소에 없다

정상이다. 이 문서의 스크립트 코드 블록을 Codex가 읽고 `Automation/Local/` 아래에 로컬 파일로 생성해서 실행한다.

### 경로가 다른 PC에서 맞지 않는다

이 문서의 경로는 자리표시자다. Codex는 공통 문서의 `AGENTS.local.md` 규칙에 따라 로컬 경로를 읽고, 값이 없을 때만 작업자에게 질문한다.

```text
docs/animation/cascadeur-use-guides/00-cascadeur-use-guides-common-info.md
```

---

## 관련 파일

| 용도 | 경로 |
|------|------|
| Ho Base Pose | `<HO_BASE_POSE_CASC_PATH>` |
| UE FBX 출력 폴더 | `<UE_FBX_DIR>/` |
| Cascadeur 결과 폴더 | `<CASCADEUR_CASC_OUTPUT_DIR>/` |
| Cascadeur 로컬 생성 스크립트 | `<PROJECT_ROOT>/Local/Scripts/create_animsequence_to_cascadeur_scene.py` |
| Cascadeur add-on 설정 | `Scripts/Cascadeur/setup_cascadeur.bat` |
| Import From UE add-on 구현 | `Scripts/Cascadeur/proto_navi/import_from_ue.py` |

---

## 변경 이력

| 날짜 | 작성자 | 내용 |
|------|--------|------|
| 2026-05-28 | 김재우 / Codex | UE AnimSequence를 Cascadeur 작업 파일로 가져오는 애니메이션용 절차 문서 최초 작성 |
| 2026-05-29 | 김재우 / Codex | `Ho_BasePose_Final_002.casc` 복사본에 UE AnimSequence FBX를 `import_animation()`으로 적용하는 검증 완료 절차로 문서 전면 정리 |
| 2026-05-29 | 김재우 / Codex | Cascadeur 로컬 경로를 공통 문서와 `AGENTS.local.md` 규칙에서 읽도록 정리 |
| 2026-05-29 | 김재우 / Codex | 문서에 포함된 Python 스크립트를 저장소 공유 파일이 아니라 Codex가 생성하는 ignored 로컬 스크립트로 명시 |
| 2026-06-01 | 김재우 / Codex | 파일명 넘버링에 맞춰 제목과 공통 문서 링크를 갱신 |
| 2026-06-01 | 김재우 / Codex | 범용 가이드에 맞게 검증 당시의 GroggyLoop 환경변수와 로그 접두사를 `AnimSeqToCasc` 계열 이름으로 정리 |
