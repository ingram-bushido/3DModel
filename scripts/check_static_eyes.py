"""Verify the static Blender checkpoint against the exact predecessor and registered drawings."""
from pathlib import Path
import bpy
import hashlib
import json
import tempfile
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
TMP=Path(tempfile.gettempdir())/'eye-stage01-dec03'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
pin='e780fcdbdc11ef8c7fa3d57a1df622e9848738e34790bf3c059e02fe2748307a'
baseline=Path(args[0]) if args else ROOT/'.git/lfs/objects'/pin[:2]/pin[2:4]/pin
assert hashlib.sha256(baseline.read_bytes()).hexdigest()==pin
candidate=Path(args[1]) if len(args)>1 else ROOT/'working/character.blend'
TMP.mkdir(exist_ok=True)
u=.00031813200993425517
def digest(data):return hashlib.sha256(data).hexdigest()
def fbytes(rows):return np.array(rows,dtype='<f4').tobytes()
def arrays(o):
    points=np.array([tuple(v.co) for v in o.data.vertices],dtype=np.float32)
    return points
def state():
    b=next(o for o in bpy.context.visible_objects if o.type=='MESH' and len(o.material_slots)==3)
    ids=sorted({i for p in b.data.polygons if p.material_index==0 for i in p.vertices})
    def patch_key(p):
        return tuple(p.vertices)
    faces=sorted([p for p in b.data.polygons if p.material_index==0],key=patch_key)
    loops=[j for p in faces for j in p.loop_indices]
    uv=b.data.uv_layers.active.data
    normals=b.data.corner_normals
    rig=next(o for o in bpy.context.visible_objects if o.type=='ARMATURE')
    poses={k.name:digest(fbytes([k.data[i].co for i in ids])) for k in b.data.shape_keys.key_blocks}
    return dict(original_body_vertices=digest(arrays(b)[ids].tobytes()),
                original_body_evaluated=digest(fbytes([b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices[i].co for i in ids])),
                original_body_faces=digest(np.array([list(p.vertices) for p in faces],dtype='<i4').tobytes()),
                body_uv=digest(fbytes([uv[j].uv for j in loops])),
                body_normals=digest(fbytes([normals[j].vector for j in loops])),
                protected_shape_keys=poses,
                body_weights=digest(repr([[(g.group,g.weight) for g in v.groups] for v in b.data.vertices]).encode()),
                bones=digest(repr([(bone.name,bone.parent.name if bone.parent else '',list(map(tuple,bone.matrix_local))) for bone in rig.data.bones]).encode()),
                bone_count=len(rig.data.bones),
                actions={a.name:sum(len(fc.keyframe_points) for layer in a.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves) for a in bpy.data.actions},
                textures={im.name:digest(bytes(im.packed_file.data)) for im in bpy.data.images if im.packed_file})
bpy.ops.wm.open_mainfile(filepath=str(baseline))
old=state()
bpy.ops.wm.open_mainfile(filepath=str(candidate))
new=state()
checks={k:v==new[k] for k,v in old.items() if k!='textures'}
checks['packed_images']=all(new['textures'].get(k)==v for k,v in old['textures'].items())
scene=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
body=next(o for o in bpy.context.visible_objects if o.type=='MESH' and len(o.material_slots)==3)
def geometry(o,slot=None):
    ev=o.evaluated_get(dg)
    pts=[ev.matrix_world@v.co for v in ev.data.vertices]
    fs=[tuple(p.vertices) for p in ev.data.polygons if slot is None or p.material_index==slot]
    return pts,fs,BVHTree.FromPolygons(pts,fs)
def tripairs(t,fs):return sum(1 for a,b in t.overlap(t) if a<b and set(fs[a]).isdisjoint(fs[b]))
def coords(p,s):
    return [s*(p.x/u-.834208)-22,1322.47833339-(p.z-.499755813)/u,-p.y/u-39.8596144]
bp,bf,bt=geometry(body)
r={'predecessor':digest(baseline.read_bytes()),'candidate':digest(candidate.read_bytes()),'protection':checks,'bone_count':new['bone_count'],'original_packed_image_count':len(old['textures']),'views':{},'sides':{}}
allpts=[]
for o in bpy.context.visible_objects:
    if o.type=='MESH':allpts+=geometry(o)[0]
