"""Stage 00/01 source-only reference registration and new shared surface reconstruction.
Run: OPENBLAS_NUM_THREADS=1 python source_design_stage01.py INPUT_ROOT OUTPUT_DIR
No rejected diagnostic inputs. Original body, joint data, source images and animation
bytes are preserved. New eye region topology and preview material; not approved.
"""
import sys, json, struct, hashlib, io, copy
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares
from scipy.ndimage import binary_fill_holes
from shapely.geometry import Polygon
from numba import njit
root,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
sha=lambda x:hashlib.sha256(x).hexdigest()
source=root/'model.glb';raw=source.read_bytes();assert sha(raw)=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
names=['ph3_00078_.png','ph3_00084_1.png','ph3_00084_.png','ph3_00087_.png']
assert [sha((root/p).read_bytes()) for p in names]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22','04273b9e8fc4b114f2e0bb458bdc57d4b404cb2f9d6101f496288524534bb842']
def unpack(b):
 n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
def get(g,buf,i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
def local(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4).T
 a=np.eye(4);a[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()*np.array(n.get('scale',[1,1,1]));a[:3,3]=n.get('translation',[0,0,0]);return a
def load(g,buf):
 world={}
 def walk(i,p):
  world[i]=p@local(g['nodes'][i])
  for j in g['nodes'][i].get('children',[]):walk(j,world[i])
 for i in g['scenes'][g.get('scene',0)]['nodes']:walk(i,np.eye(4))
 ib=get(g,buf,g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);mats=np.array([np.linalg.inv(world[69])@world[j]@a for j,a in zip(g['skins'][0]['joints'],ib)])
 ps=[];tx={};records=[]
 for idx in sorted(world):
  node=g['nodes'][idx]
  if 'mesh' not in node:continue
  assert idx in (69,70,71) or idx>=80
  m=g['meshes'][node['mesh']];ws=node.get('weights',m.get('weights',[]))
  for j,p in enumerate(m['primitives']):
   at=p['attributes'];v=get(g,buf,at['POSITION']).astype(float);no=get(g,buf,at['NORMAL']).astype(float)
   for w,t in zip(ws,p.get('targets',[])):
    if w:v+=w*get(g,buf,t['POSITION']);no+=w*get(g,buf,t['NORMAL'])
   jts=get(g,buf,at['JOINTS_0']);w=get(g,buf,at['WEIGHTS_0']);sm=np.einsum('ni,niab->nab',w,mats[jts]);vv=np.einsum('nab,nb->na',sm,np.c_[v,np.ones(len(v))])[:,:3];nn=np.einsum('nab,nb->na',sm[:,:3,:3],no);mat=p['material'];im=g['images'][g['textures'][g['materials'][mat]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']];bv=g['bufferViews'][im['bufferView']];tx[mat]=np.array(Image.open(io.BytesIO(buf[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB'));ps.append((vv,get(g,buf,p['indices']).reshape(-1,3).astype(int),mat,get(g,buf,at['TEXCOORD_0']),nn));records.append(dict(mesh=node['mesh'],primitive=j,skin_matrix=sm,local_default=v,local_normal=no,weights=ws))
 return ps,tx,records
G,B=unpack(raw);parts,tex,rec=load(G,B)
# Shared orthographic registration refitted on the evaluated original body only.
scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale
rawcoord=lambda v,sg:np.c_[1248+sg*v[:,1]*rate0,((.425-v[:,2])*6000+480-ty)/scale*k,(v[:,0]*6000+480-tx)/scale*k]
v,f,*_=parts[0];edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);rows=np.arange(110,700,dtype=float)+.5;data=[];images=[]
for j,name in enumerate(names):
 im=Image.open(root/name).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if j==2 else im;images.append(im);a=np.asarray(im).astype(np.int16);mask=(a.max(2)-a.min(2)>15)|(a.min(2)<215);n,l,st,c=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8);mask=binary_fill_holes(l==1+np.argmax(st[1:,4]));q=rawcoord(v,-1 if j in (2,3) else 1);q=q[:,[2,1,0]] if j in (1,2) else q;A=q[edges[:,0],:2];C=q[edges[:,1],:2];sel=(np.maximum(A[:,1],C[:,1])>110)&(np.minimum(A[:,1],C[:,1])<700);A=A[sel];C=C[sel];ext=[]
 for y in rows:
  ok=(np.minimum(A[:,1],C[:,1])<=y)&(np.maximum(A[:,1],C[:,1])>y);a=A[ok];b=C[ok];x=a[:,0]+(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1]);ext.append([x.min(),x.max()] if len(x) else [np.nan,np.nan])
 ext=np.array(ext);good=np.isfinite(ext).all(1)
 def ref(ys):
  z=[]
  for y in ys:
   x=np.where(mask[int(y)])[0];z.append([x.min()+.5,x.max()+.5])
  return np.array(z)
 train=np.r_[np.arange(180,250,4),np.arange(295,385,4),np.arange(500,585,4),np.arange(620,660,4)]+.5;test=np.r_[np.arange(252,292,3),np.arange(182,250,4),np.arange(297,385,4),np.arange(502,585,4),np.arange(622,660,4)]+.5;data.append((rows[good],ext[good],train,ref(train),test,ref(test)))
def pred(j,p,y):
 sc,dy,dx,ds=p;r,e,*_=data[j];yy=(y-400-dy)/sc+400;return np.c_[np.interp(yy,r,e[:,0]),np.interp(yy,r,e[:,1])]*sc+(1-sc)*1248+(dx if j in (0,3) else ds)
fit=least_squares(lambda p:np.concatenate([(pred(j,p,d[2])-d[3]).ravel() for j,d in enumerate(data)]),[1,7,0,-15],bounds=([.9,-40,-40,-60],[1.1,40,40,60]),loss='soft_l1',f_scale=3.)
sc,dy,dx,ds=fit.x;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
registration=[dict(view=name,holdout_count=int(d[5].size),MAE_px=float(abs(pred(j,fit.x,d[4])-d[5]).mean()),max_px=float(abs(pred(j,fit.x,d[4])-d[5]).max())) for j,(name,d) in enumerate(zip(names,data))]
print('REGISTRATION',fit.x,registration,flush=True)
def project(v,sg):return np.c_[1248+sg*v[:,1]*rate+dx,zo-v[:,2]*rate,1248+v[:,0]*rate+so]
def unproject(q,sg):return np.c_[(q[:,2]-1248-so)/rate,sg*(q[:,0]-1248-dx)/rate,(zo-q[:,1])/rate]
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
boxes=[(1270,400,1400,470),(1348,400,1432,470)]
def render(ps,sg,side,zoom=2,solid=False,angle=None):
 box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
 for i,(v,f,m,uv,no) in enumerate(ps):
  p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
  if angle is not None:
   c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
  q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);t=np.uint8([[[222,174,157] if i in (0,1,2) else [247,245,244] if i in (3,5) else [75,145,191] if i in (4,6) else [65,23,21]]]) if solid else tex[m];raster(q,f[keep],uv,no,t,True,z,rgb,ids,i,False,np.array([1.,0,0]))
 return rgb,ids
# Explicit reference geometry, not the old dark-pixel mask. Native coordinates,
# manually traced visible opening, with the occluded upper edge explicitly provisional.
front=np.array([[1294,439],[1303,430],[1318,425],[1348,424],[1361,426],[1364,432],[1361,441],[1356,450],[1348,456],[1338,461],[1320,462],[1308,458],[1300,450]],float)
profile=np.array([[1381,425],[1387,423],[1398,422],[1401,427],[1399,437],[1397,449],[1395,456],[1391,462],[1386,455],[1383,447],[1381,437]],float)
center=np.array([1331.,444.]);theta=np.linspace(0,2*np.pi,8192,endpoint=False);dirs=np.c_[np.cos(theta),np.sin(theta)]
def radius(poly):
 # Ray-segment intersection, no mesh fitting. Each direction must have one positive crossing.
 a=poly-center;b=np.roll(a,-1,axis=0)-a;cross=lambda u,v:u[...,0]*v[...,1]-u[...,1]*v[...,0];den=cross(dirs[:,None,:],b[None,:,:]);r=np.divide(cross(a,b)[None,:],den,out=np.full_like(den,np.inf),where=abs(den)>1e-12);t=np.divide(cross(a[None,:,:],dirs[:,None,:]),den,out=np.full_like(den,np.inf),where=abs(den)>1e-12);r=np.where((r>0)&(t>=-1e-8)&(t<=1+1e-8),r,np.inf);z=r.min(1);assert np.isfinite(z).all();return z
# Smooth periodic curve through the hand traced points, preserving source/target star shape.
arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([front,front[0]]),axis=0),axis=1))];front_curve=CubicSpline(arc,np.vstack([front,front[0]]),bc_type='periodic')(np.linspace(0,arc[-1],720,endpoint=False));targetR=radius(front_curve)

