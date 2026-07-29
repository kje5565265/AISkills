"""
BVH -> FBX converter using Blender's `bpy` module (headless, no GUI).

Run with a Python 3.11 interpreter that has `bpy` installed:
    python tools/bvh2fbx.py <input.bvh> <output.fbx>

Notes for UE import:
- Kimodo SOMA BVH is in METERS; UE is centimeters. If the anim imports tiny in UE,
  set "Import Uniform Scale = 100" on FBX import (or we bake scale later).
- add_leaf_bones=False so UE does not get extra *_end bones.
- Animation is baked onto the armature.
"""
import bpy
import sys
import os

argv = sys.argv[1:]
if len(argv) < 2:
    print("usage: python bvh2fbx.py <input.bvh> <output.fbx>")
    sys.exit(2)
bvh_in = os.path.abspath(argv[0])
fbx_out = os.path.abspath(argv[1])

# clean, empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)

# make sure the bundled importer/exporter add-ons are on (bpy-as-module ships them disabled)
for addon in ("io_anim_bvh", "io_scene_fbx"):
    try:
        bpy.ops.preferences.addon_enable(module=addon)
    except Exception as e:
        print(f"[warn] addon {addon}: {e}")

# import the Kimodo BVH -> creates an Armature with baked pose animation
bpy.ops.import_anim.bvh(
    filepath=bvh_in,
    global_scale=1.0,
    frame_start=1,
    use_fps_scale=False,
    update_scene_fps=True,
    update_scene_duration=True,
    rotate_mode="NATIVE",
    axis_forward="-Z",
    axis_up="Y",
)

# the BVH importer leaves scene.frame_end at Blender's default (250); clamp the
# scene range to the ACTUAL imported animation length so FBX bakes only real frames
anim_end = 1
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        anim_end = max(anim_end, int(round(ad.action.frame_range[1])))
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = anim_end

arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
nbones = len(arms[0].data.bones) if arms else 0
print(f"[info] imported armature(s)={len(arms)} bones={nbones} anim_frames={anim_end} fps={bpy.context.scene.render.fps}")

# export FBX (armature + baked animation), UE-friendly options
bpy.ops.export_scene.fbx(
    filepath=fbx_out,
    use_selection=False,
    object_types={"ARMATURE"},
    add_leaf_bones=False,
    bake_anim=True,
    bake_anim_use_all_bones=True,
    bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=False,
    bake_anim_step=1.0,
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_NONE",
    axis_forward="-Z",
    axis_up="Y",
)
print(f"[ok] FBX written: {fbx_out}  ({os.path.getsize(fbx_out)} bytes)")
