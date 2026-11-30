"""Textured diagnostic of the retained stage-01 core; never replaces production GLB.
Usage: OPENBLAS_NUM_THREADS=1 python scripts/texture_stage01.py INPUT_ROOT OUTPUT_DIR
Requires the pinned design_stage01.py in the same directory.
"""
import sys,io,copy,tempfile,hashlib
from pathlib import Path
import numpy as np
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
from scipy.optimize import minimize
import trimesh
# Run the exact committed geometry construction, not its separate rendering/report stage.
source=Path(__file__).with_name('design_stage01.py').read_text()
marker='# Render actual arrays using depth-buffer rasterization.'
assert source.count(marker)==1
exec(compile(source.split(marker)[0],str(Path(__file__).with_name('design_stage01.py')),'exec'))
sha=lambda x:hashlib.sha256(x).hexdigest()
unit=_unit
parts=[(body,bf,20)]+new
for sign in [-1,1]:
 w,f,i,q=eye_new(sign)
 parts.extend([(w,f,26 if sign<0 else 28),(i,q,30 if sign<0 else 33)])
scene=trimesh.Scene()
for k,(v,f,m) in enumerate(parts):scene.add_geometry(trimesh.Trimesh(vertices=v,faces=f,process=False),geom_name=f'p{k}_{m}',node_name=f'p{k}_{m}')
proto=scene.export(file_type='glb')
assert sha(proto)=='247fc10ffcf4660b59e5a47a730b07107d824bc0c07890589811bd6ba51b56b1'
# Existing atlas transfer: visible lip ring 2 to fixed face seam.
def basepart(p,mi):
 v=acc(p['attributes']['POSITION']).astype(float);no=acc(p['attributes']['NORMAL']).astype(float)
 if mi==0:
  for t in p.get('targets',[])[:2]:v+=acc(t['POSITION']);no+=acc(t['NORMAL'])
 return v,acc(p['indices']).reshape(-1,3).astype(int),p['material'],acc(p['attributes']['TEXCOORD_0']).astype(float),unit(no)
base=[basepart(p,i) for i in range(3) for p in g['meshes'][i]['primitives']]
def vertex_normals(v,f):
 a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n=np.zeros_like(v)
 for k in range(3):np.add.at(n,f[:,k],a)
 return unit(n)
def ray_hit(loop,d):
 a=loop-center;b=np.roll(a,-1,axis=0)-a;cross=lambda x,y:x[...,0]*y[...,1]-x[...,1]*y[...,0];den=cross(d,b);t=np.divide(cross(a,b),den,out=np.full(len(a),np.nan),where=abs(den)>1e-15);u=np.divide(cross(a,d),den,out=np.full(len(a),np.nan),where=abs(den)>1e-15);mask=(t>0)&(u>=-1e-7)&(u<=1+1e-7);return np.min(t[mask])
uvstats=[];textured=[(body,bf,20,base[0][3],base[0][4])]
for j,(v,f,m) in enumerate(new):
 p=g['meshes'][0]['primitives'][1+2*j];oldv=base[1+2*j][0].copy();oldv[:,1]=abs(oldv[:,1]);olduv=base[1+2*j][3];loop=oldv[320:480,1:];oldouter=oldv[1840:,1:];vv=v.copy();vv[:,1]=abs(vv[:,1]);coords=[]
 for pt in vv[:,1:]:
  rr=np.linalg.norm(pt-center);d=(pt-center)/rr;nr=ray_hit(rimYZ,d);orad=ray_hit(loop,d);outer=ray_hit(oldouter,d);fr=np.clip((rr-nr)/(outer-nr),0,1);coords.append(center+d*(orad+fr*(outer-orad)))
 points=oldv[320:,1:];values=olduv[320:];li=LinearNDInterpolator(points,values);uv=li(np.asarray(coords));bad=~np.isfinite(uv).all(1);uv[bad]=NearestNDInterpolator(points,values)(np.asarray(coords)[bad]);seamids=metas[j]['patch_boundary_vertex_indices'];uv[-len(seamids):]=olduv[seamids]
 vn=vertex_normals(v,f);vn[-len(seamids):]=base[0][4][metas[j]['face_boundary_vertex_indices']]
 uvarea=np.cross(uv[f[:,1]]-uv[f[:,0]],uv[f[:,2]]-uv[f[:,0]]);sgn=np.sign(np.median(uvarea));old_uv=uv.copy();old_flip=int((uvarea*sgn< -1e-10).sum())
 active=set(f[uvarea*sgn<1e-10].ravel())-set(range(len(v)-len(seamids),len(v)))
 for _ in range(2):active.update(int(x) for x in f[np.any(np.isin(f,list(active)),axis=1)].ravel() if x<len(v)-len(seamids))
 active=np.array(sorted(active),int);localf=f[np.any(np.isin(f,active),axis=1)];x0=uv[active].ravel()
 def areas(x):
  z=old_uv.copy();z[active]=x.reshape(-1,2);a=z[localf];return sgn*((a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]))
 if len(active):
  result=minimize(lambda x:np.sum((x-x0)**2),x0,jac=lambda x:2*(x-x0),constraints=[{'type':'ineq','fun':lambda x:areas(x)-1e-8}],method='SLSQP',options={'maxiter':250,'ftol':1e-12})
  if np.min(areas(result.x))>=.99e-8:uv[active]=result.x.reshape(-1,2)
 uvarea=np.cross(uv[f[:,1]]-uv[f[:,0]],uv[f[:,2]]-uv[f[:,0]]);uvstats.append(dict(material=m,vertices=len(v),fallback_vertices=int(bad.sum()),uv_opposite_before=old_flip,max_uv_displacement=float(np.max(np.linalg.norm(uv-old_uv,axis=1))),uv_degenerate=int((abs(uvarea)<1e-10).sum()),uv_opposite_winding=int((uvarea*sgn< -1e-10).sum()),seam_uv_error=float(np.max(abs(uv[-len(seamids):]-olduv[seamids]))),seam_normal_error=float(np.max(abs(vn[-len(seamids):]-base[0][4][metas[j]['face_boundary_vertex_indices']])))));textured.append((v,f,m,uv,vn))
