# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import math
import os
from pathlib import Path


MOTION_ANALYSIS_JSON = os.environ.get("NAVI_MOTION_ANALYSIS_JSON")
POSE_DATABASE_DIR = os.environ.get("NAVI_POSE_DATABASE_DIR")
OUTPUT_DIR = os.environ.get("NAVI_POSE_PLACEMENT_OUTPUT_DIR")


def load_json(path: str | Path) -> dict:
	with open(path, "r", encoding="utf-8") as json_file:
		return json.load(json_file)


def write_json(path: str | Path, payload: dict) -> None:
	output_path = Path(path)
	output_path.parent.mkdir(parents=True, exist_ok=True)
	with output_path.open("w", encoding="utf-8") as output_file:
		json.dump(payload, output_file, indent=2, ensure_ascii=False)
		output_file.write("\n")


def parse_candidate(path: Path) -> dict:
	stem = path.stem
	tokens = stem.split("_")
	direction_family = "unknown"
	move_direction = "unknown"
	turn_direction = "none"
	role = "unknown"
	foot = "none"

	if stem.startswith("diagonal_forward_left"):
		direction_family = "diagonal"
		move_direction = "forward_left"
	elif stem.startswith("diagonal_forward_right"):
		direction_family = "diagonal"
		move_direction = "forward_right"
	elif stem.startswith("diagonal_back_left"):
		direction_family = "diagonal"
		move_direction = "back_left"
	elif stem.startswith("diagonal_back_right"):
		direction_family = "diagonal"
		move_direction = "back_right"
	elif stem.startswith("forward_walk"):
		direction_family = "forward"
		move_direction = "forward"
	elif stem.startswith("left_turn"):
		direction_family = "turn"
		turn_direction = "left"
	elif stem.startswith("right_turn"):
		direction_family = "turn"
		turn_direction = "right"
	elif stem.startswith("back_turn"):
		direction_family = "turn"
		turn_direction = "back"

	if "left_forward_contact" in stem or "left_rear_contact" in stem or "left_contact" in stem:
		role = "contact"
		foot = "left"
	elif "right_forward_contact" in stem or "right_rear_contact" in stem or "right_contact" in stem:
		role = "contact"
		foot = "right"
	elif "left_foot_swing" in stem:
		role = "swing"
		foot = "left"
	elif "right_foot_swing" in stem:
		role = "swing"
		foot = "right"
	elif "passing_position" in stem or stem.endswith("_passing"):
		role = "passing"
	elif "contact" in stem:
		role = "contact"
	elif "weight_shift" in stem:
		role = "weight_shift"
	elif "settle" in stem:
		role = "settle"
	elif "transition" in stem or "entry" in stem:
		role = "transition"
	elif "trailing_push" in stem:
		role = "toe_off"
	elif "brace" in stem:
		role = "brace"

	if foot == "none":
		if "_left_" in stem or stem.startswith("left_"):
			foot = "left"
		elif "_right_" in stem or stem.startswith("right_"):
			foot = "right"

	return {
		"poseId": stem,
		"path": str(path).replace("\\", "/"),
		"tokens": tokens,
		"directionFamily": direction_family,
		"moveDirection": move_direction,
		"turnDirection": turn_direction,
		"role": role,
		"foot": foot,
	}


def load_candidates(pose_database_dir: str | Path) -> list[dict]:
	root = Path(pose_database_dir)
	if not root.exists():
		raise FileNotFoundError(f"PoseDatabase folder not found: {root}")
	return [parse_candidate(path) for path in sorted(root.glob("*.casc"))]


def normalize_angle(angle: float) -> float:
	while angle > 180.0:
		angle -= 360.0
	while angle < -180.0:
		angle += 360.0
	return angle


def infer_turn_direction(summary: dict) -> str:
	net_yaw = float(summary.get("netYawDeg", 0.0))
	if net_yaw < -20.0:
		return "left"
	if net_yaw > 20.0:
		return "right"
	return "none"


def get_segment_for_frame(segments: list[dict], frame: int) -> dict:
	for segment in segments:
		if int(segment["startFrame"]) <= frame <= int(segment["endFrame"]):
			return segment
	return segments[-1] if segments else {"direction": "unknown", "index": -1}


def infer_frame_role(frame: int, metadata: dict) -> dict:
	foot_events = metadata["footPhaseEvents"]
	for side, events in foot_events.items():
		if frame in events.get("contactCenterFrames", []):
			return {"role": "contact", "foot": side, "event": f"{side}_contact_center"}
		if frame in events.get("contactStartFrames", []):
			return {"role": "contact", "foot": side, "event": f"{side}_contact_start"}
		if frame in events.get("toeOffCandidateFrames", []):
			return {"role": "toe_off", "foot": side, "event": f"{side}_toe_off"}
		if frame in events.get("passingCandidateFrames", []):
			return {"role": "passing", "foot": side, "event": f"{side}_passing"}
	return {"role": "transition", "foot": "none", "event": "trajectory_key"}


