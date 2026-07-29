"""FNaviGameplayTags 싱글턴 → UE_DEFINE_GAMEPLAY_TAG_COMMENT 매크로 일괄 전환 스크립트.

상세 플랜: docs/dev-plans/2026-04-28-gameplay-tags-macro-migration.md

역할 A — NaviGameplayTags.h/.cpp 자동 생성 (88개 무손실)
   1. 현재 NaviGameplayTags.cpp의 AddAllTags() 본문에서
      (Identifier, TagString, Comment) 삼중쌍 88개 + 섹션 주석 추출
   2. 네임스페이스 + UE_DECLARE_GAMEPLAY_TAG_EXTERN/UE_DEFINE_GAMEPLAY_TAG_COMMENT
      형식의 새 헤더/cpp 생성
   3. 생성된 cpp를 다시 파싱해 삼중쌍 88개 무손실 자가 검증

역할 B — 49개 소비자 .cpp 자동 치환
   1. rg -l "FNaviGameplayTags" Source/Proto_NAVI -g "*.cpp" → 51개 매칭
      (정의/모듈 2개 EXCLUDE → 실사용 49개)
   2. 캐시 변수명 동적 추출 (tags / Tags / ownedTags / 등)
   3. 88개 화이트리스트 기반 멤버 접근 → NaviGameplayTags::TagName 치환
   4. FNaviGameplayTags::Get().TagName → NaviGameplayTags::TagName
   5. 풀 경로 include → 표준 형식으로 정규화
   6. _Legacy/NaviCharacter_CMC.cpp의 미사용 include 제거

사용:
    python migrate_gameplay_tags.py --dry-run       # 미리보기
    python migrate_gameplay_tags.py --apply         # 실 적용
    python migrate_gameplay_tags.py --verify-only   # 정적 잔재 검증만
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Windows 콘솔에서 UTF-8 출력 강제 (CP949 깨짐 방지)
if hasattr(sys.stdout, "reconfigure"):
	sys.stdout.reconfigure(encoding="utf-8")
	sys.stderr.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# 경로 상수
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
SOURCE_ROOT = PROJECT_ROOT / "Source" / "Proto_NAVI"

HEADER_PATH = SOURCE_ROOT / "Public" / "NaviGameplayTags.h"
CPP_PATH = SOURCE_ROOT / "Private" / "NaviGameplayTags.cpp"
MODULE_CPP_PATH = SOURCE_ROOT / "Proto_NAVI.cpp"
LEGACY_CPP_PATH = SOURCE_ROOT / "_Legacy" / "NaviCharacter_CMC.cpp"

# rg -l "FNaviGameplayTags" 매칭에서 EXCLUDE — 별도 단계에서 직접 처리
EXCLUDE_FROM_AUTO_REPLACE = {
	CPP_PATH.resolve(),
	MODULE_CPP_PATH.resolve(),
}

# ---------------------------------------------------------------------------
# 역할 A — 헤더/cpp 자동 생성
# ---------------------------------------------------------------------------

# 현재 cpp의 AddNativeGameplayTag(...) 호출 패턴 (멀티라인)
ADD_TAG_RE = re.compile(
	r"(?P<ident>\w+)\s*=\s*Manager\.AddNativeGameplayTag\(\s*"
	r"TEXT\(\"(?P<tag>[^\"]+)\"\)\s*,\s*"
	r"TEXT\(\"(?P<desc>[^\"]+)\"\)\s*\)\s*;",
	re.DOTALL,
)

# 토큰 단위 (라인 주석 / 블록 주석 / 태그 정의) — 순서 유지
TOKEN_RE = re.compile(
	r"//\s*(?P<line_comment>[^\n]*)\n"
	r"|/\*(?P<block_comment>.*?)\*/"
	r"|(?P<ident>\w+)\s*=\s*Manager\.AddNativeGameplayTag\(\s*"
	r"TEXT\(\"(?P<tag>[^\"]+)\"\)\s*,\s*"
	r"TEXT\(\"(?P<desc>[^\"]+)\"\)\s*\)\s*;",
	re.DOTALL,
)

# UE_DEFINE_GAMEPLAY_TAG_COMMENT 매크로 (생성본 자가 검증용)
DEFINE_MACRO_RE = re.compile(
	r"UE_DEFINE_GAMEPLAY_TAG_COMMENT\(\s*"
	r"(?P<ident>\w+)\s*,\s*"
	r"\"(?P<tag>[^\"]+)\"\s*,\s*"
	r"\"(?P<desc>[^\"]+)\"\s*\)\s*;",
	re.DOTALL,
)


@dataclass(frozen=True)
class TagTriplet:
	ident: str
	tag: str
	desc: str

	def as_tuple(self) -> tuple[str, str, str]:
		return (self.ident, self.tag, self.desc)


def parse_addalltags_body(cpp_text: str) -> str:
	"""AddAllTags() 함수 본문 추출."""
	m = re.search(
		r"void\s+FNaviGameplayTags::AddAllTags\(\)\s*\{(?P<body>.+)^\}",
		cpp_text,
		re.DOTALL | re.MULTILINE,
	)
	if not m:
		raise RuntimeError("AddAllTags() 본문을 찾을 수 없습니다.")
	return m.group("body")


def extract_triplets_from_cpp(cpp_text: str) -> list[TagTriplet]:
	"""원본 NaviGameplayTags.cpp에서 88개 삼중쌍 추출."""
	body = parse_addalltags_body(cpp_text)
	matches = list(ADD_TAG_RE.finditer(body))
	return [
		TagTriplet(m.group("ident"), m.group("tag"), m.group("desc"))
		for m in matches
	]


def extract_triplets_from_macros(text: str) -> list[TagTriplet]:
	"""생성된 매크로 텍스트에서 삼중쌍 추출 (자가 검증용)."""
	return [
		TagTriplet(m.group("ident"), m.group("tag"), m.group("desc"))
		for m in DEFINE_MACRO_RE.finditer(text)
	]


def parse_tokens(body: str):
	"""본문을 (section, tag) 토큰 시퀀스로 파싱."""
	for m in TOKEN_RE.finditer(body):
		if m.group("line_comment") is not None:
			yield ("section", m.group("line_comment").strip())
		elif m.group("block_comment") is not None:
			cleaned = m.group("block_comment")
			cleaned = re.sub(r"^\s*\*", "", cleaned, flags=re.MULTILINE)
			cleaned = cleaned.strip()
			yield ("section", cleaned)
		else:
			yield (
				"tag",
				TagTriplet(m.group("ident"), m.group("tag"), m.group("desc")),
			)


def build_sections(body: str) -> list[tuple[str | None, list[TagTriplet]]]:
	"""[(섹션 제목 또는 None, [태그들...]), ...] 형식으로 그룹화."""
	groups: list[tuple[str | None, list[TagTriplet]]] = []
	current_section: str | None = None
	current_tags: list[TagTriplet] = []

	for kind, payload in parse_tokens(body):
		if kind == "section":
			if current_tags:
				groups.append((current_section, current_tags))
				current_tags = []
			current_section = payload
		else:
			current_tags.append(payload)

	if current_tags:
		groups.append((current_section, current_tags))

	return groups


HEADER_TEMPLATE = """\
#pragma once

