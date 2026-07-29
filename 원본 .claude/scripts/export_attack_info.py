# -*- coding: utf-8 -*-
"""
Phase 6.1 export — ANS_CombatTrace BP → AttackInfo.xlsx (양방향 동기화 정본 read)

사양서 권위: docs/dev-plans/2026-05-03_telegraph-phase1-code.md §10.6.1
            docs/combat-specs/18b-attackinfo-composite-key-revision.md §10.2 (S-1 키프레임 행)

흐름:
  1. (사전) BP dump JSON 이 <GameDataTable>/_backup_xlsx/bp_dump_ans_combat_trace.json 에 존재
     이 파일은 in-editor Python (AnimationLibrary 우회 + FHitboxTransformKey iterate) 으로 생성.
     별도 trigger 옵션: --trigger-dump (execute_script 호출 + 폴링).
  2. xlsx 타임스탬프 백업 (`.xlsx.bak_YYYYMMDD-HHMMSS`)
  3. AttackInfo.xlsx Hero/Enemy 시트 4행+ 전체 삭제 후 BP 데이터로 재구성
     - Y2 키 그룹 = TransformKeys 개수 만큼 행 (가변 길이 키 지원)
     - 첫 키프레임 행 (TimeRatio = key[0].TimeRatio): 단일 값 12 + 시계열
     - 후속 행: 시계열만
  4. FIRST_EXPORT_DONE.marker 생성

가드:
  G2 — dump JSON 부재 또는 비어있으면 거부 (--force 강제)

경로 정책 (2026-05-11 — 하드코딩 폐기):
  CURRENT_XLSX / BACKUP_DIR / BP_DUMP_JSON / NodeTable CSV 경로는 ans_sync_common 의
  git toplevel 기반 동적 감지 사용 (`common.USED_XLSX_DIR`, `common.GAME_DATA_TABLE`,
  `common.RESULT_CSV_DIR`). 머신/디렉토리 위치 무관 작동.

실행:
  python "<PROJECT_ROOT>/.claude/scripts/export_attack_info.py"
  python "<PROJECT_ROOT>/.claude/scripts/export_attack_info.py" --sheet=both --apply
  python "<PROJECT_ROOT>/.claude/scripts/export_attack_info.py" --sheet=both --apply --trigger-dump

  <PROJECT_ROOT> = 본 머신의 Proto_NAVI 디렉토리 (예: D:/Github/Proto_NAVI/Proto_NAVI)
"""

import json
import openpyxl
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ans_sync_common as common


# 경로는 ans_sync_common 의 git toplevel 기반 동적 감지 사용 (하드코딩 폐기, 2026-05-11)
CURRENT_XLSX     = f'{common.USED_XLSX_DIR}/AttackInfo.xlsx'
BACKUP_DIR       = f'{common.GAME_DATA_TABLE}/_backup_xlsx'  # .gitignore: _backup_*/
BP_DUMP_JSON     = f'{BACKUP_DIR}/bp_dump_ans_combat_trace.json'

