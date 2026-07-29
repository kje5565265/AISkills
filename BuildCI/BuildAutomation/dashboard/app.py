"""
Proto_NAVI Build Dashboard
- Web UI for build automation
- Real-time log streaming
- Build pipeline visualization
- Build history
- Google Drive upload
"""

import os
import re
import json
import subprocess
import threading
import time
import glob
import requests as http_requests
from datetime import datetime
from flask import Flask, render_template, jsonify, request, Response

# Google Drive
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

app = Flask(__name__)

# --- Path Setup (relative to BuildCI root) ---
DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
BUILD_AUTOMATION_DIR = os.path.dirname(DASHBOARD_DIR)
BUILDCI_ROOT = os.path.dirname(BUILD_AUTOMATION_DIR)

CONFIGS_DIR = os.path.join(BUILD_AUTOMATION_DIR, "configs")
LOCAL_CONFIG_PATH = os.path.join(CONFIGS_DIR, "local_config.json")

# BuildCI 는 리포 루트 아래에 UE 프로젝트와 나란히 놓인다 — 모든 PC 공통 구조.
#   <repo_root>/BuildCI            (이 스크립트 위치)
#   <repo_root>/<ProjectFolder>/<Project>.uproject
# 절대경로를 저장하지 않고 BuildCI 위치에서 유도해, PC 마다 다른 드라이브/경로에 무관하게 동작한다.
REPO_ROOT = os.path.dirname(BUILDCI_ROOT)
DERIVED_GIT_REPO = REPO_ROOT
DERIVED_OUTPUT_DIR = os.path.join(BUILDCI_ROOT, "WindowBuildResult")

# UE 프로젝트 폴더/파일 이름을 하드코딩하지 않고, REPO_ROOT 아래에서 .uproject 파일을 실제로 찾는다.
# 엔진/중간산출물 등 무거운 폴더는 건너뛰고, 가장 얕은(루트에 가까운) .uproject 를 우선 선택.
def find_uproject(search_root, max_depth=4):
    skip_dirs = {
        ".git", "BuildCI", "Engine", "Intermediate", "Saved",
        "DerivedDataCache", "Binaries", "Content", "Plugins", "node_modules",
    }
    found = []
    root_depth = search_root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(search_root):
        depth = dirpath.rstrip(os.sep).count(os.sep) - root_depth
        if depth >= max_depth:
            dirnames[:] = []
        # 무거운/무관한 폴더 가지치기
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fn in filenames:
            if fn.lower().endswith(".uproject"):
                found.append(os.path.join(dirpath, fn))
    if not found:
        return ""
    # 경로 깊이가 얕은 것 우선 (동률이면 이름순)
    found.sort(key=lambda p: (p.count(os.sep), p.lower()))
    return found[0]

# 저장된 값이 .uproject 파일이 아니면(폴더이거나 없음) 실제 파일 경로로 보정.
def resolve_uproject_path(value):
    # 유효한 .uproject 파일이면 그대로
    if value and value.lower().endswith(".uproject") and os.path.isfile(value):
        return value
    # 폴더가 들어온 경우: 그 폴더 안에서 .uproject 검색
    if value and os.path.isdir(value):
        inside = find_uproject(value, max_depth=2)
        if inside:
            return inside
    # 그 외(빈 값/오타/없는 경로): REPO_ROOT 에서 자동 탐지
    return find_uproject(REPO_ROOT) or value

DERIVED_UPROJECT = find_uproject(REPO_ROOT)


def is_engine_root(path):
    """RunUAT.bat 이 있어야 진짜 엔진 설치 폴더다."""
    return bool(path) and os.path.isfile(
        os.path.join(path, "Engine", "Build", "BatchFiles", "RunUAT.bat"))


def get_engine_version(path):
    """엔진이 Engine/Build/Build.version 에 적어둔 실제 버전("5.7") 을 읽는다.
    폴더 이름(UE_5.7)이 아니라 이 값을 봐야 커스텀 경로/소스 빌드도 정확히 판별된다."""
    try:
        with open(os.path.join(path, "Engine", "Build", "Build.version"), "r", encoding="utf-8-sig") as f:
            d = json.load(f)
        return f"{d.get('MajorVersion')}.{d.get('MinorVersion')}"
    except Exception:
        return ""


def get_required_engine_version(uproject_path):
    """.uproject 가 요구하는 엔진 버전(EngineAssociation, 예 "5.7")."""
    try:
        if uproject_path and os.path.isfile(uproject_path):
            with open(uproject_path, "r", encoding="utf-8-sig") as f:
                return str(json.load(f).get("EngineAssociation", "")).strip()
    except Exception:
        pass
    return ""


# UE 엔진 설치 폴더 자동 탐지.
# .uproject 의 EngineAssociation(예: "5.7")을 기준으로 UE_<버전> 을 찾는다.
# ⚠️ '설치된 것 중 최신 버전'을 고르면 안 된다 — 한 PC 에 5.6/5.7/5.8 이 함께 깔려 있어서
#    최신을 고르면 프로젝트가 요구하지 않는 엔진(5.8)이 잡혀 플러그인 버전 불일치가 난다.
#    버전이 안 맞으면 차라리 빈 값을 돌려주고 사용자가 설정에서 지정하게 한다.
def find_engine_root(uproject_path=""):
    version = get_required_engine_version(uproject_path)
    if not version:
        return ""

    bases = []
    for env_key in ("ProgramFiles", "ProgramW6432"):
        p = os.environ.get(env_key)
        if p:
            bases.append(os.path.join(p, "Epic Games"))
    bases += [r"C:\Program Files\Epic Games", r"D:\Epic Games", r"D:\Program Files\Epic Games"]

    seen = set()
    for base in bases:
        if not base or base.lower() in seen:
            continue
        seen.add(base.lower())
        candidate = os.path.join(base, f"UE_{version}")
        if is_engine_root(candidate):
            return candidate
    return ""


def is_git_repo(path):
    """진짜 git 저장소인지 검사.
    '.git 폴더가 있나' 만 보면 안 된다 — 내용 없는 빈 .git 폴더가 남아 있으면
    그걸 저장소로 오인한다(실발생: 프로젝트 폴더의 빈 .git 때문에 git_repo 가 잘못 잡힘).
    .git 은 폴더가 보통이지만 worktree/서브모듈에선 파일일 수도 있다."""
    if not path:
        return False
    g = os.path.join(path, ".git")
    if os.path.isfile(g):
        return True
    return os.path.isfile(os.path.join(g, "HEAD"))


