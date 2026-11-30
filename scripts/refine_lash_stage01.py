'''Independent lash refinement from exact preceding diagnostic GLB. Source production untouched.'''
import sys,json,struct,hashlib,io,copy
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2
from scipy.optimize import linprog
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt,gaussian_filter1d,binary_fill_holes
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
from numba import njit
root=Path(sys.argv[1]);inp=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest();raw=inp.read_bytes();assert sha(raw)=='a1bcc33b0a98471ee1e85349335a5b8436725f3f2d7d96cff9b4313d85a0ff6f'
source=(root/'model.glb').read_bytes();assert sha(source)=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);binbuf=raw[28+n:];old_g=copy.deepcopy(g);bb=bytearray(binbuf)
scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520
lateral=lambda x:(np.asarray(x)-760)*scale/6000;depth=lambda x:(np.asarray(x)*scale+tx-480)/6000;height=lambda y:.425-(np.asarray(y)*scale+ty-480)/6000
unit=lambda n:n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-20)
front_box=(1270,400,1400,470);side_box=(1348,400,1432,470)
scripts=Path(__file__).parent;ls=(scripts/'lash_stage01.py').read_text();ind=(scripts/'independent_lash_stage01.py').read_text();ts=(scripts/'texture_stage01.py').read_text()
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=binbuf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
def loadparts():
 p=[]
 for me in g['meshes']:
  q=me['primitives'][0];a=q['attributes'];p.append((acc(a['POSITION']).astype(float),acc(q['indices']).reshape(-1,3).astype(int),q['material'],acc(a['TEXCOORD_0']).astype(float),acc(a['NORMAL']).astype(float)))
 return p
prior=loadparts();mats=[20,31,32,26,30,28,30];original_parts=[(v,f,m,uv,no) for (v,f,_,uv,no),m in zip(prior[:7],mats)]
def texture(m):
 p=g['materials'][m]['pbrMetallicRoughness'];t=p.get('baseColorTexture');
 if not t:return np.uint8(np.array(p['baseColorFactor'][:3]).reshape(1,1,3)*255+.5)
 i=g['textures'][t['index']]['source'];v=g['bufferViews'][g['images'][i]['bufferView']];o=v.get('byteOffset',0);return np.ascontiguousarray(np.asarray(Image.open(io.BytesIO(binbuf[o:o+v['byteLength']])).convert('RGB')))
old_textures={m:texture(m) for m in set(mats)};prevtex={m:texture(m) for m in set(p[2] for p in prior)};textures=old_textures.copy()
exec(ls[ls.index('def refmask'):ls.index('feas=[]')]);exec(ts[ts.index('def vertex_normals'):ts.index('def ray_hit')])
# high-confidence visible eye masks. Manual enclosing contours + neutral/blue predicate.
frontpoly=np.array([[1294,439],[1303,430],[1318,425],[1348,424],[1361,426],[1364,432],[1361,441],[1356,450],[1348,456],[1338,461],[1320,462],[1308,458],[1300,450]])
sidepoly=np.array([[1381,425],[1387,423],[1398,422],[1401,427],[1399,437],[1397,449],[1395,456],[1391,462],[1386,455],[1383,447],[1381,437]])
def eye_mask(a,dark,poly,box):
 r,g,b=a.transpose(2,0,1).astype(float);p=np.zeros(dark.shape,np.uint8);cv2.fillPoly(p,[poly.astype(np.int32)-np.array(box[:2],np.int32)],1);return (p>0)&(~dark)&((b>r+3)|((r-g<17)&(r-b<20)))
