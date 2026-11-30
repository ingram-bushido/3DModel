import json,struct,hashlib,sys,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.interpolate import CubicSpline,PchipInterpolator,LinearNDInterpolator,NearestNDInterpolator
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
from scipy.optimize import least_squares
from shapely.geometry import Polygon,LineString,MultiPoint
from shapely import covers,linestrings
from collections import defaultdict
from numba import njit
import trimesh,tempfile
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data');out=Path(sys.argv[2]) if len(sys.argv)>2 else root/'stage01/working';out.mkdir(parents=True,exist_ok=True)
raw=(root/'model.glb').read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest(); assert sha(raw)=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);binbuf=raw[28+n:]
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=binbuf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
refs=[root/'ph3_00078_.png',root/'ph3_00084_.png',root/'ph3_00084_1.png']; refhash=['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9'];assert [sha(p.read_bytes()) for p in refs]==refhash
# Reproduce retained static design exactly from design_stage01.py. No new geometry fit.
frontR=np.array([[788.3,267],[792,264.5],[802,260.5],[809,258.8],[817,257.6],[824,258.4],[829,260],[830.5,262.5],[828.3,269],[824,275],[819,278.8],[813,280.7],[806,281],[800,279.8],[795,276],[790.3,271]])
frontL=np.array([[731.7,267],[728,264.5],[717,260.8],[710,258.5],[702,257.8],[695,258.6],[690,260],[688.5,262.5],[691,269],[695,275],[700,279],[706,280.7],[713,281],[719,279.8],[725,276],[729.7,271]])
frontLcanon=frontL.copy();frontLcanon[:,0]=1520-frontLcanon[:,0];front=(frontR+frontLcanon)/2
sideR=np.array([[259,841.8,849.0,853.0],[262,841.6,848.1,853.1],[265,841.7,847.5,853.2],[268,842.0,847.0,853.0],[271,842.7,846.9,852.1],[274,843.5,847.1,851.4],[277,845.3,847.4,850.4],[279,847.4,848.2,849.7],[280,848.4,848.5,849.2]])
sideL=np.array([[259,678.4,671.0,667.1],[262,678.5,671.8,666.8],[265,678.3,672.5,666.9],[268,677.8,673.0,667.1],[271,677.2,673.1,667.8],[274,676.5,672.8,668.6],[277,674.5,672.4,669.7],[279,672.6,671.8,670.3],[280,671.8,671.5,670.8]])
sideLcanon=sideL.copy();sideLcanon[:,1:]=1520-sideLcanon[:,1:];side=(sideR+sideLcanon)/2
scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237
lateral=lambda x:(np.asarray(x)-760)*scale/6000;depth=lambda x:(np.asarray(x)*scale+tx-480)/6000;height=lambda y:.425-(np.asarray(y)*scale+ty-480)/6000;raw_y=lambda z:((.425-np.asarray(z))*6000+480-ty)/scale
p=np.vstack([front,front[0]]);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];spl=CubicSpline(t,p,bc_type='periodic');q=spl(np.linspace(0,t[-1],4001));s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];N=80;rimraw=np.stack([np.interp(np.linspace(0,s[-1],N,endpoint=False),s,q[:,i]) for i in range(2)],1);rimYZ=np.c_[lateral(rimraw[:,0]),height(rimraw[:,1])];poly=Polygon(rimYZ)
cy=float(lateral(806.6));cz=float(height(266.0));ry=float(lateral(774));rz=15*scale/6000
D=[PchipInterpolator(side[:,0],depth(side[:,i]),extrapolate=False) for i in [1,2,3]];rawpoly=Polygon(rimraw);row_table=[]
for yy in np.linspace(258,280,89):
 s=rawpoly.intersection(LineString([(780,yy),(845,yy)]))
 if not s.is_empty:
  lo,_,hi,_=s.bounds;row_table.append((yy,float(lateral(lo)),float(lateral(hi))))
