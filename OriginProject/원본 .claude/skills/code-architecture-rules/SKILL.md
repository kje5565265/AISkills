---
name: code-architecture-rules
description: Proto_NAVI 코드 작성/수정 시 항상 적용하는 베이스라인 — 책임 경계, 다형성, 인터페이스 분리 (SOLID + 게임 도메인 보정) + 변경 안전 절차. 트리거 — 새 클래스/컴포넌트/인터페이스/ANS/Notify/BTService/BTDecorator/GA/GE 작성 / 기존 코드 수정 / 공용 부모 클래스 작업 / Hero·Enemy 양측 영향 코드 / Cast / virtual / override 작업 / 인터페이스 메서드 추가 / 상태·태그·플래그 추가·삭제 / 조건문으로 보호 로직 추가 / 사양서·dev-plan 작성 / 리팩터링·인접 코드 정리 유혹.
---

# code-architecture-rules

CLAUDE.md 의 마이크로 룰 (네이밍 / TObjectPtr / 패키징 안전성 / 빌드 절차) 만으로는 못 막는 **매크로 안티패턴** (책임 경계 / 다형성 / 인터페이스 분리) 을 사전·사후 양 방향으로 차단한다.

- **Part A (사전형)**: 새 코드 작성 시 처음부터 구조를 잡기 위한 원칙
- **Part B (사후형)**: 기존 코드 수정 시 변경 안전 절차 (구 `change-safety` 흡수)
- **Part C**: A vs B 충돌 시 발동 시점 룰

## 0. CLAUDE.md 와의 분담

이 스킬은 **구조** (responsibility / dependency / polymorphism) 만 다룬다.

- **마이크로 룰** (네이밍 / TObjectPtr / UPROPERTY / 패키징 안전성 / 헤더 순서) = `CLAUDE.md` 단일 출처 (빌드/라이브 코딩 절차는 `build-procedure` 스킬)
- **매크로 룰** (책임 분배 / 의존 방향 / 다형성 / 인터페이스 분리 / 변경 안전 절차) = 본 스킬

---

## Part A — 코드 작성 베이스라인 (사전형)

### 원칙 1. 다형성 + 의존 역전 (SOLID: O + D + L)

**룰**: 발신자는 수신자의 구체 자식 타입 대신 공통 부모 또는 인터페이스에 의존한다. 자식이 늘면 분기 코드를 늘리는 게 아니라 자식이 부모 메서드를 override 한다.

**위반 신호**:
- 같은 함수/블록 안에서 `Cast<자식A>` + `Cast<자식B>` 가 같이 나옴
- `if (IsA<X>()) ... else if (IsA<Y>())` 패턴
- 한 함수가 자식 타입별로 다른 처리

**해결 절차**:
1. 공통 부모 찾기 (`ANaviPlayableCharacter` / `ANaviCharacter` / 인터페이스)
2. 부모에 virtual 메서드 추가 — 의미 있는 신호 이름 (`OnComboCancelWindowOpened` 처럼)
3. 자식이 각자 override

**Liskov 보강**: override 시 부모 계약 (사이드이펙트 / 예외 조건 / 반환값 의미) 유지. 부모 의도와 다른 동작이면 별도 메서드.

**사례 — ANS_ComboCancel** (commit `5499af01a`):

리팩터 전 (5겹 위반):
```cpp
ANaviEnemyCharacter* enemy = Cast<ANaviEnemyCharacter>(owner);
if (!Animation->GetName().Contains(TEXT("ParrySuccess"))) return;
UAbilitySystemComponent* asc = enemy->GetAbilitySystemComponent();
if (!asc->HasMatchingGameplayTag(Ability_Reaction_ParrySuccess)) return;
ANaviAIController* aiController = Cast<ANaviAIController>(enemy->GetController());
UBlackboardComponent* bb = aiController->GetBlackboardComponent();
bb->SetValueAsBool(BB_JustParried, true);
```

리팩터 후:
```cpp
if (ANaviPlayableCharacter* playableCharacter = Cast<ANaviPlayableCharacter>(owner))
{
    playableCharacter->OnComboCancelWindowOpened(Animation);
}
```

→ Cast 1번 (공통 부모) + virtual 위임. 자식별 정책은 자식이 알아서.