def resolve_git_repo(value):
    """Git 저장소 경로 — BuildCI 의 상위가 곧 리포 루트다(모든 PC 공통 구조).
    저장된 값이 실제 저장소면 존중하고, 아니면 유도값으로 보정한다."""
    if is_git_repo(value):
        return value
    return DERIVED_GIT_REPO


def resolve_engine_root(value, uproject_path=""):
    """저장된 엔진 경로가 '유효하고 프로젝트가 요구하는 버전' 이면 그대로 쓰고,
    아니면 자동 탐지한다.

    ⚠️ '엔진 폴더인가' 만 봐서는 안 된다. 한 PC 에 5.6/5.7/5.8 이 함께 깔려 있어서
    5.8 도 '유효한 엔진'으로 통과해버리는데, 프로젝트가 5.7 을 요구하면 플러그인 버전
    불일치가 난다. 그래서 Build.version 의 실제 버전을 EngineAssociation 과 대조한다.
    (폴더명이 아니라 Build.version 을 보므로 커스텀 경로/소스 빌드도 정상 인식)
    """
    required = get_required_engine_version(uproject_path)
    if is_engine_root(value):
        if not required or get_engine_version(value) == required:
            return value
    return find_engine_root(uproject_path) or value


# 빌드 출력은 두 인코딩이 섞인다:
#   - UE 툴(UBT/UAT) : UTF-8
#   - PowerShell / Windows OS 에러 메시지(예: "액세스가 거부되었습니다") : OEM 코드페이지(한국어 = CP949)
# 한 코덱으로 고정하면 다른 쪽이 깨지므로, 줄 단위로 UTF-8 우선 시도 후 실패 시 OEM 으로 폴백.
def decode_build_line(raw):
    if isinstance(raw, str):
        return raw
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        # oem = Windows 콘솔 출력 코드페이지(로케일 무관, GetOEMCP). 한국어 Windows 에서 CP949.
        return raw.decode("oem", errors="replace")

# --- Configuration ---
def get_output_dir():
    if local_config.get("output_dir"):
        return local_config["output_dir"]
    return os.path.join(BUILDCI_ROOT, "WindowBuildResult")

def get_zip_path():
    return os.path.join(get_output_dir(), "..", "NaviBuild.zip") if local_config.get("output_dir") else os.path.join(BUILDCI_ROOT, "NaviBuild.zip")

CONFIG = {
    "project_name": "Proto_NAVI",
    "log_dir": os.path.join(BUILD_AUTOMATION_DIR, "logs"),
    "build_script": os.path.join(BUILD_AUTOMATION_DIR, "build_package.ps1"),
    "gdrive_token": os.path.join(CONFIGS_DIR, "token.json"),
    "gdrive_creds": os.path.join(CONFIGS_DIR, "credentials.json"),
    "gdrive_folder_id": "1U0oOy2itZgpVpApkBP3mg7Wo4rEpeO8s",
    # Webhook URL 은 시크릿이라 git 에 올리지 않는다 — local_config.json 에서 주입 (아래 참조)
    "slack_webhook": "",
}

# --- Local Config (per-PC settings, not in git) ---
LOCAL_CONFIG_DEFAULTS = {
    "uproject_path": "",
    "engine_root": "",
    "git_repo": "",
    "output_dir": "",
    "git_pull": False,
    "clean_build": False,
    "slack_notify": False,   # 빌드 결과 Slack 알림 — 기본 off (원하는 사람만 켬)
    "slack_webhook": "",     # Webhook URL — 시크릿이라 여기(git 제외 파일)에만 둔다. 없으면 알림 skip
    "keep_builds": 5,        # 결과물 폴더 보관 개수 (1회 ≈ 3GB). Clean Output 켜면 1 로 동작
}

def load_local_config():
    config = dict(LOCAL_CONFIG_DEFAULTS)
    if os.path.exists(LOCAL_CONFIG_PATH):
        try:
            with open(LOCAL_CONFIG_PATH, "r", encoding="utf-8") as f:
                config = {**config, **json.load(f)}
        except Exception:
            pass

    # 4개 경로 모두 자동 채움 — PC 마다 드라이브/폴더명이 달라도 BuildCI 위치에서 유도되므로
    # 새 PC 에서 클론하면 설정 없이 바로 빌드할 수 있다. 값이 있으면 존중하되, 잘못된 값은 보정한다.

    # Project: 비어 있거나 .uproject 파일이 아니면(폴더/오타) 실제 파일 경로로 보정
    config["uproject_path"] = resolve_uproject_path(config.get("uproject_path"))

    # Engine: .uproject 의 EngineAssociation 기준으로 탐지 (설치된 최신을 고르지 않음 — 위 주석 참고)
    config["engine_root"] = resolve_engine_root(config.get("engine_root"), config.get("uproject_path"))

    # Git: BuildCI 의 상위 = 리포 루트 (잘못 저장된 값도 보정)
    config["git_repo"] = resolve_git_repo(config.get("git_repo"))

    # Output: 기본값을 실제 경로로 채워 설정 화면에도 보이게 한다 (예전엔 빈칸이라 어디 저장되는지 몰랐음)
    if not config.get("output_dir"):
        config["output_dir"] = DERIVED_OUTPUT_DIR

    return config

def save_local_config(config):
    os.makedirs(CONFIGS_DIR, exist_ok=True)
    with open(LOCAL_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

local_config = load_local_config()

# Slack Webhook 은 PC 별 시크릿이므로 git 에 올라가는 CONFIG 대신 local_config.json 에서 주입한다.
if local_config.get("slack_webhook"):
    CONFIG["slack_webhook"] = local_config["slack_webhook"]

# --- Build Stages ---
STAGES = [
    {"id": "init",     "name": "Initialize",  "icon": "1"},
    {"id": "gitpull",  "name": "Git Pull",     "icon": "2"},
    # 쿠킹은 에디터 바이너리로 수행되므로, UAT 가 게임보다 먼저 에디터 타겟을 빌드한다.
    # C++ 변경이 있으면 여기서 몇 분씩 걸리므로 별도 단계로 보여준다.
    {"id": "editor",   "name": "Editor",       "icon": "3"},
    {"id": "compile",  "name": "Compile",      "icon": "4"},
    {"id": "cook",     "name": "Cook",         "icon": "5"},
    {"id": "stage",    "name": "Stage",        "icon": "6"},
    {"id": "package",  "name": "Package",      "icon": "7"},
    {"id": "archive",  "name": "Archive",      "icon": "8"},
]

def make_default_stages():
    return {s["id"]: "pending" for s in STAGES}
    # status: pending, active, done, failed, skipped

# --- Build State ---
build_process = None  # Reference to running subprocess
build_cancelled = False

build_state = {
    "is_building": False,
    "current_step": "",
    "progress": 0,
    "log_lines": [],
    "start_time": None,
    "build_number": 0,
    "config": "Development",
    "clean": False,
    "git_pull": True,
    "stages": make_default_stages(),
    "active_stage": "",
    "error_analysis": None,
    "cook_warnings": None,   # 빌드 성공이어도 뜨는 쿠킹 참조 경고
}

build_lock = threading.Lock()


# --- Google Drive Functions ---
def get_drive_service():
    """Get authenticated Google Drive service."""
    creds = None
    token_path = CONFIG["gdrive_token"]

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_path, 'w') as f:
            f.write(creds.to_json())

    if not creds or not creds.valid:
        return None

    return build('drive', 'v3', credentials=creds)


