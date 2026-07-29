"""
보스(Enemy) 히트리액션 몽타주의 Cancel ANS 시작 시간 일괄 조정 스크립트

사용법:
  python adjust_enemy_hitreaction_cancel_ans.py [--dry-run] [--light-dodge 0.2] [--medium-dodge 0.8]

동작:
  1. MCP를 통해 Enemy HitReaction 몽타주 목록을 검색
  2. Light / Medium 등급별로 Cancel ANS 시작 시간을 조정
  3. ANS 끝 시간은 몽타주 끝까지 유지 (duration = 몽타주길이 - 새시작시간)
  4. --dry-run: 실제 수정 없이 변경 내용만 출력

Cancel ANS 대상: ANS_DodgeCancel, ANS_GuardCancel, ANS_JumpCancel, ANS_MovableCancel, ANS_ComboCancel, ANS_AttackPending
"""

import argparse
import json
import sys
import urllib.request

MCP_URL = "http://localhost:3000"

# ============================================================================
# 등급별 Cancel ANS 시작 시간 기본값 (초)
# ============================================================================
DEFAULT_TIMING = {
    "Light": {
        "ANS_DodgeCancel":   0.2,
        "ANS_GuardCancel":   0.2,
        "ANS_JumpCancel":    0.2,
        "ANS_AttackPending": 0.2,
        "ANS_ComboCancel":   0.2,
        "ANS_MovableCancel": 0.5,
    },
    "Medium": {
        "ANS_DodgeCancel":   0.8,
        "ANS_GuardCancel":   0.8,
        "ANS_JumpCancel":    1.0,
        "ANS_AttackPending": 0.8,
        "ANS_ComboCancel":   1.0,
        "ANS_MovableCancel": 1.2,
    },
}

# 수정 대상 ANS 이름 목록
TARGET_ANS_NAMES = {
    "ANS_DodgeCancel",
    "ANS_GuardCancel",
    "ANS_JumpCancel",
    "ANS_MovableCancel",
    "ANS_ComboCancel",
    "ANS_AttackPending",
}


def mcp_call(tool, params):
    """MCP 툴 호출"""
    url = f"{MCP_URL}/mcp/tool/{tool}"
    data = json.dumps(params).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"  [ERROR] MCP 호출 실패: {e}", file=sys.stderr)
        return None


def search_montages(keyword, offset=0, limit=50):
    """Enemy 히트리액션 몽타주 검색"""
    result = mcp_call("asset_search", {
        "search_term": keyword,
        "class_filter": "AnimMontage",
        "offset": offset,
        "limit": limit,
    })
    if not result or not result.get("success"):
        return [], False
    data = result["data"]
    return data.get("assets", []), data.get("hasMore", False)


def get_montage_info(montage_path):
    """몽타주 노티파이 정보 조회"""
    result = mcp_call("montage_modify", {
        "operation": "get_info",
        "montage_path": montage_path,
    })
    if not result or not result.get("success"):
        return None
    return result["data"]


def classify_montage(name):
    """몽타주 이름에서 등급 분류 (Light / Medium / Heavy)"""
    name_lower = name.lower()
    if "_light_" in name_lower:
        return "Light"
    elif "_medium_" in name_lower:
        return "Medium"
    elif "_heavy_" in name_lower or "_death_" in name_lower:
        return "Heavy"
    return None


def adjust_notify(montage_path, notify_index, new_trigger_time, new_duration, dry_run=False):
    """노티파이 시작 시간/길이 수정 (move_notify 또는 set_notify_properties 사용)"""
    if dry_run:
        return True

    # montage_modify의 set_notify_properties로 trigger_time과 duration 수정
    result = mcp_call("montage_modify", {
        "operation": "set_notify_properties",
        "montage_path": montage_path,
        "index": notify_index,
        "properties": {
            "trigger_time": new_trigger_time,
            "duration": new_duration,
        },
    })
    if result and result.get("success"):
        return True

    # fallback: trigger_time만 따로 시도
    result = mcp_call("montage_modify", {
        "operation": "move_notify",
        "montage_path": montage_path,
        "index": notify_index,
        "trigger_time": new_trigger_time,
        "duration": new_duration,
    })
    return result and result.get("success")


def save_montage(montage_path):
    """몽타주 저장"""
    result = mcp_call("montage_modify", {
        "operation": "save",
        "montage_path": montage_path,
    })
    return result and result.get("success")