### 원칙 2. 책임 경계 + 합성 우선 (SOLID: S + Composition over Inheritance)

**룰**: 한 클래스는 한 도메인의 책임만 갖는다. 새 책임이 추가되면 새 클래스 (보통 `UActorComponent`) 로 분리한다. 분리 방식은 상속보다 합성 우선.

**4축 분해 — 기능 설계 시 다음 4 역할 식별**:
1. 신호 발신자 (누가 트리거)
2. 신호 수신자 (누가 받음)
3. 상태 소유자 (Gameplay Tag / 플래그 Add/Remove 책임)
4. 표시 소유자 (VFX / UI / 사운드 책임)

**위반 신호**:
- 캐릭터 본체 (NaviCharacter / NaviHero / NaviEnemyCharacter) 에 VFX / UI / 타이머 / 머티리얼 동적 인스턴스 코드가 직접 들어감
- 발신자 (ANS / Notify / Service) 가 수신자의 상태 태그를 직접 Add/Remove
- 한 클래스가 도메인 2개 이상 알아야 동작

**해결**:
- 표시·이펙트·타이머 → 전용 `UActorComponent` 분리
- 상태 태그 Add/Remove → 상태를 *겪는 주체* 또는 그 주체의 전용 컴포넌트가 소유
- 발신자는 신호만, 수신자가 정책 결정

**제네릭 레이어 책임 경계 — 자가 검증 5항목**:

재사용 ANS/Component/Interface 구현부/Base 클래스/공유 Subsystem/유틸리티 함수/Static Helper/공용 BTService/BTDecorator/공용 GA/GE 는 자기 책임 밖의 구체 캐릭터·AIController·Blackboard·GAS 내부 정책에 직접 접근하지 않는다.

1. 이 접근이 파일명/주석/사양에 드러난 1차 책임인가?
2. 다른 도메인에서 호출/부착될 때 무의미한 부작용을 만들지 않는가?
3. 새 상태 플래그·태그를 세팅했다면 제거 경로까지 확인했는가?
4. Hero / Enemy 양쪽 영향이 있으면 양측 구현을 대조했는가?
5. 시스템 A 의 입력을 시스템 B 의 출력으로 변환하는 코드라면, 변환 책임을 가진 전용 위치에 있는가?

**적용 대상 8 카테고리** (상세 — `docs/ai-infra/generic-layer-responsibility-guide.md`):
애니메이션 Notify (`ANS_*`, `AnimNotify_*`) / 공용 Component (Hero/Enemy 양쪽 부착) / Interface 구현부 / Base 클래스 / 공유 Subsystem·Manager / 유틸리티 함수·Static Helper / 제네릭 BTService·BTDecorator / 공유 GameplayAbility·GameplayEffect

**예외 기준**: 파일이 이름·주석·사양·부착 대상 기준으로 특정 도메인 전용 / 구체 타입 접근이 그 파일의 1차 책임 수행에 필요 / 재사용 공용 레이어에 캐릭터별 정책 숨겨 넣는 형태 아님 — 모두 만족 시 구체 타입 접근 허용.

**사례 A — 위험공격 경고 VFX** (DH 87):

리팩터 전:
- `ANS_TelegraphAttack` 이 타겟 ASC 에 `State.Combat.Peril` 직접 Add
- `NaviCharacter` 가 VFX 컴포넌트 + 머티리얼 MID + Niagara + 타이머 모두 보유

리팩터 후:
```cpp
// ANS_TelegraphAttack — 신호만
DispatchTelegraphStart(Target, Payload);

// NaviHero / NaviEnemyCharacter — 수신
void OnIncomingAttackTelegraphStart(const FNaviTelegraphPayload& Payload)
{
    PerilWarningVFXComponent->RequestPerilWarning(Payload);
}

// UNaviPerilWarningVFXComponent — 상태 + 표시 소유
void RequestPerilWarning(const FNaviTelegraphPayload& Payload)
{
    // State.Combat.Peril Add (자기 자신에게)
    // VFX 생성 / 표시
    // auto-clear 타이머
}
```

**사례 B — ANS_ComboCancel 보스 반격 트리거 6줄 삽입** (2026-05-13 발견, 본 가이드 입구 사례):

