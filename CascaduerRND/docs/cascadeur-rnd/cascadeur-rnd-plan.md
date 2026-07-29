# Cascadeur R&D Plan

> **R&D 트랙: A** — AI Inbetweening + 가이드포즈. [트랙 구분](../cascadeur-rnd-tracks.md)

> 2026-06-19 현재 해석:
> 현재 활성 목표는 Cascadeur AI Inbetweening / AutoPhysics로 보기 좋은 루프 또는 브릿지 구간을 만들고,
> UE/GASP trajectory 분석과 Motion Pattern Learning을 사용해 필요한 guide pose를 직접 만들 수 있는지 검증하는 것이다.
>
> 1차 트랙은 [cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md](./cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md)에서 관리한다.
> [cascadeur-rnd-template-assembly-plan.md](./cascadeur-rnd-template-assembly-plan.md)는 현재 활성 제작 트랙이 아니라 보류된 미래 후보로 둔다.

## 2026-06-16 현재 활성 방향

현재 R&D 방향:

1. 먼저 AI Inbetweening / AutoPhysics로 자연스러운 루프 구간을 만든다.
2. 루프 구간이 PostAutoPhysics 기준으로 어느 프레임에서 자연스럽게 반복되는지 고정한다.
3. 그 구간을 템플릿 후보로 자르고, 잘 교차되는 contact / passing / support phase 포즈를 PoseDatabase 후보로 수확한다.
4. 필요한 guide pose가 없으면 기존 PoseDatabase 포즈를 억지로 재사용하지 않고, 실제 motion pattern을 기준으로 AI/procedural guide pose 생성을 실험한다.
5. 생성 결과는 발자국, plant drift, COM 진행, loop seam, torso/weapon 기준점, viewport 육안 판정으로 검증한다.

기존 PoseDatabase 자동화의 위치:

- v32~v54 라인은 PoseDatabase 추출, enriched index, pose placement plan, COM pass, sanity check라는 유용한 기반을 남겼다.
- 동시에 독립 선택된 정지 포즈만으로는 연속 로코모션이 자동으로 성립하지 않는다는 품질 한계도 드러냈다.
- 따라서 이후 작업은 이 기반을 재사용하되, 독립 포즈 픽을 메인 제작 모델로 보지 않는다.

AI Inbetweening / AutoPhysics의 위치:

- 기존 CASC 생성에서 이미 하던 `AI / Bezier / Classic / FK / IK` section 설정 단계에 AI Inbetweening과 AutoPhysics 적용을 명시적으로 추가한다.
- 직접 authored key와 직접 수정하는 bone/transform 수를 줄여, AI Inbetweening과 AutoPhysics가 중간 체중 이동, 발 스윙, 골반 상하, 관성을 만들 공간을 남긴다.
- 사람이 key를 많이 박아 "정답 애니메이션"을 만드는 것이 아니라, Cascadeur가 풀기 좋은 sparse scene을 세팅하는 것을 목표로 한다.
- AutoPhysics는 최종 마감 단계로 사용하되, 궤적 이탈이나 발 미끄러짐을 만드는지 반드시 검증한다.

Loop Harvest Plan의 위치:

- `cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md`는 현재 1차 활성 트랙이다.
- 이 문서는 "AI Inbetweening / AutoPhysics로 이쁜 루프를 만들 수 있는가"와 "어느 구간을 템플릿으로 수확할 수 있는가"를 관리한다.
- 현재 정면 걷기 실험은 이 트랙에 속한다.

Template Plan의 위치:

- `cascadeur-rnd-template-assembly-plan.md`는 현재 활성 제작 문서가 아니다.
- 이 문서는 당시의 미래 조립 아이디어를 보존하는 보류 문서다.
- 지금은 템플릿 조립보다 AI Inbetweening / AutoPhysics loop harvest와 guide pose 직접 생성 검증을 우선한다.
- template assembly를 다시 활성화하려면 먼저 현재 트랙에서 검증된 루프/브릿지/guide pose 후보가 충분히 쌓여야 한다.

## Cascadeur 작업 폴더 기준

| 폴더 | 용도 |
|------|------|
| `.\Cascadeur_Animater` | 애니메이터가 전달한 원본 `.casc` 파일을 보관한다. Codex 자동화의 기준 소스 입력으로 사용한다. |
| `.\Cascadeur_Auto_Result` | Codex/Cascadeur 자동화가 만든 중간 결과와 검증용 `.casc` 파일을 저장한다. |
| `.\Cascadeur_PoseDatabase` | 원본 또는 검증 결과에서 추출한 1프레임 PoseDatabase 후보 `.casc`를 저장한다. |
| `.\UE_Sequence_Trajectory` | UE `AnimSequence`에서 추출한 trajectory/transition 분석 데이터를 저장한다. |

애니메이터 원본과 Codex 자동 생성 결과를 섞지 않는다. 애니메이터가 새 파일을 주면 `Cascadeur_Animater`에 먼저 저장하고, 자동화 결과는 `Cascadeur_Auto_Result` 또는 `Cascadeur_PoseDatabase`에 별도로 생성한다.
PoseDatabase 후보를 새로 추출할 때의 기본 입력은 항상 `.\Cascadeur_Animater`에 있는 애니메이터 원본 `.casc` 파일이다. `Cascadeur_Auto_Result`의 실험 결과물을 다시 포즈 추출 소스로 쓰는 경우에는 검증 목적과 원본 계보를 문서에 별도로 남긴다.