from scipy.sparse import lil_matrix,coo_matrix,eye,hstack,vstack,csr_matrix
from scipy.sparse.linalg import spsolve
from scipy.optimize import linprog
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator,PchipInterpolator
from scipy.ndimage import gaussian_filter
from shapely import covers,linestrings,points,polygons,intersection,get_coordinates,area
from shapely.strtree import STRtree
from collections import defaultdict
def strip(inner,outer):
 def area(v):return np.sum(v[:,1]*np.roll(v[:,2],-1)-v[:,2]*np.roll(v[:,1],-1))
 ni,no=len(inner),len(outer);ii=np.arange(ni);oo=np.arange(no)
 if area(inner)<0:ii=ii[::-1]
 if area(outer)<0:oo=oo[::-1]
 I0=inner[ii];O0=outer[oo];p=Polygon(O0[:,1:],holes=[I0[:,1:]]);assert p.is_valid
 a=np.broadcast_to(I0[:,None,1:],(ni,no,2));b=np.broadcast_to(O0[None,:,1:],(ni,no,2));valid=covers(p.buffer(1e-10),linestrings(np.stack([a,b],2).reshape(-1,2,2))).reshape(ni,no);dist=np.linalg.norm(I0[:,None]-O0[None,:],axis=2);i0,j0=np.unravel_index(np.argmin(np.where(valid,dist,np.inf)),dist.shape);I=np.roll(np.arange(ni),-i0);J=np.roll(np.arange(no),-j0);I=np.r_[I,I[0]];J=np.r_[J,J[0]];W=np.vstack([I0,O0])
 def score(t):
  q=W[t];n=np.cross(q[1]-q[0],q[2]-q[0]);return np.inf if n[0]<=1e-12 else np.sum((q-np.roll(q,1,axis=0))**2)/np.linalg.norm(n)
 dp=np.full((ni+1,no+1),np.inf);dp[0,0]=0;back={}
 for i in range(ni+1):
  for j in range(no+1):
   if not np.isfinite(dp[i,j]):continue
   a,b=I[i],J[j]+ni
   for di,dj in [(1,1),(2,0),(0,2)]:
    if i+di>ni or j+dj>no or not valid[I[i+di],J[j+dj]]:continue
    c,d=I[i+di],J[j+dj]+ni
    if di==2:
     m=I[i+1]
     if not valid[m,J[j]]:continue
     q=[c,m,a,b];ts=[[c,m,b],[m,a,b]]
    elif dj==2:
     m=J[j+1]+ni
     if not valid[I[i],J[j+1]]:continue
     q=[a,b,m,d];ts=[[a,b,m],[a,m,d]]
    else:
     q=[c,a,b,d];opts=[]
     if valid[I[i],J[j+1]]:opts.append([[c,a,d],[a,b,d]])
     if valid[I[i+1],J[j]]:opts.append([[c,a,b],[c,b,d]])
     if not opts:continue
     ts=min(opts,key=lambda t:sum(score(x) for x in t))
    cost=sum(score(t) for t in ts);val=dp[i,j]+cost
    if val<dp[i+di,j+dj]:dp[i+di,j+dj]=val;back[i+di,j+dj]=(i,j,q,ts)
 assert np.isfinite(dp[-1,-1]);qs=[];fs=[];i,j=ni,no
 while i or j:i,j,q,ts=back[i,j];qs.append(q);fs.extend(ts)
 mp=np.r_[ii,oo+ni];return mp[np.array(qs)],mp[np.array(fs)]
# One design, one coordinate system. Geometry and material boundaries are separate.
# Derive the depth surface from the measured visible silhouette and iris/white split.
# Iris dimensions are fixed explicitly instead of being distorted by a nonuniform warp.
iris_center=np.array([1325.8,441.3]);iris_radius=np.array([22.,21.8]);N=80
q0=np.vstack([front_curve,front_curve[0]]);ss=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q0,axis=0),axis=1))];rim=np.c_[np.interp(np.arange(N)*ss[-1]/N,ss,q0[:,0]),np.interp(np.arange(N)*ss[-1]/N,ss,q0[:,1])];rim_poly=Polygon(rim);assert rim_poly.is_valid

def span(poly,y):
 a=poly;b=np.roll(poly,-1,axis=0);sel=(np.minimum(a[:,1],b[:,1])<=y)&(np.maximum(a[:,1],b[:,1])>y);a=a[sel];b=b[sel]
 if len(a)<2:return None
 x=a[:,0]+(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1]);return x.min(),x.max()
def basis(u,v):
 a=(np.asarray(u)-1331)/35;b=(np.asarray(v)-443)/20;return np.stack([np.ones_like(a),a,b,a*b,a*a,b*b],axis=-1)
fitrows=[];profimg=np.asarray(images[1]);observations=[]
for y in np.arange(432.5,456.6):
 fr=span(front_curve,y);pr=span(profile,y)
 if fr is None or pr is None:continue
 lo,hi=fr;p0,p1=pr
 fitrows.extend([[lo,y,p1,1.],[hi,y,p0,1.]])
 # Blue / white boundary sampled only where it is inside the reference opening.
 ix=np.arange(int(np.ceil(p0)),int(np.floor(p1))+1);rgb=profimg[int(y),ix].astype(float);blue=ix[(rgb[:,2]>rgb[:,0]+12)&(rgb[:,2]>rgb[:,1]+3)]
 ir=iris_center[0]+iris_radius[0]*np.sqrt(max(0,1-((y-iris_center[1])/iris_radius[1])**2))
 if len(blue)>2 and lo+3<ir<hi-3:fitrows.append([ir,y,float(blue.min()),.8])
 observations.append([y,lo,hi,p0,p1,float(blue.min()) if len(blue)>2 else None])
fitrows=np.array(fitrows);A=basis(fitrows[:,0],fitrows[:,1]);w=fitrows[:,3];Q=np.vstack([A*w[:,None],np.diag([0,0,0,.2,1.5,.2])]);b0=np.r_[fitrows[:,2]*w,np.zeros(6)];c0=np.linalg.lstsq(Q,b0,rcond=None)[0]
from scipy.optimize import minimize,LinearConstraint
D=np.array([[0,1,0,(v-443)/20,2*(u-1331)/35,0] for u in (1294,1364) for v in (424,462)])/35
solution=minimize(lambda c:np.sum((Q@c-b0)**2),c0,jac=lambda c:2*Q.T@(Q@c-b0),constraints=[LinearConstraint(D,-np.inf,-.025)],method='SLSQP',options={'ftol':1e-10,'maxiter':1000});assert solution.success,solution.message;coef=solution.x
def depth(u,v):return basis(u,v)@coef
# Verify monotonicity through the visible region; use a low-order smooth surface.
rr=np.array([depth(u+.02,v)-depth(u-.02,v) for u in np.linspace(1294,1364,24) for v in np.linspace(424,462,24)])/.04
assert rr.max()<0,('nonmonotone support',rr.min(),rr.max());print('SURFACE',coef,'slope',rr.min(),rr.max(),flush=True)
# Geometric primitives: all newly constructed editing surfaces are quads.
def triang(q):return np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]])
def orient(v,f):
 a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,0];return f if np.median(a)>0 else f[:,[0,2,1]]
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-25)
def normals(v,f):
 a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n=np.zeros_like(v)
 for k in range(3):np.add.at(n,f[:,k],a)
 return unit(n)
def hit_boundary(bound,vec):
 a=bound[:,:2]-center;b=np.roll(a,-1,axis=0)-a;cross=lambda u,v:u[...,0]*v[...,1]-u[...,1]*v[...,0];den=cross(vec[:,None,:],b[None,:,:]);r=np.divide(cross(a,b)[None,:],den,out=np.full_like(den,np.inf),where=abs(den)>1e-12);t=np.divide(cross(a[None,:,:],vec[:,None,:]),den,out=np.full_like(den,np.inf),where=abs(den)>1e-12);r=np.where((r>0)&(t>=-1e-8)&(t<=1+1e-8),r,np.inf);i=r.argmin(1);k=np.arange(len(vec));assert np.isfinite(r[k,i]).all();return np.c_[center+vec*r[k,i,None],bound[i,2]+t[k,i]*(bound[(i+1)%len(bound),2]-bound[i,2])]
# Barycentric queries against ACTUAL triangles in frontal projection, not a Delaunay replacement.
def prep(q,f):
 t=q[f];a=np.cross(t[:,1,:2]-t[:,0,:2],t[:,2,:2]-t[:,0,:2]);keep=np.abs(a)>1e-8;f=f[keep];t=t[keep];p=polygons(t[:,:,:2]);M=np.linalg.inv(np.concatenate([t[:,:,:2].transpose(0,2,1),np.ones((len(t),1,3))],axis=1));return f,t,p,STRtree(p),M

def lookup(xy,prepared):
 f,t,p,tree,M=prepared;pairs=tree.query(points(xy));i,j=pairs;w=np.einsum('nij,nj->ni',M[j],np.c_[xy[i],np.ones(len(i))]);ok=(w.min(1)>=-1e-6);i,j,w=i[ok],j[ok],w[ok];z=np.einsum('ni,ni->n',w,t[j,:,2]);out=np.full(len(xy),-np.inf);np.maximum.at(out,i,z);return out

def constrained_depth(q,f,lower,upper,clear=.10,limit=3.):
 # Exact depth order at every vertex of overlapping projected triangles. For
 # affine triangle depths these are sufficient over the complete intersection.
 F,T,P,Tree,M=prep(q,f);n=len(q);ri=[];ci=[];vv=[];rhs=[]
 for sign,seq in [(1,lower),(-1,upper)]:
  for source in seq:
   sf,st,sp,tree,sm=source;ii,jj=tree.query(P,predicate='intersects');ints=intersection(P[ii],sp[jj]);ok=area(ints)>1e-9;ii,jj,ints=ii[ok],jj[ok],ints[ok];xy,k=get_coordinates(ints,return_index=True);a,b=ii[k],jj[k];xyh=np.c_[xy,np.ones(len(xy))];wa=np.einsum('nij,nj->ni',M[a],xyh);wb=np.einsum('nij,nj->ni',sm[b],xyh);src=np.einsum('ni,ni->n',wb,st[b,:,2]);offset=len(rhs);ri.extend(np.repeat(np.arange(offset,offset+len(a)),3));ci.extend(F[a].ravel());vv.extend((-sign*wa).ravel());rhs.extend(-sign*src-clear)
 L=coo_matrix((vv,(ri,ci)),shape=(len(rhs),n)).tocsr();I=eye(n,format='csr');Z=csr_matrix((len(rhs),n));target=q[:,2].copy();res=linprog(np.r_[np.zeros(n),np.ones(n)],A_ub=vstack([hstack([L,Z]),hstack([I,-I]),hstack([-I,-I])]),b_ub=np.r_[rhs,target,-target],bounds=[(float(t-limit),float(t+limit)) for t in target]+[(0,None)]*n,method='highs');assert res.success,res.message;q=q.copy();q[:,2]=res.x[:n];return q,dict(constraints=len(rhs),min_slack_px=float(np.min(np.asarray(rhs)-L@q[:,2])),max_adjustment_px=float(np.max(abs(q[:,2]-target))))
