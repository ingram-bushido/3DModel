"""Shared four-view head registration and rigid eye-placement trials. Both unapproved.
Usage: OPENBLAS_NUM_THREADS=1 python placement_stage01.py INPUT_ROOT JOINT_GLB OUTPUT_DIR collar|distributed
Requires the pinned joint-profile diagnostic and adjacent texture/curvature scripts.
No production GLB modification. Both side references are mirror-equivalent, not independent samples.
"""
import sys,json,struct,hashlib,io
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_fill_holes
from scipy.optimize import least_squares
# Combine two independently executed trials into one fixed comparison and report.
# Usage: python placement_stage01.py combine COLLAR_OUTPUT DISTRIBUTED_OUTPUT FINAL_OUTPUT
if len(sys.argv)==5 and sys.argv[1]=='combine':
 a,b,dest=map(Path,sys.argv[2:]);dest.mkdir(parents=True,exist_ok=True)
 A=json.loads((a/'report.json').read_text());B=json.loads((b/'report.json').read_text());assert A['trial']=='collar' and B['trial']=='distributed' and A['common_registration']==B['common_registration']
 h=lambda x:hashlib.sha256(x).hexdigest();im1=Image.open(a/'comparison.png').convert('RGB');im2=Image.open(b/'comparison.png').convert('RGB');assert im1.size==im2.size==(1440,1070)
 # Preserve the original native-coordinate renders, replace column 4 with the other actual trial.
 canvas=im1.copy();canvas.paste(im2.crop((730,130,1085,1000)),(1085,130));dr=ImageDraw.Draw(canvas);bg=(246,247,249);font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,18);small=ImageFont.truetype(font,16)
 dr.rectangle((0,0,1439,125),fill=bg);dr.text((20,16),'STAGE 01 | Shared registration: two placement trials',font=ImageFont.truetype(bold,28),fill='#14283b');dr.text((20,56),'One scale and height origin. Both trials improve position but fail outer eyelid connection.',font=small,fill='#34485a')
 for j,label in enumerate(['Original reference','Before | common fit','Trial A | rigid core','Trial B | distributed']):dr.text((20+j*355,96),label,font=head,fill='#14283b')
 # Mark actual 3D worst-edge midpoints in the existing render crop coordinates.
 sc,dy,dx,ds=A['common_registration'];rate=6000*(2496/1520)/3.187733459448194
 for col,rep in [(2,A),(3,B)]:
  for row,(view,box) in enumerate([(0,(1070,395,1425,485)),(1,(1340,395,1440,485)),(2,(1340,395,1440,485))]):
   for e in rep['worst_saved_edges']:
    if view==1 and e['part']!=2:continue
    if view==2 and e['part']!=1:continue
    x,y,z=e['position'];u=1248+y*rate if view==0 else (x*6000+480+2087.645979287237)/3.187733459448194*(2496/1520);v=((.425-z)*6000+480+260.7883875466915)/3.187733459448194*(2496/1520)
    u=u*sc+(1-sc)*1248+(dx if view==0 else ds);v=v*sc+(1-sc)*400+dy;w0=box[2]-box[0];h0=box[3]-box[1];fac=min(335/w0,245/h0);w=round(w0*fac);hh=round(h0*fac);px=20+col*355+(335-w)//2+(u-box[0])*fac;py=130+row*290+25+(245-hh)//2+(v-box[1])*fac
    if 0<=u-box[0]<w0 and 0<=v-box[1]<h0:dr.ellipse((px-7,py-7,px+7,py+7),outline='#e43d36',width=3)
 dr.rectangle((0,1000,1439,1069),fill=bg);dr.text((20,1009),'RED CIRCLE: actual edge with the largest adjacent-face angle. Both trials: 8 strict triangle crossings.',font=small,fill='#763b2d');dr.text((20,1037),'REJECTED | No production replacement. Static CPU preview; no rig, morph or UE5 test.',font=small,fill='#763b2d');canvas.save(dest/'comparison.png')
 r=dict(status='stage01 not approved; both placement trials rejected; keep original and prior diagnostic',production_sha256=A['production_sha256'],input_sha256=A['input_sha256'],reference_hashes=A['reference_hashes'],common_registration=A['common_registration'],fit_stats=A['fit_stats'],delta_model_units=A['delta_model_units'],trial_A=A,trial_B=B,comparison_sha256=h((dest/'comparison.png').read_bytes()),script_sha256=h(Path(__file__).read_bytes()),replay_match_against_first_runs={'trial_A_glb':A['output_sha256']=='44244c987e7a0c1a9029ad74b704acaa2155e45292fddd1e7d3f7649f95ee97d','trial_A_preview':A['comparison_sha256']=='f39c3e2682c2724d044d05c177bb5d215a89ec43a1a308d7ba315835bc1380c7','trial_B_glb':B['output_sha256']=='126420332e278fb6cb6f56895962354ab952b2604338659f4b5050ac98c1a855','trial_B_preview':B['comparison_sha256']=='1c957cff8e9bbcf53caa8bed1ae896f1b1a48fe4661e6758bbd438a09d9acbdb'},decision='Shared orthographic registration is a useful diagnostic only. Rejected both existing-connectivity displacement trials; exact worst folds are on the outer eyelid collar edges 564/565 and 567/568. Preserve visible eye and iris shape, design a new three-dimensional transition with adequate spacing around the measured placement, do not reuse the old collar correspondence. The mask centroid offset is not an independently verified anatomical 3D landmark.')
 (dest/'report.json').write_text(json.dumps(r,indent=2)+'\n');print('COMBINED',r['comparison_sha256'],r['script_sha256']);sys.exit(0)