front_eye=[eye_mask(a,m,frontpoly,front_box) for a,m in [(fla,flm),(fa,fm)]];side_eye=[eye_mask(a,m,sidepoly,side_box) for a,m in [(sa,sm),(sla,slm)]]
# use exact existing nonpenetration solver, alter width profile based on measured visible aperture.
s=ind[ind.index('traces=['):ind.index('# Native reference pigment')];s=s.replace('P=np.c_[np.repeat(xs,nr),yy.ravel()];Q=', '''fra=[]
 for xx,hi,lo in zip(xs,top,bot):
  lim=1.
  for t in np.linspace(.15,1,18):
   xi=int(xx)-front_box[0];yi=int(hi+t*(lo-hi))-front_box[1]
   if 0<=xi<front_eye[0].shape[1] and 0<=yi<front_eye[0].shape[0] and front_eye[0][yi,xi] and front_eye[1][yi,xi]:lim=max(.18,t-.06);break
  fra.append(lim)
 frac=gaussian_filter1d(np.array(fra),1);yy=top[:,None]+(bot-top)[:,None]*frac[:,None]*np.linspace(0,1,nr)[None,:];print('TRIM',sign,frac.min(),flush=True)
 P=np.c_[np.repeat(xs,nr),yy.ravel()];Q=''' ).replace('target=lower+np.tile(np.linspace(relief,.14,nr),len(xs))','target=lower+np.tile(np.linspace(min(relief,.45),.14,nr),len(xs))');exec(s)
# Higher-resolution derived patch atlases and hard view selection; avoid averaging conflicting projected pigment.
s=ind[ind.index('from scipy.ndimage import gaussian_filter'):ind.index('M_LASH=len')];s=s.replace('frontmask=np.stack([gaussian_filter(a,.55) for a in frontmask]);sidemask=np.stack([gaussian_filter(a,.55) for a in sidemask]);','frontmask=np.stack([distance_transform_edt(a>0)-distance_transform_edt(a==0) for a in frontmask]);sidemask=np.stack([distance_transform_edt(a>0)-distance_transform_edt(a==0) for a in sidemask]);');s=s.replace('alpha[y,x]=max(alpha[y,x],(fw*fval+sw*sval)/(fw+sw))','alpha[y,x]=max(alpha[y,x],min(1.,max(0.,.5+.8*(fval if fw>=sw else sval))))').replace('tex=old_textures[m];cov,other,alpha=','tex=old_textures[m];tex=cv2.resize(tex,(tex.shape[1]*3,tex.shape[0]*3),interpolation=cv2.INTER_CUBIC) if m in [31,32] else tex;cov,other,alpha=');exec(s)
M_LASH=36;textures[36]=prevtex[36];newparts=list(original_parts);lashstats=[]
for sign in [-1,1]:
 for kind,side,relief,tr in traces[:2]:
  v,f,uv,no,Q,stats=strip(np.array(tr),sign,side,relief);newparts.append((v,f,36,uv,no));stats.update(kind=kind,side=sign,quad_indices=Q.tolist());lashstats.append(stats)
# Preserve prior source GLB and original images; append only new accessors and derived textures.
h=copy.deepcopy(g)
def add(a,typ,target):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=target));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(d);return ai
for i in range(7,11):
 v,f,m,uv,no=newparts[i];p=h['meshes'][i]['primitives'][0];p['attributes']=dict(POSITION=add(v,'VEC3',34962),NORMAL=add(no,'VEC3',34962),TEXCOORD_0=add(uv,'VEC2',34962));p['indices']=add(f.ravel(),'SCALAR',34963);h['meshes'][i]['extras']['quad_indices']=lashstats[i-7]['quad_indices']
for i,m in enumerate([20,31,32]):
 st=io.BytesIO();Image.fromarray(textures[m]).save(st,format='PNG');png=st.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(png);vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(png)));im=len(h['images']);h['images'].append(dict(bufferView=vi,mimeType='image/png',name='refined_liner_'+str(i)));t=len(h['textures']);h['textures'].append(dict(source=im));mat=h['meshes'][i]['primitives'][0]['material'];h['materials'][mat]['pbrMetallicRoughness']['baseColorTexture']['index']=t
