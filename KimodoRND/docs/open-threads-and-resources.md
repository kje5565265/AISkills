# 열린 R&D 스레드 · 리소스 · 사용자 리뷰 (2026-07-06)

> 다음 세션(Claude/Codex)이 바로 이어갈 수 있게 남기는 작업 메모. CLAUDE.md §0 원칙 적용 — 아래 "가설"은 규칙이 아니라 **검증 대상**이다.

## 사용자 리뷰 (2026-07-06) — 3점

### 1. "둥실둥실" 발고정 이슈
- **사용자 의견:** 프롬프트를 잘못 입력해서 애니가 이상하게 나왔을 수도 있다.
- **판정:** **[가설]** — 단정 금지. 내가 앞서 "프롬프트 아님, 발 미끄러짐/스무딩 루트 문제"라고 했지만 이것도 완전 검증된 건 아니다.
- **검증법(Track A 정신):** 프롬프트 변형 vs 발고정을 **병렬 비교**한다.
  - (a) 다른 프롬프트로 재생성 (예: "walks forward with firm, grounded, heavy steps") → 둥실거림이 줄어드나?
  - (b) 같은 클립에 Kimodo `foot_contacts(60,6)`로 발 잠금(후처리/리타겟 발 IK) → 줄어드나?
  - 어느 쪽이 주효한지 데이터로 판정. 둘 다 기여할 수도.

### 2. FBX를 엔진에 직접(프로그래밍) 임포트
- **사용자 의견:** "너가 충분히 할 수 있는 거야." (내 'GUI 임포트만 안전' 결론이 성급했을 가능성 = **[가설], 반증 대상**)
- **내 실측 사실:** `execute_script`로 **동기** 임포트(레거시/Interchange 둘 다) → 크래시(TaskGraph 재진입, RecursionGuard). 이건 사실.
- **하지만:** 동기 대기를 피하는 길(게임스레드 스케줄 / async import 후 폴링 / 커맨드릿 / 다른 API 패턴)이 있을 수 있음. **결론 아님.**
- **힌트 소스 (사용자 허가받음, 참조만·비이식):** Cascadeur→UE FBX 임포트를 이미 자동화한 `AnimAutomation`. 관련 문서(찾아둠):
  - `C:\UE5\AnimAutomation\docs\cascadeur-manual\07-ue5-integration.md`
  - `C:\UE5\AnimAutomation\docs\cascadeur-manual\08-python-scripting.md`
  - `C:\UE5\AnimAutomation\docs\cascadeur-manual\09-python-verified-recipes.md`
  - `C:\UE5\AnimAutomation\docs\cascadeur-use-guides\02-cascadeur-scene-to-ue-animsequence-guide.md`
  - `C:\UE5\AnimAutomation\.claude\skills\ue5-python-editor-scripting\SKILL.md` (+ `references/api-cheatsheet.md`)
  - `C:\UE5\AnimAutomation\docs\cascadeur-rnd-records\external\2026-06-26-locomotion-production-pipeline.md`
- **다음:** 위 문서에서 프로그래밍 FBX 임포트 방법(특히 크래시 회피 스레딩/커맨드릿/API 패턴)을 찾아, UELLMToolkit 브리지 안에서 재현 시도. 성공하면 GUI 수동 단계 제거.

### 3. (참고) GASP 로코모션 시퀀스 폴더 = Track B trajectory 소스
- 경로: `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion`
- 용도: 가드 문서(`docs/kimodo-guard-locomotion-sequence.md`) Track B — GASP root2d trajectory·속도·길이·방향 추출 → Kimodo constraints 입력. (발놀림·골반 자세는 안 씀 — CLAUDE.md §2.)

## 리소스 경로 (한 곳에)

| 항목 | 경로 |
|---|---|
| Cascadeur R&D (참조만·비이식) | `C:\UE5\AnimAutomation` |
| GASP 로코모션 애님 | `C:\UE5\Proto_NAVI\Proto_NAVI\Content\Actors\Heroes\00_Shared\Animations\Locomotion` |
| Kimodo 생성 venv | `Local\venv` (py3.12, torch cu128) — **없음. `Local\requirements-venv.txt`로 생성** |
| FBX 변환 venv(bpy) | `Local\venv311` (py3.11, bpy 5.0) — **없음. `Local\requirements-venv311.txt`로 생성** |
| HF 체크포인트 캐시 | `Local\hf_cache` — **없음. 첫 실행 시 약 16GB 재다운로드**(Kimodo 1GB + Llama-3-8B 텍스트 인코더 15GB). HF 토큰은 `Local\hf_token.md` |
| UE 브리지 | `C:\UE5\Proto_NAVI\Proto_NAVI\Scripts\ue-tool.sh` (UELLMToolkit :3000, 에디터 열려있어야) |
| 과거 산출물 | UE `/Game/_Test/Kimodo/` (RTG_HoBody_first_walk_skinned_Anim 등) |

> **2026-07-29 저장소 정리:** `C:\UE5\AISkills\KimodoRND`로 이전하면서 **문서·`tools/`·requirements만 남기고 리소스는 전부 버렸다.** 버린 것 = HF 캐시 16GB, venv 3종 7GB, `Local\out` 생성 클립 278MB(npz/bvh 574개), 세키로 참조 추출물, 손으로 만든 SOMA 가드 키포즈 `.npy`. 판단 근거는 "셋업은 문서로 재현 가능하고, 생성물은 다시 만들면 된다".
>
> **그래서 아래를 전제로 이어가야 한다:**
> - **Gate 1~3의 산출물 증거는 남아 있지 않다.** 결론은 문서에만 있고 클립으로 재확인할 수 없다. 필요하면 재생성해서 다시 판정한다.
> - **세키로 참조 포즈에서 만든 SOMA 가드 키포즈(`soma_keypose_localrot_ik.npy` 등)는 없다.** 이걸 만든 스크립트도 `tools/`에 남기지 않았으므로, 가드 키포즈 제약을 다시 쓰려면 **키포즈 구축부터 새로 해야 한다.** 이번엔 그 과정을 `tools/`에 스크립트로 남길 것.
> - **재생성 기록이 부실했다:** guard 산출물 27개 폴더 중 `meta.json`이 있던 건 5개뿐이었고, 그 5개조차 **seed가 없었다**(prompt/duration/cfg만). diffusion은 seed 없이 재현되지 않는다. 앞으로는 AGENTS.md "실험 기록 최소 항목"대로 **seed를 포함한 생성 파라미터를 클립과 함께 반드시 남긴다** — 그래야 "클립은 버리고 문서만 남긴다"가 실제로 성립한다.

## 다음 액션 (우선순위, 전부 [가설]→검증)
1. **FBX 프로그래밍 임포트 크랙** (리뷰 2) — AnimAutomation 문서 참조 → GUI 수동 단계 제거.
2. **발고정 원인 규명** (리뷰 1) — 프롬프트 변형 vs foot_contacts 발잠금 병렬 비교.
3. **Gate 2 — 가드 키포즈 제약 생성** — 가드 문서 Track A/B. 오늘은 프롬프트+시드만 썼고, 제약 주입(키포즈·root2d)은 미검증.

## 상세 참조
- 오늘까지 파이프라인 히스토리: `docs/2026-07-06_kimodo-walk-to-UE.md`
- 가드 세트 생성 계획(코덱스): `docs/kimodo-guard-locomotion-sequence.md`
- 문서 지위 원칙: `CLAUDE.md` §0
