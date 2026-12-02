"""Edit the registered lid curves, common iris design and skin-derived lash sheets in the saved scene."""
from pathlib import Path
import bpy
import json
import sys
import hashlib
import tempfile
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
TMP=Path(tempfile.gettempdir())/'eye-stage01-dec03'
TMP.mkdir(exist_ok=True)
pin='e780fcdbdc11ef8c7fa3d57a1df622e9848738e34790bf3c059e02fe2748307a'
SRC=Path(sys.argv[sys.argv.index('--input')+1]) if '--input' in sys.argv else ROOT/'.git/lfs/objects'/pin[:2]/pin[2:4]/pin
assert hashlib.sha256(SRC.read_bytes()).hexdigest()==pin
bpy.ops.wm.open_mainfile(filepath=str(SRC))
sc=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
body=next(o for o in bpy.context.visible_objects if o.type=='MESH' and len(o.material_slots)==3)
labels=json.loads((ROOT/'working/report.json').read_text(encoding='utf8'))['latest_exclusive_source_design']['source_polygons']
u=.00031813200993425517
def world(s,x,y,d):
    return Vector(((.834208+s*(x+22))*u,-(d+39.8596144)*u,.499755813+(1322.47833339-y)*u))
def native(s,p):
    return np.array([s*(p.x/u-.834208)-22,1322.47833339-(p.z-.499755813)/u,-p.y/u-39.8596144])
def evaluated(o):
    e=o.evaluated_get(dg)
    return [e.matrix_world@v.co for v in e.data.vertices]
def move(o,i,offset):
    shift=o.matrix_world.to_3x3().inverted()@offset
    if o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks:k.data[i].co+=shift
    else:o.data.vertices[i].co+=shift
def curve(points,t):
    pts=np.array(points)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    return np.array([np.interp(t*arc[-1],arc,pts[:,i]) for i in range(pts.shape[1])])
def tree(o,slot=None):
    return BVHTree.FromPolygons(evaluated(o),[list(p.vertices) for p in o.data.polygons if slot is None or p.material_index==slot])
def depth(surface,s,x,y,fallback):
    loc=surface.ray_cast(world(s,x,y,150),Vector((0,1,0)),.065)[0]
    return native(s,loc)[2] if loc is not None else fallback
def refresh(o):
    o.data.update()
    bpy.context.view_layer.update()
def render(label):
    for name in ('EyeFront','FrontMinus','EyePlus','EyeMinus','EyeOblique','ObliqueMinus'):
        side=name in ('EyePlus','EyeMinus')
        sc.camera=bpy.data.objects[name]
        sc.render.resolution_x=4*(84 if side else 128)
        sc.render.resolution_y=4*(70 if side else 80)
        sc.render.filepath=str(TMP/f'{label}_{name}.png')
        bpy.ops.render.render(write_still=True)
for name,source,sgn in [('FrontMinus','EyeFront',-1),('ObliqueMinus','EyeOblique',-1)]:
    cam=bpy.data.objects[source].copy()
    cam.name=name
    bpy.data.collections['Drawing cameras'].objects.link(cam)
    cam.location.x=2*.834208*u-cam.location.x
    if name=='ObliqueMinus':
        cam.rotation_euler=(world(-1,55,35,48)-cam.location).to_track_quat('-Z','Y').to_euler()
