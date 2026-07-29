# UE5 Branching Strategies

## Perforce Streams vs Git Flow 비교

| 항목 | Perforce Streams | Git-LFS + GitHub Flow |
|------|-----------------|----------------------|
| 바이너리 처리 | 네이티브 (binary+wS) | LFS 필수 |
| 배타적 Lock | 서버 레벨 (기본) | `git lfs lock` (수동) |
| 브랜치 비용 | 서버 저장 비용 있음 | 로컬 무비용 (LFS 제외) |
| 대규모 팀 (20+) | 검증됨 (AAA 표준) | 가능하나 LFS 관리 복잡 |
| 소규모 팀 (<10) | 과도할 수 있음 | 적합 |
| CI 연동 | Jenkins P4 플러그인 | GitHub Actions native |

## Perforce Stream 기반 전략 (권장: 팀 10명+)

```
//nabi/main (Mainline)
    ├── //nabi/dev-combat (Development)
    ├── //nabi/dev-ui (Development)
    ├── //nabi/dev-world (Development)
    ├── //nabi/qa (Development - QA 전용)
    └── //nabi/release-1.0 (Release)
         └── //nabi/hotfix-1.0.1 (Development)
```

### 워크플로

1. **main** — 항상 빌드/실행 가능. 직접 Submit 금지.
2. **dev-*** — 기능팀별 개발. main에서 정기적 merge down.
3. 기능 완료 → dev에서 main으로 **copy up** (merge).
4. **qa** — main에서 분기. QA 팀 전용 빌드.
5. **release** — 릴리스 확정 시 main에서 분기. 핫픽스만.

### Merge 규칙

```
Copy Down (main → dev):  자주 (매일~격일)
Copy Up   (dev → main):  기능 완료 + QA 통과 시
Hotfix    (release → main): 핫픽스 즉시 반영
```

## Git Flow 기반 전략 (권장: 팀 <10명)

```
main
├── develop
│   ├── feature/combat-system
│   ├── feature/ui-overhaul
│   └── feature/world-gen
├── release/1.0
└── hotfix/1.0.1
```

### 워크플로

1. `develop` — 통합 브랜치. 일일 빌드 대상.
2. `feature/*` — 기능별. develop에서 분기, PR로 머지.
3. `release/*` — 릴리스 준비. develop에서 분기.
4. `main` — 릴리스 태그만. 항상 프로덕션 상태.

### LFS Lock 연동

```bash
# Feature 시작
git checkout -b feature/new-weapon develop
git lfs lock Content/Weapons/SK_NewSword.uasset

# 작업...

# Feature 완료
git push origin feature/new-weapon
git lfs unlock Content/Weapons/SK_NewSword.uasset
# → PR 생성 → 리뷰 → Squash Merge → 브랜치 삭제
```

## Content vs Code 분리 전략 (대규모 프로젝트)

대규모 프로젝트에서는 Content와 Code를 별도 저장소/스트림으로 분리 가능:

```
//nabi/code/main/    → C++ 소스, Build 스크립트, 설정
//nabi/content/main/ → Content/ 디렉토리 전체
```

장점:
- 프로그래머는 Content Sync 없이 빌드 가능 (쿡된 에셋 사용)
- 아티스트는 Code 변경에 영향받지 않음
- 각각 독립적 브랜칭 가능

단점:
- 동기화 포인트 관리 복잡
- DDC(Derived Data Cache) 공유 서버 필요
- 버전 불일치 시 런타임 크래시 위험

## 팀 규모별 권장

| 팀 규모 | SCM | 브랜칭 전략 | 비고 |
|---------|-----|-----------|------|
| 1~3명 | Git-LFS | Trunk-based | 브랜치 최소화, Lock 필수 |
| 4~10명 | Git-LFS | GitHub Flow | feature/* + develop + main |
| 10~30명 | Perforce | Streams (3-tier) | main + dev-* + release |
| 30명+ | Perforce | Streams + Content 분리 | 필수적으로 DDC 서버 구성 |