| 날짜         | 작성자         | 내용                                                                                  |
| ---------- | ----------- | ----------------------------------------------------------------------------------- |
| 2026-05-12 | Codex       | Cascadeur 자동화 R&D 계획 문서를 Plan / Fail / Success 체계로 통합하기 위한 Plan 문서 신설               |
| 2026-05-12 | Codex       | 통합 완료된 기존 R&D 문서 삭제 전제로 운영 기준 갱신                                                    |
| 2026-05-29 | 김재우 / Codex | R&D 배경과 제작 목적을 히스토리 문서로 분리하고 Plan 문서에서 현재 활성 방향을 명시                                 |
| 2026-05-29 | 김재우 / Codex | UE AnimSequence 분석 데이터와 PoseDatabase, Cascadeur AI inbetweening을 연결하는 자동생산 검증 계획 추가 |
| 2026-05-29 | 김재우 / Codex | 자유이동 8방향, 스트레이프 8방향, 가드 자유/스트레이프 확장 검증 순서 정리                                        |
| 2026-05-29 | 김재우 / Codex | 자유이동 방향 파생은 기존 검증 방식을 유지하고 스트레이프 제작 방식과 분리                                          |
| 2026-05-29 | 김재우 / Codex | PoseData 후보 추출 기준과 AI 포즈 선택 기준 추가                                                   |
| 2026-05-29 | 김재우 / Codex | PoseDatabase 부족 상태에서의 자동생산 테스트 결과와 다음 제작 반영 기준 추가                                     |
| 2026-06-02 | 김재우 / Codex | UE 시퀀스 전환 데이터 기반 제작 시 연속 authored pose key 금지 규칙 추가                                      |
| 2026-06-02 | 김재우 / Codex | PoseDatabase 후보 추출 시 애니메이터 원본 `.casc` 경로를 기본 입력으로 사용하는 규칙 추가                           |
| 2026-06-09 | 김재우 / Codex | 다음 R&D 후보 추가 — UE 로코모션 하체/COM 보존 + 애니메이터 전투 상체 오버레이 방식 검증 |
| 2026-06-11 | 김재우 / Claude | R&D 재점검 — 주기/비주기 모션 분리, 사이클 템플릿 + 엔드포인트 포즈 2개 기반 생성 방향 후보 추가 |
| 2026-06-12 | 김재우 / Claude | 템플릿 조립 파이프라인 전용 문서 신설 — 트랜잭토리 의도 추출 + 템플릿 축적 + 별도 트랙 실측 수혈. 2026-06-11 섹션의 "주기 모션 = 템플릿 필수" 전제 일부 수정 |
| 2026-06-15 | 김재우 / Codex | 기존 PoseDatabase/trajectory 기반 CASC 생성 방식을 유지하되, 직접 key/bone 수정량을 줄이고 AI Inbetweening + AutoPhysics 보정 레이어를 추가하는 하이브리드 방향으로 현재 활성 방향 갱신 |
| 2026-06-16 | 김재우 / Codex | R&D 목표를 1차 AI Inbetweening/AutoPhysics 루프 수확 트랙과 2차 템플릿 trajectory 조립 트랙으로 분리. 현재 정면 걷기 실험은 1차 루프 수확 트랙으로 재분류 |

## 현재 활성 방향

현재 활성 R&D 방향은 **PoseDatabase/trajectory 기반 CASC 생성 + AI Inbetweening/AutoPhysics 보정 하이브리드**이다.

목표는 GASP 모션매칭 풀에서 실제 제작 대상으로 정리될 전투자세/가드용 풀바디 로코모션을 사람이 모두 처음부터 만들지 않고, 애니메이터가 만든 기준 모션과 PoseDatabase, UE trajectory 분석, Cascadeur AI Inbetweening, AutoPhysics를 조합해 대량 생산할 수 있는지 검증하는 것이다.

현재 문서에서 활성 방향으로 보는 항목은 `1. UE AnimSequence 분석 기반 PoseDatabase 자동생산`을 확장한 하이브리드 생성 흐름이다. 기존 PoseDatabase 선택/배치, trajectory 분석, sanity check는 유지하되, CASC 생성 시 직접 key와 직접 수정 bone/transform 수를 줄이고 AI Inbetweening과 AutoPhysics가 보간·마감할 공간을 남기는 것을 추가 원칙으로 둔다.

관련 히스토리는 [Cascadeur R&D 히스토리](../cascadeur-rnd-records/cascadeur-rnd-history.md)에 기록한다.

## 문서 분류 기준

- Plan: 앞으로 무엇을 검증할지, 어떤 순서로 진행할지, 성공 기준이 무엇인지 적는다.
- Fail Notes: 실패했거나 다시 사용하면 위험한 접근을 기록한다.
- Success Notes: 검증이 끝나고 다음 작업에서 다시 사용해도 되는 제작 규칙과 R&D 내부 자동화 절차를 기록한다.
- History: 지금까지의 시행착오와 의사결정 흐름을 한글 히스토리로 기록한다.

## 현재 검증 순서

1. 현재 보유한 PoseDatabase 후보와 UE trajectory 분석 자산으로 기존 방식의 CASC 생성 흐름을 유지한다.
2. 같은 입력에서 authored key 수와 직접 수정 bone/transform 수를 줄인 sparse 버전을 만든다.
3. sparse key 사이 구간에 AI Inbetweening을 적용한다. 하체/골반/발은 AI 대상으로 두고, 상체/무기/손은 Classic/FK 또는 별도 보호 대상으로 분리한다.
4. AutoPhysics/Snap을 마감 단계로 적용해 물리감과 무게감을 보정한다.
5. 기존 검증 지표(발 미끄러짐, COM 진행, loop seam, 지지발 연속성, 골반 yaw, jerk)와 viewport 리뷰로 기존 방식 대비 품질 개선 여부를 비교한다.
6. 결과가 좋으면 해당 key 배치, section 설정, 포즈 조합, 보폭/위상 정보를 Success Notes와 PoseDatabase/템플릿 후보로 회수한다.
7. 이 하이브리드 방식이 안정화된 뒤에만 template assembly를 다시 검토한다. 현재는 `cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md`와 Motion Pattern Learning을 우선한다.