# New skin and white topology. The outer body boundary is fixed exactly.
# A continuous skin band and white support share projected tessellation in covered areas.
fracs=[0,.04,.12,.25,.43,.63];skins=[];whites=[];irises=[];lashes=[];geo=[]
for sg,pi,wi,ii in [(-1,1,5,6),(1,3,7,8)]:
 meta=G['meshes'][0]['extras']['workingQuadTopology']['patches'][int(sg>0)];bids=np.array(meta['face_boundary_vertex_indices']);seam=parts[0][0][bids];bound=project(seam,sg);assert Polygon(bound[:,:2]).is_valid and Polygon(bound[:,:2]).covers(rim_poly)
 dirs0=unit(rim-center);ends=hit_boundary(bound,dirs0);assert np.all(np.sum((ends[:,:2]-rim)*dirs0,axis=1)>0)
 sk=[]
 for t in fracs:
  xy=rim+(ends[:,:2]-rim)*t;w=t*t*(3-2*t);z=(1-w)*(depth(*xy.T)+.50)+w*ends[:,2];sk.append(np.c_[xy,z])
 sk=np.vstack(sk+[bound]);coreq=np.array([[r*N+j,r*N+(j+1)%N,(r+1)*N+(j+1)%N,(r+1)*N+j] for r in range(len(fracs)-1) for j in range(N)],int);coref=triang(coreq);inner=np.arange((len(fracs)-1)*N,len(fracs)*N);outer=np.arange(len(fracs)*N,len(sk));V=unproject(sk,1);q,f=strip(V[inner],V[outer]);mp=np.r_[inner,outer];sq=np.vstack([coreq,mp[q]]);sf=orient(unproject(sk,sg),np.vstack([coref,mp[f]]));sv=unproject(sk,sg);sv[outer]=seam;sn=normals(sv,sf);assert np.all(np.cross(sv[sf[:,1]]-sv[sf[:,0]],sv[sf[:,2]]-sv[sf[:,0]])[:,0]>1e-13)
 # Star-shaped square-grid disk with a shared rim. Exact radial map avoids
 # harmonic-map inversions at the nonconvex reference corners.
 k=N//4;grid=np.arange((k+1)**2).reshape(k+1,k+1);per=np.r_[grid[0,:-1],grid[:-1,-1],grid[-1,:0:-1],grid[:0:-1,0]]
 X,Y=np.meshgrid(np.linspace(-1,1,k+1),np.linspace(-1,1,k+1));a=X.ravel();b=Y.ravel();rad=np.maximum(abs(a),abs(b));c=a/np.maximum(rad,1e-12);d=b/np.maximum(rad,1e-12);u=np.where(d<=-1+1e-9,(c+1)*k/2,np.where(c>=1-1e-9,k+(d+1)*k/2,np.where(d>=1-1e-9,2*k+(1-c)*k/2,3*k+(1-d)*k/2)));u=np.mod(u,N);t=u-np.floor(u);j=np.floor(u).astype(int);rp=rim[j]*(1-t[:,None])+rim[(j+1)%N]*t[:,None];xy=center+(rp-center)*rad[:,None];xy[per]=rim;wq=np.array([[grid[r,c],grid[r,c+1],grid[r+1,c+1],grid[r+1,c]] for r in range(k) for c in range(k)]);whiteq=np.c_[xy,depth(*xy.T)];whiteq[per,2]=sk[:N,2]-.50;ext=sk[N:len(fracs)*N].copy();ext[:,2]-=.50;whiteq=np.vstack([whiteq,ext]);M=np.r_[per,np.arange(len(xy),len(whiteq))];wv=unproject(whiteq,sg);wf=np.vstack([orient(wv,triang(wq)),orient(wv,triang(M[coreq]))]);wq=np.vstack([wq,M[coreq]]);wn=normals(wv,wf);assert np.all(np.cross(wv[wf[:,1]]-wv[wf[:,0]],wv[wf[:,2]]-wv[wf[:,0]])[:,0]>1e-13)
 # Existing shared iris design and indexing retained; only the YZ ellipse and
 # support depth are rebuilt. UV center stays exactly .5,.5.
 old=parts[ii];iu=old[3];ip=np.c_[iris_center[0]+sg*(iu[:,0]-.5)/.48*iris_radius[0],iris_center[1]+(iu[:,1]-.5)/.48*iris_radius[1]];wp=prep(whiteq,wf);sp=prep(sk,sf);z=lookup(ip,wp);assert np.isfinite(z).all(),('iris beyond white support',sg,np.sum(~np.isfinite(z)));iq=np.c_[ip,z+.12];iff=orient(unproject(iq,sg),old[1]);iq,icont=constrained_depth(iq,iff,[wp],[sp],clear=.075,limit=.25);iv=unproject(iq,sg);inn=normals(iv,iff)
 skins.append(dict(sign=sg,q=sk,v=sv,f=sf,quads=sq,no=sn,outer=outer,source_body_indices=bids,source_part=pi));whites.append(dict(sign=sg,q=whiteq,v=wv,f=wf,quads=wq,no=wn,source_part=wi));irises.append(dict(sign=sg,q=iq,v=iv,f=iff,uv=iu,no=inn,source_part=ii));geo.append(dict(sign=sg,skin_quads=len(sq),white_quads=len(wq),iris_existing_triangles=len(iff),iris_constraints=icont,radial_min_margin_px=float(np.min(np.linalg.norm(ends[:,:2]-rim,axis=1)))));print('BUILT',geo[-1],flush=True)
# Independent upper-lash sheet: separate root curve and taper tips. One frontal
# design projected onto the actual newly constructed skin / original body, not
# view-dependent material. Exact nonpenetration constraints over triangles.
# Direct native reference outline, not an offset of the root. The fine
# outer corner is a pointed polygonal control, not a rectangular strip cap.
start=int(np.argmin(np.linalg.norm(rim-[1294,439],axis=1)));end=int(np.argmin(np.linalg.norm(rim-[1338,461],axis=1)))
seq=np.array([(start+i)%N for i in range((end-start)%N+1)]);inner=rim[seq].copy();assert inner[:,1].min()<426 and inner[:,0].max()>1362
ctrl_out=np.array([[1282.0,438.7],[1290,433.6],[1299,426.1],[1308,421.7],[1320,418.2],[1333,415.9],[1348,414.5],[1356,414.0],[1361.6,412.7],[1362.4,415.5],[1370,418.9],[1378,421.0],[1387.4,422.3],[1378.8,424.5],[1370.0,430.3],[1366.1,438.3],[1361.0,446.8],[1354.4,454.1],[1346.5,459.1],[inner[-1,0]+.1,inner[-1,1]+.4]],float)
# Piecewise cubic arc with deliberate sharp tips at the two ends and corner.
# Dense outline is simplified before clipping to avoid tiny sliver polygons.
def contour_segment(ctrl,n):
 a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ctrl,axis=0),axis=1))];return PchipInterpolator(a,ctrl,axis=0)(np.linspace(0,a[-1],n))
outer=np.vstack([contour_segment(ctrl_out[:9],42)[:-1],contour_segment(ctrl_out[8:13],18)[:-1],contour_segment(ctrl_out[12:],30)]);root_tail=np.array([[1291.3,438.8],[1287.8,439.0]])
region=Polygon(np.vstack([outer,inner[::-1],root_tail])).simplify(.04,preserve_topology=True).difference(rim_poly);assert region.geom_type=='Polygon' and region.is_valid,region.geom_type
trace=ctrl_out;ctrl_in=inner
from shapely import constrained_delaunay_triangles, union_all
from scipy.ndimage import distance_transform_edt,gaussian_filter,map_coordinates
# Native pixel masks. Largest main-line connected component excludes separate crease and nose.
def dark_mask(im,box):
 rgb=np.asarray(im.crop(box)).astype(float);r,g,b=rgb.transpose(2,0,1);m=(r<135)&(g<70)&(b<70)&(r>1.18*b);n,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8),8);lab=1+np.argmax(st[1:,4]);return l==lab
fb,sb=(1270,400,1400,470),(1348,400,1432,470)
fmask=[dark_mask(images[0] if sg>0 else images[0].transpose(Image.Transpose.FLIP_LEFT_RIGHT),fb) for sg in (-1,1)];pmask=dark_mask(images[1],sb)
# EDT in native reference pixel coordinates, positive within mask.
sdf=lambda m:distance_transform_edt(m)-distance_transform_edt(~m)
front_sdf=sum(sdf(m) for m in fmask)/2;profile_sdf=sdf(pmask)
step=.25;xx,yy=np.meshgrid(np.arange(fb[0]+step/2,fb[2],step),np.arange(fb[1]+step/2,fb[3],step));xy=np.c_[xx.ravel(),yy.ravel()];scores=[];zlist=[];vs=[]
def sdf_sample(a,p,box):return map_coordinates(a,np.array([p[:,1]-box[1]-.5,p[:,0]-box[0]-.5]),order=1,mode='constant',cval=-15)
for idx,sg in enumerate([-1,1]):
 bodyq=project(parts[0][0],sg);bf=parts[0][1];bt=bodyq[bf];cross0=np.cross(parts[0][0][bf[:,1]]-parts[0][0][bf[:,0]],parts[0][0][bf[:,2]]-parts[0][0][bf[:,0]]);keep=(bt[:,:,0].max(1)>=1270)&(bt[:,:,0].min(1)<=1400)&(bt[:,:,1].max(1)>=400)&(bt[:,:,1].min(1)<=470)&(bt[:,:,2].max(1)>1330)&(cross0[:,0]>0);surfs=[prep(bodyq,bf[keep]),prep(skins[idx]['q'],skins[idx]['f'])];z=np.max([lookup(xy,p) for p in surfs],axis=0);ok=np.isfinite(z);zlist.append(z);spxy=np.c_[z[ok],xy[ok,1]]
 # Side visibility uses actual source body and both eye surfaces at the same fixed rest pose.
 bs=bodyq[:,[2,1,0]];bt=bs[bf];keep=(bt[:,:,0].max(1)>=1348)&(bt[:,:,0].min(1)<=1432)&(bt[:,:,1].max(1)>=400)&(bt[:,:,1].min(1)<=470);side_src=[prep(bs,bf[keep])]+[prep(a['q'][:,[2,1,0]],a['f']) for a in (skins[idx],whites[idx],irises[idx])];dep=np.max([lookup(spxy,p) for p in side_src],axis=0);visible=np.zeros(len(xy));visible[ok]=np.clip(1-(dep-xy[ok,0]-.04)/.35,0,1);vs.append(visible);ps=np.full(len(xy),-15.);ps[ok]=sdf_sample(profile_sdf,spxy,sb);scores.append(ps);print('SIDE VISIBLE',sg,int((visible>.5).sum()),'total',int(ok.sum()),flush=True)
