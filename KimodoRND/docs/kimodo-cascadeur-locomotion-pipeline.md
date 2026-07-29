# Kimodo + Cascadeur 가드 로코모션 제작 — 연속 전략 (2026-07-13)

> 이 문서는 이번 R&D 세션(2026-07-07 ~ 07-13)에서 **실측으로 확정된 것**을 근거로, 앞으로 Kimodo와 Cascadeur를 **어떻게 나눠 써서** 가드 로코모션을 생산할지 정리한다.
> CLAUDE.md §0 준수 — `[검증됨]`은 실측, `[가설]`은 아직 검증 안 된 기본 가정(명령 아님). 최종 심판은 실측이다.
> **이 문서는 `docs/kimodo-guard-locomotion-sequence.md`의 핵심 전제(풀바디 키포즈 제약 = Track B)를 부분적으로 대체한다.** 그 문서가 세운 "제약을 강하게 걸수록 가드가 유지된다"는 가설은 이번 세션에 **데이터로 반증**됐다(§2). 옛 문서는 히스토리로 남기되, 생성 방식은 이 문서를 따른다.

---

## TL;DR (한 줄 결론)

**Kimodo = 설계·블록아웃·레퍼런스(가드 스탠스 + 발놀림 느낌). Cascadeur = 생산(루프·접지·정밀·아트연출). UE = Motion Matching 조립.**
Kimodo의 ROI는 "Cascadeur를 없애는 것"이 아니라 **"블록아웃/레퍼런스 단계를 몇 시간→몇 분으로 줄이는 것"**이다. 이 판단이 이번 세션 전체의 결론이다.

---

## 1. 이번 세션에서 실측으로 확정된 것 (사실 목록)

| # | 실측 사실 | 근거 |
|---|---|---|
| 1 | **강제 제약(풀바디 키포즈 weight↑ + 조밀 키프레임 + IK)은 떨림을 유발한다.** 손·발 프레임당 이동 강제 0.016~0.020 vs 무제약 0.001~0.005 (**10배 악화**). | `kimodo-what-works` 메모, scratchpad/eval_*.py |
| 2 | **프롬프트만으로 가드 스탠스·방향 로코모션이 나온다.** 양손 chudan/한손 런지 자세 O, 전/후/좌/우 이동하며 가드 유지 O. | 산출물 guard/{free,loco,katana,fence}, dirset/{back,left,right} |
| 3 | **Kimodo는 "샤프한 게임식 공격"을 못 만든다.** 찌르기 전방버스트 미약(peak 0.01~0.06), 루프 안 됨(시작-끝 pose 차 6~19). 디퓨전 특성상 부드러움. | scratchpad/eval_katana, eval_shinobi |
| 4 | **연속 접지 루프 걷기는 스켈레톤 단에서 안 된다.** 한 스텝을 타일링하면 이음새 발떨림·바닥 관통·미끄러짐 발생. Foot-lock 재경로화는 다리가 허우적댐. | fence_walk_loop 타일링 실패, build_loop2 실패 |
| 5 | **프롬프트는 물리적 동작 서술이 통한다. 게임 맥락·추상 표현은 실패**(손 벌어짐 gap 1.4~2.1). | §5 프롬프트 표 |
| 6 | **맨몸 스켈레톤 양손-전방 자세는 권총처럼 보일 수 있다 → UE에서 카타나 메시 붙이면 해소.** | 사용자 리뷰 "03은 총 든 느낌" |
| 7 | **SOMA→Ho 리타겟 파이프라인은 이미 동작한다**(걷기 1클립 Ho MetaHuman 바디에 얹음, 루트모션 ON). 단 발미끄러짐(foot_contacts 미사용) 남음. | `2026-07-06_kimodo-walk-to-UE.md` |
| 8 | **몸통·루트·스파인을 네이티브(Kimodo 생성물)로 두면 뒤틀림이 원천 차단된다**(eyes·shoulder 항상 >0). 편집은 팔·다리 말단만 IK로. | `kimodo-keypose-retarget` 메모 |
| 9 | **강체 yaw 회전(클립 통째로 돌리기)은 컨벤션-프리 방향 재지정**으로 발놀림을 안 건드려 안전하다. | rigid_fwd.py, fence_fwd_rigid |