## 1. UE AnimSequence 분석 기반 PoseDatabase 자동생산

목표는 UE의 기존 `AnimSequence`를 입력으로 받아, 모션의 구조를 분석하고, 그 결과를 바탕으로 PoseDatabase에서 적절한 포즈를 찾아 Cascadeur 타임라인에 배치한 뒤, 비어 있는 구간은 Cascadeur AI inbetweening으로 연결하는 제작 흐름을 검증하는 것이다.

전제:

- 전투자세/가드 로코모션에 사용할 PoseDatabase가 충분히 쌓여 있다.
- 작업자는 Codex에게 어떤 UE `AnimSequence`를 기준으로 만들지 알려준다.
- Codex는 해당 `AnimSequence`에서 trajectory와 모션 메타데이터를 추출한다.

UE `AnimSequence`에서 추출해야 하는 데이터:

1. root trajectory
2. facing direction
3. speed curve
4. angular velocity
5. foot contact 후보
6. left/right support phase
7. motion type: idle / walk / run / sprint / start / stop / turn
8. loop 여부와 loop seam
9. direction mode: forward / backward / strafe / diagonal / curve

추론 규칙:

- 프레임 수와 root trajectory로 Cascadeur 작업 파일의 전체 길이와 이동 경로를 결정한다.
- 이동 방향과 facing direction을 비교해 forward, backward, strafe, diagonal, curve 성격을 판단한다.
- speed curve와 파일명 힌트를 함께 사용해 걷기, 달리기, 스프린트, 시작, 정지 계열을 분류한다.
- angular velocity를 프레임 단위가 아니라 짧은 윈도우 평균으로 분석해 회전 시작, 회전 중간, 회전 종료 구간을 찾는다.
- foot contact와 support phase 후보를 사용해 contact, passing, weight shift 포즈를 배치할 프레임을 고른다.
- 파일명은 보조 힌트로만 사용하고, 실제 판단은 trajectory, facing, speed, angular velocity를 우선한다.

PoseDatabase 적용 방식:

- contact, passing, turn start, turn apex, turn end, start, stop, loop seam처럼 의미 있는 프레임에만 핵심 포즈를 배치한다.
- 모든 프레임에 포즈를 꽂지 않는다.
- 포즈가 들어가지 않는 구간은 Cascadeur AI inbetweening 또는 section interpolation으로 이전 포즈와 이후 포즈 사이를 연결한다.
- 발 접지, loop seam, 회전 시작/끝 프레임은 AI가 과하게 바꾸지 않도록 고정 또는 우선 보존 대상으로 취급한다.

UE 시퀀스 전환 데이터 기반으로 실제 애니메이션을 만들 때도, Codex가 배치하는 authored pose key는 연속 프레임에 직접 꽂지 않는다. 예를 들어 3, 4, 5프레임을 모두 직접 pose key로 배치하는 방식은 금지하고, 3프레임과 5프레임만 핵심 포즈로 배치한 뒤 4프레임은 Cascadeur AI inbetweening 또는 Bezier 보간이 채우는 구조로 둔다. 입력 transition 데이터가 연속 프레임 단위로 들어와도 그대로 키를 촘촘히 복사하지 않고, 의미 있는 핵심 포즈로 압축한 다음 포즈 사이에 최소 1프레임 이상의 AI/Bezier 보간 여유를 남긴다.

2026-05-29 검증 반영:

워크 턴 `AnimSequence`와 기존 테스트용 PoseDatabase를 사용한 자동생산 테스트에서, 포즈를 sparse key로 배치하고 AI inbetweening을 적용하는 흐름 자체는 검증 가치가 있었다. 다만 현재 PoseDatabase 후보가 실제 UE 트랜잭토리의 각 프레임 조건을 설명하기에 부족했기 때문에, 결과는 정상적인 걷기보다는 제한된 포즈 조각을 이동 경로 위에 얹은 형태에 가까웠다.

이 결과는 "PoseDatabase 포즈를 그대로 프레임에 박는 방식이 틀렸다"는 의미가 아니다. 다음 제작에서도 PoseDatabase 포즈는 그대로 배치한다. 대신 배치 전에 해당 프레임의 `pose_role`, `support_foot`, `direction_mode`, `move_direction`, `facing_direction`, `motion_type`, 회전 변화량, 이전/다음 포즈와의 연결성을 기준으로 현재 포즈가 그 프레임에 들어갈 수 있는지 판단해야 한다.

Cascadeur AI inbetweening은 부족하거나 잘못 배치된 핵심 포즈를 정상 보행으로 고쳐 주는 단계가 아니다. 충분한 PoseDatabase와 올바른 핵심 포즈 배치가 먼저 있어야, 비어 있는 구간을 자연스럽게 보간하는 역할을 할 수 있다.

따라서 다음 자동생산 테스트 전에는 먼저 대상 모션 계열을 설명할 수 있을 만큼 PoseDatabase 후보를 늘린다. 특히 left/right contact, toe off, passing, weight shift, turn start, turn apex, turn end가 이동 방향별로 충분히 있어야 하며, 후보가 부족한 구간은 자동생산 결과 품질 저하 원인으로 기록한다.

PoseData 후보 추출 기준:

PoseDatabase는 정확히 맞는 정답 포즈를 모아두는 저장소가 아니다. 애니메이터가 만든 `.casc` 또는 AI/Cascadeur로 만든 검증용 `.casc`에서, 이후 AI가 선택할 수 있도록 의미가 선명한 후보 포즈를 태그와 함께 모아두는 저장소다.

