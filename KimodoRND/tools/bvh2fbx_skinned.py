"""
BVH -> FBX with a proxy skinned mesh, using Blender's `bpy` module (headless).

Why: UE cannot import an animation-only FBX (no mesh) without an existing target
Skeleton. Attaching a trivial per-bone box mesh (rigid-weighted 1.0 to each bone)
makes UE create SkeletalMesh + Skeleton + AnimSequence in a single import.

    python tools/bvh2fbx_skinned.py <input.bvh> <output.fbx>

Output is centimeters / Z-up (UE-native). Locomotion translation currently rides on
the Hips bone, not Root (see memory: kimodo-fbx-bridge) -> root-motion bake is a later step.
"""
import bpy
import bmesh
import sys
import os
from mathutils import Matrix

argv = sys.argv[1:]
if len(argv) < 2:
    print("usage: python bvh2fbx_skinned.py <input.bvh> <output.fbx>")
    sys.exit(2)
bvh_in = os.path.abspath(argv[0])
fbx_out = os.path.abspath(argv[1])
BOX = 0.03  # half-size of per-bone box, meters (BVH is meters)

bpy.ops.wm.read_factory_settings(use_empty=True)
for addon in ("io_anim_bvh", "io_scene_fbx"):
    try:
        bpy.ops.preferences.addon_enable(module=addon)
    except Exception as e:
        print(f"[warn] addon {addon}: {e}")

bpy.ops.import_anim.bvh(
    filepath=bvh_in, global_scale=1.0, frame_start=1, use_fps_scale=False,
    update_scene_fps=True, update_scene_duration=True,
    rotate_mode="NATIVE", axis_forward="-Z", axis_up="Y",
)

# clamp scene range to the real animation length (importer leaves default 250)
anim_end = 1
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        anim_end = max(anim_end, int(round(ad.action.frame_range[1])))
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = anim_end

arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")

# --- build proxy skinned mesh: one box per bone at its rest head, rigid-weighted ---
me = bpy.data.meshes.new("KimodoProxyMesh")
proxy = bpy.data.objects.new("KimodoProxy", me)
bpy.context.collection.objects.link(proxy)

bm = bmesh.new()
groups = []  # (bone_name, [BMVert,...])
for b in arm.data.bones:
    res = bmesh.ops.create_cube(bm, size=BOX * 2, matrix=Matrix.Translation(b.head_local))
    groups.append((b.name, res["verts"]))
bm.verts.index_update()
groups = [(name, [v.index for v in vs]) for name, vs in groups]
bm.to_mesh(me)
bm.free()

for name, vidx in groups:
    vg = proxy.vertex_groups.new(name=name)
    vg.add(vidx, 1.0, "REPLACE")

proxy.parent = arm
mod = proxy.modifiers.new("Armature", "ARMATURE")
mod.object = arm

nbones = len(arm.data.bones)
print(f"[info] bones={nbones} proxy_verts={len(me.vertices)} anim_frames={anim_end} fps={bpy.context.scene.render.fps}")

bpy.ops.export_scene.fbx(
    filepath=fbx_out,
    use_selection=False,
    object_types={"ARMATURE", "MESH"},
    add_leaf_bones=False,
    use_armature_deform_only=False,
    mesh_smooth_type="FACE",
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
print(f"[ok] skinned FBX written: {fbx_out}  ({os.path.getsize(fbx_out)} bytes)")
