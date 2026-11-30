import json,struct,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from shapely.geometry import Polygon,LineString,Point
from shapely import covers,linestrings
from numba import njit

# Neutral-shape design prototype. No production GLB replacement or animation claims.
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
out=Path(sys.argv[2]) if len(sys.argv)>2 else root/'stage01/working';out.mkdir(parents=True,exist_ok=True)
source=root/'model.glb' if (root/'model.glb').is_file() else root/'stage01/working/model.glb'; raw=source.read_bytes(); sha=hashlib.sha256(raw).hexdigest();assert sha=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);binbuf=raw[28+n:]
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=binbuf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
def sha_file(p):return hashlib.sha256(p.read_bytes()).hexdigest()
refs=[root/'ph3_00078_(1).png',root/'ph3_00084_(1).png',root/'ph3_00084_1(1).png']
refhash=['b22eb02ebc75db88a83992a51529faac848564eea58fb7fe167c69ef6958b4f2','d855be51560635e160916a9b8cada4345f090dd24458ac46ab611c9e61ed2600','e6a8b6e320847e3d8238ecd7da22b47b74bd0d9e53e73a2b77ac06bd4d388930']
# Original trace coordinates are in the normalized 1520-wide frame.
# Project-shared high-resolution references are pinned separately; no hash bypass.
if not all(p.is_file() for p in refs):
 refs=[root/'ph3_00078_.png',root/'ph3_00084_.png',root/'ph3_00084_1.png']
 refhash=['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9']
 assert all(Image.open(p).size==(2496,3360) for p in refs)
assert [sha_file(p) for p in refs]==refhash
# Manually traced visible boundaries (raw pixels), canonical positive lateral half.
# These trace the visible pigment/eye edge, not the hidden anatomical rim.
frontR=np.array([[788.3,267],[792,264.5],[802,260.5],[809,258.8],[817,257.6],[824,258.4],[829,260],[830.5,262.5],[828.3,269],[824,275],[819,278.8],[813,280.7],[806,281],[800,279.8],[795,276],[790.3,271]])
frontL=np.array([[731.7,267],[728,264.5],[717,260.8],[710,258.5],[702,257.8],[695,258.6],[690,260],[688.5,262.5],[691,269],[695,275],[700,279],[706,280.7],[713,281],[719,279.8],[725,276],[729.7,271]])
# mirror about 760.0, retain both traces before computing shared design
frontLcanon=frontL.copy();frontLcanon[:,0]=1520-frontLcanon[:,0];front=(frontR+frontLcanon)/2
# independently traced right-facing and mirrored left-facing side profiles.
# x columns: visible white rear, iris rear, iris front; y vertical.
sideR=np.array([[259,841.8,849.0,853.0],[262,841.6,848.1,853.1],[265,841.7,847.5,853.2],[268,842.0,847.0,853.0],[271,842.7,846.9,852.1],[274,843.5,847.1,851.4],[277,845.3,847.4,850.4],[279,847.4,848.2,849.7],[280,848.4,848.5,849.2]])
sideL=np.array([[259,678.4,671.0,667.1],[262,678.5,671.8,666.8],[265,678.3,672.5,666.9],[268,677.8,673.0,667.1],[271,677.2,673.1,667.8],[274,676.5,672.8,668.6],[277,674.5,672.4,669.7],[279,672.6,671.8,670.3],[280,671.8,671.5,670.8]])
sideLcanon=sideL.copy();sideLcanon[:,1:]=1520-sideLcanon[:,1:];side=(sideR+sideLcanon)/2
# Lash pigment outline and root estimates are recorded separately; no invented hidden root claim.
lash_front_R=[[782,268],[790,260],[801,254],[817,252],[829,252],[839,256],[846,256],[835,260],[831,266],[828,273],[823,277]]
lash_front_L=[[738,268],[730,260],[719,254],[703,252],[691,252],[681,256],[674,256],[685,260],[689,266],[692,273],[697,277]]
lash_side_R=[[831,254],[840,253],[846,250],[854,250],[862,253],[866,260],[864,267],[859,263],[854,258],[850,257],[842,259],[842,269],[844,276]]
lash_side_L=[[689,254],[680,253],[674,250],[666,250],[658,253],[654,260],[656,267],[661,263],[666,258],[670,257],[678,259],[678,269],[676,276]]
# Non-eye registration is inherited from measured head anchors; approximate, not camera calibration.
scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237
# x model depth, y model lateral, z model height. Canonical side is camera -90 degrees.
def lateral(x):return (np.asarray(x)-760)*scale/6000
def depth(x):return (np.asarray(x)*scale+tx-480)/6000
def height(y):return .425-(np.asarray(y)*scale+ty-480)/6000
def raw_y(z):return ((.425-np.asarray(z))*6000+480-ty)/scale
# Closed curve with arc-length sampling, new 80-vertex ring (old 160 layout not reused).
def closed_curve(p,N=80):
 p=np.vstack([p,p[0]]);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];spl=CubicSpline(t,p,bc_type='periodic');q=spl(np.linspace(0,t[-1],4001));s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];return np.stack([np.interp(np.linspace(0,s[-1],N,endpoint=False),s,q[:,i]) for i in range(2)],1)
