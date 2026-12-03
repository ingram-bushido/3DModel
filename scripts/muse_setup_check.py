# SETUP-001 revision 2 - Muse setup check (read-only on models)
# Usage:
#   blender -b --disable-autoexec <character.blend> -P muse_setup_check.py -- blend <outdir>
#   blender -b --disable-autoexec --factory-startup -P muse_setup_check.py -- glb <model.glb> <outdir>
# Never saves the .blend / model. Only writes PNG renders + counts JSON into <outdir>.
import bpy, json, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
mode, outdir = argv[0], argv[-1]
if mode == "glb":
    src = argv[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)

os.makedirs(outdir, exist_ok=True)
scene = bpy.context.scene

# --- counts (all data, plus view-layer visible meshes) ---
counts = {
    "objects_total": len(scene.objects),
    "mesh_objects": sum(1 for o in scene.objects if o.type == "MESH"),
    "mesh_objects_visible": sum(1 for o in scene.objects if o.type == "MESH" and o.visible_get()),
    "armature_objects": sum(1 for o in scene.objects if o.type == "ARMATURE"),
    "bones": sum(len(o.data.bones) for o in scene.objects if o.type == "ARMATURE"),
    "camera_objects": sum(1 for o in scene.objects if o.type == "CAMERA"),
    "images": len(bpy.data.images),
    "materials": len(bpy.data.materials),
    "verts_total_all_meshes": sum(len(o.data.vertices) for o in scene.objects if o.type == "MESH"),
    "polys_total_all_meshes": sum(len(o.data.polygons) for o in scene.objects if o.type == "MESH"),
}
per_object = []
for ob in scene.objects:
    if ob.type == "MESH":
        per_object.append({"name": ob.name, "verts": len(ob.data.vertices),
                           "polys": len(ob.data.polygons), "visible": bool(ob.visible_get())})
counts["per_mesh"] = per_object
with open(os.path.join(outdir, f"counts_{mode}.json"), "w") as f:
    json.dump(counts, f, indent=1, ensure_ascii=False)

# --- temporary render setup (in memory only, never saved) ---
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.device = "CPU"
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.film_transparent = False
if scene.world is None:
    scene.world = bpy.data.worlds.new("W")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.5, 0.5, 0.5, 1.0)
bg.inputs[1].default_value = 0.7

sun_data = bpy.data.lights.new("MuseSun", "SUN")
sun_data.energy = 3.0
sun = bpy.data.objects.new("MuseSun", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(55), 0.0, math.radians(-25))

target = Vector((0.0, 0.0, 0.90))  # head centre, same for both models (rest pose)
views = {
    "front": Vector((0.0, -1.0, 0.90)),
    "diag_plus": Vector((0.707, -0.707, 0.90)),
    "diag_minus": Vector((-0.707, -0.707, 0.90)),
    "side_plus": Vector((1.0, 0.0, 0.90)),
    "side_minus": Vector((-1.0, 0.0, 0.90)),
}
cam_data = bpy.data.cameras.new("MuseCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.26
cam = bpy.data.objects.new("MuseCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def look_at(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()

for name, loc in views.items():
    cam.location = loc
    look_at(cam, target)
    scene.render.filepath = os.path.join(outdir, f"{mode}_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)
print("DONE", mode, counts["mesh_objects"], counts["verts_total_all_meshes"])
