---
name: ue5-version-control
description: "UE 5.7 프로젝트 버전 관리 전문 스킬. Perforce(체인지리스트·스트림·typemap·exclusive checkout)와 Git LFS(.gitattributes·.p4ignore) 기반 브랜칭 전략, 바이너리 uasset 충돌 해결·잠금, Source Control Provider 연동, CI/CD 파이프라인."
---

# UE5 Version Control

Unreal Engine 5.7.1 프로젝트의 Perforce 및 Git-LFS 기반 버전 관리 스킬.

## When to Use

- UE5 프로젝트의 Perforce 서버/워크스페이스 설정
- Git-LFS 기반 UE5 프로젝트 저장소 구성
- .uasset / .umap 바이너리 충돌 해결 전략
- 브랜칭/스트림 전략 수립
- CI/CD 파이프라인과 소스 컨트롤 연동
- 에디터 내 Source Control Provider 설정
- 팀 워크플로 (Checkout/Lock 정책, Changelist 관리)

## When NOT to Use

- 일반 텍스트 전용 Git 프로젝트
- SVN 기반 프로젝트
- 에셋 파이프라인 자동화 → `ue5-python-editor-scripting` 사용

---

## Perforce (P4) Setup

### 1. Typemap 설정 (서버 관리자)

UE5 프로젝트에서 가장 먼저 해야 할 일. 바이너리 파일을 올바른 타입으로 저장:

```
p4 typemap

# Typemap table (필수)
binary+l //depot/....exe
binary+l //depot/....dll
binary+l //depot/....lib
binary+l //depot/....app
binary+l //depot/....dylib
binary+l //depot/....stub
binary+l //depot/....ipa
binary+wS //depot/....uasset
binary+wS //depot/....umap
binary+w //depot/....uplugin
binary+w //depot/....uproject
text //depot/....cpp
text //depot/....h
text //depot/....inl
text //depot/....cs
text //depot/....py
text //depot/....ini
text //depot/....json
text //depot/....xml
text //depot/....yaml
text //depot/....yml
text //depot/....md
text //depot/....txt
text //depot/....usf
text //depot/....ush
text //depot/....hlsl
```

핵심 플래그 의미:
- `+l` — Exclusive Lock (한 번에 한 명만 체크아웃)
- `+w` — Writable on client (쓰기 가능)
- `+S` — Lazy copy (서버 저장 공간 최적화)
- `binary+wS` — .uasset/.umap에 최적 조합

### 2. Workspace (Client) 설정

```
Client: nabi-dev-<username>
Root: C:\Projects\Nabi
Options: noallwrite noclobber nocompress unlocked nomodtime
SubmitOptions: submitunchanged+reopen
LineEnd: local

View:
    //nabi/main/... //nabi-dev-<username>/...
```

주요 옵션:
- `noallwrite` — P4 체크아웃 없이 로컬 수정 방지
- `submitunchanged+reopen` — 변경 없는 파일 서밋 방지 + 체크아웃 유지

### 3. Stream Depot (권장 브랜칭 전략)

```
Stream: //nabi/main
Parent: none
Type: mainline
Paths:
    share ...

Stream: //nabi/dev-feature-combat
Parent: //nabi/main
Type: development
Paths:
    share ...

Stream: //nabi/release-1.0
Parent: //nabi/main
Type: release
Paths:
    share ...
```

브랜칭 정책:
- `main` — 항상 빌드 가능 상태 유지
- `dev-*` — 기능별 개발 스트림. main에서 분기, 완료 후 main으로 머지
- `release-*` — 릴리스 고정 스트림. 핫픽스만 허용

### 4. .p4ignore

```
# Build
Binaries/
Intermediate/
DerivedDataCache/
Build/

# IDE
.vs/
.vscode/
.idea/
*.sln
*.suo

# OS
Thumbs.db
.DS_Store

# Saved (선택적 — 로컬 설정)
Saved/

# 자동생성
*.VC.db
*.opensdf
*.opendb
*.sdf
```

---

## Git-LFS Setup

### 1. .gitattributes

