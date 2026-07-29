---
name: bt-node-reference
description: Proto_NAVI Behavior Tree 노드(BTTask/BTDecorator/BTService) 작업 시 로드한다. 트리거 — 사용자가 `BTTask`/`BTDecorator`/`BTService`/`Behavior Tree`/`BT 노드`/`BT_NaviEnemy`/`BB_NaviEnemy`/`BTService_Navi*`/`BTDecorator_Navi*`/`BTTask_Navi*`/적 AI BT/잡몹(Fodder) BT/보스 BT/거리 분기/AggressionTimer/TelegraphReact/가드·패리 BT 분기/`auto_arrange`·`behavior_tree` 툴/BT 에셋 편집을 언급하거나, BT 노드(.h/.cpp)를 작성·수정·검토하거나, 기존 노드로 가능/불가능·신규 노드 필요 여부를 판단하거나, 적 AI 행동을 BT로 구상·튜닝할 때 자동 로드한다.
---

# Proto_NAVI Behavior Tree 노드 작업 — 레퍼런스 진입점

BT 노드(Task/Decorator/Service) 작업·검토·구상 시, **개별 노드 코드를 열기 전에 먼저** 노드 인벤토리 레퍼런스를 펼쳐 1차 판단(가능/불가능/노브 조정/추가 제작/BT 밖 작업)을 좁힌다.

## 1순위 행동 — 레퍼런스 Read

```
docs/references/bt-node-reference.md
```

이 문서 1개에 전체 노드가 카테고리별로 정리되어 있다:

- **§1 BT 인프라 개관** — 개별 노드보다 먼저 읽을 횡단 개념(거리 소스 2모드, 이벤트-워커 모델, 가드=플래그 전용 + 잔류 가드 함정, committed attack 방어금지, abort 모드, 1:1 단일 슬롯).
- **§2~§8 전체 노드 인벤토리** — Service 7 / Decorator 15 / Task(이동·공격·방어·상태) 약 40 / 헬퍼 1. 각 노드의 목적·유형(instant/latent)·핵심 노브(기본값)·Blackboard 키·함정.
- **§9 빠른 판단 가이드** — 요청을 ① 기존 노드로 가능 / ② 노브 조정 / ③ 추가 제작 / ④ BT 밖(AnimBP 등)으로 1차 분류.

## 사용 규율 (문서 §0 와 동일)

- 레퍼런스는 **스냅샷**이다. "어느 파일을 열지, 무엇이 가능한지"를 빠르게 좁히는 1차 필터로 쓴다.
- **실제 코드 수정·신규 노드·사양 확정 같은 중요 작업 전에는 반드시 해당 노드의 현재 `.h`/`.cpp`를 직접 열어 재확인**한다. 노드 동작의 단일 진실원은 코드 그 자체.
- 코드와 레퍼런스가 어긋나면 코드가 옳다 → 작업 후 레퍼런스(§해당 표 + 변경 이력)도 갱신한다.

## 노드 추가·수정 시

- 새 노드를 만들거나 노브를 추가했으면 `docs/references/bt-node-reference.md`의 해당 카테고리 표에 행을 추가하고 하단 변경 이력에 1줄 기록(레퍼런스 stale 방지).
- BT 인프라 공통 패턴(이벤트-워커 / 가드 플래그 / ANS 게이트 / committed attack 구분)은 문서 §1 을 따른다.
