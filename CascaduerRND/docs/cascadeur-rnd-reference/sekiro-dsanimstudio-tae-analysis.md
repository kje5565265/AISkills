# Sekiro(DS Anim Studio) 애니메이션 데이터 분석 — Cascadeur R&D 참고 가치 평가

> **R&D 트랙: 공유 (참고 자료)** — 외부(FromSoftware Sekiro) 데이터 구조 분석. 트랙 구분: [docs/cascadeur-rnd-tracks.md](../cascadeur-rnd-tracks.md)
>
> 목적: Sekiro의 애니메이션 리소스(DS Anim Studio로 열람)가 우리 Cascadeur 로코모션 자동화 R&D(트랙 A/B)에 참고가 되는지 판단.
> 작성: 2026-06-30. 출처 = `C:\Program Files (x86)\Steam\steamapps\common\Sekiro` (게임) + DS ANIM STUDIO 4.9.9 (`sekiroTool`).

## 0. 결론 한 줄

Sekiro 데이터는 **"애니를 어떻게 생성하나"(우리 핵심 R&D)에는 도움 안 됨** — 클립은 전부 수작업이고 AI/물리 생성이 아니다. 그러나 **"생성한 클립에 무슨 메타데이터를 붙이고 어떻게 엔진에 통합하나"와 strafe facing/course 처리**에는 **production 검증된 강력한 레퍼런스**다. 단, **실제 애니 에셋(HKX)은 FromSoft 저작권이라 이식 금지** — 학습 대상은 *구조·방법론*이지 *데이터*가 아니다.

## 1. 무엇을 보고 있나 (데이터 구조)

DS Anim Studio는 FromSoft 포맷을 여는 커뮤니티 툴(SoulsFormats / SoulsAssetPipeline / Havok 기반). Sekiro 플레이어 캐릭터(`c0000`)의 애니메이션은 여러 `anibnd.dcx` 번들로 분할되어 있다:

```
/chr/c0000_a000_hi|lo|md.anibnd.dcx   # a000 = 공용/로코모션 (hi/lo/md = LOD)
/chr/c0000_a00x / a05x / a07x / a2xx.anibnd.dcx   # 카테고리별 액션 뱅크
```

각 번들 안의 구성:

- **HKX (`.hkt`)** = Havok 애니메이션 클립(본 트랜스폼 + 루트모션). **순수 모션 데이터.** ← FromSoft IP.
- **TAE (TimeActEvent)** = 각 애니 클립에 붙은 **프레임 동기 이벤트 트랙**. 게임플레이 시맨틱(접지음·캔슬 윈도우·턴 속도·facing 보정·블렌드·additive 레이어 등)이 전부 여기 들어간다. ← **이게 분석 가치의 핵심.**
- **HKS (Havok Behavior, 별도)** = 어떤 애니를 언제 재생·블렌드할지 결정하는 상태머신(컴파일된 Lua). TAE에서 `Hks/Engine Flag`로 참조됨. 이 파일엔 없음(추론).

애니 식별자 = `aXXX_NNNNNN` (뱅크 + ID). ID 범위가 액션 카테고리(idle/walk/run/turn/attack…)를 가른다. 화면에서 `a000_0000xx`(기본 이동)·`0001xx`·`0003xx`·`0004xx` 등으로 묶임.

**핵심 통찰: 모션(HKX)과 의미(TAE)가 분리되어 있다.** 클립은 "그냥 움직임"이고, 로코모션·전투 지능은 TAE 이벤트 + HKS 상태머신이 담는다.

## 2. TAE 이벤트 어휘 (검증: 캐릭터 뱅크 182종)

`Res/TAE.Template.SDT.xml`에서 전체 이벤트 타입 정의를 추출했다(SDT = Sekiro 코드명). 우리 R&D 관점으로 분류:

### (A) 로코모션 · facing · 루트모션 — ★ strafe 난제 직결