root=Path(sys.argv[1]); p=Path(sys.argv[2]); out=Path(sys.argv[3]); out.mkdir(parents=True,exist_ok=True); mode=sys.argv[4]; assert mode in ('collar','distributed');raw=p.read_bytes(); n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=raw[28+n:];sha=lambda x:hashlib.sha256(x).hexdigest();assert sha(raw)=='762ed184ce267ef7fc2ebeaa9eed07c4c46416120ecc94b064f169a34a5558fa'
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
parts=[]
for m in g['meshes']:
 pr=m['primitives'][0];a=pr['attributes'];parts.append((acc(a['POSITION']).astype(float),acc(pr['indices']).reshape(-1,3).astype(int),pr['material'],acc(a['TEXCOORD_0']).astype(float),acc(a['NORMAL']).astype(float)))
scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate=6000*k/scale;cx=1248.;cy=400.
def rawcoords(v,sign=1):return np.c_[v[:,1]*sign*rate+cx,((.425-v[:,2])*6000+480-ty)/scale*(2496/1520),(v[:,0]*6000+480-tx)/scale*(2496/1520)]
def project(v,view):
 q=rawcoords(v, -1 if view in (2,3) else 1)
 if view in (1,2):q=q[:,[2,1,0]]
 if view==3:q[:,2]*=-1
 return q
names=['ph3_00078_.png','ph3_00084_1.png','ph3_00084_.png','ph3_00087_.png']; images=[];masks=[];data=[];assert [sha((root/name).read_bytes()) for name in names]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3', 'a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9', 'd2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22', '04273b9e8fc4b114f2e0bb458bdc57d4b404cb2f9d6101f496288524534bb842'];assert sha((root/'model.glb').read_bytes())=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da';v,f,*_=parts[0];edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);rows=np.arange(110,700,dtype=float)+.5
for j,name in enumerate(names):
 im=Image.open(root/name).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if j==2 else im;images.append(im);a=np.asarray(im).astype(np.int16);mask=(a.max(2)-a.min(2)>15)|(a.min(2)<215);n,l,st,c=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8);mask=binary_fill_holes(l==1+np.argmax(st[1:,4]));masks.append(mask);q=project(v,j);A=q[edges[:,0],:2];B=q[edges[:,1],:2];sel=(np.maximum(A[:,1],B[:,1])>110)&(np.minimum(A[:,1],B[:,1])<700);A=A[sel];B=B[sel];ext=[]
 for y in rows:
  ok=(np.minimum(A[:,1],B[:,1])<=y)&(np.maximum(A[:,1],B[:,1])>y);a=A[ok];b=B[ok];x=a[:,0]+(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1]);ext.append([x.min(),x.max()] if len(x) else [np.nan,np.nan])
 ext=np.array(ext);good=np.isfinite(ext).all(1)
 def ref(ys):
  z=[]
  for y in ys:
   x=np.where(mask[int(y)])[0];z.append([x.min()+.5,x.max()+.5] if len(x) else [np.nan,np.nan])
  return np.array(z)
 # Separate entire eye/ear region and hold out a contiguous forehead section.
 train=np.r_[np.arange(180,250,4),np.arange(295,385,4),np.arange(500,585,4),np.arange(620,660,4)]+.5
 test=np.r_[np.arange(252,292,3),np.arange(182,250,4),np.arange(297,385,4),np.arange(502,585,4),np.arange(622,660,4)]+.5
 data.append((rows[good],ext[good],train,ref(train),test,ref(test)))

