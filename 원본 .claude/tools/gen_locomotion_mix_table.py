"""
Proto_NAVI Locomotion Motion Mix 매핑 테이블 생성기
- 각 게임 상태 조합(무기×이동모드×속도)에 대해
  하체/상체 모션 소스와 블렌딩 방식을 정리
"""

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = openpyxl.Workbook()

# ── 스타일 정의 ──
header_font = Font(bold=True, size=11, color="FFFFFF")
header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
section_fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
section_font = Font(bold=True, size=11, color="1F3864")
warn_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
new_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
na_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
thin_border = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin")
)
wrap_align = Alignment(wrap_text=True, vertical="top")

def style_header(ws, row, col_count):
    for c in range(1, col_count + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

def style_row(ws, row, col_count, fill=None):
    for c in range(1, col_count + 1):
        cell = ws.cell(row=row, column=c)
        cell.alignment = wrap_align
        cell.border = thin_border
        if fill:
            cell.fill = fill

def style_section(ws, row, col_count):
    for c in range(1, col_count + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = section_font
        cell.fill = section_fill
        cell.border = thin_border

# ========================================
# Sheet 1: 상태별 모션 믹스 종합표
# ========================================
ws1 = wb.active
ws1.title = "모션믹스_종합표"

headers = [
    "No.", "DB", "무기상태", "이동모드", "속도",
    "하체 소스", "상체 소스", "블렌딩 방식",
    "상체 BlendWeight", "싱크 방식", "비고"
]
col_count = len(headers)

# 컬럼 너비
widths = [5, 14, 10, 10, 8, 40, 40, 18, 14, 22, 30]
for i, w in enumerate(widths, 1):
    ws1.column_dimensions[get_column_letter(i)].width = w

ws1.append(headers)
style_header(ws1, 1, col_count)

# ── 데이터 ──
rows = []
no = 0
dirs_8 = ["F", "FR", "R", "BR", "B", "BL", "L", "FL"]

# ━━━ §1. DB_Free — 납도 + 락오프 ━━━
rows.append(("section", "§1. DB_Free — 납도(Sheathed) + 락오프(Free)"))

no += 1
rows.append((no, "DB_Free", "납도", "Free", "Idle",
    "MM: MH_M_Neutral_Stand_Idle_Loop",
    "—  (풀바디, 상체 레이어 없음)",
    "풀바디", "0.0",
    "—",
    "납도 상태이므로 상체 오버레이 불필요"))

no += 1
rows.append((no, "DB_Free", "납도", "Free", "Walk",
    "MM: MH_M_Neutral_Walk_Box_{Dir} (8방향)\n→ PoseSearch가 자동 선택",
    "—  (풀바디)",
    "풀바디", "0.0",
    "—",
    "방향 회전 이동. Turn 시 Turn 전용 에셋 전환"))

no += 1
rows.append((no, "DB_Free", "납도", "Free", "Run",
    "MM: MH_M_Neutral_Run_Box_{Dir} (8방향)",
    "—  (풀바디)",
    "풀바디", "0.0",
    "—", ""))

no += 1
rows.append((no, "DB_Free", "납도", "Free", "Sprint",
    "MM: MH_M_Neutral_Sprint_Loop_F\n+ Diamond 패턴 (방향전환)",
    "—  (풀바디)",
    "풀바디", "0.0",
    "—",
    "전방 고정. Sprint Turn은 Diamond 에셋"))

# ━━━ §2. DB_Free — 발도 + 락오프 ━━━
rows.append(("section", "§2. DB_Free — 발도(Unsheathed) + 락오프(Free)"))

no += 1
rows.append((no, "DB_Free", "발도", "Free", "Idle",
    "MM: MH_M_Neutral_Stand_Idle_Loop",
    "MH_GhostSamurai_Common_Idle_Root\n(발도 대기 포즈)",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "1.0",
    "정적 포즈 — 싱크 불필요",
    "Idle은 포즈 블렌딩으로 충분"))

no += 1
rows.append((no, "DB_Free", "발도", "Free", "Walk",
    "MM: MH_M_Neutral_Walk_Box_{Dir} (8방향)",
    "발도 Walk 상체 모션\n(CbtUpper_FreeWalk 신규 필요\n또는 Idle 포즈 유지)",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "0.7",
    "[옵션A] 포즈 유지(Idle 상체)\n[옵션B] 신규 FreeWalk 상체",
    "락오프 발도 걷기는 빈도가 낮음.\nIdle 포즈 유지가 현실적"))

no += 1
rows.append((no, "DB_Free", "발도", "Free", "Run",
    "MM: MH_M_Neutral_Run_Box_{Dir} (8방향)",
    "[옵션A] 발도 Idle 포즈 유지\n[옵션B] 발도 Run 상체 (신규)",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "0.7",
    "포즈 블렌딩이면 싱크 불필요",
    "달리기 중 상체 흔들림은\n하체 MM이 자체 포함"))

no += 1
rows.append((no, "DB_Free", "발도", "Free", "Sprint",
    "MM: MH_M_Neutral_Sprint_Loop_F",
    "CbtUpper_Sprint\n(GS Common_Run_Sprint_Root 상체)",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "0.8",
    "Sprint는 전방 고정 루프\n→ 상체도 전방 루프로 매칭",
    "하체/상체 모두 전방 루프이므로\n사이클 문제 적음"))

# ━━━ §3. DB_Observe — 납도 + 락온 ━━━
rows.append(("section", "§3. DB_Observe — 납도(Sheathed) + 락온(LockOn)"))

no += 1
rows.append((no, "DB_Observe", "납도", "LockOn", "Idle",
    "MM: MH_M_Neutral_Stand_Idle_Loop",
    "AimOffset (타겟 방향 주시)\n→ 상체 포즈 미세 회전만",
    "Additive\n(AimOffset)",
    "AO 0.5~1.0",
    "—",
    "풀바디 + AimOffset으로\n시선만 타겟 방향 보정"))

no += 1
rows.append((no, "DB_Observe", "납도", "LockOn", "Walk",
    "MM: MH_M_Neutral_Walk_Box_{Dir} (8방향)\nStrafe 로직 적용",
    "AimOffset (타겟 방향 주시)",
    "풀바디\n+ Additive AO",
    "AO 0.5",
    "—",
    "하체 Strafe + 상체 AimOffset\n비전투 관찰 느낌"))

no += 1
rows.append((no, "DB_Observe", "납도", "LockOn", "Run",
    "MM: MH_M_Neutral_Run_Box_{Dir} (8방향)\nStrafe 로직 적용",
    "AimOffset",
    "풀바디\n+ Additive AO",
    "AO 0.3",
    "—",
    "Run 시 AO 가중치 감소\n(자연스러운 몸 회전)"))

no += 1
rows.append((no, "DB_Observe", "납도", "LockOn", "Sprint",
    "MM: MH_M_Neutral_Sprint_Loop_F\n(Sprint 예외: Free 방향 이동)",
    "—  (풀바디, Sprint는 락온 해제와 동일)",
    "풀바디", "0.0",
    "—",
    "Sprint 예외 규칙:\n락온이어도 자유 방향 이동"))

# ━━━ §4. DB_Combat — 발도 + 락온 (핵심) ━━━
rows.append(("section", "§4. DB_Combat — 발도(Unsheathed) + 락온(LockOn) ★핵심★"))

no += 1
rows.append((no, "DB_Combat", "발도", "LockOn", "Idle",
    "MM: MH_M_Neutral_Stand_Idle_Loop",
    "MH_GhostSamurai_Common_Idle_Root\n(발도 전투 대기 포즈)",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "1.0",
    "정적 포즈 — 싱크 불필요",
    ""))

# Combat Walk 8방향
for d in dirs_8:
    no += 1
    rows.append((no, "DB_Combat", "발도", "LockOn", f"Walk\n({d})",
        f"MM: MH_M_Neutral_Walk_Box_{d}\n(Walk 속도 Strafe)",
        f"CbtUpper_Walk_{d}_LF / RF\n(발위상 동기화 필수)",
        "Layered\nBlend Per Bone\n(Spine_01)",
        "1.0",
        "★ Foot-Phase Sync ★\n하체 MM의 현재 접지발(LF/RF)을\n감지하여 상체 에셋 전환.\n하체-상체 동일 사이클 프레임 정렬",
        f"Walk {d} 방향.\n상체 에셋은 하체와 동일 BPM으로 제작.\n프레임 수 일치 필수"))

# Combat Run 8방향
for d in dirs_8:
    no += 1
    rows.append((no, "DB_Combat", "발도", "LockOn", f"Run\n({d})",
        f"MM: MH_M_Neutral_Run_Box_{d}\n(Run 속도 Strafe)",
        f"CbtUpper_Run_{d}_LF / RF\n(발위상 동기화 필수)",
        "Layered\nBlend Per Bone\n(Spine_01)",
        "1.0",
        "★ Foot-Phase Sync ★\n하체와 동일 사이클.\nRun 사이클 프레임 수 =\n하체 Run 사이클 프레임 수",
        f"Run {d} 방향.\n하체 에셋의 루프 길이에 맞춰\n상체 사이클 길이 조정"))

no += 1
rows.append((no, "DB_Combat", "발도", "LockOn", "Sprint",
    "MM: MH_M_Neutral_Sprint_Loop_F\n(Sprint 예외: Free 방향 이동)",
    "CbtUpper_Sprint\n(GS Common_Run_Sprint_Root 상체)",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "0.8",
    "Sprint는 전방 루프 단일\n→ 사이클 단순 대응",
    "Sprint 예외 규칙 적용.\n전방 1방향만 존재"))

# ━━━ §5. DB_Guard — 발도 + 가드 + 락온 ━━━
rows.append(("section", "§5. DB_Guard — 발도 + 가드(Guard) + 락온(LockOn)"))

no += 1
rows.append((no, "DB_Guard", "가드", "LockOn", "Idle",
    "MM: MH_M_Neutral_Stand_Idle_Loop",
    "MH_GhostSamurai_DefenseR_Loop_Root\n(가드 대기 포즈)",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "1.0",
    "정적 포즈 — 싱크 불필요",
    ""))

for d in dirs_8:
    no += 1
    rows.append((no, "DB_Guard", "가드", "LockOn", f"Walk\n({d})",
        f"MM: MH_M_Neutral_Walk_Box_{d}\n(Walk 속도 고정, 느린 Strafe)",
        f"MH_GhostSamurai_DefenseR_Walk_{d}_Root\n(가드 Walk 상체 모션)",
        "Layered\nBlend Per Bone\n(Spine_01)",
        "1.0",
        "가드 Walk는 저속 고정\n→ 하체 Walk 사이클과\n상체 가드 Walk 사이클 정렬 필요",
        f"Guard Walk {d}.\n가드 상체 에셋도 Walk BPM으로 제작"))

# ━━━ §6. 전환(Transition) 구간 ━━━
rows.append(("section", "§6. 전환(Transition) 구간"))

no += 1
rows.append((no, "—", "납도→발도", "—", "Idle",
    "현재 DB Idle 유지",
    "TR_Sheath_Out (발도 몽타주)\n→ 완료 후 발도 Idle 상체로 전환",
    "Montage\n(풀바디 점유)",
    "—",
    "Montage가 전신 점유\n→ 하체 MM 일시 중단",
    "제자리 발도"))

no += 1
rows.append((no, "—", "납도→발도", "—", "Walk/Run",
    "현재 DB 이동 유지 (하체 계속)",
    "TR_Sheath_Out_Move (이동중 발도)\n→ 상체만 몽타주",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "1.0 (전환중)",
    "상체 Montage 슬롯 사용\n하체 MM은 계속 동작",
    "★ 신규 에셋 필요 ★\n이동 중 납도/발도"))

no += 1
rows.append((no, "—", "발도→납도", "—", "Idle",
    "현재 DB Idle 유지",
    "TR_Sheath_In (납도 몽타주)",
    "Montage\n(풀바디 점유)",
    "—",
    "Montage가 전신 점유",
    "제자리 납도"))

no += 1
rows.append((no, "—", "발도→납도", "—", "Walk/Run",
    "현재 DB 이동 유지",
    "TR_Sheath_In_Move (이동중 납도)\n→ 상체만 몽타주",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "1.0→0.0",
    "납도 완료 후 상체 Weight→0",
    "★ 신규 에셋 필요 ★"))

no += 1
rows.append((no, "—", "비전투→가드", "LockOn", "—",
    "DB_Combat → DB_Guard 전환\n(Blend Stack 자동 전환)",
    "전투상체 → 가드포즈\n(BlendWeight 크로스페이드)",
    "Layered\n크로스페이드",
    "1.0 (유지)",
    "상체 소스만 교체\n블렌드 시간 0.15~0.2s",
    ""))

no += 1
rows.append((no, "—", "가드→비전투", "LockOn", "—",
    "DB_Guard → DB_Combat 전환",
    "가드포즈 → 전투상체 복귀",
    "Layered\n크로스페이드",
    "1.0 (유지)",
    "상체 소스만 교체",
    ""))

no += 1
rows.append((no, "—", "잔심 해제", "—", "—",
    "DB_Combat → DB_Free 전환",
    "TR_Cbt_WindDown (풀바디 트랜지션)\n→ 상체 Weight 1.0→0.0",
    "Montage\n→ 페이드아웃",
    "1.0→0.0",
    "Montage 종료 후\n풀바디 복귀",
    "★ 신규 에셋 필요 ★"))

no += 1
rows.append((no, "—", "경계 전환", "—", "—",
    "DB_Free → DB_Combat 전환",
    "TR_Cbt_TensionUp (풀바디 트랜지션)\n→ 상체 Weight 0.0→1.0",
    "Montage\n→ 페이드인",
    "0.0→1.0",
    "Montage 종료 후\n전투 상체 활성화",
    "★ 신규 에셋 필요 ★"))

# ━━━ §7. 제자리 회전 (Turn-in-Place) ━━━
rows.append(("section", "§7. 제자리 회전 (Turn-in-Place)"))

no += 1
rows.append((no, "DB_Free", "납도", "Free", "Turn",
    "MH_M_Neutral_Stand_Turn_{090/180}_{L/R}",
    "—  (풀바디)",
    "풀바디", "0.0",
    "—", "GASP 기본 Turn"))

no += 1
rows.append((no, "DB_Combat", "발도", "LockOn", "Turn",
    "CT/ AS_M_Katana_{Walk/Run}_Turn_{L/R}_{045~180}_{Lfoot/Rfoot}\n(Walk 16개, Run 16개, Sprint 8개)",
    "Turn 모션은 풀바디로 제작됨\n(상체 레이어 불필요)",
    "풀바디", "—",
    "Turn 에셋 자체가\n전투 자세 포함",
    "Combat Turn은 풀바디 에셋.\n상체 분리 불필요"))

no += 1
rows.append((no, "DB_Guard", "가드", "LockOn", "Turn",
    "DB_Combat Turn 공용 사용",
    "가드 상체 오버라이드 적용",
    "Layered\nBlend Per Bone\n(Spine_01)",
    "1.0",
    "하체 Turn + 상체 가드 포즈 유지",
    "가드 전용 Turn 없으면\n전투 Turn 하체 + 가드 상체"))

# ━━━ 데이터 삽입 ━━━
for r in rows:
    if r[0] == "section":
        ws1.append([r[1]] + [""] * (col_count - 1))
        style_section(ws1, ws1.max_row, col_count)
        ws1.merge_cells(start_row=ws1.max_row, start_column=1,
                        end_row=ws1.max_row, end_column=col_count)
    else:
        ws1.append(list(r))
        row_idx = ws1.max_row
        fill = None
        # 신규 필요 항목은 초록 배경
        if "신규" in str(r[-1]) or "신규" in str(r[6]):
            fill = new_fill
        # 싱크 필수 항목은 노란 배경
        elif "Foot-Phase" in str(r[9]) or "사이클 정렬" in str(r[9]):
            fill = warn_fill
        style_row(ws1, row_idx, col_count, fill)

# ========================================
# Sheet 2: 사이클 싱크 가이드
# ========================================
ws2 = wb.create_sheet("사이클싱크_가이드")

headers2 = [
    "항목", "하체 에셋 패턴", "하체 사이클 길이\n(참조값)",
    "상체 에셋 패턴", "상체 사이클 길이\n(제작 목표)",
    "싱크 방법", "핵심 규칙"
]
col_count2 = len(headers2)

widths2 = [18, 35, 16, 35, 16, 30, 40]
for i, w in enumerate(widths2, 1):
    ws2.column_dimensions[get_column_letter(i)].width = w

ws2.append(headers2)
style_header(ws2, 1, col_count2)

sync_rows = [
    ("전투 Walk\n(8방향×2발위상)",
     "MH_M_Neutral_Walk_Box_{Dir}\n(GASP Walk 루프)",
     "~30fr @ 30fps\n= 1.0s 사이클",
     "CbtUpper_Walk_{Dir}_{LF/RF}",
     "★ 하체와 동일 ★\n~30fr @ 30fps",
     "1) 상체 에셋을 하체와\n동일 프레임 수로 제작\n2) 접지 키프레임 정렬\n3) AnimBP에서 Foot Contact\n이벤트로 LF↔RF 전환",
     "상체 사이클 길이 = 하체 사이클 길이\n접지 키프레임(LF Contact, RF Contact)이\n하체와 같은 프레임에 위치해야 함.\n이것이 어긋나면 상체 팔 흔들림과\n하체 발 접지가 불일치"),

    ("전투 Run\n(8방향×2발위상)",
     "MH_M_Neutral_Run_Box_{Dir}\n(GASP Run 루프)",
     "~20fr @ 30fps\n= 0.67s 사이클",
     "CbtUpper_Run_{Dir}_{LF/RF}",
     "★ 하체와 동일 ★\n~20fr @ 30fps",
     "Walk와 동일 원칙.\nRun은 사이클이 더 빠르므로\n프레임 정밀도가 더 중요",
     "Run 상체 제작 시\n하체 Run 에셋을 레퍼런스로 열어두고\n프레임 대 프레임으로 맞출 것"),

    ("가드 Walk\n(8방향)",
     "MH_M_Neutral_Walk_Box_{Dir}\n(Walk 속도 고정)",
     "~30fr @ 30fps",
     "MH_GS_DefenseR_Walk_{Dir}_Root",
     "★ 하체와 동일 ★",
     "가드 상체는 이미 MH 리타겟\n완료 에셋 존재.\n사이클 길이 검증 필요",
     "기존 GS 리타겟 에셋의\n사이클 길이가 GASP Walk와\n맞는지 반드시 확인.\n안 맞으면 Time Stretch로 조정"),

    ("Sprint\n(전방 1방향)",
     "MH_M_Neutral_Sprint_Loop_F\n(전방 루프)",
     "~16fr @ 30fps\n= 0.53s 사이클",
     "CbtUpper_Sprint\n(GS Common_Run_Sprint_Root)",
     "하체와 근사치\n(약간의 불일치 허용)",
     "Sprint는 빠른 속도로\n상체 흔들림이 큼.\n완벽한 싱크보다\n자연스러운 블렌딩 우선",
     "Sprint 상체는 포즈 블렌딩\n가중치를 0.8로 낮춰\n하체 모션의 상체 영향을\n20% 유지 → 미세 불일치 감춤"),

    ("Idle\n(전투/가드)",
     "MH_M_Neutral_Stand_Idle_Loop",
     "루프 (비사이클)",
     "발도Idle / 가드Idle 포즈",
     "—",
     "정적 포즈 블렌딩\n(모션 아님)",
     "Idle은 정적 포즈이므로\n사이클 싱크 이슈 없음"),

    ("Turn-in-Place\n(전투)",
     "CT/ AS_M_Katana_*_Turn_*",
     "원샷 (비루프)",
     "—  (풀바디 에셋)",
     "—",
     "풀바디 에셋이므로\n상하체 분리 불필요",
     "Combat Turn은 전투 자세 포함\n풀바디로 제작되어 있음"),
]

for r in sync_rows:
    ws2.append(list(r))
    row_idx = ws2.max_row
    style_row(ws2, row_idx, col_count2)

# ========================================
# Sheet 3: 에셋 제작 체크리스트
# ========================================
ws3 = wb.create_sheet("에셋제작_체크리스트")

headers3 = [
    "No.", "에셋 ID", "유형", "방향", "발위상",
    "하체 레퍼런스 에셋", "제작 상태", "사이클 프레임 수", "비고"
]
col_count3 = len(headers3)

widths3 = [5, 28, 10, 8, 8, 40, 12, 14, 30]
for i, w in enumerate(widths3, 1):
    ws3.column_dimensions[get_column_letter(i)].width = w

ws3.append(headers3)
style_header(ws3, 1, col_count3)

asset_no = 0

# CbtUpper Walk
ws3.append(["CbtUpper Walk 상체 (16개)"] + [""] * (col_count3 - 1))
style_section(ws3, ws3.max_row, col_count3)
ws3.merge_cells(start_row=ws3.max_row, start_column=1,
                end_row=ws3.max_row, end_column=col_count3)

for d in dirs_8:
    for foot in ["LF", "RF"]:
        asset_no += 1
        ws3.append([
            asset_no,
            f"CbtUpper_Walk_{d}_{foot}",
            "상체 루프",
            d,
            foot,
            f"MH_M_Neutral_Walk_Box_{d} ({foot} 시작)",
            "GS 임시",
            "하체와 동일",
            f"GS Strafe Walk{d} 임시 사용 중 (LF/RF 구분 없음)"
        ])
        style_row(ws3, ws3.max_row, col_count3, warn_fill)

# CbtUpper Run
ws3.append(["CbtUpper Run 상체 (16개)"] + [""] * (col_count3 - 1))
style_section(ws3, ws3.max_row, col_count3)
ws3.merge_cells(start_row=ws3.max_row, start_column=1,
                end_row=ws3.max_row, end_column=col_count3)

for d in dirs_8:
    for foot in ["LF", "RF"]:
        asset_no += 1
        ws3.append([
            asset_no,
            f"CbtUpper_Run_{d}_{foot}",
            "상체 루프",
            d,
            foot,
            f"MH_M_Neutral_Run_Box_{d} ({foot} 시작)",
            "GS 임시",
            "하체와 동일",
            f"GS Strafe Run_{d} 임시 사용 중 (LF/RF 구분 없음)"
        ])
        style_row(ws3, ws3.max_row, col_count3, warn_fill)

# 기타 신규 에셋
ws3.append(["기타 신규 제작 필요 에셋"] + [""] * (col_count3 - 1))
style_section(ws3, ws3.max_row, col_count3)
ws3.merge_cells(start_row=ws3.max_row, start_column=1,
                end_row=ws3.max_row, end_column=col_count3)

other_assets = [
    ("CbtUpper_Sprint", "상체 루프", "F", "—",
     "MH_M_Neutral_Sprint_Loop_F", "GS 임시", "하체 근사치",
     "전방 1방향만. Sprint 상체"),
    ("TR_Sheath_In_Move", "상체 원샷", "—", "—",
     "Walk/Run 하체 유지", "미제작", "—",
     "★ 이동 중 납도. 완전 신규 ★"),
    ("TR_Sheath_Out_Move", "상체 원샷", "—", "—",
     "Walk/Run 하체 유지", "미제작", "—",
     "★ 이동 중 발도. 완전 신규 ★"),
    ("TR_Cbt_WindDown", "풀바디 원샷", "—", "—",
     "—", "미제작", "—",
     "★ 잔심 해제 트랜지션. 완전 신규 ★"),
    ("TR_Cbt_TensionUp", "풀바디 원샷", "—", "—",
     "—", "미제작", "—",
     "★ 경계 전환 트랜지션. 완전 신규 ★"),
]

for a in other_assets:
    asset_no += 1
    ws3.append([asset_no] + list(a))
    fill = new_fill if "신규" in a[-1] else warn_fill
    style_row(ws3, ws3.max_row, col_count3, fill)

# ── 저장 ──
output_path = r"D:\Github\Proto_NAVI\Proto_NAVI\.agent\docs\reference-gasp\Locomotion_MotionMix_Table.xlsx"
wb.save(output_path)
print(f"생성 완료: {output_path}")