def upload_to_gdrive(zip_path, log_fn):
    """Upload NaviBuild.zip to Google Drive, replacing existing file."""
    try:
        service = get_drive_service()
        if not service:
            log_fn("[ERROR] Google Drive authentication failed. Run auth_setup.py again.")
            return None

        folder_id = CONFIG["gdrive_folder_id"]
        filename = "NaviBuild.zip"

        # Search for existing file
        log_fn("[UPLOAD] Checking for existing NaviBuild.zip on Google Drive...")
        results = service.files().list(
            q=f"name='{filename}' and '{folder_id}' in parents and trashed=false",
            fields="files(id, name)",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
            corpora="allDrives"
        ).execute()
        existing_files = results.get('files', [])

        file_size_mb = round(os.path.getsize(zip_path) / (1024 * 1024), 2)
        media = MediaFileUpload(
            zip_path,
            mimetype='application/zip',
            resumable=True,
            chunksize=50 * 1024 * 1024  # 50MB chunks
        )

        if existing_files:
            # Update existing file (overwrite)
            existing_id = existing_files[0]['id']
            log_fn(f"[UPLOAD] Found existing NaviBuild.zip (ID: {existing_id}), overwriting...")
            log_fn(f"[UPLOAD] Uploading NaviBuild.zip ({file_size_mb} MB)...")

            request_upload = service.files().update(
                fileId=existing_id,
                media_body=media,
                fields='id, webViewLink',
                supportsAllDrives=True
            )
        else:
            # Create new file
            log_fn(f"[UPLOAD] No existing file found, uploading new NaviBuild.zip ({file_size_mb} MB)...")

            file_metadata = {
                'name': filename,
                'parents': [folder_id]
            }
            request_upload = service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, webViewLink',
                supportsAllDrives=True
            )

        response = None
        while response is None:
            status, response = request_upload.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                log_fn(f"[UPLOAD] Progress: {pct}%")

        file_id = response.get('id')
        web_link = response.get('webViewLink', '')

        log_fn(f"[OK] Upload complete! File ID: {file_id}")
        if web_link:
            log_fn(f"[OK] Link: {web_link}")

        return web_link

    except Exception as e:
        log_fn(f"[ERROR] Google Drive upload failed: {str(e)}")
        return None


def analyze_cook_warnings(log_lines):
    """쿠킹의 '조용한 살인자' 를 잡는다.

    빌드가 '에러 0개, 성공' 으로 통과하는데도 실행 시 죽는 부류가 있다.
    쿠커는 참조를 못 찾으면 그 참조를 조용히 버리고 로그 레벨 Display 로만 남기기 때문에,
    참조표가 깨진 패키지가 '성공' 딱지를 달고 나온다.
      실사례(2026-07-14): MetaHumanCharacter 플러그인을 끄고 구웠더니
      /MetaHumanCharacter/... 의존이 버려졌고, 아무도 모른 채 빌드가 배포됨.

    무해한 것과 진짜 문제를 구분하는 게 핵심이다. _BuiltData(라이팅 빌드 데이터) 누락은
    매 빌드 항상 나오는 정상 상황이라 제외하지 않으면 거짓 경보만 쌓인다.
    """
    import re

    findings = []
    seen = set()

    for line in log_lines:
        item = None

        # 1) 참조 대상 패키지가 없음 -> 쿠커가 그 참조를 버린다 (참조표 파손 위험)
        m = re.search(r"Package (\S+) has a dependency on package (\S+) which does not exist", line)
        if m:
            source, missing = m.group(1), m.group(2)
            # 라이팅 빌드 데이터는 안 구워도 정상 -> 무해
            if missing.endswith("_BuiltData"):
                continue
            item = {
                "type": "missing_dependency",
                "title": "참조 대상 없음",
                "detail": f"{source}\n  -> {missing}",
                "why": "쿠커가 이 참조를 버리고 빌드는 '성공'으로 통과합니다. 실행 시 크래시로 이어질 수 있습니다.",
            }

        # 2) 클래스가 없어서 에셋을 못 읽음 (플러그인 누락의 전형적 증상)
        if not item:
            m = re.search(r"Unable to load (\S+).*because its class \((\w+)\) does not exist", line)
            if m:
                item = {
                    "type": "missing_class",
                    "title": "클래스 없음 (플러그인 누락 의심)",
                    "detail": f"{m.group(1)}\n  -> 클래스 {m.group(2)} 없음",
                    "why": "해당 플러그인이 빌드에서 빠졌을 수 있습니다. 이 에셋은 깨진 채로 구워집니다.",
                }

        # 3) 그래프 노드 타입 누락 (Dataflow/천 시뮬레이션 등)
        if not item and "Missing registered node type" in line:
            m = re.search(r"Missing registered node type \((\w+)\)", line)
            item = {
                "type": "missing_node",
                "title": "그래프 노드 타입 없음",
                "detail": m.group(1) if m else line.strip()[:120],
                "why": "그래프에서 노드가 제거된 채 로드됩니다. 해당 기능이 동작하지 않습니다.",
            }

        if item:
            key = (item["type"], item["detail"])
            if key not in seen:
                seen.add(key)
                findings.append(item)

    if not findings:
        return None
    return {"count": len(findings), "items": findings[:15]}