def pred(j,p,y):
 sc,dx,dy=p;r,e,*_=data[j];yy=(y-cy-dy)/sc+cy;return np.c_[np.interp(yy,r,e[:,0]),np.interp(yy,r,e[:,1])]*sc+(1-sc)*cx+dx
# Joint camera model: common scale and vertical offset; shared front/back horizontal translation
# and shared right/mirrored-left horizontal translation. Front/back mirrored reference centers may differ.
def par(x,j):return [x[0],x[2] if j in (0,3) else x[3],x[1]]
def residual(x):return np.concatenate([(pred(j,par(x,j),d[2])-d[3]).ravel() for j,d in enumerate(data)])
fit=least_squares(residual,[1,7,0,-15],bounds=([.9,-40,-40,-60],[1.1,40,40,60]),loss='soft_l1',f_scale=3.)
print('JOINT',fit.x,flush=True)
for j,d in enumerate(data):
 ind=least_squares(lambda p:(pred(j,p,d[2])-d[3]).ravel(),[1,0,0],bounds=([.9,-60,-50],[1.1,60,50]),loss='soft_l1',f_scale=3.)
 print(j,'independent',ind.x,'holdout old/joint/ind',*[np.mean(abs(pred(j,p,d[4])-d[5])) for p in ([1,0,0],par(fit.x,j),ind.x)],flush=True)
from numba import njit
s=(Path(__file__).with_name('texture_stage01.py')).read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')])
tex={}
for v,f,m,uv,no in parts:
 if m in tex:continue
 mat=g['materials'][m]['pbrMetallicRoughness'];t=mat.get('baseColorTexture')
 if t is None:tex[m]=np.uint8(np.array(mat['baseColorFactor'][:3]).reshape(1,1,3)*255+.5)
 else:
  i=g['textures'][t['index']]['source'];b=g['bufferViews'][g['images'][i]['bufferView']];o=b.get('byteOffset',0);tex[m]=np.ascontiguousarray(np.asarray(Image.open(io.BytesIO(buf[o:o+b['byteLength']])).convert('RGB')))
def render(ps,view,box,params,solid=False):
 sc,dx,dy=params;shape=(box[3]-box[1],box[2]-box[0]);dep=np.full(shape,-1e9);ids=np.full(shape,-1,np.int16);rgb=np.full((*shape,3),245,np.uint8)
 for i,(v,f,m,uv,no) in enumerate(ps):
  q=project(v,view);q[:,:2]=q[:,:2]*sc+(1-sc)*np.array([cx,cy])+np.array([dx,dy]);q[:,:2]-=box[:2];a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<shape[1])&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<shape[0]);tt=tex[m] if not solid else np.array([[[224,174,155] if i<3 else [246,246,245] if i in [3,5] else [69,142,189] if i in [4,6] else [44,14,12]]],np.uint8);raster(q,f[keep],uv,no,tt,True,dep,rgb,ids,i,False,np.array([1.,0,0]))
 return ids,rgb