r['extents_mm']=np.ptp(np.array(allpts),axis=0).__mul__(1000).tolist()
for s in (-1,1):
    idx=1+int(s>0)
    lash=bpy.data.objects[f'Incremental_LashRoot_{s:+d}']
    eye=bpy.data.objects[f'V52_fixed_curve_and_iris_{idx}']
    lp,lf,lt=geometry(lash)
    wp,wf,wt=geometry(eye,0)
    ip,iff,it=geometry(eye,1)
    sp,sf,st=geometry(body,idx)
    face_start=lash['attachment_face_start']
    contacts=lt.overlap(bt)
    ring_ids=sorted({i for q in sf for i in q})[:36]
    ap=[lp[k] for k in lash['attachment_vertices']]
    seam=[bp[i] for i in ring_ids]
    expected=[p for a,b in zip(seam,seam[1:]) for p in (a,(a+b)*.5)]+[seam[-1]]
    xy=np.array([coords(ip[i],s)[:2] for i in sorted({i for q in iff for i in q})])
    center=np.array(coords(ip[841],s)[:2])
    edge_counts=Counter(tuple(sorted((a,b))) for q in lf for a,b in zip(q,q[1:]+q[:1]))
    metrics=dict(upper_lash_quads=len(lf),skin_quads=sum(len(q)==4 for q in sf),white_quads=sum(len(q)==4 for q in wf),
                 iris_original_fan=len(iff),iris_xy_extent_px=np.ptp(xy,axis=0).tolist(),pupil_uv_center_vs_bbox_center_px=(center-(xy.min(0)+xy.max(0))*.5).tolist(),
                 seam_max_mm=1000*max((a-b).length for a,b in zip(ap,expected)),flange_contacts=sum(a>=face_start for a,b in contacts),
                 other_lash_skin_contacts=sum(a<face_start for a,b in contacts),eye_contacts=[len(a.overlap(b)) for a,b in [(lt,it),(lt,wt),(wt,it),(bt,it),(bt,wt)]],
                 self_disjoint_faces={k:tripairs(t,f) for k,t,f in [('lash',lt,lf),('white',wt,wf),('iris',it,iff),('lid',st,sf)]},
                 open_lash_sheet_edges=sum(c==1 for c in edge_counts.values()),edges_with_more_than_two_faces=sum(c>2 for c in edge_counts.values()),
                 zero_area_faces=sum(p.area<1.e-14 for o in [lash,eye,body] for p in o.data.polygons if o!=body or p.material_index==idx))
    oriented=Counter((a,b) for q in lf for a,b in zip(q,q[1:]+q[:1]))
    metrics['inconsistent_shared_edge_winding']=sum(v>1 for v in oriented.values())
    corners=np.array(lp)[np.array(lf)]
    a,b,c,d=corners.transpose(1,0,2)
    n1,n2=np.cross(b-a,c-a),np.cross(c-a,d-a)
    metrics['opposed_triangle_normals_within_quads']=int((np.einsum('ij,ij->i',n1,n2)<0).sum())
    r['sides'][s]=metrics
    # Exact triangle/constant-height section of the protected face. A side-view
    # dark point must lie laterally outside this face to be visible.
    pp,pf,pt=geometry(body,0)
    triangles=np.array([[coords(pp[i],s) for i in f] for f in pf])
    y=18.
    layer=triangles[(triangles[:,:,1].min(1)<=y)&(triangles[:,:,1].max(1)>=y)]
    segments=[]
    for t in layer:
        hits=[]
        for a,b in zip(t,np.roll(t,-1,axis=0)):
            if (a[1]<=y<b[1]) or (b[1]<=y<a[1]):hits.append(a+(b-a)*(y-a[1])/(b[1]-a[1]))
        if len(hits)==2:segments.append(hits)
    witnesses=[]
    for z in [14.,16.,18.]:
        cuts=[a+(b-a)*(z-a[2])/(b[2]-a[2]) for a,b in segments if min(a[2],b[2])<=z<max(a[2],b[2])]
        x=max(p[0] for p in cuts)
        visible=[]
        for a,b in segments:
            visible.extend(p[2] for p in (a,b) if p[0]>=x)
            if min(a[0],b[0])<=x<max(a[0],b[0]):visible.append(a[2]+(b[2]-a[2])*(x-a[0])/(b[0]-a[0]))
        witnesses.append(dict(profile_d=z,height_row=y,minimum_front_x=x,max_protected_occluder_depth=max(visible)))
    r['views'][s]=witnesses
# Hold out the nasal profile as an independent registration check.
triangles=np.array([[coords(bp[i],1) for i in p.vertices] for p in body.data.polygons if p.material_index==0])
holdout={}
for full_y in (440,460,475,480,485,490,493,495,500,510,525,540):
    y=full_y-400
    layer=triangles[(triangles[:,:,1].min(1)<=y)&(triangles[:,:,1].max(1)>=y)]
    hits=[]
    for a,b in zip(layer.transpose(1,0,2),np.roll(layer,-1,axis=1).transpose(1,0,2)):
        valid=(a[:,1]<=y)^(b[:,1]<=y)
        a,b=a[valid],b[valid]
        hits.extend(a[:,2]+(b[:,2]-a[:,2])*(y-a[:,1])/(b[:,1]-a[:,1]))
    holdout[full_y]=1348+max(hits)
r['protected_nose_outline_full_image_px']=holdout
(TMP/'audit.json').write_text(json.dumps(r,indent=2))
print('PROTECTION',checks)
print('SIDES',r['sides'])
print('SECTIONS',r['views'])