def analyze_build_errors(log_lines):
    """Analyze build log lines. Separates BuildCI config errors from UE build errors."""
    import re

    full_log = "\n".join(log_lines).lower()

    # --- BuildCI 설정 에러 감지 ---
    ci_errors = []

    for line in log_lines:
        # 경로 없음 에러
        if "cannot find path" in line.lower():
            path_match = re.search(r"Cannot find path '(.+?)'", line)
            path = path_match.group(1) if path_match else "알 수 없음"
            ci_errors.append({
                "type": "path_not_found",
                "title": "경로를 찾을 수 없습니다",
                "message": f"경로가 존재하지 않습니다: {path}",
                "fix": "상단 설정(⚙) 버튼을 눌러 UE 프로젝트 경로와 엔진 경로를 올바르게 설정해주세요.",
            })
        # UE 엔진 못 찾음
        if "runuat" in line.lower() and ("not recognized" in line.lower() or "cannot find" in line.lower()):
            ci_errors.append({
                "type": "engine_not_found",
                "title": "UE 엔진을 찾을 수 없습니다",
                "message": "RunUAT.bat 파일을 찾을 수 없습니다.",
                "fix": "설정에서 UE 엔진 경로를 확인해주세요. (예: C:\\Program Files\\Epic Games\\UE_5.7)",
            })
        # Git 실패
        if "git pull failed" in line.lower() or ("fatal:" in line.lower() and "git" in full_log):
            ci_errors.append({
                "type": "git_error",
                "title": "Git Pull 실패",
                "message": line.strip(),
                "fix": "Git 저장소 경로가 올바른지 확인하고, 네트워크 연결 상태를 점검해주세요.",
            })
        # uproject 없음
        if ".uproject" in line.lower() and ("not exist" in line.lower() or "cannot find" in line.lower()):
            ci_errors.append({
                "type": "uproject_not_found",
                "title": ".uproject 파일을 찾을 수 없습니다",
                "message": line.strip(),
                "fix": "설정에서 UE 프로젝트 경로(.uproject)가 올바른지 확인해주세요.",
            })

    if ci_errors:
        # 중복 제거
        seen = set()
        unique = []
        for e in ci_errors:
            if e["type"] not in seen:
                seen.add(e["type"])
                unique.append(e)
        return {
            "category": "buildci",
            "errors": unique,
            "error_count": len(unique),
        }

    # --- UE 빌드 에러 분석 ---
    errors = []
    error_files = set()
    failed_stage = "Unknown"

    # 무시할 패턴 (PowerShell 내부 에러 등)
    ignore_patterns = ["fullyqualifiederrorid", "categoryinfo", "erroraction", "errorvariable"]

    for line in log_lines:
        ll = line.lower()
        clean = line.replace("　", "").strip() if "　" in line and "error" in ll else line.strip()

        # 무시할 라인 스킵
        if any(p in ll for p in ignore_patterns):
            continue

        # 0) 빌드 툴(UBT/UAT) .NET 예외 — "error" 키워드가 없어 아래 패턴들에 안 잡힌다.
        #    예: "Unhandled exception. System.ArgumentException: Path fragment '...' ..."
        exc_match = re.search(r'(System\.[\w.]*Exception|\w*Exception)\s*:\s*(.+)', clean)
        if ("exception" in ll) and exc_match:
            errors.append({
                "file": "UnrealBuildTool", "line": "N/A",
                "code": exc_match.group(1).split(".")[-1],
                "message": exc_match.group(2).strip(),
                "category": "빌드툴 예외",
            })
            continue

        # 0b) 툴 자체 실패 요약 라인 (에러 상세가 위에서 안 잡혔을 때의 폴백)
        if re.search(r'(UnrealBuildTool|AutomationTool|BuildCookRun)\s+failed', clean, re.IGNORECASE) \
                or "build failed" in ll:
            errors.append({
                "file": "BuildTool", "line": "N/A",
                "code": "ToolFailed", "message": clean,
                "category": "빌드 실패",
            })
            continue

        # 1) C++ 컴파일 에러 (MSVC: file.cpp(line,col): error C1234: message)
        match = re.search(r'([^\s]+\.(?:cpp|h|cs|inl))\((\d+)(?:,\d+)?\)\s*:\s*error\s+(C\d+)\s*:\s*(.*)', clean)
        if match:
            errors.append({
                "file": match.group(1), "line": match.group(2),
                "code": match.group(3), "message": match.group(4).strip(),
                "category": "컴파일",
            })
            error_files.add(match.group(1))
            continue

        # 2) 링커 에러 (LNK1xxx, LNK2xxx)
        lnk_match = re.search(r'error\s+(LNK\d+)\s*:\s*(.*)', clean, re.IGNORECASE)
        if lnk_match:
            errors.append({
                "file": "Linker", "line": "N/A",
                "code": lnk_match.group(1), "message": lnk_match.group(2).strip(),
                "category": "링커",
            })
            continue

        # 3) 머티리얼 / 텍스처 에러
        if "logmaterial" in ll and "error" in ll:
            mat_match = re.search(r'Error:\s*(.*)', line, re.IGNORECASE)
            if mat_match:
                asset = ""
                asset_match = re.search(r"(\S+\.(?:uasset|umap))", line)
                if asset_match:
                    asset = asset_match.group(1)
                    error_files.add(asset)
                errors.append({
                    "file": asset or "Material", "line": "N/A",
                    "code": "Material", "message": mat_match.group(1).strip(),
                    "category": "머티리얼",
                })
                continue

        # 4) 블루프린트 에러
        if "logblueprint" in ll and "error" in ll:
            bp_match = re.search(r'Error:\s*(.*)', line, re.IGNORECASE)
            if bp_match:
                asset = ""
                asset_match = re.search(r"(\S+\.(?:uasset|umap))", line)
                if asset_match:
                    asset = asset_match.group(1)
                    error_files.add(asset)
                errors.append({
                    "file": asset or "Blueprint", "line": "N/A",
                    "code": "Blueprint", "message": bp_match.group(1).strip(),
                    "category": "블루프린트",
                })
                continue

        # 5) 셰이더 컴파일 에러
        if ("shader" in ll and "error" in ll) or "shadercompileworker" in ll and "error" in ll:
            shader_match = re.search(r'Error:\s*(.*)', line, re.IGNORECASE)
            if shader_match:
                errors.append({
                    "file": "Shader", "line": "N/A",
                    "code": "Shader", "message": shader_match.group(1).strip(),
                    "category": "셰이더",
                })
                continue

        # 6) 쿠킹 에러 (Asset)
        if "error" in ll and ("logcook" in ll or "assetlog" in ll or "logchooser" in ll or "failed to cook" in ll):
            cook_match = re.search(r'Error:?\s*(.*)', line, re.IGNORECASE)
            if cook_match:
                asset = ""
                asset_match = re.search(r"(\S+\.(?:uasset|umap))", line)
                if asset_match:
                    asset = asset_match.group(1)
                    error_files.add(asset)
                errors.append({
                    "file": asset or "Asset", "line": "N/A",
                    "code": "CookError", "message": cook_match.group(1).strip(),
                    "category": "쿠킹",
                })
                continue

        # 7) 패키지 누락
        if "can't find file" in ll or "unable to find" in ll or "missing package" in ll:
            pkg_match = re.search(r"(?:Can't find file|Unable to find|Missing package)[:\s]+(\S+)", line, re.IGNORECASE)
            msg = pkg_match.group(1) if pkg_match else line.strip()
            errors.append({
                "file": msg, "line": "N/A",
                "code": "MissingPkg", "message": line.strip(),
                "category": "패키지 누락",
            })
            continue

        # 8) 디스크 공간 부족
        if "disk space" in ll or "not enough space" in ll or "디스크 공간" in ll:
            errors.append({
                "file": "System", "line": "N/A",
                "code": "DiskSpace", "message": line.strip(),
                "category": "디스크",
            })
            continue

        # 9) 메모리 부족 (OOM)
        if "out of memory" in ll or "memory allocation" in ll and "error" in ll:
            errors.append({
                "file": "System", "line": "N/A",
                "code": "OutOfMemory", "message": line.strip(),
                "category": "메모리",
            })
            continue

        # 10) UE 일반 로그 에러 (LogXxx: Error: message)
        ue_log_match = re.search(r'(Log\w+):\s*Error:\s*(.*)', line)
        if ue_log_match:
            log_cat = ue_log_match.group(1)
            msg = ue_log_match.group(2).strip()
            if msg and not any(e["message"] == msg for e in errors):
                asset = ""
                asset_match = re.search(r"(\S+\.(?:uasset|umap|cpp|h))", line)
                if asset_match:
                    asset = asset_match.group(1)
                    error_files.add(asset)
                errors.append({
                    "file": asset or log_cat, "line": "N/A",
                    "code": log_cat, "message": msg,
                    "category": "UE 로그",
                })
                continue

        # 11) 일반 에러 (위에서 안 잡힌 것)
        if "error" in ll and "warning" not in ll:
            generic_match = re.search(r'error\s*:?\s*(.*)', line, re.IGNORECASE)
            if generic_match and len(generic_match.group(1).strip()) > 5:
                msg = generic_match.group(1).strip()
                if not any(e["message"] == msg for e in errors):
                    errors.append({
                        "file": "Unknown", "line": "N/A",
                        "code": "General", "message": msg,
                        "category": "기타",
                    })

    # Determine failed stage
    if any(build_state["stages"].get(s) == "failed" for s in ["compile"]):
        failed_stage = "Compile (C++)"
    elif any(build_state["stages"].get(s) == "failed" for s in ["cook"]):
        failed_stage = "Cook (Asset)"
    elif any(build_state["stages"].get(s) == "failed" for s in ["package"]):
        failed_stage = "Package"

    # Deduplicate
    seen = set()
    unique_errors = []
    for e in errors:
        key = f"{e['file']}:{e['line']}:{e['code']}"
        if key not in seen:
            seen.add(key)
            unique_errors.append(e)
        if len(unique_errors) >= 10:
            break

    if not unique_errors:
        return None

    error_details = ""
    for i, e in enumerate(unique_errors, 1):
        error_details += f"{i}. File: {e['file']}, Line: {e['line']}, Code: {e['code']}\n"
        error_details += f"   Error: {e['message']}\n\n"

    file_list = ", ".join(error_files) if error_files else "Unknown"

    prompt = f"""Unreal Engine 5.7 빌드가 {failed_stage} 단계에서 실패했습니다.
프로젝트: Proto_NAVI (Windows, Development 설정)

=== 에러 요약 ===
총 에러 수: {len(unique_errors)}
관련 파일: {file_list}

=== 에러 상세 ===
{error_details}
=== 요청 ===
위 빌드 에러를 분석하고 수정해주세요. 각 에러에 대해:
1. 에러 발생 원인 설명
2. 정확한 코드 수정 방법 제시
3. Unreal Engine 5.7 호환성 확인"""

    return {
        "category": "ue_build",
        "errors": unique_errors,
        "failed_stage": failed_stage,
        "error_count": len(unique_errors),
        "affected_files": list(error_files),
        "prompt": prompt,
    }


