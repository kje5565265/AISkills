# Proto_NAVI BuildCI

Jenkins 없이 구축한 UE5 빌드 자동화 시스템.
웹 대시보드에서 빌드 실행, 모니터링, Google Drive 업로드까지 한번에 처리.

---

## 시작하기

### 필요 환경
- Python 3.10+
- Unreal Engine 5.7
- Git

### Python 패키지 설치
```
pip install flask requests google-auth google-auth-oauthlib google-api-python-client
```

### 실행
1. `StartDashboard.bat` 더블클릭 (서버 시작 + 브라우저 자동 오픈)
2. 최초 실행 시 Settings 모달에서 UE 경로 설정
   - UE 프로젝트 경로 (.uproject)
   - UE 엔진 경로
   - Git 경로 (자동 감지)
3. 브랜치 선택 후 Build 클릭

---

## 기능

### 빌드 자동화
- UE5 빌드 파이프라인: Init → Git Pull → Compile → Cook → Stage → Package → Archive
- 브랜치/태그 선택 빌드
- Development / Shipping / DebugGame 설정 선택
- Git Pull / Clean Output / Slack 알림 옵션 (설정 로컬 저장)
  - **Clean Output** = 결과물 폴더만 삭제. 컴파일·쿠킹 캐시는 유지되므로 완전 초기화가 아님
    (완전 초기화가 필요하면 `Intermediate/`, `DerivedDataCache/` 를 직접 삭제)
- MetaHumanAnimator 플러그인 자동 비활성화 후 복원

### 웹 대시보드
- 실시간 빌드 로그 스트리밍 (색상 구분)
- 빌드 파이프라인 시각화 (Init → Git Pull → Compile → Cook → Stage → Package → Archive)
- 빌드 히스토리 조회
- 빌드 취소 기능
- 현재 설정 경로 표시 (Project / Engine / Git)

### 에러 분석
- BuildCI 설정 에러: 원인 + 해결 방법 한글로 바로 표시
- UE 빌드 에러: 카테고리별 분류 + AI 수정 프롬프트 자동 생성
  - 컴파일(C++), 링커, 머티리얼, 블루프린트, 셰이더, 쿠킹, 패키지 누락, 디스크/메모리 등

### Google Drive 업로드 (현재 미사용)
각자 로컬에서 빌드하는 게 드라이브에서 받는 것보다 빨라 **zip 압축 단계는 제거**했고,
업로드 기능은 코드로만 남겨둔 상태 (올릴 NaviBuild.zip 이 생성되지 않음).
- Upload Only 버튼 — zip 이 없으면 안내 후 중단
- 다시 쓰려면 빌드 스크립트에 zip 압축 단계를 되살려야 함

### Slack 알림
- 빌드 성공/실패 시 #project_navi 채널에 자동 알림

---

## 폴더 구조

```
BuildCI/
├── StartDashboard.bat                  # 서버 시작 + 브라우저 오픈 (더블클릭)
├── .gitignore
├── README.md
├── Dashboard.url                       # 대시보드 바로가기
│
├── BuildAutomation/
│   ├── build_package.ps1               # 메인 빌드 스크립트 (PowerShell)
│   ├── build.bat                       # 빌드 스크립트 (Batch)
│   ├── build_compile_only.bat          # 컴파일만 (빠른 체크용)
│   ├── notify_slack.bat                # Slack 알림
│   │
│   ├── configs/
│   │   ├── build_config.json           # 빌드 설정 (공유)
│   │   ├── credentials.json            # Google Drive OAuth (공유)
│   │   ├── auth_setup.py               # OAuth 최초 인증 스크립트
│   │   ├── local_config.json           # PC별 설정 (gitignore)
│   │   └── token.json                  # Google Drive 토큰 (gitignore)
│   │
│   ├── dashboard/
│   │   ├── app.py                      # Flask 백엔드
│   │   └── templates/
│   │       └── index.html              # 대시보드 프론트엔드
│   │
│   └── logs/                           # 빌드 로그 (gitignore)
│
└── WindowBuildResult/                  # 빌드 결과물 (gitignore)
```

---

## PC별 설정

각 PC에서 최초 1회 설정 필요 (Settings 모달 또는 `local_config.json`):

| 항목 | 설명 | 예시 |
|------|------|------|
| UE 프로젝트 경로 | .uproject 파일 경로 | `D:\UE5\Proto_NAVI\Proto_NAVI\Proto_NAVI.uproject` |
| UE 엔진 경로 | 엔진 설치 폴더 | `C:\Program Files\Epic Games\UE_5.7` |
| Git 경로 | .git이 있는 폴더 (자동 감지) | `D:\UE5\Proto_NAVI` |

Git Pull, Clean Output, Slack 알림 토글 설정도 PC별로 로컬 저장됨.

### Google Drive 업로드 설정
`credentials.json`은 git에 포함되어 있으므로, 최초 1회 인증만 필요:
```
cd BuildAutomation/configs
python auth_setup.py
```
브라우저에서 Google 로그인 → `token.json` 자동 생성.

---

## 기술 스택

- **Backend**: Python Flask
- **Frontend**: HTML/CSS/JS (라이브러리 없음)
- **Build**: PowerShell + UE RunUAT.bat
- **Upload**: Google Drive API v3
- **Notification**: Slack Webhook

---

## 개발 배경

빌드 전용 PC 없이 각 개발자 PC에서 UE5 빌드를 자동화하기 위해 제작.
Jenkins 같은 외부 CI 도구 없이 Python + Flask로 경량 구축.
추후 빌드 전용 머신으로 이전 예정.

## 향후 계획

- 빌드머신 전용 배포 (회사계정 Google Drive 인증 통합)
- 스케줄 빌드 (정해진 시간에 자동 빌드)
- Git Push 트리거 빌드
- Claude API 연동 자동 에러 분석 (현재는 프롬프트 복사 방식)