for m in set(p[2] for p in prior):h['materials'][m].setdefault('extensions',{})['KHR_materials_unlit']={}
h['extensionsUsed']=sorted(set(h.get('extensionsUsed',[])+['KHR_materials_unlit']));bb.extend(b'\0'*((-len(bb))%4));h['buffers'][0]['byteLength']=len(bb);j=json.dumps(h,separators=(',',':')).encode();j+=b' '*((-len(j))%4);newraw=struct.pack('<4sII I4s',b'glTF',2,12+8+len(j)+8+len(bb),len(j),b'JSON')+j+struct.pack('<I4s',len(bb),b'BIN\0')+bb
(out/'diagnostic.glb').write_bytes(newraw);rr=(out/'diagnostic.glb').read_bytes();nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);oldbin=binbuf;binbuf=rr[28+nn:];assert binbuf[:len(oldbin)]==oldbin;candidate=loadparts();assert all(all(np.array_equal(x[i],y[i]) for i in [0,1,3,4]) for x,y in zip(prior[:7],candidate[:7]));newtex={m:texture(m) for m in set(p[2] for p in candidate)}
# Reference masks and rendered appearance: compare directly with previous diagnostic (not pigment-only baseline).
exec(ts[ts.index('@njit\ndef raster('):ts.index("font='/usr/share/fonts")]);
def native(ps,tex,s,side):
 box=side_box if side else front_box;shape=(box[3]-box[1],box[2]-box[0]);z=np.full(shape,-1e9);ids=np.full(shape,-1,np.int16);rgb=np.full((*shape,3),245,np.uint8)
 for i,(v,f,m,uv,no) in enumerate(ps):
  q=rawcoords(v,s);q=q[:,[2,1,0]] if side else q;q[:,:2]-=box[:2];raster(q,f,uv,no,tex[m],True,z,rgb,ids,i,False,np.array([1.,0,0]))
 return ids,rgb
metrics=[]
for s in [-1,1]:
 for side in [False,True]:
  mask=([sm,slm] if side else [flm,fm])[int(s>0)];eye=(side_eye if side else front_eye)[int(s>0)]
  for label,ps,tt in [('previous',prior,prevtex),('new',candidate,newtex)]:
   ids,rgb=native(ps,tt,s,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);metrics.append(dict(sign=s,side=side,mesh=label,eye_pixels=int(eye.sum()),eye_overlap=int((eye&np.isin(ids,[3,4,5,6])).sum()),lash_over_eye=int((eye&(ids>=7)).sum()),white=int(np.isin(ids,[3,5]).sum()),iris=int(np.isin(ids,[4,6]).sum()),dark_iou=float((dark&mask).sum()/max(1,(dark|mask).sum()))))
