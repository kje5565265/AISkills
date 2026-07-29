# Dialogue Systems for Games

## Table of Contents
1. [다이얼로그 구조 유형](#다이얼로그-구조-유형)
2. [바크 시스템 (Bark)](#바크-시스템)
3. [조건부 대사 설계](#조건부-대사-설계)
4. [대사 작성 실전 가이드](#대사-작성-실전-가이드)
5. [현지화 설계](#현지화-설계)
6. [UE5 데이터 구조 권장사항](#ue5-데이터-구조)

---

## 다이얼로그 구조 유형

### 선형 대화 (Linear)

```
NPC 대사 1 → NPC 대사 2 → NPC 대사 3 → 종료
```

가장 단순. 컷신, 독백, 브리핑에 적합. 플레이어 개입 없음.

### 선택지 분기 (Branching)

```
NPC: "도와줄 수 있겠나?"
  ├── [수락] → "고맙다. 숲 동쪽으로 가라." → 퀘스트 수락
  ├── [거절] → "... 그래, 어쩔 수 없지." → 종료
  └── [조건부: 매력 15+] → "보수는?" → 추가 보상 협상
```

핵심: 선택지는 2~4개. 5개 이상이면 플레이어가 분석 마비(Analysis Paralysis)에 빠진다.

### 허브 대화 (Hub)

```
NPC: "무엇이 궁금한가?"
  ├── [1] "이 마을에 대해" → 정보 → 허브로 복귀
  ├── [2] "최근 사건에 대해" → 정보 → 허브로 복귀
  ├── [3] "당신에 대해" → 정보 → 허브로 복귀
  └── [4] "할 말 없다" → 종료
```

RPG 정보 수집에 적합. 플레이어가 원하는 깊이만큼 탐색한다.

### 하이브리드 (Hub + Branch)

허브에서 정보를 모은 뒤, 핵심 질문에서 분기. 가장 실용적.

```
허브: 정보 토픽 A, B, C
  └── 핵심 질문: "그래서 어떻게 할 건가?"
       ├── [공격적] → 분기 A
       └── [외교적] → 분기 B
```

### 스킬 체크 대화

플레이어 능력치/아이템에 따라 선택지가 열리거나 잠기는 구조.

```
NPC: "문은 잠겨 있다."
  ├── [힘 18+] "문을 부순다" → 성공
  ├── [도적 도구 보유] "자물쇠를 딴다" → 성공
  ├── [지식 15+] "뒷문이 있을 텐데..." → 우회 경로
  └── [기본] "돌아간다" → 실패/우회
```

원칙: 잠긴 선택지를 **보여주되 비활성화**한다. 플레이어에게 "다음엔 이 빌드로" 동기를 부여한다.

---

## 바크 시스템

"바크(Bark)"는 게임플레이 중 자동으로 트리거되는 짧은 대사.

### 바크 유형

| 유형 | 트리거 | 예시 |
|------|--------|------|
| 전투 바크 | 전투 시작/킬/피격/사망 | "거기 있었군!", "으악!" |
| 탐색 바크 | 새 지역/아이템 발견 | "이건 뭐지...?", "여기 뭔가 있다" |
| 환경 반응 | 날씨/지형/오브젝트 | "비가 오려나", "높군..." |
| 동료 교감 | 동료 근처/특정 조합 | "같이 가자", 동료 간 잡담 |
| 상태 반응 | HP 낮음/상태이상 | "더 버틸 수 없어...", "독이..." |
| 아이들 바크 | 대기 시간 초과 | "뭘 기다리는 거지?", 허밍 |

### 바크 작성 규칙

1. **짧게**: 1~5단어. 게임플레이를 방해하지 않는다.
2. **반복 내성**: 같은 바크가 반복되면 짜증난다. 동일 트리거에 3~5개 변형을 준비한다.
3. **쿨다운**: 같은 트리거의 바크 사이에 최소 간격을 둔다.
4. **우선순위**: 전투 바크 > 상태 바크 > 환경 바크 > 아이들 바크. 동시 트리거 시 우선순위 높은 것만 재생.
5. **캐릭터 일관성**: 바크에도 캐릭터 음성이 반영되어야 한다.

### 바크 데이터 구조 예시

```
ID: BARK_COMBAT_KILL_01
캐릭터: Companion_A
트리거: OnEnemyKill
조건: None
텍스트: "하나 처리!"
쿨다운: 30초
우선순위: High
변형 그룹: BARK_COMBAT_KILL  (01, 02, 03, 04 순환)
```

---

## 조건부 대사 설계

### 조건 유형

```
1. 퀘스트 상태: Quest.MainStory.Act == 2
2. 관계 수치: Relationship.CompanionA >= 50
3. 플레이어 선택 이력: Flag.SavedVillage == true
4. 능력치/아이템: Player.Charisma >= 15
5. 시간/날씨: World.TimeOfDay == Night
6. 이전 대화 이력: Dialogue.MetCharacterB == true
7. 누적 성향: Karma.Value <= -30 (악성향)
```

### 조건 우선순위 (가장 구체적 우선)

```
예: 마을 NPC 인사말
1. [플래그] 마을을 구했다면 → "영웅이시여, 환영합니다!"
2. [퀘스트] 마을 구출 퀘스트 진행 중 → "부디 서둘러 주세요..."
3. [관계] 호감도 50+ → "다시 오셨군요, 반갑습니다."
4. [시간] 밤 → "이 늦은 시간에 무슨 일이신지?"
5. [기본] 조건 없음 → "어서 오세요, 여행자."
```

가장 구체적인 조건의 대사가 우선한다. 기본(fallback) 대사는 항상 존재해야 한다.

### GameplayTag 기반 조건 설계 (UE5)

```
Narrative.Quest.MainStory.Act2.Complete
Narrative.Choice.SavedVillage
Narrative.Relationship.CompanionA.Friendly
Narrative.Flag.MetAntagonist
Narrative.Karma.Evil
```

GameplayTag는 계층적이므로, 부모 태그로 넓은 조건 체크가 가능하다:
- `Narrative.Quest.MainStory` → 메인 스토리 관련 모든 상태 확인
- `Narrative.Choice` → 모든 플레이어 선택 이력 확인

---

## 대사 작성 실전 가이드

### "좋은 대사"의 체크리스트

각 대사 라인에 대해 검증:

```
□ 이 대사는 캐릭터를 드러내는가?
  → 누가 말하는지 이름 없이도 알 수 있는가?

□ 이 대사는 정보를 전달하는가?
  → 플레이어가 새로 알게 되는 것이 있는가?

□ 이 대사는 서사를 추진하는가?
  → 이 대사 전후로 상황/관계가 변화하는가?

□ 이 대사는 서브텍스트가 있는가?
  → 표면적 의미와 실제 의미가 다른가?

□ 이 대사를 삭제하면 무언가 잃는가?
  → 잃는 게 없다면 삭제하라.
```

### 흔한 실수와 수정

**노출 대사 (As You Know)**
```
❌ "우리 왕국은 500년 전 대마법사 아르케온에 의해 건국되었지.
    너도 알다시피 그는 일곱 원소의 힘을 하나로 모았어."

✅ (마을 광장의 아르케온 동상을 지나가며)
   동료: "500년이나 됐는데 아직도 금이 안 갔네."
   → 플레이어가 동상을 조사하면 건국 로어를 얻음
```

**감정 직접 진술**
```
❌ "나는 슬프다. 아버지가 죽어서 슬프다."

✅ (아버지의 낡은 장갑을 만지작거리며)
   "... 이거 아직 따뜻한 것 같은데."
```

**메커닉 설명의 서사화**
```
❌ "X 버튼을 눌러서 회피하세요."

✅ 멘토: "공격이 올 때 몸을 비틀어. 타이밍이 전부야."
   (튜토리얼 프롬프트: [X로 회피])
```

---

## 현지화 설계

### 대사 작성 시 현지화 고려사항

1. **관용구/말장난**: 직역 불가능. 반드시 의도(intent) 주석을 남긴다.

```
ID: DLG_NPC_JOKE_01
텍스트(KO): "그 녀석, 돌머리야 돌머리."
주석: [LOC] 말장난. 골렘(돌로 된 존재)인 NPC를 "고집이 센" 의미와 
      "문자 그대로 돌로 된 머리"를 동시에 비꼬는 대사.
      각 언어에서 유사한 이중 의미를 찾거나, 
      골렘 관련 다른 말장난으로 대체 가능.
```

2. **문장 구조**: 주어-목적어-동사 순서가 언어마다 다르다. 변수 삽입 시 주의.

```
❌ "{CharName}이(가) {ItemName}을(를) 얻었습니다."
   → 조사 처리, 성별 처리 문제

✅ 획득 메시지를 전체 분리:
   "새 아이템 획득: {ItemName}"
   → 변수가 문장 끝에 독립적으로 위치
```

3. **텍스트 확장**: 영어 → 독일어는 30% 길어진다. UI 공간 고려.

4. **문화적 민감성**: 종교, 정치, 제스처 관련 표현은 주석 필수.

---

## UE5 데이터 구조

### 대사 DataTable 구조 (권장)

```cpp
USTRUCT(BlueprintType)
struct FDialogueRow : public FTableRowBase
{
    GENERATED_BODY()

    // 대사 ID (고유)
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FName DialogueID;

    // 화자
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FName SpeakerID;

    // 대사 텍스트 (현지화 가능)
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FText Text;

    // 음성 에셋 (소프트 레퍼런스)
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    TSoftObjectPtr<USoundWave> VoiceOver;

    // 다음 대사 ID (분기 시 여러 개)
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    TArray<FName> NextDialogueIDs;

    // 선택지 텍스트 (선택지 노드일 경우)
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FText ChoiceText;

    // 표시 조건 (GameplayTag)
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FGameplayTagContainer RequiredTags;

    // 이 대사 통과 시 부여할 태그
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FGameplayTagContainer GrantTags;

    // 감정/애니메이션 힌트
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FName EmotionTag;
};
```

### 바크 DataTable 구조 (권장)

```cpp
USTRUCT(BlueprintType)
struct FBarkRow : public FTableRowBase
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere) FName BarkID;
    UPROPERTY(EditAnywhere) FName SpeakerID;
    UPROPERTY(EditAnywhere) FName TriggerType;     // Combat_Kill, Explore_Discover, ...
    UPROPERTY(EditAnywhere) FText Text;
    UPROPERTY(EditAnywhere) TSoftObjectPtr<USoundWave> VoiceOver;
    UPROPERTY(EditAnywhere) FGameplayTagContainer RequiredTags;
    UPROPERTY(EditAnywhere) float CooldownSeconds = 30.f;
    UPROPERTY(EditAnywhere) int32 Priority = 0;     // 높을수록 우선
    UPROPERTY(EditAnywhere) FName VariantGroup;      // 같은 그룹 내 순환
};
```

### 내러티브 상태 저장

```cpp
// SaveGame에 포함
UPROPERTY(SaveGame)
FGameplayTagContainer NarrativeFlags;

UPROPERTY(SaveGame)
TMap<FGameplayTag, int32> NarrativeVariables;

// 예: 카르마 시스템
// Narrative.Karma 태그의 값으로 선/악 추적
// NarrativeVariables[Tag("Narrative.Karma")] += 10;  // 선행
// NarrativeVariables[Tag("Narrative.Karma")] -= 10;  // 악행
```
