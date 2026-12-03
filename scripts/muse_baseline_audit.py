# STAGE00-REBASE-001 baseline audit scripts (Muse, 2026-12-03)
# Part 1: structural audit (audit2.py) - blender -b --disable-autoexec [file] -P this -- <glb|blend> <path> <out.json>
# blender -b --disable-autoexec [file.blend] -P audit2.py -- <mode:glb|blend> <path> <out.json>
import bpy, bmesh, json, sys, hashlib
argv = sys.argv[sys.argv.index("--") + 1:]
mode, path, out = argv
if mode == "glb":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)

res = {"mode": mode, "meshes": {}, "armature_bones": {}, "images": [], "materials": {}}
for ob in bpy.context.scene.objects:
    if ob.type == "ARMATURE":
        for b in ob.data.bones:
            res["armature_bones"][b.name] = {
                "parent": b.parent.name if b.parent else None,
                "head": [round(x, 5) for x in b.head_local], "tail": [round(x, 5) for x in b.tail_local]}
    if ob.type != "MESH":
        continue
    me = ob.data
    tris = quads = ngons = 0
    for p in me.polygons:
        n = len(p.vertices)
        if n == 3: tris += 1
        elif n == 4: quads += 1
        else: ngons += 1
    bm = bmesh.new(); bm.from_mesh(me)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-12)
    seen = {}
    dup = 0
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen: dup += 1
        seen[key] = 1
    bm.free()
    slot_faces = {}
    for p in me.polygons:
        nm = me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else None
        slot_faces[nm] = slot_faces.get(nm, 0) + 1
    res["meshes"][ob.name] = {
        "verts": len(me.vertices), "polys": len(me.polygons), "tris": tris, "quads": quads, "ngons": ngons,
        "boundary_edges": boundary, "nonmanifold_edges": nonman, "degenerate_faces": degen,
        "duplicate_faces": dup, "hide_viewport": bool(ob.hide_viewport), "hide_render": bool(ob.hide_render),
        "visible_get": bool(ob.visible_get()), "custom_normals": bool(me.has_custom_normals) if hasattr(me, "has_custom_normals") else None,
        "uv_layers": [uv.name for uv in me.uv_layers], "slot_faces": slot_faces,
        "vertex_groups": len(ob.vertex_groups),
        "shape_keys": [kb.name for kb in me.shape_keys.key_blocks] if me.shape_keys else []}
for im in bpy.data.images:
    e = {"name": im.name, "size": list(im.size), "packed": im.packed_file is not None, "sha256": None}
    if im.packed_file is not None:
        try:
            data = im.packed_file.data
            e["sha256"] = hashlib.sha256(bytes(data)).hexdigest()
            e["packed_bytes"] = len(bytes(data))
        except Exception as ex:
            e["sha256"] = "ERROR:" + str(ex)[:80]
    res["images"].append(e)
with open(out, "w") as f:
    json.dump(res, f, indent=1, ensure_ascii=False)
print("WROTE", out)

# Part 2: unified-condition renders (render2.py) - separate entry point, same CLI pattern with <mode> <path> <outprefix>
# blender -b --disable-autoexec [file.blend] -P render2.py -- <mode:glb|blend> <path> <outprefix>
# Unified conditions, in-memory only: REST pose, shape keys 0, authored lights removed,
# single temp Sun + grey world, Standard view transform, exposure 0, Cycles CPU 16 samples.
import bpy, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
mode, path, prefix = argv
if mode == "glb":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
scene = bpy.context.scene
# --- normalize deformation state ---
for ob in scene.objects:
    if ob.type == "ARMATURE":
        ob.data.pose_position = "REST"
        if ob.pose:
            for pb in ob.pose.bones:
                pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
                pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    if ob.type == "MESH" and ob.data.shape_keys:
        for kb in ob.data.shape_keys.key_blocks:
            kb.value = 0.0
# --- remove authored lights/cameras (memory only) ---
for ob in list(scene.objects):
    if ob.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(ob, do_unlink=True)
w = bpy.data.worlds.new("AuditWorld"); scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.9, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sd = bpy.data.lights.new("AuditSun", "SUN"); sd.energy = 3.0
so = bpy.data.objects.new("AuditSun", sd); scene.collection.objects.link(so)
so.rotation_euler = (0.9, 0.2, -2.6)
# --- colour management unified ---
vs = scene.view_settings
vs.view_transform = "Standard"; vs.look = "None"
scene.display_settings.display_device = "sRGB"
scene.sequencer_colorspace_settings.name = "sRGB"
scene.view_settings.view_transform = "Standard"
try:
    scene.cycles.use_denoising = False
except Exception:
    pass
scene.render.engine = "CYCLES"; scene.cycles.samples = 16; scene.cycles.device = "CPU"
scene.render.resolution_x = 512; scene.render.resolution_y = 512
# --- camera rig ---
cd = bpy.data.cameras.new("AuditCam"); cd.type = "ORTHO"
cam = bpy.data.objects.new("AuditCam", cd); scene.collection.objects.link(cam)
scene.camera = cam
HEAD = Vector((0, 0, 0.90))
grey = bpy.data.materials.new("AuditSolid")
grey.use_nodes = True
grey.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.75, 0.78, 1)
grey.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9

def shot(name, az_deg, target, scale, solid=False, alpha=False):
    az = math.radians(az_deg)
    cd.ortho_scale = scale
    cam.location = target + Vector((math.sin(az), -math.cos(az), 0.02))
    cam.rotation_euler = (math.radians(90), 0, az)
    vl = bpy.context.view_layer
    vl.material_override = grey if solid else None
    scene.render.film_transparent = alpha
    scene.render.filepath = prefix + "_" + name + ".png"
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)

for nm, az in (("front", 0), ("diagP", 45), ("diagM", -45), ("sideP", 90), ("sideM", -90)):
    shot("mat_" + nm, az, HEAD, 0.26)
for nm, az in (("front", 0), ("diagP", 45), ("sideP", 90)):
    shot("solid_" + nm, az, HEAD, 0.26, solid=True)
shot("zoom_front", 0, HEAD, 0.13)
shot("full_front", 0, Vector((0, 0, 0.50)), 1.10)
if "model" in prefix:
    shot("alpha_front", 0, HEAD, 0.26, alpha=True)
print("DONE", prefix)