| 이벤트 | 의미 | 우리 R&D 연결 |
|---|---|---|
| `[224] SetTurnSpeed(TurnSpeed, IsLockOnCheck)` | 회전 속도, 락온 여부 분기 | course 회전율 제어 |
| `[704] InvokeChrTurnSpeed`, `[706] _ForLock` | 기본/락온 턴 속도 | 〃 |
| `[705] FacingAngleCorrection(CorrectionRate)` | **facing 각도 보정율** | heading↔course 화해 |
| `[781] TurnLowerBody(TurnState)` | **하체만 회전** | **strafe 핵심**(상체 facing 고정, 하체로 방향) |
| `[232] AllowVerticalTorsoAim(상/하 각 제한)` | 상체 조준 허용 범위 | 상체 aim 오버레이 |
| `[238] UsedForLockOnAnims`, `[520~522] LockedOnModule` | 락온 전용 애니 메타 | strafe 세트 태깅 |
| `[236] RootMotionReduction(start, end, type)` | **이벤트 구간 루트모션 감쇠** | pelvis→root bake·루프 seam |
| `[760] SetMovementMultiplier`, `[800] DebugMovementMultiplier` | 이동/카메라턴 거리 배율 | 속도 스케일 |
| `[605] BlendToIdleOrMovementAnim(AnimID, weight)` | idle/이동 애니로 블렌드 | 로코모션 상태 전환 |
| `[601] SetAdditiveAnim(weight start/end)` | additive 애니 레이어 | 상체 오버레이 |
| `[16] Blend`, `[300] ActivateJumpTableEarly` | 블렌드/조기 전환 윈도우 | 루프·전환 마감 |

**FromSoft의 strafe/facing 해법 (실측 기반, §6 디코드로 교정):** 위 이벤트들은 *템플릿에 정의*돼 있으나, **실제 추출 결과 플레이어(c0000)의 a00.tae는 `TurnLowerBody`·`FacingAngleCorrection`·`InvokeChrTurnSpeed`·`RootMotionReduction`을 0회 사용**한다(이들은 적 캐릭터/미사용). 플레이어의 회전·facing은 **`SetTurnSpeed(IsLockOnCheck)` (285개 anim) + `AllowVerticalTorsoAim` (13개) + HKS behavior 블렌딩**으로 처리한다 — 즉 **facing/strafe는 클립에 굽힌 게 아니라 클립 밖(턴속도 파라미터 + 상체 aim + 상태머신)에서 합성**한다. → 우리 트랙 B의 "strafe = 클립에 root rotation 주입" 접근과 반대. 결론은 유지: **heading은 생성 클립에 박지 말고 런타임/레이어로** ([[strafe-vs-moveforward-heading-course-slip]]). 단 메커니즘은 "하체턴 이벤트"가 아니라 "턴속도 + 상체 aim + behavior"다.

### (B) 접지 · 발 — 발 레시피/콘택트 타이밍

| 이벤트 | 의미 |
|---|---|
| `[792] InvokeFootSfxParam_Entity(FootSFXIndex, DummyPolyID)` | 발 SFX = **접지 프레임 마커** |
| `[131] PlaySound_ByDummypoly` | 발 더미폴리 기준 발소리(화면의 반복 이벤트) |
| `[139] InvokeDecalParamID_ByFoot` | 발자국 데칼 타이밍 |
| `[128] PlaySound_CenterBody`, `[130] _PlayerVoice` | 몸 중심/보이스 |

→ 접지 이벤트가 **프레임에 명시**되어 있다. 우리 콘택트 수확(S03)·발 레시피의 "접지 프레임 선정"을 *데이터로 검증*하는 참고. (단 값 자체는 IP.)

### (C) 캔슬/전환 윈도우 — Motion Matching 대체 로직

