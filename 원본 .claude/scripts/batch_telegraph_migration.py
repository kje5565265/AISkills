# -*- coding: utf-8 -*-
"""
Telegraph 마이그레이션 batch 스크립트 (Phase 2.5 — cli 모드)

사양서 권위: docs/combat-specs/31-telegraph-system.md §10.2.2 / §3.3.1 (v1.12)
관련 사양서: docs/combat-specs/18b-attackinfo-composite-key-revision.md §10.5

UE 5.7 Python in-editor 모드는 AnimMontage.Notifies 가 protected 라 직접 read 불가.
대신 UELLMToolkit 의 montage_modify 도구 (HTTP REST API + ue-tool.sh) 를 활용.

실행 (외부 Python 인터프리터):
  python "c:/Proto_NAVI/Proto_NAVI/.claude/scripts/batch_telegraph_migration.py"
  python "c:/Proto_NAVI/Proto_NAVI/.claude/scripts/batch_telegraph_migration.py" --sheet=enemy
  python "c:/Proto_NAVI/Proto_NAVI/.claude/scripts/batch_telegraph_migration.py" --sheet=hero --apply

매개변수:
  --sheet=enemy|hero|both   대상 시트 (기본 enemy)
  --apply                   실제 set_notify_properties 호출 활성화 (기본 dry-run)

전제: UE 에디터가 켜져 있고 UELLMToolkit MCP 서버가 :3000 에서 응답.
"""

import csv
import json
import os
import subprocess
import sys
from collections import defaultdict

# ============================================================
# 설정
# ============================================================

UE_TOOL_SH = r'c:/Proto_NAVI/Proto_NAVI/Scripts/ue-tool.sh'
NODETABLE_CSV_DIR = r'c:/Proto_NAVI/GameDataTable/ResultCSV'

# ANS_CombatTrace.AttackInfoID 필드 이름 (montage_modify set_notify_properties 는 UPROPERTY PascalCase 그대로)
ATTACK_INFO_ID_FIELD = 'AttackInfoID'

# 실패 분류
FAIL_DUPLICATE     = 'duplicate'      # NodeTable 같은 ComboMontage 다중 매핑
FAIL_UNMATCHED     = 'unmatched'      # 몽타주가 NodeTable 에 없음
FAIL_MULTIPLE      = 'multiple'       # 한 몽타주에 ANS_CombatTrace 여러 개 (정상 — 다단히트 보고)
FAIL_KEY_MISMATCH  = 'key_mismatch'   # 기존 AttackInfoID 가 NodeTable 값과 불일치
FAIL_TOOL_ERROR    = 'tool_error'     # ue-tool.sh 호출 실패


# ============================================================
# Y2 키 도출 (사양서 §3.3.1 / 18b §10.5.1)
# ============================================================

def make_y2_key(base_attack_info_id, trace_index):
    if trace_index == 0:
        return base_attack_info_id
    return f'{base_attack_info_id}_T{trace_index}'


# ============================================================
# NodeTable CSV 파싱
# ============================================================

def parse_nodetable_csv(sheet):
    """ComboMontage 풀경로 → BaseAttackInfoID 매핑. 중복은 별도 보고."""
    csv_path = os.path.join(NODETABLE_CSV_DIR, f'NodeTable_{sheet.capitalize()}.csv')
    if not os.path.exists(csv_path):
        return None, f'CSV 부재: {csv_path}'

    montage_to_id = {}
    duplicates = defaultdict(list)

    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            attack_info_id = (row.get('AttackInfoID') or '').strip()
            combo_montage  = (row.get('ComboMontage')  or '').strip()
            if not attack_info_id or not combo_montage:
                continue
            # NodeTable 의 ComboMontage 는 /Game/.../AM_Foo.AM_Foo 형태
            normalized = combo_montage.split('.')[0]
            if normalized in montage_to_id:
                duplicates[normalized].append(attack_info_id)
            else:
                montage_to_id[normalized] = attack_info_id

    return (montage_to_id, duplicates), None


# ============================================================
# UELLMToolkit ue-tool.sh subprocess 헬퍼
# ============================================================

def call_ue_tool(tool, payload):
    """ue-tool.sh call --raw <tool> <json> 호출. (json_obj, error) 반환."""
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    cmd = ['bash', UE_TOOL_SH, 'call', '--raw', tool, json.dumps(payload)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                encoding='utf-8', env=env, timeout=60)
    except subprocess.TimeoutExpired:
        return None, 'timeout (60s)'
    if result.returncode != 0:
        return None, f'rc={result.returncode}: {result.stderr.strip()[:200]}'
    try:
        return json.loads(result.stdout), None
    except json.JSONDecodeError as e:
        return None, f'JSON parse: {e}'


def get_montage_notifies(montage_path):
    """montage_modify get_info → notifies 배열 반환. (notifies, error)."""
    resp, err = call_ue_tool('montage_modify',
                             {'operation': 'get_info', 'montage_path': montage_path})
    if err:
        return None, err
    if not resp.get('success', False):
        return None, resp.get('message', 'unknown')
    notifies = resp.get('data', {}).get('notifies', [])
    return notifies, None