def send_slack(message):
    """Send Slack notification."""
    webhook = CONFIG.get("slack_webhook")
    if webhook:
        try:
            http_requests.post(webhook, json={"text": message}, timeout=10)
        except Exception:
            pass


def get_build_history():
    """Read build result JSON files and return sorted history."""
    results = []
    pattern = os.path.join(CONFIG["log_dir"], "build_result_*.json")
    for filepath in glob.glob(pattern):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                data["filename"] = os.path.basename(filepath)
                results.append(data)
        except Exception:
            pass
    results.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return results


def set_stage(stage_id, status):
    """Update a build stage status. When a stage becomes done/active, mark all prior pending stages as done."""
    stage_ids = [s["id"] for s in STAGES]
    idx = stage_ids.index(stage_id) if stage_id in stage_ids else -1

    # skipped 로 확정된 단계(Git Pull / Editor Build)는 이후 로그 때문에 되살아나지 않게 한다.
    if status == "active" and build_state["stages"].get(stage_id) == "skipped":
        return

    # 파이프라인 역행 방지: 더 뒤 단계가 이미 active/done 인데 앞 단계를 다시 active 로
    # 되돌리려는 오검출(예: 쿠킹 로그 "Building static mesh SM_StairStep_02c" 이 Compile 규칙에 매칭)
    # 은 무시하고 done 으로 확정한다. 이게 없으면 뒤 단계 실패가 앞 단계 실패로 잘못 표시됨.
    if status == "active" and idx >= 0:
        for j in range(idx + 1, len(stage_ids)):
            if build_state["stages"][stage_ids[j]] in ("active", "done"):
                if build_state["stages"][stage_id] != "failed":
                    build_state["stages"][stage_id] = "done"
                return

    build_state["stages"][stage_id] = status
    if status == "active":
        build_state["active_stage"] = stage_id

    # 파이프라인은 순차 진행이므로, 어떤 단계가 시작/완료되면 그보다 앞 단계는 모두 끝난 것이다.
    # (pending 뿐 아니라 active 도 done 으로 확정 — 안 그러면 앞 단계가 계속 진행 중으로 남아
    #  실패 시 관계없는 앞 단계까지 같이 실패로 표시된다. failed/skipped 는 그대로 보존.)
    if status in ("done", "active"):
        for i in range(idx):
            prev_id = stage_ids[i]
            if build_state["stages"][prev_id] in ("pending", "active"):
                build_state["stages"][prev_id] = "done"


