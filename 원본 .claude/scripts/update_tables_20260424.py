"""
ComboTable / AttackInfo / NodeTable 전면 갱신 (1차안 — §3.6.7.3)

작업 내용:
1. AttackInfo.xlsx (Hero/Enemy) — L1_2a, L1_3a 2행 추가
2. NodeTable.xlsx (Hero/Enemy) — L1_2a, L1_3a 2행 추가
3. ComboTable.xlsx (Hero/Enemy) — Base_HHHL 제거 + Base_HLLL/HHLLL/HHHLL/HHHHL + Loop_LLLL_L/HHHH_H 추가

일회용 스크립트. 작업 완료 후 _archive/로 이동 가능.
"""
from pathlib import Path
import openpyxl

USED = Path(r"D:/Github/Proto_NAVI/GameDataTable/Used")
ATTACK_XLSX = USED / "AttackInfo.xlsx"
NODE_XLSX = USED / "NodeTable.xlsx"
COMBO_XLSX = USED / "ComboTable.xlsx"


def renumber_name_column(ws, start_data_row=4):
    """!Name 컬럼(A)을 1부터 순번 부여 (빈 행은 건너뛴다)."""
    num = 1
    for row_idx in range(start_data_row, ws.max_row + 1):
        # B열이 비어 있으면 진짜 빈 행으로 간주
        if ws.cell(row=row_idx, column=2).value in (None, ""):
            continue
        ws.cell(row=row_idx, column=1, value=num)
        num += 1


# ==============================================================
# 1. AttackInfo.xlsx
# ==============================================================
def update_attack_info():
    wb = openpyxl.load_workbook(ATTACK_XLSX)

    # 신규 행 데이터 (Hero/Enemy 동일)
    # 컬럼: !Name | AttackInfoID | DamageHealth | DamagePosture | ImpactForce
    #       | !HitReactionType | !AttackDirection | bIsUnblockable | bIsUnparryable
    #       | !AttackTag | CounterHitMult | StaminaOnBlock
    new_rows = [
        (None, "ATK_Katana_L1_2a", 15, 12, 120, "Light",  "Left",  False, False, "Attack.Melee.Light", 1.5, 0),
        (None, "ATK_Katana_L1_3a", 18, 14, 145, "Medium", "Right", False, False, "Attack.Melee.Light", 1.5, 0),
    ]

    for sheet_name in ("Hero", "Enemy"):
        ws = wb[sheet_name]
        # 삽입 위치: 기존 L1_4a 행 바로 앞 (L 변형을 연속 배치)
        #   L1_*a 그룹이 L1_2a → L1_3a → L1_4a 순으로 정렬되도록
        target_attack_id = "ATK_Katana_L1_4a"
        insert_at = None
        for row_idx in range(4, ws.max_row + 1):
            if ws.cell(row=row_idx, column=2).value == target_attack_id:
                insert_at = row_idx
                break
        if insert_at is None:
            raise RuntimeError(f"[{sheet_name}] ATK_Katana_L1_4a 행을 찾지 못했습니다.")

        ws.insert_rows(insert_at, amount=2)
        for offset, row_data in enumerate(new_rows):
            for col_idx, value in enumerate(row_data, start=1):
                ws.cell(row=insert_at + offset, column=col_idx, value=value)

        renumber_name_column(ws)
        print(f"[AttackInfo/{sheet_name}] L1_2a, L1_3a 2행 추가 @ row {insert_at}-{insert_at+1}")

    wb.save(ATTACK_XLSX)
    print(f"저장: {ATTACK_XLSX}\n")


# ==============================================================
# 2. NodeTable.xlsx
# ==============================================================
def update_node_table():
    wb = openpyxl.load_workbook(NODE_XLSX)

    # 컬럼: !Name | NodeID | AttackLabel | AttackInfoID | #ComboMontage | IPStart..CTEnd(10개)
    # Proto1 리소스 재사용 원칙: L1_2a/L1_3a는 L1_2/L1_3 몽타주를 그대로 참조
    hero_new_rows = [
        (None, "L1_2a", "L1_2", "ATK_Katana_L1_2a",
         "/Game/Animation/AnimationMontage/Hero/Normal/AM_Katana_L1_2.AM_Katana_L1_2",
         None, None, None, None, None, None, None, None, None, None),
        (None, "L1_3a", "L1_3", "ATK_Katana_L1_3a",
         "/Game/Animation/AnimationMontage/Hero/Normal/AM_Katana_L1_3.AM_Katana_L1_3",
         None, None, None, None, None, None, None, None, None, None),
    ]
    enemy_new_rows = [
        (None, "L1_2a", "L1_2", "ATK_Katana_L1_2a",
         "/Game/Animation/AnimationMontage/Enemy/Normal/AM_Enemy_Katana_L1_2.AM_Enemy_Katana_L1_2",
         None, None, None, None, None, None, None, None, None, None),
        (None, "L1_3a", "L1_3", "ATK_Katana_L1_3a",
         "/Game/Animation/AnimationMontage/Enemy/Normal/AM_Enemy_Katana_L1_3.AM_Enemy_Katana_L1_3",
         None, None, None, None, None, None, None, None, None, None),
    ]

    for sheet_name, new_rows in (("Hero", hero_new_rows), ("Enemy", enemy_new_rows)):
        ws = wb[sheet_name]
        # 삽입 위치: 기존 L1_4a 행 바로 앞
        insert_at = None
        for row_idx in range(4, ws.max_row + 1):
            if ws.cell(row=row_idx, column=2).value == "L1_4a":
                insert_at = row_idx
                break
        if insert_at is None:
            raise RuntimeError(f"[{sheet_name}] L1_4a 행을 찾지 못했습니다.")

        ws.insert_rows(insert_at, amount=2)
        for offset, row_data in enumerate(new_rows):
            for col_idx, value in enumerate(row_data, start=1):
                ws.cell(row=insert_at + offset, column=col_idx, value=value)

        renumber_name_column(ws)
        print(f"[NodeTable/{sheet_name}] L1_2a, L1_3a 2행 추가 @ row {insert_at}-{insert_at+1}")

    wb.save(NODE_XLSX)
    print(f"저장: {NODE_XLSX}\n")


