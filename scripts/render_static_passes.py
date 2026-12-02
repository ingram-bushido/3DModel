"""Render temporary material-ID, solid and angle-sweep passes from an actual BLEND."""
import bpy
from mathutils import Vector
from pathlib import Path
import sys,tempfile,math
TMP=Path(tempfile.gettempdir())/'eye-stage01-dec03'
stage=sys.argv[-1]
sc=bpy.context.scene
sc.view_settings.view_transform='Standard'
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_percentage=100
sh=sc.display.shading
sh.show_shadows=False
sh.show_cavity=False
sh.show_specular_highlight=False
def render(name,camera,w,h):
    sc.camera=camera
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=str(TMP/f'{stage}_{name}.png')
    bpy.ops.render.render(write_still=True)
u=.00031813200993425517
for name,source in [('FrontMinus','EyeFront'),('ObliqueMinus','EyeOblique')]:
    if name not in bpy.data.objects:
        cam=bpy.data.objects[source].copy();cam.name=name;sc.collection.objects.link(cam)
        cam.location.x=2*.834208*u-cam.location.x
        if name=='ObliqueMinus':
            target=Vector(((.834208-77)*u,-87.8596144*u,.499755813+(1322.47833339-35)*u))
            cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
for view in ('EyeFront','FrontMinus','EyePlus','EyeMinus','EyeOblique','ObliqueMinus'):
    side=view in ('EyePlus','EyeMinus')
    cam=bpy.data.objects[view]
    sh.color_type='TEXTURE';sh.light='FLAT'
    render('tex_'+view,cam,336 if side else 512,280 if side else 320)
    if stage=='final':
        sh.color_type='SINGLE';sh.light='STUDIO'
        render('solid_'+view,cam,336 if side else 512,280 if side else 320)
if stage=='final':
    import json
    from bpy_extras.object_utils import world_to_camera_view
    view='EyeFront'
    cam=bpy.data.objects[view]
    sc.render.resolution_x=512
    sc.render.resolution_y=320
    o=bpy.data.objects['Incremental_LashRoot_+1'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    positions=[]
    for v in o.data.vertices:
        p=world_to_camera_view(sc,cam,o.matrix_world@v.co)
        positions.append([512*p.x,320*(1-p.y)])
    wire=[[positions[i] for i in e.vertices] for e in o.data.edges]
    (TMP/'eye_wire.json').write_text(json.dumps(wire))
# Red = positive iris, yellow = negative iris, both sclera IDs distinct;
# blue/cyan identify the two lash objects.
sh.color_type='MATERIAL';sh.light='FLAT'
for m in bpy.data.materials:m.diffuse_color=(.15,.15,.15,1)
for s in (-1,1):
    eye=bpy.data.objects['V52_fixed_curve_and_iris_'+str(1+int(s>0))]
    m=eye.data.materials[1].copy();eye.data.materials[1]=m
    m.diffuse_color=(1,int(s<0),0,1)
    eye.data.materials[0].diffuse_color=(int(s<0),1,int(s<0),1)
    bpy.data.objects[f'Incremental_LashRoot_{s:+d}'].data.materials[0].diffuse_color=(0,int(s<0),1,1)
sc.render.film_transparent=True
for view in ('EyeFront','FrontMinus','EyePlus','EyeMinus'):
    side=view in ('EyePlus','EyeMinus')
    render('id_'+view,bpy.data.objects[view],336 if side else 512,280 if side else 320)
if stage=='final':
    cam=bpy.data.objects['EyeOblique'].copy()
    sc.collection.objects.link(cam)
    for s in (-1,1):
        center=Vector(((.834208+s*78)*u,-86*u,.499755813+(1322.47833339-38)*u))
        for angle in range(0,91,5):
            a=math.radians(angle)
            cam.location=center+Vector((s*math.sin(a),-math.cos(a),0))*2
            cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
            render(f'sweep_{s}_{angle}',cam,256,160)