# The side mask constraints are fixed surface classification, not view-dependent shading.
fs=sdf_sample(front_sdf,xy,fb);z=np.mean(np.where(np.isfinite(zlist),zlist,0),axis=0).reshape(xx.shape);grad=np.abs(np.gradient(z,step,axis=1)).ravel();vis=np.minimum(vs[0],vs[1]);ps=np.mean(scores,axis=0);weight=np.clip(2.5*grad,0,1.8)*vis;field=np.clip(fs,-5,5)+weight*np.clip(ps,-5,5);field[~np.isfinite(zlist).all(0)]=-20
# Restrict to eye patch neighborhood; preserve actual upper rim continuous line.
# Use manually traced direct outline as design prior, allow only nearby changes.
from shapely import contains_xy,distance
near=contains_xy(region.buffer(7),xy[:,0],xy[:,1]);outside_rim=~contains_xy(rim_poly,xy[:,0],xy[:,1]);rootdist=distance(points(xy),Polygon(rim).boundary);upper=contains_xy(Polygon(np.vstack([outer,inner[::-1],root_tail])).buffer(1.1),xy[:,0],xy[:,1]);keep=near&outside_rim;field[~keep]=-20;field[(rootdist<.55)&upper&outside_rim&np.isfinite(zlist).all(0)]=4
F=gaussian_filter(field.reshape(xx.shape),1.8);m=(F>0)&keep.reshape(xx.shape);n,l,st,c=cv2.connectedComponentsWithStats(m.astype(np.uint8),8);m=l==1+np.argmax(st[1:,4]);# use marching contours at native grid; simplify preserves deliberate feather tips
contours,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);c=max(contours,key=cv2.contourArea).reshape(-1,2);poly=Polygon(np.c_[fb[0]+(c[:,0]+.5)*step,fb[1]+(c[:,1]+.5)*step]).simplify(.22,preserve_topology=True).difference(rim_poly);print('JOINT REGION',poly.geom_type,poly.is_valid,poly.area,'original',region.area,flush=True)

# Preserve a narrow continuous root along the entire original designed opening.
prior_region=region;root_support=prior_region.intersection(rim_poly.buffer(.85)).difference(rim_poly)
region=poly.union(root_support).buffer(.12).buffer(-.12).simplify(.10,preserve_topology=True).difference(rim_poly)
if region.geom_type=='MultiPolygon':region=max(region.geoms,key=lambda p:p.area)
assert region.geom_type=='Polygon' and region.is_valid
# A single root-connected radial band. The binary dual-view selection is
# NOT retained as a jagged silhouette or disconnected strips. Extract its
# outer envelope along rays from the designed aperture center, smooth the
# width along the arc, and fill each section continuously to the exact rim.
from shapely.geometry import LineString
from scipy.ndimage import gaussian_filter1d
angles=np.unwrap(np.arctan2(inner[:,1]-center[1],inner[:,0]-center[0]));assert np.all(np.diff(angles)>-1e-6),angles
coords0=np.asarray(region.exterior.coords);ang=np.arctan2(coords0[:,1]-center[1],coords0[:,0]-center[0]);midangle=.5*(angles[0]+angles[-1]);ang=midangle+(ang-midangle+np.pi)%(2*np.pi)-np.pi
loang=min(angles[0],ang.min());hiang=max(angles[-1],ang.max());aa=np.linspace(loang,hiang,180);roots=[];widths=[]
for th in aa:
 direction=np.array([np.cos(th),np.sin(th)]);ray=LineString([center,center+100*direction]);rr0=get_coordinates(rim_poly.intersection(ray));assert len(rr0);ri0=float(np.max((rr0-center)@direction));hit=get_coordinates(region.intersection(ray));ro0=float(np.max((hit-center)@direction)) if len(hit) else ri0;roots.append(ri0);widths.append(max(0.,ro0-ri0))
roots=np.array(roots);widths=gaussian_filter1d(np.array(widths),2.0,mode='nearest');taper=np.minimum(1,np.minimum(np.arange(len(aa)),np.arange(len(aa))[::-1])/5);widths=np.maximum(0,widths)*taper;outer2=center+np.c_[np.cos(aa),np.sin(aa)]*(roots+widths)[:,None];sector=Polygon(np.vstack([center,outer2,center]));assert sector.is_valid
raw_joint_area=float(region.area);region=sector.simplify(.08,preserve_topology=True).difference(rim_poly)
if region.geom_type=='MultiPolygon':region=max(region.geoms,key=lambda p:p.area)
assert region.geom_type=='Polygon' and region.is_valid
joint_region_audit=dict(front_dark_native_pixels=[int(x.sum()) for x in fmask],profile_dark_native_pixels=int(pmask.sum()),sample_spacing_native_px=step,valid_surface_samples=int(np.isfinite(zlist).all(0).sum()),side_visible_samples=[int((x>.5).sum()) for x in vs],prior_outline_area_px2=float(prior_region.area),raw_joint_outline_area_px2=raw_joint_area,joint_outline_area_px2=float(region.area),radial_smoothing_sigma_samples=2.0,radial_width_samples=widths.tolist(),joint_outline_points=np.asarray(region.exterior.coords).tolist(),method='fixed surface region from both frontal SDFs and the side SDF, actual side visibility and local projection area; root continuity retained; no camera dependent material')
print('JOINT FINAL',joint_region_audit['joint_outline_area_px2'],flush=True)
for idx,sg in enumerate([-1,1]):
 bodyq=project(parts[0][0],sg);bf=parts[0][1];bt=bodyq[bf];cross0=np.cross(parts[0][0][bf[:,1]]-parts[0][0][bf[:,0]],parts[0][0][bf[:,2]]-parts[0][0][bf[:,0]]);keep=(bt[:,:,0].max(1)>=1278)&(bt[:,:,0].min(1)<=1393)&(bt[:,:,1].max(1)>=409)&(bt[:,:,1].min(1)<=465)&(bt[:,:,2].max(1)>1330)&(cross0[:,0]>0)
 skinprep=[prep(bodyq,bf[keep]),prep(skins[idx]['q'],skins[idx]['f'])];vv=[];vvmap={};ff=[];pieces=[];depth_disagreement=[]
 def vertex(xy,depth):
  key=tuple(np.round(xy,7));j=vvmap.get(key)
  if j is None:j=len(vv);vvmap[key]=j;vv.append([*xy,depth+.10])
  else:depth_disagreement.append(abs(vv[j][2]-depth-.10))
  return j
 for source in skinprep:
  sf,st,sp,tree,M=source
  for i in tree.query(region,predicate='intersects'):
   p=sp[i].intersection(region)
   for poly in ([p] if p.geom_type=='Polygon' else getattr(p,'geoms',[])):
    if poly.geom_type!='Polygon' or poly.area<1e-10:continue
    pieces.append(poly)
    for tri in constrained_delaunay_triangles(poly).geoms:
     xy=np.asarray(tri.exterior.coords)[:3];z=(np.c_[xy,np.ones(3)]@M[i].T)@st[i,:,2];ff.append([vertex(x,d) for x,d in zip(xy,z)])
 united=union_all(pieces);missing=region.difference(united).area;overlap=sum(p.area for p in pieces)-united.area;assert missing<1e-6 and abs(overlap)<1e-6 and max(depth_disagreement,default=0)<1e-4,(missing,overlap,max(depth_disagreement,default=0))
 ff=np.array(ff);vv=np.array(vv);assert len(ff) and np.all(np.diff(np.sort(ff,axis=1),axis=1)>0)
 # Remove numerical sliver triangles by a topology-preserving short-edge
 # collapse BEFORE quad subdivision. Endpoint motion is bounded in native
 # coordinates; the complete depth order is checked again afterwards.
 collapse_count=0;max_collapse_px=0.;threshold=1.5e-4
 for iteration in range(100):
  tt=vv[ff,:2];ar2=(tt[:,1,0]-tt[:,0,0])*(tt[:,2,1]-tt[:,0,1])-(tt[:,1,1]-tt[:,0,1])*(tt[:,2,0]-tt[:,0,0]);small=np.where(abs(ar2)<threshold)[0]
  if not len(small):break
  j=small[np.argmin(abs(ar2[small]))];tri0=ff[j];edges0=[(tri0[k],tri0[(k+1)%3]) for k in range(3)];edges0.sort(key=lambda ab:np.linalg.norm(vv[ab[0],:2]-vv[ab[1],:2]));success=False
  E=np.sort(np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]),axis=1);EE,CC=np.unique(E,axis=0,return_counts=True);boundary=set(EE[CC==1].ravel().tolist());NBR={}
  for a0,b0 in EE:NBR.setdefault(int(a0),set()).add(int(b0));NBR.setdefault(int(b0),set()).add(int(a0))
  for a0,b0 in edges0:
   a0=int(a0);b0=int(b0);dist0=float(np.linalg.norm(vv[a0,:2]-vv[b0,:2]));shared=int(((ff==a0).any(1)&(ff==b0).any(1)).sum());common=NBR[a0]&NBR[b0]
   if dist0>.10 or len(common)!=shared or (a0 in boundary and b0 in boundary and shared!=1):continue
   for rem,keepv in [(a0,b0),(b0,a0)]:
    if rem in boundary and keepv not in boundary:continue
    fnew=ff.copy();fnew[fnew==rem]=keepv;valid=np.all(np.diff(np.sort(fnew,axis=1),axis=1)>0,axis=1);nt=vv[fnew[valid],:2];na=(nt[:,1,0]-nt[:,0,0])*(nt[:,2,1]-nt[:,0,1])-(nt[:,1,1]-nt[:,0,1])*(nt[:,2,0]-nt[:,0,0]);oldar=ar2[valid]
    if np.any(na*oldar<=0):continue
    ff=fnew[valid];collapse_count+=1;max_collapse_px=max(max_collapse_px,dist0);success=True;break
   if success:break
  assert success,('unresolved tiny triangle',sg,float(abs(ar2[j])),edges0)
 else:raise RuntimeError('sliver cleanup did not converge')
 used,remap=np.unique(ff,return_inverse=True);vv=vv[used];ff=remap.reshape(-1,3);print('SLIVER CLEANUP',sg,collapse_count,max_collapse_px,flush=True)
 # Subdivide each clipped triangle into three editing quads, sharing exact
 # edge midpoints at all common edges. No unshared interior vertices.
 q=vv.tolist();quads=[];mid={}
 def midpoint(a,b):
  key=tuple(sorted((a,b)));j=mid.get(key)
  if j is None:j=len(q);mid[key]=j;q.append(((vv[a]+vv[b])*.5).tolist())
  return j
 for a,b,c in ff:
  ab=midpoint(a,b);bc=midpoint(b,c);ca=midpoint(c,a);o=len(q);q.append(((vv[a]+vv[b]+vv[c])/3).tolist());quads.extend([[a,ab,o,ca],[b,bc,o,ab],[c,ca,o,bc]])
 q=np.array(q);lq=np.array(quads);v=unproject(q,sg);lf=orient(v,triang(lq));tri=v[lf];ar=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);edges=np.sort(np.vstack([lf[:,[0,1]],lf[:,[1,2]],lf[:,[2,0]]]),axis=1);ed,ct=np.unique(edges,axis=0,return_counts=True);from shapely import distance
 bd=ed[ct==1];dist=distance(points(q[bd].mean(1)[:,:2]),region.boundary);print('CLIPPED',sg,'area_min',np.linalg.norm(ar,axis=1).min(),'bad_boundary',int((dist>1e-5).sum()),'max_boundary_distance',float(dist.max()),'quads',len(lq),flush=True)
 assert np.all(ct<=2) and np.max(dist)<.10 and np.min(np.linalg.norm(ar,axis=1))>1e-12
 allsurfs=skinprep+[prep(whites[idx]['q'],whites[idx]['f']),prep(irises[idx]['q'],irises[idx]['f'])];q,stat=constrained_depth(q,lf,allsurfs,[],clear=.075,limit=.04);v=unproject(q,sg);stat.update(surface_missing_px2=float(missing),surface_overlap_px2=float(overlap),shared_depth_disagreement_px=float(max(depth_disagreement,default=0)),max_boundary_error_px=float(dist.max()),clip_triangle_count=len(ff),offset_px=.10,sliver_collapses=collapse_count,max_short_edge_collapse_px=max_collapse_px);lashes.append(dict(sign=sg,q=q,v=v,f=lf,quads=lq,no=normals(v,lf),uv=(q[:,:2]-q[:,:2].min(0))/np.ptp(q[:,:2],axis=0)));geo[idx]['lash']=dict(quads=len(lq),**stat);print('LASH',sg,geo[idx]['lash'],flush=True)