sc.view_settings.view_transform='Standard'
sc.display.shading.light='FLAT'
sc.display.shading.color_type='TEXTURE'
render('initial')
rim={}
for s in (-1,1):
    eye=bpy.data.objects[f'V52_fixed_curve_and_iris_{1+int(s>0)}']
    bpts=evaluated(body)
    ids=sorted({i for p in body.data.polygons if p.material_index==1+int(s>0) for i in p.vertices})
    ring=np.array([native(s,bpts[i]) for i in ids[:80]])
    poly=np.array(labels[str((s,0))]['opening'])
    outer=7
    # Follow the source rim in the same nasal-to-temporal order as the editable skin rings.
    target=np.empty_like(ring[:,:2])
    # Reduce stretching by using each original ring's cumulative front arclength.
    for indexes,trace in [(list(range(36)),poly[:outer+1]),(list(range(35,80))+[0],np.vstack([poly[outer:],poly[:1]]))]:
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ring[indexes,:2],axis=0),axis=1))]
        for j,t in zip(indexes,arc/arc[-1]):target[j]=curve(trace,t)
    # The frontal opening and side drawing give different heights for the
    # upper rim. Lift the shallow roof; keep the lower lid and iris center fixed.
    for j in range(40):
        target[j,1]-=np.interp(j,[0,6,14,29,34,39],[0,.15,.35,.55,1.15,0])
    # Lower temporal rim follows the visible inside of the ink line in both
    # actual drawings; the earlier provisional polygon cuts through the white.
    for j in range(36,58):
        x,y=target[j]
        if x>65:
            dx=np.interp(y,[29,36,42,50,55,59,62],[0,.4,1.8,3.2,4.5,3.8,0])
            target[j,0]+=dx
    offsets=target-ring[:,:2]
    old_skin=tree(body,1+int(s>0))
    patch_faces=[list(p.vertices) for p in body.data.polygons if p.material_index==1+int(s>0)]
    shifts={}
    for row,w in enumerate([1,.93,.76,.5,.23]):
        for j,(dx,dy) in enumerate(offsets):
            i=ids[80*row+j]
            profile_shift=np.interp(j,[0,34,37,44,50,57,79],[0,0,.3,1.2,1.8,0,0])
            shifts[i]=Vector((s*dx*u*w,profile_shift*u*w,-dy*u*w))
            move(body,i,shifts[i])
    refresh(body)
    rim[s]=np.array([native(s,p) for p in evaluated(body)])[ids[:36]]
    # Sample the original non-spherical white beneath the shared, tilted iris
    # before moving its vertices. Carry the original surface offset with the UVs.
    oldwhite=tree(eye,0)
    pre=evaluated(eye)
    from mathutils.geometry import barycentric_transform
    for i in sorted({i for p in eye.data.polygons if p.material_index==0 for i in p.vertices}):
        x,y,d=native(s,pre[i])
        loc,normal,idx,dist=old_skin.ray_cast(world(s,x,y,150),Vector((0,1,0)),.065)
        if loc is not None:
            tri=patch_faces[idx]
            shift=barycentric_transform(loc,*[bpts[k] for k in tri],*[shifts.get(k,Vector((0,0,0))) for k in tri])
            shift.y+=.22*u
        else:
            delta=ring[:,:2]-[x,y]
            weights=1/np.maximum(.015,np.linalg.norm(delta,axis=1))**3
            offset=weights@offsets/weights.sum()
            shift=Vector((s*offset[0]*u,0,-offset[1]*u))
        move(eye,i,shift)
    refresh(eye)
    white=tree(eye,0)
    verts=evaluated(eye)
    iris=sorted({i for p in eye.data.polygons if p.material_index==1 for i in p.vertices})
    for i in iris:
        x,y,d=native(s,verts[i])
        nx=x+(x-(53 if s>0 else 55))*.038+(42.3-y)*.15+(.35 if s>0 else 2.45)
        ny=y-1.25
        clearance=d-depth(oldwhite,s,x,y,d-.09)
        nd=depth(white,s,nx,ny,d-clearance)+clearance
        move(eye,i,world(s,nx,ny,nd)-verts[i])
    refresh(eye)
# Registered horizontal sections expose a triangular nasal white wedge in
# profile. Deform the lid and its non-spherical support together, in depth only.
# The temporal wall and iris silhouette provide separate section landmarks.
rows=[25,30,34,38,42,46,50,54,58,61,65]
observed=np.array([[34,43,51,52],[33.2,41.5,52,52.6],[33,41.4,52.2,53.2],
                   [32.6,41.6,51,53.1],[32.8,41.6,49.7,53.8],[33.4,41.9,48.8,54.6],
                   [34.8,42,47.8,51.5],[36,41.8,46.5,48.5],[38.5,41.8,45,46.2],
                   [41,42,43.8,45],[41,42,43.8,45]])