# Native high-confidence mask; same approximate reference boundaries as prior tests.
fp=np.array([[1294,439],[1303,430],[1318,425],[1348,424],[1361,426],[1364,432],[1361,441],[1356,450],[1348,456],[1338,461],[1320,462],[1308,458],[1300,450]])
sp=np.array([[1381,425],[1387,423],[1398,422],[1401,427],[1399,437],[1397,449],[1395,456],[1391,462],[1386,455],[1383,447],[1381,437]])
boxes=[(1265,395,1410,485),(1340,395,1440,485),(1340,395,1440,485),(1080,395,1231,485)]
def eye_ref(j,box,mirrorfront=False):
 img=images[j];a=np.asarray(img.crop(box)).astype(float);r,gg,b=a.transpose(2,0,1);dark=(r<135)&(gg<70)&(b<70)&(r>b*1.18);poly=(fp if j==0 else sp).copy();
 if mirrorfront:poly[:,0]=2496-poly[:,0]
 mask=np.zeros(dark.shape,np.uint8);cv2.fillPoly(mask,[poly.astype(np.int32)-np.array(box[:2],np.int32)],1);return (mask>0)&(~dark)&((b>r+3)|((r-gg<17)&(r-b<20)))
def stats(mask,box):
 y,x=np.where(mask);return dict(count=len(x),bbox=[float(x.min()+box[0]),float(y.min()+box[1]),float(x.max()+box[0]),float(y.max()+box[1])],centroid=[float(x.mean()+box[0]+.5),float(y.mean()+box[1]+.5)]) if len(x) else dict(count=0,bbox=None,centroid=None)
checks=[];shifts=[]
for j,box in [(0,boxes[0]),(0,boxes[3]),(1,boxes[1]),(2,boxes[2])]:
 ref=eye_ref(j,box,box==boxes[3]);ids,im=render(parts,j,box,par(fit.x,j));eye=np.isin(ids,[3,4,5,6]);a=stats(ref,box);b=stats(eye,box);d=np.array(a['centroid'])-np.array(b['centroid']);shifts.append(d);checks.append(dict(view=j,box=box,reference=a,baseline=b,offset=d.tolist(),overlap=int((ref&eye).sum()),lash_overlap=int((ref&(ids>=7)).sum())));print('EYE',checks[-1],flush=True)
from shapely.geometry import Polygon
# test exact rigid shift of common core and white/iris. Native mask centroids are a diagnostic target, not camera truth.
ss=np.array(shifts);d=np.array([ss[2:,0].mean(),(ss[0,0]-ss[1,0])/2,-ss[:,1].mean()])/(rate*fit.x[0]);print('DISPLACEMENT',d,flush=True)
for j in [1,2]:
 v=parts[j][0];s=-1 if j==1 else 1;n=(len(v)-560)//2;delta=d*np.array([1,s,1]);inner=Polygon((v[480:560]+delta)[:,1:]);outer=Polygon(v[-n:,1:]);print('core polygon',j,inner.is_valid,outer.is_valid,outer.covers(inner),'outside area',inner.difference(outer).area,flush=True)