`[0] JumpTable`은 프레임 구간마다 게임플레이 훅을 건다 — `InvokeAnimCancelStart_R1_R2/L1_L2/Guard/Dodge/Jump/UseItem`, `End If X Queued`, `Disable Turning`, `Flag As Dodging`, `InvokeParriedState` 등 수십 종. = **언제 다음 액션으로 캔슬·전환 가능한지**를 수작업으로 태깅한 것. **우리가 Motion Matching에 기대하는 전환 판단을, Sekiro는 TAE 캔슬 윈도우 + HKS로 명시 제어**한다.

### (D) 본/무기/secondary — 마감 관련

`[770] ChangeBonePos`·`[771] FixBone`(런타임 본 보정), `[606] InvokeJiggleModifier`(secondary/jiggle), `[607] Facial Additive`, `[710] HideEquippedWeapon`·`[712] InvokeWeaponShealthFlags`·`[715] OverrideWeaponModelLocation`(무기 위치/검집).

→ 우리 트랙 A의 head/neck 고정·rhythmB·검집 처리·팔검 IK와 같은 "마감 레이어" 항목들이 production에선 이벤트로 명시됨.

## 3. 판단 — 무엇이 도움되고 무엇이 안 되나

**도움 됨 (구조·방법론):**
1. **메타데이터 스키마 체크리스트.** 우리가 생성 클립을 UE에 통합할 때 붙여야 할 per-frame 메타데이터의 production 검증 목록: 접지 마커 / 턴 속도 / facing 보정 / 루트모션 감쇠 / 블렌드·캔슬 윈도우 / additive 레이어. rich-pose 메타데이터 설계의 레퍼런스.
2. **strafe facing/course 분리의 production 해법.** 클립에 root 회전을 굽지 않고 하체턴+facing보정+상체 additive로 푼다 → 우리 미해결 strafe 난제의 유력한 방향 전환 근거.
3. **모션 vs 의미 분리 아키텍처.** "클립은 dumb, 지능은 이벤트/상태머신" — 우리도 생성(클립)과 통합(메타/전환)을 분리해 사고하면 좋다.
4. **로코모션 세트 구성 참고.** 카테고리별 anibnd 분할·ID 범위 네이밍 = 대량 세트 조직 방식 참고(트랙 B 카탈로그).

**도움 안 됨 / 한계:**
1. **생성 문제엔 무관.** Sekiro 클립은 100% 수작업(모캡+애니메이터). AI 인비트윈·AutoPhysics 같은 *생성* 기법은 없다 — 우리 핵심 R&D(트랙 A/B 생성)는 여기서 못 배운다.
2. **실제 모션 데이터는 IP.** HKX 클립·구체 파라미터 값을 Proto_NAVI에 이식하면 저작권 침해. 학습 대상은 *구조/방법론*뿐.
3. **HKS 상태머신은 없음.** 실제 로코모션 블렌딩 로직(어떤 애니를 언제)은 컴파일된 Havok behavior라 이 파일들로는 안 보임(추론만).
4. **엔진 종속.** 30fps 고정·c0000 스켈레톤·FromSoft 엔진 전용 더미폴리/플래그 체계.

## 4. 실행 가능한 R&D 테이크아웃

- **트랙 B (strafe 난제):** "root에 heading 주입" 접근을 재고. Sekiro식 **하체턴 + 상체 facing 보정 + additive aim** 레이어 모델을 Cascadeur/UE에서 재현 가능한지 검토. (참고: [[strafe-vs-moveforward-heading-course-slip]], heading-control-point 실험.)
- **트랙 A·B 공통 (UE 통합):** 생성 클립에 붙일 **메타데이터 스키마**를 위 (A)~(D) 목록 기준으로 정의. 특히 접지 마커·루트모션 감쇠·블렌드 윈도우는 UE Motion Matching/Pose Search 정합에 직접 쓰임.
- **루프/전환:** Sekiro 캔슬 윈도우(JumpTable) = 우리 L1 전환 에셋·루프 seam 태깅의 개념 모델.

## 4-B. 실측 추출 결과 (TAE 디코드)

