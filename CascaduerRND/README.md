# AnimAutomation

Cascadeur 기반 애니메이션 자동화 R&D와 팀 공유용 저장소입니다.

## 주요 폴더

| 경로 | 용도 |
|------|------|
| `Cascadeur_Animater/` | 애니메이터 원본 `.casc` 입력 |
| `Cascadeur_Auto_Result/` | 자동화 결과 `.casc` 산출물 |
| `Cascadeur_PoseDatabase/` | PoseDatabase `.casc`와 공식 색인 JSON |
| `UE_Sequence_Trajectory/` | UE AnimSequence trajectory 분석 데이터 |
| `private_defaultFiles/` | 기준 `.casc` 파일 |
| `Scripts/` | 팀 공유 자동화 스크립트 |
| `docs/cascadeur-rnd/` | Cascadeur R&D 문서 |
| `docs/cascadeur-use-guides/` | 사용 가이드 |
| `Local/` | 개인 임시 작업물, Git ignore |

## 작업 원칙

공통 데이터와 검증된 스크립트는 저장소 루트의 공식 폴더에 둡니다. 새 임시 스크립트, 분석 JSON, 로그, 검증 dump는 `Local/` 아래에만 둡니다.

`Cascadeur_Auto_Result/`와 `Cascadeur_PoseDatabase/`는 팀 공유 대상입니다. 특히 `Cascadeur_PoseDatabase/` 안의 `.pose.json`과 `pose-database-index*.json`은 PoseDatabase의 일부이므로 삭제하거나 ignore하지 않습니다.

## 개인 설정

개인 PC마다 다른 Cascadeur 실행 파일 경로, 외부 UE 프로젝트 경로, 개인 도구 경로는 `AGENTS.local.md`에 둡니다. 이 파일은 Git에 올리지 않습니다.