`UANS_ComboCancel::NotifyBegin` 안에 보스 패리 반격 트리거를 Enemy 구체 타입 / AIController / Blackboard 키 / GAS 태그 직접 참조로 끼워 넣음 → `ANS_ComboCancel` 의 1차 책임 (콤보 캔슬 윈도우 개방) 과 무관한 AI 반격 정책. 4개 규칙 (책임 경계 / 단일 책임 / surgical / 책임 레이어 선결정) 모두 위반. 권장 리팩터 — 전용 Notify 신설 (`ANS_ParryCounterWindow`) 또는 인터페이스 이벤트 위임.

### 원칙 3. 인터페이스 슬림 (SOLID: I)

**룰**: 인터페이스는 클라이언트가 실제로 사용하는 메서드만 포함한다. 일부 구현체에만 의미 있는 메서드는 별도 인터페이스로 분리.

**위반 신호 (자기 고백형)**:
- 인터페이스에 `virtual void Foo() {}` 빈 default body
- 주석에 "특정 자식에서만 override" 명시
- 메서드 수 20+ 개

**해결**:
- 도메인별로 작은 인터페이스 분리 (`IWeaponHolder`, `IMontageOccupant`, `ITelegraphReceiver` 등)
- 구현체가 implement 하는 인터페이스 목록 = 그 구현체의 능력 명시

**핫패스 예외**: Tick / 매 프레임 호출 인터페이스는 `Cast` + `Execute_X()` 비용 회피를 위해 통합 인터페이스 + 빈 메서드 허용 가능.

**사례 — INaviAnimationInterface** (현재 코드):

위반 증거 (자기 고백):
```cpp
// 발도 시스템 (기본 빈 구현, ANaviHero에서 override)  ← 작성자가 위반 인정
virtual void AttachWeaponToRightHand() {}
virtual void AttachWeaponToBody() {}
virtual void AttachScabbardToLeftHand() {}
virtual void DetachScabbardToBody() {}
virtual void ForceResetScabbard() {}
virtual void SetSwordAlignmentAlpha(float Alpha) {}
```

= Enemy 입장에선 6개 메서드가 데드 인터페이스. 권장 분리 방향:
- `IWeaponHolder` (Hero 전용 발도/검집)
- `IMontageOccupant` (Movable 콜백)
- `INaviAnimationInterface` (양쪽 공통 anim 윈도우)

### UE 가이드 1. BP vs C++ 분업

- **C++** = 성능 크리티컬, 코어 게임 로직, 상태 머신, GAS 어빌리티 본체, 데이터 모델
- **BP** = 디자이너 튜닝 수치 (BP defaults), 에셋 참조 (DataAsset), 비주얼 컴포지션, 프로토타이핑
- **금지**: 같은 로직을 C++ 와 BP 양쪽에 분산 (한쪽이 단일 출처여야)
- **권장**: C++ 가 `UPROPERTY(EditDefaultsOnly)` 로 hook 제공 → BP 에서 값만 채움

### UE 가이드 2. UActorComponent 추출 결정 룰

**추출하라 (Strong)**:
- Hero / Enemy 양쪽이 같은 기능을 필요로 함
- 캐릭터 본체에 도메인 2개 이상 코드 누적 (예: 캐릭터 + VFX + UI)
- 같은 기능이 2개 이상 액터 타입에서 재사용될 가능성 명백
- 기능에 자체 생명주기 (타이머 / 상태 머신) 존재

**추출 보류 (Weak)**:
- 1개 액터에서만 사용 + 코드 < 50줄 + 외부 노출 안 함
- 프로토타입 단계 + 감각 검증 전

**금지**:
- 컴포넌트로 분리하면서 부모 액터 구체 타입을 Cast 로 다시 참조 — 원칙 1 위반과 결합
- `FindComponentByClass` 로 다른 컴포넌트 직접 찾기 — 부모 액터 경유

### 적용 제외 영역 (의도적 SOLID 위반 허용)

다음 영역에선 의도적으로 룰을 깨도 됨. **단, 면제 적용 시 주석에 사유 명시 필수** (예: `// 핫패스 — DIP 면제, 직접 호출`).