def parse_build_progress(line):
    """Parse UAT output to estimate build progress and update stages."""
    line_lower = line.lower()

    # --- Init / Patch ---
    if "[step 1/" in line_lower or "git pull" in line_lower:
        set_stage("init", "done")
        if "skipped" in line_lower:
            set_stage("gitpull", "skipped")
        else:
            set_stage("gitpull", "active")
        return "Git Pull...", 5

    if "[step 2/" in line_lower or "clean" in line_lower and "step" in line_lower:
        set_stage("gitpull", "done") if build_state["stages"]["gitpull"] != "skipped" else None
        return None, None

    if "[step 3/" in line_lower or "patching" in line_lower:
        if build_state["stages"]["gitpull"] == "active":
            set_stage("gitpull", "done")
        set_stage("init", "done")
        return "Patching .uproject...", 8

    # --- Editor Build -> Game Compile ---
    # 쿠킹은 에디터 바이너리로 하므로 UAT 가 '에디터 타겟'을 먼저, 그다음 '게임 타겟'을 빌드한다.
    # 두 단계를 UBT 호출 줄의 타겟 이름으로 구분한다:
    #   에디터: "UnrealBuildTool.dll Proto_NAVIEditor Win64 ..."
    #   게임  : "UnrealBuildTool.dll Proto_NAVI Win64 ..."
    _proj = CONFIG["project_name"].lower()

    # ps1 이 'C++ 변경 없음' 으로 판정해 에디터 빌드를 건너뛴 경우
    if "에디터 빌드 불필요" in line or "[skip] 에디터 빌드" in line_lower:
        set_stage("editor", "skipped")
        return "Editor build skipped (no C++ change)", 10

    if "[step 4/" in line_lower:
        set_stage("editor", "active")   # skipped 면 set_stage 가 무시한다
        return "Building (editor first)...", 10

    if "build command started" in line_lower:
        set_stage("editor", "active")
        return "Compiling editor (for cook)...", 12

    if f"{_proj}editor" in line_lower:
        set_stage("editor", "active")
        return "Compiling editor (for cook)...", 14

    if "unrealbuildtool" in line_lower and f"{_proj} win64" in line_lower:
        set_stage("editor", "done")
        set_stage("compile", "active")
        return "Compiling game...", 20

    # 개별 .cpp 컴파일/링크 줄은 에디터·게임 양쪽에서 똑같이 나온다.
    # 어느 쪽인지 구분할 수 없으므로 단계는 건드리지 않고 진행 문구만 갱신한다.
    if "compile " in line_lower and ".cpp" in line_lower:
        return "Compiling C++...", None

    if "creating library" in line_lower or "link " in line_lower:
        return "Linking...", None

    # --- Cook ---
    if "cook command started" in line_lower:
        set_stage("compile", "done")
        set_stage("cook", "active")
        return "Cooking assets...", 30

    if "cooking" in line_lower and build_state["active_stage"] != "cook":
        set_stage("compile", "done")
        set_stage("cook", "active")
        return "Cooking assets...", 35

    if "saved packages" in line_lower or "cooked " in line_lower:
        set_stage("cook", "active")
        return "Cooking assets...", 45

    if "shadercompileworker" in line_lower or "shader" in line_lower and "compil" in line_lower:
        set_stage("cook", "active")
        return "Compiling shaders...", 40

    # --- Stage ---
    if "stage command started" in line_lower or ("staging" in line_lower and "commandlet" not in line_lower):
        set_stage("cook", "done")
        set_stage("stage", "active")
        return "Staging...", 55

    # --- Package ---
    if "package command started" in line_lower or "packaging" in line_lower:
        set_stage("stage", "done")
        set_stage("package", "active")
        return "Packaging...", 65

    # --- Archive ---
    if "archive command started" in line_lower or "archiving" in line_lower:
        set_stage("package", "done")
        set_stage("archive", "active")
        return "Archiving...", 72

    # --- Done ---
    # zip 압축 단계 제거됨 — Archive 가 마지막 단계. "BUILD SUCCESSFUL" 이 곧 완료.
    if "build successful" in line_lower:
        set_stage("archive", "done")
        return "BUILD SUCCESSFUL!", 90

    if "build failed" in line_lower:
        for s in STAGES:
            if build_state["stages"][s["id"]] == "active":
                set_stage(s["id"], "failed")
        return "BUILD FAILED", -1

    return None, None


