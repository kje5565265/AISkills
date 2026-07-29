# -*- coding: utf-8 -*-
# 전방 F 연속 걷기 runner (88% 톤). NAVI_DELTA 70.7→94.3 (×1.333) 스케일. 균등 path(SCHED 없음).
# cycle=188.6cm/30f = GASP 전방 214.3 × 0.88. 코어 = gen_walk_v5_gui.py(동일 폴더).
# 출처: Proto_NAVI_UE58\Scripts\AnimationPipeline\Cascadeur\Automation\Local\run_fwd_88pct.py
#       (2026-06-28 AnimAutomation 이식 = 위치 유실 방지. S02 2단계 레지스트리 등재).
import os

os.environ["NAVI_INPUT"] = r"D:\CascadeurTest\Ho_StepGen_D119_FK.casc"
os.environ["NAVI_OUT"] = r"D:\CascadeurTest\Ho_GenWalk_fwd_88pct_TEST.casc"
os.environ["NAVI_LOG"] = r"C:\UE5\AnimAuto\AnimAutomation\Local\Logs\cascadeur_fwd_88pct.txt"
os.environ["NAVI_DIR_DEG"] = "0"
os.environ["NAVI_SRC_FRAME"] = "31"
os.environ["NAVI_IDLE_FRAME"] = "0"
os.environ["NAVI_T_STEP"] = "15"
os.environ["NAVI_N_STEPS"] = "11"
os.environ["NAVI_SKIP_L"] = "1"
os.environ["NAVI_SPACING_PAIR"] = ""
os.environ["NAVI_SKIP_MID"] = ""
os.environ["NAVI_SCHED"] = ""
os.environ["NAVI_DELTA"] = "94.3"   # 70.7 × 1.333 (88% 톤)
os.environ["NAVI_BACK_PLANT"] = "15.8"
os.environ["NAVI_T_END"] = "24"
os.environ["NAVI_TORSO"] = "HOLD"
os.environ["NAVI_UPPER_FROM_IDLE"] = "1"
os.environ["NAVI_ARM_FK"] = "1"
os.environ["NAVI_ARM_AI"] = "0"
os.environ["NAVI_MID_LOWER_ONLY"] = "0"
os.environ["NAVI_CANON"] = '{"foot_MainPoint_r":[2,77.1],"foot_MainPoint_l":[2,26.1]}'

_gen = r"C:\UE5\AnimAuto\AnimAutomation\Scripts\Cascadeur\Locomotion\gen_walk_v5_gui.py"
exec(open(_gen, encoding="utf-8").read())