- 데이터 지향 / 캐시 친화 핫패스 (ECS / Mass Entity) — SRP 면제 가능
- Tick / 매 프레임 호출 — vtable 비용 회피, DIP 면제 가능
- 렌더링 / 물리 두꺼운 인터페이스 — ISP 면제
- 성능 패턴 (Object Pool / Flyweight) — 양산 단계 도입 검토, Proto1 범위 밖

Proto_NAVI 의 90% 코드 (전투 로직 / AI / 시스템) 는 적용 / 핫패스·시뮬레이션은 면제.

---

## Part B — 코드 수정 안전 절차 (사후형)

CLAUDE.md `행동 제약` 섹션의 사전 절차에 대한 상세 사례·체크리스트·실패 사례. CLAUDE.md 의 한 줄 원칙은 always-on, 본 Part B 는 코드/시스템 변경 작업 시 디테일 참조용.

### §1. 주석 오신뢰 방지

**원칙**: 코드 분석/버그 판단 시 주석 문구에만 근거해 결론을 내리지 말 것. 반드시 실제 함수 본문 + **하위 소비자(호출부)** 까지 따라가서 실제 동작을 확인한 후 판단할 것. 주석은 과거 시점에서 작성되어 현재 구현과 어긋나 있을 수 있다.

**판단 절차**:

1. 함수 본문 읽기
2. 반환값/출력 파라미터를 실제로 소비하는 호출부를 Grep으로 전수 추적
3. 호출부에서 값을 어떻게 해석하는지 확인
4. 주석과 실제 동작이 어긋나면 **주석을 수정**하고, 주석 근거로 코드를 바꾸려던 계획은 폐기할 것

**실패 사례**: `NaviHero::CalculateHitNormalFromDirection` 의 주석이 "밀려날 방향(공격 반대)"로 적혀 있어 부호 버그로 오진하고 전 케이스 부호 반전 수정을 제안했으나, 실제 함수는 "피격자 → 공격자 방향의 충돌 표면 법선"을 반환하고 하위 플러그인(UHR)이 내부적으로 반전해 넉백 벡터로 쓰는 구조였다. 부호를 뒤집었으면 오히려 진짜 버그를 만들 뻔한 케이스.

### §2. 외과적 변경 (Surgical Changes)

**원칙**: 모든 코드 수정은 사용자 요청에 직결되는 라인만 변경한다. 작업 중인 파일이라도 인접 코드를 "겸사겸사" 다듬지 말 것.

**금지**: 인접 코드 스타일 보정, 사용하지 않는 듯 보이는 변수 제거, 주석 어투 다듬기, 포매팅 통일, "더 나은" 패턴으로의 자발적 리팩터링

**허용**: 본인 수정으로 인해 새로 생긴 미사용 import/변수/함수 정리 (orphan cleanup만)

**기존 죽은 코드 발견 시**: 삭제하지 말고 사용자에게 한 줄 보고만. 사용자가 명시 요청하면 그때 제거

**기존 스타일 일관성 우선**: 본인이라면 다르게 짤 만한 부분이라도 같은 파일 안에서는 기존 스타일 따라간다

**자가 검증 질문**: "내가 바꾼 라인 한 줄 한 줄이 사용자가 요청한 작업과 직결되는가?" 한 줄이라도 No 이면 그 변경은 폐기 또는 별도 turn 으로 분리

**목적**: AI 가 자주 하는 "함께 다듬기" 버릇 차단. diff 검토 시 의도하지 않은 변경 라인이 섞이면 사용자 검증 비용 ↑ + 변경 의도 추적 어려움

### §3. 조건문 대칭성 체크 (보호/상쇄 로직 추가 시)

**원칙**: 새 조건문(`if (X > 0)`, `if (bFlag)` 등)으로 보호/상쇄 로직을 감쌀 때, 조건 false 분기를 타는 대상이 원래 문제를 여전히 받는지 반드시 확인할 것. "원인 시스템의 적용 범위 ⊇ 보호 로직의 적용 범위" 가 되면 안 됨. 부작용이 모두에게 적용된다면 보호도 모두에게 적용돼야 함.

**절차**:

1. 보호가 상쇄하는 "원인"을 명시
2. 원인 적용 범위 나열
3. 조건문 false 분기 대상 나열
4. (3)이 (2)에 노출되면 조건문 설계 자체 잘못 — 조건 제거 or 범위 재조정