rimraw=closed_curve(front);rimYZ=np.c_[lateral(rimraw[:,0]),height(rimraw[:,1])];poly=Polygon(rimYZ);assert poly.is_valid
# Iris front contour is partially occluded: ellipse inferred from visible lower arc and width.
cy=float(lateral(806.6));cz=float(height(266.0));ry=float(lateral(14.0+760));rz=15.0*scale/6000
# Construct the common eye depth surface using the three independent side-profile boundaries.
# Curves are in raw image coordinates; extrapolation outside the visible aperture is bounded.
ys=side[:,0];D=[PchipInterpolator(ys,depth(side[:,i]),extrapolate=False) for i in [1,2,3]]
# use the traced front curve to get lateral bounds per row
from shapely.geometry import LineString
rawpoly=Polygon(rimraw)
row_table=[]
for yy in np.linspace(258,280,89):
 s=rawpoly.intersection(LineString([(780,yy),(845,yy)]))
 if s.is_empty:continue
 lo,_,hi,_=s.bounds;row_table.append((yy,float(lateral(lo)),float(lateral(hi))))
rt=np.array(row_table);rowlo=PchipInterpolator(rt[:,0],rt[:,1]);rowhi=PchipInterpolator(rt[:,0],rt[:,2]);
def eye_depth(y,z):
 y=np.abs(np.asarray(y));z=np.asarray(z);r=raw_y(z);t=np.clip(r,259,280);t2=np.clip(r,rt[0,0],rt[-1,0]);lo=rowlo(t2);hi=rowhi(t2)
 w=ry*np.sqrt(np.maximum(0,1-((z-cz)/rz)**2));imin=np.maximum(lo,cy-w);imax=np.minimum(hi,cy+w)
 # the visible blue interval is clipped by aperture; use conservative lower width
 iwidth=np.maximum(imax-imin,.0025);a,d,e=[ip(t) for ip in D];s1=np.clip((e-d)/iwidth,.04,.85);s2=np.clip((d-a)/np.maximum(hi-imax,.0015),.06,.85)
 # smooth transition of the depth slopes across iris edge using a differentiable soft hinge
 k=.00030;h=lambda u: .5*(u+np.sqrt(u*u+k*k))
 x=e-s1*(y-imin)-(s2-s1)*h(y-imax)
 # convex inner extension; keeps inside white from protruding ahead of iris
 x-=s1*1.35*h(imin-y)
 # nonvisible top and bottom roll back gently to a natural covered surface
 x-=.0012*np.minimum(((r-t)/8)**2,3)
 return x
# Rebuild eye surfaces from actual prior white and iris topology. Geometry is common, not an offset of old depth.
# Existing white projected footprint is maintained; iris y/z is reparameterized to the shared ellipse.
def eye(side_sign):
 sc,ir=g['meshes'][2]['primitives'];s=acc(sc['attributes']['POSITION']).astype(float);i=acc(ir['attributes']['POSITION']).astype(float)
 s[:,1]=abs(s[:,1]);s[:,0]=eye_depth(s[:,1],s[:,2]);
 yc,zc=i[0,1:];ymax=np.max(abs(i[:,1]-yc));zmax=np.max(abs(i[:,2]-zc));i[:,1]=cy+(i[:,1]-yc)*ry/ymax;i[:,2]=cz+(i[:,2]-zc)*rz/zmax;i[:,0]=eye_depth(i[:,1],i[:,2])+.000035
 fs=acc(sc['indices']).reshape(-1,3).astype(int);fi=acc(ir['indices']).reshape(-1,3).astype(int)
 if side_sign<0:s[:,1]*=-1;i[:,1]*=-1;fs=fs[:,[0,2,1]];fi=fi[:,[0,2,1]]
 return s,fs,i,fi
# Intersect radial rays with actual socket boundary; new common core ends inside both sockets.
bp=g['meshes'][0]['primitives'][0];body=acc(303).astype(float)
for t in bp['targets'][:2]:body+=acc(t['POSITION'])
bf=acc(bp['indices']).reshape(-1,3).astype(int)
metas=g['meshes'][0]['extras']['workingQuadTopology']['patches'];seams=[body[m['face_boundary_vertex_indices']].copy() for m in metas];common=[]
for s in seams:q=s.copy();q[:,1]=abs(q[:,1]);common.append(q)
center=np.array(poly.centroid.coords[0]);dirs=rimYZ-center;dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
def ray_exit(P,d):
 l=LineString([center,center+d*.1]);x=Polygon(P[:,1:]).boundary.intersection(l);pts=[x] if x.geom_type=='Point' else list(x.geoms);ts=[float((np.array(p.coords[0])-center)@d) for p in pts if p.geom_type=='Point'];return min(t for t in ts if t>0)
radii=np.array([[ray_exit(p,d) for d in dirs] for p in common]);r0=np.linalg.norm(rimYZ-center,axis=1);gap=np.min(radii,axis=0)-r0;assert gap.min()>0
# New core radial strips, with rounded lip on outside of contact; actual triangle-sampled eye surface.
from matplotlib.tri import Triangulation,LinearTriInterpolator
sv,sf,iv,iff=eye(1)
# Sample the actual piecewise triangles, rather than only the analytic equation.
si=LinearTriInterpolator(Triangulation(sv[:,1],sv[:,2],sf),sv[:,0]);ii=LinearTriInterpolator(Triangulation(iv[:,1],iv[:,2],iff),iv[:,0])
def surface(q):
 x=np.asarray(si(q[:,0],q[:,1]).filled(np.nan));i=np.asarray(ii(q[:,0],q[:,1]).filled(np.nan));return np.fmax(x,i)
