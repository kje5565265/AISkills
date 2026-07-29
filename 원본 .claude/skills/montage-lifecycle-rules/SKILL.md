---
name: montage-lifecycle-rules
description: Proto_NAVI 몽타주 종료·인터럽트 감시 코드 작업 시 로드한다. 트리거 — 사용자가 `Montage_SetEndDelegate`/`Montage_SetBlendingOutDelegate`/`OnMontageEnded`/`OnMontageBlendingOut`/`OnMontageBlendingOutStarted`/`bInterrupted`/`WasInterrupted`/`UNaviAbilityTask_WaitMontage`/`WaitMontage`/`UNaviMontageInstanceWatcher`/`UAbilityTask_PlayMontageAndWait`/`CreatePlayMontageAndWaitProxy`/`bAllowInterruptAfterBlendOut`/`Montage_Stop`/블렌드아웃 시간(blend-out time)/블렌드인(blend-in)/같은 슬롯·그룹 몽타주 전환/크로스블렌드/one montage per group/`StopAllMontagesByGroupName`/애니메이션 팝(base 포즈 tail)/몽타주 종료·블렌드아웃·인터럽트 감시/몽타주 종료 콜백을 언급하거나, 몽타주의 종료를 감시·대기하는 코드(어빌리티 태스크 / 컴포넌트 / BTNode)를 작성·수정하거나, 블렌드아웃 시간이 몽타주 인스턴스의 실제 종료 시점·크로스블렌드·애니메이션 팝에 미치는 영향을 검토할 때 자동 로드한다.
---

# Proto_NAVI 몽타주 종료 감시 규칙

몽타주의 종료/인터럽트를 감시하는 코드는 **재사용 가능한 우리 클래스를 쓰고, 직접 델리게이트를 바인딩하지 않는다.** 직접 바인딩은 "자연 BlendOut 후 tail 인터럽트" 케이스를 놓쳐 상태/태그/scope 누수를 만든다 (아래 §3).

---

## 1. 사용 가이드 — 클래스 선택 (1순위 지침)

새로 몽타주 종료를 감시해야 하면, **직접 짜기 전에** 아래 3개 중 하나를 고른다. 선택 축은 **① 몽타주를 재생까지 하는가 / 감시만 하는가**, **② 어빌리티 컨텍스트인가** 둘이다.

```
이 코드가 몽타주를 "재생"까지 해야 하나? (Play + Section 점프 + Stop 필요)
│
├─ YES (재생+대기를 한 곳에서)
│   └─ 어빌리티 안 → 엔진 UAbilityTask_PlayMontageAndWait
│        ⚠️ 반드시 bAllowInterruptAfterBlendOut = true 로 생성 (§4)
│        (엔진 태스크의 일반 사용법은 별도 가이드, 본 스킬은 이 플래그만 강제)
│
└─ NO (이미 재생 중인 몽타주의 "종료만" 감시)
    ├─ 어빌리티 안 (소유 GA 있음)  → UNaviAbilityTask_WaitMontage
    │     · OnEnded / OnInterrupted / OnCancelled / OnBlendOut 제공
    │     · 외부 GA 캔슬까지 OnCancelled 로 받음
    │     · 팩토리: WaitMontage(OwningAbility, MontageToWait) — 재생은 호출부가 먼저
    │
    └─ 비-어빌리티 (컴포넌트 / BTNode, 소유 GA 없음) → UNaviMontageInstanceWatcher
          · 컴포넌트가 UPROPERTY 로 보유(GC 루팅) + Watch(AnimInstance, Montage)/Stop 생명주기
          · OnEnded / OnInterrupted / OnBlendOut 제공
          · UAbilityTask 를 못 쓰는 컨텍스트 전용 (어빌리티 owner 부재)
```

**핵심 구분**: 우리 두 클래스(`UNaviAbilityTask_WaitMontage` / `UNaviMontageInstanceWatcher`)는 **"이미 재생 중인 몽타주의 종료를 감시"만** 한다 (재생/Stop 안 함). 재생이 한 묶음으로 필요할 때만 엔진 태스크.

- watcher: `Source/Proto_NAVI/Animation/NaviMontageInstanceWatcher.{h,cpp}`
- task: `Source/Proto_NAVI/AbilitySystem/Tasks/NaviAbilityTask_WaitMontage.{h,cpp}`

---

## 2. 안티패턴 — raw 델리게이트 직접 바인딩 금지

다음을 **새로 직접 바인딩하지 말 것**. 발견 시 §1 의 우리 클래스로 유도한다.

- `animInstance->OnMontageEnded.AddDynamic(...)` (전역 multicast — 모든 몽타주 종료에 발동)
- `Montage_SetEndDelegate(...)` / `Montage_SetBlendingOutDelegate(...)` 를 instance-ID 가드 없이 직접 등록

