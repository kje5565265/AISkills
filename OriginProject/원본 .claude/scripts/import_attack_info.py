# -*- coding: utf-8 -*-
"""
Phase 6.1 import — xlsx 단일 값 12 → ANS_CombatTrace BP 덮어쓰기

사양서 권위: docs/dev-plans/2026-05-03_telegraph-phase1-code.md §10.6.1

운영 절차 (dev-plan §10.6.4):
  Phase 2.5 seed → Phase 6.1 export → marker 생성 → xlsx 검토 → import → verify

가드:
  G1 — FIRST_EXPORT_DONE.marker 부재 시 거부 (--force 강제)
  G2 — xlsx 그룹 단일 값 12 모두 기본값 시 거부 (--force 강제, Phase 2.5 seed 누락 catch)

실행:
  python .claude/scripts/import_attack_info.py
  python .claude/scripts/import_attack_info.py --sheet=enemy --apply
  python .claude/scripts/import_attack_info.py --sheet=enemy --apply --force

매개변수:
  --sheet=enemy|hero|both   대상 시트 (기본 enemy)
  --apply                   실제 set_notify_properties 호출 (기본 dry-run)
  --force                   G1 + G2 가드 우회

전제: Phase 2.5 seed 완료 + Phase 6.1 export 1회 완료 (또는 --force).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ans_sync_common as common


# 단일 값 12 모두 디폴트인지 검사 (G2 가드)
DEFAULT_VALUES = {
    'DamageHealth':       (0.0,),
    'DamagePosture':      (0.0,),
    'bIsUnblockable':     (False, 'False', '', '0'),
    'bIsUnparryable':     (False, 'False', '', '0'),
    'HitReactionType':    ('None', '', None),
    'AttackDirection':    ('None', '', None),
    'PerilousType':       ('None', '', None),
    'Category':           ('None', '', None),
    'Reach':              (0.0,),
    'CounterHitMult':     (0.0, 1.0),  # 1.0 도 기본값으로 간주
    'StaminaCostOnBlock': (0.0,),
    'MovesetGroup':       ('None', '', None),
}


def is_group_all_default(group_dict):
    """xlsx 그룹의 단일 값 12 가 모두 기본값인지 (G2 가드)."""
    for field in common.SINGLE_VALUE_FIELDS:
        raw = group_dict.get(field, '')
        defaults = DEFAULT_VALUES.get(field, ())
        if field in ('bIsUnblockable', 'bIsUnparryable'):
            if not common.parse_bool(raw):
                continue
            return False
        if field in ('DamageHealth', 'DamagePosture', 'Reach', 'CounterHitMult', 'StaminaCostOnBlock'):
            v = common.parse_float(raw, 0.0)
            if v in defaults:
                continue
            return False
        # enum / string
        if str(raw).strip() in defaults:
            continue
        return False
    return True


def process_sheet(sheet, apply_writes, force, report):
    nodetable_map, _, err = common.parse_nodetable_csv(sheet)
    if err:
        print(f'[ERROR] NodeTable: {err}')
        return
    xlsx_groups, err = common.parse_attack_info_csv(sheet)
    if err:
        print(f'[ERROR] AttackInfo CSV: {err}')
        return

    # G2: xlsx 모든 그룹이 기본값이면 거부
    all_default = all(is_group_all_default(g) for g in xlsx_groups.values()) if xlsx_groups else True
    if all_default and not force:
        print(f'[G2 거부] [{sheet}] xlsx 단일 값 12 모두 기본값 — Phase 2.5 seed 누락 의심. --force 로 강제 가능')
        report['failures'].append((sheet, 'G2 거부 — 모두 기본값'))
        return

    print(f'\n=== [{sheet}] xlsx 그룹 {len(xlsx_groups)}개 / NodeTable 매핑 {len(nodetable_map)}개 ===')

    # NodeTable 의 ComboMontage 풀경로 → BaseAttackInfoID 역매핑 + 보스/Enemy 몽타주 순회
    for montage_path, base_attack_info_id in sorted(nodetable_map.items()):
        montage_name = montage_path.rsplit('/', 1)[-1]
        report['montages'] += 1

        traces, err = common.extract_combat_trace_notifies(montage_path)
        if err:
            report['failures'].append((montage_name, f'get_info: {err}'))
            continue
        if not traces:
            continue
        report['traces'] += len(traces)

        for trace_index, trace in enumerate(traces):
            y2_key = common.make_y2_key(base_attack_info_id, trace_index)
            xlsx_entry = xlsx_groups.get(y2_key)
            if not xlsx_entry:
                # xlsx 에 해당 Y2 키 그룹 없음 — base 키 (TraceIndex=0) 로 fallback (다단히트 후속이 xlsx 에 추가 안 된 경우)
                xlsx_entry = xlsx_groups.get(base_attack_info_id)
                if not xlsx_entry:
                    report['failures'].append((montage_name, f'xlsx 그룹 없음: {y2_key}'))
                    continue

            # 단일 값 12 변환
            properties = {}
            for f in common.SINGLE_VALUE_FIELDS:
                raw = xlsx_entry.get(f, '')
                if raw is None or str(raw).strip() == '':
                    continue  # 빈 셀은 변경 안 함 (ANS BP 기존 값 보존)
                properties[f] = common.normalize_property_value(f, raw)

            if not properties:
                continue

            print(f'  [{montage_name}] notify#{trace["index"]} ← {y2_key}: {properties}')

            if apply_writes:
                ok, err = common.set_notify_properties(montage_path, trace['index'], properties)
                if not ok:
                    report['failures'].append((montage_name, f'set#{trace["index"]}: {err}'))
                    continue
                report['applied'] += 1


def parse_args():
    sheet = 'enemy'
    apply_writes = False
    force = False
    for arg in sys.argv[1:]:
        if arg.startswith('--sheet='):
            sheet = arg.split('=', 1)[1]
        elif arg == '--apply':
            apply_writes = True
        elif arg == '--force':
            force = True
    if sheet not in ('enemy', 'hero', 'both'):
        sheet = 'enemy'
    return sheet, apply_writes, force


def run():
    sheet, apply_writes, force = parse_args()
    mode = '--apply (실제 쓰기)' if apply_writes else 'dry-run'
    print(f'=== Phase 6.1 import (xlsx → ANS BP) — sheet={sheet} / {mode}{" --force" if force else ""} ===')

    # G1: FIRST_EXPORT_DONE.marker 가드
    if not common.first_export_marker_exists() and not force:
        print(f'[G1 거부] {common.FIRST_EXPORT_MARKER} 부재 — Phase 6.1 export 미실행. --force 로 강제 가능')
        return

    report = {'montages': 0, 'traces': 0, 'applied': 0, 'failures': []}
    sheets = ['enemy', 'hero'] if sheet == 'both' else [sheet]
    for s in sheets:
        process_sheet(s, apply_writes, force, report)

    if apply_writes and report['applied'] > 0:
        print(f'\n=== save_all ({report["applied"]}건 변경) ===')
        ok, err = common.save_all_assets()
        print('  저장 성공' if ok else f'  [ERROR] save_all: {err}')

    print('\n' + '=' * 70)
    print(f'  몽타주 순회 수    : {report["montages"]}')
    print(f'  ANS_CombatTrace 수: {report["traces"]}')
    print(f'  실제 쓰기 수      : {report["applied"]}')
    print(f'  실패              : {len(report["failures"])}건')
    for name, detail in report['failures'][:30]:
        print(f'    - {name}: {detail}')
    print('=' * 70)


if __name__ == '__main__':
    run()
