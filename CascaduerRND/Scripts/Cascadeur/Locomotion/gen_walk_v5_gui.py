# -*- coding: utf-8 -*-
# 연속 걷기 빌드 코어 (S02 2단계, E8 문법 포인트클라우드판). runner = run_fwd_88pct.py(동일 폴더).
# 출처: Proto_NAVI_UE58\Scripts\AnimationPipeline\Cascadeur\Automation\Local\gen_walk_v5_gui.py
#       (2026-06-28 AnimAutomation 이식 = 위치 유실 방지. 솔루션 레지스트리 S02 등재).
# 생성기 v5. 포인트 클라우드 전신 키 — 본 키 폐기.
#       근거: Cascadeur 권위 채널 = 포인트 (autoposing 이 포인트에서 몸 재구성 — v0.9 손 핀 /
#       v4 무릎 전후 반전 실측). 미러 = 위치 x반전 + L/R 이름 swap = 기하 자명 (쿼터니언 무관).
#       키 = idle 클라우드 → R콘택트 클라우드(f31) → L콘택트(미러 클라우드) → ... → idle 클라우드.
#       전신 키 (E12) + 포인트 단일 채널 (rig_not_a_dag 안전, v3i 커밋 생존 실측). COM/본 키 없음.
#       발자국 산수 = v4 동일 (균등 Δ = f31 stance, 플랜트 발 불변 앵커).
#       단일 출처: docs/dev-plans/2026-06-10-cascadeur-autophysics-ai-locomotion-pipeline.md
import hashlib
import os
import shutil
import traceback

import csc
import numpy as np
import pycsc

INPUT = os.environ.get("NAVI_INPUT", r"D:\CascadeurTest\Ho_FrontWalk.casc")
OUTPUT = os.environ.get("NAVI_OUT", r"D:\CascadeurTest\Ho_GenWalk_v5a.casc")
LOG = os.environ.get("NAVI_LOG", r"D:\Github\Proto_NAVI\Proto_NAVI\NaviLog\cascadeur_v5a.txt")
SRC_FRAME = int(os.environ.get("NAVI_SRC_FRAME", "31"))    # 건전 R콘택트
IDLE_FRAME = int(os.environ.get("NAVI_IDLE_FRAME", "0"))
T_STEP = int(os.environ.get("NAVI_T_STEP", "30"))
N_STEPS = int(os.environ.get("NAVI_N_STEPS", "6"))
T_END = int(os.environ.get("NAVI_T_END", "24"))
SETTLE = 8

# 보간 AI 대상 (하체 계열 포인트), 그 외 Classic — E8 레시피의 포인트판
LOWER_TOKENS = ("foot_", "ball_", "calf_", "thigh_", "pelvis_")

# L콘택트 합성 모드: HOLD = 다리 (calf/foot/ball) 만 미러, 골반·상체·팔·칼 = 원본 스탠스 유지
#   (칼 든 보행 기준점 — 사용자 결정 2026-06-11: "골반과 상체가 일정 각도 회전된 상태를 기준점으로
#    하고, 그 상태에서 블렌딩 된듯이 다리가 스윙") / MIRROR = 전체 미러 (구 v5a, 뒤뚱거림)
TORSO_MODE = os.environ.get("NAVI_TORSO", "HOLD").upper()
LEG_TOKENS = ("calf_", "foot_", "ball_")

# 팔 모드: FK = Classic+FK (어깨 따라 고정) / AI = 네트워크 팔 스윙 생성 (다리와 동일 조건화)
# 그래프트 (위치 매 frame 핀) 는 꼭두각시 결함으로 폐기 — 2026-06-11 밤 사용자 판정
ARM_FK = os.environ.get("NAVI_ARM_FK", "1") == "1"
ARM_AI = os.environ.get("NAVI_ARM_AI", "0") == "1"
ARM_TOKENS = ("hand_", "lowerarm_", "upperarm_", "Weapon_")

