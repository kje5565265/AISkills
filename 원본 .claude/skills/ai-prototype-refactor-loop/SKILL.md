---
name: ai-prototype-refactor-loop
description: AI로 게임 기능을 빠르게 프로토타입한 뒤 플레이 리뷰를 거쳐 단일 책임, 타겟 상태 소유, 컴포넌트 분리, BP 에셋 참조 이관까지 구조를 재정렬할 때 사용한다. 특히 UI/VFX, ANS 텔레그래프, Gameplay Tag 생명주기, Hero/Enemy 공용 수신 이벤트, 캐릭터 본체에 임시 코드가 붙은 경우에 적용한다.
---

# AI Prototype Refactor Loop

## 목적

AI가 빠르게 만든 게임 기능이 "작동하는 프로토타입"에서 "유지 가능한 시스템"으로 넘어갈 때 책임 경계를 다시 잡는다.

참조 문서:

- `docs/ai-infra/ai-assisted-prototype-refactor-loop.md`

## 언제 사용하나

다음 중 하나라도 해당하면 이 스킬을 적용한다.

- 사용자가 "구조가 맞는지", "하드코딩 아닌지", "컴포넌트로 빼는 게 맞는지"를 묻는다.
- 기능이 화면에 보이기 시작했고, 이제 유지보수 구조를 점검해야 한다.
- `NaviCharacter`, `NaviHero`, `NaviEnemyCharacter` 본체에 UI/VFX/상태 타이머 코드가 직접 들어갔다.
- ANS, Notify, 공용 컴포넌트가 타겟의 ASC 태그나 구체 캐릭터 정책을 직접 만진다.
- Gameplay Tag Add/Remove 생명주기가 발신자와 수신자 사이에 섞여 있다.
- C++ UPROPERTY 위치를 옮겼고 BP 에셋 참조 이관이 필요하다.

## 핵심 원칙

1. 먼저 보이게 만든다.
   - 게임 개발에서는 감각 검증 전까지 최종 구조를 확정하기 어렵다.
   - 프로토타입 하드코딩은 허용할 수 있다.

2. 보이기 시작하면 책임 경계를 다시 묻는다.
   - 발신자, 수신자, 상태 소유자, 표시 소유자를 분리한다.
   - 작동 여부와 구조 적합성은 별개로 검증한다.

3. 상태는 상태를 겪는 주체가 소유한다.
   - 타겟에게 붙는 Gameplay Tag는 타겟 또는 타겟의 전용 컴포넌트가 Add/Remove한다.
   - ANS는 신호를 보내는 역할에 머무른다.

4. 캐릭터 본체를 UI/VFX 창고로 만들지 않는다.
   - 반복 표시, 이펙트, 타이머, 에셋 참조는 전용 컴포넌트로 분리한다.
   - 캐릭터 본체는 소유와 연결만 담당하게 유지한다.

5. 구조 변경 후 BP 에셋 참조를 반드시 확인한다.
   - C++ UPROPERTY 위치가 바뀌면 기존 BP CDO 값은 자동 이관되지 않을 수 있다.
   - 컴파일 성공만으로 런타임 표시 성공을 주장하지 않는다.

## 실행 절차

### 1. 현재 기능의 책임을 분해한다

다음 네 가지를 표로 정리한다.

- 신호 발신자
- 신호 수신자
- 상태 태그 소유자
- UI/VFX 표시 소유자

### 2. 잘못된 책임 위치를 찾는다

다음 패턴을 검색한다.

```text
AddLooseGameplayTag
RemoveLooseGameplayTag
RegisterGameplayTagEvent
FindComponentByClass
CreateDefaultSubobject
NewObject<...Component>
```

그리고 각 사용 위치가 해당 파일의 1차 책임 안인지 판단한다.

### 3. 프로토타입 코드를 전용 위치로 이동한다

권장 위치:

- 타겟 상태/표시 생명주기: 타겟 소유 컴포넌트
- 신호 전달: ANS 또는 Notify
- 전투 판단: CombatDirector, Ability, 전투 인터페이스 구현
- Hero/Enemy 공통 표시: base character가 소유하는 전용 컴포넌트

### 4. 발신자는 정책을 몰라도 되게 만든다

ANS/Notify는 다음처럼 동작해야 한다.

```text
DispatchTelegraphStart(Target, Payload)
```

다음은 피한다.

```text
TargetASC->AddLooseGameplayTag(...)
ConcreteHero->...
ConcreteEnemy->...
```

### 5. BP 기본값과 에셋 참조를 이관한다

구조 변경 후 확인할 것:

- 새 컴포넌트가 BP CDO에 존재하는가?
- 새 컴포넌트의 `EditDefaultsOnly` 에셋 참조가 비어 있지 않은가?
- 부모 BP와 자식 BP 모두 필요한 기본값을 갖고 있는가?
- PIE 중 이미 생성된 인스턴스라면 PIE 재시작이 필요한가?

### 6. 검증한다

코드 변경이면 빌드한다.

BP/에셋 변경이면 에디터에서 저장 여부와 CDO 값을 확인한다.

최소 검증:

- `rg`로 기존 책임 위반 코드 제거 확인
- `Scripts/build.bat` 성공
- BP CDO 에셋 참조 확인
- PIE 재시작 후 런타임 동작 확인

## 위험공격 경고 VFX 기준 예시

좋은 구조:

```text
ANS_TelegraphAttack
  -> Target에게 Payload 전달

ANaviHero / ANaviEnemyCharacter
  -> 자기 PerilWarningVFXComponent에 요청

UNaviPerilWarningVFXComponent
  -> State.Combat.Peril Add/Remove
  -> VFX 표시와 자동 정리
```

나쁜 구조:

```text
ANS_TelegraphAttack
  -> Target ASC 직접 찾기
  -> State.Combat.Peril 직접 Add/Remove

ANaviCharacter
  -> 위험공격 VFX 세부 구현 전체 보유
```

## 응답 방식

사용자에게는 다음을 짧게 보고한다.

- 프로토타입으로는 괜찮았던 점
- 최종 구조로는 위험했던 점
- 책임을 어디로 옮겼는지
- BP/에셋 이관 검증 여부