현재 추출된 PoseDatabase 후보의 원본 파일, 출력 파일명, 원본 프레임, 포즈 역할은 [Cascadeur R&D PoseDatabase](./cascadeur-rnd-pose-database.md)에 기록한다.

후보로 뽑는 프레임:

- 원본 시작 프레임과 원본 마지막 프레임. 이 두 프레임은 포즈 품질 점수와 무관하게 반드시 추출한다. 시작/끝 포즈는 다음 구간과 접속할 때 실제 지지발, 스윙발, COM 회전, 무기 방향을 확인하는 endpoint 기준이므로 후보 추출 로직에서 제외하면 안 된다.
- left/right foot contact, toe off, passing pose, weight shift처럼 보행 이벤트가 분명한 프레임
- pelvis가 한쪽 다리에 가장 많이 실린 프레임
- turn start, turn apex, turn end처럼 회전 의도가 분명한 프레임
- start anticipation, stop settle, loop seam 직전/직후처럼 상태 전환 기준점이 되는 프레임
- 전투자세, 가드자세, 검 방향, 상체 실루엣이 가장 명확하게 읽히는 프레임
- AI inbetweening이 이전/이후 구간을 자연스럽게 연결할 기준점으로 삼기 좋은 프레임

후보에서 제외하는 프레임:

- 발이 애매하게 떠 있는데 contact처럼 보이는 프레임
- inbetween 중간이라 동작 의미가 약한 프레임
- 무기 방향, 손목, 팔꿈치, 무릎, spine, pelvis가 순간적으로 깨지거나 튄 프레임
- 이전/다음 프레임과 비교했을 때 노이즈성 변화만 큰 프레임
- 같은 의미와 같은 방향의 포즈가 이미 충분한데 중복으로만 늘어나는 프레임

각 PoseData 후보는 프레임 번호만 저장하지 않고 최소한 다음 태그를 함께 가진다.

```text
pose_role: left_contact / right_contact / toe_off / passing / weight_shift / turn_start / turn_apex / turn_end / start_anticipation / stop_settle / loop_seam
motion_type: idle / walk / run / sprint / start / stop / turn
direction_mode: free / strafe / diagonal / curve
move_direction: forward / back / left / right / forward_left / forward_right / back_left / back_right
facing_direction: forward / back / left / right / diagonal
support_foot: left / right / both / none
upper_body_type: combat / guard
weapon_direction: diagonal_up / forward / guard_center / unknown
quality_note: stable / needs_review / rejected
source_casc: ...
source_frame: ...
```

AI 포즈 선택 기준:

AI는 "정확히 맞는 포즈"를 찾는 것이 아니라, 현재 가진 PoseDatabase 안에서 입력 `AnimSequence`의 해당 프레임을 가장 덜 틀리게 설명하는 후보를 고른다.

선택 순서:

1. UE `AnimSequence`의 현재 프레임 역할을 먼저 판단한다.
2. 현재 프레임의 trajectory, facing, speed, angular velocity, support phase, contact 후보를 벡터화한다.
3. PoseDatabase 후보 중 같은 `pose_role`과 `support_foot`을 우선 후보군으로 좁힌다.
4. `direction_mode`, `move_direction`, `facing_direction`, `motion_type`, `upper_body_type`, `weapon_direction`이 가까운 후보에 점수를 준다.
5. 이전/다음 선택 포즈와 pelvis, spine, foot, weapon 방향이 과하게 튀는 후보는 감점한다.
6. 정확히 맞는 후보가 없으면 가중치가 높은 항목부터 유지하고, 덜 중요한 항목은 포기한다.

가중치 방향:

- contact 프레임은 support foot, 발 접지 안정성, foot sliding risk를 최우선으로 본다.
- passing과 weight shift는 pelvis 위치, support phase, 다음 contact로 이어지는 흐름을 우선한다.
- turn apex는 angular velocity, pelvis yaw, facing 변화량을 우선한다.
- strafe는 이동 방향보다 facing 방향 유지와 상체 실루엣을 더 중요하게 본다.
- 자유이동은 이동 방향, pelvis 진행감, 발 접지 흐름을 더 중요하게 본다.
- 전투자세와 가드는 무기 방향, 손 위치, 상체 실루엣이 무너지지 않는 것을 강하게 본다.

예시 점수 구조:

```text
pose_score =
  frame_role_match
+ support_foot_match
+ direction_similarity
+ facing_similarity
+ speed_type_match
+ angular_velocity_match
+ upper_body_type_match
+ weapon_direction_match
- transition_discontinuity
- foot_sliding_risk
```

이 기준은 초기에는 정성적 판단과 AI 추론 규칙으로 사용한다. 이후 이전 테스트 산출물과 애니메이터 산출물에서 "UE 입력 프레임 조건"과 "AI가 실제로 선택한 PoseData"의 쌍을 누적하고, 반복적으로 좋은 결과를 낸 기준만 수치화한다.

성공 기준:

- 입력 `AnimSequence`와 동일한 프레임 수를 가진 Cascadeur 작업 파일을 만들 수 있다.
- root trajectory와 facing 방향이 입력 `AnimSequence`의 의도와 일치한다.
- 주요 contact, passing, turn, loop seam 프레임에 PoseDatabase 포즈가 안정적으로 배치된다.
- 포즈 사이의 빈 구간이 Cascadeur AI inbetweening으로 자연스럽게 이어진다.
- UE로 다시 가져왔을 때 발 미끄러짐, root motion 깨짐, loop seam 튐, 무기 방향 붕괴가 허용 범위 안에 있다.

### 2026-06-09 다음 시도 후보: UE 하체 보존 + 전투 상체 오버레이