print('METRICS',metrics,flush=True)
validation=(scripts/'curvature_stage01.py').read_text();exec(validation[validation.index('from shapely.strtree import STRtree\n@njit'):validation.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in range(7,11):
 A=candidate[i][0][candidate[i][1]];lo=A.min((0,1));hi=A.max((0,1));D=np.concatenate([v[f] for v,f,*_ in candidate[:7]]);D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];contacts.append(dict(i=i,base=audit(A,D),self=audit(A,A,True)))
 for k0 in range(7,i):contacts.append(dict(i=i,j=k0,mutual=audit(A,candidate[k0][0][candidate[k0][1]])))
print('CONTACT',contacts,flush=True)
def view(ps,tex,ang,size=960,solid=False):
 t=np.deg2rad(ang);c,s=np.cos(t),np.sin(t);z=np.full((size,size),-1e9);ids=np.full(z.shape,-1,np.int16);rgb=np.full((*z.shape,3),245,np.uint8);sc=6000*size/960
 for i,(v,f,m,uv,no) in enumerate(ps):
  q=np.c_[(v[:,1]*c-v[:,0]*s)*sc+size/2,(.425-v[:,2])*sc+size/2,v[:,0]*c+v[:,1]*s];tt=tex[m] if not solid else np.array([[[224,174,155] if i<3 else [246,246,245] if i in [3,5] else [69,142,189] if i in [4,6] else [44,14,12]]],np.uint8);raster(q,f,uv,no,tt,g['materials'][m].get('doubleSided',False),z,rgb,ids,i,False,np.array([1.,0,0]))
 return rgb,ids
vis=[]
for size,angles in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for ang in angles:
  _,a=view(prior,prevtex,ang,size);_,b=view(candidate,newtex,ang,size);vis.append(dict(size=size,angle=ang,white_before=int(np.isin(a,[3,5]).sum()),white_after=int(np.isin(b,[3,5]).sum()),iris_before=int(np.isin(a,[4,6]).sum()),iris_after=int(np.isin(b,[4,6]).sum()),closed_background=int((binary_fill_holes(b>=0,structure=np.ones((3,3)))&(b<0)).sum())))
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';im=Image.new('RGB',(1440,1250),(246,247,249));d=ImageDraw.Draw(im);title=ImageFont.truetype(bold,29);head=ImageFont.truetype(bold,18);small=ImageFont.truetype(font,16);d.text((20,15),'STAGE 01 | Independent lash aperture / sharp liner',font=title,fill='#14283b');d.text((20,54),'Reference / previous / refined / geometry. CPU base-color preview, not UE5.',font=small,fill='#34485a')
for i,label in enumerate(['Reference','Previous','Refined','Separate geometry']):d.text((20+355*i,92),label,font=head,fill='#14283b')
raws=[Image.open(root/p).convert('RGB').resize((1520,round(3360*1520/2496)),Image.Resampling.LANCZOS) for p in ['ph3_00078_.png','ph3_00084_.png','ph3_00084_1.png']];sz=1600;z=sz/960
for row,(ang,crop) in enumerate([(0,(185,495,775,675)),(-90,(500,490,710,675)),(90,(250,490,460,675)),(-45,(190,495,790,675)),(45,(170,495,770,675))]):
 y=120+row*220;d.text((20,y),f'VIEW {ang:+d} deg',font=head,fill='#34485a');ref=None
 if ang==0:ref=raws[0].transform((sz,sz),Image.Transform.AFFINE,(1/(scale*z),0,760-480/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==-90:ref=raws[2].transform((sz,sz),Image.Transform.AFFINE,(1/(scale*z),0,-tx/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==90:ref=raws[1].transform((sz,sz),Image.Transform.AFFINE,(1/(scale*z),0,1520-(960-tx)/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 for i,a in enumerate([ref,Image.fromarray(view(prior,prevtex,ang,sz)[0]),Image.fromarray(view(candidate,newtex,ang,sz)[0]),Image.fromarray(view(candidate,newtex,ang,sz,True)[0])]):
  if a is None:continue
  a=a.crop(tuple(round(x*z) for x in crop));fac=min(335/a.width,180/a.height);a=a.resize((round(a.width*fac),round(a.height*fac)),Image.Resampling.LANCZOS);im.paste(a,(20+i*355+(335-a.width)//2,y+28))
d.text((20,1220),'UNAPPROVED STATIC DIAGNOSTIC | approximate registration, no rig/morph or engine integration.',font=small,fill='#763b2d');im.save(out/'comparison.png')
report=dict(status='unapproved independent lash refinement',input_sha256=sha(raw),production_sha256=sha(source),output_sha256=sha(rr),base_geometry_exact=True,input_buffer_prefix_exact=True,reference_aperture=dict(front_polygon=frontpoly.tolist(),side_polygon=sidepoly.tolist(),method='manual approximate enclosing polygons and neutral/blue color predicate, not complete segmentation'),lash=lashstats,pigment=pigment_stats,contacts=contacts,native_metrics=metrics,render_metrics=vis,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Approximate camera registration; no full aperture segmentation.','Unlit CPU base-color; no UE5 or rig/morph integration.','Intentional open ribbon boundaries; no production replacement.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['output_sha256'],flush=True)