# in-editor Python (execute_script trigger 시 사용) — 본 파일과 동기화 유지
# path 는 외부 substitution (`render_editor_dump_script()`) 으로 동적 주입
EDITOR_DUMP_SCRIPT = r'''"""
/** @UnrealClaude Script
 * @Description: NodeTable Hero/Enemy 전체 ANS_CombatTrace UPROPERTY+TransformKeys dump → JSON 파일
 *               (export_attack_info.py --trigger-dump 가 호출).
 */
"""
import unreal, json, csv, os

NODE_TABLES = {
    'hero':  r'__NODE_HERO__',
    'enemy': r'__NODE_ENEMY__',
}
OUTPUT_JSON = r'__OUTPUT_JSON__'

SINGLE_FIELDS = [
    'DamageHealth', 'DamagePosture', 'bIsUnblockable', 'bIsUnparryable',
    'HitReactionType', 'AttackDirection', 'PerilousType', 'Category',
    'Reach', 'CounterHitMult', 'StaminaCostOnBlock', 'MovesetGroup',
]
TRANSFORM_KEY_FIELDS = [
    'TimeRatio',
    'Location_Offset', 'Rotation_Offset',
    'Box_Scale3D',
    'AttackVFX_Offset', 'AttackVFX_Rotation',
    'BaseForce', 'OverrideDistance', 'Multiplier',
]


def jsonify(v):
    if v is None:
        return None
    if hasattr(v, 'x') and hasattr(v, 'y') and hasattr(v, 'z') and not hasattr(v, 'pitch'):
        return [float(v.x), float(v.y), float(v.z)]
    if hasattr(v, 'pitch') and hasattr(v, 'yaw') and hasattr(v, 'roll'):
        return [float(v.pitch), float(v.yaw), float(v.roll)]
    if hasattr(v, 'name') and not isinstance(v, str):
        return v.name
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float, str)):
        return v
    return str(v)


def safe_get(target, prop):
    try:
        return jsonify(target.get_editor_property(prop))
    except Exception:
        return None


def dump_montage(montage_path, base_attack_info_id):
    montage = unreal.load_asset(montage_path)
    if not montage:
        return None, f'load 실패: {montage_path}'
    events = unreal.AnimationLibrary.get_animation_notify_events(montage)
    traces = []
    for evt in events:
        state_obj = evt.get_editor_property('notify_state_class')
        if not state_obj:
            continue
        cls_name = state_obj.get_class().get_name()
        if 'CombatTrace' not in cls_name:
            continue
        tt = unreal.AnimationLibrary.get_anim_notify_event_trigger_time(evt)
        du = unreal.AnimationLibrary.get_anim_notify_event_duration(evt)
        traces.append((tt, state_obj, du))
    traces.sort(key=lambda t: t[0])

    result = {}
    for trace_idx, (tt, state_obj, du) in enumerate(traces):
        y2_key = base_attack_info_id if trace_idx == 0 else f'{base_attack_info_id}_T{trace_idx}'
        single = {f: safe_get(state_obj, f) for f in SINGLE_FIELDS}
        bp_aid = safe_get(state_obj, 'AttackInfoID')
        if bp_aid and bp_aid != y2_key:
            single['_bp_aid_mismatch'] = bp_aid
        keys = state_obj.get_editor_property('TransformKeys')
        key_list = []
        for k in (keys or []):
            kd = {f: safe_get(k, f) for f in TRANSFORM_KEY_FIELDS}
            key_list.append(kd)
        result[y2_key] = {
            'single_values':  single,
            'transform_keys': key_list,
            'trigger_time':   float(tt),
            'duration':       float(du),
            'montage':        montage_path,
        }
    return result, None


output = {}
stats = {}
for sheet, csv_path in NODE_TABLES.items():
    if not os.path.exists(csv_path):
        print(f'[ERROR] NodeTable 부재: {csv_path}')
        continue
    sheet_data = {}
    montage_count = 0
    fail_count = 0
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            aid = (row.get('AttackInfoID') or '').strip()
            combo_montage = (row.get('ComboMontage') or '').strip()
            if not aid or not combo_montage:
                continue
            montage_path = combo_montage.split('.')[0]
            dumped, err = dump_montage(montage_path, aid)
            montage_count += 1
            if err:
                print(f'  [{sheet}] fail {aid}: {err}')
                fail_count += 1
                continue
            sheet_data.update(dumped)
    output[sheet] = sheet_data
    stats[sheet] = {'montages': montage_count, 'failures': fail_count, 'y2_keys': len(sheet_data)}
    print(f'[{sheet}] montages={montage_count} y2_keys={len(sheet_data)} failures={fail_count}')

os.makedirs(os.path.dirname(OUTPUT_JSON), exist_ok=True)
with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
    json.dump({'data': output, 'stats': stats}, f, indent=2, ensure_ascii=False)
print('')
print(f'=== JSON 출력 완료: {OUTPUT_JSON} ===')
'''


# ============================================================
# EDITOR_DUMP_SCRIPT placeholder substitution (path 동적 주입)
# ============================================================

def render_editor_dump_script():
    """EDITOR_DUMP_SCRIPT 의 __NODE_HERO__ / __NODE_ENEMY__ / __OUTPUT_JSON__
    placeholder 를 ans_sync_common 의 동적 path 로 치환."""
    return (EDITOR_DUMP_SCRIPT
        .replace('__NODE_HERO__',   f'{common.RESULT_CSV_DIR}/NodeTable_Hero.csv')
        .replace('__NODE_ENEMY__',  f'{common.RESULT_CSV_DIR}/NodeTable_Enemy.csv')
        .replace('__OUTPUT_JSON__', BP_DUMP_JSON))


# ============================================================
# UE Python UPPER_SNAKE → C++ PascalCase 변환 (enum name 정규화)
# ============================================================

def py_enum_to_pascal(s):
    """UE Python 의 enum.name (UPPER_SNAKE_CASE) → C++ PascalCase.
    예: MEDIUM → Medium / GUARD_BYPASS → GuardBypass / LEFT_TOP → LeftTop / NONE → None"""
    if not isinstance(s, str):
        return s
    if '_' not in s and not s.isupper():
        return s  # 이미 PascalCase
    parts = s.split('_')
    return ''.join(p.capitalize() for p in parts)


# ============================================================
# 값 → xlsx 셀 변환
# ============================================================

ENUM_FIELDS = {'HitReactionType', 'AttackDirection', 'PerilousType', 'Category', 'MovesetGroup'}


