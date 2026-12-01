"""Static concealed sclera and local outer-corner deformation tests. No production edit.
Usage: python outer_socket_stage01.py INPUT_ROOT CREASE_GLB OUTPUT_DIR
"""
from pathlib import Path
import sys,hashlib,json,struct,io,copy
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,distance_transform_edt,map_coordinates
from numba import njit
import cv2
root,inp,out=map(Path,sys.argv[1:4]);scripts=Path(__file__).parent;out.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest();raw=inp.read_bytes();assert sha(raw)=='e3cedf8d6fc01b997da94f6c2a574e541c58b50f10cb2a83d086cf48dc1013f7';assert sha((root/'model.glb').read_bytes())=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp)
s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('sc=1.0165'):s.index('traces=')]);s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('def view(ps,sg,side'):s.index('# Fit pigment')]);

# Smooth local warp only, at outer corner. Same spatial map on all skin partitions.
def smooth(a):
 a=np.clip(a,0,1);return a*a*(3-2*a)
def deform(v):
 p=project(v,1);x=1248+abs(v[:,1])*rate+dx;y=p[:,1];d=p[:,2];
 w=smooth((x-1365)/20)*smooth((1430-x)/30)*smooth((d-1325)/30)*smooth((1390-d)/20)*smooth((y-390)/23)*smooth((453-y)/23)
 v=v.copy();v[:,1]-=np.sign(v[:,1])*19*w/rate;return v
from PIL import ImageDraw,ImageFont
from scipy.ndimage import binary_fill_holes
from shapely.geometry import Polygon
trim=list(prior);trimstats=[]
for i in [3,5]:
 v,f,m,u,n=prior[i];keep=np.all(f<681,axis=1);ff=f[keep];trim[i]=(v,ff,m,u,n);trimstats.append(dict(part=i,faces_before=len(f),faces_after=len(ff),removed_quads=int((~keep).sum()/2)))
warp=list(trim);changes=[]
for i in [0,1,2,3,5]:
 v,f,m,u,n=trim[i];vv=deform(v);changed=np.any(vv!=v,axis=1);a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);b=np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]);aff=np.any(changed[f],axis=1);ang=np.degrees(np.arccos(np.clip(np.sum(unit(a[aff])*unit(b[aff]),axis=1),-1,1))) if aff.any() else np.zeros(1)
 eps=1e-6;J=np.stack([(deform(v+np.eye(3)[k]*eps)-deform(v-np.eye(3)[k]*eps))/(2*eps) for k in range(3)],axis=2);det=np.linalg.det(J);ok=changed&(abs(det)>1e-8);nn=n.copy();nn[ok]=unit(np.linalg.solve(J[ok].transpose(0,2,1),n[ok,:,None])[:,:,0]);warp[i]=(vv,f,m,u,nn);changes.append(dict(part=i,changed_vertices=int(changed.sum()),max_displacement_native_px=float(abs(vv-v).max()*rate),min_jacobian=float(det[changed].min()) if changed.any() else 1.,negative_jacobian_vertices=int((det[changed]<0).sum()),max_face_rotation_deg=float(ang.max())))
def save(parts,name):
 n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf)
 def add(a,typ):
  a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34963 if typ=='SCALAR' else 34962));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
  if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  h['accessors'].append(d);return ai
 for i,(v,f,m,u,no) in enumerate(parts):
  p=h['meshes'][i]['primitives'][0];old=prior[i]
  if not np.array_equal(v,old[0]):p['attributes']['POSITION']=add(v,'VEC3');p['attributes']['NORMAL']=add(no,'VEC3')
  if not np.array_equal(f,old[1]):
   p['indices']=add(f.ravel(),'SCALAR');ex=h['meshes'][i].get('extras',{});q=ex.get('quad_indices');
   if q is not None:ex['quad_indices']=[q0 for q0 in q if max(q0)<681]
 h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;path=out/name;path.write_bytes(rr);re,tx,gg=load(path)
 assert all(np.array_equal(x[1],y[1]) and np.array_equal(x[3],y[3]) for x,y in zip(parts,re));assert all(np.max(abs(x[0]-y[0]))<4e-8 for x,y in zip(parts,re));assert rr[28+len(js):28+len(js)+len(buf)]==buf
 return re,sha(rr)
