# -*- coding: utf-8 -*-
"""
ANS_FacingWarping 자동 배치 스크립트
UE5 에디터 Python 콘솔에서 실행:
  py "C:/UE5/Proto_NAVI/Proto_NAVI/.claude/scripts/add_facing_warping_to_montages.py"

동작:
  - Normal/ 및 Air/ 폴더의 모든 공격 몽타주에 ANS_FacingWarping 배치
  - 기존 노티파이 트랙 중 가장 하위에 새 트랙 생성
  - 0 ~ 0.1초 구간에 배치 (비율 기반)
  - 이미 ANS_FacingWarping이 있으면 업데이트
  - NaviEditorMontageUtils 사용 (batch_add_hit_reaction_ans.py와 동일 패턴)
"""
import unreal

# ============================================================
# 설정
# ============================================================

MONTAGE_SEARCH_PATHS = [
    '/Game/Animation/AnimationMontage/Normal',
    '/Game/Animation/AnimationMontage/Air',
]

# ANS 구간 (초)
DURATION = 0.5

# ANS 클래스 경로
ANS_CLASS_NAME = 'ANS_FacingWarping'
ANS_CLASS_PATH = f'/Script/Proto_NAVI.{ANS_CLASS_NAME}'

# ============================================================
# 실행
# ============================================================

def time_to_ratio(time_value, montage_length):
    """시간(초)을 비율(0.0~1.0)로 변환한다."""
    if montage_length <= 0.0:
        return 0.0
    return min(max(time_value / montage_length, 0.0), 1.0)


def run():
    # ANS 클래스 로드
    ans_class = unreal.load_class(None, ANS_CLASS_PATH)
    if ans_class is None:
        unreal.log_error(f'ANS 클래스 로드 실패: {ANS_CLASS_PATH}')
        return

    success_count = 0
    fail_count = 0
    skip_count = 0

    for search_path in MONTAGE_SEARCH_PATHS:
        asset_paths = unreal.EditorAssetLibrary.list_assets(search_path, recursive=False, include_folder=False)

        montages = []
        for asset_path in asset_paths:
            # Backup 폴더 제외
            if '/Backup/' in asset_path:
                continue
            asset = unreal.EditorAssetLibrary.load_asset(asset_path)
            if isinstance(asset, unreal.AnimMontage):
                montages.append(asset)

        unreal.log(f'=== {search_path}: 몽타주 {len(montages)}개 발견 ===')

        for montage in montages:
            name = montage.get_name()
            montage_length = montage.get_play_length()

            if montage_length <= 0.0:
                unreal.log_warning(f'  스킵 (길이 0): {name}')
                skip_count += 1
                continue

            # 시간 → 비율 변환
            start_ratio = time_to_ratio(0.0, montage_length)
            end_ratio = time_to_ratio(DURATION, montage_length)

            if start_ratio >= end_ratio:
                unreal.log_warning(f'  스킵 (구간 무효): {name}')
                skip_count += 1
                continue

            # 기존 노티파이의 최대 트랙 인덱스 조회 (ANS_FacingWarping 제외)
            max_existing_track = unreal.NaviEditorMontageUtils.get_max_notify_track_index(
                montage, [ans_class]
            )
            target_track = max_existing_track + 1

            # ANS 배치 (이미 있으면 업데이트)
            result = unreal.NaviEditorMontageUtils.add_or_update_notify_state(
                montage, ans_class, start_ratio, end_ratio, target_track
            )

            if result:
                unreal.EditorAssetLibrary.save_asset(montage.get_path_name())
                unreal.log(f'  [완료] {name} — 트랙 {target_track}, 0~{DURATION}초')
                success_count += 1
            else:
                unreal.log_warning(f'  [실패] {name}')
                fail_count += 1

    unreal.log(f'=== 결과: 성공={success_count}, 실패={fail_count}, 스킵={skip_count} ===')


run()
