# -*- coding: utf-8 -*-
"""
Phase 2.5 seed — legacy AttackInfo backup 에서 단일 값 6개를 ANS_CombatTrace BP 에 1회 시딩

사양서 권위: docs/dev-plans/2026-05-03_telegraph-phase1-code.md §10.6.0

매핑:
  legacy AttackInfo.xlsx.bak_phase2b (Phase 2-B 직전 13컬럼)
    → AttackInfoID 키로 매칭
    → DamageHealth / DamagePosture / bIsUnblockable / bIsUnparryable / CounterHitMult /
      StaminaCostOnBlock 6개 자동 시딩

신규 5 필드 (HitReactionType / AttackDirection / PerilousType / Category / Reach) 는 기획자
검토 후 xlsx 에 채움 (Phase 6.1 export → 검토 → import). 시계열 9 (TransformKeys) 는
ANS BP 자체 보존 — 시딩 대상 X.

실행:
  python "c:/Proto_NAVI/Proto_NAVI/.claude/scripts/seed_ans_from_legacy_attackinfo.py"
  python "c:/Proto_NAVI/Proto_NAVI/.claude/scripts/seed_ans_from_legacy_attackinfo.py" --sheet=enemy --apply

매개변수:
  --sheet=enemy|hero|both   대상 시트 (기본 enemy)
  --apply                   실제 set_notify_properties 호출 (기본 dry-run)

전제: UE 에디터 켜져 있고 ANS_CombatTrace.AttackInfoID 시딩 완료 (Phase 2.5 batch 선행).
"""

import openpyxl
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ans_sync_common as common


# ============================================================
# legacy AttackInfo backup xlsx 파싱 (13컬럼 형태)
# ============================================================

LEGACY_BACKUP_XLSX = r'c:/Proto_NAVI/GameDataTable/Used/AttackInfo.xlsx.bak_phase2b'


def parse_legacy_backup_xlsx(sheet_name):
    """backup xlsx (13컬럼) → AttackInfoID → 단일 값 6개 dict.
    Phase 2-B 직전 형태: !Name / AttackInfoID / DamageHealth / DamagePosture / ImpactForce /
    !HitReactionType / !AttackDirection / bIsUnblockable / bIsUnparryable / !AttackTag /
    CounterHitMult / StaminaCost / StaminaCostOnBlock"""
    if not os.path.exists(LEGACY_BACKUP_XLSX):
        return None, f'backup 부재: {LEGACY_BACKUP_XLSX}'
    # openpyxl 은 .bak_* 확장자 거부 → 임시 .xlsx 로 복사 후 로드
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
        tmp_path = tmp.name
    shutil.copy(LEGACY_BACKUP_XLSX, tmp_path)
    try:
        wb = openpyxl.load_workbook(tmp_path, data_only=True)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
    if sheet_name not in wb.sheetnames:
        return None, f'시트 부재: {sheet_name}'
    ws = wb[sheet_name]

    # 헤더 행 (1행: !Name 메타) 에서 컬럼 인덱스 매핑
    header = [str(ws.cell(row=1, column=c).value or '').strip() for c in range(1, ws.max_column + 1)]
    col_idx = {name: i + 1 for i, name in enumerate(header)}

    if 'AttackInfoID' not in col_idx:
        return None, 'backup 에 AttackInfoID 컬럼 없음'

    # 4행부터 데이터 (1=!Name, 2=!Type, 3=!Desc)
    groups = {}
    for r in range(4, ws.max_row + 1):
        attack_info_id = str(ws.cell(row=r, column=col_idx['AttackInfoID']).value or '').strip()
        if not attack_info_id:
            continue
        entry = {}
        # backup 컬럼명 ↔ 신규 컬럼명 매핑 (! 접두사 컬럼 포함)
        for backup_col, new_field in common.LEGACY_BACKUP_COLUMN_MAP.items():
            if backup_col in col_idx:
                raw = ws.cell(row=r, column=col_idx[backup_col]).value
                if raw is None or raw == '':
                    continue
                # HitReactionType 은 5종 → 10종 매핑, AttackDirection 은 옛→신 enum 매핑
                if new_field == 'HitReactionType':
                    raw = common.LEGACY_HIT_REACTION_MAP.get(str(raw).strip(), 'None')
                elif new_field == 'AttackDirection':
                    raw = common.LEGACY_ATTACK_DIRECTION_MAP.get(str(raw).strip(), 'None')
                entry[new_field] = raw
        groups[attack_info_id] = entry
    return groups, None


# ============================================================
# 메인
# ============================================================

def process_sheet(sheet, apply_writes, report):
    montage_to_id, duplicates, err = common.parse_nodetable_csv(sheet)
    if err:
        print(f'[ERROR] {err}')
        return
    legacy_groups, err = parse_legacy_backup_xlsx(sheet.capitalize())
    if err:
        print(f'[ERROR] backup parsing: {err}')
        return

    print(f'\n=== [{sheet}] 몽타주 {len(montage_to_id)}개 / legacy 그룹 {len(legacy_groups)}개 ===')

    for montage_path, base_attack_info_id in sorted(montage_to_id.items()):
        montage_name = montage_path.rsplit('/', 1)[-1]
        report['montages'] += 1

        traces, err = common.extract_combat_trace_notifies(montage_path)
        if err:
            report['failures'].append((montage_name, f'get_info: {err}'))
            continue
        if not traces:
            continue
        report['traces'] += len(traces)

        # 다단히트는 첫 trace 가 base AttackInfoID. 후속은 _T1, _T2 ... 모두 같은 legacy 값 시딩
        # (legacy AttackInfo 는 다단히트 분리 안 됐으므로 base 값 동일 적용 — 기획자 후속 조정)
        legacy = legacy_groups.get(base_attack_info_id)
        if not legacy:
            report['failures'].append((montage_name, f'legacy 그룹 없음: {base_attack_info_id}'))
            continue

        # 단일 값 8개 추출 + 타입 변환 (legacy 에 있는 필드만)
        properties = {}
        for f in common.LEGACY_AUTO_FIELDS:
            if f not in legacy:
                continue
            raw = legacy.get(f, '')
            properties[f] = common.normalize_property_value(f, raw)

        for trace_index, trace in enumerate(traces):
            y2_key = common.make_y2_key(base_attack_info_id, trace_index)
            print(f'  [{montage_name}] notify#{trace["index"]} → {y2_key}: {properties}')

            if apply_writes:
                ok, err = common.set_notify_properties(montage_path, trace['index'], properties)
                if not ok:
                    report['failures'].append((montage_name, f'set#{trace["index"]}: {err}'))
                    continue
                report['applied'] += 1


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
    mode = '--apply (실제 쓰기)' if apply_writes else 'dry-run'
    print(f'=== Phase 2.5 seed (legacy → ANS BP 단일 값 6개) — sheet={sheet} / {mode} ===')

    report = {'montages': 0, 'traces': 0, 'applied': 0, 'failures': []}
    sheets = ['enemy', 'hero'] if sheet == 'both' else [sheet]
    for s in sheets:
        process_sheet(s, apply_writes, report)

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