trim,th=save(trim,'diagnostic.glb');warp,wh=save(warp,'warp.glb');assert all(np.array_equal(a[0],b[0]) for a,b in zip(prior,trim));assert all(np.array_equal(prior[i][0],warp[i][0]) for i in [4,6,7,8,9,10]);print('SAVED',th,wh,changes,flush=True)
s=(scripts/'cel_liner_stage01.py').read_text();exec(s[s.index('def angular(ps,sg,angle,tt,zoom=3):'):s.index('angles=[0,15,30,45,60,75,90]')]);conds=[(sg,ang,2) for sg in [-1,1] for ang in range(0,91,5)]+[(sg,ang,4) for sg in [-1,1] for ang in [0,30,45,75,90]];sweep=[]
for sg,ang,z in conds:
 i0,_=angular(prior,sg,ang,tex,z);i1,_=angular(trim,sg,ang,tex,z);i2,_=angular(warp,sg,ang,tex,z);x=np.isin(i0,[3,4,5,6]);q=np.isin(i1,[3,4,5,6]);w=np.isin(i2,[3,4,5,6]);hole=lambda a:int((binary_fill_holes(a>=0)&(a<0)).sum());sweep.append(dict(sign=sg,angle=ang,zoom=z,trim_eye_difference=int((q!=x).sum()),warp_eye_added=int((w&~x).sum()),warp_eye_lost=int((x&~w).sum()),closed_background=[hole(a) for a in [i0,i1,i2]]))
print('SWEEP',sum(a['trim_eye_difference'] for a in sweep),sum(a['warp_eye_added'] for a in sweep),sum(a['warp_eye_lost'] for a in sweep),flush=True)
s=(scripts/'curvature_stage01.py').read_text();exec(s[s.index('from shapely.strtree import STRtree\n@njit'):s.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for name,ps in [('trim',trim),('warp',warp)]:
 for sg in [-1,1]:
  inds=[0,1 if sg<0 else 2,3 if sg<0 else 5,4 if sg<0 else 6,7 if sg<0 else 8,9 if sg<0 else 10];pts=np.concatenate([ps[i][0][ps[i][1]].reshape(-1,3) for i in inds[1:]]);lo=pts.min(0)-.002;hi=pts.max(0)+.002;aa=[]
  for i in inds:
   v,f,*_=ps[i];t=v[f];t=t[np.all(t.max(1)>=lo,axis=1)&np.all(t.min(1)<=hi,axis=1)];aa.append(t)
  for k,a in enumerate(aa):
   for l,b in enumerate(aa[:k+1]):contacts.append(dict(model=name,sign=sg,parts=[inds[k],inds[l]],**audit(a,b,k==l)))
 print('CONTACT',name,[x for x in contacts if x['model']==name and x['strict']],flush=True)
tips=[]
for name,ps in [('before',prior),('trim',trim),('warp',warp)]:
 for sg in [-1,1]:
  fi,fp=view(ps[:7],sg,0,4,True);si,sp=view(ps[:7],sg,1,4,True)
  for d,y in [(1360,418),(1364,419),(1368,420),(1372,421),(1376,422),(1380,423)]:
   sx=int((d-1348)*4);sy=int((y-400)*4);low=sp[sy,sx,0];xs=1270+(np.arange(fi.shape[1])+.5)/4;fd=fp[sy,:,2];md=map_coordinates(dist[sg,0],[np.full(len(xs),y-400-.5),xs-1270-.5],order=1);ok=(xs>low+.05)&((fd>d+.1)|(md>0));tips.append(dict(model=name,sign=sg,side_point=[d,y],side_skin_depth=float(low),feasible_samples=int(ok.sum())))
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,16);canvas=Image.new('RGB',(1480,1250),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,15),'STAGE 01 | Separate covered sclera from outer-corner skin',font=ImageFont.truetype(bold,28),fill='#14283b');dr.text((20,55),'Saved GLBs; fixed materials. Trim removes hidden faces only. Skin warp is an experimental test.',font=small,fill='#34485a')
for col,t in enumerate(['Original reference','Before','Covered sclera trimmed','Local skin warp test']):dr.text((20+365*col,91),t,font=head,fill='#14283b')
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 y=125+k*270;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a')
 for j,a in enumerate([refs[sg,side],view(prior,sg,side,4)[1],view(trim,sg,side,4)[1],view(warp,sg,side,4)[1]]):
  im=Image.fromarray(a);fac=min(345/im.width,225/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+365*j+(345-im.width)//2,y+25))
dr.text((20,1220),'UNAPPROVED | Main lash and original contour are not complete. CPU base-color raster, not UE5.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='unapproved; concealed sclera trim and local skin warp trial',source_sha256=sha((root/'model.glb').read_bytes()),input_sha256=sha(raw),trim_sha256=th,warp_sha256=wh,reference_hashes={p.name:sha(p.read_bytes()) for p in root.glob('ph3*.png')},trim=trimstats,warp_changes=changes,sweep=sweep,contacts=contacts,tip_feasibility=tips,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Static diagnostic only; no rig/morph or UE5. Target face edited only in warp; production untouched.','Trimmed quads not certified for dynamic expressions or gaze. Original vertices retained.','Native masks and registration approximate. Side sample feasibility is a sampled ray test, not complete 3D feasibility.','No new lash built where side-tip visibility remains inconsistent.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',flush=True)
