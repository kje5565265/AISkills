# -*- coding: utf-8 -*-
"""Sub-cycle bank schema 로더와 nearest-neighbor 검색기.

§9.5 의 1차 prototype 검색은 category 가 같은 후보 중
curvature / stride / turn bucket 거리 합이 가장 작은 bank 를 선택한다.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
from typing import Iterable


REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_BANK_DIR = REPO_ROOT / "docs" / "animation" / "locomotion-sub-cycle-bank"


@dataclass(frozen=True)
class SubcycleKey:
    category: str
    curvature_bucket: str
    stride_bucket: str
    turn_bucket: str


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as json_file:
        return json.load(json_file)


def _require_string(payload: dict, key: str, label: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label}.{key} 는 비어있지 않은 문자열이어야 합니다")
    return value


def _require_number(payload: dict, key: str, label: str) -> float:
    value = payload.get(key)
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label}.{key} 는 숫자여야 합니다")
    return float(value)


def validate_subcycle_schema(payload: dict, source_path: Path | None = None) -> None:
    label = str(source_path) if source_path else payload.get("subcycle_id", "<subcycle>")
    _require_string(payload, "subcycle_id", label)
    category = _require_string(payload, "category", label)
    if category not in ("walk", "run"):
        raise ValueError(f"{label}.category 는 walk 또는 run 이어야 합니다: {category!r}")

    metadata = payload.get("metadata")
    if not isinstance(metadata, dict):
        raise ValueError(f"{label}.metadata 누락")
    for key in ("curvature_bucket", "stride_bucket", "turn_bucket"):
        _require_string(metadata, key, f"{label}.metadata")
    _require_number(metadata, "frame_count", f"{label}.metadata")

    phases = payload.get("phases")
    if not isinstance(phases, dict):
        raise ValueError(f"{label}.phases 누락")
    bones = payload.get("bones")
    if not isinstance(bones, dict) or not bones:
        raise ValueError(f"{label}.bones 는 비어있지 않은 object 여야 합니다")

    for bone_name, frame_keys in bones.items():
        if not isinstance(bone_name, str) or not bone_name:
            raise ValueError(f"{label}.bones 에 비정상 bone 이름이 있습니다")
        if not isinstance(frame_keys, list) or not frame_keys:
            raise ValueError(f"{label}.bones.{bone_name} 는 비어있지 않은 list 여야 합니다")
        for index, frame_key in enumerate(frame_keys):
            if not isinstance(frame_key, dict):
                raise ValueError(f"{label}.bones.{bone_name}[{index}] 는 object 여야 합니다")
            if not isinstance(frame_key.get("frame"), int) or isinstance(frame_key.get("frame"), bool):
                raise ValueError(f"{label}.bones.{bone_name}[{index}].frame 은 int 여야 합니다")
            for transform_key in ("local_position", "local_rotation"):
                values = frame_key.get(transform_key)
                expected_len = 3 if transform_key == "local_position" else 4
                if not isinstance(values, list) or len(values) != expected_len:
                    raise ValueError(
                        f"{label}.bones.{bone_name}[{index}].{transform_key} 길이가 {expected_len} 이어야 합니다"
                    )
                for value in values:
                    if not isinstance(value, (int, float)) or isinstance(value, bool):
                        raise ValueError(
                            f"{label}.bones.{bone_name}[{index}].{transform_key} 는 숫자 list 여야 합니다"
                        )


def key_from_payload(payload: dict) -> SubcycleKey:
    metadata = payload["metadata"]
    return SubcycleKey(
        category=str(payload["category"]),
        curvature_bucket=str(metadata["curvature_bucket"]),
        stride_bucket=str(metadata["stride_bucket"]),
        turn_bucket=str(metadata["turn_bucket"]),
    )


def build_bank_index(payloads: Iterable[dict]) -> dict[SubcycleKey, dict]:
    bank = {}
    for payload in payloads:
        validate_subcycle_schema(payload)
        key = key_from_payload(payload)
        if key in bank:
            raise ValueError(f"중복 sub-cycle bank key: {key}")
        bank[key] = payload
    return bank


def load_bank_files(paths: Iterable[Path]) -> dict[SubcycleKey, dict]:
    payloads = []
    for path in paths:
        payload = load_json(path)
        validate_subcycle_schema(payload, path)
        payloads.append(payload)
    return build_bank_index(payloads)


def load_bank_directory(bank_dir: Path = DEFAULT_BANK_DIR) -> dict[SubcycleKey, dict]:
    if not bank_dir.exists():
        return {}
    return load_bank_files(sorted(bank_dir.glob("*.json")))


def _curvature_value(bucket: str) -> float:
    normalized = bucket.lower()
    if normalized in ("straight", "line", "rinf", "inf", "none"):
        return 0.0
    match = re.search(r"r(\d+(?:\.\d+)?)", normalized)
    if match:
        radius = float(match.group(1))
        if radius <= 0.0:
            return 1.0e6
        return 1.0 / radius
    return 1.0e5


def _stride_value(bucket: str) -> float:
    normalized = bucket.lower()
    match = re.search(r"stride(\d+(?:\.\d+)?)", normalized)
    if not match:
        return math.inf
    raw_value = float(match.group(1))
    if raw_value > 10.0:
        return raw_value / 100.0
    return raw_value


def _turn_value(bucket: str) -> float:
    normalized = bucket.lower()
    match = re.search(r"turn(-?\d+(?:\.\d+)?)", normalized)
    if not match:
        return math.inf
    return float(match.group(1))


def bucket_distance(actual: str, desired: str, dimension: str) -> float:
    if actual == desired:
        return 0.0
    if dimension == "curvature":
        actual_value = _curvature_value(actual)
        desired_value = _curvature_value(desired)
        return abs(actual_value - desired_value) * 10.0
    if dimension == "stride":
        actual_value = _stride_value(actual)
        desired_value = _stride_value(desired)
        if not math.isfinite(actual_value) or not math.isfinite(desired_value):
            return 1000.0
        return abs(actual_value - desired_value)
    if dimension == "turn":
        actual_value = _turn_value(actual)
        desired_value = _turn_value(desired)
        if not math.isfinite(actual_value) or not math.isfinite(desired_value):
            return 1000.0
        return abs(actual_value - desired_value) / 90.0
    raise ValueError(f"알 수 없는 bucket dimension: {dimension}")


def _coerce_key(key: SubcycleKey | tuple[str, str, str, str]) -> SubcycleKey:
    if isinstance(key, SubcycleKey):
        return key
    if isinstance(key, tuple) and len(key) == 4:
        return SubcycleKey(*key)
    raise TypeError(f"sub-cycle key 형식이 올바르지 않습니다: {key!r}")


def search_subcycle(
    bank: dict[SubcycleKey | tuple[str, str, str, str], dict],
    category: str,
    curvature_bucket: str,
    stride_bucket: str,
    turn_bucket: str,
) -> dict:
    """가장 가까운 sub-cycle bank 를 선택한다."""
    normalized_bank = {_coerce_key(key): value for key, value in bank.items()}
    query = SubcycleKey(category, curvature_bucket, stride_bucket, turn_bucket)
    if query in normalized_bank:
        return normalized_bank[query]

    candidates = [
        (key, value)
        for key, value in normalized_bank.items()
        if key.category == category
    ]
    if not candidates:
        raise KeyError(f"카테고리 '{category}' 에 sub-cycle bank 없음")

    def distance(item: tuple[SubcycleKey, dict]) -> float:
        key, _payload = item
        return (
            bucket_distance(key.curvature_bucket, curvature_bucket, "curvature")
            + bucket_distance(key.stride_bucket, stride_bucket, "stride")
            + bucket_distance(key.turn_bucket, turn_bucket, "turn")
        )

    best_key, best_payload = min(candidates, key=distance)
    best_payload = dict(best_payload)
    best_payload["_search"] = {
        "exact": False,
        "query": query.__dict__,
        "selected": best_key.__dict__,
        "distance": round(distance((best_key, best_payload)), 6),
    }
    return best_payload


class SubcycleBank:
    def __init__(self, bank: dict[SubcycleKey, dict]):
        self._bank = dict(bank)

    @classmethod
    def from_directory(cls, bank_dir: Path = DEFAULT_BANK_DIR) -> "SubcycleBank":
        return cls(load_bank_directory(bank_dir))

    @classmethod
    def from_files(cls, paths: Iterable[Path]) -> "SubcycleBank":
        return cls(load_bank_files(paths))

    def __len__(self) -> int:
        return len(self._bank)

    def search(self, category: str, curvature_bucket: str, stride_bucket: str, turn_bucket: str) -> dict:
        return search_subcycle(self._bank, category, curvature_bucket, stride_bucket, turn_bucket)


def main() -> int:
    parser = argparse.ArgumentParser(description="locomotion sub-cycle bank 검색")
    parser.add_argument("--bank-dir", default=str(DEFAULT_BANK_DIR))
    parser.add_argument("--category", required=True, choices=("walk", "run"))
    parser.add_argument("--curvature", default="straight")
    parser.add_argument("--stride", required=True)
    parser.add_argument("--turn", default="turn0")
    args = parser.parse_args()

    bank = SubcycleBank.from_directory(Path(args.bank_dir))
    selected = bank.search(args.category, args.curvature, args.stride, args.turn)
    print(json.dumps({
        "subcycle_id": selected.get("subcycle_id"),
        "category": selected.get("category"),
        "metadata": selected.get("metadata"),
        "search": selected.get("_search", {"exact": True}),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