def run_build(config, clean, git_pull, branch="", slack_notify=False):
    """Execute the build in a background thread."""
    global build_state

    if not local_config.get("uproject_path") or not local_config.get("engine_root"):
        return False, "UE 프로젝트 경로와 엔진 경로를 먼저 설정해주세요. (Settings)"

    with build_lock:
        if build_state["is_building"]:
            return False, "Build already in progress!"

        build_state["is_building"] = True
        build_state["log_lines"] = []
        build_state["current_step"] = "Starting build..."
        build_state["progress"] = 0
        build_state["start_time"] = datetime.now().isoformat()
        build_state["config"] = config
        build_state["clean"] = clean
        build_state["git_pull"] = git_pull
        build_state["build_number"] += 1
        build_state["stages"] = make_default_stages()
        build_state["active_stage"] = ""
        build_state["error_analysis"] = None
        build_state["cook_warnings"] = None

        # Set init as active
        set_stage("init", "active")

    def _log(msg):
        """Add a log line to build state."""
        build_state["log_lines"].append(msg)
        if len(build_state["log_lines"]) > 2000:
            build_state["log_lines"] = build_state["log_lines"][-2000:]

    def _build_thread():
        global build_state, build_process, build_cancelled
        build_cancelled = False
        try:
            # Branch checkout before build
            if branch and local_config.get("git_repo"):
                _log(f"[GIT] Switching to branch: {branch}")
                try:
                    subprocess.run(
                        ["git", "fetch", "--all"],
                        cwd=local_config["git_repo"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30
                    )
                    checkout_result = subprocess.run(
                        ["git", "checkout", branch],
                        cwd=local_config["git_repo"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15
                    )
                    if checkout_result.returncode != 0:
                        _log(f"[ERROR] Branch checkout failed: {checkout_result.stderr.strip()}")
                        build_state["current_step"] = f"Branch checkout failed: {branch}"
                        build_state["progress"] = -1
                        build_state["is_building"] = False
                        return
                    _log(f"[OK] Switched to branch: {branch}")
                except Exception as e:
                    _log(f"[ERROR] Git error: {str(e)}")
                    build_state["is_building"] = False
                    return

            args = [
                "powershell.exe",
                "-ExecutionPolicy", "Bypass",
                "-File", CONFIG["build_script"],
                "-UProjectPath", local_config["uproject_path"],
                "-EngineRoot", local_config["engine_root"],
                "-OutputDir", get_output_dir(),
                "-LogDir", CONFIG["log_dir"],
            ]
            if local_config.get("git_repo"):
                args.extend(["-GitRepo", local_config["git_repo"]])
            if not git_pull:
                args.append("-NoPull")
            # 결과물은 빌드마다 새 폴더로 쌓이고 최근 N개만 남긴다.
            # Clean Output 토글이 켜지면 N=1 → 이번 빌드만 남기고 이전 결과물 전부 삭제.
            keep_builds = 1 if clean else int(local_config.get("keep_builds", 5) or 5)
            args.extend(["-KeepBuilds", str(keep_builds)])
            if slack_notify:
                # 이 스위치가 없으면 ps1 은 Slack 알림(실패/gitpull 실패)을 보내지 않는다
                args.append("-NotifySlack")
            args.extend(["-BuildConfig", config])

            build_state["current_step"] = "Initializing build..."
            build_state["progress"] = 2

            # 바이너리로 읽어 줄마다 UTF-8/OEM 스마트 디코딩(decode_build_line) — 한글 깨짐 방지
            process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=1,
            )
            build_process = process

            for raw_line in process.stdout:
                if build_cancelled:
                    break
                line = decode_build_line(raw_line).rstrip()
                if line:
                    _log(line)

                    step, progress = parse_build_progress(line)
                    if step:
                        build_state["current_step"] = step
                    if progress and progress > build_state["progress"]:
                        build_state["progress"] = progress

            process.wait(timeout=5) if not build_cancelled else None

            if build_cancelled:
                _log("[CANCELLED] Build was cancelled by user.")
                build_state["current_step"] = "Build cancelled."
                build_state["progress"] = 0
                for s in STAGES:
                    if build_state["stages"][s["id"]] == "active":
                        build_state["stages"][s["id"]] = "pending"
                build_process = None
                return

            if process.returncode == 0:
                # Build succeeded — 남은 active/pending 단계 전부 done 처리
                for s in STAGES:
                    if build_state["stages"][s["id"]] in ("active", "pending"):
                        set_stage(s["id"], "done")
                build_state["current_step"] = "BUILD COMPLETE!"
                build_state["progress"] = 100
                _log("[OK] Build complete!")

                # 빌드가 '성공' 이어도 쿠킹이 조용히 버린 참조가 있는지 확인한다.
                # 이런 빌드는 실행 시 크래시로 이어질 수 있으므로 성공 시에도 반드시 알린다.
                cook_warnings = analyze_cook_warnings(build_state["log_lines"])
                build_state["cook_warnings"] = cook_warnings
                if cook_warnings:
                    _log(f"[WARN] 쿠킹 경고 {cook_warnings['count']}건 — 빌드는 성공했지만 참조가 깨졌을 수 있습니다.")
                    for it in cook_warnings["items"]:
                        _log(f"[WARN]   [{it['title']}] {it['detail'].splitlines()[0]}")

                if slack_notify:
                    if cook_warnings:
                        send_slack(f"[SUCCESS] Proto_NAVI Build SUCCESS "
                                   f"(주의: 쿠킹 경고 {cook_warnings['count']}건 — 실행 확인 필요)")
                    else:
                        send_slack(f"[SUCCESS] Proto_NAVI Build SUCCESS")
            else:
                build_state["current_step"] = f"BUILD FAILED (Exit Code: {process.returncode})"
                if build_state["progress"] > 0:
                    build_state["progress"] = -1
                for s in STAGES:
                    if build_state["stages"][s["id"]] == "active":
                        set_stage(s["id"], "failed")

                # Analyze errors and generate AI prompt
                analysis = analyze_build_errors(build_state["log_lines"])
                build_state["error_analysis"] = analysis

        except Exception as e:
            build_state["current_step"] = f"ERROR: {str(e)}"
            build_state["progress"] = -1
        finally:
            # .uproject 복원 (어떤 상황에서든 무조건 실행)
            uproject = local_config.get("uproject_path", "")
            backup = uproject + ".backup" if uproject else ""
            if backup and os.path.exists(backup):
                try:
                    import shutil
                    shutil.copy2(backup, uproject)
                    os.remove(backup)
                    _log("[OK] .uproject restored.")
                except Exception:
                    pass

            build_process = None
            build_state["is_building"] = False

    thread = threading.Thread(target=_build_thread, daemon=True)
    thread.start()
    return True, "Build started!"


# --- Routes ---

@app.route("/")
def index():
    return render_template("index.html", config=CONFIG, stages=STAGES)


@app.route("/api/status")
def api_status():
    """Return current build status including stages."""
    elapsed = ""
    if build_state["start_time"] and build_state["is_building"]:
        start = datetime.fromisoformat(build_state["start_time"])
        delta = datetime.now() - start
        minutes, seconds = divmod(int(delta.total_seconds()), 60)
        hours, minutes = divmod(minutes, 60)
        elapsed = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    return jsonify({
        "is_building": build_state["is_building"],
        "current_step": build_state["current_step"],
        "progress": build_state["progress"],
        "elapsed": elapsed,
        "build_number": build_state["build_number"],
        "config": build_state["config"],
        "log_count": len(build_state["log_lines"]),
        "stages": build_state["stages"],
        "active_stage": build_state["active_stage"],
        "error_analysis": build_state["error_analysis"],
        "cook_warnings": build_state["cook_warnings"],
    })


@app.route("/api/logs")
def api_logs():
    """Return build logs."""
    since = request.args.get("since", 0, type=int)
    lines = build_state["log_lines"][since:]
    return jsonify({
        "lines": lines,
        "total": len(build_state["log_lines"]),
    })


@app.route("/api/open-output", methods=["POST"])
def api_open_output():
    """결과물 루트 폴더(OUTPUT)를 탐색기로 연다.

    빌드마다 <브랜치>_<설정>_<시각> 폴더가 쌓이므로, 루트를 열어 전체를 보여준다.
    (폴더를 최신순으로 훑거나 이전 빌드와 비교하기 편하다)
    """
    target = get_output_dir()

    # 아직 빌드 전이면 폴더가 없을 수 있다 -> 만들어서 열어준다(빈 폴더라도 위치는 확인 가능)
    if not os.path.isdir(target):
        try:
            os.makedirs(target, exist_ok=True)
        except Exception as e:
            return jsonify({"success": False, "message": f"결과물 폴더가 없습니다: {e}"}), 404

    try:
        # explorer 는 폴더를 정상적으로 열어도 종료 코드 1 을 내는 경우가 있어 반환값은 보지 않는다.
        subprocess.Popen(["explorer", os.path.normpath(target)])
        return jsonify({"success": True, "path": target})
    except Exception as e:
        return jsonify({"success": False, "message": f"폴더를 열지 못했습니다: {e}"}), 500


@app.route("/api/build", methods=["POST"])
def api_build():
    """Start a new build."""
    data = request.get_json() or {}
    config = data.get("config", "Development")
    clean = data.get("clean", False)
    git_pull = data.get("git_pull", True)
    branch = data.get("branch", "")
    slack_notify = data.get("slack_notify", local_config.get("slack_notify", False))

    if build_state["is_building"]:
        return jsonify({"success": False, "message": "Build already in progress!"}), 409

    success, message = run_build(config, clean, git_pull, branch, slack_notify)
    return jsonify({"success": success, "message": message})


@app.route("/api/cancel", methods=["POST"])
def api_cancel():
    """Cancel the current build."""
    global build_process, build_cancelled

    if not build_state["is_building"]:
        return jsonify({"success": False, "message": "No build in progress."}), 400

    build_cancelled = True

    if build_process:
        try:
            # Kill the process tree (PowerShell + UAT + child processes)
            import signal
            pid = build_process.pid
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True, timeout=10
            )
        except Exception:
            try:
                build_process.kill()
            except Exception:
                pass

    return jsonify({"success": True, "message": "Build cancelled."})


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Upload NaviBuild.zip to Google Drive (standalone, no build required)."""
    if build_state["is_building"]:
        return jsonify({"success": False, "message": "Build in progress, please wait."}), 409

    zip_path = get_zip_path()
    if not os.path.exists(zip_path):
        return jsonify({"success": False, "message": "NaviBuild.zip not found. Build first!"}), 404

    # Run upload in background
    def _upload_thread():
        build_state["is_building"] = True
        build_state["log_lines"] = []
        build_state["current_step"] = "Uploading to Google Drive..."
        build_state["progress"] = 88
        build_state["start_time"] = datetime.now().isoformat()
        build_state["stages"] = make_default_stages()

        # Mark build stages as done (already completed)
        for s in STAGES:
            if s["id"] not in ("upload",):
                set_stage(s["id"], "done")
        set_stage("upload", "active")

        def _log(msg):
            build_state["log_lines"].append(msg)

        try:
            drive_link = upload_to_gdrive(zip_path, _log)
            if drive_link:
                set_stage("upload", "done")
                build_state["current_step"] = "Upload complete!"
                build_state["progress"] = 100
                send_slack(f"[UPLOAD] NaviBuild.zip uploaded to Google Drive: {drive_link}")
            else:
                set_stage("upload", "failed")
                build_state["current_step"] = "Upload failed."
                build_state["progress"] = -1
        except Exception as e:
            set_stage("upload", "failed")
            build_state["current_step"] = f"Upload error: {str(e)}"
            build_state["progress"] = -1
        finally:
            build_state["is_building"] = False

    thread = threading.Thread(target=_upload_thread, daemon=True)
    thread.start()
    return jsonify({"success": True, "message": "Upload started!"})


@app.route("/api/history")
def api_history():
    """Return build history."""
    history = get_build_history()
    return jsonify(history[:20])


@app.route("/api/git-info")
def api_git_info():
    """Return current git info."""
    git_repo = local_config.get("git_repo")
    if not git_repo:
        return jsonify({"error": "Git repo path not configured. Set it in Settings."})
    try:
        result = subprocess.run(
            ["git", "log", "--oneline", "-5"],
            cwd=git_repo,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5
        )
        branch = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=git_repo,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5
        )
        return jsonify({
            "branch": branch.stdout.strip(),
            "recent_commits": result.stdout.strip().split("\n"),
        })
    except Exception as e:
        return jsonify({"error": str(e)})


@app.route("/api/git-branches")
def api_git_branches():
    """Return list of branches and tags."""
    git_repo = local_config.get("git_repo")
    if not git_repo:
        return jsonify({"branches": [], "tags": []})
    try:
        # Local + remote branches
        br = subprocess.run(
            ["git", "branch", "-a", "--format=%(refname:short)"],
            cwd=git_repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10
        )
        current = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=git_repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5
        )
        # Tags
        tg = subprocess.run(
            ["git", "tag", "--sort=-creatordate"],
            cwd=git_repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10
        )

        raw_branches = [b.strip() for b in br.stdout.strip().split("\n") if b.strip()]
        # Clean up: remove "origin/" prefix duplicates, keep unique names
        seen = set()
        branches = []
        for b in raw_branches:
            name = b.replace("origin/", "") if b.startswith("origin/") else b
            if name not in seen and name != "origin" and name != "HEAD":
                seen.add(name)
                branches.append(name)

        tags = [t.strip() for t in tg.stdout.strip().split("\n") if t.strip()]

        return jsonify({
            "branches": branches,
            "tags": tags[:20],
            "current": current.stdout.strip(),
        })
    except Exception as e:
        return jsonify({"branches": [], "tags": [], "error": str(e)})


@app.route("/api/local-config")
def api_get_local_config():
    """Return local config (per-PC settings)."""
    return jsonify(local_config)


@app.route("/api/local-config", methods=["POST"])
def api_set_local_config():
    """Save local config (per-PC settings)."""
    global local_config
    data = request.get_json() or {}

    for key in LOCAL_CONFIG_DEFAULTS:
        if key in data:
            if isinstance(LOCAL_CONFIG_DEFAULTS[key], bool):
                local_config[key] = bool(data[key])
            else:
                local_config[key] = data[key].strip() if isinstance(data[key], str) else data[key]

    # 저장 시에도 잘못된 값(폴더/오타/빈 값)은 자동 보정
    local_config["uproject_path"] = resolve_uproject_path(local_config.get("uproject_path"))
    local_config["engine_root"] = resolve_engine_root(
        local_config.get("engine_root"), local_config.get("uproject_path"))
    if not local_config.get("output_dir"):
        local_config["output_dir"] = DERIVED_OUTPUT_DIR

    local_config["git_repo"] = resolve_git_repo(local_config.get("git_repo"))

    save_local_config(local_config)
    return jsonify({"success": True, "config": local_config})


if __name__ == "__main__":
    os.makedirs(CONFIG["log_dir"], exist_ok=True)

    history = get_build_history()
    build_state["build_number"] = len(history)

    print("=" * 50)
    print("  Proto_NAVI Build Dashboard")
    print("  http://localhost:5000")
    print(f"  BuildCI Root: {BUILDCI_ROOT}")
    print("=" * 50)

    if not local_config.get("uproject_path"):
        print("  [!] UE project path not set. Configure in Settings.")

    app.run(host="0.0.0.0", port=5000, debug=False)