#include "CoreMinimal.h"
#include "NativeGameplayTags.h"

/**
 * 네이티브 게임플레이 태그 — UE_DECLARE_GAMEPLAY_TAG_EXTERN 매크로 기반.
 *
 * NativeGameplayTag는 정적 초기화 시점에 자기 등록 큐로 진입하므로
 * UClass CDO 생성보다 항상 앞서 유효한 FGameplayTag 값을 보유한다.
 * 따라서 어빌리티 생성자에서 NaviGameplayTags::Xxx로 직접 사용해도 안전하다.
 */
namespace NaviGameplayTags
{
{body}
}
"""

CPP_TEMPLATE = """\
#include "NaviGameplayTags.h"

namespace NaviGameplayTags
{
{body}
}
"""


def render_header(groups: list[tuple[str | None, list[TagTriplet]]]) -> str:
	"""헤더 본문 생성."""
	lines: list[str] = []
	for section, tags in groups:
		if section:
			lines.append("")
			lines.append(f"\t// {section}")
		for t in tags:
			lines.append(f"\tUE_DECLARE_GAMEPLAY_TAG_EXTERN({t.ident});")
	body = "\n".join(lines).lstrip("\n")
	return HEADER_TEMPLATE.replace("{body}", body)


def render_cpp(groups: list[tuple[str | None, list[TagTriplet]]]) -> str:
	"""cpp 본문 생성."""
	lines: list[str] = []
	for section, tags in groups:
		if section:
			lines.append("")
			lines.append(f"\t// {section}")
		for t in tags:
			lines.append(
				f'\tUE_DEFINE_GAMEPLAY_TAG_COMMENT({t.ident}, "{t.tag}", "{t.desc}");'
			)
	body = "\n".join(lines).lstrip("\n")
	return CPP_TEMPLATE.replace("{body}", body)


def verify_triplets_lossless(original: list[TagTriplet], generated_cpp: str) -> None:
	"""88개 삼중쌍 무손실 검증 — 생성본 재파싱 후 정렬 비교."""
	regenerated = extract_triplets_from_macros(generated_cpp)

	if len(original) != len(regenerated):
		raise RuntimeError(
			f"카운트 불일치: 원본 {len(original)}, 생성본 {len(regenerated)}"
		)

	original_set = sorted(t.as_tuple() for t in original)
	regenerated_set = sorted(t.as_tuple() for t in regenerated)

	if original_set != regenerated_set:
		# 차이 출력
		original_only = set(original_set) - set(regenerated_set)
		regen_only = set(regenerated_set) - set(original_set)
		raise RuntimeError(
			"삼중쌍 무손실 검증 실패.\n"
			f"  원본 only: {original_only}\n"
			f"  생성본 only: {regen_only}"
		)


# ---------------------------------------------------------------------------
# 역할 B — 소비자 .cpp 자동 치환
# ---------------------------------------------------------------------------

# `const FNaviGameplayTags& <var> = FNaviGameplayTags::Get();` 캐시 선언
CACHE_DECL_RE = re.compile(
	r"^[ \t]*const\s+FNaviGameplayTags&\s+(?P<var>\w+)\s*=\s*FNaviGameplayTags::Get\(\)\s*;\s*\n",
	re.MULTILINE,
)

# `FNaviGameplayTags::Get().TagName` 직접 접근
DIRECT_CALL_RE = re.compile(r"FNaviGameplayTags::Get\(\)\.(?P<ident>\w+)")

# 풀 경로 include — 표준 형식으로 정규화
FULL_PATH_INCLUDE_RE = re.compile(
	r'^[ \t]*#include\s+"Proto_NAVI/Public/NaviGameplayTags\.h".*\n',
	re.MULTILINE,
)


def find_consumer_files() -> list[Path]:
	"""Source/Proto_NAVI 하위 .cpp 중 'FNaviGameplayTags' 식별자 보유 파일 수집.

	rg가 PATH에 없는 환경 호환을 위해 Python 내장으로 구현. 매칭 51개에서
	정의(NaviGameplayTags.cpp)·모듈(Proto_NAVI.cpp) 2개 EXCLUDE → 실사용 49개.
	"""
	matched: list[Path] = []
	for p in SOURCE_ROOT.rglob("*.cpp"):
		try:
			text = p.read_text(encoding="utf-8")
		except (UnicodeDecodeError, OSError):
			continue
		if "FNaviGameplayTags" in text:
			matched.append(p.resolve())
	return [p for p in matched if p not in EXCLUDE_FROM_AUTO_REPLACE]


def replace_consumer(text: str, known_tag_names: set[str]) -> tuple[str, dict]:
	"""한 파일 단위 치환. (변환된 텍스트, 통계) 반환."""
	stats = {
		"cache_decls_removed": 0,
		"member_access_replaced": 0,
		"direct_call_replaced": 0,
		"full_path_include_normalized": 0,
		"unmatched_direct_calls": [],
		"unmatched_member_access": [],
	}

	# (1) 캐시 변수명 수집
	cache_vars = {m.group("var") for m in CACHE_DECL_RE.finditer(text)}

	# (2) 캐시 선언 라인 통째 제거
	new_text, n = CACHE_DECL_RE.subn("", text)
	stats["cache_decls_removed"] = n

	# (3) 캐시변수.TagName → NaviGameplayTags::TagName (88개 화이트리스트 일치 시만)
	for var in cache_vars:
		# 화이트리스트 일치 여부와 무관하게 한 번 다 잡고, 일치하는 것만 치환
		var_re = re.compile(rf"\b{re.escape(var)}\.(?P<ident>\w+)\b")
		matched_count = 0

		def _sub(m: re.Match) -> str:
			nonlocal matched_count
			ident = m.group("ident")
			if ident in known_tag_names:
				matched_count += 1
				return f"NaviGameplayTags::{ident}"
			# 화이트리스트 외는 그대로 — 다른 변수의 멤버일 수 있음
			stats["unmatched_member_access"].append(f"{var}.{ident}")
			return m.group(0)

		new_text = var_re.sub(_sub, new_text)
		stats["member_access_replaced"] += matched_count

	# (4) FNaviGameplayTags::Get().TagName → NaviGameplayTags::TagName
	def _sub_direct(m: re.Match) -> str:
		ident = m.group("ident")
		if ident in known_tag_names:
			stats["direct_call_replaced"] += 1
			return f"NaviGameplayTags::{ident}"
		stats["unmatched_direct_calls"].append(ident)
		return m.group(0)

	new_text = DIRECT_CALL_RE.sub(_sub_direct, new_text)

	# (5) 풀 경로 include 정규화
	def _normalize_include(m: re.Match) -> str:
		stats["full_path_include_normalized"] += 1
		return '#include "NaviGameplayTags.h"\n'

	new_text = FULL_PATH_INCLUDE_RE.sub(_normalize_include, new_text)

	return new_text, stats


def remove_legacy_unused_include(legacy_text: str) -> tuple[str, bool]:
	"""_Legacy의 미사용 include 라인 제거."""
	new_text, n = re.subn(
		r'^[ \t]*#include\s+"NaviGameplayTags\.h".*\n',
		"",
		legacy_text,
		flags=re.MULTILINE,
	)
	return new_text, n > 0


# ---------------------------------------------------------------------------
# Proto_NAVI.cpp 정리
# ---------------------------------------------------------------------------

PROTO_NAVI_CPP_NEW = """\
#include "Proto_NAVI.h"
#include "Modules/ModuleManager.h"

