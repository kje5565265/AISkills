# Cascadeur R&D Overview

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> Record type: background summary and current direction.
>
> This document describes why the Cascadeur R&D exists and what direction is active now.
> Detailed execution plans live in `docs/cascadeur-rnd/`.

## Current Direction

As of 2026-06-19, the active R&D direction is:

```text
UE/GASP trajectory analysis
+ measured motion-pattern learning
+ sparse guide poses
+ Cascadeur AI Inbetweening
+ AutoPhysics  (※ 2026-06-29 현재 트랙 A에서는 보류 — 아래 "AutoPhysics 보류" 참조)
```

The goal is not to make Codex or Claude imagine biped locomotion from text.
The goal is to analyze real UE/GASP AnimSequences and animator-made motion, learn how feet, pelvis, torso, COM, facing, and weapons move in each situation, then use that knowledge to build Cascadeur scenes that AI Inbetweening and AutoPhysics can solve.

## AutoPhysics 보류 (트랙 A, 2026-06-29 갱신)

트랙 A의 **현재** 생성 방식은 **AI Inbetweening + 가이드포즈**다 (AutoPhysics 제외).

- 기존에는 `AI Inbetweening + 가이드포즈 + AutoPhysics` 3단계였다. 그러나 **AutoPhysics를 적용했을 때와 적용하지 않았을 때 품질 차이가 거의 없었다.** 그래서 현재 트랙 A에서는 AutoPhysics를 우선 배제한다.
- ⚠️ **단, 이 관찰은 strafe 한정이다.** 전방·방향전환·곡선 등 다른 로코모션에서도 동일한지는 아직 미확인이며, **추가 R&D가 필요하다.** (다른 케이스에서 AutoPhysics가 유의미하면 재도입할 수 있다.)
- AutoPhysics를 **생성 엔진**으로 쓰는 접근은 별도 트랙(트랙 B, 물리생성)으로 분리되어 있다. 트랙 구분은 `docs/cascadeur-rnd-tracks.md` 참조.

## Why The Direction Changed

Earlier R&D focused on PoseDatabase indexing and fixed generation cycles.
That work produced useful infrastructure:

- PoseDatabase extraction
- enriched pose metadata
- UE trajectory / transition analysis
- pose placement plans
- COM position and COM rotation passes
- sanity checks

However, independent static pose selection is not enough to create high-quality locomotion by itself.
It can preserve shapes, but it does not reliably create continuous weight transfer, swing-foot intent, torso balance, weapon behavior, or loop rhythm.

The newer results improved because they changed the responsibility split:

- UE/GASP trajectory provides path and facing intent.
- Sparse guide poses provide only the important motion anchors.
- AI Inbetweening fills the motion between anchors.
- AutoPhysics gives the final physical settle.
- Motion Pattern Learning records what real motion does so the next guide poses are not guessed.

## Active Track

The active production/R&D track is:

[Cascadeur AI Inbetweening Loop Harvest Plan](../cascadeur-rnd/cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md)

This track currently includes both:

- harvesting good loop/bridge sections from AI Inbetweening + AutoPhysics results
- testing whether AI can create guide poses directly from trajectory and learned motion patterns

The current strafe experiments also belong to this track.
They are guide-pose generation R&D, not template assembly production.

## Deferred Track

[Cascadeur Template Assembly Plan](../cascadeur-rnd/cascadeur-rnd-template-assembly-plan.md) is currently deferred.

Template assembly is still a useful future idea, but it is ahead of the current evidence.
Until we have reliable harvested loops, guide poses, and motion-pattern rules, it must not be treated as the active production path.

## Legacy Track

The old `cascadeur-rnd-fix-generation-cycle.md` document was a v38 PoseDatabase/index-era reference.
It has been removed from the active document set because it can mislead current work back toward fixed placement recipes and old coordinate assumptions.

The reusable lessons from that era are now represented by:

- [Cascadeur R&D Success Notes](./cascadeur-rnd-success-notes.md)
- [Cascadeur Generation Mistake Guard](../cascadeur-rnd/cascadeur-generation-mistake-guard.md)
- [Cascadeur R&D Fail Notes](./cascadeur-rnd-fail-notes.md)
- [Cascadeur R&D History](./cascadeur-rnd-history.md)

## Document Map

| Purpose | Document |
|---|---|
| Active loop / guide-pose R&D | [cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md](../cascadeur-rnd/cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md) |
| Guide pose generation rules | [cascadeur-rnd-guide-pose-generation.md](../cascadeur-rnd/cascadeur-rnd-guide-pose-generation.md) |
| Motion pattern learning notes | [cascadeur-rnd-motion-pattern-learning.md](../cascadeur-rnd/cascadeur-rnd-motion-pattern-learning.md) |
| Current success rules | [cascadeur-rnd-success-notes.md](./cascadeur-rnd-success-notes.md) |
| Mistake prevention guard | [cascadeur-generation-mistake-guard.md](../cascadeur-rnd/cascadeur-generation-mistake-guard.md) |
| Failed or forbidden approaches | [cascadeur-rnd-fail-notes.md](./cascadeur-rnd-fail-notes.md) |
| Chronological history | [cascadeur-rnd-history.md](./cascadeur-rnd-history.md) |
| Deferred template assembly idea | [cascadeur-rnd-template-assembly-plan.md](../cascadeur-rnd/cascadeur-rnd-template-assembly-plan.md) |

## Working Principle

For new generation work:

1. Start from real source motion or UE/GASP trajectory data.
2. Use source frame numbers only as provenance, not as placement timing rules.
3. Keep COM/facing responsibility separate from pose shape.
4. Use sparse guide poses and let AI Inbetweening + AutoPhysics solve the in-between motion.
5. Promote only visually and numerically verified results to success notes.
6. If a result only passes numeric checks but fails motion meaning, record it as a failed guide-pose attempt.