직접 짜야 할 불가피한 사유가 있으면, 본 스킬의 **불변식(§3) + 단일 권위 패턴(§4) + dedup** 을 그대로 구현하고 **인터럽트 경로 PIE 검증(§7)** 을 통과해야 한다.

---

## 3. 불변식 + 결함 패턴 (이 룰이 존재하는 이유)

**불변식**: 종료 통지는 **정확히 1회** 전달돼야 한다 — 한 클래스가 제공하는 종료 delegate 전체(`OnEnded` / `OnInterrupted`, 어빌리티 태스크라면 `OnCancelled` 까지)를 **합쳐서 정확히 1회**. 다음 케이스를 **반드시 포함**한다.

> **false→true tail 인터럽트** — 몽타주가 끝까지 재생되어 *자연 BlendOut* 에 진입(`OnMontageBlendingOut` 이 `bInterrupted=false`)했다가, 그 blend-out tail 도중 다른 몽타주/Stop 에 끊겨 `OnMontageEnded` 가 `bInterrupted=true` 로 도착하는 경로.

이 케이스가 위험한 이유: `bInterrupted` 플래그가 **같은 종료 사건의 다른 단면**을 가리킨다. BlendingOut 의 false = "블렌드아웃을 자연스럽게 시작", Ended 의 true = "그 블렌드아웃이 중도 종료". 콜백별 플래그만 독립 판단하면 (시작=자연 / 완료=인터럽트) 조합에서 **OnInterrupted 도 OnEnded 도 발화 안 됨** → 소비자 정리(태그/scope 제거) 누락.

**엔진도 기본값에서 같은 갭**: `UAbilityTask_PlayMontageAndWait` 는 `bAllowInterruptAfterBlendOut=false`(기본)일 때 `OnMontageEnded(interrupted)` 에서 OnInterrupted 를 쏘지 않는다. Epic 이 이 플래그를 opt-in 수정으로 추가했고, 기본 off 는 backward-compat. → 우리는 소비자를 전부 소유하므로 항상 켠다.

---

## 4. 정전 패턴 — `OnMontageEnded` 단일 권위

`OnMontageEnded` 가 **종료의 단일 권위**다. 거기서 interrupted 면 `OnInterrupted`, 아니면 `OnEnded` 를 쏜다. `OnMontageBlendingOut` 은 **조기 인터럽트 신호 + 정보성 `OnBlendOut`** 용도이되, **중복 발화 차단 가드 필수**.

```cpp
// 아래는 패턴 설명용 의사 코드 — 실제 구현과 다를 수 있다.

// OnMontageEnded — 종료 단일 권위
void OnMontageEnded(Montage, bInterrupted)
{
    // (가드: 같은 인스턴스/몽타주인지 확인)
    if (bInterrupted) { OnInterrupted.Broadcast(); }
    else              { OnEnded.Broadcast(); }
}

// OnMontageBlendingOut — 조기 인터럽트 + 정보성 BlendOut, 중복은 dedup 으로 차단
void OnMontageBlendingOut(Montage, bInterrupted)
{
    if (bInterrupted) { /* dedup 표시 */ OnInterrupted.Broadcast(); /* EndTask/Stop */ }
    else              { OnBlendOut.Broadcast(); }  // 종료 아님 — OnMontageEnded 가 종료 담당
}
```

**dedup 방식 (클래스별로 다름)**:
- `UNaviMontageInstanceWatcher` → **watch serial**. BlendingOut(interrupted) 이 `Stop()` 으로 `_watchSerial` 을 증가시키면, 뒤따르는 `OnMontageEnded` 가 옛 serial 과 불일치로 조기 return.
- `UNaviAbilityTask_WaitMontage` → **플래그 끄기** (엔진 `bAllowInterruptAfterBlendOut` 미러). BlendingOut(interrupted) 이 `_bAllowInterruptAfterBlendOut=false` 로 끄면, `OnMontageEnded(interrupted)` 의 late-interrupt 분기가 통과 안 됨.

둘 다: BlendingOut 인터럽트가 먼저 처리되면 거기서 1회, 안 오면 OnMontageEnded 에서 1회 → **정확히 1회 보장**.

**종료 delegate 소비자의 재진입 주의 (terminal guard)**: 종료 delegate(`OnInterrupted` / `OnCancelled` / `OnEnded`) 소비자가 broadcast 안에서 **동기적으로 몽타주를 stop** 하면, 그 stop 이 다시 montage 종료 콜백(BlendingOut/Ended)을 발화시켜 같은 객체가 종료 delegate 를 **이중 발화**할 수 있다. 특히 `OnCancelled`(어빌리티 외부 캔슬)는 위 serial/플래그 dedup 의 적용을 받지 않는 별도 경로다. 종료 delegate 가 셋 이상이거나 소비자의 동기 stop 가능성이 있으면, **공통 terminal broadcast 가드**(`_bTerminalBroadcasted` 같은 bool 을 어떤 종료 broadcast 직전에든 먼저 세팅하고, montage 콜백이 재진입하면 조기 return)로 `OnEnded` / `OnInterrupted` / `OnCancelled` 전 경로를 1회로 묶는 것이 가장 견고하다.