rt=np.array(row_table);rowlo=PchipInterpolator(rt[:,0],rt[:,1]);rowhi=PchipInterpolator(rt[:,0],rt[:,2])
def eye_depth(y,z):
 y=np.abs(np.asarray(y));z=np.asarray(z);r=raw_y(z);t=np.clip(r,259,280);t2=np.clip(r,rt[0,0],rt[-1,0]);lo=rowlo(t2);hi=rowhi(t2);w=ry*np.sqrt(np.maximum(0,1-((z-cz)/rz)**2));imin=np.maximum(lo,cy-w);imax=np.minimum(hi,cy+w);iwidth=np.maximum(imax-imin,.0025);a,d,e=[ip(t) for ip in D];s1=np.clip((e-d)/iwidth,.04,.85);s2=np.clip((d-a)/np.maximum(hi-imax,.0015),.06,.85);k=.00030;h=lambda u:.5*(u+np.sqrt(u*u+k*k));x=e-s1*(y-imin)-(s2-s1)*h(y-imax);x-=s1*1.35*h(imin-y);x-=.0012*np.minimum(((r-t)/8)**2,3);return x
bp=g['meshes'][0]['primitives'][0];body=acc(303).astype(float)
for t in bp['targets'][:2]:body+=acc(t['POSITION'])
bf=acc(bp['indices']).reshape(-1,3).astype(int);metas=g['meshes'][0]['extras']['workingQuadTopology']['patches'];seams=[body[m['face_boundary_vertex_indices']].copy() for m in metas];common=[]
for s in seams:q=s.copy();q[:,1]=abs(q[:,1]);common.append(q)
center=np.array(poly.centroid.coords[0]);dirs=rimYZ-center;dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
def ray_exit(P,d):
 l=LineString([center,center+d*.1]);x=Polygon(P[:,1:]).boundary.intersection(l);pts=[x] if x.geom_type=='Point' else list(x.geoms);ts=[float((np.array(p.coords[0])-center)@d) for p in pts if p.geom_type=='Point'];return min(t for t in ts if t>0)
radii=np.array([[ray_exit(p,d) for d in dirs] for p in common]);r0=np.linalg.norm(rimYZ-center,axis=1);gap=np.min(radii,axis=0)-r0;assert gap.min()>0
def seam_depth(p,d,r):
 q=center+d*r;best=None
 for j in range(len(p)):
  a,c=p[j],p[(j+1)%len(p)];v=c[1:]-a[1:];t=np.clip((q-a[1:])@v/max(v@v,1e-30),0,1);err=np.linalg.norm(q-(a[1:]+t*v));val=a[0]+t*(c[0]-a[0]);
  if best is None or err<best[0]:best=(err,val)
 return best[1]
outerX=np.mean([[seam_depth(p,d,r) for d,r in zip(dirs,rs)] for p,rs in zip(common,radii)],axis=0);fractions=np.array([0,.018,.045,.10,.20,.36,.58]);lift=np.array([.000055,.00012,.00018,.00020,.00018,.00012,.00006]);V=[]
for t,l in zip(fractions,lift):
 yz=center+dirs*(r0+t*gap)[:,None];w=t*t*(3-2*t);x=(1-w)*eye_depth(yz[:,0],yz[:,1])+w*outerX+l;V.append(np.c_[x,yz])
V=np.vstack(V);Q=np.array([[r*N+j,r*N+(j+1)%N,(r+1)*N+(j+1)%N,(r+1)*N+j] for r in range(len(fractions)-1) for j in range(N)],int)
def tri(Q):return np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]])
def orient(v,f):
 p=v[f];n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);return f if np.median(n[:,0])>0 else f[:,[0,2,1]]
F=orient(V,tri(Q));k=N//4;G=np.arange((k+1)**2).reshape(k+1,k+1);perim=np.r_[G[0,:-1],G[:-1,-1],G[-1,:0:-1],G[:0:-1,0]];inside=np.setdiff1d(G.ravel(),perim);L={int(i):j for j,i in enumerate(inside)};P=np.zeros(((k+1)**2,2));P[perim]=rimYZ;A=lil_matrix((len(inside),len(inside)));rhs=np.zeros((len(inside),2))
for i,j in L.items():
 A[j,j]=4
 for z in [i-1,i+1,i-k-1,i+k+1]:
  if z in L:A[j,L[z]]=-1
  else:rhs[j]+=P[z]