# ==============================================================
# 3. ComboTable.xlsx
# ==============================================================
def update_combo_table():
    wb = openpyxl.load_workbook(COMBO_XLSX)

    # 컬럼: !Name | ComboID | EntryCondition
    #       | Input1 | NodeID1 | Input2 | NodeID2 | Input3 | NodeID3
    #       | Input4 | NodeID4 | Input5 | NodeID5
    # 빈 페어는 None
    def pad_pairs(pairs, target_pairs=5):
        flat = []
        for inp, node in pairs:
            flat.extend([inp, node])
        while len(flat) < target_pairs * 2:
            flat.append(None)
        return flat

    # §3.6.3 — 지상 기본 신규 Base_* (4종)
    base_new = [
        ("Base_HLLL",  "State.Ground",
         pad_pairs([("Y", "H1_1"), ("X", "L1_2"),  ("X", "L1_3"),  ("X", "L1_4")])),
        ("Base_HHLLL", "State.Ground",
         pad_pairs([("Y", "H1_1"), ("Y", "H1_2"),  ("X", "L1_2a"), ("X", "L1_3a"), ("X", "L1_4a")])),
        ("Base_HHHLL", "State.Ground",
         pad_pairs([("Y", "H1_1"), ("Y", "H1_2"),  ("Y", "H1_3"),  ("X", "L1_3a"), ("X", "L1_4a")])),
        ("Base_HHHHL", "State.Ground",
         pad_pairs([("Y", "H1_1"), ("Y", "H1_2"),  ("Y", "H1_3"),  ("Y", "H1_4"),  ("X", "L1_4a")])),
    ]

    # §3.6.3.1 — Loop_* 2종 (5타만, 옵션 A)
    loop_new = [
        ("Loop_LLLL_L", "State.Ground",
         pad_pairs([("X", "L1_1"), ("X", "L1_2"),  ("X", "L1_3"),  ("X", "L1_4"),  ("X", "L1_1")])),
        ("Loop_HHHH_H", "State.Ground",
         pad_pairs([("Y", "H1_1"), ("Y", "H1_2"),  ("Y", "H1_3"),  ("Y", "H1_4"),  ("Y", "H1_1")])),
    ]

    for sheet_name in ("Hero", "Enemy"):
        ws = wb[sheet_name]

        # 1) Base_HHHL 행 제거 (스펙 §3.6.3에 대응 없음)
        remove_row_idx = None
        for row_idx in range(4, ws.max_row + 1):
            if ws.cell(row=row_idx, column=2).value == "Base_HHHL":
                remove_row_idx = row_idx
                break
        if remove_row_idx is not None:
            ws.delete_rows(remove_row_idx, amount=1)
            print(f"[ComboTable/{sheet_name}] Base_HHHL 제거 @ row {remove_row_idx}")

        # 2) Air_LL 행 앞에 신규 Base_* + Loop_* 삽입
        insert_at = None
        for row_idx in range(4, ws.max_row + 1):
            if ws.cell(row=row_idx, column=2).value == "Air_LL":
                insert_at = row_idx
                break
        if insert_at is None:
            raise RuntimeError(f"[{sheet_name}] Air_LL 행을 찾지 못했습니다.")

        new_sequences = base_new + loop_new
        ws.insert_rows(insert_at, amount=len(new_sequences))
        for offset, (combo_id, entry_cond, pairs_flat) in enumerate(new_sequences):
            row = insert_at + offset
            ws.cell(row=row, column=1, value=None)  # !Name (renumber 이후 할당)
            ws.cell(row=row, column=2, value=combo_id)
            ws.cell(row=row, column=3, value=entry_cond)
            for i, val in enumerate(pairs_flat, start=4):
                ws.cell(row=row, column=i, value=val)

        renumber_name_column(ws)
        print(f"[ComboTable/{sheet_name}] Base_* 4종 + Loop_* 2종 추가 @ row {insert_at}-{insert_at+len(new_sequences)-1}")

    wb.save(COMBO_XLSX)
    print(f"저장: {COMBO_XLSX}\n")


if __name__ == "__main__":
    print("=" * 60)
    print("  1차안 테이블 갱신 (§3.6.7.3 + §3.6.3 + §3.6.3.1)")
    print("=" * 60)
    print()
    update_attack_info()
    update_node_table()
    update_combo_table()
    print("완료.")