def score_candidate(candidate: dict, target: dict, summary: dict) -> tuple[int, list[str]]:
	score = 0
	reasons = []
	target_role = target["role"]
	target_foot = target["foot"]
	segment_direction = target["segmentDirection"]
	turn_direction = target["turnDirection"]
	direction_mode = summary.get("directionMode", "unknown")

	if direction_mode == "curve" and candidate["directionFamily"] == "turn":
		score += 35
		reasons.append("curve motion prefers turn pose family")
	if turn_direction != "none" and candidate["turnDirection"] == turn_direction:
		score += 55
		reasons.append(f"turn direction matches {turn_direction}")
	elif turn_direction != "none" and candidate["turnDirection"] != "none":
		score -= 25
		reasons.append("turn direction mismatch")

	if candidate["role"] == target_role:
		score += 45
		reasons.append(f"role matches {target_role}")
	elif target_role == "toe_off" and candidate["role"] in ("toe_off", "swing"):
		score += 20
		reasons.append("toe off can use trailing push or swing pose")
	elif target_role == "transition" and candidate["role"] in ("transition", "brace", "settle"):
		score += 15
		reasons.append("transition-compatible role")
	elif target_role == "passing" and candidate["role"] == "swing":
		score += 10
		reasons.append("swing can approximate passing")
	elif target_role == "contact":
		score -= 35
		reasons.append(f"contact frame rejects {candidate['role']}")

	if target_foot != "none" and candidate["foot"] == target_foot:
		score += 25
		reasons.append(f"foot matches {target_foot}")
	elif target_foot != "none" and candidate["foot"] != "none":
		score -= 10
		reasons.append("foot mismatch")

	if candidate["moveDirection"] == segment_direction:
		score += 20
		reasons.append(f"segment direction matches {segment_direction}")
	elif candidate["moveDirection"] != "unknown" and segment_direction in candidate["moveDirection"]:
		score += 8
		reasons.append("segment direction partially matches")

	if "walk" in candidate["poseId"] and summary.get("motionType") == "walk":
		score += 10
		reasons.append("walk speed family")

	return score, reasons


def build_placement_plan(analysis: dict, candidates: list[dict]) -> dict:
	summary = analysis["summary"]
	metadata = analysis["poseSelectionMetadata"]
	segments = metadata["trajectorySegments"]
	turn_direction = infer_turn_direction(summary)
	placements = []

	for frame in metadata["keyFrameCandidates"]:
		frame = int(frame)
		segment = get_segment_for_frame(segments, frame)
		role = infer_frame_role(frame, metadata)
		target = {
			"frame": frame,
			"role": role["role"],
			"foot": role["foot"],
			"event": role["event"],
			"segmentIndex": segment.get("index", -1),
			"segmentDirection": segment.get("direction", "unknown"),
			"turnDirection": turn_direction,
		}
		scored = []
		for candidate in candidates:
			score, reasons = score_candidate(candidate, target, summary)
			scored.append((score, candidate, reasons))
		scored.sort(key=lambda item: item[0], reverse=True)
		best_score, best_candidate, reasons = scored[0]
		placements.append({
			"frame": frame,
			"target": target,
			"poseId": best_candidate["poseId"],
			"posePath": best_candidate["path"],
			"score": best_score,
			"reasons": reasons,
			"topCandidates": [
				{
					"poseId": candidate["poseId"],
					"score": score,
					"role": candidate["role"],
					"foot": candidate["foot"],
					"moveDirection": candidate["moveDirection"],
					"turnDirection": candidate["turnDirection"],
				}
				for score, candidate, _ in scored[:3]
			],
		})

	return {
		"schemaVersion": 1,
		"sourceMotionAnalysis": analysis.get("sourceAssetPath"),
		"sourceMotionAnalysisJson": MOTION_ANALYSIS_JSON,
		"poseDatabaseDir": str(POSE_DATABASE_DIR).replace("\\", "/"),
		"summary": {
			"motionType": summary.get("motionType"),
			"directionMode": summary.get("directionMode"),
			"netYawDeg": summary.get("netYawDeg"),
			"turnDirection": turn_direction,
			"keyFrameCount": len(metadata["keyFrameCandidates"]),
			"candidateCount": len(candidates),
		},
		"candidateIndex": candidates,
		"placements": placements,
	}


def main() -> str:
	if not MOTION_ANALYSIS_JSON:
		raise RuntimeError("NAVI_MOTION_ANALYSIS_JSON is required")
	if not POSE_DATABASE_DIR:
		raise RuntimeError("NAVI_POSE_DATABASE_DIR is required")
	analysis = load_json(MOTION_ANALYSIS_JSON)
	candidates = load_candidates(POSE_DATABASE_DIR)
	payload = build_placement_plan(analysis, candidates)
	asset_name = analysis.get("assetName") or Path(MOTION_ANALYSIS_JSON).stem.replace(".motion-analysis", "")
	output_dir = Path(OUTPUT_DIR) if OUTPUT_DIR else Path(MOTION_ANALYSIS_JSON).parent
	output_path = output_dir / f"{asset_name}.pose-placement-plan.json"
	write_json(output_path, payload)
	print(str(output_path))
	return str(output_path)


if __name__ == "__main__":
	main()