def set_notify_property(montage_path, notify_index, attack_info_id):
    """montage_modify set_notify_properties 로 attack_info_id 세팅."""
    resp, err = call_ue_tool('montage_modify', {
        'operation':    'set_notify_properties',
        'montage_path': montage_path,
        'notify_index': notify_index,
        'properties':   {ATTACK_INFO_ID_FIELD: attack_info_id},
    })
    if err:
        return False, err
    if not resp.get('success', False):
        return False, resp.get('message', 'unknown')
    return True, None


def save_all_assets():
    """asset save_all — 변경된 모든 에셋 저장."""
    resp, err = call_ue_tool('asset', {'operation': 'save_all'})
    return (err is None and resp.get('success', False)), err


# ============================================================
# 리포트
# ============================================================

class MigrationReport:
    def __init__(self):
        self.total_montages = 0
        self.total_traces   = 0
        self.applied_count  = 0
        self.failures = {
            FAIL_DUPLICATE:    [],
            FAIL_UNMATCHED:    [],
            FAIL_MULTIPLE:     [],
            FAIL_KEY_MISMATCH: [],
            FAIL_TOOL_ERROR:   [],
        }

    def add_failure(self, kind, montage_name, detail):
        self.failures[kind].append((montage_name, detail))

    def print_report(self):
        print('')
        print('=' * 70)
        print('Telegraph Batch Migration Report (cli mode)')
        print('=' * 70)
        print(f'  몽타주 순회 수    : {self.total_montages}')
        print(f'  ANS_CombatTrace 수: {self.total_traces}')
        print(f'  실제 쓰기 수      : {self.applied_count}')
        print('')
        for kind, items in self.failures.items():
            print(f'  [{kind}] {len(items)}건')
            for montage_name, detail in items[:30]:
                print(f'    - {montage_name}: {detail}')
            if len(items) > 30:
                print(f'    ... ({len(items) - 30}건 더)')
        print('=' * 70)


# ============================================================
# 메인 처리
# ============================================================

def process_sheet(sheet, apply_writes, report):
    parsed, err = parse_nodetable_csv(sheet)
    if err:
        print(f'[ERROR] {err}')
        return
    montage_to_id, duplicates = parsed

    for montage_path, dup_ids in duplicates.items():
        report.add_failure(FAIL_DUPLICATE, montage_path,
                           f'NodeTable 중복 매핑 — {dup_ids}')

    print(f'\n=== [{sheet}] 몽타주 {len(montage_to_id)}개 처리 시작 ===')

    for montage_path, base_attack_info_id in sorted(montage_to_id.items()):
        montage_name = montage_path.rsplit('/', 1)[-1]
        report.total_montages += 1

        # 1) get_info → notifies 추출
        notifies, err = get_montage_notifies(montage_path)
        if err:
            report.add_failure(FAIL_TOOL_ERROR, montage_name, f'get_info: {err}')
            continue

        # 2) ANS_CombatTrace 필터 + 정렬 (start_time, track_index)
        traces = []
        for n in notifies or []:
            if n.get('notify_state_class') == 'ANS_CombatTrace':
                traces.append({
                    'index':       int(n.get('index', -1)),
                    'start_time':  float(n.get('trigger_time', 0.0)),
                    'track_index': int(n.get('track_index', 0)),
                })

        if not traces:
            continue

        traces.sort(key=lambda t: (t['start_time'], t['track_index']))
        report.total_traces += len(traces)

        if len(traces) > 1:
            summary = ', '.join(
                f'idx={t["index"]}@track={t["track_index"]}@{t["start_time"]:.3f}s'
                for t in traces
            )
            report.add_failure(FAIL_MULTIPLE, montage_name,
                               f'다단히트 {len(traces)}타: {summary}')

        # 3) Y2 키 도출 + (--apply) 실제 쓰기
        for trace_index, trace in enumerate(traces):
            y2_key = make_y2_key(base_attack_info_id, trace_index)
            print(f'  [{montage_name}] notify#{trace["index"]} (track={trace["track_index"]}, t={trace["start_time"]:.3f}s) → {y2_key}')

            if apply_writes:
                ok, err = set_notify_property(montage_path, trace['index'], y2_key)
                if not ok:
                    report.add_failure(FAIL_TOOL_ERROR, montage_name,
                                       f'set_notify_properties[{trace["index"]}]: {err}')
                    continue
                report.applied_count += 1


# ============================================================
# 진입점
# ============================================================

def parse_args():
    sheet = 'enemy'
    apply_writes = False
    for arg in sys.argv[1:]:
        if arg.startswith('--sheet='):
            sheet = arg.split('=', 1)[1]
        elif arg == '--apply':
            apply_writes = True
    if sheet not in ('enemy', 'hero', 'both'):
        sheet = 'enemy'
    return sheet, apply_writes


def run():
    sheet, apply_writes = parse_args()
    mode = '--apply (실제 쓰기)' if apply_writes else 'dry-run (리포트만)'
    print(f'=== Telegraph Batch Migration (cli) — sheet={sheet} / {mode} ===')

    report = MigrationReport()
    sheets = ['enemy', 'hero'] if sheet == 'both' else [sheet]
    for s in sheets:
        process_sheet(s, apply_writes, report)

    if apply_writes and report.applied_count > 0:
        print(f'\n=== save_all 호출 ({report.applied_count}건 변경) ===')
        ok, err = save_all_assets()
        if ok:
            print('  저장 성공')
        else:
            print(f'  [ERROR] save_all 실패: {err}')

    report.print_report()


if __name__ == '__main__':
    run()