def process_montage(asset, timing_config, dry_run=False):
    """단일 몽타주 처리"""
    name = asset["name"]
    path = asset["path"].split(".")[0]  # .AssetName 제거
    grade = classify_montage(name)

    if not grade or grade not in timing_config:
        return 0

    info = get_montage_info(path)
    if not info:
        print(f"  [SKIP] 정보 조회 실패: {name}")
        return 0

    notifies = info.get("notifies", [])
    montage_length = info.get("length", 0) or info.get("sequence_length", 0)
    if montage_length <= 0:
        # length가 0이면 마지막 노티파이 끝 시간으로 추정
        for n in notifies:
            end = n.get("trigger_time", 0) + n.get("duration", 0)
            if end > montage_length:
                montage_length = end

    if montage_length <= 0:
        print(f"  [SKIP] 몽타주 길이 0: {name}")
        return 0

    grade_timing = timing_config[grade]
    changes = 0

    for n in notifies:
        ans_name = n.get("name", "")
        if ans_name not in TARGET_ANS_NAMES:
            continue
        if ans_name not in grade_timing:
            continue

        current_start = n.get("trigger_time", 0)
        notify_index = n.get("index", -1)
        new_start = grade_timing[ans_name]

        # 새 시작 시간이 현재와 같으면 스킵
        if abs(current_start - new_start) < 0.001:
            continue

        # 끝 시간은 몽타주 끝까지 유지
        new_duration = montage_length - new_start
        if new_duration <= 0:
            print(f"  [WARN] {ans_name}: 새 시작({new_start:.3f})이 몽타주 길이({montage_length:.3f})를 초과")
            continue

        action = "DRY-RUN" if dry_run else "MODIFY"
        print(f"  [{action}] {ans_name}: start {current_start:.3f} -> {new_start:.3f} (dur: {new_duration:.3f})")

        if not dry_run:
            success = adjust_notify(path, notify_index, new_start, new_duration, dry_run)
            if not success:
                print(f"  [ERROR] {ans_name} 수정 실패")
                continue

        changes += 1

    if changes > 0 and not dry_run:
        if save_montage(path):
            print(f"  [SAVED] {name}")
        else:
            print(f"  [WARN] 저장 실패: {name}")

    return changes


def main():
    parser = argparse.ArgumentParser(description="보스 히트리액션 Cancel ANS 시간 일괄 조정")
    parser.add_argument("--dry-run", action="store_true", help="실제 수정 없이 변경 내용만 출력")
    parser.add_argument("--light-cancel", type=float, default=None, help="Light 등급 Cancel ANS 시작 시간 (일괄)")
    parser.add_argument("--medium-cancel", type=float, default=None, help="Medium 등급 Cancel ANS 시작 시간 (일괄)")
    parser.add_argument("--movable-offset", type=float, default=0.3, help="MovableCancel은 다른 Cancel보다 이만큼 뒤에 배치 (기본 0.3초)")
    args = parser.parse_args()

    # 타이밍 설정 구성
    timing = json.loads(json.dumps(DEFAULT_TIMING))  # deep copy

    if args.light_cancel is not None:
        for key in timing["Light"]:
            timing["Light"][key] = args.light_cancel
        timing["Light"]["ANS_MovableCancel"] = args.light_cancel + args.movable_offset

    if args.medium_cancel is not None:
        for key in timing["Medium"]:
            timing["Medium"][key] = args.medium_cancel
        timing["Medium"]["ANS_MovableCancel"] = args.medium_cancel + args.movable_offset

    print("=== Cancel ANS 타이밍 설정 ===")
    for grade, t in timing.items():
        print(f"\n[{grade}]")
        for ans_name, val in t.items():
            print(f"  {ans_name}: {val:.3f}s")

    print(f"\n{'=' * 50}")
    print(f"모드: {'DRY-RUN (미수정)' if args.dry_run else '실제 수정'}")
    print(f"{'=' * 50}\n")

    # 몽타주 검색 (페이징)
    all_montages = []
    offset = 0
    while True:
        montages, has_more = search_montages("AM_Enemy_HitReaction", offset=offset, limit=50)
        all_montages.extend(montages)
        if not has_more:
            break
        offset += 50

    print(f"검색된 Enemy 히트리액션 몽타주: {len(all_montages)}개\n")

    total_changes = 0
    for asset in all_montages:
        grade = classify_montage(asset["name"])
        if not grade or grade not in timing:
            continue

        print(f"\n--- [{grade}] {asset['name']} ---")
        changes = process_montage(asset, timing, dry_run=args.dry_run)
        total_changes += changes

    print(f"\n{'=' * 50}")
    print(f"총 변경: {total_changes}건")
    if args.dry_run:
        print("(DRY-RUN 모드 — 실제 수정되지 않았습니다)")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