# L콘택트 키 생략 모드 (사용자 제안 2026-06-11 밤): R콘택트만 키잉, L 자리는 비워서
# 네트워크 자동 생성에 위임 — E8 성공 문법 (같은 쪽 콘택트 1 cycle 간격) 의 클라우드판.
# L포즈 = 양쪽 R 실포즈에 조건화된 물리/AI 생성물 → 미러 합성 폐기 경로
SKIP_L = os.environ.get("NAVI_SKIP_L", "0") == "1"
# SKIP_R (2026-06-28): SKIP_L 대칭. 홀수 i(R 자리) 키를 비워 R발 자동생성(짧게 착지).
# 전투 stance 우블레이드(R hip 뒤 → R-step 짧음, R<L)용: 자동-짧음 + blade 방향이 일치.
# 첫 콘택트 i==1(앵커)은 유지 — SKIP_L이 i==1 R 앵커를 유지하는 것과 대칭.
SKIP_R = os.environ.get("NAVI_SKIP_R", "0") == "1"

# 리드 발 선택 (2026-06-15): R (기본, 기존 동작) / L. 칼 자세 FL 같은 L-지지 방향은 깨끗한 콘택트가
# 전부 L 접지라 R 앵커(기존)가 passing(발 겹침) 포즈를 잡음 → L 리드로 L발을 격자에 앵커.
# SCHED 경로에만 적용 (front_s 에 앵커할 발 = L). 기본 R 이면 기존과 완전 동일.
LEAD_L = os.environ.get("NAVI_LEAD", "R").upper() == "L"

# R콘택트 키의 상반신을 start (idle) 포즈 상반신으로 교체 (pelvis 상대 이식) — 사용자 지시 2026-06-11 밤.
# 칼 스탠스 기준점 (μ) 상반신을 키에 직접 박음. 하체·골반·thigh 는 콘택트 포즈 유지
UPPER_FROM_IDLE = os.environ.get("NAVI_UPPER_FROM_IDLE", "0") == "1"

# 이동 방향 벡터 일반화 (8방향 양산): θ=0 전방(+z), 90=+x 측. 발자국 산수는 d̂ 투영 스칼라로
# 수행 — θ=0 이면 기존 z-스칼라 수식과 동일 (회귀 보장)
import math as _math
DIR_DEG = float(os.environ.get("NAVI_DIR_DEG", "0") or 0)
DIR_X = _math.sin(_math.radians(DIR_DEG))
DIR_Z = _math.cos(_math.radians(DIR_DEG))
# 진행축 수직(perp) — 발 레인 분리 강제용. +perp 로 이동 시 lat 좌표 증가.
PERP_X = _math.cos(_math.radians(DIR_DEG))
PERP_Z = -_math.sin(_math.radians(DIR_DEG))
# 발 레인 분리 (2026-06-15): 다리(calf/foot/ball) 포인트를 좌우 레인으로 강제 분리 (cm).
# L 다리 → +perp(좌측 레인), R 다리 → -perp(우측 레인). FL 처럼 대각에서 양 발 레인이 붕괴해
# 종아리 메쉬 교차하는 것 차단. 0 = 기존 동작 불변. lat 밴드 비겹침(probe_lane_separation) 게이트로 판정.
LANE_WIDEN = float(os.environ.get("NAVI_LANE_WIDEN", "0") or 0)

# 발자국 간격 오버라이드 (cm) — 0 이면 포즈 stance 그대로. 네트워크 선호 stance (~73) 와
# 그리드의 7cm 부정합 해소용 (v7a 실측: L 착지 -7.1/-7.4cm 일관)
DELTA_OVR = float(os.environ.get("NAVI_DELTA", "0") or 0)

# 첫 발자국 앵커 = trailing 발의 "원래 플랜트 z" (소스 좌표). 콘택트 순간 trailing 발이
# 이미 토오프 롤로 전진해 있으면 fl_c (롤 위치) 가 아니라 플랜트 지점으로 앵커해야 정확
BACK_PLANT = os.environ.get("NAVI_BACK_PLANT", "")