for k,(v,f,m) in enumerate(parts[3:]):
 if m in [26,28]:uv=np.tile([.015,.015],(len(v),1))
 else:uv=np.c_[.5+.48*(v[:,1]-np.sign(v[:,1])*cy)/ry,.5-.48*(v[:,2]-cz)/rz]
 textured.append((v,f,30 if m==33 else m,uv,vertex_normals(v,f)))
# Static diagnostic GLB retains every byte of the original buffer as its prefix.
h={k:copy.deepcopy(g[k]) for k in ['asset','accessors','bufferViews','buffers','images','textures','samplers','materials'] if k in g};bb=bytearray(binbuf);h['meshes']=[];h['nodes']=[];h['scenes']=[{'nodes':[]}];h['scene']=0
def add(a,typ,target):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=target));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(d);return ai
for k,(v,f,m,uv,no) in enumerate(textured):
 pr=dict(attributes=dict(POSITION=add(v,'VEC3',34962),NORMAL=add(no,'VEC3',34962),TEXCOORD_0=add(uv,'VEC2',34962)),indices=add(f.ravel(),'SCALAR',34963),material=m);h['meshes'].append(dict(primitives=[pr]));h['nodes'].append(dict(mesh=k));h['scenes'][0]['nodes'].append(k)
h['buffers'][0]['byteLength']=len(bb);jj=json.dumps(h,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);bb.extend(b'\0'*((-len(bb))%4));glb=struct.pack('<4sII I4s',b'glTF',2,12+8+len(jj)+8+len(bb),len(jj),b'JSON')+jj+struct.pack('<I4s',len(bb),b'BIN\0')+bb
with tempfile.TemporaryDirectory() as td:
 fp=Path(td)/'diagnostic.glb';fp.write_bytes(glb);rr=fp.read_bytes();assert sha(rr)==sha(glb);nn=struct.unpack_from('<I',rr,12)[0];gg=json.loads(rr[20:20+nn]);bbb=rr[28+nn:];assert bbb[:len(binbuf)]==binbuf
 def aa(i):
  x=gg['accessors'][i];b=gg['bufferViews'][x['bufferView']];return np.frombuffer(bbb,dtype='<u4' if x['componentType']==5125 else '<f4',offset=b['byteOffset'],count=x['count']*{'SCALAR':1,'VEC2':2,'VEC3':3}[x['type']]).reshape(x['count'],-1).astype(float if x['componentType']==5126 else int)
 reloaded=[]
 for me,orig in zip(gg['meshes'],textured):
  p=me['primitives'][0];a=p['attributes'];v,f,m,uv,no=aa(a['POSITION']),aa(p['indices']).reshape(-1,3),p['material'],aa(a['TEXCOORD_0']),aa(a['NORMAL']);assert np.array_equal(f,orig[1]) and np.max(abs(v-orig[0]))<4e-8;reloaded.append((v,f,m,uv,no))
for j,(v,f,m,uv,no) in enumerate(reloaded[1:3]):
 a=uv[f[:,1]]-uv[f[:,0]];b=uv[f[:,2]]-uv[f[:,0]];area=a[:,0]*b[:,1]-a[:,1]*b[:,0];sgn=np.sign(np.median(area));uvstats[j]['reloaded_uv_opposite']=int((area*sgn< -1e-10).sum());uvstats[j]['reloaded_uv_degenerate']=int((abs(area)<1e-10).sum());uvstats[j]['reloaded_min_signed_double_area']=float(np.min(area*sgn));assert uvstats[j]['reloaded_uv_opposite']==0 and uvstats[j]['reloaded_uv_degenerate']==0
textures={}
for m in set(p[2] for p in base+reloaded):
 mat=g['materials'][m]['pbrMetallicRoughness'];ix=g['textures'][mat['baseColorTexture']['index']]['source'];bv=g['bufferViews'][g['images'][ix]['bufferView']];o=bv.get('byteOffset',0);textures[m]=np.ascontiguousarray(np.array(Image.open(io.BytesIO(binbuf[o:o+bv['byteLength']])).convert('RGB')))