wanted=np.array([[32.4,44.7,52.4,53.2],[32.7,44.1,52.8,53.5],[33,43.4,52.2,53.2],
                 [33,42.9,51.3,52.0],[33.1,42.3,50.0,50.6],[34.1,42.0,48.9,49.5],
                 [35.6,41.7,47.5,48.1],[37.7,41.6,46.1,46.7],[40.1,41.8,44.5,45.0],
                 [41.7,42.1,43.7,44.2],[41,42,43.8,45]])
for s in (-1,1):
    eye=bpy.data.objects[f'V52_fixed_curve_and_iris_{1+int(s>0)}']
    ids=sorted({i for q in body.data.polygons if q.material_index==1+int(s>0) for i in q.vertices})
    for o,subset in [(body,ids[:400]),(eye,range(len(eye.data.vertices)))]:
        points=evaluated(o)
        for k,i in enumerate(subset):
            x,y,d=native(s,points[i])
            src=[np.interp(y,rows,c) for c in observed.T]
            dst=[np.interp(y,rows,c) for c in wanted.T]
            nd=np.interp(d,[0,*src,72],[0,*dst,72]) if 0<d<72 else d
            w=np.interp(y,[21,26,60,66],[0,1,1,0])
            if o==body:w*=[1,.94,.75,.42,.15][k//80]
            move(o,i,Vector((0,-(nd-d)*u*w,0)))
        refresh(o)
    rim[s]=np.array([native(s,p) for p in evaluated(body)])[ids[:36]]
render('opening')
surface=tree(body)
def form_lash(s):
    o=bpy.data.objects[f'Incremental_LashRoot_{s:+d}']
    old=o.data
    mat=old.materials[0]
    source_pos=evaluated(o)
    group_names=[g.name for g in o.vertex_groups]
    groups=[[(g.group,g.weight) for g in v.groups] for v in old.vertices]
    keys=old.shape_keys
    inv=o.matrix_world.inverted()
    verts=[]; faces=[]; donors=[]
    def vertex(x,y,d):
        w=world(s,x,y,d)
        donors.append(min(range(len(source_pos)), key=lambda i:(source_pos[i]-w).length_squared))
        verts.append(inv@w)
        return len(verts)-1
    def quad(a,b,c,d):
        faces.append((a,b,c,d) if s>0 else (d,c,b,a))
    lower=rim[s]
    outline=labels[str((s,0))]['belt']
    # Upper rail follows the continuous crown. The small flick branches separately.
    top=outline[:7]
    start=np.array(top[0],float)
    crest=np.array(top[-1],float)
    tip=np.array([117.0,23.0] if s>0 else [120.0,23.0])
    # Main band spans both sides of the lid's real upper rim.
    xs=np.array([v[0] for v in top]);ys=np.array([v[1] for v in top])
    ends=[]
    for j in range(40):
        if j<36:
            base=lower[j].copy()
            f=j/35
            tx=np.interp(f,[0,.19,.52,.83,1],[start[0]+13,34 if s>0 else 39,61 if s>0 else 65,84 if s>0 else 89,95 if s>0 else 99])
            ty=np.interp(tx,xs,ys)
            if tx>crest[0]:ty=np.interp(tx,[crest[0],tip[0]],[crest[1],tip[1]])
            ty-=np.interp(tx,[52,66,82,89,95,101],[0,.50,1.35,1.45,.30,0])
            # Thin root contact, broad convex upper section with a rounded free edge.
        else:
            f=(j-35)/4.15
            base=np.r_[lower[-1,:2]*(1-f)+tip*f,lower[-1,2]*(1-f)+19*f]
            tx=(95 if s>0 else 99)*(1-f)+tip[0]*f
            ty=(16 if s>0 else 15)*(1-f)+tip[1]*f
        row=[]
        for width in [0,.25,.62,.94,1]:
            x,y=base[:2]*(1-width)+np.array([tx,ty])*width
            d0=depth(surface,s,x,y,base[2])
            if d0<base[2]-15 and j<36:d0=base[2]
            taper=1 if j<=35 else 1-f
            d=d0+.28+taper*(np.sin(width*np.pi)*1.25+.36*width+2.8*width*np.exp(-((j-7)/7)**2))
            # Frontward sweep of the free margin. The front contour remains
            # fixed while the profile acquires the broad nasal crown in the drawing.
            sweep=np.interp(tx,[23,32,43,55,70,82,91,99,110],[1,4,7,11,14,11,4,0,0])
            d+=sweep*(width**1.35)
            row.append(vertex(x,y,d))
        ends.append(row)
        if j:
            for k in range(4):quad(ends[j-1][k],row[k],row[k+1],ends[j-1][k+1])
    # Extend individual tapered blades from boundary edges; shared indices at each root.
    def blade(edge, tipxy, bow, profile, crown=False):
        section=np.array([native(s,o.matrix_world@verts[i]) for i in edge])
        center=(section[0]+section[-1])/2
        last=edge
        for t,w in [(.23,.9),(.48,.68),(.74,.38),(1,.036)]:
            xy=(1-t)*center[:2]+t*np.array(tipxy)+np.sin(t*np.pi)*np.array(bow)
            row=[]
            for base in section:
                x,y=xy+(base[:2]-center[:2])*w
                if crown:
                    tangent=np.array(tipxy)-center[:2]+np.pi*np.cos(t*np.pi)*np.array(bow)
                    normal=np.array([-tangent[1],tangent[0]])/np.linalg.norm(tangent)
                    x,y=xy+normal*np.linalg.norm(section[-1,:2]-section[0,:2])*w*(.5 if np.array_equal(base,section[-1]) else -.5)
                skin=depth(surface,s,x,y,center[2])
                base_skin=depth(surface,s,*base[:2],base[2])
                d=skin+(base[2]-base_skin)*(1-t)+(.25+profile*t)
                row.append(vertex(x,y,d))
            for i in range(len(row)-1):quad(last[i],last[i+1],row[i+1],row[i])
            last=row
    # Nasal leading edge splits into two visible tapered branches.
    blade([ends[0][0],ends[0][1]],(11,46.2) if s>0 else (19,43.7),(0,-.75),.7)
    blade(ends[0][2:5],(13.5,37.8) if s>0 else (16.5,37.5),(-.2,-.55),1.1)
    blade(ends[0][1:3],(20,44.7) if s>0 else (26,44.8),(-.1,-.45),.5)
    # Crown flick and short temporal point share their root with the outer rail.
    j=32
    blade([ends[j][4],ends[j+1][4]],(106,17.6) if s>0 else (108,16.8),(.2,-2.3),2.1,crown=True)
    blade([ends[k][4] for k in range(6,10)],(34 if s>0 else 39,25.2),(-.6,-1.1),10.0)
    blade([ends[k][4] for k in range(1,4)],(21 if s>0 else 26,33.5),(-.5,-.25),9.3)
    # A trial of a side-facing temporal blade is retained for reproducing
    # the cross-view feasibility test independently of the working checkpoint.
    if '--profile-trial' in sys.argv:
        root=ends[-1]
        last=root
        for y,depths in [(22.4,[17.5,19.8,22.5,25.1,27.0]),
                         (20.0,[15.2,17.6,20.7,23.7,26.0]),
                         (18.1,[13.5,14.0,14.7,15.2,15.8])]:
            points=[]
            wall=[]
            for d in depths:
                point=world(s,400,y,d)
                hit=surface.ray_cast(point,Vector((-s,0,0)))[0]
                wall.append(native(s,hit)[0] if hit is not None else tip[0])
            edge_x=max(wall)+.3
            for k,d in enumerate(depths):
                points.append(vertex(edge_x+.23*np.sin(k*np.pi/4),y,d))
            for k in range(4):quad(last[k],points[k],points[k+1],last[k+1])
            last=points
    # Sample the convex skin between control stations. Keeping each new
    # vertex on the visible side avoids intermittent dots in grazing views.
    # Turn the exposed upper margin back toward the lid. Leave the attached
    # root and the comb-like tips as intentionally open, deformable sheets.
    for first,last in [(4,6),(10,30)]:
        prev=None
        for j in range(first,last+1):
            top=ends[j][4]
            x,y,d=native(s,o.matrix_world@verts[top])
            gain=min(1,(j-first+.3)/1.3,(last-j+.3)/1.3)
            row=[top,vertex(x,y-.13*gain,d-.11*gain),
                 vertex(x,y-.05*gain,d-.26*gain)]
            if prev:
                for k in (0,1):quad(prev[k],row[k],row[k+1],prev[k+1])
            prev=row
    cache={}
    refined=[]
    def mid(a,b):
        edge=tuple(sorted((a,b)))
        if edge not in cache:
            p=(o.matrix_world@verts[a]+o.matrix_world@verts[b])*.5
            x,y,d=native(s,p)
            cache[edge]=vertex(x,y,max(d,depth(surface,s,x,y,d-.4)+.25))
        return cache[edge]
    for a,b,c,d in faces:
        ab,bc,cd,da=mid(a,b),mid(b,c),mid(c,d),mid(d,a)
        p=sum((o.matrix_world@verts[k] for k in (a,b,c,d)),Vector())*.25
        x,y,z=native(s,p)
        center=vertex(x,y,max(z,depth(surface,s,x,y,z-.4)+.25))
        refined.extend([(a,ab,center,da),(ab,b,bc,center),(center,bc,c,cd),(da,center,cd,d)])
    faces=refined
    # Separate one-quad-deep attachment flange. Its inner edge coincides with
    # the actual evaluated skin rim and has the same head influence.
    free_face_count=len(faces)
    root_ids=[]
    anchors=[]
    for j in range(36):
        if j:
            root_ids.append(cache[tuple(sorted((ends[j-1][0],ends[j][0])))])
            anchors.append(vertex(*((lower[j-1]+lower[j])/2)))
        root_ids.append(ends[j][0])
        anchors.append(vertex(*lower[j]))
    for k in range(len(anchors)-1):
        quad(root_ids[k+1],root_ids[k],anchors[k],anchors[k+1])
    mesh=bpy.data.meshes.new('UpperLashQuads'+str(s))
    mesh.from_pydata(verts,[],faces)
    uv=mesh.uv_layers.new(name="UVMap")
    for loop in uv.data:loop.uv=(.5,.5)
    mesh.polygons.foreach_set("use_smooth",np.ones(len(mesh.polygons),dtype=bool))
    mesh.materials.append(mat)
    mesh.update()
    o["attachment_face_start"]=free_face_count
    o["attachment_vertices"]=anchors
    o.data=mesh
    for name in group_names:o.vertex_groups.new(name=name)
    for i,donor in enumerate(donors):
        for g,w in groups[donor]:o.vertex_groups[g].add([i],w,'REPLACE')
    if keys:
        o.shape_key_add(name='Basis')
        for key in list(keys.key_blocks)[1:]:
            new=o.shape_key_add(name=key.name)
            for i,k in enumerate(donors):new.data[i].co=verts[i]+key.data[k].co-keys.key_blocks[0].data[k].co
            new.value=key.value


    refresh(o)
    assert all(len(p.vertices)==4 and p.area>0 for p in mesh.polygons)
for s in (1,-1):form_lash(s)
# Restore only the documented editable quads; leave the original body primitive,
# its per-corner attributes and the shared iris fan intact.
import bmesh
import struct
with (ROOT/'working/diagnostic.glb').open('rb') as glb:
    glb.seek(12)
    json_size=struct.unpack('<I',glb.read(4))[0]
    glb.seek(20)
    layout=json.loads(glb.read(json_size))
    def get_quads(index):
        acc=layout['accessors'][index]
        view=layout['bufferViews'][acc['bufferView']]
        glb.seek(28+json_size+view.get('byteOffset',0)+acc.get('byteOffset',0))
        dtype=np.dtype({5123:'<u2',5125:'<u4'}[acc['componentType']])
        return np.frombuffer(glb.read(dtype.itemsize*acc['count']),dtype=dtype).reshape(-1,4)
    def restore(o,parts):
        keys=o.data.shape_keys.key_blocks
        positions=[]
        for key in keys:
            arr=np.empty(3*len(key.data),dtype=np.float32)
            key.data.foreach_get('co',arr)
            positions.append(arr)
        o.data.vertices.foreach_set('co',positions[0])
        bm=bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        edges=[]
        for slot,index in parts:
            ids=sorted({i for face in o.data.polygons if face.material_index==slot for i in face.vertices})
            for q in get_quads(index):
                q=[ids[k] for k in q]
                for a,b in [(q[0],q[2]),(q[1],q[3])]:
                    edge=bm.edges.get((bm.verts[a],bm.verts[b]))
                    if edge and len(edge.link_faces)==2 and {v.index for f in edge.link_faces for v in f.verts}==set(q):
                        edges.append(edge)
                        break
                else:raise RuntimeError((o.name,slot,q))
        bmesh.ops.dissolve_edges(bm,edges=edges,use_verts=False)
        bm.to_mesh(o.data)
        bm.free()
        for key,xyz in zip(keys,positions):key.data.foreach_set("co",xyz)
        o.data.vertices.foreach_set("co",positions[0])
        refresh(o)
    patches=layout['meshes'][0]['extras']['workingQuadTopology']['patches']
    restore(body,[(i+1,p['quad_index_accessor']) for i,p in enumerate(patches)])
    for i in (1,2):
        restore(bpy.data.objects[f'V52_fixed_curve_and_iris_{i}'],[(0,layout['meshes'][i]['extras']['white_quad_index_accessor'])])
def separate(s,o,slot,support,supportslot,label,axis=1):
    import subprocess
    def tris(mesh,material):
        from itertools import combinations
        return np.array([tri for face in mesh.polygons if (material is None or face.material_index==material) and (mesh!=o.data or face.index<o.get("attachment_face_start",len(mesh.polygons))) for tri in combinations(face.vertices,3)])
    v=np.array([native(s,p) for p in evaluated(o)])
    b=np.array([native(s,p) for p in evaluated(support)])
    v[:,2]*=axis
    b[:,2]*=axis
    path=TMP/(label+str(s)+'.npz')
    np.savez(path,v=v,b=b,f=tris(o.data,slot),g=tris(support.data,supportslot))
    subprocess.run(['py',str(ROOT/'scripts/eye_surface_clearance.py'),str(path)],check=True)
    for i,d in enumerate(np.load(path.with_suffix('.npy'))):
        if d>0:move(o,i,Vector((0,-axis*d*u,0)))
    refresh(o)
for s in (-1,1):
    eye=bpy.data.objects[f'V52_fixed_curve_and_iris_{1+int(s>0)}']
    separate(s,eye,0,body,1+int(s>0),'white',axis=-1)
    separate(s,eye,1,body,1+int(s>0),'iris_under_lid',axis=-1)
    separate(s,eye,0,eye,1,'iris_backing',axis=-1)
    separate(s,bpy.data.objects[f'Incremental_LashRoot_{s:+d}'],None,body,None,'band')
# Use one derived preview material for the pair. The original packed pixels,
# material and all UVs remain available in the Blender file.
import subprocess
base=bpy.data.materials['V53_shared_iris']
base.use_fake_user=True
preview=base.copy()
preview.name='IrisCelPreview'
tex=next(n for n in preview.node_tree.nodes if n.type=='TEX_IMAGE')
(TMP/'shared_iris_input.png').write_bytes(bytes(tex.image.packed_file.data))
subprocess.run(['py',str(ROOT/'scripts/eye_iris_preview.py'),str(TMP)],check=True)
tex.image=bpy.data.images.load(str(TMP/'shared_iris_preview.png'))
tex.image.name='SharedIrisCelPreview'
tex.image.pack()
for i in (1,2):bpy.data.objects[f'V52_fixed_curve_and_iris_{i}'].data.materials[1]=preview
render('profile_trial' if '--profile-trial' in sys.argv else 'lashes')
sc.camera=bpy.data.objects['Front']
sc.render.resolution_x,sc.render.resolution_y=2496,3360
sc.render.filepath='//'
sc['checkpoint']='Stage 01: bilateral lid rims, conformal iris tilt, skin-derived upper lash bands'
bpy.ops.wm.save_as_mainfile(filepath=str(TMP/('profile_trial.blend' if '--profile-trial' in sys.argv else 'edited.blend')),compress=True)