# Build the shared lid core and covered sclera from the same radial mesh.
# Outside the visible aperture the sclera shares the exact projected triangle partition
# with the skin, but is behind it. This is a structural constraint, not a color mask.
def seam_depth(p,d,r):
 q=center+d*r;best=None
 for j in range(len(p)):
  a,c=p[j],p[(j+1)%len(p)];v=c[1:]-a[1:];t=np.clip((q-a[1:])@v/max(v@v,1e-30),0,1);err=np.linalg.norm(q-(a[1:]+t*v));val=a[0]+t*(c[0]-a[0]);
  if best is None or err<best[0]:best=(err,val)
 return best[1]
outerX=np.mean([[seam_depth(p,d,r) for d,r in zip(dirs,rs)] for p,rs in zip(common,radii)],axis=0)
fractions=np.array([0,.018,.045,.10,.20,.36,.58]);lift=np.array([.000055,.00012,.00018,.00020,.00018,.00012,.00006]);V=[]
for t,l in zip(fractions,lift):
 yz=center+dirs*(r0+t*gap)[:,None];w=t*t*(3-2*t);x=(1-w)*eye_depth(yz[:,0],yz[:,1])+w*outerX+l
 V.append(np.c_[x,yz])
V=np.vstack(V);N=len(rimYZ);Q=np.array([[r*N+j,r*N+(j+1)%N,(r+1)*N+(j+1)%N,(r+1)*N+j] for r in range(len(fractions)-1) for j in range(N)],int)
def tri(Q):return np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]])
def orient(v,f):
 p=v[f];n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);return f if np.median(n[:,0])>0 else f[:,[0,2,1]]
F=orient(V,tri(Q))
# A quad disk fills the aperture via discrete harmonic parameterization of a 21x21 grid.
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
k=N//4;assert k*4==N
G=np.arange((k+1)**2).reshape(k+1,k+1);perim=np.r_[G[0,:-1],G[:-1,-1],G[-1,:0:-1],G[:0:-1,0]];assert len(perim)==N
inside=np.setdiff1d(G.ravel(),perim);L={int(i):j for j,i in enumerate(inside)};P=np.zeros(((k+1)**2,2));P[perim]=rimYZ;A=lil_matrix((len(inside),len(inside)));rhs=np.zeros((len(inside),2))
for i,j in L.items():
 A[j,j]=4
 for z in [i-1,i+1,i-k-1,i+k+1]:
  if z in L:A[j,L[z]]=-1
  else:rhs[j]+=P[z]
P[inside]=spsolve(A.tocsr(),rhs)
# Skin and sclera meet in projection at the aperture. Separate actual surfaces by design.
# Sclera extends four covered strips; all under-lid triangles use exactly the lid partition.
W=np.c_[eye_depth(P[:,0],P[:,1]),P];W[perim,0]=V[:N,0]-.000055
rings=7;T=V[N:rings*N].copy();T[:,0]-=.00020;W=np.vstack([W,T]);M=np.r_[perim,np.arange(len(P),len(W))];WQ=np.array([[G[r,c],G[r,c+1],G[r+1,c+1],G[r+1,c]] for r in range(k) for c in range(k)],int);WQ=np.vstack([WQ,M[Q[:(rings-1)*N]]]);WF=np.vstack([orient(W,tri(WQ[:k*k])),orient(W,tri(WQ[k*k:]))])
nx=np.cross(W[WF[:,1]]-W[WF[:,0]],W[WF[:,2]]-W[WF[:,0]])[:,0];print("white projected",nx.min(),(nx<=1e-13).sum(),flush=True);assert np.all(nx>1e-13)
# The static iris display surface is clipped against the white's actual triangles.
# This makes the offset exact across every triangle, not just at independent vertices.
# This display tessellation is NOT the final editable/morph-compatible iris topology.
from shapely.geometry import MultiPoint
_,_,oldI,oldIF=eye(1);iris_poly=MultiPoint(oldI[:,1:]).convex_hull
assert Polygon(V[-N:,1:]).covers(iris_poly), 'iris outline not covered by common white'
vv=[];ff=[];lookup={};iris_sources=[]
for t in WF:
 A=W[t];p=Polygon(A[:,1:]).intersection(iris_poly)
 if p.is_empty or p.geom_type!='Polygon' or p.area<1e-17:continue
 yz=np.array(p.exterior.coords)[:-1];mat=np.vstack([A[:,1:].T,np.ones(3)]);weights=np.c_[yz,np.ones(len(yz))]@np.linalg.inv(mat).T;x=weights@A[:,0]+.000025
 ix=[]
 for row,weight in zip(np.c_[x,yz],weights):
  key=tuple(np.round(row,11))
  if key not in lookup:lookup[key]=len(vv);vv.append(row);iris_sources.append((t.copy(),weight.copy()))
  ix.append(lookup[key])
 for j in range(1,len(ix)-1):
  ids=[ix[0],ix[j],ix[j+1]]
  if len(set(ids))<3:continue
  a0,b0,c0=np.asarray(vv)[ids];n=np.cross(b0-a0,c0-a0)
  if abs(n[0])<1e-15:continue
  ff.append(ids if n[0]>0 else [ids[0],ids[2],ids[1]])