P[inside]=spsolve(A.tocsr(),rhs);W=np.c_[eye_depth(P[:,0],P[:,1]),P];W[perim,0]=V[:N,0]-.000055;T=V[N:].copy();T[:,0]-=.00020;W=np.vstack([W,T]);M=np.r_[perim,np.arange(len(P),len(W))];WQ=np.array([[G[r,c],G[r,c+1],G[r+1,c+1],G[r+1,c]] for r in range(k) for c in range(k)],int);WQ=np.vstack([WQ,M[Q]]);WF=np.vstack([orient(W,tri(WQ[:k*k])),orient(W,tri(WQ[k*k:]))]);assert np.all(np.cross(W[WF[:,1]]-W[WF[:,0]],W[WF[:,2]]-W[WF[:,0]])[:,0]>1e-13)
oldI=acc(g['meshes'][2]['primitives'][1]['attributes']['POSITION']).astype(float);yc,zc=oldI[0,1:];oldI[:,1]=cy+(oldI[:,1]-yc)*ry/np.max(abs(oldI[:,1]-yc));oldI[:,2]=cz+(oldI[:,2]-zc)*rz/np.max(abs(oldI[:,2]-zc));iris_poly=MultiPoint(oldI[:,1:]).convex_hull;assert Polygon(V[-N:,1:]).covers(iris_poly)
vv=[];ff=[];lookup={};iris_sources=[]
for t in WF:
 A=W[t];p=Polygon(A[:,1:]).intersection(iris_poly)
 if p.is_empty or p.geom_type!='Polygon' or p.area<1e-17:continue
 yz=np.array(p.exterior.coords)[:-1];mat=np.vstack([A[:,1:].T,np.ones(3)]);weights=np.c_[yz,np.ones(len(yz))]@np.linalg.inv(mat).T;x=weights@A[:,0]+.000025;ix=[]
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
new=[];quads=[]
for sign,p in zip([-1,1],common):
 q,f=strip(V[-N:],p);mp=np.r_[np.arange(len(V)-N,len(V)),np.arange(len(V),len(V)+len(p))];v=np.vstack([V,p]);qq=np.vstack([Q,mp[q]]);ff=orient(v,np.vstack([F,mp[f]]))
 if sign<0:v[:,1]*=-1;ff=ff[:,[0,2,1]];qq=qq[:,[0,3,2,1]]
 new.append((v,ff,31 if sign<0 else 32));quads.append(qq)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def norm(v,f):return unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
def edges(f):
 d=defaultdict(list)
 for i,t in enumerate(f):
  for u,v in zip(t,np.roll(t,-1)):d[tuple(sorted([int(u),int(v)]))].append(i)
 return d
free=np.arange(3*N,len(V));freeidx={int(v):i for i,v in enumerate(free)};x0=V[free,0].copy()*1000;bkeys=np.round(body,7);bed=defaultdict(list);bn=norm(body,bf)
for k,t in enumerate(bf):
 for u,v in zip(t,np.roll(t,-1)):bed[tuple(sorted([tuple(bkeys[u]),tuple(bkeys[v])]))].append(k)
info=[]
for v,f,m in new:
 ed=edges(f);pairs=np.array([a for e,a in ed.items() if len(a)==2 and any(x in freeidx for x in f[a].ravel())],int);seam=[];bt=[]
 for (u,w),ks in ed.items():
  if len(ks)==1 and min(u,w)>=len(V):
   key=tuple(sorted([tuple(np.round(v[u],7)),tuple(np.round(v[w],7))]));ix=bed[key];assert len(ix)==1;seam.append(ks[0]);bt.append(ix[0])
 info.append((v.copy()*1000,f,pairs,np.array(seam),np.array(bt)))
def residual(x):
 out=[]
 for v,f,pairs,seam,bt in info:
  z=v.copy();z[free,0]=x;n=norm(z,f);out.append((n[pairs[:,0]]-n[pairs[:,1]]).ravel());out.append(1.2*(n[seam]-bn[bt]).ravel())
 return np.r_[*out,.10*(x-x0)]
sp=lil_matrix((len(residual(x0)),len(x0)),dtype=np.int8);o=0
for v,f,pairs,seam,bt in info:
 for a,b in pairs:
  ids=[freeidx[i] for i in np.unique(np.r_[f[a],f[b]]) if i in freeidx];sp[o:o+3,ids]=1;o+=3
 for a in seam:
  ids=[freeidx[i] for i in f[a] if i in freeidx];sp[o:o+3,ids]=1;o+=3