**실패 사례** (2026-04-24 발견): `ffb171e3b` 커밋에서 `if (weaponReach > 0.0f)` 로 `CombatRadiusScale` 부작용 상쇄 로직을 감쌌으나, `CombatRadiusScale` 은 모든 공격자에게 적용되는 반면 보호는 보스에게만 적용됨. Hero(weaponReach=0)는 부작용 받지만 보호 못 받는 잠복 버그 → Forward-Aligned Warp 도입으로 노출 → 크리티컬 증상(캡슐 관통 튕김).

### §4. 영향 분석 필수 (시스템 변경/도입 시)

**원칙**: 기존 시스템을 변경하거나 새 시스템을 도입할 때, **구현 전에 반드시 영향 범위를 분석**할 것. 내부 로직만 구현하고 기존 연결점을 누락하면 기존에 잘 되던 기능이 고장난다. 전투에만 적용되는 절차가 아니라 테이블/리소스/AI/컴포넌트 인터페이스/GA 등 모든 시스템 변경에 공통 적용.

**분석 절차**:

1. **변수/태그/플래그 참조 검색**: 변경되는 변수(예: `bIsAttacking`), 태그(예: `State_Blocked_Jump`), 플래그를 사용하는 모든 파일을 Grep 으로 전수 검색
2. **콜백/이벤트 경로 추적**: 해당 시스템이 관여하는 콜백 체인을 양방향으로 추적 (예: 공격 → 피격 → 가드/패리 → 공격자 통보 → 리셋)
3. **Hero / Enemy 양측 확인**: 부모 (`ANaviPlayableCharacter`) 가상 함수를 자식 한쪽에만 override 추가/수정하지 않았는지 대조. 잔존 mirror 본문 (`OnHit` / `OnAttackBlocked`, DH 89 §6 후속 작업 대기) 수정 시 양쪽 본문 1:1 비교. (실패 사례: `OnAttackBlocked` 통보가 Hero 에만 있고 Enemy 에 없었던 케이스 — DH 89 이전)
4. **상태 생명주기 검증**: 태그/플래그 Add 경로와 Remove 경로를 매칭하여 누락 없는지 확인 (Add N개 / Remove M개, 카운트 누적 가능성)

**플랜에 포함할 항목**:

- 변경되는 변수/태그 목록
- 참조 파일:함수 목록 (Grep 결과)
- 각 참조 지점에서 필요한 수정 사항
- 기존 동작 테스트 체크리스트 (가드, 패리, 히트리액션, 착지, 콤보 전이 등 변경 시스템에 인접한 기능들)

### §5. 사양서 작성 시 "집행 정책"을 "구조"로 오인하지 말 것

**원칙**: 데이터 구조(테이블 컬럼/구조체 필드/시스템 인터페이스)의 **표현력**과 현재 시점의 **집행 정책(매핑된 값/적용 범위/Proto1 한정 결정)** 을 사양서에서 분리해서 명시해야 한다. 이 둘이 합쳐 표현되면 미래 정책 확장 시 "구조도 같이 바꿔야 하는가?" 같은 잘못된 코드 작업 / 사양 갱신을 유발한다.

**구조 vs 정책 정의**:

- **구조** = "이 컬럼/필드/인터페이스가 표현 가능한 모든 경우의 수" (무제한 또는 명시적 enum 범위)
- **정책** = "현재 디자인 결정으로 그 중 일부만 채우거나 한정한 매핑" (Proto1 한정 / 권장값 / 미사용 처리)
- 사양서는 두 영역을 **별도 절** 또는 **명시 분리** 로 작성. 정책 절은 변경 가능, 구조 절은 데이터 모델 변경 필요 시에만 갱신

**판단 체크리스트**:

1. 표현이 "X 만 컬럼이 있다 / X 만 비용 부과한다" 처럼 읽히는가? → 구조와 정책이 합쳐진 위험 표현
2. "X 의 값을 Y 로 갱신하면 정책 변경 가능 / 코드 변경 불필요" 가 사양서에서 즉시 추론 가능한가? → 분리 OK
3. 미래 확장 시 "어디만 바꾸면 되는가?" 가 사양서로 답해지는가? → 분리 OK