IR=np.array(vv);IRF=np.array(ff,int)
iris_adjustment=0.
# Exposed static white and iris are now one common design; mirrored only at instantiation.
def eye_new(sign):
 w=W.copy();i=IR.copy();f=WF.copy();q=IRF.copy()
 if sign<0:w[:,1]*=-1;i[:,1]*=-1;f=f[:,[0,2,1]];q=q[:,[0,2,1]]
 return w,f,i,q
# Direct all-quad 80->30/32 seam transition with a dynamic-programming strip, constrained in projection.
def strip(inner,outer):
 def area(v):return np.sum(v[:,1]*np.roll(v[:,2],-1)-v[:,2]*np.roll(v[:,1],-1))
 ni,no=len(inner),len(outer);ii=np.arange(ni);oo=np.arange(no)
 if area(inner)<0:ii=ii[::-1]
 if area(outer)<0:oo=oo[::-1]
 I0=inner[ii];O0=outer[oo];p=Polygon(O0[:,1:],holes=[I0[:,1:]]);assert p.is_valid
 a=np.broadcast_to(I0[:,None,1:],(ni,no,2));b=np.broadcast_to(O0[None,:,1:],(ni,no,2));valid=covers(p.buffer(1e-10),linestrings(np.stack([a,b],2).reshape(-1,2,2))).reshape(ni,no)
 dist=np.linalg.norm(I0[:,None]-O0[None,:],axis=2);i0,j0=np.unravel_index(np.argmin(np.where(valid,dist,np.inf)),dist.shape);I=np.roll(np.arange(ni),-i0);J=np.roll(np.arange(no),-j0);I=np.r_[I,I[0]];J=np.r_[J,J[0]];W=np.vstack([I0,O0])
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
new=[];topology=[]
for sign,p in zip([-1,1],common):
 q,f=strip(V[-N:],p);mp=np.r_[np.arange(len(V)-N,len(V)),np.arange(len(V),len(V)+len(p))];v=np.vstack([V,p]);qq=np.vstack([Q,mp[q]]);ff=np.vstack([F,mp[f]]);ff=orient(v,ff)
 # Shared core is mirrored, exterior seam is matched to the actual body boundary.
 if sign<0:v[:,1]*=-1;ff=ff[:,[0,2,1]];qq=qq[:,[0,3,2,1]]
 new.append((v,ff,31 if sign<0 else 32));e=np.sort(np.concatenate([qq[:,[0,1]],qq[:,[1,2]],qq[:,[2,3]],qq[:,[3,0]]]),axis=1);_,c=np.unique(e,axis=0,return_counts=True);area=np.linalg.norm(np.cross(v[ff[:,1]]-v[ff[:,0]],v[ff[:,2]]-v[ff[:,0]]),axis=1);nn=np.cross(v[ff[:,1]]-v[ff[:,0]],v[ff[:,2]]-v[ff[:,0]]);topology.append(dict(vertices=len(v),quad_faces=len(qq),triangles=len(ff),boundary_edges=int((c==1).sum()),nonmanifold=int((c>2).sum()),degenerate=int((area<1e-12).sum()),front_negative=int((nn[:,0]<-1e-12).sum()),seam_max_error=float(np.max(abs(v[-len(p):]-seams[len(topology)])))))
# Snapshot the previous nasal-corrected prototype for the before/after comparison.
previous_core=[(body.copy(),bf.copy(),20)]+[(v.copy(),f.copy(),m) for v,f,m in new]
for sign in [-1,1]:
 w,f,i,k=eye_new(sign);previous_core.extend([(w,f,26 if sign<0 else 28),(i,k,30 if sign<0 else 33)])
# Common outer transition reconstruction. The two sides share every free depth
# variable; the aperture and both existing face seam loops are fixed. Optimize
# actual triangle normals, rather than smoothing the texture or a single view.
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from collections import defaultdict

def _unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def _norm(v,f):return _unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
def _edges(f):
 d=defaultdict(list)
 for i,t in enumerate(f):
  for u,v in zip(t,np.roll(t,-1)):d[tuple(sorted([int(u),int(v)]))].append(i)
 return d
free=np.arange(3*N,len(V));freeidx={int(v):i for i,v in enumerate(free)};x0=V[free,0].copy()*1000
# Body seam matching includes exact coordinate-welded neighboring face triangles.
bkeys=np.round(body,7);bed=defaultdict(list);bn=_norm(body,bf)
for k,t in enumerate(bf):
 for u,v in zip(t,np.roll(t,-1)):bed[tuple(sorted([tuple(bkeys[u]),tuple(bkeys[v])]))].append(k)
info=[]
for v,f,m in new:
 ed=_edges(f);pairs=np.array([a for e,a in ed.items() if len(a)==2 and any(x in freeidx for x in f[a].ravel())],int);allpairs=np.array([a for a in ed.values() if len(a)==2]);seam=[];bt=[]
 for (u,w),ks in ed.items():
  if len(ks)==1 and min(u,w)>=len(V):
   key=tuple(sorted([tuple(np.round(v[u],7)),tuple(np.round(v[w],7))]));ix=bed[key];assert len(ix)==1;seam.append(ks[0]);bt.append(ix[0])
 info.append((v.copy()*1000,f,pairs,allpairs,np.array(seam),np.array(bt)))

