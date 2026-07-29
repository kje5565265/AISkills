# -*- coding: utf-8 -*-
"""
Telegraph 양방향 동기화 도구 공통 헬퍼 (Phase 6.1)

사양서 권위: docs/dev-plans/2026-05-03_telegraph-phase1-code.md §10.6
관련 사양서: docs/combat-specs/31-telegraph-system.md §3.6 / §10.1
            docs/combat-specs/18b-attackinfo-composite-key-revision.md §10.5

UE 5.7 AnimMontage.Notifies 가 Python protected 라 ue-tool.sh + montage_modify
(HTTP REST API) 경유. 모든 도구 (seed / export / import / verify) 가 본 모듈을 import.
"""

import csv
import json
import os
import subprocess
from collections import defaultdict

# ============================================================
# 상수
# ============================================================

def _normalize_path(path):
    return os.path.abspath(path).replace('\\', '/')


def _find_git_toplevel():
    """git toplevel을 기준 경로로 사용하고, git 부재 시 스크립트 위치에서 역산한다."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        result = subprocess.run(
            ['git', 'rev-parse', '--show-toplevel'],
            capture_output=True,
            text=True,
            check=True,
            cwd=script_dir,
        )
        return _normalize_path(result.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        return _normalize_path(os.path.join(script_dir, '..', '..', '..'))


GIT_TOPLEVEL        = _find_git_toplevel()
PROTO_NAVI_ROOT     = _normalize_path(os.path.join(GIT_TOPLEVEL, 'Proto_NAVI'))
GAME_DATA_TABLE     = _normalize_path(os.path.join(GIT_TOPLEVEL, 'GameDataTable'))

UE_TOOL_SH          = _normalize_path(os.path.join(PROTO_NAVI_ROOT, 'Scripts', 'ue-tool.sh'))
RESULT_CSV_DIR      = _normalize_path(os.path.join(GAME_DATA_TABLE, 'ResultCSV'))
USED_XLSX_DIR       = _normalize_path(os.path.join(GAME_DATA_TABLE, 'Used'))
FIRST_EXPORT_MARKER = _normalize_path(os.path.join(GAME_DATA_TABLE, 'FIRST_EXPORT_DONE.marker'))

# Enemy / Hero 보스 + 일반 공격 몽타주 검색 경로 (NodeTable.ComboMontage 기반이므로 직접 사용 빈도 적음)
MONTAGE_SEARCH_PATHS = {
    'enemy': [
        '/Game/Animation/AnimationMontage/Enemy/Normal',
        '/Game/Animation/AnimationMontage/Enemy/Air',
        '/Game/Animation/AnimationMontage/Enemy/ActiveSkill',
    ],
    'hero': [
        '/Game/Animation/AnimationMontage/Normal',
        '/Game/Animation/AnimationMontage/Air',
    ],
}

# 단일 값 12 필드명 (PascalCase — UPROPERTY 그대로) 사양서 §3.6 / dev-plan §10.2 정본
SINGLE_VALUE_FIELDS = [
    'DamageHealth',
    'DamagePosture',
    'bIsUnblockable',
    'bIsUnparryable',
    'HitReactionType',
    'AttackDirection',
    'PerilousType',
    'Category',
    'Reach',
    'CounterHitMult',
    'StaminaCostOnBlock',
    'MovesetGroup',
]

# 자동 이관 가능 (legacy AttackInfo backup xlsx 매핑) — Phase 2.5 seed 대상
# 옛 컬럼은 ! 접두사 부여 (FString) 였으나 현재는 ! 제거 후 EHitReactionType / EAttackDirection 으로 변환
LEGACY_AUTO_FIELDS = [
    'DamageHealth',
    'DamagePosture',
    'bIsUnblockable',
    'bIsUnparryable',
    'CounterHitMult',
    'StaminaCostOnBlock',
    'HitReactionType',
    'AttackDirection',
]

# legacy backup xlsx 컬럼명 (! 접두사 포함) → 신규 컬럼명 매핑
LEGACY_BACKUP_COLUMN_MAP = {
    'DamageHealth':       'DamageHealth',
    'DamagePosture':      'DamagePosture',
    'bIsUnblockable':     'bIsUnblockable',
    'bIsUnparryable':     'bIsUnparryable',
    'CounterHitMult':     'CounterHitMult',
    'StaminaCostOnBlock': 'StaminaCostOnBlock',
    '!HitReactionType':   'HitReactionType',
    '!AttackDirection':   'AttackDirection',
}

# legacy HitReactionType (5종) → 신규 EHitReactionType (10종) 매핑
LEGACY_HIT_REACTION_MAP = {
    'None':      'None',
    'Light':     'Flinch',     # byte=1 의미 동일
    'Medium':    'Medium',
    'Heavy':     'Heavy',
    'Launch':    'Knockdown',  # byte=4 의미 변화 — F-18-A audit 결정 (Knockdown 통일)
    'Explosion': 'Knockdown',  # 더 옛 enum 호환
}

# legacy AttackDirection (옛 짧은 이름) → 신규 EAttackDirection (9방향) 매핑
LEGACY_ATTACK_DIRECTION_MAP = {
    'None':          'None',
    'Up':            'Top',
    'Down':          'Bottom',
    'Left':          'Left',
    'Right':         'Right',
    'Center':        'Center',
    'UpLeft':        'LeftTop',
    'UpRight':       'RightTop',
    'DownLeft':      'LeftBottom',
    'DownRight':     'RightBottom',
    'ForwardThrust': 'Center',  # 정면 찌르기 — 신규 enum 의 Center 로 매핑 (PerilousType=Thrust 별도 처리)
}

ATTACK_INFO_ID_FIELD = 'AttackInfoID'


# ============================================================
# Y2 키 헬퍼 (사양서 §3.3.1 / 18b §10.5.1 / dev-plan §10.6.2 정본)
# ============================================================

def make_y2_key(base_attack_info_id, trace_index):
    """단발 또는 첫 trace 는 suffix 없음. 후속은 _T1, _T2, ..."""
    if trace_index == 0:
        return base_attack_info_id
    return f'{base_attack_info_id}_T{trace_index}'


def strip_y2_suffix(attack_info_id):
    """Y2 키 → base 키. _T<숫자> suffix 제거."""
    idx = attack_info_id.rfind('_T')
    if idx > 0:
        suffix = attack_info_id[idx + 2:]
        if suffix.isdigit():
            return attack_info_id[:idx]
    return attack_info_id


# ============================================================
# UELLMToolkit ue-tool.sh subprocess 헬퍼
# ============================================================

def call_ue_tool(tool, payload, timeout_seconds=60):
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    cmd = ['bash', UE_TOOL_SH, 'call', '--raw', tool, json.dumps(payload)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                encoding='utf-8', env=env, timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        return None, f'timeout ({timeout_seconds}s)'
    if result.returncode != 0:
        try:
            data = json.loads(result.stdout)
            msg = data.get('message', result.stderr.strip()[:200])
        except Exception:
            msg = result.stderr.strip()[:200] or 'unknown'
        return None, f'rc={result.returncode}: {msg}'
    try:
        return json.loads(result.stdout), None
    except json.JSONDecodeError as e:
        return None, f'JSON parse: {e}'


def get_montage_notifies(montage_path):
    """montage_modify get_info → notifies 배열. (notifies, error)."""
    resp, err = call_ue_tool('montage_modify',
                             {'operation': 'get_info', 'montage_path': montage_path})
    if err:
        return None, err
    if not resp.get('success', False):
        return None, resp.get('message', 'unknown')
    return resp.get('data', {}).get('notifies', []), None


def set_notify_properties(montage_path, notify_index, properties):
    """montage_modify set_notify_properties — properties dict 일괄 set."""
    resp, err = call_ue_tool('montage_modify', {
        'operation':    'set_notify_properties',
        'montage_path': montage_path,
        'notify_index': notify_index,
        'properties':   properties,
    })
    if err:
        return False, err
    if not resp.get('success', False):
        return False, resp.get('message', 'unknown')
    return True, None


def save_all_assets():
    resp, err = call_ue_tool('asset', {'operation': 'save_all'})
    return (err is None and resp.get('success', False)), err


# ============================================================
# 몽타주 → ANS_CombatTrace 추출 (트랙+시간 정렬)
# ============================================================

def extract_combat_trace_notifies(montage_path):
    """ANS_CombatTrace notify 만 필터 + 트랙+시간 정렬. (list[dict], error).
    각 dict: { index, name, trigger_time, duration, track_index, notify_state_class, attack_info_id? }"""
    notifies, err = get_montage_notifies(montage_path)
    if err:
        return [], err
    traces = []
    for n in notifies or []:
        if n.get('notify_state_class') == 'ANS_CombatTrace':
            traces.append({
                'index':              int(n.get('index', -1)),
                'name':               n.get('name', ''),
                'trigger_time':       float(n.get('trigger_time', 0.0)),
                'duration':           float(n.get('duration', 0.0)),
                'track_index':        int(n.get('track_index', 0)),
                'notify_state_class': n.get('notify_state_class'),
            })
    # 18b §10.5 I-1 자동 도출 정렬
    traces.sort(key=lambda t: (t['trigger_time'], t['track_index']))
    return traces, None


# ============================================================
# CSV 파싱
# ============================================================

def parse_nodetable_csv(sheet):
    """NodeTable_<sheet>.csv → ComboMontage 풀경로 → BaseAttackInfoID 매핑.
    중복 매핑 (분기 콤보 alt) 은 별도 보고."""
    csv_path = os.path.join(RESULT_CSV_DIR, f'NodeTable_{sheet.capitalize()}.csv')
    if not os.path.exists(csv_path):
        return None, defaultdict(list), f'CSV 부재: {csv_path}'

    montage_to_id = {}
    duplicates = defaultdict(list)
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            attack_info_id = (row.get('AttackInfoID') or '').strip()
            combo_montage  = (row.get('ComboMontage')  or '').strip()
            if not attack_info_id or not combo_montage:
                continue
            normalized = combo_montage.split('.')[0]
            if normalized in montage_to_id:
                duplicates[normalized].append(attack_info_id)
            else:
                montage_to_id[normalized] = attack_info_id
    return montage_to_id, duplicates, None


def parse_attack_info_csv(sheet):
    """AttackInfo_<sheet>.csv → AttackInfoID 그룹 → 첫 키프레임 행 (TimeRatio=0.0) 의 단일 값 12 dict.
    같은 AttackInfoID 가 여러 행에 걸쳐 있을 수 있으나 (TimeRatio=0.0/1.0 분할), 단일 값 12 는 첫 행에만."""
    csv_path = os.path.join(RESULT_CSV_DIR, f'AttackInfo_{sheet.capitalize()}.csv')
    if not os.path.exists(csv_path):
        return {}, f'CSV 부재: {csv_path}'

    groups = {}
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            attack_info_id = (row.get('AttackInfoID') or '').strip()
            if not attack_info_id:
                continue
            time_ratio_str = (row.get('TimeRatio') or '').strip()
            try:
                time_ratio = float(time_ratio_str) if time_ratio_str else 0.0
            except ValueError:
                time_ratio = 0.0
            # 단일 값 12 는 TimeRatio=0.0 첫 키프레임 행에만
            if time_ratio > 0.001:
                continue
            entry = {}
            for field in SINGLE_VALUE_FIELDS:
                raw = row.get(field, '')
                entry[field] = raw if raw is not None else ''
            groups[attack_info_id] = entry
    return groups, None


# ============================================================
# 마커 파일 (G1 가드)
# ============================================================

def first_export_marker_exists():
    return os.path.exists(FIRST_EXPORT_MARKER)


def write_first_export_marker():
    with open(FIRST_EXPORT_MARKER, 'w', encoding='utf-8') as f:
        f.write('Phase 6.1 first export done.\n')


# ============================================================
# 값 변환 헬퍼
# ============================================================

def parse_bool(s):
    if isinstance(s, bool):
        return s
    return str(s).strip().lower() in ('true', '1', 'yes', 'y')


def parse_float(s, default=0.0):
    try:
        return float(s) if str(s).strip() else default
    except (TypeError, ValueError):
        return default


def normalize_property_value(field_name, raw):
    """CSV 의 문자열 값을 set_notify_properties 가 받는 타입으로 변환.
    bool / float / enum-string 처리."""
    if field_name in ('bIsUnblockable', 'bIsUnparryable'):
        return parse_bool(raw)
    if field_name in ('DamageHealth', 'DamagePosture', 'CounterHitMult',
                      'StaminaCostOnBlock', 'Reach'):
        return parse_float(raw, 0.0)
    # enum / string 그대로 (예: HitReactionType="Flinch", AttackDirection="Right")
    return str(raw).strip() if raw else 'None'