for i in range(len(x0)):sp[o+i,i]=1
fit=least_squares(residual,x0,jac_sparsity=sp.tocsr(),bounds=(x0-2.4,x0+2.4),max_nfev=100,ftol=1e-6,gtol=1e-6);change=np.zeros(len(V));change[free]=(fit.x-x0)/1000;V[:,0]+=change;W[len(P):,0]+=change[N:]
for j,(t,w) in enumerate(iris_sources):IR[j,0]=w@W[t,0]+.000025
for i,(v0,f,pairs,seam,bt) in enumerate(info):
 v=v0/1000;v[:len(V),0]=V[:,0];new[i]=(v,f,new[i][2])
parts=[(body,bf,20)]+new
for sign in [-1,1]:
 w=W.copy();i=IR.copy();f=WF.copy();q=IRF.copy()
 if sign<0:w[:,1]*=-1;i[:,1]*=-1;f=f[:,[0,2,1]];q=q[:,[0,2,1]]
 parts.extend([(w,f,26 if sign<0 else 28),(i,q,30 if sign<0 else 33)])
scene=trimesh.Scene()
for k,(v,f,m) in enumerate(parts):scene.add_geometry(trimesh.Trimesh(vertices=v,faces=f,process=False),geom_name=f'p{k}_{m}',node_name=f'p{k}_{m}')
proto=scene.export(file_type='glb');print('retained geometry hash',sha(proto),flush=True);assert sha(proto)=='247fc10ffcf4660b59e5a47a730b07107d824bc0c07890589811bd6ba51b56b1'
# Existing atlas transfer: radial correspondence from visible lip (ring 2) to fixed seam.
# The inner wall is not reused as a UV source for the outward skin.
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
 # Interpolation within source projected skin, using outward rings and seam; nearest fallback only at boundary.
 points=oldv[320:,1:];values=olduv[320:];li=LinearNDInterpolator(points,values);uv=li(np.asarray(coords));bad=~np.isfinite(uv).all(1);uv[bad]=NearestNDInterpolator(points,values)(np.asarray(coords)[bad]);seamids=metas[j]['patch_boundary_vertex_indices'];uv[-len(seamids):]=olduv[seamids]
 # Smooth normals use area-weighted face normals; outer boundary shares the actual body normal.
 vn=vertex_normals(v,f);vn[-len(seamids):]=base[0][4][metas[j]['face_boundary_vertex_indices']]
 uvarea=np.cross(uv[f[:,1]]-uv[f[:,0]],uv[f[:,2]]-uv[f[:,0]]);sgn=np.sign(np.median(uvarea));old_uv=uv.copy();old_flip=int((uvarea*sgn< -1e-10).sum())
 # Constrain signed triangle area on affected vertices, including all adjacent faces.
 from scipy.optimize import minimize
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
print('UV',uvstats,flush=True)
# Diagnostic static GLB: original embedded images, materials, UVs plus the transferred UVs.
# Use the original binary buffer unchanged as a prefix, append diagnostic accessors.
import copy
h={k:copy.deepcopy(g[k]) for k in ['asset','accessors','bufferViews','buffers','images','textures','samplers','materials'] if k in g};bb=bytearray(binbuf);h['meshes']=[];h['nodes']=[];h['scenes']=[{'nodes':[]}];h['scene']=0
# Old buffer views/accessors are retained for exact texture bytes; no original rig is asserted on diagnostic.
def add(a,typ,target):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=target));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(d);return ai
for k,(v,f,m,uv,no) in enumerate(textured):
 pr=dict(attributes=dict(POSITION=add(v,'VEC3',34962),NORMAL=add(no,'VEC3',34962),TEXCOORD_0=add(uv,'VEC2',34962)),indices=add(f.ravel(),'SCALAR',34963),material=m);h['meshes'].append(dict(primitives=[pr]));h['nodes'].append(dict(mesh=k));h['scenes'][0]['nodes'].append(k)