> 요약: **Kimodo에 정밀 포즈를 강제하는 것은 오용이다.** 프롬프트로 뽑고, 안 되는 말단만 가볍게 손보고, 나머지는 하류(Cascadeur/UE)로 넘긴다.

---

## 2. 옛 계획 대비 무엇이 바뀌었나 (Track B 반증)

`kimodo-guard-locomotion-sequence.md`는 다음을 전제했다:
- **가정:** 프롬프트만으로는 가드가 풀리므로, **frame 0/mid/end에 풀바디 가드 키포즈 제약**을 걸어야 스탠스가 유지된다.
- **가정:** GASP root2d trajectory를 제약으로 넣어 방향/속도를 통제한다.

이번 세션 실측 결과:
- **키포즈 제약 = 오히려 떨림·뒤틀림 유발**(실측 #1). 제약 weight를 올릴수록 결과가 억지스러워졌다. → **Track A(프롬프트 중심)가 Track B(강제약)를 이겼다.** 이는 옛 문서 §11 "베이스라인 비교 판정" 표의 *"Track A가 더 좋음 → 제약을 약화"* 경로에 정확히 해당한다.
- **방향 통제 = root2d 제약 대신 (a) 프롬프트 방향어 + (b) 생성 후 강체 yaw 회전**이 더 안전(실측 #9). GASP trajectory 주입은 이번 R&D 범위에서 이득이 확인되지 않았다.

**교훈:** 옛 문서의 "제약이 품질을 올린다"는 것은 검증 전 [가설]이었고, 데이터가 반대로 나왔다. 문서에 맞추려 하지 않고 데이터를 따른다(§0).

---

## 3. 역할 분담 (검증된 분업) — 이 R&D의 본체

### 3.1 Kimodo가 하는 일 = 설계 / 블록아웃 / 레퍼런스

- **가드 스탠스 베이스 포즈 생성** — 하체·골반까지 바뀐 풀바디 가드 자세(오버레이로 불가능했던 바로 그것). 프롬프트로 chudan/런지/크라우치 스탠스가 나온다.
- **방향별 발놀림 "느낌"의 블록아웃** — 전/후/좌/우 이동하며 가드 유지되는 러프 클립. 타이밍·보폭·무게이동의 **초안**.
- **레퍼런스 영상 대체** — 애니메이터가 참고할 "가드로 이렇게 움직인다"의 3D 참조. 몇 분 만에 8방향 초안이 나오는 게 핵심 가치.

**Kimodo가 못 하는 것(하류로):** 정밀 접지 루프, 샤프한 공격, 프레임 단위 아트 연출, 세트 내 케이던스 정합.

### 3.2 Cascadeur가 하는 일 = 생산 / 클린업 / 아트

- **연속 접지 루프 완성** — Kimodo가 못 만든 3사이클 스테디 루프(실측 #4). 발 접지·무게감·바운스를 물리로 잡는다(AutoPhysics = Cascadeur R&D Track B).
- **카타나 상체 정밀화** — 무기 그립·칼끝 방향·상체 아트 방향(세키로류 하드코어). 하이브리드의 상체 담당.
- **세트 정합** — 공통 주기 30f·위상·속도(~80cm/s)에 맞춰 클립들을 같은 세트로 정렬.
- **샤프한 공격** — Kimodo가 원천적으로 못 하는 스냅/버스트(실측 #3).

### 3.3 UE가 하는 일 = 조립

- **Motion Matching** — 정합된 세트를 실시간 블렌딩(GASP는 엔진, 발놀림 생성기가 아님 — CLAUDE.md §1).
- **Foot IK / foot-lock** — 남은 발미끄러짐을 런타임에 흡수(실측 #7의 미해결 부분). Kimodo `foot_contacts(N,6)`를 접지 힌트로 활용 가능.
- **카타나 메시** — 맨몸 총↔칼 모호성 해소(실측 #6).

---

## 4. Cascadeur 타겟 세트와의 정합 (어디에 꽂히나)

Cascadeur R&D의 가드 타겟은 명확하다(`AnimAutomation/.../2026-06-25-cbt-locomotion-target-asset-sheet.md`):

- **Guard = 220 클립, Walk 폴더(이동)만, 게이트 전환 제외**(Run/Sprint 없음).
- **스탠스는 독립 생산** — GASP/Neutral 클립을 변형해 가드를 만들지 않는다. 각 스탠스가 **자기 베이스 포즈에서 자기 전방 Walk Loop를 1순위 게이트로** 갖는다.
- **L0 = Loop(35)** = 모든 패밀리의 수확원. **1순위 = `Cbt_Walk_Loop_F`(전방 걷기 루프) = 베이스 포즈 검증 게이트.** 이게 viewport 통과 전엔 다른 방향/패밀리 양산 금지.
- **공통 주기 Walk 30f**, 8방향(F/B/LL/LR/RL/RR + 사선).

**→ Kimodo가 꽂히는 지점 = 정확히 이 "가드 베이스 포즈 + L0 Loop 블록아웃"이다.**
Cascadeur 파이프라인이 요구하는 첫 산출물이 "가드 스탠스 베이스 포즈"와 "전방 Walk Loop"인데, 이 둘이 바로 Kimodo가 프롬프트만으로 잘 뽑는 것(실측 #2). Kimodo가 **베이스 포즈와 8방향 Loop의 블록아웃/레퍼런스**를 대고, Cascadeur S02 파이프라인이 그걸 검증된 루프로 완성 → L1(Start/Stop/Turn/전환)로 fan-out. **스탠스 간 데이터 의존 엣지가 없다는 Cascadeur 원칙과도 충돌하지 않는다** — Kimodo 산출물은 "가드 스탠스 자체의 베이스/레퍼런스"이지 다른 스탠스에서 파생한 게 아니기 때문.

---

## 5. 검증된 프롬프트 (그대로 재사용)

| 용도 | 프롬프트 | 결과 |
|---|---|---|
| 양손 카타나 가드(chudan) | `A samurai grips a katana with both hands and holds it forward at chest level pointing at an enemy, feet wide apart, knees bent, staying motionless and ready` | gap 20~21cm, 안 뒤집힘 |
| 칼끝 전방 뻗음(총 아닌 칼로 읽힘) | `...arms extended straight out in front, the long blade reaching far forward...` | extend O |
| 방향 로코모션 | `A martial artist in a low wide guard stance with both hands raised together in front + [moves forward / steps backward / sidesteps to the left / ...]` | 방향별 이동 O, 가드 유지 |
| 낮은 런지 전진 | `fence en-garde advance` 계열 | 완벽한 낮은 가드 gait (단 한 스텝) |

**원칙(실측 #5):** 물리적 동작 서술 O. 게임 맥락("Sekiro-style...")·추상어 X. `boxing/attacking/dodging/weapon` 같은 단어는 액션 클립으로 변질시킴.

---

## 6. 이미 만든 산출물 (재사용 가능)

`Local/out/guard/` 아래:
- **`lunge/breathe/deep_flat3.npz`** — 최종 가드 아이들: 평발(뒤꿈치+발가락 접지), 오른발 toe-out, 규칙적 호흡, 곧은 상체. 하이브리드 하체 후보.
- **`walk2/fence/fence_01.npz`** — 완벽한 가드 걷기 gait(단, 한 스텝). 발놀림 레퍼런스 최고 품질.
- **`fence_low/fence_fwd_rigid.npz`** — fence_01을 강체 yaw로 정방향(+Z)에 정렬(한 스텝).
- **`dirset/{back,left,right}/*.npz`** — 방향별 스텝(back=강한 후진, left/right=낮은 스트레이프).

> ⚠️ `fence_walk_loop.npz`(타일링본)은 이음새 발떨림이 있어 **폐기 후보** — 연속 루프는 Cascadeur/UE 담당(실측 #4).

---

## 7. Gate-5 ROI 정직한 판단 (채택 여부의 본질)

CLAUDE.md §3 Gate 5 = "날 산출물을 게임 아트에 맞추는 후처리 비용이 GASP 유도/수작업보다 싼가."

**정직한 현재 판단 `[가설, 부분 검증]`:**
- Kimodo는 **후처리를 없애지 못한다.** 날 산출물은 루프·접지·아트가 다 부족해 Cascadeur 단계가 그대로 필요하다.
- 그러나 Kimodo는 **블록아웃/레퍼런스 단계를 크게 줄인다.** "가드로 8방향 어떻게 움직이나"를 몇 분 만에 3D로 얻는다. 이건 GASP 유도(소스 미스매치로 애초에 가드 발놀림이 안 나옴 — CLAUDE.md §1)나 순수 수작업 블록아웃보다 싸다.
- **따라서 채택 근거는 "생성기 대체"가 아니라 "레퍼런스/블록아웃 가속"이다.** Cascadeur 생산 파이프라인의 **1순위 게이트(가드 베이스 포즈 + 전방 Loop)의 착수 비용**을 낮추는 도구로서 값한다.

**아직 미검증(다음 게이트):** Kimodo 블록아웃 → Cascadeur 완성의 실제 시간이 순수 Cascadeur 대비 정말 싼지 **정량 측정 안 됨.** 이걸 재기 전엔 "대량생산 채택"을 확정하지 않는다.

---

## 8. 다음 액션 (우선순위)

1. **[1순위] 파일럿 1클립 왕복 측정** — `deep_flat3`(가드 아이들) 또는 `fence_01`(걷기)을 실제로 Cascadeur에 넣어 **전방 Walk Loop 하나를 완성**해 보고, 착수~viewport 통과까지 시간을 잰다. 이게 Gate-5 정량화의 최소 단위이자 Cascadeur 타겟 시트의 **1순위 게이트(`Cbt_Walk_Loop_F`)** 와 정확히 겹친다.
2. **[2순위] 하이브리드 상하체 조립 검증** — Cascadeur 카타나 상체 + Kimodo 가드 하체(`deep_flat3`)를 UE에서 합쳐 오버레이로 불가능했던 "가드 하체"가 실제로 서는지 확인.
3. **[3순위] 방향 세트 정렬** — `dirset` 각 클립을 강체 yaw로 깨끗한 기본 방향(F/B/LL/LR...)에 정렬(실측 #9) → Cascadeur L0 Loop 블록아웃 8종 레퍼런스로 납품.
4. **[대기] Ho 리타겟·MM 조립** — 위가 통과하면 SOMA→Ho 리타겟(이미 동작, 실측 #7) 후 UE Motion Matching + Foot IK. 사용자 확인 전 착수 금지.

---

## 9. 열린 리스크 / 미해결

- **케이던스 정합(CLAUDE.md §5-3, #1 통합 리스크):** Kimodo 블록아웃은 시드마다 타이밍 제각각 → 30f 공통 주기·위상은 Cascadeur가 맞춰야 함. Kimodo 단에서 자동 만족 안 됨(검증됨).
- **발미끄러짐:** Kimodo `foot_contacts` 미활용 상태. Cascadeur 접지 or UE Foot IK로 해소 예정(미검증).
- **라이선스:** SOMA 변형만 사용(상용 OK). SMPL-X 비상용은 배제 유지(`kimodo-license-gate`).
- **Gate-5 정량화 미완:** §7 — 파일럿 측정(다음 액션 1)으로 채운다.

---

## 참고

- 이번 세션 능력 경계·프롬프트: 메모 `kimodo-what-works`, `kimodo-keypose-retarget`, `feedback-look-and-verify`
- UE 리타겟 파이프라인 히스토리: `docs/2026-07-06_kimodo-walk-to-UE.md`
- 옛 생성 계획(부분 대체됨): `docs/kimodo-guard-locomotion-sequence.md`
- Cascadeur 가드 타겟 세트: `C:/UE5/AnimAutomation/docs/combat-specs/2026-06-25-cbt-locomotion-target-asset-sheet.md`
- Cascadeur 후처리·UE 통합(참조만): `C:/UE5/AnimAutomation/docs/cascadeur-manual/06-mocap-cleanup-retargeting.md`, `07-ue5-integration.md`