```gitattributes
# UE5 바이너리 에셋 — LFS 필수
*.uasset filter=lfs diff=lfs merge=lfs -text lockable
*.umap filter=lfs diff=lfs merge=lfs -text lockable
*.uplugin filter=lfs diff=lfs merge=lfs -text

# 미디어
*.png filter=lfs diff=lfs merge=lfs -text
*.jpg filter=lfs diff=lfs merge=lfs -text
*.jpeg filter=lfs diff=lfs merge=lfs -text
*.tga filter=lfs diff=lfs merge=lfs -text
*.exr filter=lfs diff=lfs merge=lfs -text
*.hdr filter=lfs diff=lfs merge=lfs -text
*.tiff filter=lfs diff=lfs merge=lfs -text
*.bmp filter=lfs diff=lfs merge=lfs -text

# 3D / Audio
*.fbx filter=lfs diff=lfs merge=lfs -text
*.obj filter=lfs diff=lfs merge=lfs -text
*.abc filter=lfs diff=lfs merge=lfs -text
*.wav filter=lfs diff=lfs merge=lfs -text
*.mp3 filter=lfs diff=lfs merge=lfs -text
*.ogg filter=lfs diff=lfs merge=lfs -text

# 빌드 결과물 (추적하는 경우)
*.dll filter=lfs diff=lfs merge=lfs -text
*.exe filter=lfs diff=lfs merge=lfs -text
*.so filter=lfs diff=lfs merge=lfs -text
*.dylib filter=lfs diff=lfs merge=lfs -text

# 텍스트 파일 — LFS 불필요
*.cpp text eol=lf
*.h text eol=lf
*.cs text eol=lf
*.py text eol=lf
*.ini text eol=lf
*.json text eol=lf
*.xml text eol=lf
*.usf text eol=lf
*.ush text eol=lf
*.hlsl text eol=lf
*.md text eol=lf
*.txt text eol=lf
*.yaml text eol=lf
*.yml text eol=lf
*.uproject text eol=lf
```

핵심: `lockable` 속성 → `git lfs lock` 으로 배타적 체크아웃 가능 (바이너리 충돌 방지)

### 2. .gitignore

```gitignore
# Build
Binaries/
Intermediate/
DerivedDataCache/
Build/

# Saved (선택)
Saved/

# IDE
.vs/
.vscode/
.idea/
*.sln

# OS
.DS_Store
Thumbs.db

# Compiled shaders
*.shadercompiler*
```

### 3. Git-LFS Lock 워크플로

```bash
# 에셋 작업 전 Lock
git lfs lock Content/Characters/SK_Hero.uasset

# Lock 목록 확인
git lfs locks

# 작업 완료 후 Commit → Push → Unlock
git add Content/Characters/SK_Hero.uasset
git commit -m "Update SK_Hero mesh weights"
git push
git lfs unlock Content/Characters/SK_Hero.uasset

# 강제 Unlock (관리자)
git lfs unlock --force Content/Characters/SK_Hero.uasset --id=<lock-id>
```

---

## Binary Conflict Resolution

### 바이너리 에셋 (.uasset / .umap) 충돌 시 원칙

**바이너리 파일은 텍스트 머지가 불가능하다.** 항상 "ours" 또는 "theirs" 중 하나를 선택.

```bash
# Perforce
p4 resolve -at  # Accept theirs
p4 resolve -ay  # Accept yours

# Git
git checkout --ours Content/Maps/MainLevel.umap
git checkout --theirs Content/Maps/MainLevel.umap
git add Content/Maps/MainLevel.umap
```

### 충돌 방지 전략

1. **배타적 체크아웃/Lock** — .uasset, .umap은 반드시 배타적
2. **One Map = One Owner** — 맵 파일은 한 번에 한 명만 수정
3. **Level Instance / World Partition** — UE5의 OFPA(One File Per Actor) 활용으로 맵 충돌 최소화
4. **DataTable 분리** — 대형 DataTable을 여러 파일로 분할
5. **커뮤니케이션** — Slack/Discord에서 작업 영역 사전 공유

### World Partition + OFPA

UE5의 One File Per Actor 시스템은 레벨 내 각 액터를 개별 `.uasset`으로 저장하여 맵 충돌을 크게 줄인다:

```
Content/Maps/__ExternalActors__/MainLevel/
├── 0/1A/B2C3D4E5.uasset   (Actor A)
├── 1/2B/C3D4E5F6.uasset   (Actor B)
└── ...
```