def cell_value_for_single(field, raw):
    if raw is None:
        return None
    if field in ENUM_FIELDS:
        return py_enum_to_pascal(raw)
    if isinstance(raw, bool):
        return raw
    return raw


# ============================================================
# execute_script 동기 호출 (--trigger-dump 옵션)
# ============================================================

def execute_editor_python_sync(script_content, timeout_s=120):
    """ue-tool.sh execute_script 비동기 → 폴링 → task_result.
    Returns (output_string or None, error_string or None)."""
    resp, err = common.call_ue_tool('execute_script', {
        'script_type':    'python',
        'script_content': script_content,
    }, timeout_seconds=30)
    if err:
        return None, f'submit: {err}'
    task_id = resp.get('data', {}).get('task_id')
    if not task_id:
        return None, 'no task_id'

    deadline = time.time() + timeout_s
    while time.time() < deadline:
        sresp, serr = common.call_ue_tool('task_status', {'task_id': task_id}, timeout_seconds=15)
        if serr:
            time.sleep(2)
            continue
        status = sresp.get('data', {}).get('status', 'pending')
        if status in ('completed', 'failed', 'cancelled', 'timed_out'):
            break
        time.sleep(1.5)
    else:
        return None, f'polling timeout ({timeout_s}s)'

    rresp, rerr = common.call_ue_tool('task_result', {'task_id': task_id}, timeout_seconds=15)
    if rerr:
        return None, f'task_result: {rerr}'
    out = rresp.get('data', {}).get('output', '')
    return out, None


# ============================================================
# xlsx 백업
# ============================================================

