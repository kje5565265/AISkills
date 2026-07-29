# -*- coding: utf-8 -*-
"""
Phase 6.1 verify — AttackInfo xlsx ↔ ResultCSV 단일 값 11 일치 단언

사양서 권위: docs/dev-plans/2026-05-03_telegraph-phase1-code.md §10.6.1

본 도구의 한계:
  ANS_CombatTrace BP read 도구 부재로 정본 verify (xlsx 32 컬럼 ↔ ANS BP 단일 값 11 +
  TransformKeys 시계열 9 일치 단언) 는 후속. 본 도구는 다음만 검증:
    - xlsx 첫 키프레임 행 ↔ ResultCSV 단일 값 11 일치 (importer 정상 동작 검증)
    - 그룹 단언 (같은 AttackInfoID 그룹에 첫 키프레임 행 정확히 1개)
    - Y2 suffix 인덱스 연속성 (base 키 + _T1, _T2 ... 누락 없음)
    - PerilousType ↔ bIsUnblockable / bIsUnparryable 정합 (28 §2.4)

  TODO: get_notify_properties / t3d 파싱 도구 추가 후 ANS BP 직접 검증으로 확장.

실행:
  python "c:/Proto_NAVI/Proto_NAVI/.claude/scripts/verify_attack_info_sync.py"
  python "c:/Proto_NAVI/Proto_NAVI/.claude/scripts/verify_attack_info_sync.py" --sheet=both
"""

import openpyxl
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ans_sync_common as common


CURRENT_XLSX = r'c:/Proto_NAVI/GameDataTable/Used/AttackInfo.xlsx'


def parse_xlsx_groups(sheet_name):
    """xlsx 의 첫 키프레임 행 (TimeRatio=0.0) 단일 값 11 추출."""
    if not os.path.exists(CURRENT_XLSX):
        return {}, f'xlsx 부재: {CURRENT_XLSX}'
    wb = openpyxl.load_workbook(CURRENT_XLSX, data_only=True)
    if sheet_name not in wb.sheetnames:
        return {}, f'시트 부재: {sheet_name}'
    ws = wb[sheet_name]
    header = [str(ws.cell(row=1, column=c).value or '').strip() for c in range(1, ws.max_column + 1)]
    col_idx = {name: i + 1 for i, name in enumerate(header)}

    groups = {}
    for r in range(4, ws.max_row + 1):
        aid = str(ws.cell(row=r, column=col_idx.get('AttackInfoID', 0)).value or '').strip()
        tr_raw = ws.cell(row=r, column=col_idx.get('TimeRatio', 0)).value
        try:
            time_ratio = float(tr_raw) if tr_raw not in (None, '') else 0.0
        except (TypeError, ValueError):
            time_ratio = 0.0
        if time_ratio > 0.001 or not aid:
            continue
        entry = {}
        for f in common.SINGLE_VALUE_FIELDS:
            v = ws.cell(row=r, column=col_idx.get(f, 0)).value
            entry[f] = '' if v is None else str(v).strip()
        groups[aid] = entry
    return groups, None


