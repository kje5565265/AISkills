# Cascadeur R&D PoseDatabase

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

이 문서는 현재 `C:\UE5\AnimAutomation\Cascadeur_PoseDatabase` 안에 있는 공식 PoseDatabase 상태만 기록한다.

과거 이력 문서가 아니다. PoseDatabase 파일을 추가, 제거, 재추출, 이름 변경, 색인 갱신한 경우 이 문서도 같은 작업 안에서 현재 상태 기준으로 갱신한다.

## 현재 기준

- 공식 PoseDatabase 경로: `C:\UE5\AnimAutomation\Cascadeur_PoseDatabase`
- 공식 PoseDatabase 폴더는 하나만 사용한다.
- 이전 `C:\UE5\AnimAutomation\Cascadeur_InbetweeningPoseDatabase` 폴더는 2026-06-18 정리에서 비웠고 제거했다.
- 기본 색인: `C:\UE5\AnimAutomation\Cascadeur_PoseDatabase\pose-database-index.json`
- 보강 색인: `C:\UE5\AnimAutomation\Cascadeur_PoseDatabase\pose-database-index.enriched.json`
- 현재 `.casc` 포즈 수: `95`
- 현재 색인 엔트리 수: `95`

## 2026-06-18 정리 결과

정면 걷기 루프용 `forward_walk_loop_*` 포즈는 대부분 과거 dense key / Bezier 중심 제작 흐름에서 나온 포즈였고, 현재의 AI Inbetweening / AutoPhysics 기반 제작 방식에는 과하게 많았다.

따라서 기존 정면 걷기 포즈와 별도 inbetweening PoseDatabase 파일을 공식 DB에서 제거하고, 복구 가능하도록 legacy 위치에 보관했다.

Legacy 보관 위치:

- `C:\UE5\AnimAutomation\Local\PoseDatabaseLegacy\2026-06-18-forward-walk-ai-harvest-reset`

Legacy manifest:

- `C:\UE5\AnimAutomation\Local\PoseDatabaseLegacy\2026-06-18-forward-walk-ai-harvest-reset\manifest.json`

정리 후 공식 PoseDatabase는 다음 두 계열만 남긴다.

- `redirect_*`: 방향 전환 / redirect guide pose
- `ai_harvest_forward_walk_*`: 최근 MotionPattern 결과에서 다시 수확한 최소 정면 걷기 loop anchor

## 현재 포즈 그룹

| group | count | purpose |
|---|---:|---|
| `redirect_b_*` | 11 | backward redirect |
| `redirect_bl_*` | 13 | backward-left redirect |
| `redirect_br_*` | 11 | backward-right redirect |
| `redirect_f_*` | 11 | forward redirect |
| `redirect_fl_*` | 11 | forward-left redirect |
| `redirect_fr_*` | 10 | forward-right redirect |
| `redirect_ll_*` | 12 | left 90 redirect |
| `redirect_rr_*` | 11 | right 90 redirect |
| `ai_harvest_forward_walk_*` | 5 | 4 selectable forward walk anchors + 1 seam-check reference |

## AI Harvest Forward Walk Anchors

아래 5개 포즈는 `Reface_FR90_MotionPattern_v8_RightFacingYaw_ComPoseCleanup.casc`의 걷기 구간에서 다시 수확했다.

이 포즈들은 최종 정면 걷기 루프 품질을 검증하기 위한 새 기준 후보이다. 기존 `forward_walk_loop_*` dense 포즈를 그대로 대체 완료했다고 보지는 않는다. 자동 생성에는 서로 다른 보행 phase만 선택하고, loop close용 left contact는 seam/similarity 확인용으로만 둔다.

| poseId | source frame | role | phase | support foot | note |
|---|---:|---|---|---|---|
| `ai_harvest_forward_walk_left_contact_fr90_v8_f029` | 29 | left contact | contact | left | loop start contact candidate |
| `ai_harvest_forward_walk_left_passing_fr90_v8_f038` | 38 | left passing | passing | left | left support passing candidate |
| `ai_harvest_forward_walk_right_contact_fr90_v8_f043` | 43 | right contact | contact | right | support switch candidate |
| `ai_harvest_forward_walk_right_passing_fr90_v8_f052` | 52 | right passing | passing | right | right support passing candidate |
| `ai_harvest_forward_walk_left_contact_loop_close_fr90_v8_f060` | 60 | left contact loop close | contact | left | seam check only; near-duplicate of left contact |

## 사용 규칙

- 정면 걷기 루프는 우선 위 `ai_harvest_forward_walk_*` 중 canonical phase anchor만 사용한다.
- `ai_harvest_forward_walk_left_contact_loop_close_fr90_v8_f060`은 `ai_harvest_forward_walk_left_contact_fr90_v8_f029`와 같은 left contact phase로 본다. 이 포즈는 loop seam / similarity 검증 참고로만 남기고, 자동 생성에서는 별도 anchor로 배치하지 않는다.
- 기존 `forward_walk_loop_*` 포즈는 공식 DB에서 제거되었으므로 새 생성 플랜에서 직접 참조하지 않는다.
- Bezier로 많은 중간 포즈를 강제하기보다, sparse anchor 사이를 Cascadeur AI Inbetweening / AutoPhysics가 풀도록 한다.
- `ai_harvest_forward_walk_*`는 오른쪽 진행 결과에서 수확한 포즈이므로, 최종 생성에서는 COM/facing policy가 방향 책임을 가져야 한다.
- visual approval 전에는 `ai_harvest_forward_walk_*`를 대량 생산 표준으로 간주하지 않는다.

## 색인 규칙

현재 색인은 다음 절차로 갱신했다.

1. `Local\Scripts\Archive\build_pose_database_index.py`
2. `Local\Scripts\build_minimal_ai_harvest_enriched_pose_index_v1.py`

`pose-database-index.enriched.json`은 현재 minimal enriched 상태이다. 이전 dense forward-walk similarity report는 제거된 포즈 기준이므로 더 이상 사용하지 않는다.

다음 루프 검증이 끝나면 새 `ai_harvest_forward_walk_*` 기준으로 similarity / visual score / foot-contact score를 다시 계산해야 한다.

## 다음 작업

1. `ai_harvest_forward_walk_*` canonical phase anchor와 GASP `MH_M_Neutral_Walk_Loop_F` trajectory로 정면 걷기 루프 CASC를 생성한다.
2. COM 이동, 발 교차, 지지발 미끄러짐, 몸 흔들림, loop closure를 검증한다.
3. 결과가 좋으면 canonical phase anchor를 공식 forward walk 표준으로 확정한다.
4. 결과가 부족하면 최근 L/R/BL/BR 결과물에서 추가 후보를 1~2개만 더 수확한다.
