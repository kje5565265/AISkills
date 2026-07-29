# /enemy-test-setup — 적 방어/공격 테스트 세팅 (개발용, 콘솔 전용)

PIE 에서 적을 **방어 테스트** 또는 **공격 테스트** 구성으로 바꾸는 개발용 세팅 커맨드다. **에셋을 전혀 변경하지 않는다** — 런타임 디버그 cvar 만 세팅한다(AIController·BT 무변경, dirty/저장/커밋 리스크 0). 세팅은 콘솔 명령이므로 `unreal_run_console_command` 또는 PIE 콘솔에서 직접 실행할 수 있다.

사용 지식·콘솔 치트 전체·자연어 예시는 가이드 단일 출처를 함께 참조:
> `docs/testing/enemy-test-setup-guide.md`

> **동작 원리**: `navi.debug.ForceEnemyBT` 는 `ANaviAIController::OnPossess` 에서 읽혀 실행 BT 를 런타임 덮어쓰고(에셋 무변경), 콤보 cvar 는 `BTTask_NaviComboChain::ExecuteTask` 에서 읽혀 노드 값을 덮어쓴다(BT 무변경). **세팅 이후 스폰된 적**에 반영되므로, cvar 를 먼저 세팅하고 PIE 를 시작(또는 적 재스폰)한다.

---

## 0. 사전 점검

1. `bash Scripts/ue-tool.sh status` — `(this checkout)` 인스턴스가 `plugin=responding` 이어야 한다. 없으면 에디터 미실행 → 사용자에게 안내 후 중단.
2. 사용 툴: `unreal_run_console_command` 만 사용(에셋 편집 MCP 불필요).

## 1. 인자 파싱

- **mode** (필수): `defense`(방어) / `attack`(공격).
- **defense 옵션**: `force`(강제 방어 결정) = `off`/`noreact`/`guard`/`parry`/`dodge`. 생략 시 방어 결정 강제 안 함.
- **attack 옵션**:
  - `combo` = 콤보 ID(예: `Base_LLLL`) / `random`(랜덤) / 생략(노드 값 유지).
  - `hits` = 최대 타수(예: 3) / 생략(노드 값 유지).
  - `duration` = Max Chain Duration 초(예: 5) / 생략(노드 값 유지).

> **target(보스/잡몹) 불요**: cvar 는 전 적 공통이라 대상을 지정하지 않는다(테스트 씬에 한 종류만 스폰 전제). 혼재 씬은 모두 같은 구성으로 바뀐다.

## 2. 방어 세팅 절차 (mode=defense)

1. `navi.debug.ForceEnemyBT 1` — 적 BT 를 `BT_TelegraphTest_Simple` 로 런타임 override(보스는 Phase1+Phase2 자동 커버 — `NaviGA_GetUp` 이 override 된 `Phase2BehaviorTreeAsset` 멤버 참조).
2. `force` 옵션이 있으면 `navi.debug.ForceDefenseDecision <n>` — `off`=-1 / `noreact`=0 / `guard`=1 / `parry`=2 / `dodge`=3.
3. 보고: 세팅한 cvar 값 + "세팅 이후 스폰분 반영" + 초기화 방법.

## 3. 공격 세팅 절차 (mode=attack)

1. `navi.debug.ForceEnemyBT 2` — 적 BT 를 `BT_SmallCombo` 로 override.
2. `combo` 옵션:
   - 콤보 ID → `navi.debug.ForceComboID <ID>` (예: `Base_LLLL`).
   - `random` → `navi.debug.ForceComboID @random` (랜덤 강제).
   - 생략 → 세팅 안 함(노드 값).
   - **검증(선택)**: ID 유효성은 런타임 경고로 판정된다 — 잘못된 ID 면 PIE 에서 `[ComboChain] ForceComboID '<ID>' 를 활성 콤보 풀에서 찾을 수 없음` 경고 + 태스크 실패. 사전 목록이 필요하면 콤보 테이블(보스 `/Game/GameData/ComboTable_Enemy` / 잡몹 `/Game/GameData/ComboTable_Fodder`)의 row 이름 조회.
3. `hits` 옵션이 있으면 `navi.debug.ForceComboHits <N>` (0=무제한 / >0=캡).
4. `duration` 옵션이 있으면 `navi.debug.ForceComboDuration <초>`.
5. 보고: 세팅한 cvar 값(미세팅 항목 명시) + "세팅 이후 스폰분 반영".

## 4. 초기화 (테스트 후)

- `navi.debug.ForceEnemyBT 0` — 다음 스폰부터 원본 BT.
- `navi.debug.ForceDefenseDecision -1` / `navi.debug.ForceComboID ""` / `navi.debug.ForceComboHits -1` / `navi.debug.ForceComboDuration 0`.
- **에셋은 건드리지 않으므로 저장/원복 걱정 없음.** 이미 스폰된 적은 cvar 리셋 후에도 이번 생애 동안 override 를 유지하므로, 완전 초기화가 필요하면 적 재스폰 또는 PIE 재시작.

## 5. 콘솔 치트 병용 (참고)

방어 테스트는 `navi.debug.ForceDefenseDecision`, 체간 무효화 `navi.debug.NoPostureBuildup`, 히어로 공격 등급 `navi.debug.ForceHeroAttackGrade` 등과 함께 쓴다. 전체 목록은 가이드(`docs/testing/enemy-test-setup-guide.md` §콘솔 치트) 참조.

## 6. 절대 규칙

- **에셋 무변경** — 본 커맨드는 콘솔 cvar 만 세팅한다. AIController·BT_SmallCombo 를 편집·저장하지 않는다(MCP 에셋 편집 금지).
- 매 실행 전 `(this checkout)` 에디터 연결을 새로 확인.

---

ARGUMENTS: $ARGUMENTS
