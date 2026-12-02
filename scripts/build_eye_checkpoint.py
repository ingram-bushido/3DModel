"""Build the editable first-strand checkpoint with Blender 5.1 from its pinned GLB."""
import bpy
import bmesh
import hashlib
import json
import math
import os
import struct
import tempfile
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
work = root / "working"
scratch = Path(tempfile.gettempdir()) / "character-eye-blender"
scratch.mkdir(exist_ok=True)
source = work / "diagnostic.glb"
raw = source.read_bytes()
pin = "c9708d245ef573248c0066a17f6fd186f6e3d6f912f13659f5dac61aa0f1bd0b"
assert hashlib.sha256(raw).hexdigest() == pin
size = struct.unpack_from("<I", raw, 12)[0]
gltf = json.loads(raw[20:20+size])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=False)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'MILLIMETERS'
obj = bpy.data.objects["Incremental_LashRoot_+1"]
unit = 0.00031813200993425517
origin_z = .4997558131651986
def target(x, y, depth):
    return Vector(((x+22.834208)*unit, -(depth+39.8596144)*unit, origin_z+(1322.47833339228-y)*unit))

views = {}
rig = bpy.data.collections.new("Drawing cameras")
scene.collection.children.link(rig)
scene.render.resolution_percentage = 100
def camera(name, direction, center, height, drawing=None, flip=False):
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    rig.objects.link(cam)
    cam.location = center+Vector(direction).normalized()*2
    cam.rotation_euler = (center-cam.location).to_track_quat('-Z','Y').to_euler()
    data.type = 'ORTHO'
    data.ortho_scale = height
    data.clip_start = 1.4
    data.clip_end = 2.6
    data.display_size = .025
    if drawing:
        bg = data.background_images.new()
        bg.image = bpy.data.images.load(str(root/'reference'/drawing))
        bg.image.pack()
        bg.display_depth = 'FRONT'
        bg.alpha = .42
        bg.use_flip_x = flip
        data.show_background_images = True
    views[name] = cam
    return cam

center_z = origin_z+42.47833339228*unit
for name, direction, center, drawing, flip in [
    ('Front',(0,-1,0),(.834208*unit,0,center_z),'ph3_00078_.png',False),
    ('Plus',(1,0,0),(0,60.1403856*unit,center_z),'ph3_00084_1.png',True),
    ('Minus',(-1,0,0),(0,60.1403856*unit,center_z),'ph3_00084_.png',True),
    ('Back',(0,1,0),(0,0,center_z),'ph3_00087_.png',False)]:
    camera(name,direction,Vector(center),1.068923553379,drawing,flip)
camera('EyeFront',(0,-1,0),target(64,40,50),128*unit)
camera('EyePlus',(1,0,0),target(64,35,42),84*unit)
camera('EyeMinus',(-1,0,0),target(-64,35,42),84*unit)
camera('EyeOblique',(1,-1,0),target(55,35,48),128*unit)
scene.render.engine = 'BLENDER_WORKBENCH'
shade = scene.display.shading
shade.light = 'FLAT'
shade.color_type = 'TEXTURE'
shade.show_shadows = False
scene.render.film_transparent = False
def render(label):
    for name in ['EyeFront','EyePlus','EyeMinus','EyeOblique']:
        side = name in ('EyePlus','EyeMinus')
        scene.render.resolution_x = 4*(84 if side else 128)
        scene.render.resolution_y = 4*(70 if side else 80)
        scene.camera = views[name]
        scene.render.filepath = str(scratch/f'{label}_{name}.png')
        bpy.ops.render.render(write_still=True)

def viewport():
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active
            sp.region_3d.view_rotation = views['EyeFront'].rotation_euler.to_quaternion()
            sp.region_3d.view_distance = .064
            sp.region_3d.view_location = target(64,40,50)
            sp.region_3d.view_perspective = 'ORTHO'
            sp.clip_start = .001
            sp.clip_end = 4.0
            sp.overlay.show_extras = False
            sp.overlay.show_bones = False
            sp.overlay.show_floor = False
            sp.shading.color_type = 'TEXTURE'
            sp.shading.light = 'FLAT'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

viewport()
render('before')
mesh = gltf['meshes'][-1]
assert mesh['name'] == obj.name
acc = gltf['accessors'][mesh['extras']['quad_index_accessor']]
offset = size+28+gltf['bufferViews'][acc['bufferView']]['byteOffset']+acc.get('byteOffset',0)
indices = struct.unpack_from('<'+'H'*acc['count'],raw,offset)
quads = list(zip(*[iter(indices)]*4))
bm = bmesh.new()
bm.from_mesh(obj.data)
bm.verts.ensure_lookup_table()
diagonals = []
for q in quads:
    for a,b in ((q[0],q[2]),(q[1],q[3])):
        edge = bm.edges.get((bm.verts[a],bm.verts[b]))
        if edge and len(edge.link_faces)==2 and {v.index for f in edge.link_faces for v in f.verts}==set(q):
            diagonals.append(edge)
            break
assert len(set(diagonals)) == len(quads)
bmesh.ops.dissolve_edges(bm,edges=diagonals,use_verts=False)
bm.to_mesh(obj.data)
bm.free()
assert all(len(p.vertices)==4 for p in obj.data.polygons)
# Positions in the registered front crop and normalized profile crop, native px.
rings = {96:(24.68,34.55,57.10),97:(26.48,33.02,57.40),
         166:(20.15,34.86,61.6),167:(20.88,33.94,61.4),
         168:(16.72,36.28,64.0),169:(17.05,35.83,63.9),
         170:(14.15,37.48,65.22),171:(14.22,37.42,65.16)}
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
original = {i:ev.matrix_world@ev.data.vertices[i].co for i in rings}
rot = obj.matrix_world.to_3x3().inverted()
for i, xyz in rings.items():
    shift = rot@(target(*xyz)-original[i])
    for key in obj.data.shape_keys.key_blocks:
        key.data[i].co += shift
obj.data.update()
bpy.context.view_layer.update()
ev = obj.evaluated_get(dg)
assert max((ev.matrix_world@ev.data.vertices[i].co-target(*xyz)).length for i,xyz in rings.items()) < .06*unit
render('after')
def front_px(point):
    return [(point.x/unit-22.834208)*4,(1322.47833339228-(point.z-origin_z)/unit)*4]
wire = [[front_px(ev.matrix_world@ev.data.vertices[i].co) for i in edge.vertices] for edge in ev.data.edges]
(scratch/'wire.json').write_text(json.dumps(wire))
shade.color_type = 'SINGLE'
shade.light = 'STUDIO'
render('solid')
obj.show_wire=True
obj.show_all_edges=True
# Viewport wire display remains available on the editable object.
viewport()
scene.camera = views['Front']
scene.render.resolution_x,scene.render.resolution_y=2496,3360
shade.color_type='TEXTURE'
scene.render.filepath='//'
scene['input_sha256']=pin
scene['checkpoint']='Stage 01 / plus upper lash / band junction and first strand'
bpy.ops.wm.save_as_mainfile(filepath=str(work/'character.blend'),compress=True)