`c0000.anibnd.dcx`를 직접 디코드해 실제 데이터를 뽑았다(방법: dotnet + 툴의 `SoulsFormats`/`SoulsAssetPipeline.dll`로 DCX/Oodle 해제 → BND4 → SDT TAE 파싱. 디코더 = `Local/SekiroAnalysis/`, gitignore). **이벤트 타입·프레임 타이밍만 추출, 모션 데이터(HKX)는 미추출 — IP 경계 준수.**

- 규모: 65개 TAE / **2209 anim / 70,410 이벤트 / 84종 이벤트 타입**. `a00.tae` = 939 anim(플레이어 공용·이동 코어).

**이벤트 빈도 상위 (= FromSoft가 가장 많이 다는 주석):**

| 횟수 | 이벤트 | 의미 |
|---|---|---|
| 21,148 | `[0] JumpTable` | 캔슬/상태 훅 (압도적 1위 — 모든 클립이 다수 보유) |
| 11,177 / 10,849 | `AddSpEffect` / `PlaySound_CenterBody` | 효과/사운드 |
| 1,242 + 1,163 | `InvokeFootSfxParam` + `PlaySound_ByDummypoly` | **발 접지 마커** |
| 755 / 268 | `SetTurnSpeed` / `BlendToIdleOrMovementAnim` | 턴 속도 / 이동 블렌드 |

→ 주석의 핵심은 **① 캔슬 윈도우(JumpTable) ② 접지 타이밍 ③ 턴 속도**. 우리가 생성 클립에 붙일 메타 우선순위와 정확히 일치.

**발 접지 cadence 실측 (★ 자동화 직접 참고):** 연속 이동 클립의 접지 프레임 예 —

- `id=40200` (138f): 접지 @ **3, 20, 33, 49, 63, 83, 106, 124** → 스텝 간격 ~13–23f.
- `id=110/111/112`: @ 3, (3), 10, ~30, ~50, ~70 → ~20f 간격.

= **30fps에서 ~15–20f/스텝.** 우리 GASP 분석(Walk 30f/cycle = 15f/step)과 **같은 대역** — 생성 보행의 cadence/무미끄러짐 게이트 교차검증 레퍼런스(S05).

**교정된 facing 사실:** 플레이어 a00.tae는 `TurnLowerBody`·`FacingAngleCorrection`·`RootMotionReduction`·`InvokeChrTurnSpeed`·`SetAdditiveAnim`·`UsedForLockOnAnims`를 **0회** 사용. 회전·facing은 `SetTurnSpeed`(285) + `AllowVerticalTorsoAim`(13) + HKS로 처리. → strafe facing은 **클립이 아니라 런타임 합성**(§2-A 교정).

## 5. 더 파고들 여지 (원하면)

- ~~TAE 이벤트 시퀀스 추출~~ → **완료(§4-B).** 디코더 `Local/SekiroAnalysis/`. 산출 = `out/tae_anims.json`(전 anim 이벤트), `out/event_type_histogram.json`.
- **HKX 루트모션 샘플링(미실행, 중간 작업량):** `SoulsAssetPipeline`의 `SplineCompressedAnimation.ReadSplCmpAnimBytesAndSampleToUncomp(...)`로 클립을 언컴프레스 샘플 가능 → 클립별 **루트 전진거리(stride)·속도**를 뽑아 우리 GASP stride(214cm/cycle 등)와 정량 비교. ⚠️ 단 이건 *모션 데이터 추출*이라, **stride 길이·cadence 같은 집계 수치만 도출하고 본 트랜스폼 곡선은 저장/이식하지 않는다**(IP 경계).
- 애니 ID↔액션 카테고리: a00.tae(공용) / a10(?) / a50(213개) / a70~79(무기별) / a1xx(이동?) / a2xx(전투) 로 뱅크 분할 확인. `Res/UxmDict/SDT.txt`로 정밀 매핑 가능.
- 원칙: **구조/이벤트/집계 수치만 기록, 모션 곡선 값은 이식 금지**(IP 경계).