@njit
def raster(q,f,uv,no,tex,ds,dep,rgb,ids,m,shade,light):
 H,W=dep.shape;th,tw=tex.shape[:2]
 for k in range(len(f)):
  a,b,c=f[k];x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(d)<1e-10 or (not ds and d>=0):continue
  for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
   for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
    u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
    if min(u,w,t)<-1e-7:continue
    z=u*z0+w*z1+t*z2
    if z<=dep[y,x]:continue
    dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
    N=u*no[a]+w*no[b]+t*no[c];lum=.65+.35*max(0.,np.dot(N,light)/max(1e-12,np.sqrt(np.dot(N,N)))) if shade else 1.
    for ch in range(3):rgb[y,x,ch]=np.uint8(lum*((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch]))
def render(parts,ang,size=1600,shade=True):
 t=np.deg2rad(ang);c,s=np.cos(t),np.sin(t);dep=np.full((size,size),-1e9);rgb=np.full((size,size,3),245,np.uint8);ids=np.full((size,size),-1,np.int16);sc=6000*size/960;light=unit(np.array([c*.9,-s*.9,.43]))
 for v,f,m,uv,no in parts:
  q=np.c_[(v[:,1]*c-v[:,0]*s)*sc+size/2,(.425-v[:,2])*sc+size/2,v[:,0]*c+v[:,1]*s];raster(q,f,uv,no,textures[m],g['materials'][m].get('doubleSided',False),dep,rgb,ids,m,shade,light)
 return rgb,ids
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';canvas=Image.new('RGB',(1440,1430),(241,244,246));draw=ImageDraw.Draw(canvas);title=ImageFont.truetype(bold,30);head=ImageFont.truetype(bold,20);small=ImageFont.truetype(font,17)
draw.text((25,18),'STAGE 01 | Existing texture transfer to reconstructed eye mesh',font=title,fill='#14283b');draw.text((25,59),'Unapproved static diagnostic. Original textures unchanged; UV transfer and smooth normals evaluated.',font=small,fill='#34485a')
for j,t in enumerate(['Original reference','Current rigged GLB','New core + existing textures']):draw.text((24+j*470,100),t,font=head,fill='#14283b')
raws=[Image.open(p).convert('RGB').resize((1520,round(3360*1520/2496)),Image.Resampling.LANCZOS) for p in refs];z=1600/960
rows=[(0,(185,495,775,675),'FRONT'),(-90,(500,490,710,675),'SIDE | -90 deg'),(90,(250,490,460,675),'SIDE | +90 deg'),(-45,(190,495,790,675),'OBLIQUE | -45 deg'),(45,(170,495,770,675),'OBLIQUE | +45 deg')];views=[]
for k,(ang,crop,label) in enumerate(rows):
 y=135+k*245;draw.text((24,y),label,font=head,fill='#34485a')
 if ang==0:ref=raws[0].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,760-480/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==-90:ref=raws[2].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,-tx/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==90:ref=raws[1].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,1520-(960-tx)/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 else:ref=None
 a,aid=render(base,ang);b,bid=render(reloaded,ang);views.append(dict(angle=ang,white_pixels=int(np.isin(bid,[26,28]).sum()),iris_pixels=int((bid==30).sum()),base_white=int(np.isin(aid,[26,28]).sum()),base_iris=int((aid==30).sum())))
 for j,im in enumerate([ref,Image.fromarray(a),Image.fromarray(b)]):
  if im is None:draw.text((40,y+100),'No oblique reference',font=small,fill='#77838c');continue
  q=im.crop(tuple(int(round(x*z)) for x in crop));factor=min(438/q.width,210/q.height);q=q.resize((round(q.width*factor),round(q.height*factor)),Image.Resampling.LANCZOS);canvas.paste(q,(24+j*470+(438-q.width)//2,y+28))
draw.text((24,1370),'CPU orthographic raster, actual serialized triangles, bilinear base-color textures and interpolated normals.',font=small,fill='#34485a');draw.text((24,1395),'NOT APPROVED: new UV fit, lash root, side contour, skin/weights/morph integration and UE5 not complete.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(stage='01',status='unapproved textured static diagnostic; retained geometry hash exact; production unchanged',source_sha256=sha(raw),retained_geometry_sha256=sha(proto),diagnostic_sha256=sha(glb),original_buffer_prefix_exact=True,image_count=len(g['images']),material_count=len(g['materials']),uv=uvstats,views=views,diagnostic_reloaded=True,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Existing UV remap is diagnostic; old pigment positions are not final and may distort.','Vertex normal interpolation is not geometric smoothing. No shape improvement claimed.','No rig, skin/morph transfer to diagnostic, no UE5 test; current rigged source remains unchanged.','Retained pre-side-depth static core used because side-depth candidate was not approved.','No new intersection audit; exact retained geometry hash verified.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