이 파일들도 `binary+wS` (P4) 또는 `lockable` (Git-LFS) 설정 필요.

---

## UE5 Editor Source Control Integration

### DefaultEngine.ini

```ini
[/Script/UnrealEd.EditorSettings]
bEnableSourceControl=True

; Perforce
[SourceControl.SourceControlSettings]
Provider=Perforce

; 또는 Git
[SourceControl.SourceControlSettings]
Provider=Git
```

### 에디터 내 설정

`Edit > Project Settings > Source Control` 또는 하단 상태바의 소스 컨트롤 아이콘:
- Provider: Perforce / Git
- P4: Server, User, Workspace 입력
- Git: 자동 감지 (`.git` 디렉토리 기반)

---

## CI/CD Integration

### Perforce + Jenkins

```groovy
// Jenkinsfile
pipeline {
    agent { label 'ue5-build' }
    stages {
        stage('Sync') {
            steps {
                p4sync(
                    credential: 'p4-creds',
                    workspace: 'nabi-ci-build',
                    populate: [$class: 'AutoCleanImpl']
                )
            }
        }
        stage('Build') {
            steps {
                bat '''
                    "C:\\UE5\\Engine\\Build\\BatchFiles\\RunUAT.bat" ^
                    BuildCookRun ^
                    -project=C:\\workspace\\Nabi\\Nabi.uproject ^
                    -noP4 ^
                    -platform=Win64 ^
                    -clientconfig=Shipping ^
                    -cook -stage -package -archive
                '''
            }
        }
    }
}
```

### Git-LFS + GitHub Actions

```yaml
name: UE5 Build
on:
  push:
    branches: [main, release/*]

jobs:
  build:
    runs-on: [self-hosted, ue5]
    steps:
      - uses: actions/checkout@v4
        with:
          lfs: true
          submodules: true

      - name: Build
        run: |
          $UAT = "C:\UE5\Engine\Build\BatchFiles\RunUAT.bat"
          & $UAT BuildCookRun `
            -project="${{ github.workspace }}\Nabi.uproject" `
            -platform=Win64 `
            -clientconfig=Shipping `
            -cook -stage -package -archive
```

---

## Team Workflow Rules

### Perforce 운영 규칙

1. **Changelist 단위 작업** — 기능/버그 하나 = Changelist 하나
2. **Shelve 적극 활용** — 코드 리뷰 시 Shelve → 리뷰어가 Unshelve로 확인
3. **Submit 전 Sync** — 항상 최신 상태에서 빌드 확인 후 Submit
4. **Revert Unchanged** — `p4 revert -a` 로 실제 변경 없는 파일 Revert
5. **Exclusive Checkout 규칙** — .uasset/.umap은 필요할 때만 체크아웃, 작업 완료 즉시 Submit

### Git-LFS 운영 규칙

1. **Lock Before Edit** — 바이너리 에셋 수정 전 반드시 `git lfs lock`
2. **Small Commits** — 거대한 커밋 지양. LFS 대역폭 고려
3. **LFS Storage 모니터링** — GitHub/GitLab LFS quota 주기적 확인
4. **Feature Branch** — 기능별 브랜치 → PR → Squash Merge
5. **Rebase 주의** — LFS 파일 포함 브랜치에서 interactive rebase 주의 (LFS 포인터 꼬임 가능)

## Reference Files

| 파일 | 내용 | 참조 시점 |
|------|------|----------|
| `references/p4-commands.md` | Perforce CLI 명령어 빠른 참조표 | P4 명령어 필요 시 |
| `references/branching-strategies.md` | Stream/Branch 전략 상세 비교 | 브랜칭 설계 시 |

## Checklist

- [ ] Typemap (.uasset = binary+wS) 또는 .gitattributes (lockable) 설정 완료?
- [ ] .p4ignore 또는 .gitignore에 Build/Intermediate/DerivedDataCache 포함?
- [ ] 바이너리 에셋에 대한 배타적 Lock 정책이 팀에 공유되었는가?
- [ ] World Partition 사용 시 __ExternalActors__ 경로도 SCM에 포함되어 있는가?
- [ ] CI 빌드 스크립트에서 `-noP4` 플래그(P4) 또는 `lfs: true`(Git) 설정 완료?