# 캡처 무결성 게이트 기준값 — JSON {"포인트명": [축, 기준값]}. 미지정 시 기본 소스 (Ho_FrontWalk f31) 용
import json as _json
_canon_env = os.environ.get("NAVI_CANON", "")
CANON_OVR = _json.loads(_canon_env) if _canon_env else None

# 방향별 교대 spacing (cm) — JSON "[L자리(follow), R자리(stance)]". 측면 리드-팔로우 비대칭 격자:
# L착지 = 직전 R + follow / 다음 R = L + stance (8방향 설계 합의의 방향별 상수 Δ_θ/롤상수_θ 구현).
# 빈 값 = 균등 spacing (전방 θ=0 회귀 동일성 보장)
_pair_env = os.environ.get("NAVI_SPACING_PAIR", "")
SPACING_PAIR = _json.loads(_pair_env) if _pair_env else None

# 중간 R키 생략 — JSON frame 목록 (예: "[41,57]"). 발자국 체인은 유지 (격자 = 측정 기준선),
# 키만 비워 갭 cycle 전체를 자동 생성에 위임 — G7 생성력 입증 실험 (간격 40~60f 확대)
_skipmid_env = os.environ.get("NAVI_SKIP_MID", "")
SKIP_MID = set(_json.loads(_skipmid_env)) if _skipmid_env else set()

# 명시 R키 스케줄 — JSON [[frame, front_투영위치], ...]. 가이드+무키 갭 재격자 (선호 cycle 정수배)
# 같은 비균등 배치용. 지정 시 T_STEP/N_STEPS 균등 산수 대신 그대로 사용 (idle 양끝은 자동)
_sched_env = os.environ.get("NAVI_SCHED", "")
SCHED = _json.loads(_sched_env) if _sched_env else None

# 중간 (R콘택트) 키 하체 전용 — 상체·팔 레이어는 키 없이 양끝 idle 사이를 Classic+FK 로
# 연속 흐름 (키 동결 스냅 덜그럭 해소). 골반·thigh = 하체 토큰이라 페이싱 앵커 유지
MID_LOWER_ONLY = os.environ.get("NAVI_MID_LOWER_ONLY", "0") == "1"


def _log(m):
	os.makedirs(os.path.dirname(LOG), exist_ok=True)
	with open(LOG, "a", encoding="utf-8") as f:
		f.write(m + "\n")
	try:
		print(m)
	except Exception:
		pass


def _file_hash(path):
	h = hashlib.md5()
	with open(path, "rb") as f:
		for chunk in iter(lambda: f.read(1 << 20), b""):
			h.update(chunk)
	return h.hexdigest()


def _name_of(obj):
	try:
		return obj.name
	except Exception:
		return str(obj)


def _ai_mod(section):
	section.interval.interpolation = csc.layers.layer.Interpolation.AI


def _classic_mod(section):
	section.interval.interpolation = csc.layers.layer.Interpolation.BEZIER


def _classic_fk_mod(section):
	section.interval.interpolation = csc.layers.layer.Interpolation.BEZIER
	section.interval.common.ik_fk = csc.layers.layer.IkFk.FK


def _swap_name(n):
	if n.endswith("_l"):
		return n[:-2] + "_r"
	if n.endswith("_r"):
		return n[:-2] + "_l"
	return n