def residual(x):
 out=[]
 for v,f,pairs,allpairs,seam,bt in info:
  z=v.copy();z[free,0]=x;n=_norm(z,f);out.append((n[pairs[:,0]]-n[pairs[:,1]]).ravel());out.append(1.2*(n[seam]-bn[bt]).ravel())
 return np.r_[*out,.10*(x-x0)]
sp=lil_matrix((len(residual(x0)),len(x0)),dtype=np.int8);o=0
for v,f,pairs,allpairs,seam,bt in info:
 for a,b in pairs:
  ids=[freeidx[i] for i in np.unique(np.r_[f[a],f[b]]) if i in freeidx];sp[o:o+3,ids]=1;o+=3
 for a in seam:
  ids=[freeidx[i] for i in f[a] if i in freeidx];sp[o:o+3,ids]=1;o+=3
for i in range(len(x0)):sp[o+i,i]=1
fit=least_squares(residual,x0,jac_sparsity=sp.tocsr(),bounds=(x0-2.4,x0+2.4),max_nfev=100,ftol=1e-6,gtol=1e-6)
change=np.zeros(len(V));change[free]=(fit.x-x0)/1000
# Preserve the exact shared projected triangle partition of the white and lid.
V[:,0]+=change;W[len(P):,0]+=change[N:];
for j,(t,w) in enumerate(iris_sources):
 # All clipped iris vertices preserve the exact offset to the new white triangle.
 IR[j,0]=w@W[t,0]+.000025
transition_stats=[]
for i,(v0,f,pairs,allpairs,seam,bt) in enumerate(info):
 old=v0/1000;v=old.copy();v[:len(V),0]=V[:,0];a=_norm(old,f);b=_norm(v,f);angles=lambda n:np.degrees(np.arccos(np.clip((n[allpairs[:,0]]*n[allpairs[:,1]]).sum(1),-1,1)))
 aa=angles(a);bb=angles(b);sa=np.degrees(np.arccos(np.clip((a[seam]*bn[bt]).sum(1),-1,1)));sb=np.degrees(np.arccos(np.clip((b[seam]*bn[bt]).sum(1),-1,1)))
 transition_stats.append(dict(internal_over60_before_after=[int((aa>60).sum()),int((bb>60).sum())],internal_over90_before_after=[int((aa>90).sum()),int((bb>90).sum())],internal_max_before_after=[float(aa.max()),float(bb.max())],seam_max_before_after=[float(sa.max()),float(sb.max())],max_face_normal_change=float(np.max(np.degrees(np.arccos(np.clip((a*b).sum(1),-1,1))))),max_depth_displacement=float(abs(change).max())))
 new[i]=(v,f,new[i][2])
print('TRANSITION',transition_stats,flush=True)
# Render actual arrays using depth-buffer rasterization. No skinning of candidate; static body morphs included.
base=[]
for m in range(3):
 for p in g['meshes'][m]['primitives']:
  v=acc(p['attributes']['POSITION']).astype(float)
  if m==0:
   for t in p.get('targets',[])[:2]:v+=acc(t['POSITION'])
  base.append((v,acc(p['indices']).reshape(-1,3).astype(int),p['material']))
cand=[(body,bf,20)]+new
for sign in [-1,1]:
 s,f,i,k=eye_new(sign);cand.extend([(s,f,26 if sign<0 else 28),(i,k,30 if sign<0 else 33)])
@njit
def raster(v,f,m,D,I,shade):
 H,W=D.shape
 for k in range(len(f)):
  a,b,c=f[k];x0,y0,z0=v[a];x1,y1,z1=v[b];x2,y2,z2=v[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(d)<1e-10 or (m not in (26,28,30,33) and d>=0):continue
  for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
   for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
    u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
    if min(u,w,t)<-1e-7:continue
    z=u*z0+w*z1+t*z2
    if z>D[y,x]:D[y,x]=z;I[y,x]=m;shade[y,x]=k

def render(parts,ang,size=960):
 theta=np.deg2rad(ang);c,s=np.cos(theta),np.sin(theta);D=np.full((size,size),-1e9);I=np.full((size,size),-1,np.int16);rgb=np.full((size,size,3),245,np.uint8);sc=6000*size/960
 for v,f,m in parts:
  q=np.c_[(v[:,1]*c-v[:,0]*s)*sc+size/2,(.425-v[:,2])*sc+size/2,v[:,0]*c+v[:,1]*s];idx=np.full_like(I,-1,dtype=np.int32);raster(q,f,m,D,I,idx);mask=idx>=0
  color=np.array([224,174,155] if m in [20,31,32] else [246,246,245] if m in [26,28] else [69,142,189]);nn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-30);light=np.array([.84,.15,.52]);lum=.70+.30*np.clip(abs(nn@light),0,1);rgb[mask]=np.uint8(np.clip(color[None,:]*lum[idx[mask],None],0,255))
 return rgb,I