class FProto_NAVI_Module : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override;
	virtual void ShutdownModule() override;
};

IMPLEMENT_PRIMARY_GAME_MODULE(FProto_NAVI_Module, Proto_NAVI, "Proto_NAVI");

void FProto_NAVI_Module::StartupModule()
{
}

void FProto_NAVI_Module::ShutdownModule()
{
}
"""


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------


def run_static_residue_check() -> int:
	"""정적 잔재 검증. 0건이면 0 반환, 잔재 있으면 1.

	Source/Proto_NAVI 하위 모든 텍스트 파일을 직접 스캔.
	"""
	pattern = re.compile(r"FNaviGameplayTags|InitializeNativeGameplayTags")
	hits: list[tuple[Path, int, str]] = []
	for p in SOURCE_ROOT.rglob("*"):
		if not p.is_file() or p.suffix.lower() not in {".cpp", ".h", ".hpp"}:
			continue
		try:
			for lineno, line in enumerate(
				p.read_text(encoding="utf-8").splitlines(), start=1
			):
				if pattern.search(line):
					hits.append((p, lineno, line.rstrip()))
		except (UnicodeDecodeError, OSError):
			continue
	if not hits:
		print("[OK] FNaviGameplayTags / InitializeNativeGameplayTags 잔재 0건")
		return 0
	print(f"[FAIL] 잔재 {len(hits)}건 발견:")
	for p, lineno, line in hits:
		print(f"  {p.relative_to(PROJECT_ROOT)}:{lineno}: {line}")
	return 1


def main() -> int:
	parser = argparse.ArgumentParser(description=__doc__)
	mode = parser.add_mutually_exclusive_group(required=True)
	mode.add_argument("--dry-run", action="store_true", help="미리보기만")
	mode.add_argument("--apply", action="store_true", help="실 적용")
	mode.add_argument(
		"--verify-only", action="store_true", help="정적 잔재 검증만 실행"
	)
	args = parser.parse_args()

	if args.verify_only:
		return run_static_residue_check()

	# ---- 역할 A: 헤더/cpp 자동 생성 ----
	print(f"[1/5] {CPP_PATH.relative_to(PROJECT_ROOT)} 파싱 중...")
	original_cpp_text = CPP_PATH.read_text(encoding="utf-8")
	original_triplets = extract_triplets_from_cpp(original_cpp_text)
	print(f"  → 삼중쌍 {len(original_triplets)}개 추출")

	if len(original_triplets) != 88:
		print(
			f"[ERROR] 기대 88개와 다릅니다: {len(original_triplets)}개 — 중단",
			file=sys.stderr,
		)
		return 2

	body = parse_addalltags_body(original_cpp_text)
	groups = build_sections(body)
	total_in_groups = sum(len(tags) for _, tags in groups)
	if total_in_groups != len(original_triplets):
		print(
			f"[ERROR] 그룹화 후 카운트 불일치: 원본 {len(original_triplets)}, "
			f"그룹 합 {total_in_groups}",
			file=sys.stderr,
		)
		return 2

	print("[2/5] 새 헤더/cpp 생성 + 무손실 자가 검증")
	new_header_text = render_header(groups)
	new_cpp_text = render_cpp(groups)
	verify_triplets_lossless(original_triplets, new_cpp_text)
	print("  → 88개 삼중쌍 무손실 검증 통과")

	# ---- 역할 B: 소비자 치환 ----
	print("[3/5] 소비자 파일 수집")
	known_tag_names = {t.ident for t in original_triplets}
	consumers = find_consumer_files()
	print(
		f"  → 매칭 51개 - EXCLUDE 2개 = 실사용 {len(consumers)}개"
	)
	if len(consumers) != 49:
		print(
			f"[WARN] 기대 49개와 다릅니다: {len(consumers)}개",
			file=sys.stderr,
		)

	consumer_changes: list[tuple[Path, str, dict]] = []
	for p in consumers:
		original = p.read_text(encoding="utf-8")
		new_text, stats = replace_consumer(original, known_tag_names)
		if new_text != original:
			consumer_changes.append((p, new_text, stats))

	# _Legacy 처리
	print("[4/5] _Legacy include 제거")
	legacy_change: tuple[Path, str, bool] | None = None
	if LEGACY_CPP_PATH.exists():
		legacy_text = LEGACY_CPP_PATH.read_text(encoding="utf-8")
		new_legacy, removed = remove_legacy_unused_include(legacy_text)
		if removed:
			legacy_change = (LEGACY_CPP_PATH, new_legacy, True)
			print(f"  → {LEGACY_CPP_PATH.relative_to(PROJECT_ROOT)} include 라인 1개 제거")

	# 통계 종합
	total_member = sum(s["member_access_replaced"] for _, _, s in consumer_changes)
	total_direct = sum(s["direct_call_replaced"] for _, _, s in consumer_changes)
	total_cache_removed = sum(s["cache_decls_removed"] for _, _, s in consumer_changes)
	total_path_norm = sum(
		s["full_path_include_normalized"] for _, _, s in consumer_changes
	)
	unmatched_direct = [
		x for _, _, s in consumer_changes for x in s["unmatched_direct_calls"]
	]
	unmatched_member = [
		x for _, _, s in consumer_changes for x in s["unmatched_member_access"]
	]

	print()
	print("=" * 60)
	print("자동 변환 통계")
	print("=" * 60)
	print(f"변경 예정 소비자 파일: {len(consumer_changes)}개")
	print(f"캐시 선언 제거       : {total_cache_removed}건")
	print(f"멤버 접근 치환       : {total_member}건")
	print(f"직접 호출 치환       : {total_direct}건")
	print(f"풀 경로 include 정규화: {total_path_norm}건")
	if unmatched_direct:
		print(f"[WARN] 화이트리스트 외 직접 호출: {len(unmatched_direct)}건")
		for x in unmatched_direct[:5]:
			print(f"  - FNaviGameplayTags::Get().{x}")
	if unmatched_member:
		print(f"[INFO] 화이트리스트 외 멤버 접근(다른 변수일 가능성): {len(unmatched_member)}건")
		for x in unmatched_member[:10]:
			print(f"  - {x}")

	# ---- 적용 ----
	if args.dry_run:
		print()
		print("[DRY-RUN] 실 적용은 --apply 사용")
		return 0

	print()
	print("[5/5] 파일 쓰기")

	# 헤더/cpp 교체
	HEADER_PATH.write_text(new_header_text, encoding="utf-8")
	print(f"  ✓ {HEADER_PATH.relative_to(PROJECT_ROOT)}")
	CPP_PATH.write_text(new_cpp_text, encoding="utf-8")
	print(f"  ✓ {CPP_PATH.relative_to(PROJECT_ROOT)}")

	# Proto_NAVI.cpp 교체
	MODULE_CPP_PATH.write_text(PROTO_NAVI_CPP_NEW, encoding="utf-8")
	print(f"  ✓ {MODULE_CPP_PATH.relative_to(PROJECT_ROOT)}")

	# 소비자 적용
	for p, new_text, _ in consumer_changes:
		p.write_text(new_text, encoding="utf-8")
		print(f"  ✓ {p.relative_to(PROJECT_ROOT)}")

	# _Legacy
	if legacy_change is not None:
		p, new_text, _ = legacy_change
		p.write_text(new_text, encoding="utf-8")
		print(f"  ✓ {p.relative_to(PROJECT_ROOT)}")

	print()
	print("[OK] 변환 완료. 다음 단계: Scripts/build.bat 실행")
	return 0


if __name__ == "__main__":
	sys.exit(main())