이 항목은 현재 PoseDatabase 기반 전신 재구성 방식이 발 접지와 이음매에서 반복적으로 불안정한 문제를 피하기 위한 다음 R&D 후보이다. 확정 제작 규칙이 아니라, 다음 세션에서 우선 검증할 가설로 둔다.

가설:

1. UE 로코모션 `AnimSequence`를 Cascadeur `.casc`로 가져온다.
2. root trajectory, COM, pelvis, thigh, calf, foot, toe 계열은 UE 원본 값을 그대로 유지한다.
3. 애니메이터가 만든 전투 걷기 원본에서 spine 이상 상체, 팔, 손, 무기 계열만 프레임별로 덮어쓴다.
4. 인비트위닝은 기본적으로 사용하지 않는다. 베이스가 이미 완성된 UE 로코모션이므로, 빈 구간을 새로 보간하기보다 원본 타임라인 위에 상체 레이어를 오버레이하는 것을 우선한다.

목표:

- 발 접지와 이동량은 UE/GASP 원본이 담당하게 하여 발 미끄러짐 리스크를 줄인다.
- 전투자세, 어깨, 팔, 손, 무기 실루엣은 애니메이터 원본의 상체 움직임을 사용해 확보한다.
- PoseDatabase 기반 전신 포즈 재구성에서 발생한 접합부 속도 불연속, loop seam 오판, foot phase 래핑 문제를 우회할 수 있는지 확인한다.

초기 테스트 범위:

1. `MH_M_Neutral_Walk_Reface_Start_F_L_090` 또는 동일 계열 UE L 이동 시퀀스를 Cascadeur로 가져온다.
2. 하체/COM/pelvis/root 계열 키는 수정 금지 대상으로 둔다.
3. `AS_M_Combat_Walk_Loop_F` 또는 애니메이터가 지정한 전투 걷기 원본에서 spine, chest, clavicle, upperarm, forearm, hand, weapon 계열만 복사한다.
4. 상체 오버레이 후 0~20 회전 접합부, 70~90 걷기 루프, 96프레임 이후 구간을 확인한다.

검증 기준:

- 발 미끄러짐이 UE 원본 수준으로 유지되는지 확인한다.
- COM/pelvis/root motion이 UE 원본과 동일하게 남아 있는지 확인한다.
- spine 이상 상체가 전투자세 실루엣을 제공하는지 확인한다.
- 손과 무기가 하체 이동에 끌려다니지 않고 애니메이터 원본의 의도를 유지하는지 확인한다.
- pelvis를 덮어야만 상체가 자연스러운지, 아니면 spine 이상만으로 충분한지 별도 비교한다.

주의:

- "허리부터 덮기"라고 표현하더라도 pelvis를 바로 덮으면 발 접지가 다시 깨질 수 있다. 첫 시도에서는 pelvis를 보존하고 spine 계열부터 오버레이한다.
- 이 방식은 PoseDatabase 전신 재구성을 폐기한다는 뜻이 아니다. 일정 압박이 큰 로코모션 대량 제작에서 더 안정적인 우회로가 되는지 검증하는 별도 후보이다.

## 2. 자유이동 8방향 PoseDatabase 검증

목표는 애니메이터가 만든 전투자세 자유이동 앞으로 걷기 기준 모션을 사용해 나머지 7방향 Cascadeur 파일을 만들고, 그 8방향 결과에서 포즈를 추출해 워크 계열 자동생산 품질을 확인하는 것이다.

자유이동은 예전에 검증한 Front 기준 방향 파생 방식을 그대로 사용한다. 즉, Front 기준 `.casc`에서 Center of mass 진행 방향과 trajectory를 조정해 Left, Right, Back, diagonal 계열을 만든다. 이 규칙은 자유이동용으로만 유지한다.

다음 검증:

1. 전투자세 자유이동 앞으로 걷기 `.casc`를 기준 입력으로 받는다.
2. 기존 Front 기준 방향 파생 규칙으로 나머지 7방향 `.casc`를 만든다.
3. 8개 방향 `.casc`에서 contact, passing, weight shift, turn, loop seam 포즈를 최대한 많이 추출한다.
4. 추출한 포즈를 PoseDatabase로 구성한다.
5. UE 워크 AnimSequence 하나를 입력으로 가져온다.
6. `1. UE AnimSequence 분석 기반 PoseDatabase 자동생산` 방식으로 Cascadeur 작업 파일을 만든다.
7. UE로 다시 가져와 품질을 확인한다.

성공 기준:

- 자유이동 8방향 `.casc`가 모두 같은 기준 캐릭터와 리깅 구조를 유지한다.
- 방향별 포즈가 전투자세를 유지하면서도 발 접지와 무게중심이 납득 가능하다.
- 추출한 PoseDatabase로 만든 워크 시퀀스가 최소 검증용 품질을 만족한다.

## 3. 스트레이프 8방향 PoseDatabase 검증

목표는 애니메이터가 제공하는 스트레이프 전투걷기 7방향과 기존 기준 방향을 사용해 스트레이프 PoseDatabase를 확장하고, UE 스트레이프 AnimSequence 자동생산 품질을 확인하는 것이다.

스트레이프는 자유이동 Front 기준 파생 방식으로 만들지 않는다. 이동 방향과 facing 방향이 분리되어 있기 때문에 애니메이터가 제공한 스트레이프 7방향을 기준 소스로 사용한다.

다음 검증:

1. 애니메이터가 제공한 스트레이프 전투걷기 7방향 `.casc`를 받는다.
2. 기존 기준 방향과 합쳐 스트레이프 8방향 포즈 소스를 구성한다.
3. 각 방향에서 contact, passing, weight shift, turn, loop seam 포즈를 최대한 많이 추출한다.
4. UE 스트레이프 AnimSequence 하나를 입력으로 가져온다.
5. `1. UE AnimSequence 분석 기반 PoseDatabase 자동생산` 방식으로 Cascadeur 작업 파일을 만든다.
6. UE로 다시 가져와 품질을 확인한다.