# Save design prototype to a temporary GLB, reload with trimesh, check vertices/triangles and render reloaded arrays.
# This is intentionally NOT the rigged production model.
import tempfile,trimesh
with tempfile.TemporaryDirectory() as tmp:
 scene=trimesh.Scene()
 for k,(v,f,m) in enumerate(cand):scene.add_geometry(trimesh.Trimesh(vertices=v,faces=f,process=False),geom_name=f'p{k}_{m}',node_name=f'p{k}_{m}')
 p=Path(tmp)/'prototype.glb';p.write_bytes(scene.export(file_type='glb'));loaded=trimesh.load(p,force='scene',process=False);reloaded=[]
 for k,(v,f,m) in enumerate(cand):
  a=loaded.geometry[f'p{k}_{m}'];assert np.array_equal(a.faces,f) and np.max(abs(a.vertices-v))<4e-8;reloaded.append((np.asarray(a.vertices),np.asarray(a.faces),m))
 cand=reloaded;proto_hash=sha_file(p)
 previous_scene=trimesh.Scene()
 for k,(v,f,m) in enumerate(previous_core):previous_scene.add_geometry(trimesh.Trimesh(vertices=v,faces=f,process=False),geom_name=f'p{k}_{m}',node_name=f'p{k}_{m}')
 pp=Path(tmp)/'previous.glb';pp.write_bytes(previous_scene.export(file_type='glb'));previous_hash=sha_file(pp);assert previous_hash=='bc1da270c649fcfc255ae596159e5f29c42e53eb120d4eb9bedef4ca5fc7e98c',previous_hash
 previous_loaded=trimesh.load(pp,force='scene',process=False);previous_core=[(np.asarray(previous_loaded.geometry[f'p{k}_{m}'].vertices),np.asarray(previous_loaded.geometry[f'p{k}_{m}'].faces),m) for k,(v,f,m) in enumerate(previous_core)]
# Rendering metrics: each view, material id and eight-connected closed background.
from scipy.ndimage import binary_fill_holes
views=[0,-45,45,-90,90];renders={};stats=[]
for angle in views:
 old,oi=render(base,angle);im,ids=render(cand,angle);renders[angle]=(old,im,oi,ids);stats.append(dict(angle=angle,old_white=int(np.isin(oi,[26,28]).sum()),new_white=int(np.isin(ids,[26,28]).sum()),old_iris=int((oi==30).sum()),new_iris=int(np.isin(ids,[30,33]).sum()),closed_background=int((binary_fill_holes(ids>=0,structure=np.ones((3,3)))&(ids<0)).sum())))