# Design lock is generated before serializing the candidate. The source-only
# operational design is not itself an assertion that visual stage01 has passed.
lock=dict(status='Stage00 operational baseline fixed; original camera and hidden anatomy remain approximate',source_sha256=sha(raw),reference_sha256={p:sha((root/p).read_bytes()) for p in names},registration_parameters=fit.x.tolist(),registration_holdout=registration,coordinate_system='source mesh-local X depth, signed Y lateral, Z height; common scale and vertical origin',front_opening_controls_px=front.tolist(),side_visible_eye_controls_px=profile.tolist(),iris_center_px=iris_center.tolist(),iris_radii_px=iris_radius.tolist(),support_coefficients=coef.tolist(),support_slope_range=[float(rr.min()),float(rr.max())],support_observations=observations,ring_fractions=fracs,lash_outline_controls_px=trace.tolist(),liner_root_controls_px=ctrl_in.tolist(),joint_liner_region=joint_region_audit,role_design={'body':'source body primitive immutable, original face boundary exact','skin':'continuous new quad patch, shared radial opening and boundary','white':'new fixed nonspherical quad support; covered ring depth below skin','iris':'original shared UV, existing triangulation, identical ellipse; projected overlap constrained to support','lash':'independent surface-conforming quad liner over exact skin/body triangles; fixed view-independent pigment','texture':'clean derived local skin atlas; limited eye-region source body residue cleanup on a new 4K atlas; original images not changed'},acceptance={'appearance':'major contour mean error <=2% of eye width target, visual agreement front/side/oblique; no local improvement used to accept worsening','geometry':'no new degeneration, nonmanifold, unintended overlap or background; skin/body seam fixed','protection':'body, 67 joints, inverse bind matrices, original body skin weights and original 4K image exact','dynamic':'not qualified in stage01; eye movement vectors preserved by target names and regenerated depth, later full validation required','files':'one source-only script, one working candidate, report and comparison; no rejected inputs'},limitations=['Common registration is approximate, not camera calibration. Side references are mirror-equivalent.','Upper opening hidden by lash; its provisional design boundary is the visible silhouette.','Reference-derived projected eye ellipse and fixed outline are design choices, not unique anatomical solutions.'])
(out/'design.json').write_text(json.dumps(lock,indent=2)+'\n');print('LOCK',sha((out/'design.json').read_bytes()),flush=True)
# Serialize the rigged candidate. Original BIN prefix and all original images are retained.
H=copy.deepcopy(G);bb=bytearray(B)
def add(a,typ,component=5126,target=None):
 dt={5126:'<f4',5125:'<u4',5123:'<u2'}[component];a=np.ascontiguousarray(a,dtype=dt);bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(H['bufferViews']);bv=dict(buffer=0,byteOffset=o,byteLength=a.nbytes)
 if target:bv['target']=target
 H['bufferViews'].append(bv);ai=len(H['accessors']);ac=dict(bufferView=vi,componentType=component,count=len(a),type=typ)
 if typ=='VEC3' and component==5126:ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 H['accessors'].append(ac);return ai

def mat(img,name):
 f=io.BytesIO();Image.fromarray(img).save(f,format='PNG');a=f.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a);vi=len(H['bufferViews']);H['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(a)));im=len(H['images']);H['images'].append(dict(bufferView=vi,mimeType='image/png',name=name));ti=len(H['textures']);H['textures'].append(dict(source=im));mi=len(H['materials']);H['materials'].append(dict(name=name,pbrMetallicRoughness=dict(baseColorTexture=dict(index=ti),metallicFactor=0,roughnessFactor=.9),doubleSided=True,extensions={'KHR_materials_unlit':{}}));tex[mi]=img;return mi
if 'KHR_materials_unlit' not in H.setdefault('extensionsUsed',[]):H['extensionsUsed'].append('KHR_materials_unlit')
# Evaluate source head skin matrix; source skin weights at exact seam are copied.
headsm=rec[5]['skin_matrix'][0];assert np.max(abs(headsm-np.eye(4)))<1e-5

def simple_primitive(v,f,no,uv,matid,jt,w,sm,targets=[]):
 # Work in source mesh-local coordinates: inverse of the evaluated rest skin.
 inv=np.linalg.inv(sm[:,:3,:3]);loc=np.einsum('nij,nj->ni',inv,v-sm[:,:3,3]);nn=np.einsum('nij,nj->ni',inv,no);p=dict(attributes=dict(POSITION=add(loc,'VEC3',target=34962),NORMAL=add(nn,'VEC3',target=34962),TEXCOORD_0=add(uv,'VEC2',target=34962),JOINTS_0=add(jt,'VEC4',5123,34962),WEIGHTS_0=add(w,'VEC4',target=34962)),indices=add(f.ravel(),'SCALAR',5125,34963),material=matid,mode=4)
 if targets:p['targets']=targets
 return p,loc,nn

def headarrays(n):return np.tile([39,0,0,0],(n,1)),np.tile([1.,0,0,0],(n,1)),np.tile(headsm,(n,1,1))
def sample_tex(t,uv):
 h,w=t.shape[:2];x=np.clip(uv[:,0]*w-.5,0,w-1);y=np.clip(uv[:,1]*h-.5,0,h-1);ix=x.astype(int);iy=y.astype(int);fx=x-ix;fy=y-iy;return (t[iy,ix]*(1-fx)[:,None]*(1-fy)[:,None]+t[iy,np.minimum(ix+1,w-1)]*fx[:,None]*(1-fy)[:,None]+t[np.minimum(iy+1,h-1),ix]*(1-fx)[:,None]*fy[:,None]+t[np.minimum(iy+1,h-1),np.minimum(ix+1,w-1)]*fx[:,None]*fy[:,None])
# New local base-color atlas, using original skin color samples only; old dark
# pigment is NOT copied. A fixed lower rim line and thin crease are design preview.
newparts=[parts[0]];patchprim=[];patchmeta=[];eyep=[];skin_fields={}
def skin_basis(p):
 u=(p[:,0]-1331)/60;v=(p[:,1]-442)/35;return np.c_[np.ones(len(p)),u,v,u*v,u*u,v*v]
def skin_fit(pp,cc):
 A=skin_basis(pp);C=np.linalg.lstsq(A,cc,rcond=None)[0]
 for _ in range(8):
  r=np.linalg.norm(A@C-cc,axis=1);w=1/np.sqrt(1+(r/11)**2);C=np.linalg.lstsq(A*w[:,None],cc*w[:,None],rcond=None)[0]
 return C
def skin_predict(pp,coef):return np.clip(skin_basis(pp)@coef,[205,135,120],[255,250,250])
for s in skins:
 sg=s['sign'];q=s['q'];p=parts[s['source_part']];srcq=project(p[0],sg);srcpix=sample_tex(tex[p[2]],p[3]);bq=project(parts[0][0],sg);bx=(bq[:,0]>=q[:,0].min()-4)&(bq[:,0]<=q[:,0].max()+4)&(bq[:,1]>=q[:,1].min()-4)&(bq[:,1]<=q[:,1].max()+4)&(bq[:,2]>1340);bc=sample_tex(tex[20],parts[0][3][bx]);pp=np.vstack([srcq[:,:2],bq[bx,:2]]);cc=np.vstack([srcpix,bc]);valid=(cc[:,0]>210)&(cc[:,1]>150)&(cc[:,2]>135)&(cc[:,0]-cc[:,1]>8)&(cc[:,0]-cc[:,2]>10);pp,cc=pp[valid],cc[valid];assert len(pp)>30;skin_fields[sg]=skin_fit(pp,cc)
# Remove the disconnected old liner fragment on the original body atlas ONLY in
# a UV-rasterized eye region. All other texels, source 4K and body arrays stay exact.
@njit
def body_uv_regions(v,f,uv,Hh,W,rate,dx,zo,so):
 target=np.zeros((Hh,W),np.uint8);protected=np.zeros((Hh,W),np.uint8);coords=np.zeros((Hh,W,2),np.float32);side=np.zeros((Hh,W),np.int8)
 for a,b,c in f:
  x0,y0=uv[a]*np.array([W,Hh]);x1,y1=uv[b]*np.array([W,Hh]);x2,y2=uv[c]*np.array([W,Hh]);den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(den)<1e-12:continue
  for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(Hh-1,int(np.ceil(max(y0,y1,y2))))+1):
   for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
    u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/den;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/den;t=1-u-w
    if min(u,w,t)<-1e-7:continue
    p=u*v[a]+w*v[b]+t*v[c];qx=1248+abs(p[1])*rate+dx;qy=zo-p[2]*rate;qd=1248+p[0]*rate+so
    if 1278<=qx<=1405 and 410<=qy<=469 and qd>1348:
     target[y,x]=1;coords[y,x,0]=qx;coords[y,x,1]=qy;side[y,x]=1 if p[1]>=0 else -1
    else:protected[y,x]=1
 return target,protected,coords,side