if mode=='collar':
 from scipy.sparse import lil_matrix
 from collections import defaultdict
 import copy
 unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
 def norm(v,f):return unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
 def edgemap(f):
  e=defaultdict(list)
  for i,t in enumerate(f):
   for a,b in zip(t,np.roll(t,-1)):e[tuple(sorted([int(a),int(b)]))].append(i)
  return e
 body,bf,*_=parts[0];bn=norm(body,bf);bed=defaultdict(list)
 for i,t in enumerate(bf):
  for a,b in zip(t,np.roll(t,-1)):bed[tuple(sorted([tuple(body[a]),tuple(body[b])]))].append(i)
 candidate=list(parts);curvature=[]
 for j in [1,2]:
  v,f,m,uv,no=parts[j];s=-1 if j==1 else 1;n=(len(v)-560)//2;delta=d*np.array([1,s,1]);q=v.copy();q[:560]+=delta;free=np.arange(560,560+n);q[free]+=delta*.4;seam=np.arange(len(v)-n,len(v));mp={int(k):i for i,k in enumerate(free)};ed=edgemap(f);pairs=np.array([a for a in ed.values() if len(a)==2]);local=np.array([a for a in pairs if any(k in mp for k in f[a].ravel())]);sf=[];bt=[]
  for (a,b),ids0 in ed.items():
   if len(ids0)==1 and a>=seam[0] and b>=seam[0]:
    found=bed[tuple(sorted([tuple(v[a]),tuple(v[b])]))];assert len(found)==1;sf.append(ids0[0]);bt.append(found[0])
  sf=np.array(sf);bt=np.array(bt);faces=np.where(np.any(np.isin(f,free),axis=1))[0];z0=q*1000;x0=z0[free].copy();orig=v*1000;ar0=np.cross(orig[f[faces,1]]-orig[f[faces,0]],orig[f[faces,2]]-orig[f[faces,0]])[:,0]
  def res(x):
   z=z0.copy();z[free]=x.reshape(-1,3);nn=norm(z,f);dn=nn[local[:,0]]-nn[local[:,1]];sn=nn[sf]-bn[bt];ar=np.cross(z[f[faces,1]]-z[f[faces,0]],z[f[faces,2]]-z[f[faces,0]])[:,0];return np.r_[(dn*(1+3*np.sum(dn*dn,axis=1)[:,None])).ravel(),(1.8*sn*(1+3*np.sum(sn*sn,axis=1)[:,None])).ravel(),15*np.maximum(.15*ar0-ar,0)/np.maximum(ar0,.002),.15*(x-x0.ravel())]
  spm=lil_matrix((len(res(x0.ravel())),len(x0.ravel())),dtype=np.int8);row=0
  for a,b in local:
   ks=[mp[k] for k in np.unique(np.r_[f[a],f[b]]) if k in mp];spm[row:row+3,[3*k+t for k in ks for t in range(3)]]=1;row+=3
  for a in sf:
   ks=[mp[k] for k in f[a] if k in mp];spm[row:row+3,[3*k+t for k in ks for t in range(3)]]=1;row+=3
  for a in faces:
   ks=[mp[k] for k in f[a] if k in mp];spm[row,[3*k+t for k in ks for t in range(3)]]=1;row+=1
  for k in range(x0.size):spm[row+k,k]=1
  op=least_squares(res,x0.ravel(),jac_sparsity=spm.tocsr(),bounds=(x0.ravel()-3,x0.ravel()+3),max_nfev=100,ftol=1e-7,gtol=1e-7);q[free]=op.x.reshape(-1,3)/1000
  def angles(v):
   nn=norm(v,f);a=np.degrees(np.arccos(np.clip((nn[pairs[:,0]]*nn[pairs[:,1]]).sum(1),-1,1)));b=np.degrees(np.arccos(np.clip((nn[sf]*bn[bt]).sum(1),-1,1)));cr=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);return dict(internal_max=float(a.max()),internal_p95=float(np.percentile(a,95)),seam_max=float(b.max()),nonpositive_front=int((cr[:,0]<=0).sum()),degenerate=int((np.linalg.norm(cr,axis=1)<1e-12).sum()))
  curvature.append(dict(part=j,before=angles(v),after=angles(q),solver_success=bool(op.success),evaluations=op.nfev,seam_max_error=float(np.max(abs(q[seam]-v[seam])))));print('COLLAR',curvature[-1],flush=True)
  nn=np.zeros_like(q);ar=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
  for k in range(3):np.add.at(nn,f[:,k],ar)
  nn=unit(nn);nn[seam]=no[seam];candidate[j]=(q,f,m,uv,nn)
 for j in range(3,11):
  v,f,m,uv,no=parts[j];sg=int(np.sign(v[:,1].mean()));candidate[j]=(v+d*np.array([1,sg,1]),f,m,uv,no)