h['buffers'][0]['byteLength']=len(bb);jj=json.dumps(h,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);bb.extend(b'\0'*((-len(bb))%4));glb=struct.pack('<4sII I4s',b'glTF',2,12+8+len(jj)+8+len(bb),len(jj),b'JSON')+jj+struct.pack('<I4s',len(bb),b'BIN\0')+bb
# Re-read binary and reconstruct from serialized accessors for rendering.
with tempfile.TemporaryDirectory() as td:
 fp=Path(td)/'diagnostic.glb';fp.write_bytes(glb);rr=fp.read_bytes();assert sha(rr)==sha(glb);nn=struct.unpack_from('<I',rr,12)[0];gg=json.loads(rr[20:20+nn]);bbb=rr[28+nn:];assert bbb[:len(binbuf)]==binbuf
 def aa(i):
  x=gg['accessors'][i];b=gg['bufferViews'][x['bufferView']];return np.frombuffer(bbb,dtype='<u4' if x['componentType']==5125 else '<f4',offset=b['byteOffset'],count=x['count']*{'SCALAR':1,'VEC2':2,'VEC3':3}[x['type']]).reshape(x['count'],-1).astype(float if x['componentType']==5126 else int)
 reloaded=[]
 for me,orig in zip(gg['meshes'],textured):
  p=me['primitives'][0];a=p['attributes'];v,f,m,uv,no=aa(a['POSITION']),aa(p['indices']).reshape(-1,3),p['material'],aa(a['TEXCOORD_0']),aa(a['NORMAL']);assert np.array_equal(f,orig[1]) and np.max(abs(v-orig[0]))<4e-8;reloaded.append((v,f,m,uv,no))
for j,(v,f,m,uv,no) in enumerate(reloaded[1:3]):
 a=uv[f[:,1]]-uv[f[:,0]];b=uv[f[:,2]]-uv[f[:,0]];area=a[:,0]*b[:,1]-a[:,1]*b[:,0];sgn=np.sign(np.median(area));uvstats[j]['reloaded_uv_opposite']=int((area*sgn< -1e-10).sum());uvstats[j]['reloaded_uv_degenerate']=int((abs(area)<1e-10).sum());uvstats[j]['reloaded_min_signed_double_area']=float(np.min(area*sgn));assert uvstats[j]['reloaded_uv_opposite']==0 and uvstats[j]['reloaded_uv_degenerate']==0
# Real texture sampling, interpolate vertex normals.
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
 t=np.deg2rad(ang);c,s=np.cos(t),np.sin(t);dep=np.full((size,size),-1e9);rgb=np.full((size,size,3),245,np.uint8);ids=np.full((size,size),-1,np.int16);sc=6000*size/960;light=unit(np.array([c*.9,-s*.9,.43]));
 for v,f,m,uv,no in parts:
  q=np.c_[(v[:,1]*c-v[:,0]*s)*sc+size/2,(.425-v[:,2])*sc+size/2,v[:,0]*c+v[:,1]*s];raster(q,f,uv,no,textures[m],g['materials'][m].get('doubleSided',False),dep,rgb,ids,m,shade,light)
 return rgb,ids
# Same-scale views: full textures, smooth normal interpolation. Keep old and new geometry separate.
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';canvas=Image.new('RGB',(1440,1430),(241,244,246));draw=ImageDraw.Draw(canvas);title=ImageFont.truetype(bold,30);head=ImageFont.truetype(bold,20);small=ImageFont.truetype(font,17)
draw.text((25,18),'STAGE 01 | Existing texture transfer to reconstructed eye mesh',font=title,fill='#14283b');draw.text((25,59),'Unapproved static diagnostic. Original textures unchanged; UV transfer and smooth normals evaluated.',font=small,fill='#34485a')
for j,t in enumerate(['Original reference','Current rigged GLB','New core + existing textures']):draw.text((24+j*470,100),t,font=head,fill='#14283b')
raws=[Image.open(p).convert('RGB').resize((1520,round(3360*1520/2496)),Image.Resampling.LANCZOS) for p in refs];z=1600/960
rows=[(0,(185,495,775,675),'FRONT'),(-90,(500,490,710,675),'SIDE | -90 deg'),(90,(250,490,460,675),'SIDE | +90 deg'),(-45,(190,495,790,675),'OBLIQUE | -45 deg'),(45,(170,495,770,675),'OBLIQUE | +45 deg')];views=[]
for k,(ang,crop,label) in enumerate(rows):
 y=135+k*245;draw.text((24,y),label,font=head,fill='#34485a');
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