origtex=tex[20];ht,wt=origtex.shape[:2];target,protected,coords,side=body_uv_regions(parts[0][0],parts[0][1],parts[0][3],ht,wt,rate,dx,zo,so);allowed=(target>0)&(cv2.dilate(protected,np.ones((3,3),np.uint8))==0);body_img=origtex.copy();rgb=origtex.astype(np.int16);seed=allowed&(rgb[:,:,0]<180)&(rgb[:,:,1]<128)&(rgb[:,:,0]-rgb[:,:,2]>15);near=(cv2.dilate(seed.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))>0)&allowed; safe_dist=cv2.distanceTransform((protected==0).astype(np.uint8),cv2.DIST_L2,5)
for sg in (-1,1):
 sel=allowed&(side==sg);pred=skin_predict(coords[sel],skin_fields[sg]);old=origtex[sel].astype(float);dist=safe_dist[sel];alpha=np.clip((dist-1.0)/5,0,1);alpha=alpha*alpha*(3-2*alpha);darkalpha=np.clip((np.maximum(pred[:,0]-old[:,0],pred[:,1]-old[:,1])-8)/24,0,1);alpha=np.maximum(alpha,darkalpha*near[sel]);body_img[sel]=np.uint8(np.clip(old*(1-alpha[:,None])+pred*alpha[:,None],0,255)+.5)
# Fill the immediate unused UV gutter to prevent dark texture filtering at the
# seam. No texel occupied by a non-target triangle is modified.
gutter=(cv2.dilate(allowed.astype(np.uint8),np.ones((3,3),np.uint8))>0)&(target==0)&(protected==0)&(cv2.dilate(protected,np.ones((3,3),np.uint8))==0)
if gutter.any():
 tmp=np.zeros_like(body_img);tmp[allowed]=body_img[allowed];gcol=cv2.dilate(tmp,np.ones((3,3),np.uint8));body_img[gutter]=gcol[gutter];allowed|=gutter
changed=np.any(body_img!=origtex,axis=2);assert not np.any(changed&~allowed);body_cleanup=dict(target_texels=int(target.sum()),protected_overlap_texels=int(((target>0)&(protected>0)).sum()),dark_seed_texels=int(seed.sum()),changed_texels=int(changed.sum()),unused_gutter_texels=int(gutter.sum()),changed_outside_allowed=0,original_4k_bytes_retained=True);print('BODY PIGMENT CLEANUP',body_cleanup,flush=True)
@njit
def nearest_boundary_uv(pts,xy,uv):
 ds=np.empty(len(pts));ou=np.empty((len(pts),2))
 for i in range(len(pts)):
  best=1e30
  for j in range(len(xy)):
   k=(j+1)%len(xy);d=xy[k]-xy[j];t=min(1.,max(0.,np.dot(pts[i]-xy[j],d)/max(1e-20,np.dot(d,d))));p=xy[j]+t*d;dd=np.dot(pts[i]-p,pts[i]-p)
   if dd<best:best=dd;ou[i]=uv[j]+t*(uv[k]-uv[j])
  ds[i]=np.sqrt(best)
 return ds,ou
# Fixed shared iris preview. Measure colors in the visible reference annulus,
# keeping original iris UV, centered pupil and highlights; no per-eye texture.
irs=tex[30].astype(float);HH,WW=irs.shape[:2];iy,ix=np.meshgrid((np.arange(HH)+.5-HH/2)/(.48*HH),(np.arange(WW)+.5-WW/2)/(.48*WW),indexing='ij');irad=np.hypot(ix,iy)
ref_rgb=[];ry,rx=np.meshgrid(np.arange(420,464),np.arange(1302,1350),indexing='ij');ru=(rx+.5-iris_center[0])/iris_radius[0];rv=(ry+.5-iris_center[1])/iris_radius[1];rrad=np.hypot(ru,rv)
for im in (images[0],images[0].transpose(Image.Transpose.FLIP_LEFT_RIGHT)):ref_rgb.append(np.asarray(im)[ry,rx].astype(float))
ref_rgb=np.array(ref_rgb);bands=np.array([-.65,-.4,-.15,.1,.35,.6,.85]);ref_medians=[];src_medians=[];sample_counts=[]
for y0 in bands:
 mask=(abs(rv-y0)<.14)&(rrad>.43)&(rrad<.92);p=ref_rgb[:,mask].reshape(-1,3);p=p[(p[:,2]>p[:,0]+12)&(p[:,2]>p[:,1]+3)];assert len(p)>30;ref_medians.append(np.median(p,0));sample_counts.append(len(p));src_medians.append(np.median(irs[(abs(iy-y0)<.14)&(irad>.43)&(irad<.92)],0))