else:
 from shapely.geometry import Polygon,MultiPoint
 from scipy.sparse import coo_matrix
 from scipy.sparse.linalg import spsolve
 from scipy.spatial import cKDTree
 from collections import defaultdict
 import copy
 unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
 def norm(v,f):return unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
 def edgemap(f):
  e=defaultdict(list)
  for i,t in enumerate(f):
   for a,b in zip(t,np.roll(t,-1)):e[tuple(sorted([int(a),int(b)]))].append(i)
  return e
 # Common covered sclera is a matched projection with lid. Pin every triangle under the full iris, not just pupil.
 body,bf,*_=parts[0];bn=norm(body,bf);bed=defaultdict(list)
 for i,t in enumerate(bf):
  for a,b in zip(t,np.roll(t,-1)):bed[tuple(sorted([tuple(body[a]),tuple(body[b])]))].append(i)
 can=list(parts);details=[]
 for j in [1,2]:
  si=3 if j==1 else 5;ii=si+1;v,f,m,uv,no=parts[j];w,wf,wm,wuv,wno=parts[si];iv,iff,im,iuv,ino=parts[ii];sg=-1 if j==1 else 1;delta=d*np.array([1,sg,1]);n=(len(v)-560)//2
  # Match all lid-ring vertices to the covered sclera by exact projected position.
  dist,mp=cKDTree(v[:560,1:]).query(w[:,1:]);match=np.where(dist<1e-9)[0];assert len(match)==560 and len(np.unique(mp[match]))==560
  iris=MultiPoint(iv[:,1:]).convex_hull;pin=set(range(80));hits=[]
  for fi,t in enumerate(wf):
   if Polygon(w[t,1:]).intersection(iris).area>1e-16:
    hits.append(fi)
    pin.update(int(mp[k]) for k in t if dist[k]<1e-9)
  # Use true surface-edge lengths to propagate a smooth scalar displacement from fixed inner region to original seam.
  pin=np.array(sorted(pin),int);seam=np.arange(len(v)-n,len(v));free=np.setdiff1d(np.arange(len(v)),np.r_[pin,seam]);ef=edgemap(f);row=[];col=[];val=[]
  for a,b in ef:
   weight=1/max(np.linalg.norm(v[a]-v[b]),1e-5)
   row.extend([a,b,a,b]);col.extend([a,b,b,a]);val.extend([weight,weight,-weight,-weight])
  L=coo_matrix((val,(row,col)),shape=(len(v),len(v))).tocsr();u=np.zeros(len(v));u[pin]=1;u[free]=spsolve(L[free][:,free],-L[free][:,pin]@np.ones(len(pin)));u=np.clip(u,0,1);u=u*u*(3-2*u)
  q=v+u[:,None]*delta;ww=w.copy();ww+=delta;ww[match]=w[match]+u[mp[match],None]*delta
  assert np.allclose(ww[:441]-w[:441],delta,atol=1e-12)
  # All triangles intersecting the iris are pinned; iris translation preserves its exact underlying triangle offsets.
  assert np.allclose((ww-w)[wf[hits]],delta,atol=1e-12)
  def vn(q,f,old,seam=None):
   n0=np.zeros_like(q);a=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
   for k in range(3):np.add.at(n0,f[:,k],a)
   n0=unit(n0)
   if seam is not None:n0[seam]=old[seam]
   return n0
  can[j]=(q,f,m,uv,vn(q,f,no,seam));can[si]=(ww,wf,wm,wuv,vn(ww,wf,wno));can[ii]=(iv+delta,iff,im,iuv,ino)
  for l in ([7,8] if j==1 else [9,10]):
   lv,lf,lm,lu,ln=parts[l];can[l]=(lv+delta,lf,lm,lu,ln)
  pairs=np.array([a for a in ef.values() if len(a)==2]);sf=[];bt=[]
  for (a,b),ids in ef.items():
   if len(ids)==1 and a>=seam[0] and b>=seam[0]:
    k=bed[tuple(sorted([tuple(v[a]),tuple(v[b])]))];assert len(k)==1;sf.append(ids[0]);bt.append(k[0])
  def ang(q):
   nn=norm(q,f);a=np.degrees(np.arccos(np.clip((nn[pairs[:,0]]*nn[pairs[:,1]]).sum(1),-1,1)));b=np.degrees(np.arccos(np.clip((nn[sf]*bn[bt]).sum(1),-1,1)));cr=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]]);return dict(internal_max=float(a.max()),internal_p95=float(np.percentile(a,95)),seam_max=float(b.max()),nonpositive_front=int((cr[:,0]<=0).sum()),degenerate=int((np.linalg.norm(cr,axis=1)<1e-12).sum()))
  details.append(dict(part=j,pinned_lid_vertices=len(pin),free_vertices=len(free),matched_white_vertices=len(match),iris_support_triangles=len(hits),before=ang(v),after=ang(q),seam_max_error=float(np.max(abs(q[seam]-v[seam])))));print('DISTRIBUTED',details[-1],flush=True)

 candidate=can;curvature=details