**절차** (사양 작성 또는 갱신 시):

1. 데이터 구조 (컬럼/필드/인터페이스) 정의 절을 먼저 작성 — "전 행위자 / 전 행동 / 전 등급 적용 가능" 같은 표현력 명시
2. 정책 매핑 절을 별도로 작성 — "Proto1 결정 / 권장 범위 / 미사용 행 = 0 명시" 명시
3. 두 절이 cross-reference 로 연결되도록 표현 — "정책 확장 시 본 절만 갱신, 구조 변경 불필요"

**실패 사례** (2026-04-29 발견): 18 §2.2 v1.6 의 `StaminaCost` 단일 float 컬럼은 DT_AttackInfo 의 모든 행(Hero/Fodder/Regular/Elite/Boss × 모든 행동) 에 적용 가능한 구조이나, dev-plan §9.1 P2 (6) 표현이 "Boss 행동 7 종 비용 매핑" 으로 적혀 마치 7행에만 컬럼이 존재하는 것처럼 읽힘. 30 §3.2 도 "S-6 (b) 4 카테고리만 명시" 가 정책임은 표시했으나 "구조는 전 행에 비용 가능" 전제가 누락. 미래 정책 확장 (Enemy 일반 콤보 비용 부과 / Hero Light 비용 등) 시 "구조부터 바꿔야 하는가?" 오해를 유발할 위험.

### §7. 외과적 변경은 최소 라인 수가 아님

**원칙**: 외과적 변경의 기준은 "요청에 직접 필요한가" 와 "올바른 책임 경계 안에 있는가" 두 축이다. 잘못된 파일에 몇 줄 끼워 넣는 것보다, 올바른 위치에 필요한 최소 구조를 추가하는 쪽이 더 외과적이다.

**자가 검증**:

1. 바꾼 라인이 사용자 요청에 직접 필요한가?
2. 바꾼 라인이 이 파일의 책임 범위 안에 있는가?
3. 둘 중 하나라도 No 이면 폐기하거나 별도 작업으로 분리한다.

§2 외과적 변경의 "최소 라인 변경" 자가 검증과 Part A 원칙 2 의 책임 경계 룰을 함께 적용한 형태. 단일 라인 수만 줄이려다 잘못된 위치에 끼워 넣는 안티패턴을 차단.

**상세 가이드**: `docs/ai-infra/generic-layer-responsibility-guide.md` 단일 출처.

> **NOTE**: 구 `change-safety` §6 (제네릭 레이어 책임 경계) 는 본 스킬 Part A 원칙 2 로 흡수됐다.

### §8. Mirror 본문 추출 — 본 turn 처리 가능성 게이트

**원칙**: Hero / Enemy (또는 일반적으로 자식 클래스 2개 이상) 양측에 mirror 중복이 발견되어 룰 A (15라인 임계, `docs/dev-plans/2026-05-14-anti-pattern-rules-for-agents.md` §2.1) 트리거 후 base 클래스로 흡수하려고 할 때, *본 turn 에 처리할지* 와 *별도 turn 으로 분리할지* 를 다음 2 조건으로 결정한다.

**2 조건 게이트**:

1. **Base virtual hook 사전 존재** — base 클래스 (`ANaviPlayableCharacter` / `ANaviCharacter`) 또는 엔진 부모 (`UCharacter` 등) 가 해당 메서드의 virtual 선언을 이미 보유하는가? 없으면 신규 virtual 선언이 동반되어 *API 외과수술* 영역 — 별도 turn.

2. **Diff 모양 — 두 패턴 중 하나에 부합**:
   - **(A) Clean Lift** — 양측 본문 100% 동일. base 본문 채움 + 자식 override 완전 제거.
   - **(B) Super Sandwich** — 공통부 + 자식별 정책 1~3줄. base = 공통부, 자식 override = `Super::X()` + 정책 라인 (앞 또는 뒤).

   둘 모두에 fit 안 되면 (정책 차이가 큰 메서드, 시그니처 통일 결정 동반) — 별도 turn.

**두 조건 모두 통과 시 본 turn 처리 가능**. 어느 하나라도 미통과면 룰 A' 의 `NAVI_RECOMMEND_ALWAYS:` 로 surface 후 별도 turn / dev-plan 으로 분리.