---

## 5. 엔진 태스크 사용 시 (`UAbilityTask_PlayMontageAndWait`)

재생+대기가 한 묶음으로 필요해 엔진 태스크를 직접 쓸 때는 **`bAllowInterruptAfterBlendOut = true`** 로 생성한다. 이 값이 9번째 인자라 앞 인자들(`Rate`/`StartSection`/`bStopWhenAbilityEnds`/`AnimRootMotionTranslationScale`/`StartTimeSeconds`)을 엔진 기본값으로 명시해야 도달한다.

```cpp
// 아래는 패턴 설명용 의사 코드 — 실제 구현과 다를 수 있다.
CreatePlayMontageAndWaitProxy(
    this, NAME_None, Montage,
    1.0f, NAME_None, true, 1.0f, 0.0f,
    /*bAllowInterruptAfterBlendOut=*/ true);
```

기존 적용 사례: 발도/납도(`NaviGA_Unsheath` / `NaviGA_Sheath`).

---

## 6. 동적 몽타주를 끝에서 hold 시키기 (auto blend-out 비활성)

`CreateSlotAnimationAsDynamicMontage` 로 만든 몽타주를 "끝에서 마지막 포즈를 유지(hold)하고 외부에서 명시적으로 stop 할 때까지 종료하지 않게" 하려면 `bEnableAutoBlendOut = false` 가 필요하다. 두 가지를 지킨다.

- **에셋이 아니라 런타임 인스턴스에 설정** — 동적 몽타주는 `UAnimMontage` 에셋에 `bEnableAutoBlendOut=false` 를 설정해도 반영되지 않는다(조용히 무효). **`Montage_Play` 직후 active 인스턴스에 설정**해야 한다 (엔진 `FAnimMontageInstance::SetSequencerMontagePosition` 의 "we disable auto blend out" 패턴 정합).

```cpp
// 아래는 패턴 설명용 의사 코드 — 실제 구현과 다를 수 있다.
AnimInstance->Montage_Play(DynamicMontage, ...);
if (FAnimMontageInstance* Inst = AnimInstance->GetActiveInstanceForMontage(DynamicMontage))
{
    Inst->bEnableAutoBlendOut = false;   // 끝에서 마지막 포즈 hold, stop 전까지 종료 안 함
}
```

- **hold 된 몽타주는 stop 전까지 종료 delegate 를 안 쏜다** — 이게 종료 감시(§1 의 `WaitMontage` / `MontageInstanceWatcher`)와 직결된다. `bEnableAutoBlendOut=false` 인 몽타주는 끝에 도달해도 `OnMontageEnded` / `OnMontageBlendingOut` 를 발화하지 않으므로, 그 몽타주를 감시하는 종료 watcher 는 **누가 `Montage_Stop`(예: 다른 몽타주의 `bShouldStopAllMontages`) 할 때까지 pending 으로 유지**된다. "종료 통지가 안 온다" 의 한 원인이 "감시 대상이 hold 중인 몽타주" 인 케이스 — watcher 코드를 의심하기 전에 대상 몽타주의 auto blend-out 여부를 먼저 확인한다.

> **함정**: 에셋 설정은 빌드는 통과하나 런타임에 몽타주가 그냥 자연 종료한다. 반드시 §7 PIE 검증으로 "끝에서 hold 되는지 + watcher 가 stop 시점에만 종료를 받는지" 확인.

---

## 7. 검증 의무 (Log-First + 완료 게이트)

몽타주 종료 감시는 임계 경로다. **컴파일 통과만으로 "완료" 금지.**

- **인터럽트 경로 PIE 검증 필수** — false→true tail 케이스를 실제로 재현(몽타주가 자연 blend-out tail 도중 다른 액션에 끊기는 상황)하고 `OnInterrupted` 발화 + 소비자 정리(태그/scope 제거)를 로그로 확인.
- **소비자 영향 분석** — 공유 클래스(`UNaviAbilityTask_WaitMontage` 등)를 수정하면 전 소비자 Grep 전수 + Hero/Enemy 양측 대조 (CLAUDE.md `영향 분석 필수` 연동).
- 디버그 로그는 단일 키워드 + `// TODO: 디버그 로그 — 제거 예정` 규칙(CLAUDE.md) 준수, 검증 후 제거.

---

## 8. 증상 신호 (이 갭을 의심해야 할 때)