def backup_xlsx(xlsx_path):
    """타임스탬프 백업 → _backup_xlsx/ 폴더 (.gitignore 정합)."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = time.strftime('%Y%m%d-%H%M%S')
    base_name = os.path.basename(xlsx_path)
    backup_path = os.path.join(BACKUP_DIR, f'{base_name}.bak_{ts}').replace('\\', '/')
    shutil.copy(xlsx_path, backup_path)
    return backup_path


# ============================================================
# 시트 재구성 (BP authority)
# ============================================================

VECTOR_PREFIXES = ['Location_Offset', 'Box_Scale3D', 'AttackVFX_Offset']
ROTATOR_PREFIXES = ['Rotation_Offset', 'AttackVFX_Rotation']
SCALAR_KEY_FIELDS = ['BaseForce', 'OverrideDistance', 'Multiplier']


def rebuild_sheet(ws, sheet_data, report):
    headers = [str(ws.cell(row=1, column=c).value or '').strip() for c in range(1, ws.max_column + 1)]
    # `#` prefix = NaviTableImport 의 is_export_sync 메타 마크. lookup 은 base 이름 / 원본 양쪽 모두 등록
    col_idx = {}
    for i, h in enumerate(headers):
        col_idx[h] = i + 1
        if h.startswith('#'):
            col_idx[h.lstrip('#')] = i + 1

    # 4행 이후 모두 삭제
    if ws.max_row >= 4:
        ws.delete_rows(4, ws.max_row - 3)

    name_counter = 1
    written_rows = 0

    for y2_key, entry in sheet_data.items():
        single = entry.get('single_values', {}) or {}
        keys = entry.get('transform_keys', []) or []
        if not keys:
            # TransformKeys 없는 경우 (드뭄) — 디폴트 1행만
            keys = [{'TimeRatio': 0.0}]

        for k_idx, k in enumerate(keys):
            row = ws.max_row + 1 if written_rows > 0 else 4
            # !Name (sequential int)
            if '!Name' in col_idx:
                ws.cell(row=row, column=col_idx['!Name'], value=name_counter)
                name_counter += 1
            # AttackInfoID
            if 'AttackInfoID' in col_idx:
                ws.cell(row=row, column=col_idx['AttackInfoID'], value=y2_key)
            # TimeRatio
            tr = k.get('TimeRatio')
            if tr is None:
                tr = 0.0 if k_idx == 0 else 1.0
            if 'TimeRatio' in col_idx:
                ws.cell(row=row, column=col_idx['TimeRatio'], value=tr)

            # 첫 키프레임 행에만 단일 값 12
            if k_idx == 0:
                for sf in common.SINGLE_VALUE_FIELDS:
                    if sf not in col_idx:
                        continue
                    v = cell_value_for_single(sf, single.get(sf))
                    if v is not None:
                        ws.cell(row=row, column=col_idx[sf], value=v)

            # 시계열 — 매 키 행마다 입력
            for f in SCALAR_KEY_FIELDS:
                v = k.get(f)
                if v is not None and f in col_idx:
                    ws.cell(row=row, column=col_idx[f], value=v)
            for prefix in VECTOR_PREFIXES:
                v = k.get(prefix)
                if isinstance(v, list) and len(v) == 3:
                    for i, ax in enumerate(['X', 'Y', 'Z']):
                        cn = f'{prefix}_{ax}'
                        if cn in col_idx:
                            ws.cell(row=row, column=col_idx[cn], value=v[i])
            for prefix in ROTATOR_PREFIXES:
                v = k.get(prefix)
                if isinstance(v, list) and len(v) == 3:
                    for i, ax in enumerate(['P', 'Y', 'R']):
                        cn = f'{prefix}_{ax}'
                        if cn in col_idx:
                            ws.cell(row=row, column=col_idx[cn], value=v[i])

            written_rows += 1

    report['written_rows'] += written_rows


# ============================================================
# main
# ============================================================

def parse_args():
    sheet = 'both'
    apply_writes = False
    force = False
    trigger_dump = False
    for arg in sys.argv[1:]:
        if arg.startswith('--sheet='):
            sheet = arg.split('=', 1)[1]
        elif arg == '--apply':
            apply_writes = True
        elif arg == '--force':
            force = True
        elif arg == '--trigger-dump':
            trigger_dump = True
    if sheet not in ('enemy', 'hero', 'both'):
        sheet = 'both'
    return sheet, apply_writes, force, trigger_dump


def run():
    sheet, apply_writes, force, trigger_dump = parse_args()
    mode = '--apply (xlsx 갱신 + marker)' if apply_writes else 'dry-run'
    print(f'=== Phase 6.1 export (BP → xlsx) — sheet={sheet} / {mode}{" --force" if force else ""}{" --trigger-dump" if trigger_dump else ""} ===')

    # Step 1: BP dump trigger (옵션)
    if trigger_dump:
        print('\n--- editor BP dump 트리거 ---')
        out, err = execute_editor_python_sync(render_editor_dump_script(), timeout_s=180)
        if err:
            print(f'[ERROR] editor dump 실패: {err}')
            print('  기존 JSON 파일 사용 시도...')
        else:
            print(f'editor output:\n{out}')

    # Step 2: JSON 로드
    if not os.path.exists(BP_DUMP_JSON):
        print(f'[ERROR] dump JSON 부재: {BP_DUMP_JSON}')
        print('  먼저 editor 에서 dump 스크립트 실행 또는 --trigger-dump 추가')
        return
    with open(BP_DUMP_JSON, 'r', encoding='utf-8') as f:
        dump = json.load(f)
    bp_data = dump.get('data', {})
    bp_stats = dump.get('stats', {})
    print(f'\n--- BP dump 로드 ---')
    for s, st in bp_stats.items():
        print(f'  [{s}] {st}')

    # Step 3: G2 가드
    sheets = ['hero', 'enemy'] if sheet == 'both' else [sheet]
    for s in sheets:
        sd = bp_data.get(s, {})
        if not sd and not force:
            print(f'[G2 거부] [{s}] BP dump 데이터 0개 — --force 로 강제 가능')
            return

    if not apply_writes:
        print('\n=== dry-run — xlsx 변경 없음 ===')
        return

    # Step 4: 백업
    backup_path = backup_xlsx(CURRENT_XLSX)
    print(f'\n--- xlsx 백업: {backup_path} ---')

    # Step 5: xlsx 재구성
    wb = openpyxl.load_workbook(CURRENT_XLSX)
    report = {'written_rows': 0, 'failures': []}
    for s in sheets:
        sheet_name = s.capitalize()
        if sheet_name not in wb.sheetnames:
            report['failures'].append((sheet_name, '시트 부재'))
            continue
        ws = wb[sheet_name]
        sheet_data = bp_data.get(s, {})
        print(f'\n--- [{sheet_name}] 재구성 ({len(sheet_data)} Y2 keys) ---')
        before_rows = ws.max_row
        rebuild_sheet(ws, sheet_data, report)
        after_rows = ws.max_row
        print(f'  {sheet_name}: rows {before_rows} → {after_rows}')

    wb.save(CURRENT_XLSX)
    print(f'\n--- xlsx 저장 완료: {CURRENT_XLSX} ---')

    # Step 6: marker
    common.write_first_export_marker()
    print(f'--- marker 갱신: {common.FIRST_EXPORT_MARKER} ---')

    # 요약
    print('\n' + '=' * 70)
    print(f'  쓴 행 수: {report["written_rows"]}')
    print(f'  실패:    {len(report["failures"])}건')
    for name, detail in report['failures']:
        print(f'    - {name}: {detail}')
    print('=' * 70)
    print('\n=== TODO: import_tables.bat 실행하여 CSV 재생성 후 verify_attack_info_sync.py 진행 ===')


if __name__ == '__main__':
    run()