ref_medians=np.array(ref_medians);src_medians=np.array(src_medians);correction=PchipInterpolator(bands,ref_medians-src_medians,axis=0)(np.clip(iy,bands[0],bands[-1]));baseline=PchipInterpolator(bands,src_medians,axis=0)(np.clip(iy,bands[0],bands[-1]));highlight=np.clip((np.max(irs-baseline,axis=2)-18)/25,0,1);pupil_dark=np.clip((np.mean(baseline-irs,axis=2)-8)/26,0,1)*np.clip((.58-irad)/.12,0,1);annulus=np.clip((irad-.30)/.19,0,1)*np.clip((1.00-irad)/.12,0,1)*(1-highlight)*(1-pupil_dark)
center_ref=ref_rgb[:,rrad<.18].reshape(-1,3);center_src=irs[irad<.18];pc=np.median(center_ref,0)-np.median(center_src,0);pupil=np.exp(-(irad/.30)**4)*(1-highlight);new_iris=np.uint8(np.clip(irs+annulus[:,:,None]*correction,0,255)+.5);iris_preview_mat=mat(new_iris,'shared_iris_reference_palette_preview');iris_palette_audit=dict(band_positions=bands.tolist(),reference_medians=ref_medians.tolist(),original_medians=src_medians.tolist(),reference_sample_counts=sample_counts,pupil_center_unchanged=bool(np.array_equal(new_iris[irad<.18],irs[irad<.18])),center_reference_median=np.median(center_ref,0).tolist(),center_source_median=np.median(center_src,0).tolist(),common_material=iris_preview_mat,geometry_uv_unchanged=True,original_texture_unchanged=True)
for idx,(s,w,i,l) in enumerate(zip(skins,whites,irises,lashes)):
 sg=s['sign'];q=s['q'];p=parts[s['source_part']];srcq=project(p[0],sg);lo=q[:,:2].min(0)-1;hi=q[:,:2].max(0)+1;W=768;Hh=512;xx,yy=np.meshgrid(lo[0]+(np.arange(W)+.5)*(hi[0]-lo[0])/W,lo[1]+(np.arange(Hh)+.5)*(hi[1]-lo[1])/Hh);pts=np.c_[xx.ravel(),yy.ravel()];col=skin_predict(pts,skin_fields[sg]);bd=s['q'][s['outer'],:2];uv0=parts[0][3][s['source_body_indices']];ds,bu=nearest_boundary_uv(pts,bd,uv0);bc=sample_tex(body_img,bu);w0=np.exp(-(ds/4.0)**2);col=(col*(1-w0[:,None])+bc*w0[:,None]).reshape(Hh,W,3);
 d,j=cKDTree(rim).query(pts);near=rim[j];# Continuous lower temporal liner, taper to lower center, independent of view.
 y=near[:,1];x=near[:,0];width=np.zeros_like(y)-1.0;alpha=np.clip((width-d+.3)/.6,0,1).reshape(Hh,W);col=col*(1-alpha[:,:,None])+np.array([68.,22.,22.])*alpha[:,:,None]
 # Reference crease, narrow fixed pigment where it lies on the new skin patch.
 ctrl=np.array([[1282.5,420.1,.10],[1287,416.8,.55],[1293,413.5,.95],[1300,410.7,1.05],[1310,408.0,.85],[1320,406.4,.70],[1330,405.5,.48],[1340,405.15,.28],[1350,405.3,.08]]);xx0=np.clip(pts[:,0],ctrl[0,0],ctrl[-1,0]);cy=PchipInterpolator(ctrl[:,0],ctrl[:,1])(xx0);cw=PchipInterpolator(ctrl[:,0],ctrl[:,2])(xx0);alpha=np.where((pts[:,0]>=ctrl[0,0])&(pts[:,0]<=ctrl[-1,0]),np.clip((cw-abs(pts[:,1]-cy)+.2)/.4,0,1),0).reshape(Hh,W);col=col*(1-alpha[:,:,None])+np.array([139.,76.,69.])*alpha[:,:,None]
 skinmat=mat(np.uint8(np.clip(col,0,255)+.5),f'new_source_skin_{sg}');uv=(q[:,:2]-lo)/(hi-lo);n=len(q);jt,ww,sm=headarrays(n);bp=G['meshes'][0]['primitives'][0];ba=bp['attributes'];ids=s['source_body_indices'];outer=s['outer'];jt[outer]=get(G,B,ba['JOINTS_0'])[ids];ww[outer]=get(G,B,ba['WEIGHTS_0'])[ids];sm[outer]=rec[0]['skin_matrix'][ids]
 # Transfer existing skin weights to the new interior by nearest original skin
 # sample; exact body seam overrides. Preserve every body weight untouched.
 _,kn=cKDTree(srcq[:,:2]).query(q[:len(outer)*0+outer[0],:2]);op=G['meshes'][0]['primitives'][1 if sg<0 else 3];oa=op['attributes'];jt[:outer[0]]=get(G,B,oa['JOINTS_0'])[kn];ww[:outer[0]]=get(G,B,oa['WEIGHTS_0'])[kn];sm[:outer[0]]=rec[s['source_part']]['skin_matrix'][kn]
 pp,loc,nn=simple_primitive(s['v'],s['f'],s['no'],uv,skinmat,jt,ww,sm)
 # Preserve the original two target names and exact source boundary endpoints;
 # new interior is a static designed surface, not a qualified blink morph.
 targets=[];base=loc.copy();bn=nn.copy()
 for t in bp['targets']:
  dd=np.zeros_like(loc);dn=np.zeros_like(nn);dd[outer]=get(G,B,t['POSITION'])[ids];dn[outer]=get(G,B,t['NORMAL'])[ids];base-=dd;bn-=dn;targets.append(dict(POSITION=add(dd,'VEC3'),NORMAL=add(dn,'VEC3')))
 base[outer]=get(G,B,ba['POSITION'])[ids];bn[outer]=get(G,B,ba['NORMAL'])[ids];pp['attributes']['POSITION']=add(base,'VEC3',target=34962);pp['attributes']['NORMAL']=add(bn,'VEC3',target=34962);pp['targets']=targets;patchprim.append(pp);patchmeta.append(dict(side=sg,position_accessor=pp['attributes']['POSITION'],quad_index_accessor=add(s['quads'].ravel(),'SCALAR',5125),quad_count=len(s['quads']),face_boundary_vertex_indices=ids.tolist(),patch_boundary_vertex_indices=outer.tolist(),description='source-only new continuous quad patch; original body seam exact'));newparts.append((s['v'],s['f'],skinmat,uv,s['no']))
 # Fixed white shadow gradient; geometry remains independent of viewing angle.
 grad=np.arange(256)/255;Y=418+grad*52;alpha=np.clip((440-Y)/1.2,0,1);rgb=np.uint8(np.array([250,244,243])*(1-alpha[:,None])+np.array([181,175,181])*alpha[:,None]+.5);white_mat=mat(rgb[:,None,:],f'new_white_fixed_shadow_{sg}');wu=np.c_[np.full(len(w['q']),.5),np.clip((w['q'][:,1]-418)/52,0,1)];p0,_,_=simple_primitive(w['v'],w['f'],w['no'],wu,white_mat,*headarrays(len(w['v'])));z=add(np.zeros_like(w['v']),'VEC3');p0['targets']=[dict(POSITION=z,NORMAL=z) for _ in range(32)]
 p1,il,inorm=simple_primitive(i['v'],i['f'],i['no'],i['uv'],iris_preview_mat,*headarrays(len(i['v'])));oldp=G['meshes'][1+idx]['primitives'][1];targets=[]
 for t in oldp['targets']:
  # Original gaze Y/Z displacement preserved; depth follows the new support
  # analytic tangent. Continuous and compound states must be verified in stage05.
  delta=get(G,B,t['POSITION']).astype(float);uq=i['q'].copy();uq[:,0]+=sg*delta[:,1]*rate;uq[:,1]-=delta[:,2]*rate;uq[:,2]+=depth(*uq[:,:2].T)-depth(*i['q'][:,:2].T);v0=unproject(uq,sg);ln=np.linalg.solve(headsm[:3,:3],(v0-i['v']).T).T;ln[:,1:]=delta[:,1:];targets.append(dict(POSITION=add(ln,'VEC3'),NORMAL=add(np.zeros_like(ln),'VEC3')))
 p1['targets']=targets;eyep.append((p0,p1));
 # A real independent skinned upper lash. Existing disconnected old lash nodes
 # are preserved but not reactivated. No new view-dependent material.
 lashmat=mat(np.array([[[56,18,18]]],np.uint8),f'new_continuous_liner_{sg}');pl,_,_=simple_primitive(l['v'],l['f'],l['no'],l['uv'],lashmat,*headarrays(len(l['v'])));mi=len(H['meshes']);H['meshes'].append(dict(name=f'SourceDesign_UpperLash_{sg}',primitives=[pl],extras=dict(quad_index_accessor=add(l['quads'].ravel(),'SCALAR',5125),intentional_thin_sheet=True)));node=copy.deepcopy(G['nodes'][69]);node.pop('weights',None);node['name']=f'SourceDesign_UpperLash_{sg}';node['mesh']=mi;H['nodes'].append(node);H['nodes'][2]['children'].append(len(H['nodes'])-1);geo[idx]['material_ids']=[skinmat,white_mat,lashmat]
H['meshes'][0]['primitives']=[copy.deepcopy(G['meshes'][0]['primitives'][0]),*patchprim];H['meshes'][0]['extras']['workingQuadTopology']=dict(description='Source-only continuous new quad skin patches; original face boundary and body primitive protected',patches=patchmeta)
for idx,(p0,p1) in enumerate(eyep):H['meshes'][idx+1]['primitives']=[p0,p1];H['meshes'][idx+1]['extras']['white_quad_index_accessor']=add(whites[idx]['quads'].ravel(),'SCALAR',5125)
bodymat=mat(body_img,'source_body_eye_residue_cleanup');newti=H['materials'][bodymat]['pbrMetallicRoughness']['baseColorTexture']['index'];H['materials'][bodymat]=copy.deepcopy(G['materials'][20]);H['materials'][bodymat]['name']='source_body_eye_residue_cleanup';H['materials'][bodymat]['pbrMetallicRoughness']['baseColorTexture']['index']=newti;H['meshes'][0]['primitives'][0]['material']=bodymat
H['buffers'][0]['byteLength']=len(bb);js=json.dumps(H,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));result=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb
path=out/'diagnostic.glb';path.write_bytes(result);saved=path.read_bytes();H2,B2=unpack(saved);after,tex2,rec2=load(H2,B2);tex.update(tex2);assert B2[:len(B)]==B;assert H2['skins']==G['skins'] and H2['animations']==G['animations'] and H2['images'][:len(G['images'])]==G['images'];assert {k:v for k,v in H2['meshes'][0]['primitives'][0].items() if k!='material'}=={k:v for k,v in G['meshes'][0]['primitives'][0].items() if k!='material'};assert all(H2['meshes'][j]==G['meshes'][j] for j in range(3,len(G['meshes'])));assert np.array_equal(after[0][0],parts[0][0]);print('SAVED',sha(saved),flush=True)

# Exact static contact audit on the saved and evaluated triangles.
@njit
def seg_hit(p,q,a,b,c):
 d=q-p;e=b-a;f=c-a;h=np.cross(d,f);det=np.dot(e,h)
 if abs(det)<1e-15:return 0
 s=p-a;u=np.dot(s,h)/det
 if u< -1e-7 or u>1+1e-7:return 0
 j=np.cross(s,e);v=np.dot(d,j)/det;t=np.dot(f,j)/det
 if v< -1e-7 or u+v>1+1e-7 or t< -1e-7 or t>1+1e-7:return 0
 return 2 if u>1e-7 and v>1e-7 and u+v<1-1e-7 and t>1e-7 and t<1-1e-7 else 1
