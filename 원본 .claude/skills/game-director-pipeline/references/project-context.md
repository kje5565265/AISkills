# Proto_NAVI 프로젝트 컨텍스트 (Director Pipeline용)

> 이 문서는 Director Pipeline 스킬이 Proto_NAVI 프로젝트의 전체 파이프라인을 조율할 때 참조하는 프로젝트 고유 컨텍스트다.

## 프로젝트 개요

- **장르**: 세키로 스타일 3인칭 하드코어 액션
- **엔진**: Unreal Engine 5.7
- **타겟**: Steam/PC/콘솔
- **현재 단계**: Proto1 (전투 코어 검증)

## NaviTableImporter 데이터 파이프라인

게임 데이터는 **xlsx**로 관리되며 자동화 파이프라인을 통해 엔진에 반영된다. 디렉터가 파이프라인을 조율할 때 이 데이터 흐름을 이해해야 한다.

**전체 흐름**:
```
기획자(xlsx 편집) → Python 변환(CSV) → NaviTableImporter(에디터) → UDataTable(런타임)
```

**xlsx 소스**: `../GameDataTable/Used/` (프로젝트 외부, git 별도 관리)

**현재 테이블 6종**:
| 테이블 | 용도 | 담당 |
|--------|------|------|
| Character | 캐릭터 스탯 (HP, Posture, Baek 등) | Content Designer + Technical Designer |
| DT_Katana_AttackInfo | 무기 공격 데이터 | Technical Designer |
| CG_Katana_NodeTable | 콤보 그래프 노드 | Technical Designer |
| CG_Katana_ComboTable | 콤보 시퀀스 | Technical Designer |
| ExecutionCondition | 처형 조건 | Content Designer |
| ExecutionVariation | 처형 연출 변형 | Content Designer + Level Designer |

**자동 생성물**: `Source/Proto_NAVI/Data/Generated/` 에 `FNavi{TableName}Row` 구조체 자동 생성

**파이프라인 관리 포인트**:
- xlsx는 기획자가 편집, 프로그래머가 임포트 실행 (DontCry 메뉴 > 테이블 임포트)
- 새 테이블 추가 시: xlsx 생성 → Python 스크립트 등록 → Row 구조체 자동생성 → C++ 접근 API 추가
- 기존 테이블에 필드 추가: xlsx 열 추가 → 재임포트 → Row 구조체 자동 갱신
- **실제 데이터 확인**: `../GameDataTable/ResultCSV/` 의 CSV로 확인 가능

## 에이전트별 테이블 관련도

| 에이전트 | 테이블 관련도 | 역할 |
|----------|:-----------:|------|
| Content Designer | 높음 | 난이도/보상 설계 → Character, ExecutionCondition 값 결정 |
| Technical Designer | 높음 | 테이블 구조 설계, 새 필드/테이블 추가, C++ 연동 |
| Level Designer | 중간 | 인카운터 배치 시 Character Tier/스탯 참조 |
| FQA | 높음 | 밸런스 리뷰 시 테이블 값 기반 평가 |
| Scenario Writer | 낮음 | 직접 관련 없음 |

## 사양서 체계 (25건)

```
docs/combat-specs/
  00: 전투 설계 철학
  01~16: 핵심 전투 시스템 (대부분 코드비교리포트 완료)
  17: 전투 스탯  |  18: 데미지 파이프라인  |  19: 적 아키타입/패턴
  20: 전투 카메라  |  21: 전투 HUD/UI
  22: 인카운터/스폰  |  23: 체크포인트/세이브  |  24: 비전투 AI
  25: ANS 전투 게이트
  reviews/: 코드비교리포트 + FQA/TD 교차 리뷰
  dev-plans/: Proto1 종합요약, 에셋 트래킹, 리팩토링 계획
```

## Proto1 현재 상태 요약

- **Phase 0** (진행 차단 해결): 재피격 처리, ANS 게이트, ApplyRecoil, 넉백 RM, ProcessHit 통합, **입력 매핑 전면 조정**
- **Phase 1** (핵심 구현): HitStop 에셋, 적 AI BT, 사망→리스폰, 콤보 잔여 수정
- **비코드 작업**: Juice 에셋 6종, 카메라 커브 7종, Profile 4종, 사운드 7종, HUD 5종 (병렬 진행 필수)
- **확인된 이슈**: 그로기 3가지 버그(몽타주 1회 재생, 가드 브레이크 미연출, 체간 방향 반전 미구현)

### 타격 연출 시스템 경계 (직군 간 소통 시 주의)
- **Profile + JuicePreset + PlayJuice()** 가 연출 전담
- **DT_AttackInfo는 전투 수치(데미지, 체간, 넉백)만** 담당
- 타격감 이슈 → Profile/JuicePreset 조정 (Technical Designer + Content Designer 협업)
- 공격 등급별 차등 연출 → 다른 Profile 할당 (코드 변경 불필요)

### dev-plans 문서
```
dev-plans/
  Proto1-종합요약.md              # Proto1 전체 로드맵
  fix-groggy-system-issues.md     # 그로기 시스템 3가지 버그 해결 방안
  input-mapping-rework-guide.md   # 입력 매핑 전면 조정 가이드 (IMC, Tap/Hold 설계)
```