def main():
	open(LOG, "w", encoding="utf-8").close()
	shutil.copy2(INPUT, OUTPUT)
	base_hash = _file_hash(OUTPUT)
	app = csc.app.get_application()
	app.get_data_source_manager().load_scene(OUTPUT.replace("\\", "/"))
	py_scene = pycsc.wrap(app.get_scene_manager().current_scene().domain_scene())

	pts = {}
	for o in py_scene.get_scene_objects(with_behaviour="Transform"):
		n = _name_of(o)
		if "Point" in n:
			pts[n] = o
	_log(f"[GenV5] 포인트 {len(pts)}개 수집")
	state = {"ok": False, "schedule": None}

	def cb(edit_scene):
		try:
			lv = edit_scene.lv.unwrap()
			model = edit_scene.me.unwrap()
			layers_editor = model.layers_editor()
			layer_ids = list(lv.all_layer_ids())
			default_layer = lv.default_layer_id() if hasattr(lv, "default_layer_id") else None

			# 1. 클라우드 캡처 (월드 위치)
			def capture(frame):
				cloud = {}
				for n, o in pts.items():
					tn = pycsc.TransformUpdate(o, edit_scene)
					if tn.global_pos_data is None:
						continue
					v = tn.global_pos_data.value(frame)
					cloud[n] = np.array([float(v[0]), float(v[1]), float(v[2])], dtype=np.float64)
				return cloud

			cloud_idle = capture(IDLE_FRAME)
			cloud_r = capture(SRC_FRAME)
			_log(f"[GenV5] 클라우드 idle {len(cloud_idle)} / R콘택트 {len(cloud_r)}")

			# 캡처 무결성 게이트 — f31 평가가 세션 누적 상태에 따라 변동하는 함정 (3회 재현).
			# 클린 세션 기준값 (2026-06-11): foot_r z=102.9 / foot_l z=22.8 / pelvis_MainPoint y=84.6
			# NAVI_SKIP_CANON=1 — 의도적 포즈 변경(중심정렬 재생성 등) 시 게이트 우회.
			# 세션 오염 게이트는 같은 소스 반복 캡처의 세션 변동 검출용 — 결정적 단일 재생성엔 부적용.
			if os.environ.get("NAVI_SKIP_CANON", "0") == "1":
				_log("[GenV5] 캡처 무결성 게이트 SKIP (NAVI_SKIP_CANON=1) — 의도적 포즈 변경")
			else:
				CANON = CANON_OVR if CANON_OVR else {"foot_MainPoint_r": (2, 102.9), "foot_MainPoint_l": (2, 22.8), "pelvis_MainPoint": (1, 84.6)}
				for n, (axis, ref) in CANON.items():
					got = float(cloud_r[n][axis])
					if abs(got - ref) > 1.0:
						raise RuntimeError(f"캡처 오염: {n}[{axis}]={got:.1f} (기준 {ref}) — GUI 재시작 후 재실행 필요")
				_log("[GenV5] 캡처 무결성 게이트 통과")

			# 1b. 상반신 idle 이식 — 상체 포인트를 idle 에서 pelvis 상대 좌표로 가져옴
			if UPPER_FROM_IDLE:
				pel_r = cloud_r["pelvis_MainPoint"].copy()
				pel_i = cloud_idle["pelvis_MainPoint"].copy()
				moved = 0
				for n in list(cloud_r.keys()):
					if n in cloud_idle and not any(t in n for t in LOWER_TOKENS):
						cloud_r[n] = cloud_idle[n] - pel_i + pel_r
						moved += 1
				_log(f"[GenV5] 상반신 idle 이식 {moved}포인트 (pelvis 상대)")

				# 1c. 콘택트 포즈 좌우 COM 균형 보정 (키프레임 포즈 차원 — sparse 키, per-frame 오버레이 금지/사용자 원리)
				POSE_COM_LAT = float(os.environ.get("NAVI_POSE_COM_LAT", "0"))
				if POSE_COM_LAT != 0.0:
					_bcnt = 0
					for _bn in list(cloud_r.keys()):
						if not any(t in _bn for t in LEG_TOKENS):
							cloud_r[_bn] = cloud_r[_bn] + np.array([POSE_COM_LAT, 0.0, 0.0])
							_bcnt += 1
					_log(f"[GenV5] 콘택트 COM 좌우 균형 보정 {POSE_COM_LAT:+.1f}cm ({_bcnt}p, 발/정강이 불변)")

			# 1d. 콘택트 stance scale (다리 앞뒤 벌림 → 목표 보폭, 2026-06-28 AnimAutomation 추가).
			#     foot/ball Point z를 앞-뒤 중점 기준 scale → 무미끄러짐 보폭 역산(S05)용. 기본 1.0=무영향.
			STANCE_SCALE = float(os.environ.get("NAVI_STANCE_SCALE", "1.0"))
			if STANCE_SCALE != 1.0:
				_zf = float(cloud_r["foot_MainPoint_r"][2]); _zb = float(cloud_r["foot_MainPoint_l"][2])
				_zmid = (_zf + _zb) / 2.0
				for _n in list(cloud_r.keys()):
					if any(t in _n for t in ("foot_", "ball_")):
						cloud_r[_n] = cloud_r[_n].copy()
						cloud_r[_n][2] = _zmid + (cloud_r[_n][2] - _zmid) * STANCE_SCALE
				_log("[GenV5] stance scale %.2f: contact stance %.1f -> %.1f" % (STANCE_SCALE, abs(_zf - _zb), abs(_zf - _zb) * STANCE_SCALE))

			# 2. 미러 클라우드 — pelvis_MainPoint x 통과 시상면 기준 x반전 + L/R swap
			plane_x = float(cloud_r["pelvis_MainPoint"][0])
			cloud_l = {}
			for n, p in cloud_r.items():
				src = _swap_name(n)
				if src not in cloud_r:
					src = n
				sp = cloud_r[src]
				mir = np.array([2.0 * plane_x - sp[0], sp[1], sp[2]], dtype=np.float64)
				if TORSO_MODE == "HOLD" and not any(t in n for t in LEG_TOKENS):
					cloud_l[n] = p.copy()      # 골반·상체·팔·칼 = 원본 스탠스 유지
				else:
					cloud_l[n] = mir           # 다리 = 미러 (무릎 방향 보존)
			_log(f"[GenV5] 미러 클라우드 {len(cloud_l)} (plane_x={plane_x:.2f} torso={TORSO_MODE})")

			# 2b. 발 레인 분리 강제 — 다리 포인트를 좌우 perp 레인으로 오프셋 (L→+perp, R→-perp).
			# 양 발 lat 밴드가 안 겹치게 벌려 종아리 메쉬 교차 차단 (FL 대각 레인 붕괴 대응).
			if LANE_WIDEN != 0.0:
				perp = np.array([PERP_X, 0.0, PERP_Z], dtype=np.float64)
				moved = 0
				for cloud in (cloud_r, cloud_l):
					for n in list(cloud.keys()):
						if any(t in n for t in LEG_TOKENS):
							if n.endswith("_l"):
								cloud[n] = cloud[n] + LANE_WIDEN * perp
								moved += 1
							elif n.endswith("_r"):
								cloud[n] = cloud[n] - LANE_WIDEN * perp
								moved += 1
				_log(f"[GenV5] 발 레인 분리 {LANE_WIDEN:+.1f}cm (L→+perp/R→-perp, {moved}p)")

			# 3. 발자국 산수 — 플랜트 발 불변 (v4 동일)
			def proj(p):
				# d̂(θ) 투영 스칼라 — θ=0 이면 z 값 그대로 (회귀 동일성)
				return float(p[0]) * DIR_X + float(p[2]) * DIR_Z

			fl_idle = proj(cloud_idle["foot_MainPoint_l"])
			fr_idle = proj(cloud_idle["foot_MainPoint_r"])
			fr_c = proj(cloud_r["foot_MainPoint_r"])    # 리드 콘택트 앞발 (투영)
			fl_c = proj(cloud_r["foot_MainPoint_l"])    # 뒷발 (투영)
			delta = fr_c - fl_c                              # stance 폭 = 스텝당 전진
			# 미러 클라우드 발 (z 는 swap 으로 유지): cloud_l foot_l z == fr_c, foot_r z == fl_c
			_log(f"[GenV5] 산수: idle L={fl_idle:.1f} R={fr_idle:.1f} | f31 front(R)={fr_c:.1f} back(L)={fl_c:.1f} delta={delta:.1f}")

			# 키 스케줄: (frame, cloud, z_shift) — shift = 클라우드 전체 z 평행이동
			# 콘택트 i 의 뒷발이 직전 콘택트 앞발 (또는 idle 플랜트 발) 위치에 정확히 오도록 역산
			spacing = DELTA_OVR if DELTA_OVR > 0 else delta
			keys = [(1, cloud_idle, 0.0)]
			footprints = []
			if SCHED:
				# 명시 키 스케줄 (재격자) — 전 항목 콘택트 키, front = 리드 발 투영 위치.
				# LEAD_L 이면 L 발(fl_c)을 격자에 앵커 (FL 등 L-지지 방향), 기본은 R 발(fr_c).
				anchor_c = fl_c if LEAD_L else fr_c
				anchor_idle = fl_idle if LEAD_L else fr_idle
				for fr_s, front_s in SCHED:
					footprints.append((int(fr_s), float(front_s)))
					keys.append((int(fr_s), cloud_r, float(front_s) - anchor_c))
				last_front = footprints[-1][1]
				end_shift = last_front - anchor_idle	# 마지막 키 → 끝 idle 의 리드 발 플랜트 정렬
				end_frame = footprints[-1][0] + T_END
				keys.append((end_frame, cloud_idle, end_shift))
				total = end_frame + SETTLE
			else:
				for i in range(1, N_STEPS + 1):
					fr_ = 1 + T_STEP * i
					cloud = cloud_r if i % 2 == 1 else cloud_l
					if i == 1:
						# 첫 콘택트만 뒷발 (idle 플랜트) 앵커 — 앵커 기준 = 플랜트 z (롤 보정)
						back_anchor = float(BACK_PLANT) if BACK_PLANT else fl_c
						shift = fl_idle - back_anchor
						front_z = fr_c + shift
					else:
						# 이후는 앞발 그리드 앵커 (spacing 균등 / SPACING_PAIR 시 교대 — 짝수 i = L자리 follow, 홀수 i = R자리 stance)
						step_sp = spacing
						if SPACING_PAIR:
							step_sp = float(SPACING_PAIR[0]) if i % 2 == 0 else float(SPACING_PAIR[1])
						front_z = footprints[-1][1] + step_sp
						shift = front_z - fr_c
					footprints.append((fr_, front_z))
					if SKIP_L and i % 2 == 0:
						continue  # L 자리 비움 — 자동 생성 갭 (발자국 산수 체인은 유지)
					if SKIP_R and i % 2 == 1 and i != 1:
						continue  # R 자리 비움 (i==1 앵커 제외) — R발 자동생성 (R<L 전투 blade)
					if fr_ in SKIP_MID:
						continue  # 중간 R키 생략 — 갭 cycle 자동 생성 위임 (생성력 실험)
					keys.append((fr_, cloud, shift))
				# 끝 idle: 마지막 콘택트 앞발이 플랜트 → idle 클라우드의 같은 쪽 발이 그 자리
				last_front = footprints[-1][1]
				last_side_l = (N_STEPS % 2 == 0)                 # 짝수면 마지막 앞발 = L
				idle_plant_z = fl_idle if last_side_l else fr_idle
				end_shift = last_front - idle_plant_z
				end_frame = 1 + T_STEP * N_STEPS + T_END
				keys.append((end_frame, cloud_idle, end_shift))
				total = end_frame + SETTLE
			state["schedule"] = [(fr_, round(sh, 1)) for fr_, _, sh in keys]
			_log(f"[GenV5] keys: {state['schedule']} footprints={[(f, round(z, 1)) for f, z in footprints]} total={total}")

			# 4. 타임라인 정리 + 확장
			orig_size = int(py_scene.get_animation_size())
			for layer_id in layer_ids:
				for f in range(1, max(orig_size, total) + 1):
					try:
						layers_editor.unset_section(f, layer_id)
					except Exception:
						pass
			if default_layer is not None:
				layers_editor.set_section(csc.layers.layer.Section(), total, default_layer)
				model.fit_animation_size_by_layers()
			_log(f"[GenV5] 확장: size={py_scene.get_animation_size()}")

			owner_cache = {}

			def owner(o):
				k = id(o)
				if k not in owner_cache:
					try:
						owner_cache[k] = lv.layer_id_by_obj_id(o.unwrap())
					except Exception:
						owner_cache[k] = None
				return owner_cache[k]

			# 5. 키 배치 — 전체 클라우드 평행이동 키 (MID_LOWER_ONLY: R콘택트 키는 하체 포인트만)
			for fr_, cloud, shift in keys:
				is_idle_key = cloud is cloud_idle
				changed = set()
				for n, p in cloud.items():
					if n not in pts:
						continue
					if MID_LOWER_ONLY and not is_idle_key and not any(t in n for t in LOWER_TOKENS):
						continue
					tn = pycsc.TransformUpdate(pts[n], edit_scene)
					ow = owner(pts[n])
					if ow is not None:
						layers_editor.set_fixed_interpolation_or_key_if_need(ow, fr_, True)
					val = p.copy()
					val[0] += shift * DIR_X
					val[2] += shift * DIR_Z
					tn.global_pos_data.set_value(val.astype(np.float32), fr_)
					changed.add(tn.global_pos_data.raw_id)
				if changed:
					edit_scene.su.handle.run_update(changed, fr_)
			_log(f"[GenV5] 키 배치 {len(keys)}개 frame x {len(cloud_r)}포인트")

			# 6. 보간 — 하체 포인트 AI / 팔 Classic+FK / 그 외 Classic
			lower_layers = set()
			arm_layers = set()
			for n, o in pts.items():
				ow = owner(o)
				if ow is None:
					continue
				if any(t in n for t in LOWER_TOKENS):
					lower_layers.add(ow)
				elif (ARM_FK or ARM_AI) and any(t in n for t in ARM_TOKENS):
					arm_layers.add(ow)
			arm_layers -= lower_layers
			ai_n = cl_n = fk_n = fail_n = 0
			for layer_id in layer_ids:
				if layer_id in lower_layers:
					mod = _ai_mod
				elif layer_id in arm_layers:
					mod = _ai_mod if ARM_AI else _classic_fk_mod
				else:
					mod = _classic_mod
				for fr_, _, _ in keys[:-1]:
					try:
						layers_editor.change_section(fr_, layer_id, mod)
						if mod is _ai_mod:
							ai_n += 1
						elif mod is _classic_fk_mod:
							fk_n += 1
						else:
							cl_n += 1
					except Exception:
						fail_n += 1
			_log(f"[GenV5] 보간 AI {ai_n} / Classic {cl_n} / Classic+FK {fk_n} / 실패 {fail_n} (lower {len(lower_layers)} arm {len(arm_layers)})")

			edit_scene.sess.unwrap().set_current_frame(1)
			state["ok"] = True
		except Exception:
			_log(traceback.format_exc())
			raise

	py_scene.edit("gen v5 point cloud", cb)
	if not state["ok"]:
		raise RuntimeError("v5 edit failed")

	size_commit = int(py_scene.get_animation_size())
	_log(f"[GenV5] after edit commit: size={size_commit}")
	if size_commit < 60:
		raise RuntimeError("커밋 롤백 의심 (size 미확장) — rig_not_a_dag 여부 GUI 로그 확인")

	app.get_action_manager().call_action("AutoPhysicsTool.Switch Auto Physics")
	app.get_data_source_manager().save_current_scene()
	saved_hash = _file_hash(OUTPUT)
	_log(f"[GenV5] verify: anim_size={int(py_scene.get_animation_size())} hash_changed={saved_hash != base_hash}")
	if saved_hash == base_hash:
		raise RuntimeError("save verify 실패 — 파일 내용 불변 (침묵 저장 실패)")

	# 7. 자체 측정 — 발자국 정합 + 무릎 굽힘 부호 + 헤드 높이
	def measure_cb(edit_scene):
		try:
			# 보폭 페어링 검증 (사용자 지시 2026-06-11 밤): 갭 L착지 자동 검출 → L/R 보폭 페어 차 보고.
			# 관계식: L보폭 = 2*DELTA - 포즈 롤 상수 (R키 trailing-L 위치 - 발구름 ~6.5cm)
			if SKIP_L:
				try:
					tn_l = pycsc.TransformUpdate(pts["foot_MainPoint_l"], edit_scene)
					tn_r = pycsc.TransformUpdate(pts["foot_MainPoint_r"], edit_scene)
					r_keys = [fr0 for fr0, _ in state["schedule"]][1:-1]
					pairs = []
					for ki in range(len(r_keys) - 1):
						a, b = r_keys[ki], r_keys[ki + 1]
						prev_s = None
						land = None
						for f in range(a + 2, b):
							v = tn_l.global_pos_data.value(f)
							s = float(v[0]) * DIR_X + float(v[2]) * DIR_Z
							y = float(v[1])
							if prev_s is not None and abs(s - prev_s) < 0.8 and y < 6.5:
								land = s
								break
							prev_s = s
						if land is not None:
							vr = tn_r.global_pos_data.value(a)
							l_stride = land - (float(vr[0]) * DIR_X + float(vr[2]) * DIR_Z)
							pairs.append((a, l_stride))
					spacing_used = DELTA_OVR if DELTA_OVR > 0 else None
					expect_follow = float(SPACING_PAIR[0]) if SPACING_PAIR else None
					for a, ls in pairs:
						if expect_follow is not None:
							# 비대칭 격자: L착지−R키 = follow offset 기대 (보폭 페어링 검증의 측면판)
							_log(f"[GenV5] 페어링: 갭(f{a}~) L착지−R키 실측 {ls:.1f} vs follow {expect_follow} (차 {ls - expect_follow:+.1f})")
						else:
							diff = (ls - spacing_used) if spacing_used else 0.0
							_log(f"[GenV5] 페어링: 갭(f{a}~) L보폭 실측 {ls:.1f} vs R그리드 {spacing_used} (차 {diff:+.1f})")
				except Exception as e:
					_log(f"[GenV5] 페어링 측정 실패 (비치명): {e}")
			_log("[GenV5] ===== 측정: 키 frame 실측 =====")
			for fr_, _sh in state["schedule"]:
				vals = {}
				for n in ("foot_MainPoint_l", "foot_MainPoint_r", "pelvis_MainPoint", "head_MainPoint",
					"thigh_MainPoint_l", "thigh_MainPoint_r", "calf_MainPoint_l", "calf_MainPoint_r"):
					tn = pycsc.TransformUpdate(pts[n], edit_scene)
					v = tn.global_pos_data.value(fr_)
					vals[n] = np.array([float(v[0]), float(v[1]), float(v[2])])
				kl = float((vals["calf_MainPoint_l"] - (vals["thigh_MainPoint_l"] + vals["foot_MainPoint_l"]) / 2.0)[2])
				kr = float((vals["calf_MainPoint_r"] - (vals["thigh_MainPoint_r"] + vals["foot_MainPoint_r"]) / 2.0)[2])
				_log(f"[GenV5] f{fr_}: footL={vals['foot_MainPoint_l'][2]:.1f} footR={vals['foot_MainPoint_r'][2]:.1f} pelvis z={vals['pelvis_MainPoint'][2]:.1f} y={vals['pelvis_MainPoint'][1]:.1f} head y={vals['head_MainPoint'][1]:.1f} | knee z편차 L={kl:+.1f} R={kr:+.1f}")
		except Exception:
			_log(traceback.format_exc())

	py_scene.edit("v5 measure", measure_cb)
	_log(f"[GenV5] saved: {OUTPUT}")
	_log("[GenV5] done")


try:
	main()
except Exception:
	_log("[GenV5] failed")
	_log(traceback.format_exc())