h=copy.deepcopy(g);bb=bytearray(buf)
def add(a):
 a=np.ascontiguousarray(a,dtype='<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34962));ai=len(h['accessors']);h['accessors'].append(dict(bufferView=vi,componentType=5126,count=len(a),type='VEC3',min=a.min(0).tolist(),max=a.max(0).tolist()));return ai
for j in range(1,11):
 a=h['meshes'][j]['primitives'][0]['attributes'];a['POSITION']=add(candidate[j][0]);a['NORMAL']=add(candidate[j][4])
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb
(out/'diagnostic.glb').write_bytes(rr);rr=(out/'diagnostic.glb').read_bytes();n=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+n]);origbuf=buf;buf=rr[28+n:];assert buf[:len(origbuf)]==origbuf;reloaded=[]
for m in g['meshes']:
 p0=m['primitives'][0];a=p0['attributes'];reloaded.append((acc(a['POSITION']).astype(float),acc(p0['indices']).reshape(-1,3).astype(int),p0['material'],acc(a['TEXCOORD_0']).astype(float),acc(a['NORMAL']).astype(float)))
assert all(np.array_equal(a,b) for a,b in zip(reloaded[0],parts[0]) if isinstance(a,np.ndarray));assert all(np.array_equal(reloaded[j][1],parts[j][1]) and np.array_equal(reloaded[j][3],parts[j][3]) for j in range(11));print('SAVED',sha(rr),flush=True)
newchecks=[]
for chk in checks:
 j=chk['view'];box=chk['box'];ref=eye_ref(j,box,box==boxes[3]);ids,im=render(reloaded,j,box,par(fit.x,j));eye=np.isin(ids,[3,4,5,6]);a=stats(ref,box);b=stats(eye,box);newchecks.append(dict(view=j,box=box,reference=a,candidate=b,offset=(np.array(a['centroid'])-np.array(b['centroid'])).tolist() if b['centroid'] else None,overlap=int((ref&eye).sum()),lash_overlap=int((ref&(ids>=7)).sum())));print('NEW',newchecks[-1],flush=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';title=ImageFont.truetype(bold,28);head=ImageFont.truetype(bold,18);small=ImageFont.truetype(font,16);canvas=Image.new('RGB',(1440,1070),(246,247,249));dr=ImageDraw.Draw(canvas);dr.text((20,16),'STAGE 01 | Shared 4-view registration and eye placement',font=title,fill='#14283b');dr.text((20,56),('One scale and vertical origin. Rigid eye/lash displacement; outer collar rebuilt. Static diagnostic.' if mode=='collar' else 'One scale and vertical origin. Visible eye/iris rigid; displacement distributed over lid. Static diagnostic.'),font=small,fill='#34485a')
for j,l in enumerate(['Original reference','Before | common fit',('After | translated core' if mode=='collar' else 'After | distributed shift'),'After | geometry IDs']):dr.text((20+j*355,96),l,font=head,fill='#14283b')
for row,(j,box,label) in enumerate([(0,(1070,395,1425,485),'FRONT'),(1,(1340,395,1440,485),'RIGHT PROFILE'),(2,(1340,395,1440,485),'LEFT PROFILE (mirrored)')]):
 y=130+row*290;dr.text((20,y),label,font=head,fill='#34485a');_,a=render(parts,j,box,par(fit.x,j));_,b=render(reloaded,j,box,par(fit.x,j));_,c=render(reloaded,j,box,par(fit.x,j),True)
 for k,im in enumerate([images[j].crop(box),Image.fromarray(a),Image.fromarray(b),Image.fromarray(c)]):
  fac=min(335/im.width,245/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+k*355+(335-im.width)//2,y+25+(245-im.height)//2))
dr.text((20,1014),'NOT APPROVED | Common registration remains approximate. No rig/morph/UE5 integration.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
fit_stats=[]
for j,da in enumerate(data):fit_stats.append(dict(view=names[j],training_mae=float(np.mean(abs(pred(j,par(fit.x,j),da[2])-da[3]))),holdout_old_mae=float(np.mean(abs(pred(j,[1,0,0],da[4])-da[5]))),holdout_joint_mae=float(np.mean(abs(pred(j,par(fit.x,j),da[4])-da[5]))),holdout_count=int(da[5].size)))
report=dict(status='unapproved; shared registration and translated eye assembly trial',trial=mode,reference_hashes={name:sha((root/name).read_bytes()) for name in names},production_sha256=sha((root/'model.glb').read_bytes()),input_sha256=sha(raw),output_sha256=sha(rr),common_registration=fit.x.tolist(),fit_stats=fit_stats,baseline_native=checks,after_native=newchecks,delta_model_units=d.tolist(),curvature=curvature,original_buffer_prefix_exact=True,body_unchanged=True,uv_indices_unchanged=True,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Orthographic common registration; not camera calibration. Mirrored side reference masks identical, not independent.','Rigid displacement derived from approximate visible mask centroids, not exact landmarks.','Static CPU two-sided base-color preview. No rig, morph or UE5.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['comparison_sha256'],flush=True)

val=Path(__file__).with_name('curvature_stage01.py').read_text();exec(val[val.index('from shapely.strtree import STRtree\n@njit'):val.index('static=[]\nfor lid,sc,ir')]);contact=[]
body,bf=reloaded[0][:2]
for j in range(1,11):
 v,f=reloaded[j][:2];A=v[f];lo=A.min((0,1));hi=A.max((0,1));B=body[bf];B=B[np.all(B.max(1)>=lo-1e-8,axis=1)&np.all(B.min(1)<=hi+1e-8,axis=1)];contact.append(dict(part=j,other=0,contact=audit(A,B)));contact.append(dict(part=j,other=j,contact=audit(A,A,True)))
 for l in range(1,j):
  B=reloaded[l][0][reloaded[l][1]]
  if np.any(B.max((0,1))<lo-1e-8) or np.any(B.min((0,1))>hi+1e-8):continue
  contact.append(dict(part=j,other=l,contact=audit(A,B)))
print('PAIRS',len(contact),'NONZERO',[(x['part'],x['other'],x['contact']) for x in contact if sum(x['contact'].values())],flush=True)


# Worst actual edge on saved triangles and contact classifications.
worst=[]
for j in (1,2):
 v,f,*_=reloaded[j];nn=norm(v,f);ed=edgemap(f);p=[(e,a) for e,a in ed.items() if len(a)==2];pair=np.asarray([a for e,a in p]);ang=np.degrees(np.arccos(np.clip((nn[pair[:,0]]*nn[pair[:,1]]).sum(1),-1,1)));i=int(np.argmax(ang));edge,ff=p[i];worst.append(dict(part=j,edge=list(edge),adjacent_faces=ff,triangles=f[ff].tolist(),angle=float(ang[i]),position=v[list(edge)].mean(0).tolist()))
report['worst_saved_edges']=worst;report['contacts']=contact;report['contact_test']='All local self/body checks and bounding-box-overlapping part pairs; tolerance 1e-8; near-coplanar projected overlap area threshold 1e-14.'
report['limitations'].append('No full 48-view sweep. Rejected due to curvature, reversed projected faces and intersections; do not promote.')
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('FINAL',report['output_sha256'],report['comparison_sha256'],flush=True)
