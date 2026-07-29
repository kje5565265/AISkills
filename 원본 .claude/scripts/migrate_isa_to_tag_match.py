"""GA 클래스 IsA 매칭 → AssetTag HasTag 매칭 일괄 치환 스크립트.

배경: FNaviGameplayTags 매크로 마이그레이션(develop-history #65)으로 CDO에 AssetTag가
정상 등록됨. BP override만 안 하면 AssetTag 기반 매칭이 안전. 따라서 기존
`spec.Ability->IsA(UNaviGA_X::StaticClass())` 우회 패턴을 표준 AssetTag 매칭으로 통일.

치환 규칙:
    spec.Ability->IsA(UNaviGA_X::StaticClass())
    → spec.Ability->GetAssetTags().HasTag(NaviGameplayTags::Y)

여기서 Y는 각 GA 클래스 생성자에서 SetAssetTags()로 등록한 태그.

태그 충돌 주의:
- UNaviGA_Knockdown / UNaviGA_KnockdownGetUp: 둘 다 Ability_Reaction_Knockdown
- UNaviGA_Attack_Jump / UNaviGA_Enemy_LeapAttack: 둘 다 Ability_Combat_Attack_Jump
24건 IsA 사용처 중 충돌 영향 받는 케이스: BTTask_NaviLeapAttack의 Enemy_LeapAttack 1건.
이 BT는 enemy actor에서만 실행되므로 실제 매칭에는 문제 없음.

사용:
    python migrate_isa_to_tag_match.py --dry-run
    python migrate_isa_to_tag_match.py --apply
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
	sys.stdout.reconfigure(encoding="utf-8")
	sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
SOURCE_ROOT = PROJECT_ROOT / "Source" / "Proto_NAVI"

# GA 클래스 → AssetTag 식별자 매핑
# 각 GA 생성자의 SetAssetTags() 호출에서 추출.
GA_TO_TAG: dict[str, str] = {
	"UNaviGA_Attack_Dash": "Ability_Combat_Attack_Dash",
	"UNaviGA_Attack_Heavy": "Ability_Combat_Attack_Heavy",
	"UNaviGA_Attack_Jump": "Ability_Combat_Attack_Jump",
	"UNaviGA_Attack_Light": "Ability_Combat_Attack_Light",
	"UNaviGA_Crouch": "Ability_Action_Crouch",
	"UNaviGA_Dead": "Ability_Reaction_Dead",
	"UNaviGA_Dodge": "Ability_Action_Dodge",  # 2026-04-28 추가 (State_Dodging도 보유)
	"UNaviGA_Downed": "Ability_Reaction_Downed",
	"UNaviGA_Enemy_LeapAttack": "Ability_Combat_Attack_Jump",  # ⚠️ Attack_Jump과 동일
	"UNaviGA_Execution": "Ability_Combat_Execution",
	"UNaviGA_GetUp": "Ability_Reaction_GetUp",
	"UNaviGA_Groggy": "Ability_State_Groggy",
	"UNaviGA_Guard": "Ability_Combat_Guard",
	"UNaviGA_GuardSuccess": "Ability_Reaction_GuardSuccess",
	"UNaviGA_Hit_Base": "Ability_Reaction_Hit",  # 부모 — 자식 Hit_X도 hierarchy로 매칭됨
	"UNaviGA_Hit_Explosion": "Ability_Reaction_Hit_Explosion",
	"UNaviGA_Hit_Heavy": "Ability_Reaction_Hit_Heavy",
	"UNaviGA_Hit_Light": "Ability_Reaction_Hit_Light",
	"UNaviGA_Hit_Medium": "Ability_Reaction_Hit_Medium",
	"UNaviGA_Jump": "Ability_Action_Jump",
	"UNaviGA_JustCounter": "Ability_Combat_JustCounter",
	"UNaviGA_Knockdown": "Ability_Reaction_Knockdown",  # ⚠️ KnockdownGetUp과 동일
	"UNaviGA_KnockdownGetUp": "Ability_Reaction_Knockdown",  # ⚠️
	"UNaviGA_ParrySuccess": "Ability_Reaction_ParrySuccess",
	"UNaviGA_Sheath": "Ability_Action_Sheath",
	"UNaviGA_Sprint": "Ability_Action_Sprint",
	"UNaviGA_Unsheath": "Ability_Action_UnSheath",
	"UNaviGA_Walk": "Ability_Action_Walk",
}

# spec.Ability->IsA(UNaviGA_X::StaticClass()) 패턴
ISA_RE = re.compile(
	r"(?P<obj>\w+(?:->|\.)Ability(?:->|\.))IsA\(\s*"
	r"(?P<ga_class>UNaviGA_\w+)::StaticClass\(\)\s*\)"
)

# include 정리: 사용 안 하는 GA 헤더 제거
INCLUDE_GA_RE = re.compile(r'^\s*#include\s+"(?P<ga_class>NaviGA_\w+)\.h".*\n', re.MULTILINE)

# 흔히 등장하는 stale 주석 패턴
STALE_COMMENT_PATTERNS = [
	# "클래스 기반 (BP AssetTags 덮어쓰기 문제 우회)" → "AssetTag 매칭"
	(
		re.compile(r"클래스 기반\s*\(BP\s*AssetTags?\s*덮어쓰기\s*문제\s*우회\)"),
		"AssetTag 매칭",
	),
	# "클래스 기반으로 처리" → "AssetTag 매칭으로 처리"
	(
		re.compile(r"클래스 기반으로\s*처리"),
		"AssetTag 매칭으로 처리",
	),
	# "클래스 기반 직접 활성화 (BP AssetTags 덮어쓰기 문제 우회)"
	(
		re.compile(r"클래스 기반\s*직접\s*활성화\s*\(BP\s*AssetTags?\s*덮어쓰기\s*문제\s*우회\)"),
		"AssetTag 매칭으로 직접 활성화",
	),
]


def find_target_files() -> list[Path]:
	"""IsA(UNaviGA_*::StaticClass()) 패턴이 있는 .cpp 파일 수집."""
	pattern = re.compile(r"IsA\(\s*UNaviGA_\w+::StaticClass\(\)\s*\)")
	matched: list[Path] = []
	for p in SOURCE_ROOT.rglob("*.cpp"):
		try:
			text = p.read_text(encoding="utf-8")
		except (UnicodeDecodeError, OSError):
			continue
		if pattern.search(text):
			matched.append(p.resolve())
	return matched


def replace_in_file(text: str, file_label: str) -> tuple[str, dict]:
	"""한 파일 단위 치환. (변환 텍스트, 통계) 반환."""
	stats = {
		"isa_replacements": 0,
		"unmapped_ga": [],
		"replaced_classes": set(),
	}

	def _sub(m: re.Match) -> str:
		obj = m.group("obj")
		ga = m.group("ga_class")
		if ga not in GA_TO_TAG:
			stats["unmapped_ga"].append(ga)
			return m.group(0)
		tag = GA_TO_TAG[ga]
		stats["isa_replacements"] += 1
		stats["replaced_classes"].add(ga)
		return f"{obj}GetAssetTags().HasTag(NaviGameplayTags::{tag})"

	new_text = ISA_RE.sub(_sub, text)

	# 주석 정리 — stale 표현
	for pat, repl in STALE_COMMENT_PATTERNS:
		new_text = pat.sub(repl, new_text)

	# include 정리 — IsA 사용이 모두 사라진 GA 클래스의 헤더는 더 이상 필요 없을 수 있음.
	# 단, 다른 곳에서 그 클래스를 사용할 수 있으므로 보수적으로: GA 클래스명이 텍스트에 없을 때만 제거.
	def _maybe_remove_include(m: re.Match) -> str:
		ga_class = m.group("ga_class")  # NaviGA_X
		ga_class_with_u = f"U{ga_class}"
		# include 라인을 제외한 본문에 ga_class 사용이 있는지 검사
		text_without_this_include = (
			new_text[: m.start()] + new_text[m.end() :]
		)
		# UNaviGA_X 식별자가 본문에 남아 있으면 include 유지
		if ga_class_with_u in text_without_this_include:
			return m.group(0)
		return ""

	new_text = INCLUDE_GA_RE.sub(_maybe_remove_include, new_text)

	return new_text, stats


def main() -> int:
	parser = argparse.ArgumentParser(description=__doc__)
	mode = parser.add_mutually_exclusive_group(required=True)
	mode.add_argument("--dry-run", action="store_true")
	mode.add_argument("--apply", action="store_true")
	args = parser.parse_args()

	files = find_target_files()
	print(f"[1/2] 타깃 파일 수집 — {len(files)}개")
	for p in files:
		print(f"  - {p.relative_to(PROJECT_ROOT)}")

	all_stats: dict[Path, dict] = {}
	all_changes: list[tuple[Path, str]] = []
	for p in files:
		original = p.read_text(encoding="utf-8")
		new_text, stats = replace_in_file(original, str(p))
		all_stats[p] = stats
		if new_text != original:
			all_changes.append((p, new_text))

	# 통계 종합
	total_repl = sum(s["isa_replacements"] for s in all_stats.values())
	all_classes: set[str] = set()
	for s in all_stats.values():
		all_classes.update(s["replaced_classes"])
	unmapped: list[str] = []
	for s in all_stats.values():
		unmapped.extend(s["unmapped_ga"])

	print()
	print("=" * 60)
	print("치환 통계")
	print("=" * 60)
	print(f"IsA → HasTag 치환: {total_repl}건")
	print(f"치환 적용 GA 클래스 ({len(all_classes)}개):")
	for ga in sorted(all_classes):
		print(f"  {ga} → {GA_TO_TAG[ga]}")
	if unmapped:
		print(f"[WARN] 매핑 누락 GA: {sorted(set(unmapped))}")

	if args.dry_run:
		print()
		print("[DRY-RUN] 실 적용은 --apply 사용")
		return 0

	print()
	print("[2/2] 파일 쓰기")
	for p, new_text in all_changes:
		p.write_text(new_text, encoding="utf-8")
		print(f"  ✓ {p.relative_to(PROJECT_ROOT)}")

	print()
	print("[OK] 변환 완료. 다음 단계: Scripts/build.bat 실행")
	return 0


if __name__ == "__main__":
	sys.exit(main())