def nasal_metrics(ids):
 result=[]
 for sign,white,blue in [(-1,26,30),(1,28,33)]:
  n=o=rows=0;by=[]
  for r in range(ids.shape[0]):
   ir=np.where(ids[r]==blue)[0];wh=np.where(ids[r]==white)[0]
   # legacy iris uses material 30 on both sides; separate by screen half at front
   if blue==33 and not len(ir):ir=np.where((ids[r]==30)&(np.arange(ids.shape[1])>=ids.shape[1]//2))[0]
   if sign<0:ir=ir[ir<ids.shape[1]//2]
   else:ir=ir[ir>=ids.shape[1]//2]
   if not len(ir):continue
   a=int((wh>ir.max()).sum() if sign<0 else (wh<ir.min()).sum());b=int((wh<ir.min()).sum() if sign<0 else (wh>ir.max()).sum());n+=a;o+=b;rows+=a>0;by.append([r,a,b])
  result.append(dict(side=sign,nasal_white=n,temporal_white=o,nasal_visible_rows=rows,rows=by))
 return result
print('NASAL',[(q['side'],q['nasal_white'],q['temporal_white'],q['nasal_visible_rows']) for q in nasal_metrics(renders[0][3])],flush=True)
# Extended static audit of saved/reloaded prototype: strict crossing and near-coplanar/contact classes.
@njit
def seg(p,q,a,b,c):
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
   for k in range(3):knd=max(knd,seg(t[k],t[(k+1)%3],q[0],q[1],q[2]),seg(q[k],q[(k+1)%3],t[0],t[1],t[2]))
   if knd==2:out.append((i,j,2,sh));continue
   n=np.cross(t[1]-t[0],t[2]-t[0]);n=n/max(np.sqrt(np.dot(n,n)),1e-30);m=np.cross(q[1]-q[0],q[2]-q[0]);m=m/max(np.sqrt(np.dot(m,m)),1e-30)
   if abs(np.dot(n,m))>1-1e-8 and max(abs(np.dot(q[0]-t[0],n)),abs(np.dot(q[1]-t[0],n)),abs(np.dot(q[2]-t[0],n)))<tol:out.append((i,j,3,sh))
   elif knd==1 and not sh:out.append((i,j,1,sh))
 return out
def audit(A,B,selftest=False):
 out=hits(A,B,A.min(1),A.max(1),B.min(1),B.max(1),selftest);d=dict(strict=0,nonshared_boundary=0,near_coplanar_overlap=0,near_coplanar_nonshared=0)
 for i,j,k,sh in out:
  if k==2:d['strict']+=1
  elif k==1:d['nonshared_boundary']+=1
  else:
   n=np.cross(A[i,1]-A[i,0],A[i,2]-A[i,0]);ix=np.delete(np.arange(3),np.argmax(abs(n)));p=Polygon(A[i][:,ix]);q=Polygon(B[j][:,ix]);inter=p.intersection(q)
   if inter.area>1e-14:d['near_coplanar_overlap']+=1
   elif not sh and not inter.is_empty:d['near_coplanar_nonshared']+=1
 return d
static=[]
for lid,sc,ir in [(1,3,4),(2,5,6)]:
 A,B,C=[cand[i][0][cand[i][1]].astype(float) for i in [lid,sc,ir]];D=cand[0][0][cand[0][1]].astype(float);lo=np.min([A.min((0,1)),B.min((0,1)),C.min((0,1))],axis=0);hi=np.max([A.max((0,1)),B.max((0,1)),C.max((0,1))],axis=0);D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];d={}
 for name,x,y,st in [('face_lid',D,A,False),('lid_self',A,A,True),('lid_white',A,B,False),('lid_iris',A,C,False),('white_iris',B,C,False),('face_white',D,B,False),('face_iris',D,C,False),('white_self',B,B,True),('iris_self',C,C,True)]:d[name]=audit(x,y,st)
 static.append(d);print('static',lid,d,flush=True)
all_views=[]
for size,angles in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for angle in angles:
  ids=renders[angle][3] if size==960 and angle in renders else render(cand,angle,size)[1];holes=int((binary_fill_holes(ids>=0,structure=np.ones((3,3)))&(ids<0)).sum());far=int(np.isin(ids,[28,33] if angle==-90 else [26,30]).sum()) if abs(angle)==90 else None;all_views.append(dict(size=size,angle=angle,closed_background=holes,far_eye_pixels=far))
# Hold-out reference readings at rows not used to define side curves. Manually read on actual enlarged originals.
# Values are approximate raw-pixel outer eye and visible iris boundaries, not calibrated 3D landmarks.
holdR=[[260,841.8,848.7,853.0],[263,841.7,847.8,853.1],[266,841.0,847.0,853.2],[269,841.5,846.8,852.7],[272,842.2,846.9,851.6],[275,843.0,846.9,851.4],[278,845.7,847.1,850.0]]
holdL=[[260,678.1,671.3,667.0],[263,678.2,672.1,666.9],[266,678.9,673.0,666.9],[269,678.5,673.1,667.3],[272,677.7,673.2,668.4],[275,677.0,673.1,668.7],[278,674.3,672.8,670.0]]
held=[]
for angle,data in [(-90,holdR),(90,holdL)]:
 for label,ids in [('current',renders[angle][2]),('prototype',renders[angle][3])]:
  E=[]
  for yy,*q in data:
   rr=int(round(yy*scale+ty));allx=np.where(np.isin(ids[rr],[26,28,30,33]))[0];ix=np.where(np.isin(ids[rr],[30,33]))[0]
   if not len(allx) or not len(ix):continue
   if angle<0:t=np.array(q)*scale+tx;est=np.array([allx.min()+.5,ix.min()+.5,ix.max()+.5])
   else:t=960-((1520-np.array(q))*scale+tx);est=np.array([allx.max()+.5,ix.max()+.5,ix.min()+.5])
   E.extend(abs(est-t).tolist())
  held.append(dict(angle=angle,mesh=label,mean_absolute_error_px=float(np.mean(E)),sample_count=len(E)))
# Front hold-out readings at distinct horizontal scanlines, using both original eyes.
# These are manually read visible eye endpoints, not hidden anatomical boundaries.
hold_front_R=[[264,791.5,830.0],[266,789.0,829.8],[269,788.8,828.4],[272,790.0,826.8],[275,792.5,824.0],[278,796.8,820.7],[280,801.5,816.0]]
hold_front_L=[[264,690.0,728.0],[266,690.6,731.0],[269,692.0,731.0],[272,693.5,729.6],[275,696.1,727.2],[278,699.3,723.0],[280,704.0,718.3]]
front_held=[]
for label,ids in [('current',renders[0][2]),('prototype',renders[0][3])]:
 for name,data,half in [('right_image',hold_front_R,1),('left_image',hold_front_L,-1)]:
  E=[]
  for yy,lo,hi in data:
   r=int(round(yy*scale+ty));x=np.where(np.isin(ids[r],[26,28,30,33]))[0];x=x[x>=480] if half>0 else x[x<480]
   if not len(x):continue
   E.extend(abs(np.array([x.min()+.5,x.max()+.5])-((np.array([lo,hi])-760)*scale+480)).tolist())
  front_held.append(dict(mesh=label,eye=name,mean_absolute_error_px=float(np.mean(E)),sample_count=len(E)))
print('heldout',held,front_held,'render holes',sum(x['closed_background'] for x in all_views),'far',[(x['size'],x['angle'],x['far_eye_pixels']) for x in all_views if x['far_eye_pixels'] is not None],flush=True)
# Same-scale original and before/after renders of the actual saved/reloaded meshes.
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';boldfont='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
titlefont=ImageFont.truetype(boldfont,28);small=ImageFont.truetype(font,17);head=ImageFont.truetype(boldfont,19)
canvas=Image.new('RGB',(1440,1260),(241,244,246));draw=ImageDraw.Draw(canvas)
draw.text((24,20),'STAGE 01 | Common skin transition reconstruction',font=titlefont,fill='#14283b')
draw.text((24,57),'Same aperture, iris dimensions and face seam. Static neutral-shape prototypes; no lash or texture integration.',font=small,fill='#34485a')
for j,t in enumerate(['Original reference','Before | nasal-corrected core','After | reconstructed transition']):draw.text((24+j*470,100),t,font=head,fill='#14283b')
raws=[Image.open(p).convert('RGB') for p in refs]
raws=[im if im.width==1520 else im.resize((1520,round(im.height*1520/im.width)),Image.Resampling.LANCZOS) for im in raws]
rows=[(0,(545,520,775,655),'FRONT | one eye'),(-90,(550,515,690,655),'SIDE | -90 deg'),(90,(270,515,410,655),'SIDE | +90 deg'),(-45,(205,520,780,665),'OBLIQUE | -45 deg'),(45,(180,520,755,665),'OBLIQUE | +45 deg')]
for k,(ang,crop,label) in enumerate(rows):
 y=135+k*210;draw.text((24,y),label,font=head,fill='#34485a');z=1600/960
 if ang==0:ref=raws[0].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,760-480/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==-90:ref=raws[2].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,-tx/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==90:ref=raws[1].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,1520-(960-tx)/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 else:ref=None
 ims=[ref,Image.fromarray(render(previous_core,ang,1600)[0]),Image.fromarray(render(cand,ang,1600)[0])]
 for j,im in enumerate(ims):
  if im is None:draw.text((30,y+89),'No oblique reference',font=small,fill='#77838c');continue
  q=im.crop(tuple(int(round(x*z)) for x in crop));factor=min(438/q.width,176/q.height);q=q.resize((round(q.width*factor),round(q.height*factor)),Image.Resampling.LANCZOS);canvas.paste(q,(24+j*470+(438-q.width)//2,y+28))
draw.text((24,1195),'Actual mesh triangles, material IDs and flat directional shading. Both prototypes were saved and reloaded.',font=small,fill='#34485a')
draw.text((24,1220),'NOT APPROVED: side contour target and upper lash appearance remain incomplete. Rigged production GLB is unchanged.',font=small,fill='#763b2d')
canvas.save(out/'comparison.png')
# Measure trace vs independent raw pixel color threshold on alternate rows, not a final acceptance test.
# Fit and evaluation are independent samples of the same illustration, not independent photographs.
report=dict(stage='01',status='unapproved transition-reconstructed static design; production GLB unchanged',source_sha256=sha,reference_hashes=dict(zip([p.name for p in refs],refhash)),registration=dict(scale=scale,ty=ty,side_tx=tx,front_center_x=760,method='inherited approximate non-eye anchor transform; front center fixed; not calibrated'),trace_raw_pixels=dict(front_right=frontR.tolist(),front_left=frontL.tolist(),front_shared=front.tolist(),side_right=sideR.tolist(),side_left=sideL.tolist(),side_shared=side.tolist(),lash_front_right=lash_front_R,lash_front_left=lash_front_L,lash_side_right=lash_side_R,lash_side_left=lash_side_L,notes='manual traces of visible boundaries; hidden iris and lash root not directly observable'),design=dict(rim_arc_samples=N,radial_fractions=fractions.tolist(),iris_center_yz=[cy,cz],iris_radii_yz=[ry,rz],iris_nominal_gap=.000025,iris_display_triangles=len(IRF),iris_display_vertices=len(IR),iris_tessellation="static conforming triangles, not final morph topology",contact_gap=.000055,white_quad_faces=len(WQ),white_vertices=len(W),white_covered_rings=rings-1,common_core_vertices=len(V),common_core_quads=len(Q),rim_width_model_units=float(np.ptp(rimYZ[:,0])),rim_height_model_units=float(np.ptp(rimYZ[:,1])),minimum_projected_socket_margin=float(gap.min()),prototype_glb_sha256=proto_hash,prototype_reloaded=True,prototype_saved_only_in_temporary_directory=True,white_and_iris_mirror_exact=True,topology=topology),render=stats,extended_render=all_views,static_contact=dict(method='strict noncoplanar segment-triangle, inclusive nonshared boundary, near-coplanar projected positive area >1e-14, tolerance 1e-8; intended shared contacts excluded',pairs=static),holdout=dict(side_right=holdR,side_left=holdL,results=held,front_right=hold_front_R,front_left=hold_front_L,front_results=front_held,side_target_px=float(.02*np.max(side[:,3]-side[:,1])*scale),front_target_px=float(.02*np.ptp(front[:,0])*scale),target='2% of original visible eye width in each view; approximate manual points on same source, no final acceptance'),limitations=['Transition-reconstructed static core not integrated with skin, morphs, UVs, lashes or production GLB.','Prototype rendering uses material ID diffuse approximation; no final texture.','White and lid share covered triangle partition; iris static display clipped to white triangles. Static contact audit limited to prototype pairs, no dynamic collision certification.','Iris ellipse and depth extrapolation are design assumptions, not uniquely observable from drawings.','Hold-out scanlines on the same drawings are separate from the fitted points but not independent camera views or final contour acceptance. No dynamic collision, UE5, initial original GLB verification or binary GitHub transfer.'])
report['transition_reconstruction']=dict(previous_prototype_sha256=previous_hash,stats=transition_stats,free_vertices=len(free),optimization_cost=float(fit.cost),max_nfev=100,regularization=.10,seam_weight=1.2,bounds_mm=2.4);report['nasal_white_front']=nasal_metrics(renders[0][3]);report['comparison_sha256']=sha_file(out/'comparison.png');(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','render']},indent=2));print({k:v for k,v in report['design'].items() if k!='topology'});print([{k:v for k,v in m.items() if k!='quad_indices'} for m in topology])