**룰 A 결정 트리와의 관계**:
- 룰 A 결정 트리 4번 (베이스 클래스 마지막 수단) 의 (a) non-virtual 공통 / (b) virtual override 분기와 본 게이트의 (A) / (B) 가 같은 구조를 가리킨다.
- 본 게이트는 결정 트리 4번의 *진입 조건* 을 정밀화 — "베이스 흡수가 가능하다" 가 아니라 "베이스 virtual 이 이미 있고 caller 변경 0 + diff 모양 fit" 일 때만 본 turn 에 처리.
- 결정 트리 1~3번 (`NaviCharacterUtils` 정적 헬퍼 / GA 베이스 / 전용 컴포넌트) 으로 가는 경로는 본 게이트와 별개. 본 게이트는 "base 클래스 흡수" 경로 한정.

**부수 효과 — 인터페이스 contract 결정의 자연 분리**: `OnHit` / `OnBlockHit` 같은 정책 차이 큰 인터페이스 메서드는 *조건 2 미통과* 로 자동 분리되고, `ClearHitReactionState` / `IsHitReacting` 같이 fit 하는 메서드는 통과. "인터페이스 멤버는 일괄 다음 턴" 같은 추가 룰 불필요 — diff 모양 자체가 contract 결정 동반 여부를 자연 표시한다.

**자가 검증 절차**:

1. 룰 A 가 추출 후보를 식별
2. 본 게이트 Q1 — base virtual 선언 grep 으로 존재 확인
3. 본 게이트 Q2 — 양측 본문 비교 (라인 수 + 정규화 후 difflib 유사도 + 수작업 확인) 로 Clean Lift / Super Sandwich fit 판정
4. 두 조건 통과 → 본 turn 추가. 통과 못 함 → `NAVI_RECOMMEND_ALWAYS:` surface 후 별도 turn

**실증 사례** (2026-05-22, [docs/dev-plans/2026-05-15-anaviplayablecharacter-refactor.md](../../../docs/dev-plans/2026-05-15-anaviplayablecharacter-refactor.md)): Phase 3 후속 mirror 정리 검토 turn 에서 본 게이트가 emerging. 양측 15라인+ mirror pair 18건 중 카테고리 1 (9건, Clean Lift) + 카테고리 2 (5건, Super Sandwich) 가 게이트 통과 / 카테고리 3 (`OnHit` 327/308 70.7%, `OnBlockHit` 229/126 53.7%, `OnAttackBlocked` 36/118 29.9% 등) 은 diff 모양 미통과로 자동 분리. 사용자가 명시한 "INaviCombatInterface 다음 턴" 결정이 게이트의 자연 출력과 거의 일치 — 인터페이스 멤버십이 별도 disqualifier 가 아닌 것을 확인.

---

## Part C — 발동 시점 룰 (Part A vs Part B 충돌 해소)

**새 코드 작성 시 → Part A 우선**:
- 처음부터 책임 경계 / 다형성 / 인터페이스 분리 고려
- "일단 동작하게" 다음 단계로 정리 금지

**기존 코드 수정 시 → Part B 우선**:
- Part A 위반 발견해도 함께 고치지 말 것
- 별도 작업으로 분리, 사용자에게 1줄 보고만
- 단, 본인 수정으로 *새로* 발생한 위반은 즉시 정리

**예외 — 사용자가 명시적으로 리팩터 요청한 경우**: Part A 우선, Part B 의 surgical 룰 완화.

---

## 관련 문서

- `docs/ai-infra/generic-layer-responsibility-guide.md` — 제네릭 레이어 책임 경계 상세 가이드 (단일 출처)
- `docs/develop-history/85-code-architecture-rules-skill-proposal.md` — 본 스킬 제안 / 커버리지 검증 (SOLID 5 + 게임 패턴 11 + C++/UE 룰)
- `docs/develop-history/04-guard-parry.md` — `OnAttackBlocked` Hero 단방향 통보 누락 사례 (Part B §4 Hero/Enemy 양측 확인 근거)
- `docs/develop-history/87-peril-warning-vfx-system.md` — 위험공격 VFX 컴포넌트 분리 사례 (Part A 원칙 2)