- 몽타주를 **blend-out tail 에서 끊었을 때**만 상태/태그/scope 가 안 정리됨 (예: `State.Recoil` 누수). 정상 종료/조기 인터럽트는 멀쩡한데 특정 타이밍만 누수 → false→true tail 의심.
- `OnInterrupted` 핸들러가 가끔만 안 불림.

---

## 9. 자가 검증 체크리스트 (편집 마무리 전 통과)

- [ ] raw `OnMontageEnded.AddDynamic` / `Montage_SetEndDelegate` 를 직접 새로 바인딩하지 않았는가? (§1 우리 클래스 사용)
- [ ] 어빌리티/비-어빌리티 × 재생/감시 축으로 올바른 클래스를 골랐는가? (§1 트리)
- [ ] `OnMontageEnded` 가 interrupted 를 broadcast 하는가? (swallow 금지, §4)
- [ ] BlendingOut/Ended 양쪽 인터럽트의 이중 발화를 막는 dedup(serial / 플래그)이 있는가?
- [ ] 종료 delegate(`OnCancelled` 포함)가 합쳐서 정확히 1회 발화하는가? 소비자가 broadcast 중 몽타주를 stop 해 재진입해도 중복되지 않는가? (공통 terminal 가드)
- [ ] 엔진 `UAbilityTask_PlayMontageAndWait` 사용 시 `bAllowInterruptAfterBlendOut=true` 를 명시했는가?
- [ ] false→true tail 케이스를 PIE 로 검증했는가? (컴파일만으로 완료 금지, §7)
- [ ] (동적 몽타주 hold 시) `bEnableAutoBlendOut=false` 를 에셋이 아니라 `Montage_Play` 직후 인스턴스에 설정했는가? (§6)

---

## 관련

- 케이스 스터디(근거): `docs/ai-infra/dev-history/69-montage-end-watch-interrupt-after-blendout.md`
- 마이그레이션 마스터 플랜: `docs/dev-plans/2026-06-01-montage-instance-watch-migration.md`
- ANS stale 콜백 가드: `docs/develop-history/25-ans-stale-callback-guard.md`

## 범위 밖 — 흔히 같이 의심되는 인접 이슈 (포인터)

본 스킬은 "몽타주 종료 통지 정밀도" 책임이라 아래는 다루지 않지만, 몽타주 관련 버그를 디버깅할 때 라이프사이클과 함께 의심하게 되는 인접 영역이라 포인터만 둔다. 종료 감시 코드가 멀쩡한데 화면 모션이 이상하면 애셋 세팅 쪽을 먼저 보라는 분기 신호.

- **Additive 시퀀스를 Default Slot 에 직접 재생 → base(로코모션)와 additive 합성**: 몽타주가 쓰는 anim seq 가 Local Space Additive 면, Slot 이 anim 의 additive 플래그를 존중해 별도 Apply Additive 노드 없이 base 입력 위에 add 한다 (replace 아님). 누운/리액션 포즈가 로코모션과 섞여 흔들리는 증상의 원인. 종료 감시/Pause/BlendOut 코드는 무죄. UE 5.7 `FAnimInstanceProxy::SlotEvaluatePose` 동작이며 공식 문서 미기재. 상세 — `docs/develop-history/105-additive-sequence-in-default-slot-pitfall.md`

- **blend-out 시간 ↔ 인스턴스 실제 종료 시점 + 같은 슬롯/그룹 전환 크로스블렌드 (반쯤 범위 내)**: blend-out **duration** 은 몽타주 인스턴스가 언제 실제로 사라지는지(=`OnMontageEnded` 발화 시점)를 직접 정하므로 "종료 통지 정밀도"와 직결된다. 핵심 두 엔진 사실 — (1) `Montage_Play` 의 그룹 "one per group" 자동 stop(`StopAllMontagesByGroupName`, 새 몽타주 blend-in 시간)은 이미 stop 진행 중인 몽타주의 blend-out 을 **더 짧을 때만 줄이고 절대 늘리지 않는다**(`FAnimMontageInstance::Stop` else 분기 `if (new < current)`). 즉 앞서 명시 `Montage_Stop(짧은시간)` 을 걸었으면 그 값이 이긴다. (2) 몽타주 blend-in 은 직전 몽타주가 아니라 **슬롯 소스 포즈(base AnimGraph)** 와 블렌드 → 직전 blend-out < 새 blend-in 이면 그 차이 구간이 base 포즈와 섞여 **애니메이션 팝** 발생(예: 브레이스/스윙 → 가드·패리 리액션, `StopActiveBraceMontage(0.05f)` vs 리액션 blend-in). 깨끗한 크로스블렌드 = 직전 blend-out ≥ 새 blend-in. 상세·엔진 라인 인용 — `docs/combat-specs/15-montage-configuration-guide.md` §7 (단일 출처).