@njit
def hits(A,B,amin,amax,bmin,bmax,selftest):
 out=[];tol=1e-8
 for i in range(len(A)):
  for j in range(i+1 if selftest else 0,len(B)):
   if amax[i,0]+tol<bmin[j,0] or amin[i,0]-tol>bmax[j,0] or amax[i,1]+tol<bmin[j,1] or amin[i,1]-tol>bmax[j,1] or amax[i,2]+tol<bmin[j,2] or amin[i,2]-tol>bmax[j,2]:continue
   t=A[i];q=B[j];knd=0;sh=False
   for k in range(3):
    for l in range(3):
     if np.max(np.abs(t[k]-q[l]))<tol:sh=True
   for k in range(3):knd=max(knd,seg_hit(t[k],t[(k+1)%3],q[0],q[1],q[2]),seg_hit(q[k],q[(k+1)%3],t[0],t[1],t[2]))
   if knd==2:out.append((i,j,2,sh));continue
   n=np.cross(t[1]-t[0],t[2]-t[0]);n=n/max(np.sqrt(np.dot(n,n)),1e-30);m=np.cross(q[1]-q[0],q[2]-q[0]);m=m/max(np.sqrt(np.dot(m,m)),1e-30)
   if abs(np.dot(n,m))>1-1e-8 and max(abs(np.dot(q[0]-t[0],n)),abs(np.dot(q[1]-t[0],n)),abs(np.dot(q[2]-t[0],n)))<tol:out.append((i,j,3,sh))
   elif knd==1 and not sh:out.append((i,j,1,sh))
 return out
def audit(A,B,selftest=False):
 result=hits(A,B,A.min(1),A.max(1),B.min(1),B.max(1),selftest);d=dict(strict=0,nonshared_boundary=0,near_coplanar_overlap=0,near_coplanar_nonshared=0)
 for i,j,k,sh in result:
  if k==2:d['strict']+=1
  elif k==1:d['nonshared_boundary']+=1
  else:
   n=np.cross(A[i,1]-A[i,0],A[i,2]-A[i,0]);ix=np.delete(np.arange(3),np.argmax(abs(n)));p=Polygon(A[i][:,ix]);q=Polygon(B[j][:,ix]);inter=p.intersection(q)
   if inter.area>1e-14:d['near_coplanar_overlap']+=1
   elif not sh and not inter.is_empty:d['near_coplanar_nonshared']+=1
 return d
# Saved GLB primitive layout is explicit: 0 body; 1/2 skin; 3/4 and 5/6
# white/iris; 7/8 independent lashes. Do not inspect in-memory drafts instead.
contacts=[];geometry=[];seamstats=[];metrics=[]
for ix,sg in enumerate([-1,1]):
 li=1+ix;wi=3+2*ix;ii=wi+1;la=7+ix;local=[li,wi,ii,la];A={j:after[j][0][after[j][1]].astype(float) for j in local};lo=np.min([a.min((0,1)) for a in A.values()],axis=0);hi=np.max([a.max((0,1)) for a in A.values()],axis=0);D=after[0][0][after[0][1]].astype(float);A[0]=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];cc=[]
 for z,a in enumerate(local):
  for b in [0]+local[:z+1]:
   val=audit(A[a],A[b],a==b);cc.append(dict(part_a=a,part_b=b,**val));print('CONTACT',a,b,val,flush=True)
 contacts.extend(cc)
 s=skins[ix];lid=after[li];ids=s['source_body_indices'];oo=s['outer'];err=float(np.max(abs(lid[0][oo]-after[0][0][ids])));pr=H2['meshes'][0]['primitives'][li];bp=H2['meshes'][0]['primitives'][0];at=pr['attributes'];ba=bp['attributes'];weight_match=all(np.array_equal(get(H2,B2,at[k])[oo],get(H2,B2,ba[k])[ids]) for k in ['JOINTS_0','WEIGHTS_0','POSITION','NORMAL']);target_match=all(np.array_equal(get(H2,B2,t[k])[oo],get(H2,B2,u[k])[ids]) for t,u in zip(pr['targets'],bp['targets']) for k in ['POSITION','NORMAL']);assert err<1e-8 and weight_match and target_match;seamstats.append(dict(sign=sg,vertices=len(ids),position_max_model_units=err,source_base_position_normal_joints_weights_exact=weight_match,source_morph_endpoint_arrays_exact=target_match))
 for j in local:
  v,f,*_=after[j];tri=v[f];ar=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ed=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,ct=np.unique(ed,axis=0,return_counts=True);geometry.append(dict(part=j,sign=sg,vertices=len(v),triangles=len(f),degenerate=int((np.linalg.norm(ar,axis=1)<1e-12).sum()),nonmanifold=int((ct>2).sum()),boundary_edges=int((ct==1).sum()),reverse_front_triangles=int((ar[:,0]<=0).sum())))
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,20);small=ImageFont.truetype(font,16);canvas=Image.new('RGB',(1540,1540),'#f5f7f8');dr=ImageDraw.Draw(canvas);dr.text((20,14),'COMMON SURFACE | Unified eye reconstruction',font=ImageFont.truetype(bold,30),fill='#14283b');dr.text((20,54),'Fixed multiview liner and shared iris palette preview; source rig and eye geometry protected.',font=small,fill='#34485a')
for j,t in enumerate(['Reference','Original GLB','New rigged GLB','New geometry (flat)']):dr.text((20+380*j,94),t,font=head,fill='#14283b')
def paste(a,col,y,h=245):
 im=Image.fromarray(a) if isinstance(a,np.ndarray) else a;fac=min(360/im.width,h/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+380*col+(360-im.width)//2,y+(h-im.height)//2))
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 box=boxes[side];ref=Image.open(root/(names[0] if not side else names[1 if sg>0 else 2])).convert('RGB');ref=ref.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else ref;ref=ref.crop(box);r0,i0=render(parts,sg,side,4);r1,i1=render(after,sg,side,4);flat,_=render(after,sg,side,4,True);mask=np.zeros(i0.shape,np.uint8);cv2.fillPoly(mask,[np.round(((profile if side else front_curve)-box[:2])*4).astype(np.int32)],1);mask=mask>0
 def score(i,eye_ids):
  e=np.isin(i,eye_ids);yy,xx=np.where(e);return dict(iou=float((mask&e).sum()/max(1,(mask|e).sum())),center=[float(xx.mean()/4+box[0]),float(yy.mean()/4+box[1])],closed_background=int((binary_fill_holes(i>=0)&(i<0)).sum()))
 
 def dark(a):
  r,g,b=np.asarray(a).astype(float).transpose(2,0,1);return (r<135)&(g<70)&(b<70)&(r>b*1.18)
 refd=dark(np.array(ref.resize((i0.shape[1],i0.shape[0]),Image.Resampling.NEAREST)));d0=dark(r0);d1=dark(r1);di=lambda d:float((d&refd).sum()/max(1,(d|refd).sum()))
 metrics.append(dict(sign=sg,profile=bool(side),before=score(i0,[5,6,7,8]),after=score(i1,[3,4,5,6]),dark_iou_before=di(d0),dark_iou_after=di(d1)));y=125+k*285;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a');
 for j,a in enumerate([ref,r0,r1,flat]):paste(a,j,y+22)
for j,(sg,ps) in enumerate([(-1,parts),(-1,after),(1,parts),(1,after)]):
 dr.text((20+380*j,1270),f'OBLIQUE 45 | {sg:+d} | '+('original' if j%2==0 else 'new'),font=small,fill='#34485a');paste(render(ps,sg,0,4,angle=45)[0],j,1294,202)
dr.text((20,1511),'UNAPPROVED | CPU rest-pose preview; visual match, dynamic deformation and UE5 not qualified.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
# Preserve exact source images and body assets. Compare dimensions in native
# projected coordinates, so mirror order in the original iris fan is immaterial.
image_hashes=lambda g,b:[sha(b[g['bufferViews'][im['bufferView']].get('byteOffset',0):g['bufferViews'][im['bufferView']].get('byteOffset',0)+g['bufferViews'][im['bufferView']]['byteLength']]) for im in g['images']]
ih=image_hashes(G,B);assert ih==image_hashes(H2,B2)[:len(ih)];assert all(np.array_equal(after[0][k],parts[0][k]) for k in (0,1,3,4));dims=[np.ptp(project(after[j][0],sg)[:,:2],axis=0).tolist() for j,sg in [(4,-1),(6,1)]]
sweep=[]
for sg in (-1,1):
 for zoom,angleset in [(2,range(0,91,5)),(4,[0,30,45,75,90])]:
  for ang in angleset:
   _,ids=render(after,sg,0,zoom,angle=ang);other=[5,6] if sg<0 else [3,4];sweep.append(dict(sign=sg,angle=ang,zoom=zoom,closed_background=int((binary_fill_holes(ids>=0)&(ids<0)).sum()),far_eye_pixels=int(np.isin(ids,other).sum()) if ang==90 else None))
report=dict(status='source-only baseline re-established; new source-based rigged static candidate, NOT APPROVED',design=lock,design_sha256=sha((out/'design.json').read_bytes()),source_sha256=sha(raw),candidate_sha256=sha(saved),preservation=dict(original_binary_prefix=True,body_geometry_and_skin_primitive_exact=True,body_material_derived_eye_cleanup=body_cleanup,joints=len(G['skins'][0]['joints']),source_nodes=len(G['nodes']),output_nodes=len(H2['nodes']),animations=len(G['animations']),images=len(ih),original_image_hashes=ih,skin_and_inverse_bind_exact=True,body_skin_weights_exact=True,inactive_meshes_exact=True,body_morphs_exact=True),construction=geo,iris_palette_preview=iris_palette_audit,seams=seamstats,geometry=geometry,contacts=contacts,metrics=metrics,angle_sweep=sweep,iris_dimensions_native_px=dims,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['New eye-region topology, skin UV, preview textures and eye targets differ from source. Existing source animations retained, no claim of working blink/wink/continuous gaze; old disconnected eyelid/lash animation nodes unchanged, new lashes lack blink targets.','Eye iris uses retained original fan triangulation; all new skin/white/lash editing faces are quads.','CPU two-sided base-color rest-pose preview, not UE5.','Source aperture fit target was used in construction, so polygon overlap is not independent reference validation.','Approximate registration and manually traced visible boundary.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('METRICS',metrics,flush=True);print('GEOMETRY',geometry,flush=True);print('IRIS',dims,flush=True)
