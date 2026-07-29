---
name: writing-plans
description: 멀티 스텝 작업의 스펙이나 요구사항이 정해졌을 때, 코드를 건드리기 전에 구현 계획을 작성할 때 사용한다.
---

# 구현 계획 작성 (Writing Plans)

## 개요

엔지니어가 우리 코드베이스에 대한 사전 지식이 전혀 없고 취향도 미덥지 않다고 가정하고, 빠짐없는 구현 계획을 작성한다. 각 작업에서 어떤 파일을 건드려야 하는지, 코드, 테스트, 확인해야 할 문서, 테스트 방법까지 그들이 알아야 할 모든 것을 문서화한다. 전체 계획을 한 입 크기(bite-sized) 작업으로 쪼개서 제공한다. DRY, YAGNI, TDD, 잦은 커밋 원칙을 지킨다.

상대는 숙련된 개발자지만 우리 도구와 문제 영역에 대해서는 거의 모른다고 가정한다. 좋은 테스트 설계에도 익숙하지 않다고 가정한다.

**시작 시 알린다:** "writing-plans 스킬을 사용해 구현 계획을 작성합니다."

**컨텍스트:** 이 작업은 전용 worktree(brainstorming 스킬로 생성)에서 실행하는 것을 전제로 한다.

**계획 저장 위치:** `docs/plans/YYYY-MM-DD-<feature-name>.md`

## 한 입 크기 작업 단위 (Bite-Sized Task Granularity)

**각 스텝은 하나의 액션(2~5분):**
- "실패하는 테스트 작성" - 스텝
- "실행해서 실패하는지 확인" - 스텝
- "테스트를 통과시킬 최소 코드 구현" - 스텝
- "테스트 실행해서 통과 확인" - 스텝
- "커밋" - 스텝

## 계획 문서 헤더

**모든 계획은 반드시 이 헤더로 시작한다:**

```markdown
# [Feature Name] Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

---
```

## 작업 구조 (Task Structure)

````markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`

**Step 1: Write the failing test**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL with "function not defined"

**Step 3: Write minimal implementation**

```python
def function(input):
    return expected
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/path/test.py::test_name -v`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "feat: add specific feature"
```
````

## 기억할 것

- 항상 정확한 파일 경로
- 계획에 완전한 코드 포함 ("add validation" 같은 모호한 표현 금지)
- 정확한 명령과 기대 출력
- 관련 스킬은 @ 문법으로 참조
- DRY, YAGNI, TDD, 잦은 커밋

## 실행 인계 (Execution Handoff)

계획을 저장한 뒤 실행 방식을 선택하게 한다:

**"계획 완성, `docs/plans/<filename>.md`에 저장됨. 실행 옵션 두 가지:**

**1. 서브에이전트 주도 (이 세션)** - 작업마다 새 서브에이전트를 디스패치하고, 작업 사이에 리뷰, 빠른 반복

**2. 별도 병렬 세션** - executing-plans로 새 세션을 열어 체크포인트 단위 배치 실행

**어느 방식?"**

**서브에이전트 주도를 선택하면:**
- **REQUIRED SUB-SKILL:** Use superpowers:subagent-driven-development
- 이 세션에 머무른다
- 작업마다 새 서브에이전트 + 코드 리뷰

**병렬 세션을 선택하면:**
- worktree에서 새 세션을 열도록 안내한다
- **REQUIRED SUB-SKILL:** 새 세션은 superpowers:executing-plans 사용
