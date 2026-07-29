# -*- coding: utf-8 -*-
"""
Boss01 ANS_CombatTrace AttackInfoID rename 배치.

기본 모드는 dry-run이며, --apply를 명시한 경우에만 UELLMToolkit montage_modify
set_notify_properties를 호출한다.

실행:
  python .claude/scripts/batch_rename_ans_attackinfoid.py --sheet=enemy
  python .claude/scripts/batch_rename_ans_attackinfoid.py --sheet=both
  python .claude/scripts/batch_rename_ans_attackinfoid.py --sheet=enemy --apply
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ans_sync_common as common


RENAMES = {
    'ATK_Katana_Boss_LeapAttack': 'ATK_Boss01_LeapAttack',
    'ATK_Katana_Boss_RushAttack': 'ATK_Boss01_RushAttack',
    'ATK_Katana_Boss_FlashStep': 'ATK_Boss01_FlashStep',
    'ATK_Katana_Boss_ChainCombo': 'ATK_Boss01_ChainCombo',
    'ATK_Katana_Boss_ChainCombo2': 'ATK_Boss01_ChainCombo2',
}

INVERSE_RENAMES = {new_id: old_id for old_id, new_id in RENAMES.items()}

EXPECTED_MONTAGE_BASENAME = {
    'ATK_Boss01_LeapAttack': 'AM_Boss01_LeapAttack',
    'ATK_Boss01_RushAttack': 'AM_Boss01_RushAttack',
    'ATK_Boss01_FlashStep': 'AM_Boss01_FlashStep',
    'ATK_Boss01_ChainCombo': 'AM_Boss01_ChainCombo',
    'ATK_Boss01_ChainCombo2': 'AM_Boss01_ChainCombo2',
}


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


def get_montage_basename(montage_path):
    return montage_path.rsplit('/', 1)[-1].split('.', 1)[0]


def matches_expected_montage(montage_path, new_attack_info_id):
    expected = EXPECTED_MONTAGE_BASENAME.get(new_attack_info_id)
    if not expected:
        return False

    basename = get_montage_basename(montage_path)
    if new_attack_info_id == 'ATK_Boss01_FlashStep':
        return basename == expected or basename.startswith(expected + '_')
    return basename == expected


def resolve_rename(attack_info_id, montage_path):
    if attack_info_id in RENAMES:
        old_attack_info_id = attack_info_id
        new_attack_info_id = RENAMES[attack_info_id]
    elif attack_info_id in INVERSE_RENAMES:
        old_attack_info_id = INVERSE_RENAMES[attack_info_id]
        new_attack_info_id = attack_info_id
    else:
        return None

    if not matches_expected_montage(montage_path, new_attack_info_id):
        return None
    return old_attack_info_id, new_attack_info_id


def discover_targets(sheet, report):
    montage_to_id, duplicates, err = common.parse_nodetable_csv(sheet)
    if err:
        report['failures'].append((sheet, err))
        return []

    for montage_path, duplicate_ids in sorted(duplicates.items()):
        report['warnings'].append((sheet, f'중복 NodeTable 매핑: {montage_path} -> {duplicate_ids}'))

    targets = []
    for montage_path, attack_info_id in sorted(montage_to_id.items()):
        resolved = resolve_rename(attack_info_id, montage_path)
        if not resolved:
            continue
        old_attack_info_id, new_attack_info_id = resolved
        targets.append({
            'sheet': sheet,
            'montage_path': montage_path,
            'old_attack_info_id': old_attack_info_id,
            'new_attack_info_id': new_attack_info_id,
        })
    return targets


def extract_attack_info_id(notify):
    for key in ('AttackInfoID', 'attack_info_id', 'attackInfoID'):
        if key in notify:
            return True, str(notify.get(key) or '').strip()

    for container_key in ('properties', 'notify_properties', 'state_properties', 'fields'):
        container = notify.get(container_key)
        if isinstance(container, dict):
            for key in ('AttackInfoID', 'attack_info_id', 'attackInfoID'):
                if key in container:
                    return True, str(container.get(key) or '').strip()
        elif isinstance(container, list):
            for item in container:
                if not isinstance(item, dict):
                    continue
                name = item.get('name') or item.get('Name')
                if name != 'AttackInfoID':
                    continue
                value = item.get('value', item.get('Value', ''))
                return True, str(value or '').strip()

    return False, ''


def get_combat_trace_notifies(montage_path):
    notifies, err = common.get_montage_notifies(montage_path)
    if err:
        return [], err

    traces = []
    for notify in notifies or []:
        if notify.get('notify_state_class') != 'ANS_CombatTrace':
            continue

        found_attack_info_id, attack_info_id = extract_attack_info_id(notify)
        traces.append({
            'index': int(notify.get('index', -1)),
            'trigger_time': float(notify.get('trigger_time', 0.0)),
            'track_index': int(notify.get('track_index', 0)),
            'found_attack_info_id': found_attack_info_id,
            'attack_info_id': attack_info_id,
        })

    traces.sort(key=lambda trace: (trace['trigger_time'], trace['track_index']))
    return traces, None


def process_target(target, apply_writes, report):
    montage_path = target['montage_path']
    montage_name = get_montage_basename(montage_path)
    old_attack_info_id = target['old_attack_info_id']
    new_attack_info_id = target['new_attack_info_id']

    traces, err = get_combat_trace_notifies(montage_path)
    if err:
        report['failures'].append((montage_name, f'get_info: {err}'))
        return

    if not traces:
        report['warnings'].append((montage_name, 'ANS_CombatTrace 없음'))
        return

    for trace in traces:
        report['traces'] += 1
        current_attack_info_id = trace['attack_info_id']

        if not trace['found_attack_info_id']:
            report['failures'].append((montage_name, f'notify#{trace["index"]}: AttackInfoID 필드 읽기 실패'))
            continue

        if current_attack_info_id == new_attack_info_id:
            report['already_new'] += 1
            print(f'  [SKIP] {montage_name} notify#{trace["index"]}: 이미 {new_attack_info_id}')
            continue

        if current_attack_info_id != old_attack_info_id:
            report['skipped'] += 1
            print(f'  [SKIP] {montage_name} notify#{trace["index"]}: {current_attack_info_id or "(빈 값)"}')
            continue

        print(f'  [RENAME] {montage_name} notify#{trace["index"]}: {old_attack_info_id} -> {new_attack_info_id}')
        report['planned'] += 1

        if apply_writes:
            ok, err = common.set_notify_properties(
                montage_path,
                trace['index'],
                {'AttackInfoID': new_attack_info_id},
            )
            if not ok:
                report['failures'].append((montage_name, f'set#{trace["index"]}: {err}'))
                continue
            report['applied'] += 1


def run():
    sheet, apply_writes = parse_args()
    mode = '--apply (실제 쓰기)' if apply_writes else 'dry-run'
    print(f'=== Boss01 ANS AttackInfoID rename — sheet={sheet} / {mode} ===')

    report = {
        'targets': 0,
        'traces': 0,
        'planned': 0,
        'applied': 0,
        'already_new': 0,
        'skipped': 0,
        'warnings': [],
        'failures': [],
    }

    sheets = ['enemy', 'hero'] if sheet == 'both' else [sheet]
    targets_by_montage = {}
    for current_sheet in sheets:
        for target in discover_targets(current_sheet, report):
            targets_by_montage[target['montage_path']] = target

    targets = list(targets_by_montage.values())
    report['targets'] = len(targets)

    for target in targets:
        process_target(target, apply_writes, report)

    if apply_writes and report['applied'] > 0:
        print(f'\n=== save_all ({report["applied"]}건 변경) ===')
        ok, err = common.save_all_assets()
        print('  저장 성공' if ok else f'  [ERROR] save_all: {err}')

    print('\n' + '=' * 70)
    print(f'  대상 몽타주 수    : {report["targets"]}')
    print(f'  ANS_CombatTrace 수: {report["traces"]}')
    print(f'  rename 예정 수    : {report["planned"]}')
    print(f'  실제 쓰기 수      : {report["applied"]}')
    print(f'  이미 신규 ID      : {report["already_new"]}')
    print(f'  스킵              : {report["skipped"]}')
    print(f'  경고              : {len(report["warnings"])}건')
    for name, detail in report['warnings'][:30]:
        print(f'    [WARN] {name}: {detail}')
    print(f'  실패              : {len(report["failures"])}건')
    for name, detail in report['failures'][:30]:
        print(f'    [ERROR] {name}: {detail}')
    print('=' * 70)


if __name__ == '__main__':
    run()