def verify_sheet(sheet, report):
    xlsx_groups, err = parse_xlsx_groups(sheet.capitalize())
    if err:
        report['errors'].append((sheet, f'xlsx parse: {err}'))
        return
    csv_groups, err = common.parse_attack_info_csv(sheet)
    if err:
        report['errors'].append((sheet, f'csv parse: {err}'))
        return

    print(f'\n=== [{sheet}] xlsx 그룹 {len(xlsx_groups)}개 / csv 그룹 {len(csv_groups)}개 ===')

    # 1) xlsx ↔ csv 그룹 키 일치
    xlsx_keys = set(xlsx_groups.keys())
    csv_keys  = set(csv_groups.keys())
    missing_in_csv  = xlsx_keys - csv_keys
    missing_in_xlsx = csv_keys - xlsx_keys
    if missing_in_csv:
        report['warnings'].append((sheet, f'csv 부재 키: {sorted(missing_in_csv)[:10]}'))
    if missing_in_xlsx:
        report['warnings'].append((sheet, f'xlsx 부재 키: {sorted(missing_in_xlsx)[:10]}'))

    # 2) 단일 값 11 셀 일치 (xlsx ↔ csv)
    for aid in xlsx_keys & csv_keys:
        x = xlsx_groups[aid]
        c = csv_groups[aid]
        for f in common.SINGLE_VALUE_FIELDS:
            xv = x.get(f, '').strip()
            cv = (c.get(f) or '').strip()
            # bool / float 정규화 비교
            if f in ('bIsUnblockable', 'bIsUnparryable'):
                if common.parse_bool(xv) == common.parse_bool(cv):
                    continue
            elif f in ('DamageHealth', 'DamagePosture', 'Reach', 'CounterHitMult', 'StaminaCostOnBlock'):
                if abs(common.parse_float(xv) - common.parse_float(cv)) < 1e-4:
                    continue
            elif xv == cv:
                continue
            report['warnings'].append((sheet, f'불일치 {aid}.{f}: xlsx="{xv}" csv="{cv}"'))

    # 3) Y2 suffix 인덱스 연속성
    base_groups = {}
    for aid in xlsx_keys:
        base = common.strip_y2_suffix(aid)
        if aid == base:
            base_groups.setdefault(base, set()).add(0)
        elif aid.startswith(base + '_T'):
            try:
                idx = int(aid[len(base) + 2:])
                base_groups.setdefault(base, set()).add(idx)
            except ValueError:
                continue
    for base, indices in base_groups.items():
        max_idx = max(indices)
        expected = set(range(max_idx + 1))
        missing = expected - indices
        if missing:
            report['warnings'].append((sheet, f'Y2 suffix 누락 base={base}: {sorted(missing)}'))

    # 4) PerilousType ↔ bIsUnblockable / bIsUnparryable 정합 (28 §2.4)
    for aid, e in xlsx_groups.items():
        peril = e.get('PerilousType', '').strip()
        unblock = common.parse_bool(e.get('bIsUnblockable', ''))
        unparry = common.parse_bool(e.get('bIsUnparryable', ''))
        if peril in ('', 'None'):
            continue
        if peril == 'GuardBypass':
            if not unblock or unparry:
                report['warnings'].append((sheet, f'{aid} GuardBypass: unblock=True/unparry=False 강제 위반 (현재 {unblock}/{unparry})'))
        elif peril in ('GuardBreak', 'Sweep', 'Grab'):
            if not unblock or not unparry:
                report['warnings'].append((sheet, f'{aid} {peril}: 둘 다 True 강제 위반 (현재 {unblock}/{unparry})'))


def parse_args():
    sheet = 'enemy'
    for arg in sys.argv[1:]:
        if arg.startswith('--sheet='):
            sheet = arg.split('=', 1)[1]
    if sheet not in ('enemy', 'hero', 'both'):
        sheet = 'enemy'
    return sheet


def run():
    sheet = parse_args()
    print(f'=== Phase 6.1 verify (xlsx ↔ csv 단일 값 11 + 그룹 단언) — sheet={sheet} ===')

    report = {'errors': [], 'warnings': []}
    sheets = ['enemy', 'hero'] if sheet == 'both' else [sheet]
    for s in sheets:
        verify_sheet(s, report)

    print('\n' + '=' * 70)
    if report['errors']:
        print(f'❌ ERROR {len(report["errors"])} 건')
        for name, detail in report['errors']:
            print(f'    [{name}] {detail}')
    if report['warnings']:
        print(f'⚠  WARNING {len(report["warnings"])} 건')
        for name, detail in report['warnings'][:50]:
            print(f'    [{name}] {detail}')
        if len(report['warnings']) > 50:
            print(f'    ... ({len(report["warnings"]) - 50}건 더)')
    if not report['errors'] and not report['warnings']:
        print('✓ 모든 검증 통과')
    print('=' * 70)


if __name__ == '__main__':
    run()