성공 기준:

- 이동 방향과 facing 방향이 분리된 스트레이프 특성이 유지된다.
- 하체는 이동 방향을 설득력 있게 보여주고, 상체는 전투 facing을 유지한다.
- 스트레이프 PoseDatabase로 만든 결과가 자유이동 PoseDatabase만 사용한 결과보다 명확히 낫다.

## 4. 가드 자유이동/스트레이프 확장

가드 로코모션은 자유이동과 스트레이프에서 검증한 절차를 구분해서 반복한다. 가드 자유이동은 자유이동 Front 기준 파생 방식을 따른다. 가드 스트레이프는 애니메이터가 제공한 스트레이프 방향 소스를 기준으로 한다.

순서:

1. 가드 자유이동 기준 모션 확보
2. 가드 자유이동 8방향 `.casc` 생성
3. 가드 자유이동 PoseDatabase 추출
4. UE 가드 자유이동 AnimSequence 자동생산 검증
5. 가드 스트레이프 8방향 `.casc` 수급
6. 가드 스트레이프 PoseDatabase 추출
7. UE 가드 스트레이프 AnimSequence 자동생산 검증

성공 기준:

- 가드 상태의 검 위치와 방어 실루엣이 방향 전환 중에도 유지된다.
- 자유이동과 스트레이프 모두에서 발 접지, root motion, loop seam이 허용 범위 안에 있다.
- 가드 PoseDatabase가 전투자세 PoseDatabase와 분리된 제작 자산으로 관리 가능하다.

## 5. 자동화 인터페이스

목표는 Codex/Claude/스크립트가 같은 작업 명세를 실수 없이 실행할 수 있도록 작업 입력 형식을 정리하는 것이다.

필수 입력 정보:

- 입력 UE `AnimSequence`
- 사용할 PoseDatabase 종류: 전투자세 자유이동 / 전투자세 스트레이프 / 가드 자유이동 / 가드 스트레이프
- 출력 `.casc` 이름
- 출력 UE AnimSequence 이름
- 프레임 범위
- motion type 힌트
- direction mode 힌트
- inbetweening 방식: Cascadeur AI / section interpolation / manual
- root motion bake 옵션

이 인터페이스는 바로 UI를 만든다는 뜻이 아니라, 자동화 명세의 안정성을 먼저 검증하기 위한 계획이다.

## 운영 규칙

1. 새 R&D 주제는 먼저 이 문서에 목표, 전제, 성공 기준을 추가한다.
2. 실패한 접근은 `../cascadeur-rnd-records/cascadeur-rnd-fail-notes.md`에 원인과 재시도 금지 조건을 적는다.
3. 검증이 끝난 접근은 `../cascadeur-rnd-records/cascadeur-rnd-success-notes.md`에 재사용 가능한 규칙으로 적는다.
4. R&D 내부 자동화 절차가 검증되면 `../cascadeur-rnd-records/cascadeur-rnd-success-notes.md`에 흡수한다.
5. 디자이너 또는 외부 작업자가 그대로 따라 할 절차가 필요하면 `docs/animation/cascadeur-use-guides/` 아래 전용 가이드에 작성한다.
6. PoseDatabase 파일이 추가, 삭제, 재추출, 이름 변경, 색인 갱신되면 `cascadeur-rnd-pose-database.md`를 현재 파일 기준으로 전체 재작성한다. 이 문서는 히스토리가 아니라 현재 인벤토리이므로 갱신 날짜, 이전 포즈 목록, 레거시 목록을 남기지 않는다.

## 2026-06-04 AS_M_Combat_Walk_Loop_F 레이어별 AI 섹션 관찰 메모

이 항목은 현재 즉시 적용할 확정 규칙이 아니라, 애니메이터가 새로 전달한 `AS_M_Combat_Walk_Loop_F.casc`의 타임라인 구성을 보고 정리한 후속 R&D 후보이다.

우선 새 정면걷기 파일에서 PoseDatabase를 다시 뽑고, 현재 보유한 `MH_M_Neutral_Walk_Reface_Start_F_L_090` transition 데이터로 정상적인 CASC가 생성되는지 확인한다. 그 결과가 안정적이면 아래의 부위별 AI 섹션 정책을 자동 생성 파이프라인에 적용해볼 수 있다.

관찰 내용:

- 애니메이터는 전신을 하나의 AI 구간으로 처리하지 않고, 신체 부위별로 AI 또는 Walk 섹션을 다르게 나누었다.
- 다리와 발은 보폭, contact, passing, support timing을 기준으로 짧은 Walk 구간을 반복 배치했다. 발 접지와 미끄러짐 방지가 가장 중요한 레이어로 보인다.
- 손, 팔, 무기 계열은 다리보다 더 촘촘하게 중간 키가 들어가 있다. 전투 걷기에서 손과 무기 위치가 깨지면 포즈 인상이 바로 무너지기 때문에, AI 보간에 전부 맡기지 않고 관계를 자주 고정한 것으로 보인다.
- 골반, 몸통, 머리 계열은 상대적으로 긴 구간으로 유지되어 있다. 상체 흐름은 너무 촘촘히 끊기보다 긴 호흡으로 보간해 흔들림을 줄이는 의도로 보인다.
- 0~15프레임 근처는 반복 Walk 패턴과 성격이 다른 준비 구간처럼 보인다. 루프 시작 안정화, 초기 자세 정렬, 손/무기/발 기준 세팅을 위한 구간일 가능성이 있다.

후속 적용 후보:

- COM position과 COM rotation은 현재 검증 중인 transition 기반 정책을 유지한다.
- PoseDatabase local transform 적용 뒤, 전체 타임라인에 같은 AI 섹션을 넣지 않는다.
- 다리와 발 레이어는 contact, passing, support frame 사이를 Walk AI 섹션으로 나눈다.
- 손, 팔, 무기 레이어는 손과 무기 관계가 깨지지 않도록 더 촘촘한 키 또는 별도 보간 섹션을 유지한다.
- 골반, 몸통, 머리 레이어는 긴 구간으로 부드럽게 보간하되, transition 방향 전환이나 loop seam에서는 필요한 키만 고정한다.
- 이 정책은 새 PoseDatabase와 기존 transition 데이터로 정상 CASC 생성이 확인된 뒤 실험한다.

## 2026-06-11 R&D 재점검: 주기/비주기 모션 분리와 엔드포인트 포즈 2개 기반 생성

이 항목은 확정 제작 규칙이 아니라, 현재 R&D를 잠시 중단하고 생성 방식을 처음부터 다시 점검하면서 정리한 새 방향 후보이다.

### 재점검 배경

색인 기반 PoseDatabase 자동생산은 v32~v54까지 반복했지만 품질 한계에 반복적으로 부딪혔다. 실패 증상(틱장애 걷기, 콩콩이, 컨베이어벨트 마네킹, 팔 이상)은 전부 이음매 속도 불연속의 발현이었고, 근본 원인은 "정지 포즈를 프레임마다 독립 선택하고 AI 보간에 맡기는 구조" 자체가 애니메이션 생성 단위로 너무 작다는 점이었다 (관련: [cascadeur-rnd-current-generation-issue-brief-for-claude.md](../cascadeur-rnd-records/cascadeur-rnd-current-generation-issue-brief-for-claude.md)).

한편 가장 단순한 워크플로인 "시작 포즈 + 엔드 포즈 + AI 인비트위닝"은 걷기 같은 로코모션에서 균일한 결과가 나오지 않아 PoseDatabase 방향으로 우회했던 것인데, 이번 재점검에서 그 실패 원인을 다시 따져 보았다.

### 핵심 진단: 포즈 2개 방식이 실패한 건 도구 문제가 아니라 정보량 문제다

걷기 루프는 시작/엔드 포즈 사이에 "왼발-오른발-왼발"이라는 주기 리듬 정보가 필요한데, 포즈 2개에는 그 정보가 없다. AI 인비트위닝은 두 포즈 사이를 한 번의 부드러운 전환으로 해석하지, 걸음 수와 보폭 리듬을 발명해 주지 않는다. 이것은 인비트위닝 품질이 좋아져도 원리적으로 동일하다.

반대로 제자리 회전, 출발, 정지, 방향 전환 진입처럼 동작이 단일 아크인 비주기 모션은 포즈 2개 사이 보간으로 성립할 수 있는 영역이다.

따라서 모션을 두 종류로 분리한다.

```text
주기 모션 (걷기/뛰기/스프린트 루프, 아이들):
  리듬 정보가 필요하므로 애니메이터가 만든 사이클 템플릿을 기준으로 한다.

비주기 모션 (제자리 회전, 출발, 정지, 전환):
  시작 포즈 + 엔드 포즈 + AI 인비트위닝으로 자동 생성을 검증한다.
```

[cascadeur-rnd-ue-sequence-analysis.md](./cascadeur-rnd-ue-sequence-analysis.md) §6의 권장 제작 리스트 약 30개 기준으로 보면, 템플릿이 필요한 루프는 3개뿐이고 나머지 약 27개(출발/정지/회전/피벗)는 전부 비주기 모션이다.

### 비주기 모션 생성 구조: 재료 포즈 사전 × 파라미터

제자리 45도 Left 회전을 예로 들면, 엔드 포즈는 시작 포즈에서 COM yaw만 +45도 돌린 것이므로 새로 만들 포즈가 없다. 발 접지 상태 변형(왼발 접지로 끝, 오른발 접지로 끝, 걷기 contact에서 진입 등)도 양 끝에 어떤 포즈를 쓰는지의 조합일 뿐이다.

```text
재료 포즈 사전 (아이들, 왼발 contact, 오른발 contact, 필요 시 passing — 3~6개)
  × 각도 파라미터 (45/90/135...)
  × 시작/끝 발 상태 (포즈 선택으로 결정)
  = 수십 개 변형 클립 (전부 자동 생성)
```

재료 포즈는 사이클 템플릿에서 1회 추출하며, 추출 방식은 이미 검증된 `bake_pose_database_from_casc_frame.py` 흐름을 사용한다. 만들 변형 목록은 상상으로 정하지 않고 GASP가 실제로 가진 에셋 목록(예: `Walk_Turn_{L/R}_{45/90/135/180}_{Lfoot/Rfoot}`)을 미러링한다. 작은 각도 차이는 모션매칭 orientation warping이 흡수하므로 모든 조합이 필요한 것도 아니다.

### 기존 실패 방식과의 차이

이 구조는 PoseDatabase의 축소판이지만, 실패한 방식과 결정적 차이가 있다.

```text
실패한 방식:
  포즈 120개 + 색인으로 타임라인 내부 프레임마다 포즈를 독립 선택
  -> 이음매 속도 불연속이 구조적으로 발생

이번 후보:
  포즈 3~6개를 클립의 양 끝에만 사용
  -> 중간은 단일 아크라 AI 인비트위닝이 잘하는 영역
```

근거가 되는 기존 검증:

- 성공: 0~20프레임 방향 전환 스타트 클립은 20프레임 COM position/rotation만 바꾸면 solver가 전신을 자연스럽게 풀었다 (success-notes 2026-06-01). "엔드 포즈만 바꾸고 중간은 시스템에 맡긴다"가 짧은 비주기 구간에서 이미 성립했다.
- 한계: B 방향(180도)은 팔/무기 꼬임 때문에 자동 보정만으로 품질이 안 나왔다 (fail-notes 2026-06-02). 애니메이터 원본(90도 등)이 검증한 범위 안의 보간은 안전하지만, 원본보다 큰 회전의 외삽은 위험하다. 따라서 애니메이터 원본의 가치는 해당 각도 전용 템플릿이 아니라 자동 생성 결과의 품질 비교 기준 + 스타일 레퍼런스가 된다.

### 사이클 템플릿 요구사항 (정면 걷기 기준)

주기 모션용 템플릿을 애니메이터에게 요청할 때의 기준이다.

```text
클립 구조:
- Ho_BasePose_Final_002.casc 복사본 기준
- 완전한 보행 사이클 2회 (좌접지 -> ... -> 좌접지 -> ... -> 좌접지)
  사이클 1회면 이음매 검증이 안 되고, 2회면 내부에 같은 phase끼리 이어진 정답 데이터가 생긴다
- 시작/끝 포즈는 같은 phase, pelvis 2D 오차 1cm 이하
- +Z 직선 진행, 원점 시작, 정면 facing (방향 파생은 기존 COM 방식으로 자동화)
- 전 프레임에서 발/골반 데이터가 정상 평가되어야 함
  (AS_M_Combat_Walk_Loop_F는 130~160프레임 데이터가 비어 30프레임을 버렸다)
- 사이클 앞에 준비/정렬 구간을 넣지 않는다. 템플릿은 순수 루프만. 시작/정지는 별도 클립

속도/보폭:
- 교체 대상 UE/GASP 시퀀스의 평균 속도(cm/s)를 목표값으로 숫자로 전달
- 허용 오차 ±10% 권장. 넘으면 다른 속도 등급용으로 분류
- 속도가 다르면 COM이 포즈 리듬과 어긋나 발 미끄러짐이 구조적으로 발생한다.
  이 원칙은 현재도 유효하지만, 과거 fix-generation-cycle의 특정 v38 배치값은 더 이상 사용하지 않는다.

키/레이어 구조 (AS_M_Combat_Walk_Loop_F에서 관찰된 애니메이터 방식을 규칙으로 승격):
- 메인 키는 contact / passing 프레임에만. 중간을 촘촘히 채우지 않는다
- 다리/발 = contact 사이 짧은 Walk 섹션, 손/팔/무기 = 더 촘촘한 키,
  골반/몸통/머리 = 긴 구간 보간
- Weapon 레이어는 0프레임 키만 등 레이어 클린 유지

함께 전달받을 메타데이터:
- contact 프레임 표 (프레임 번호 + L/R + support foot)
- loop seam 프레임 명시 (추론 금지 — fail-notes 2026-06-10 endpoint 교훈)
- 의도 속도 (cm/s)
```

수령 후 자동화 측 검증: 루프 갭(pelvis 2D 오차 1cm 이하), 평균 속도 목표 ±10% 이내, 시작/끝 endpoint 포즈 무조건 추출, 전 프레임 발/골반 평가 정상 여부.

### 미리 알고 있는 기술 리스크

1. 발걸음 생성 여부: 아이들 -> 45도 회전 사이에는 실제로 발을 떼서 디디는 동작이 있어야 하는데, 인비트위닝이 발을 미끄러뜨리며 회전시킬 수 있다. 이 경우 중간에 passing 포즈 1개를 추가하는 보강을 검토한다. 보강도 재료 포즈 사전 안에서 해결한다.
2. 움직이던 상태에서의 진입: "걷기 -> 회전 -> 아이들" 같은 전환은 시작 시점에 걷기 속도를 갖고 들어와야 한다. 정지 포즈 2개만 주면 들어오는 운동량이 사라져 걷기 루프와 이었을 때 이음매에서 속도가 튈 수 있다. issue-brief에서 정리한 이음매 속도 연속성 측정을 검증 지표로 사용하고, 필요 시 COM 경로 키를 힌트로 주는 기존 기법을 적용한다.

### 다음 검증 후보

1. "전투 아이들 포즈 + COM yaw 45도 + AI 인비트위닝"으로 제자리 회전이 게임에 쓸 품질로 나오는지 확인한다. 비주기 모션 생성 가설의 가장 싼 첫 검증이다.
2. 발 미끄러짐이 보이면 중간 passing 포즈 1개 보강 버전과 비교한다.
3. 결과가 안정적이면 GASP turn-in-place 에셋 목록을 미러링한 변형 레시피 목록을 만든다.

이 방향은 기존 색인 기반 PoseDatabase 전신 재구성을 폐기한다는 뜻이 아니다. 주기 모션은 템플릿, 비주기 모션은 엔드포인트 포즈 생성으로 역할을 분리해, 사람이 만들 재료를 최소화하면서 변형 폭발을 자동화가 감당하게 하는 별도 후보이다.

> 2026-06-12 갱신: 이 섹션의 "주기 모션은 애니메이터 템플릿 필수" 전제는 별도 트랙 실측으로 일부 수정되었다.
> 주기 모션도 접지 키 문법으로 생성 가능함이 확인되어, 템플릿 공급 경로가 (A) 애니메이터 원본 수확 / (B) 생성 후 수확 두 개가 되었다.
> 이 방향은 현재 [cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md](./cascadeur-rnd-ai-inbetweening-loop-harvest-plan.md)와 Motion Pattern Learning에서 먼저 검증한다.
> [cascadeur-rnd-template-assembly-plan.md](./cascadeur-rnd-template-assembly-plan.md)는 보류 문서다.
