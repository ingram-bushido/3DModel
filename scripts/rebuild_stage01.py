#!/usr/bin/env python3
"""Regenerate the unapproved stage-01 working candidate from the exact input GLB.
Usage: python rebuild_stage01.py INPUT.glb OUTPUT.glb
Dependencies: numpy, scipy. Does not establish stage acceptance or render/UE5 validity.
"""
import hashlib, json, struct, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator, LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import gaussian_filter

src, dst = map(Path, sys.argv[1:3])
raw = src.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'bea2c6fb3245c0b577b9f01f2c20ac69bbeff0e74c684dd6fdaa269d8601675c'
size = struct.unpack_from('<I', raw, 12)[0]
g = json.loads(raw[20:20+size]); b = bytearray(raw[28+size:])
def acc(i):
    x=g['accessors'][i]; v=g['bufferViews'][x['bufferView']]
    dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]); nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']]
    return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
def write(i,A):
    A=np.ascontiguousarray(A,dtype=np.float32); x=g['accessors'][i]; v=g['bufferViews'][x['bufferView']]; assert x['componentType']==5126 and v.get('byteStride',12)==12 and A.shape==(x['count'],3) and np.isfinite(A).all()
    o=v.get('byteOffset',0)+x.get('byteOffset',0); b[o:o+A.nbytes]=A.tobytes()
    if 'min'in x:x['min']=A.min(0).tolist()
    if 'max'in x:x['max']=A.max(0).tolist()
def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
def normals(v,f):
    N=np.zeros_like(v); C=cross(v,f)
    for i in range(3):np.add.at(N,f[:,i],C)
    N/=np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-20);return N
def perm(n,k):return np.r_[0,1+np.concatenate([r*k+(k//2-np.arange(k))%k for r in range((n-1)//k)])]
def sym(pi):
    v=[acc(g['meshes'][i]['primitives'][pi]['attributes']['POSITION']) for i in [1,2]];p=perm(len(v[0]),96 if pi==0 else 128);v[0][:,1]*=-1;return ((v[0][p]+v[1])/2).astype(np.float32),p
def interp(v):
    yz,inv=np.unique(v[:,1:],axis=0,return_inverse=True);x=np.full(len(yz),-np.inf);np.maximum.at(x,inv,v[:,0]);a=LinearNDInterpolator(yz,x);n=NearestNDInterpolator(yz,x)
    def ev(q):
        r=a(q);bad=~np.isfinite(r);r[bad]=n(q[bad]);return r,bad
    return ev
patches=g['meshes'][0]['extras']['workingQuadTopology']['patches'];pids=[p['position_accessor'] for p in patches]
prims={}
for mi in range(3):
    for pr in g['meshes'][mi]['primitives']:
        pa=pr['attributes']['POSITION']; item=prims.setdefault(pa,{'mesh':mi,'pr':pr,'f':[]});item['f'].append(acc(pr['indices']).reshape(-1,3).astype(np.int32))
for pa,item in prims.items():item['f']=np.concatenate(item['f'])
u=PchipInterpolator([0,.146,.35,.55,.75,.90,1],[0,.035,.055,.015,-.075,-.15,-.20]);l=PchipInterpolator([0,.12,.30,.50,.70,.87,1],[0,-.22,-.38,-.42,-.40,-.31,-.20]);theta=np.arange(160)*2*np.pi/160;t=(1-np.cos(theta))/2
pv=[]
for side,pa in enumerate(pids):
    v=acc(pa).reshape(32,160,3);d=v.copy();width=abs(v[0,0,1]-v[0,80,1]);z=v[0,0,2]+width*np.where(theta<=np.pi,u(t),l(t));fade=np.cos(np.minimum(np.arange(32)/18,1)*np.pi/2)**2;d[:,:,2]+=.3*fade[:,None]*(z-v[0,:,2])[None,:];pv.append(d)
pv[0][:,:,1]*=-1;mean=(pv[0]+pv[1])/2;fade=np.cos(np.maximum(np.arange(32)-6,0)/25*np.pi/2)**2;mean[:,:,0]-=.18*(mean[:,:,1]-.0258)*fade[:,None]
dstpatch=[]
for side in range(2):
    new=pv[side]+fade[:,None,None]*(mean-pv[side]);new=new.copy()
    if side==0:new[:,:,1]*=-1
    dstpatch.append(new.reshape(-1,3))
vs=[acc(pa) for pa in pids];fs=[prims[pa]['f'] for pa in pids];ns=[cross(v,f) for v,f in zip(vs,fs)];w=np.ones((32,160))
for it in range(60):
    invalid=[];new=[]
    for v,d,f,n in zip(vs,dstpatch,fs,ns):
        z=v+(d-v)*w.ravel()[:,None];nn=cross(z,f);bad=((n*nn).sum(1)<=0)|(np.linalg.norm(nn,axis=1)<1e-12);invalid.extend(f[bad].ravel());new.append(z)
    if not len(invalid):break
    w.ravel()[np.unique(invalid)]=0;w=np.minimum(w,gaussian_filter(w,.85,mode=('nearest','wrap')))
else:raise RuntimeError('Patch damping failed')
updates={pa:v.astype(np.float32) for pa,v in zip(pids,new)}
sc,sp=sym(0);sc[:,0]-=.18*(sc[:,1]-.0258);surface=interp(sc);ir,ip=sym(1);ir[:,1:]+=np.array([.03845-.59*.02530,.4106094])-ir[0,1:];ir[:,0],bad=surface(ir[:,1:]);ir[:,0]+=.00020;assert not bad.any()
for mi in [1,2]:
    for pi,(v,p) in enumerate([(sc,sp),(ir,ip)]):
        a=v.copy() if mi==2 else v[p].copy()
        if mi==1:a[:,1]*=-1
        updates[g['meshes'][mi]['primitives'][pi]['attributes']['POSITION']]=a
for pa in sorted(updates):
    V=updates[pa];old=acc(pa);item=prims[pa];mi=item['mesh'];pr=item['pr'];F=item['f'];na=pr['attributes']['NORMAL'];N=acc(na)+normals(V,F)-normals(old,F);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12);n=cross(old,F);nn=cross(V,F);assert not np.any((n*nn).sum(1)<=0) and not np.any(np.linalg.norm(nn,axis=1)<1e-12)
    if mi in [1,2] and pr['material']==30:
        scl=updates[g['meshes'][mi]['primitives'][0]['attributes']['POSITION']];surf=interp(scl);basegeo=normals(V,F)
        for t in pr['targets']:
            oldd=acc(t['POSITION']);T=V.copy();T[:,1:]+=oldd[:,1:];T[:,0],bad=surf(T[:,1:]);T[:,0]+=.0002;assert not bad.any();d=T-V;tn=normals(T,F);nt=N+tn-basegeo;nt/=np.maximum(np.linalg.norm(nt,axis=1,keepdims=True),1e-12);write(t['POSITION'],d);write(t['NORMAL'],nt-N)
    write(pa,V);write(na,N)
g['asset']['extras']={**g['asset'].get('extras',{}),'stage01Working':'Bilateral common non-spherical sclera and iris; static reference-relative opening; not approved; existing blink mesh inactive; target-specific iris position and normal deltas remapped, combined animation not verified.'}
js=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4)
dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bb))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb)
print(hashlib.sha256(dst.read_bytes()).hexdigest())

# Deterministic continuation of stage01 static reconstruction; accepts previous working GLB.
# The body index deletion is restricted to two detached eyebrow overlays, not the main head.
import hashlib, json, struct, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve

def refine_stage01(src,dst):
 raw=Path(src).read_bytes();assert hashlib.sha256(raw).hexdigest()=='8c1b381fc121d3b48ff76802d3754cd7b73ba6932be85c118ab9bd9cad62ddff'
 n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);
 def acc(i):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']];return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*nc),dt.itemsize)).copy()
 def write(i,A):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];A=np.ascontiguousarray(A,dtype='<f4');assert x['componentType']==5126 and A.shape==(x['count'],3);o=v.get('byteOffset',0)+x.get('byteOffset',0);b[o:o+A.nbytes]=A.tobytes()
  if 'min'in x:x['min']=A.min(0).tolist()
  if 'max'in x:x['max']=A.max(0).tolist()
 def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 def normals(v,f):
  N=np.zeros_like(v);C=cross(v,f)
  for i in range(3):np.add.at(N,f[:,i],C)
  return N/np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-20)
 def test(v,d,f):
  n=cross(v,f);nn=cross(d,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>=1e-12)
 body=g['meshes'][0]['primitives'][0];V=acc(body['attributes']['POSITION'])
 for t in body['targets'][:2]:V+=acc(t['POSITION'])
 F=acc(body['indices']).reshape(-1,3);P,iv=np.unique(np.round(V,7),axis=0,return_inverse=True);f=iv[F];E=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);_,lab=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(len(P),len(P))),directed=False);rm=np.zeros(len(F),bool)
 for k in np.unique(lab[f[:,0]]):
  m=lab[f[:,0]]==k;vs=V[F[m]]
  if len(vs)<100 and vs[:,:,2].min()>.424 and vs[:,:,2].max()<.433:rm|=m
 assert rm.sum()==115 and not np.intersect1d(F[rm],F[~rm]).size
 main=np.ascontiguousarray(F[~rm].ravel(),dtype='<u4');i=body['indices'];x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];o=v.get('byteOffset',0)+x.get('byteOffset',0);b[o:o+main.nbytes]=main.tobytes();x['count']=len(main);x['min']=[int(main.min())];x['max']=[int(main.max())]
 # Skin depth obstacle solve, fixed wall ring 2 and outer ring 31; preserve y,z and edit quads.
 patches=g['meshes'][0]['extras']['workingQuadTopology']['patches'];ids=[p['position_accessor'] for p in patches];R,N=32,160;updates={};center=acc(g['meshes'][2]['primitives'][1]['attributes']['POSITION'])[0];h=np.ptp(acc(g['meshes'][2]['primitives'][1]['attributes']['POSITION'])[:,2]);prof=PchipInterpolator([-1,-.5,0,.5,1],[.65,.65,.9,.9,.9])
 def scale(v):return prof(np.clip((v[...,2]-center[2])/(h/2),-1,1))
 def transform(v):
  d=v.copy();d[:,0]=center[0]+scale(v)*(v[:,0]-center[0]);return d
 for side,pa in enumerate(ids):
  v=acc(pa).reshape(R,N,3);d=v.copy();eye=g['meshes'][side+1]['primitives'];sc=acc(eye[0]['attributes']['POSITION']);ir=acc(eye[1]['attributes']['POSITION']);sx=np.fmax(LinearNDInterpolator(sc[:,1:],sc[:,0])(v[:,:,1:]),LinearNDInterpolator(ir[:,1:],ir[:,0])(v[:,:,1:]));lo=np.where(np.isfinite(sx),sx+.0004,-np.inf)[3:-1].ravel();rows=[];cols=[];vals=[];rhs=np.zeros((R-4)*N)
  for r in range(3,R-1):
   for j in range(N):
    k=(r-3)*N+j;tot=0
    for rr,jj in [(r-1,j),(r+1,j),(r,(j-1)%N),(r,(j+1)%N)]:
     dist=np.linalg.norm(v[r,j,1:]-v[rr,jj,1:]);w=1/max(dist,.00015)**2;tot+=w
     if rr in [2,R-1]:rhs[k]+=w*d[rr,jj,0]
     else:rows.append(k);cols.append((rr-3)*N+jj);vals.append(-w)
    rows.append(k);cols.append(k);vals.append(tot)
  M=coo_matrix((vals,(rows,cols)),shape=(len(rhs),len(rhs))).tocsr();X=spsolve(M,rhs);active=X<lo
  for k in range(35):
   X[active]=lo[active];free=~active;X[free]=spsolve(M[free][:,free],rhs[free]-M[free][:,active]@X[active]);grad=M@X-rhs;act=(active&(grad>=-1e-8))|((~active)&(X<lo-1e-9))
   if np.array_equal(act,active):break
   active=act
  d[3:-1,:,0]=.5*v[3:-1,:,0]+.5*X.reshape(R-4,N);d=d.reshape(-1,3);r=np.repeat(np.arange(R),N);fade=np.cos(np.minimum(np.maximum(r-3,0)/28,1)*np.pi/2)**2;d[:,0]+=fade*(scale(d)-1)*(d[:,0]-center[0]);d[-N:]=v[-1];updates[pa]=d
 for mi in [1,2]:
  for pr in g['meshes'][mi]['primitives']:
   pa=pr['attributes']['POSITION'];updates[pa]=transform(acc(pa))
 # Write changed geometry and recompute iris morph positions/normals on transformed actual surface.
 for mi in range(3):
  by={}
  for pr in g['meshes'][mi]['primitives']:
   pa=pr['attributes']['POSITION']
   if pa in updates:by.setdefault(pa,[]).append(pr)
  for pa,prlist in by.items():
   pr=prlist[0];F=np.concatenate([acc(p['indices']).reshape(-1,3).astype(np.int32) for p in prlist]);old=acc(pa);new=updates[pa];na=pr['attributes']['NORMAL'];oldN=acc(na);Nn=oldN+normals(new,F)-normals(old,F);Nn/=np.maximum(np.linalg.norm(Nn,axis=1,keepdims=True),1e-12);test(old,new,F)
   if mi in [1,2] and pr['material']==30:
    sc=updates[g['meshes'][mi]['primitives'][0]['attributes']['POSITION']];ip=LinearNDInterpolator(sc[:,1:],sc[:,0]);basegeo=normals(new,F)
    for t in pr['targets']:
     oldd=acc(t['POSITION']);T=transform(old+oldd);x=ip(T[:,1:]);assert np.isfinite(x).all();T[:,0]=x+.0002*scale(T);test(new,T,F);nt=Nn+normals(T,F)-basegeo;nt/=np.maximum(np.linalg.norm(nt,axis=1,keepdims=True),1e-12);write(t['POSITION'],T-new);write(t['NORMAL'],nt-Nn)
   write(pa,new);write(na,Nn)
 g['asset']['extras']={**g['asset'].get('extras',{}),'stage01Working':'Unapproved static candidate: detached redundant eyebrow overlay faces removed; fixed-boundary obstacle-constrained skin depth solve and bilateral tapered non-spherical eye; individual iris targets checked; reference/engine/composite motion incomplete.'}
 js=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4);out=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bb))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;Path(dst).write_bytes(out);return hashlib.sha256(out).hexdigest()
print(refine_stage01(dst,dst))

# Shared registered coordinate warp; exact input SHA required. Static stage only.
import hashlib,json,struct
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator,RBFInterpolator,LinearNDInterpolator

def register_stage01(src,dst):
 raw=Path(src).read_bytes();assert hashlib.sha256(raw).hexdigest()=='ec44d8af74b4fee597af1ab6b67cd6530045acd2ba4f473c816baef737b6a7d0'
 n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);
 def acc(i):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']];return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*nc),dt.itemsize)).copy()
 def write(i,A):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];A=np.ascontiguousarray(A,dtype='<f4');assert x['componentType']==5126 and A.shape==(x['count'],3) and np.isfinite(A).all();o=v.get('byteOffset',0)+x.get('byteOffset',0);b[o:o+A.nbytes]=A.tobytes()
  if 'min'in x:x['min']=A.min(0).tolist()
  if 'max'in x:x['max']=A.max(0).tolist()
 def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 def normals(v,f):
  N=np.zeros_like(v);C=cross(v,f)
  for i in range(3):np.add.at(N,f[:,i],C)
  return N/np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-20)
 def check(v,d,f):
  n=cross(v,f);nn=cross(d,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>=1e-12)
 ids=[p['position_accessor'] for p in g['meshes'][0]['extras']['workingQuadTopology']['patches']];V0=[acc(i).reshape(32,160,3) for i in ids]
 # Ref crop (570,65,950,430) doubled. Model full head orthographic at 6000 px/unit.
 # Independent crown/chin registration: reference y=57,610; model y=30,909; center x=380,480.
 scale=879/553;theta=np.arange(160)*2*np.pi/160;t=(1-np.cos(theta))/2;xx=233+89*t
 up=PchipInterpolator([233,250,270,285,302,315,322],[392,391,391,395,400,404,410]);lo=PchipInterpolator([233,243,255,270,285,302,315,322],[392,413,425,433,434,431,423,410]);yy=np.where(theta<=np.pi,up(xx),lo(xx));ty=-scale*(xx-380)/6000;tz=.425-(30+scale*(yy-57)-480)/6000
 base=(V0[0]+V0[1])/2;base[:,:,1]=(abs(V0[0][:,:,1])+V0[1][:,:,1])/2;q=base[0,::5,1:];p=base[-1,::5,1:];C=np.array([.025,.410]);ctrl=np.vstack([q,p]);vals=np.vstack([np.c_[ty[::5],tz[::5]]-q,np.zeros_like(p)]);rb=RBFInterpolator((ctrl-C)/.025,vals,smoothing=.001,kernel='thin_plate_spline')
 upd={};prims={}
 for mi in range(3):
  for pr in g['meshes'][mi]['primitives']:
   pa=pr['attributes']['POSITION']
   if pa not in ids and mi not in [1,2]:continue
   prims.setdefault(pa,[]).append((mi,pr));v=acc(pa);sg=-1 if (pa==ids[0] or mi==1) else 1;pts=v[:,1:].copy();pts[:,0]*=sg;dv=rb((pts-C)/.025);dv[:,0]*=sg;d=v.copy();d[:,1:]+=dv
   if pa in ids:d[-160:]=v[-160:]
   upd[pa]=d
 # Central pupil and elliptical planar iris, shared dimensions. Reproject depth to sclera.
 irp=g['meshes'][2]['primitives'][1]['attributes']['POSITION'];old=acc(irp);new=upd[irp];center=(new[:,1:].min(0)+new[:,1:].max(0))/2;ratio=np.ptp(new[:,1:],axis=0)/np.ptp(old[:,1:],axis=0)
 for mi in [1,2]:
  sc,ir=g['meshes'][mi]['primitives'];pa=ir['attributes']['POSITION'];old=acc(pa);s=upd[sc['attributes']['POSITION']];sg=-1 if mi==1 else 1;v=old.copy();v[:,1:]=center*np.array([sg,1])+(old[:,1:]-old[0,1:])*ratio;ip=LinearNDInterpolator(s[:,1:],s[:,0]);v[:,0]=ip(v[:,1:])+.00016;assert np.isfinite(v).all();upd[pa]=v
 for pa in sorted(upd):
  mi,pr=prims[pa][0];f=np.concatenate([acc(x['indices']).reshape(-1,3).astype(np.int32) for _,x in prims[pa]]);v=acc(pa);d=upd[pa];check(v,d,f);na=pr['attributes']['NORMAL'];N=acc(na)+normals(d,f)-normals(v,f);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
  if mi in [1,2] and pr['material']==30:
   sc=upd[g['meshes'][mi]['primitives'][0]['attributes']['POSITION']];ip=LinearNDInterpolator(sc[:,1:],sc[:,0]);geo=normals(d,f)
   for t in pr['targets']:
    oldd=acc(t['POSITION']);T=d.copy();T[:,1:]+=oldd[:,1:]*ratio;T[:,0]=ip(T[:,1:])+.00016;assert np.isfinite(T).all();check(d,T,f);nt=N+normals(T,f)-geo;nt/=np.maximum(np.linalg.norm(nt,axis=1,keepdims=True),1e-12);write(t['POSITION'],T-d);write(t['NORMAL'],nt-N)
  write(pa,d);write(na,N)
 g['asset']['extras']={**g['asset'].get('extras',{}),'stage01Working':'Unapproved: common registered planar warp from crown/chin and manual opening trace; fixed exterior; centered elliptical shared iris reprojected; side profile and animation incomplete.'}
 js=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4);out=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bb))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;Path(dst).write_bytes(out);return hashlib.sha256(out).hexdigest()
print(register_stage01(dst,dst))

# Stage 01 continuation: rim contact, paired lower outer sections, provisional surface line.
# Input SHA-256 checked. Dependencies: numpy, scipy, Pillow, numba.
import numpy as np, json, struct, hashlib, io
from pathlib import Path
from PIL import Image
from numba import njit
from scipy.interpolate import PchipInterpolator, LinearNDInterpolator
from scipy.ndimage import binary_fill_holes, gaussian_filter, distance_transform_edt, map_coordinates, binary_closing
S=879/553

class GLB:
 def __init__(self,path):
  raw=Path(path).read_bytes(); n=struct.unpack_from('<I',raw,12)[0];self.g=json.loads(raw[20:20+n]);self.b=bytearray(raw[28+n:]);self.sha=hashlib.sha256(raw).hexdigest()
 def acc(self,i):
  x=self.g['accessors'][i];v=self.g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']];return np.ndarray((x['count'],nc),dtype=dt,buffer=self.b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*nc),dt.itemsize)).copy()
 def write(self,i,a):
  x=self.g['accessors'][i];v=self.g['bufferViews'][x['bufferView']];d=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);a=np.ascontiguousarray(a,dtype=d);assert len(a)==x['count'] and np.isfinite(a).all();o=v.get('byteOffset',0)+x.get('byteOffset',0);self.b[o:o+a.nbytes]=a.tobytes()
  if 'min' in x:x['min']=a.reshape(x['count'],-1).min(0).tolist()
  if 'max' in x:x['max']=a.reshape(x['count'],-1).max(0).tolist()
 def save(self,path):
  j=json.dumps(self.g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);bb=bytes(self.b);bb+=b'\0'*((-len(bb))%4);out=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(bb))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(bb),0x004e4942)+bb;Path(path).write_bytes(out);return hashlib.sha256(out).hexdigest()
 def image(self,i):
  v=self.g['bufferViews'][self.g['images'][i]['bufferView']];o=v.get('byteOffset',0);return bytes(self.b[o:o+v['byteLength']])
 def prims(self):
  for mi in range(3):
   for pr in self.g['meshes'][mi]['primitives']:
    a=pr['attributes'];v=self.acc(a['POSITION']);uv=self.acc(a['TEXCOORD_0']);f=self.acc(pr['indices']).reshape(-1,3).astype(np.int32)
    if mi==0:
     for t in pr.get('targets',[])[:2]:v+=self.acc(t['POSITION'])
    yield mi,pr,v,uv,f

@njit
def raster(v,uv,f,tex,mat,depth,im,ids,faceids,base):
 H,W=depth.shape;th,tw=tex.shape[:2]
 for i in range(len(f)):
  a,b,c=f[i];x0,y0,z0=v[a];x1,y1,z1=v[b];x2,y2,z2=v[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(d)<1e-10:continue
  lx=max(0,int(np.floor(min(x0,x1,x2))));rx=min(W-1,int(np.ceil(max(x0,x1,x2))));ly=max(0,int(np.floor(min(y0,y1,y2))));ry=min(H-1,int(np.ceil(max(y0,y1,y2))))
  for y in range(ly,ry+1):
   for x in range(lx,rx+1):
    u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
    if min(u,w,t)<-1e-6:continue
    z=u*z0+w*z1+t*z2
    if z<=depth[y,x]:continue
    depth[y,x]=z;ids[y,x]=mat;faceids[y,x]=i+base
    tx=int((u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw)%tw;ty=int((u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th)%th
    im[y,x]=tex[ty,tx]

class Renderer:
 def __init__(self,gl):
  self.gl=gl;self.pr=list(gl.prims());self.tex={}
  for _,p,*_ in self.pr:
   m=p['material'];pbr=gl.g['materials'][m]['pbrMetallicRoughness'];t=pbr.get('baseColorTexture');factor=np.array(pbr.get('baseColorFactor',[1,1,1,1])[:3])
   if t is not None:
    i=gl.g['textures'][t['index']]['source'];self.tex[m]=np.ascontiguousarray(np.asarray(Image.open(io.BytesIO(gl.image(i))).convert('RGB')))
   else:self.tex[m]=np.uint8((factor*255).reshape(1,1,3))
 def render(self,angle,w=960,h=960,scale=6000,zc=.425,override=None,skip=()):
  t=np.deg2rad(angle);c,s=np.cos(t),np.sin(t);dep=np.full((h,w),-1e9,np.float32);im=np.full((h,w,3),240,np.uint8);ids=np.full((h,w),-1,np.int16);fi=np.full((h,w),-1,np.int32);base=0
  for mi,p,v,uv,f in self.pr:
   pa=p['attributes']['POSITION'];m=p['material']
   if override and pa in override:v=override[pa]
   if m in skip:base+=len(f);continue
   a=np.empty_like(v);a[:,0]=(v[:,1]*c-v[:,0]*s)*scale+w/2;a[:,1]=(zc-v[:,2])*scale+h/2;a[:,2]=v[:,0]*c+v[:,1]*s
   raster(a,uv,f,self.tex[m],m,dep,im,ids,fi,base);base+=len(f)
  return im,ids,dep,fi

def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
def getf(g,pa):return np.concatenate([f for _,p,v,uv,f in g.prims() if p['attributes']['POSITION']==pa])

def rim(g,side):
 p=g.g['meshes'][0]['extras']['workingQuadTopology']['patches'][side];pa=p['position_accessor'];v=g.acc(pa).reshape(32,160,3);d=v.copy();j=np.arange(160);w=np.exp(-.5*((j-43)/6)**4);eye=g.g['meshes'][side+1]['primitives'];sc=g.acc(eye[0]['attributes']['POSITION']);ir=g.acc(eye[1]['attributes']['POSITION']);f=LinearNDInterpolator(sc[:,1:],sc[:,0]);q=LinearNDInterpolator(ir[:,1:],ir[:,0])
 for k in [1,2]:
  d[k,:,1:]=v[k,:,1:]+w[:,None]*(v[0,:,1:]-v[k,:,1:]);s=np.fmax(f(d[k,:,1:]),q(d[k,:,1:]));goal=np.where(np.isfinite(s),np.maximum(v[k,:,0],s+(.00015 if k==1 else .00025)),v[k,:,0]);d[k,:,0]=v[k,:,0]+w*(goal-v[k,:,0])
 d[2,:,0]+=w*np.maximum(d[1,:,0]+.00018-d[2,:,0],0)
 req=w*np.maximum(d[2,:,0]+.00012-v[3,:,0],0);d[3,:,0]+=req;d[4,:,0]+=req*.3
 return pa,d.reshape(-1,3)

def symmetric(g,blend):
 ov=dict(rim(g,s) for s in [0,1]);pids=list(ov);v=np.stack([ov[pa].reshape(32,160,3) for pa in pids]);r=np.arange(32);j=np.arange(160)
 rw=np.exp(-.5*((r-5)/4.5)**4);rw[0]=0;rw[-1]=0;aw=np.exp(-.5*((j-142)/13)**4);w=rw[:,None]*aw[None,:];mean=v[:,:,:,0].max(0)
 for s,pa in enumerate(pids):
  old=g.acc(pa);base=v[s].copy();target=base.copy();target[:,:,0]+=blend*w*(mean-base[:,:,0]);f=getf(g,pa);n=cross(old,f);damp=np.ones((32,160))
  for _ in range(30):
   d=base+(target-base)*damp[:,:,None];nn=cross(d.reshape(-1,3),f);bad=((n*nn).sum(1)<=0)|(np.linalg.norm(nn,axis=1)<1e-12)
   if not bad.any():break
   damp.ravel()[np.unique(f[bad])]=0;damp=np.minimum(damp,gaussian_filter(damp,.85,mode=('nearest','wrap')))
  else:raise RuntimeError('symmetry damping failed')
  ov[pa]=d.reshape(-1,3).astype(np.float32)
 return ov

def base_render(r,angle,ov=None):
 t=np.deg2rad(angle);c,s=np.cos(t),np.sin(t);w=h=960;scale=6000;zc=.425;dep=np.full((h,w),-1e9,np.float32);im=np.full((h,w,3),240,np.uint8);ids=np.full((h,w),-1,np.int16);fi=np.full((h,w),-1,np.int32);base=0
 for mi,p,v,uv,f in r.pr:
  pa=p['attributes']['POSITION'];m=p['material'];m=31 if m==2 and pa==1121 else 32 if m==2 else m
  if ov and pa in ov:v=ov[pa]
  a=np.empty_like(v);a[:,0]=(v[:,1]*c-v[:,0]*s)*scale+w/2;a[:,1]=(zc-v[:,2])*scale+h/2;a[:,2]=v[:,0]*c+v[:,1]*s
  raster(a,uv,f,r.tex[m],m,dep,im,ids,fi,base);base+=len(f)
 return im,ids,dep,fi

def poly_sdf(x,upper,lower):
 yy,xx=np.indices((960,960));a=PchipInterpolator(x,upper,extrapolate=False)(xx);b=PchipInterpolator(x,lower,extrapolate=False)(xx);return np.minimum.reduce([yy-a,b-yy,xx-x[0],x[-1]-xx])
def signed(b):return gaussian_filter(distance_transform_edt(b)-distance_transform_edt(~b),1.1)

class AnalyticField:
 def __init__(self,r,over):
  self.depth={a:base_render(r,a,over)[2] for a in [0,-90,90]};self.id={a:base_render(r,a,over)[1] for a in [0,-90,90]}
  frontx=np.array([209,222,235,245,260,275,290,305,320,334]);ft=np.array([385,382,380,378,378,380,384,391,400,413]);fb=np.array([385,389,398,392,391,392,395,401,409,413])
  xx=480+(frontx-380)*S;up=30+(ft-57)*S;lo=30+(fb-57)*S
  fr=poly_sdf(xx,up,lo);fr=np.maximum(np.nan_to_num(fr,nan=-100),np.nan_to_num(fr[:,::-1],nan=-100))
  sidex=np.array([171,178,185,195,205,212,218,222,226,232,245]);st=np.array([384,379,375,373,374,376,377,378,379,379,379]);sb=np.array([384,387,395,388,388,391,400,416,395,385,379]);sx=200+(sidex-116)*S;su=30+(st-57)*S;sl=30+(sb-57)*S;si=np.nan_to_num(poly_sdf(sx,su,sl),nan=-100)
  self.mask={0:fr>0,90:si>0,-90:si[:,::-1]>0}
  for angle,m in self.mask.items():
   eye=np.isin(self.id[angle],[26,28,30])
   for col in np.where(eye.any(0))[0]:
    ys=np.where(eye[:,col])[0]; y=ys.min()
    yy=np.where(m[:y+1,col])[0];top=max(0,y-4)
    if len(yy) and y-yy[-1]<18:top=min(top,yy[-1])
    if abs(angle)==90 and y>590 and (not len(yy) or y-yy[-1]>8):continue
    m[top:y+1,col]=1
   self.mask[angle]=binary_closing(m,iterations=2)
  self.mask[0]=self.mask[0]|self.mask[0][:,::-1]
  self.sdf={a:signed(b) for a,b in self.mask.items()}
 def evaluate(self,x,y,z,blend=.6):
  a=np.abs(y);px=480+y*6000;py=480+(.425-z)*6000;sx=480-x*6000
  fx=map_coordinates(self.sdf[0],[py,px],order=1,mode='constant',cval=-100);s1=map_coordinates(self.sdf[90],[py,sx],order=1,mode='constant',cval=-100);s0=map_coordinates(self.sdf[-90],[py,960-sx],order=1,mode='constant',cval=-100);sv=np.where(y>0,s1,s0)
  w0=np.clip((a-.027)/.018,0,1);w0=w0*w0*(3-2*w0);mix=.35+.65*w0;v=(1-mix)*fx+mix*sv
  return np.clip(v+.5,0,1)

@njit
def uv_raster(v,uv,f,h,w,local):
 pos=np.zeros((h,w,3),np.float32);ids=np.full((h,w),-1,np.int32);other=np.zeros((h,w),np.uint8)
 for i in range(len(f)):
  a,b,c=f[i];x0,y0=uv[a,0]*w,uv[a,1]*h;x1,y1=uv[b,0]*w,uv[b,1]*h;x2,y2=uv[c,0]*w,uv[c,1]*h;d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(d)<1e-10:continue
  lx=max(0,int(np.floor(min(x0,x1,x2))));rx=min(w-1,int(np.ceil(max(x0,x1,x2))));ly=max(0,int(np.floor(min(y0,y1,y2))));ry=min(h-1,int(np.ceil(max(y0,y1,y2))))
  for y in range(ly,ry+1):
   for x in range(lx,rx+1):
    u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;q=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-q
    if min(u,q,t)<-1e-6:continue
    if not local[i]:other[y,x]=1;continue
    pos[y,x]=u*v[a]+q*v[b]+t*v[c];ids[y,x]=i
 return pos,ids,other

def normals(v,f):
 n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for i in range(3):np.add.at(n,f[:,i],c)
 return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20)

def replace_images(gl,repl):
 old=gl.b;new=bytearray();views=gl.g['bufferViews'];img_by_view={im['bufferView']:i for i,im in enumerate(gl.g['images'])}
 for i,v in enumerate(views):
  o=v.get('byteOffset',0);n=v['byteLength'];data=repl.get(img_by_view.get(i,-1),None)
  if data is None:data=bytes(old[o:o+n])
  v['byteOffset']=len(new);v['byteLength']=len(data);new.extend(data);new.extend(b'\0'*((-len(new))%4))
 gl.b=new;gl.g['buffers'][0]['byteLength']=len(new)

def update(src,dst):
 gl=GLB(src);assert gl.sha=='dbf6867cfb50657b66d839385341d4b28a0f9f912bc951f83c8d4420981ed6b7';r=Renderer(gl);ov=symmetric(gl,.95);field=AnalyticField(r,ov);repl={};stats=[]
 for pa,d in ov.items():
  p=[p for _,p,*_ in r.pr if p['attributes']['POSITION']==pa][0];f=np.concatenate([f for _,p,v,uv,f in r.pr if p['attributes']['POSITION']==pa]);v=gl.acc(pa);n=gl.acc(p['attributes']['NORMAL']);a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);b=np.cross(d[f[:,1]]-d[f[:,0]],d[f[:,2]]-d[f[:,0]]);assert np.all((a*b).sum(1)>0) and np.all(np.linalg.norm(b,axis=1)>1e-12);n=n+normals(d,f)-normals(v,f);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20);gl.write(pa,d);gl.write(p['attributes']['NORMAL'],n)
 for mat in [20,31,32]:
  prs=[(p,v,uv,f) for _,p,v,uv,f in r.pr if p['material']==mat or (p['material']==2 and p['attributes']['POSITION']==(1121 if mat==31 else 1131 if mat==32 else -1))];p,v,uv,_=prs[0];pa=p['attributes']['POSITION'];v=ov.get(pa,v);f=np.concatenate([q[3] for q in prs]);tex=r.tex[mat];h,w=tex.shape[:2]
  V=v[f];local=((np.abs(V[:,:,1]).max(1)>.010)&(np.abs(V[:,:,1]).min(1)<.054)&(V[:,:,2].max(1)>.388)&(V[:,:,2].min(1)<.427)&(V[:,:,0].max(1)>.000)&(V[:,:,0].min(1)<.042));pos,ids,other=uv_raster(v,uv,f,h,w,local)
  y,x=np.where(ids>=0);xyz=pos[y,x];alpha=field.evaluate(xyz[:,0],xyz[:,1],xyz[:,2],.68);mask=np.zeros((h,w),np.float32);mask[y,x]=alpha;collision=int(((mask>0)&(other>0)).sum());mask[other>0]=0
  hits=mask>0;dist,nn=distance_transform_edt(~(ids>=0),return_indices=True);pad=(ids<0)&(other==0)&(dist<=2);mask[pad]=mask[nn[0][pad],nn[1][pad]]
  col=np.array([55,15,10],float);out=np.rint(tex*(1-mask[:,:,None])+col*mask[:,:,None]).clip(0,255).astype(np.uint8);changed=np.any(out!=tex,axis=2);assert not np.any(changed&(other>0));buf=io.BytesIO();Image.fromarray(out).save(buf,format='PNG',compress_level=6);image=gl.g['textures'][gl.g['materials'][mat]['pbrMetallicRoughness']['baseColorTexture']['index']]['source'];repl[image]=buf.getvalue();stats.append(dict(material=mat,image=image,changed_pixels=int(changed.sum()),excluded_overlap_pixels=collision,original_bytes=len(gl.image(image)),new_bytes=len(repl[image])));print(stats[-1],flush=True)
  del pos,ids,other,mask,dist,nn
 for p in gl.g['meshes'][0]['primitives']:
  if p['material']==2:p['material']=31 if p['attributes']['POSITION']==1121 else 32
 for p in gl.g['meshes'][0]['extras']['workingQuadTopology']['patches']:
  i=p['quad_material_accessor'];a=gl.acc(i);a[:]=31+p['side'];gl.write(i,a)
 replace_images(gl,repl);gl.g['asset']['extras']={**gl.g['asset'].get('extras',{}),'stage01Working':'Unapproved: visible opening rim correction; temporary smooth registered front/side eyeliner design projected onto existing skin atlas; final texture and geometry/animation validation incomplete.'};sha=gl.save(dst);print('saved',sha,flush=True);return stats,sha
update(dst,dst)

# Run independently from the immediately preceding working model, or append after the old pipeline.
from scipy import sparse as sp
from scipy.sparse.linalg import factorized
from matplotlib.tri import Triangulation, LinearTriInterpolator
from scipy.ndimage import gaussian_filter
from numba import njit
import numpy as np

def coupled_stage01(g,weight=1.,margin=.25):
 ids=[1121,1131];v=np.array([g.acc(i).reshape(32,160,3) for i in ids]);fs=[getf(g,i) for i in ids];N=5120;nv=2*N;old=v.reshape(nv,3).astype(float);R=np.arange(32)[:,None];fade=np.cos(np.minimum(R/30,1)*np.pi/2)**2;target=weight*v[:,:,:,0].max(0)+(1-weight)*v[:,:,:,0].min(0);goal=(fade*(target-v[:,:,:,0])*1000).ravel()
 free=np.where(np.tile(np.repeat(np.arange(32)<30,160),2))[0];edges=[]
 for s in range(2):
  for rr in range(32):
   for j in range(160):
    i=s*N+rr*160+j;edges.append((i,s*N+rr*160+(j+1)%160))
    if rr<31:edges.append((i,i+160))
 e=np.array(edges);E=sp.coo_matrix((np.tile([1.,-1.],len(e)),(np.repeat(np.arange(len(e)),2),e.ravel())),shape=(len(e),nv)).tocsr()[:,free]
 idx=np.arange(N);S=sp.coo_matrix((np.tile([1.,-1.],N),(np.repeat(idx,2),np.column_stack([idx,idx+N]).ravel())),shape=(N,nv)).tocsr()[:,free];pair=(v[1,:,:,0]-v[0,:,:,0]).ravel()*1000;sw=(fade*np.ones((1,160))).ravel()*3
 H=sp.eye(len(free))+.12*(E.T@E)+S.T@sp.diags(sw)@S;rhs=goal[free]+S.T@(sw*pair)
 F=np.concatenate([fs[0],fs[1]+N]);P=old[F];normal=cross(old,F);n2=(normal*normal).sum(1);coef=np.zeros((len(F),3))
 for j in range(3):
  PP=P.copy();PP[:,j,0]+=.001;nn=np.cross(PP[:,1]-PP[:,0],PP[:,2]-PP[:,0]);coef[:,j]=((nn-normal)*normal).sum(1)
 norm=np.linalg.norm(coef,axis=1);good=norm>1e-30;A=sp.coo_matrix(((coef[good]/norm[good,None]).ravel(),(np.repeat(np.arange(good.sum()),3),F[good].ravel())),shape=(good.sum(),nv)).tocsr()[:,free];lo=-(1-margin)*n2[good]/norm[good];rho=10.;L=factorized((H+rho*(A.T@A)).tocsc());x=np.zeros(len(free));z=A@x;u=np.zeros(len(z))
 for k in range(800):
  x=L(rhs+rho*A.T@(z-u));a=A@x;zold=z;z=np.maximum(a+u,lo);u+=a-z
  if np.max(lo-a)<1e-6 and np.max(abs(z-zold))<1e-6:break
 d=np.zeros(nv);d[free]=x;out=old.copy();out[:,0]+=d/1000;out=out.astype(np.float32)
 for k in range(50):
  nn=cross(out,F);bad=((nn*normal).sum(1)<=0)|(np.linalg.norm(nn,axis=1)<1e-12)
  if not bad.any():break
  d*=.98;out=old.copy();out[:,0]+=d/1000;out=out.astype(np.float32)
 assert not bad.any();return {pa:out[s*N:(s+1)*N] for s,pa in enumerate(ids)}

def fit_profile_stage01(g,base,blend=1.,ratio=.96,depth_scale=.84):
 Y=np.array([565,575,585,595,605,615],float);old=np.array([627,631.5,632.5,633,635,635],float);ref=np.array([628,626.5,623,620,623,624.5],float);oldpoly=np.polyfit(Y-590,old,2);refpoly=np.polyfit(Y-590,ref,1)
 def tf(v):
  q=v.copy();y=480+(.425-v[...,2])*6000;t=np.clip(y-590,-70,70);x0=(np.polyval(oldpoly,t)-480)/6000;x1=(np.polyval(refpoly,t)-480)/6000;q[...,0]=v[...,0]+blend*(x1-x0+(depth_scale-1)*(v[...,0]-x0));return q
 ov={}
 for pa,d in base.items():
  v=d.reshape(32,160,3);q=tf(v);fade=np.cos(np.minimum(np.arange(32)/30,1)*np.pi/2)**2;q=v+(q-v)*fade[:,None,None];ov[pa]=q.reshape(-1,3).astype(np.float32)
 for mi in [1,2]:
  sc,ir=g.g['meshes'][mi]['primitives'];pa=sc['attributes']['POSITION'];v=g.acc(pa);d=tf(v).astype(np.float32);ov[pa]=d
  pa=ir['attributes']['POSITION'];v=g.acc(pa);d=v.copy();d[:,1:]=v[0,1:]+(v[:,1:]-v[0,1:])*ratio;d[:,2]+=.00045;ip=LinearNDInterpolator(ov[sc['attributes']['POSITION']][:,1:],ov[sc['attributes']['POSITION']][:,0]);d[:,0]=ip(d[:,1:])+.00016;assert np.isfinite(d).all();ov[pa]=d
 return ov

def mesh_surface_stage01(v,f):
 tri=Triangulation(v[:,1],v[:,2],f);interp=LinearTriInterpolator(tri,v[:,0]);return lambda q: np.asarray(interp(q[:,0],q[:,1]).filled(np.nan))

def profile_stage01(src,dst):
 g=GLB(src);assert g.sha=='1e3895a4c661b0f14b34099d8af75b7012c5e25d162c29bd1d1367408123e2cd';base=coupled_stage01(g,1.);ov=fit_profile_stage01(g,base,1.,.96,.84)
 for pa in [1121,1131]:
  f=getf(g,pa);old=g.acc(pa);n=cross(old,f);v=base[pa];d=ov[pa];w=np.ones((32,160))
  for _ in range(50):
   a=v+(d-v)*w.ravel()[:,None];nn=cross(a,f);bad=((n*nn).sum(1)<=0)|(np.linalg.norm(nn,axis=1)<1e-12)
   if not bad.any():break
   w.ravel()[np.unique(f[bad])]=0;w=np.minimum(w,gaussian_filter(w,.85,mode=('nearest','wrap')))
  assert not bad.any();ov[pa]=a.astype(np.float32)
 surfaces=[mesh_surface_stage01(ov[g.g['meshes'][mi]['primitives'][0]['attributes']['POSITION']],getf(g,g.g['meshes'][mi]['primitives'][0]['attributes']['POSITION'])) for mi in [1,2]]
 for mi,p,_,uv,f in list(g.prims()):
  pa=p['attributes']['POSITION']
  if pa not in ov:continue
  old=g.acc(pa);d=ov.pop(pa);F=getf(g,pa);na=p['attributes']['NORMAL'];oldn=g.acc(na)
  if mi in [1,2] and p['material']==30:
   ip=lambda q: np.maximum(surfaces[mi-1](q),surfaces[2-mi](q*np.array([-1,1])));x=ip(d[:,1:]);assert np.isfinite(x).all();d[:,0]=x+.00016
  nn=cross(d,F);n=cross(old,F);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>=1e-12)
  N=oldn+normals(d,F)-normals(old,F);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20)
  if mi in [1,2] and p['material']==30:
   geo=normals(d,F)
   for t in p['targets']:
    od=g.acc(t['POSITION']);T=d.copy();T[:,1:]+=od[:,1:]*.96;x=ip(T[:,1:]);assert np.isfinite(x).all();T[:,0]=x+.00016;tn=cross(T,F);assert np.all((nn*tn).sum(1)>0) and np.all(np.linalg.norm(tn,axis=1)>=1e-12);nt=N+normals(T,F)-geo;nt/=np.maximum(np.linalg.norm(nt,axis=1,keepdims=True),1e-20);g.write(t['POSITION'],T-d);g.write(t['NORMAL'],nt-N)
  g.write(pa,d);g.write(na,N)
 g.g['asset']['extras']={**g.g['asset'].get('extras',{}),'stage01Working':'Unapproved: coupled depth cross-section constraint solve; registered side iris profile and common sclera affine depth warp; exact piecewise mesh surface sampled for iris and individual morphs; provisional surface line retained.'};return g.save(dst)

@njit
def stage01_segment_tri(p,q,a,b,c):
 d=q-p;e1=b-a;e2=c-a;h=np.cross(d,e2);det=np.dot(e1,h)
 if abs(det)<1e-15:return False
 s=p-a;u=np.dot(s,h)/det
 if u<1e-7 or u>1-1e-7:return False
 j=np.cross(s,e1);v=np.dot(d,j)/det
 if v<1e-7 or u+v>1-1e-7:return False
 t=np.dot(e2,j)/det
 return t>1e-7 and t<1-1e-7
@njit
def stage01_intersects(a,b):
 for i in range(3):
  if stage01_segment_tri(a[i],a[(i+1)%3],b[0],b[1],b[2]) or stage01_segment_tri(b[i],b[(i+1)%3],a[0],a[1],a[2]):return True
 return False
@njit
def stage01_ring_hits(A,B,amin,amax,bmin,bmax):
 hits=np.zeros(len(A),np.int32)
 for i in range(len(A)):
  for j in range(len(B)):
   if amax[i,0]<bmin[j,0] or amin[i,0]>bmax[j,0] or amax[i,1]<bmin[j,1] or amin[i,1]>bmax[j,1] or amax[i,2]<bmin[j,2] or amin[i,2]>bmax[j,2]:continue
   if stage01_intersects(A[i],B[j]):hits[i]+=1
 return hits

def contact_stage01(src,dst):
 g=GLB(src);assert g.sha=='7711e53a337f1de18ff9491833386a5105d9d537d0df88ff5d12f82571b7de79';ov={}
 for mi,pa in [(1,1121),(2,1131)]:
  v=g.acc(pa).reshape(32,160,3);f=getf(g,pa);n=cross(v.reshape(-1,3),f);sc,ir=g.g['meshes'][mi]['primitives'];a=sc['attributes']['POSITION'];b=ir['attributes']['POSITION'];ips=[mesh_surface_stage01(g.acc(i),getf(g,i)) for i in [a,b]];x=np.fmax(*[ip(v.reshape(-1,3)[:,1:]).reshape(32,160) for ip in ips]);dif=x+.00001-v[:,:,0];d=v.copy();req=np.maximum(np.nan_to_num(dif,nan=0),0);req[4:]=0;d[:,:,0]+=req
  for k in range(1,6):
   extra=np.maximum(d[k-1,:,0]+np.minimum(np.maximum(v[k,:,0]-v[k-1,:,0],0),.00012)-d[k,:,0],0);d[k,:,0]+=extra
  delta=d[:,:,0]-v[:,:,0];delta=np.maximum(delta,gaussian_filter(delta,(1.0,1.3),mode=('nearest','wrap')));delta[8:]=0;d[:,:,0]=v[:,:,0]+delta;nn=cross(d.reshape(-1,3),f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>=1e-12);ov[pa]=d.reshape(-1,3)
 for mi,pa in [(1,1121),(2,1131)]:
  f=getf(g,pa);v=ov[pa].copy();old=g.acc(pa);n=cross(old,f);sc,ir=g.g['meshes'][mi]['primitives'];p=ir['attributes']['POSITION'];B=g.acc(p)[getf(g,p)].astype(float);bbmin=B.min(1);bbmax=B.max(1)
  for k in range(6):
   A=v[f].astype(float);h=stage01_ring_hits(A,B,A.min(1),A.max(1),bbmin,bbmax);bad=h>0
   if not bad.any():break
   req=np.zeros((32,160));req.ravel()[np.unique(f[bad])]=.00004;req=np.maximum(req,gaussian_filter(req,(.6,1.0),mode=('nearest','wrap')));v[:,0]+=req.ravel()
  nn=cross(v,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>1e-12);ov[pa]=v
 for pa,d in ov.items():
  f=getf(g,pa);old=g.acc(pa);n=cross(old,f);nn=cross(d,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>1e-12);pr=next(p for _,p,*_ in g.prims() if p['attributes']['POSITION']==pa);na=pr['attributes']['NORMAL'];N=g.acc(na)+normals(d,f)-normals(old,f);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20);g.write(pa,d);g.write(na,N)
 g.g['asset']['extras']['stage01Working']='Unapproved: coupled eyelid profile, bilateral shared eye surface, piecewise-triangle iris projection, clearance-constrained two inner wall rings; strict static crossings checked; final appearance and animation incomplete.';return g.save(dst)

print(profile_stage01(dst,dst));print(contact_stage01(dst,dst))

# Reconstruct the actual inner contact edge instead of changing the back-facing surfaces seen through gaps.
from matplotlib.tri import Triangulation, LinearTriInterpolator
import numpy as np

def close_contact_stage01(src,dst):
 g=GLB(src);assert g.sha=='0eb839c93470d0ae9fb5dcc3a68dd00fbebbe36f7f8bb0c83412cd8d819317cb'
 for mi,pa in [(1,1121),(2,1131)]:
  v=g.acc(pa).reshape(32,160,3);f=getf(g,pa);ips=[];Bs=[]
  for m,p,q,uv,ff in g.prims():
   if m!=mi:continue
   ips.append(LinearTriInterpolator(Triangulation(q[:,1],q[:,2],ff),q[:,0]));Bs.append(q[ff].astype(np.float64))
  x=np.fmax(*[np.asarray(ip(v[0,:,1],v[0,:,2]).filled(np.nan)) for ip in ips]);assert np.isfinite(x).all();d=v.copy();d[0,:,0]=x+.000005;sel=np.any(f<160,axis=1);ff=f[sel]
  for k in range(100):
   A=d.reshape(-1,3)[ff].astype(np.float64);h=sum(stage01_ring_hits(A,B,A.min(1),A.max(1),B.min(1),B.max(1)) for B in Bs);bad=h>0
   if not bad.any():break
   ix=np.unique(ff[bad]);ix=ix[ix<160];assert len(ix);d[0,ix,0]+=.00001
  else:raise RuntimeError('unresolved strict intersections at contact edge')
  old=v.reshape(-1,3);d=d.reshape(-1,3);n=cross(old,f);nn=cross(d,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>=1e-12)
  A=d[f].astype(np.float64)
  for B in Bs:assert not stage01_ring_hits(A,B,A.min(1),A.max(1),B.min(1),B.max(1)).any()
  pr=next(p for _,p,*_ in g.prims() if p['attributes']['POSITION']==pa);na=pr['attributes']['NORMAL'];N=g.acc(na)+normals(d,f)-normals(old,f);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20);g.write(pa,d);g.write(na,N)
 g.g['asset']['extras']['stage01Working']='Unapproved: exact piecewise eye surface contact edge with local crossing constraints; visible eye gaps reduced, existing low-resolution gaps and original-reference appearance remain.'
 g.save(dst)
close_contact_stage01(dst,dst)

# Stage01: projected-triangle overlap constraints on continuous inner contact.
from shapely.geometry import Polygon
from shapely.strtree import STRtree
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from matplotlib.tri import Triangulation,LinearTriInterpolator

def continuous_contact_stage01(src,dst):
 g=GLB(src);assert g.sha=='f89efbb4057d2d96a10373a9293439a92f07d74150be41e93b7623166962d5ab'
 for mi,pa in [(1,1121),(2,1131)]:
  old=g.acc(pa).astype(float);f=getf(g,pa);F=f[np.any(f<160,axis=1)];Bs=[q[ff].astype(np.float64) for m,p,q,uv,ff in g.prims() if m==mi];B=np.concatenate(Bs);polys=[Polygon(t[:,1:]) for t in B];tree=STRtree(polys);rows=[];cols=[];vals=[];rhs=[];cnt=0
  for tri in F:
   T=old[tri];poly=Polygon(T[:,1:]);mat=np.vstack([T[:,1:].T,np.ones(3)])
   if abs(np.linalg.det(mat))<1e-18:continue
   inv=np.linalg.inv(mat)
   for j in tree.query(poly,predicate='intersects'):
    Q=B[j];inter=poly.intersection(polys[j])
    if inter.is_empty or inter.geom_type!='Polygon' or inter.area<1e-20:continue
    M=np.vstack([Q[:,1:].T,np.ones(3)])
    if abs(np.linalg.det(M))<1e-18:continue
    pts=np.array(inter.exterior.coords)[:-1];W=np.c_[pts,np.ones(len(pts))]@inv.T;X=np.c_[pts,np.ones(len(pts))]@np.linalg.inv(M).T@Q[:,0]
    for w,x in zip(W,X):
     ids=tri<160;coeff=w[ids];rhs.append(-(x+1e-8-w[~ids]@T[~ids,0])*1e6);rows.extend([cnt]*sum(ids));cols.extend(tri[ids]);vals.extend(-coeff);cnt+=1
  for tri in F:
   T=old[tri];n=np.cross(T[1]-T[0],T[2]-T[0]);ids=tri<160;c=[]
   for j in np.where(ids)[0]:
    Q=T.copy();Q[j,0]+=1e-6;c.append(np.dot(np.cross(Q[1]-Q[0],Q[2]-Q[0])-n,n))
   c=np.array(c);norm=np.linalg.norm(c)
   if norm<1e-30:continue
   c/=norm;rows.extend([cnt]*sum(ids));cols.extend(tri[ids]);vals.extend(-c);rhs.append(.8*np.dot(n,n)/norm-c@(T[ids,0]*1e6));cnt+=1
  A=coo_matrix((vals,(rows,cols)),shape=(cnt,160)).tocsr();res=linprog(np.ones(160),A_ub=A,b_ub=rhs,bounds=[(x*1e6-300,x*1e6+300) for x in old[:160,0]],method='highs');assert res.success
  d=old.copy();d[:160,0]=res.x/1e6;d=d.astype(np.float32)
  for k in range(10):
   AA=d[f].astype(float);H=sum(stage01_ring_hits(AA,b,AA.min(1),AA.max(1),b.min(1),b.max(1)) for b in Bs);bad=H>0
   if not bad.any():break
   ix=np.unique(f[bad]);ix=ix[ix<160];d[ix,0]=old[ix,0]
  assert not bad.any()
  v=g.acc(pa);nn=cross(d,f);assert np.all((cross(v,f)*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>=1e-12)
  pr=next(p for _,p,*_ in g.prims() if p['attributes']['POSITION']==pa);na=pr['attributes']['NORMAL'];N=g.acc(na)+normals(d,f)-normals(v,f);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20);g.write(pa,d);g.write(na,N)
 g.g['asset']['extras']['stage01Working']='Unapproved: projected-triangle overlap linear constraints minimize inner wall depth gap; strict intersections checked; outer face seam and reference appearance incomplete.'
 g.save(dst)
continuous_contact_stage01(dst,dst)

# All-quad replacement of overlapping outer eye patches with exact face socket seam.
# Validated locally from the pinned input with NumPy 2.3.5, SciPy 1.17.0, Shapely 2.1.2.
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import Polygon
from shapely import covers, linestrings
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
def socket_boundary_stage01(g):
 _,pr,v,uv,f=next(g.prims());p,inv=np.unique(np.round(v,7),axis=0,return_inverse=True);ff=inv[f];e=np.sort(np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]),axis=1);ee,c=np.unique(e,axis=0,return_counts=True);be=ee[c==1];b=np.unique(be);_,lab=connected_components(coo_matrix((np.ones(len(be)),(be[:,0],be[:,1])),shape=(len(p),len(p))),directed=False);out=[]
 for sign in [-1,1]:
  for k in np.unique(lab[b]):
   ix=b[lab[b]==k];pts=p[ix]
   if len(ix) not in [30,32] or pts[:,2].min()<.39 or np.any(pts[:,1]*sign<0):continue
   adj={i:[] for i in ix}
   for a,b0 in be[lab[be[:,0]]==k]:adj[a].append(b0);adj[b0].append(a)
   order=[ix[0]];prev=-1
   while True:
    j=next(x for x in adj[order[-1]] if x!=prev)
    if j==order[0]:break
    prev=order[-1];order.append(j)
   assert len(order)==len(ix);out.append(p[order]);break
 assert len(out)==2
 return out
def quad_strip_stage01(inner,outer):
 def area(v):return np.sum(v[:,1]*np.roll(v[:,2],-1)-v[:,2]*np.roll(v[:,1],-1))
 if area(inner)<0:inner=inner[::-1];ii=np.arange(len(inner))[::-1]
 else:ii=np.arange(len(inner))
 if area(outer)<0:outer=outer[::-1];oo=np.arange(len(outer))[::-1]
 else:oo=np.arange(len(outer))
 n,m=len(inner),len(outer);p=Polygon(outer[:,1:],holes=[inner[:,1:]]);assert p.is_valid
 a=np.broadcast_to(inner[:,None,1:],(n,m,2));b=np.broadcast_to(outer[None,:,1:],(n,m,2));valid=covers(p.buffer(1e-10),linestrings(np.stack([a,b],2).reshape(-1,2,2))).reshape(n,m)
 dist=np.linalg.norm(inner[:,None]-outer[None,:],axis=2);i0,j0=np.unravel_index(np.argmin(np.where(valid,dist,np.inf)),dist.shape)
 I=np.roll(np.arange(n),-i0);J=np.roll(np.arange(m),-j0);I=np.r_[I,I[0]];J=np.r_[J,J[0]];V=np.vstack([inner,outer])
 def tri(t):
  q=V[t];nn=np.cross(q[1]-q[0],q[2]-q[0])
  if nn[0]<=1e-12:return np.inf
  return float(np.sum((q-np.roll(q,1,axis=0))**2)/np.linalg.norm(nn))
 dp=np.full((n+1,m+1),np.inf);dp[0,0]=0;prev={}
 for i in range(n+1):
  for j in range(m+1):
   if not np.isfinite(dp[i,j]):continue
   a,b=I[i],J[j]+n
   for di,dj in [(1,1),(2,0),(0,2)]:
    if i+di>n or j+dj>m or not valid[I[i+di],J[j+dj]]:continue
    c,d=I[i+di],J[j+dj]+n
    if di==2:
     mid=I[i+1]
     if not valid[mid,J[j]]:continue
     Q=[c,mid,a,b];T=[[c,mid,b],[mid,a,b]]
    elif dj==2:
     mid=J[j+1]+n
     if not valid[I[i],J[j+1]]:continue
     Q=[a,b,mid,d];T=[[a,b,mid],[a,mid,d]]
    else:
     Q=[c,a,b,d];opts=[]
     if valid[I[i],J[j+1]]:opts.append([[c,a,d],[a,b,d]])
     if valid[I[i+1],J[j]]:opts.append([[c,a,b],[c,b,d]])
     if not opts:continue
     T=min(opts,key=lambda ts:sum(tri(t) for t in ts))
    cost=sum(tri(t) for t in T);val=dp[i,j]+cost
    if val<dp[i+di,j+dj]:dp[i+di,j+dj]=val;prev[i+di,j+dj]=(i,j,Q,T)
 assert np.isfinite(dp[n,m])
 q=[];f=[];i,j=n,m
 while i or j:
  i,j,Q,T=prev[i,j];q.append(Q);f.extend(T)
 mapping=np.r_[ii,oo+n];q=mapping[np.array(q)];f=mapping[np.array(f)];return q,f,float(dp[n,m])
def rebuild_socket_stage01(src,dst):
 g=GLB(src);assert g.sha=='bea94c6bfc84a39430b1b02876fd8063b4a5fb930e752eb4f96d0f88d384c047';bp=g.g['meshes'][0]['primitives'][0];bv=next(g.prims())[2];loops=socket_boundary_stage01(g);k=10;mid=(11,2)
 def put(i,a):
  x=g.g['accessors'][i];view=g.g['bufferViews'][x['bufferView']];a=np.ascontiguousarray(a,dtype=g.acc(i).dtype)
  if a.nbytes>view['byteLength']:
   g.b.extend(b'\0'*((-len(g.b))%4));view['byteOffset']=len(g.b);g.b.extend(a.tobytes())
  else:
   o=view.get('byteOffset',0)+x.get('byteOffset',0);g.b[o:o+a.nbytes]=a.tobytes()
  x['count']=len(a);view['byteLength']=a.nbytes
  if 'min' in x:x['min']=a.reshape(len(a),-1).min(0).tolist()
  if 'max' in x:x['max']=a.reshape(len(a),-1).max(0).tolist()
 def add(a):
  a=np.ascontiguousarray(a,dtype='<f4');g.b.extend(b'\0'*((-len(g.b))%4));o=len(g.b);g.b.extend(a.tobytes());bi=len(g.g['bufferViews']);g.g['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':a.nbytes});i=len(g.g['accessors']);g.g['accessors'].append({'bufferView':bi,'componentType':5126,'count':len(a),'type':'VEC3','min':a.min(0).tolist(),'max':a.max(0).tolist()});return i
 for s,pa in enumerate([1121,1131]):
  v=g.acc(pa).reshape(32,160,3);ix=cKDTree(bv).query(loops[s])[1];outer=bv[ix];count=(k+1)*160;retained=np.arange(count);prev=v[k];prev_ids=np.arange(k*160,count);allQ=[];allF=[]
  rid,step=mid;inds=np.arange(rid*160,(rid+1)*160,step);mv=v.reshape(-1,3)[inds];Q,F,_=quad_strip_stage01(prev,mv);mp=np.r_[prev_ids,np.arange(count,count+len(inds))];allQ.append(mp[Q]);allF.append(mp[F]);prev=mv;prev_ids=np.arange(count,count+len(inds));retained=np.r_[retained,inds];count=len(retained)
  Q,F,_=quad_strip_stage01(prev,outer);mp=np.r_[prev_ids,np.arange(count,count+len(outer))];allQ.append(mp[Q]);allF.append(mp[F]);Q=np.vstack(allQ);F=np.vstack(allF);prs=[p for p in g.g['meshes'][0]['primitives'] if p['attributes']['POSITION']==pa];p=prs[0];meta=g.g['meshes'][0]['extras']['workingQuadTopology']['patches'][s];q0=g.acc(meta['quad_index_accessor']).reshape(-1,4);keep=q0[np.max(q0,1)<(k+1)*160];Q=np.vstack([keep,Q]);f0=g.acc(prs[0]['indices']).reshape(-1,3);f1=g.acc(prs[1]['indices']).reshape(-1,3);f0=f0[np.max(f0,1)<(k+1)*160];f1=f1[np.max(f1,1)<(k+1)*160];F=np.vstack([f1,F])
  uv=g.acc(p['attributes']['TEXCOORD_0']);xy=v[3:,:,1:].reshape(-1,2);uv0=uv.reshape(32,160,2)[3:].reshape(-1,2);unique,ui=np.unique(xy,axis=0,return_index=True);ip=LinearNDInterpolator(unique,uv0[ui]);newuv=ip(outer[:,1:]);bad=~np.isfinite(newuv).all(1);newuv[bad]=NearestNDInterpolator(unique,uv0[ui])(outer[bad,1:])
  for attr,ai in p['attributes'].items():
   old=g.acc(ai);vals=newuv if attr=='TEXCOORD_0' else g.acc(bp['attributes'][attr])[ix];put(ai,np.vstack([old[retained],vals]))
  targets=[]
  for t in bp['targets']:targets.append({a:add(np.vstack([np.zeros((count,3),np.float32),g.acc(i)[ix]])) for a,i in t.items()})
  for pr in prs:pr['targets']=targets
  put(prs[0]['indices'],f0.ravel()[:,None]);put(prs[1]['indices'],F.ravel()[:,None]);put(meta['quad_index_accessor'],Q.ravel()[:,None]);put(meta['quad_material_accessor'],np.full((len(Q),1),31+s));meta.update({'vertices':count+len(ix),'quads':len(Q),'triangles':len(f0)+len(F),'quad_boundary_edges':160+len(ix),'face_boundary_vertex_indices':ix.tolist(),'patch_boundary_vertex_indices':list(range(count,count+len(ix))),'ring_count_retained':k+1,'transition_mid_ring':mid,'topology_note':'UV-split GLB vertices; exact face base positions, morph deltas and weights copied; logical seam correspondences explicit.'})
  vv=np.vstack([v.reshape(-1,3)[retained],outer]);n=cross(vv,np.vstack([f0,F]));assert np.all(np.linalg.norm(n,axis=1)>1e-12);ee=np.sort(np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]),axis=1);_,ec=np.unique(ee,axis=0,return_counts=True);assert (ec>2).sum()==0 and (ec==1).sum()==160+len(ix)
 oldb=g.b;newb=bytearray()
 for view in g.g['bufferViews']:
  o=view.get('byteOffset',0);n=view['byteLength'];newb.extend(b'\0'*((-len(newb))%4));view['byteOffset']=len(newb);newb.extend(oldb[o:o+n])
 g.b=newb;g.g['buffers'][0]['byteLength']=len(g.b)
 # Reconstruct the folded outer-corner section on side 0 between fixed rings 4 and 10.
 pa=1121;v=g.acc(pa);d=v.copy();V=v[:1760].reshape(11,160,3);D=d[:1760].reshape(11,160,3);j=np.arange(160);a=np.minimum(j,160-j);w=np.cos(np.clip((a-4)/8,0,1)*np.pi/2)**2
 for rr in range(5,10):
  t=(rr-4)/6;goal=(1-t)*V[4]+t*V[10];D[rr]=V[rr]+w[:,None]*(goal-V[rr])
 f=np.concatenate([f for _,p,_,_,f in g.prims() if p['attributes']['POSITION']==pa]);nn=cross(d,f);assert np.all(np.linalg.norm(nn,axis=1)>=1e-12)
 A=d[f].astype(float);assert not stage01_ring_hits(A,A,A.min(1),A.max(1),A.min(1),A.max(1)).any()
 pr=next(p for _,p,*_ in g.prims() if p['attributes']['POSITION']==pa);na=pr['attributes']['NORMAL'];N=g.acc(na);affected=np.unique(f[np.any(np.any(v!=d,axis=1)[f],axis=1)]);nn0=normals(d,f)-normals(v,f);N[affected]+=nn0[affected];N[affected]/=np.maximum(np.linalg.norm(N[affected],axis=1,keepdims=True),1e-20);g.write(pa,d);g.write(na,N)
 g.g['asset']['extras']['stage01Working']='Unapproved: all-quad 160/80/face socket transition; exact UV-split seam attributes; local outer-corner fold reconstructed; reference and deformation incomplete.'
 g.save(dst)
rebuild_socket_stage01(dst,dst)

# Fixed-seam constrained gradient continuity. Local replay used OPENBLAS_NUM_THREADS=1.
import numpy as np,json,struct,hashlib,sys
from pathlib import Path
from scipy.sparse import coo_matrix,eye,vstack
from scipy.sparse.linalg import lsqr,factorized
from collections import defaultdict
from numba import njit
class GL:
 def __init__(self,p):
  raw=Path(p).read_bytes();n=struct.unpack_from('<I',raw,12)[0];self.g=json.loads(raw[20:20+n]);self.b=bytearray(raw[28+n:]);self.sha=hashlib.sha256(raw).hexdigest()
 def a(self,i):
  a=self.g['accessors'][i];v=self.g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=self.b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
 def w(self,i,x):
  a=self.g['accessors'][i];v=self.g['bufferViews'][a['bufferView']];x=np.ascontiguousarray(x,dtype=self.a(i).dtype);o=v.get('byteOffset',0)+a.get('byteOffset',0);assert x.shape==self.a(i).shape;self.b[o:o+x.nbytes]=x.tobytes()
  if 'min' in a:a['min']=x.min(0).tolist()
  if 'max' in a:a['max']=x.max(0).tolist()
 def save(self,p):
  j=json.dumps(self.g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);b=bytes(self.b);b+=b'\0'*((-len(b))%4);Path(p).write_bytes(struct.pack('<4sII',b'glTF',2,len(j)+len(b)+28)+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(b),0x004e4942)+b)
 def prim(self):
  for m in range(3):
   for p in self.g['meshes'][m]['primitives']:
    v=self.a(p['attributes']['POSITION']);f=self.a(p['indices']).reshape(-1,3)
    if m==0:
     for t in p.get('targets',[])[:2]:v+=self.a(t['POSITION'])
    yield m,p,v,f

def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
def norm(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-30)
def normals(v,f):
 n=np.zeros_like(v);c=cross(v,f)
 for j in range(3):np.add.at(n,f[:,j],c)
 return norm(n)
def edges(f):
 d=defaultdict(list)
 for i,t in enumerate(f):
  for a,b in zip(t,np.roll(t,-1)):d[tuple(sorted((int(a),int(b))))].append(i)
 return d

def solve(g,pa,strength=1.):
 prim=list(g.prim());_,bp,bv,bf=prim[0];prs=[(p,v,f) for m,p,v,f in prim if p['attributes']['POSITION']==pa];p,v,_=prs[0];f=np.concatenate([i[2] for i in prs]);v=v.astype(float);meta=next(x for x in g.g['meshes'][0]['extras']['workingQuadTopology']['patches'] if x['position_accessor']==pa);s=np.array(meta['patch_boundary_vertex_indices']);bs=np.array(meta['face_boundary_vertex_indices']);pmap=dict(zip(s,bs));# gradients in yz, x depth, units mm
 v*=1000;bv=bv.astype(float)*1000
 def grad(q):
  M=np.concatenate([q[:,1:]-q[:,1:].mean(0),np.ones((3,1))],1)
  return np.linalg.pinv(M)[:2]
 G=np.array([grad(v[t]) for t in f]);old= v[:,0];free=np.arange(1440,1840);lookup=np.full(len(v),-1);lookup[free]=np.arange(len(free));ed=edges(f);# body edges by rounded static coordinates, UV splits included
 bkeys=np.round(bv,4);bm=defaultdict(list)
 for i,t in enumerate(bf):
  for a,b in zip(t,np.roll(t,-1)):bm[tuple(sorted((tuple(bkeys[a]),tuple(bkeys[b]))))].append(i)
 rows=[];cols=[];vals=[];rhs=[];seams=[]
 def add(ids,coef,target,w):
  coef=np.array(coef)*w;ids=np.array(ids);fixed=lookup[ids]<0;rhs.append(target*w-coef[fixed]@old[ids[fixed]]);n=len(rhs)-1;rows.extend([n]*sum(~fixed));cols.extend(lookup[ids[~fixed]]);vals.extend(coef[~fixed])
 for (a,b),ix in ed.items():
  if len(ix)==2:
   i,j=ix
   if not np.any(lookup[np.r_[f[i],f[j]]]>=0):continue
   for c in range(2):add(np.r_[f[i],f[j]],np.r_[G[i,c],-G[j,c]],0,.08*min(np.linalg.norm(v[a]-v[b]),2.)**.5)
  elif len(ix)==1 and a in pmap and b in pmap:
   i=ix[0];key=tuple(sorted((tuple(bkeys[pmap[a]]),tuple(bkeys[pmap[b]]))));js=bm[key];assert len(js)==1;bt=bf[js[0]];goal=grad(bv[bt])@bv[bt,0];seams.append((i,js[0]));
   for c in range(2):add(f[i],G[i,c],goal[c],strength)
 for i in free:add([i],[1],old[i],.08)
 A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),len(free))).tocsr()
 # Bound the change of each actual face area vector in units of its original magnitude.
 row=[];col=[];data=[];nrow=0
 for t in f[np.any(lookup[f]>=0,axis=1)]:
  P=v[t];N0=np.cross(P[1]-P[0],P[2]-P[0]);L=np.linalg.norm(N0)
  coeff=[]
  for j in range(3):
   Q=P.copy();Q[j,0]+=1;coeff.append((np.cross(Q[1]-Q[0],Q[2]-Q[0])-N0)/L)
  coeff=np.array(coeff)
  for c in [1,2]:
   for j in range(3):
    if lookup[t[j]]>=0:row.append(nrow);col.append(lookup[t[j]]);data.append(coeff[j,c])
   nrow+=1
 C=vstack([coo_matrix((data,(row,col)),shape=(nrow,len(free))),eye(len(free))]).tocsr();bound=np.r_[np.full(nrow,.38),np.full(len(free),1.2)];H=A.T@A;rhs0=A.T@(np.array(rhs)-A@old[free]);rho=1.;fact=factorized((H+rho*(C.T@C)).tocsc());x=np.zeros(len(free));z=C@x;u=np.zeros(len(z))
 for it in range(4000):
  x=fact(rhs0+rho*(C.T@(z-u)));cx=C@x;prev=z;z=np.clip(cx+u,-bound,bound);u+=cx-z
  if np.max(abs(cx-z))<1e-7 and np.max(abs(z-prev))<1e-7:break
 assert np.max(abs(cx)-bound)<1e-4
 d=v.copy();d[free,0]+=x;d/=1000;v/=1000;bn=norm(cross(bv,bf));
 def angles(q):
  pn=norm(cross(q,f));return np.degrees(np.arccos(np.clip([pn[i]@bn[j] for i,j in seams],-1,1)))
 return v,d,f,angles,prs[0][0]
@njit
def seg(p,q,a,b,c):
 d=q-p;e1=b-a;e2=c-a;h=np.cross(d,e2);det=np.dot(e1,h)
 if abs(det)<1e-15:return False
 s=p-a;u=np.dot(s,h)/det
 if u<1e-7 or u>1-1e-7:return False
 j=np.cross(s,e1);v=np.dot(d,j)/det
 if v<1e-7 or u+v>1-1e-7:return False
 t=np.dot(e2,j)/det
 return t>1e-7 and t<1-1e-7
@njit
def hits(A,B,amin,amax,bmin,bmax,selftest=False):
 n=0
 for i in range(len(A)):
  for j in range(i+1 if selftest else 0,len(B)):
   if amax[i,0]<bmin[j,0] or amin[i,0]>bmax[j,0] or amax[i,1]<bmin[j,1] or amin[i,1]>bmax[j,1] or amax[i,2]<bmin[j,2] or amin[i,2]>bmax[j,2]:continue
   for k in range(3):
    if seg(A[i,k],A[i,(k+1)%3],B[j,0],B[j,1],B[j,2]) or seg(B[j,k],B[j,(k+1)%3],A[i,0],A[i,1],A[i,2]):n+=1;break
 return n
def check(g,pa,v,f):
 A=v[f].astype(float);out=[]
 for m,p,w,k in g.prim():
  if p['attributes']['POSITION']==pa or (m==0 and p['attributes']['POSITION']!=303):continue
  B=w[k].astype(float);mask=np.all(B.max(1)>=A.min((0,1)),1)&np.all(B.min(1)<=A.max((0,1)),1);B=B[mask]
  if len(B):out.append((m,int(hits(A,B,A.min(1),A.max(1),B.min(1),B.max(1)))))
 out.append(('self',int(hits(A,A,A.min(1),A.max(1),A.min(1),A.max(1),True))))
 return out

def smooth_socket_stage01(src,dst):
 g=GL(src);assert g.sha=='6adffd84b0a7a2cefcf155dc569c3b6e1b5a85b4d2913ab54afcc255a0f6b7c0';report=[]
 for pa in [1121,1131]:
  v,d,f,angles,p=solve(g,pa);a=cross(v,f);b=angles(v);print(pa,'before',np.percentile(b,[50,95,100]),flush=True)
  for t in [1.,.5,.25,.125]:
   w=np.full(len(v),t)
   for it in range(40):
    q=(v+w[:,None]*(d-v)).astype(np.float32);c=cross(q,f);bad=((a*c).sum(1)<=0)|(np.linalg.norm(c,axis=1)<=1e-12)
    if not bad.any():break
    w[np.unique(f[bad])]*=.4
   c=cross(q,f);good=np.all((a*c).sum(1)>0) and np.all(np.linalg.norm(c,axis=1)>1e-12);h=check(g,pa,q,f) if good else [('orientation',1)];ang=angles(q);print(t,np.percentile(ang,[50,95,100]),h,flush=True)
   if good and not any(n for _,n in h) and np.max(ang)<np.max(b):break
  else:raise RuntimeError('no valid solution')
  old=g.a(pa);base=old.copy();base[1440:1840]=q[1440:1840];na=p['attributes']['NORMAL'];N=g.a(na);affected=np.unique(f[np.any(np.any(base!=old,axis=1)[f],axis=1)]);affected=affected[affected<1840];N[affected]=norm(N[affected]+normals(q,f)[affected]-normals(v.astype(np.float32),f)[affected]);g.w(pa,base);g.w(na,N);report.append(dict(pa=pa,blend=t,angles_before=np.percentile(b,[50,95,100]).tolist(),angles_after=np.percentile(ang,[50,95,100]).tolist(),changed=int(np.any(base!=old,1).sum()),max_displacement=float(np.max(np.linalg.norm(base-old,axis=1))),crossings=h))
 g.g['asset']['extras']['stage01Working']='Unapproved: fixed-boundary gradient-continuity solve on socket transition; static strict crossings checked; reference appearance incomplete.';g.save(dst);print(json.dumps(report),flush=True);return report
smooth_socket_stage01(dst,dst)

# Joint registered iris fit and bilateral sclera contact correction.
# Continuation uses the verified preceding working model. Remote integration not replayed.
from scipy.spatial import cKDTree
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from shapely.geometry import Polygon
from shapely.strtree import STRtree
from matplotlib.tri import Triangulation, LinearTriInterpolator
class JointGL(GLB):
 a=GLB.acc
 w=GLB.write
 prim=GLB.prims
def jc(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
def jn(v,f):
 n=np.zeros_like(v);c=jc(v,f)
 for i in range(3):np.add.at(n,f[:,i],c)
 return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20)
def jsurface(g,mi):
 p=g.g['meshes'][mi]['primitives'][0];v=g.a(p['attributes']['POSITION']);f=g.a(p['indices']).reshape(-1,3);return LinearTriInterpolator(Triangulation(v[:,1],v[:,2],f),v[:,0])
def jiris(g,shift,ratio):
 ov={};ip=[jsurface(g,i) for i in [1,2]]
 for mi in [1,2]:
  p=g.g['meshes'][mi]['primitives'][1];pa=p['attributes']['POSITION'];v=g.a(pa);d=v.copy();d[:,2]=v[0,2]+(v[:,2]-v[0,2])*ratio+shift;X=np.maximum(np.asarray(ip[mi-1](d[:,1],d[:,2]).filled(np.nan)),np.asarray(ip[2-mi](-d[:,1],d[:,2]).filled(np.nan)));d[:,0]=X+.00016;assert np.isfinite(d).all();ov[pa]=d
 return ov
def jcontact(g,ov):
 for mi,pa in [(1,1121),(2,1131)]:
  old=g.a(pa).astype(float);f=np.concatenate([k for m,p,w,uv,k in g.prim() if p['attributes']['POSITION']==pa]);F=f[np.any(f<160,axis=1)];Bs=[]
  for m,p,q,uv,ff in g.prim():
   if m==mi:Bs.append(ov.get(p['attributes']['POSITION'],q)[ff].astype(float))
  B=np.concatenate(Bs);polys=[Polygon(t[:,1:]) for t in B];tree=STRtree(polys);rows=[];cols=[];vals=[];rhs=[];cnt=0
  for tri in F:
   T=old[tri];poly=Polygon(T[:,1:]);mat=np.vstack([T[:,1:].T,np.ones(3)])
   if abs(np.linalg.det(mat))<1e-18:continue
   inv=np.linalg.inv(mat)
   for j in tree.query(poly,predicate='intersects'):
    Q=B[j];inter=poly.intersection(polys[j]);M=np.vstack([Q[:,1:].T,np.ones(3)])
    if inter.is_empty or inter.geom_type!='Polygon' or inter.area<1e-20 or abs(np.linalg.det(M))<1e-18:continue
    pts=np.array(inter.exterior.coords)[:-1];W=np.c_[pts,np.ones(len(pts))]@inv.T;X=np.c_[pts,np.ones(len(pts))]@np.linalg.inv(M).T@Q[:,0]
    for w,x in zip(W,X):
     ids=tri<160;coef=w[ids];rhs.append(-(x+2e-8-w[~ids]@T[~ids,0])*1e6);rows.extend([cnt]*sum(ids));cols.extend(tri[ids]);vals.extend(-coef);cnt+=1
  for tri in F:
   T=old[tri];n=np.cross(T[1]-T[0],T[2]-T[0]);ids=tri<160;c=[]
   for j in np.where(ids)[0]:
    Q=T.copy();Q[j,0]+=1e-6;c.append(np.dot(np.cross(Q[1]-Q[0],Q[2]-Q[0])-n,n))
   c=np.array(c);norm=np.linalg.norm(c)
   if norm<1e-30:continue
   c/=norm;rows.extend([cnt]*sum(ids));cols.extend(tri[ids]);vals.extend(-c);rhs.append(.7*np.dot(n,n)/norm-c@(T[ids,0]*1e6));cnt+=1
  A=coo_matrix((vals,(rows,cols)),shape=(cnt,160)).tocsr();res=linprog(np.ones(160),A_ub=A,b_ub=rhs,bounds=[(x*1e6,x*1e6+500) for x in old[:160,0]],method='highs');assert res.success,res.message
  d=old.copy();d[:160,0]=res.x/1e6;d=d.astype(np.float32)
  for k in range(30):
   AA=d[F].astype(float);bad=[]
   for ix,T in enumerate(AA):
    near=B[np.all(B.max(1)>=T.min(0),1)&np.all(B.min(1)<=T.max(0),1)]
    if len(near) and hits(T[None],near,T.min(0)[None],T.max(0)[None],near.min(1),near.max(1)):bad.extend(F[ix][F[ix]<160])
   if not bad:break
   d[np.unique(bad),0]+=1e-5
  assert not bad
  v=g.a(pa);n=jc(v,f);nn=jc(d,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>1e-12);ov[pa]=d
 return ov
def jvalidate(g,ov):
 out=[]
 for mi,pa in [(1,1121),(2,1131)]:
  F=np.concatenate([k for m,p,w,uv,k in g.prim() if p['attributes']['POSITION']==pa]);d=ov[pa].copy();pr=next(p for m,p,w,uv,k in g.prim() if p['attributes']['POSITION']==pa)
  for t in pr.get('targets',[])[:2]:d+=g.a(t['POSITION'])
  A=d[F].astype(float);counts=[]
  for m,p,w,uv,k in g.prim():
   if m not in [mi] and p['attributes']['POSITION']!=303:continue
   B=ov.get(p['attributes']['POSITION'],w)[k].astype(float);mask=np.all(B.max(1)>=A.min((0,1)),1)&np.all(B.min(1)<=A.max((0,1)),1);B=B[mask];counts.append(int(hits(A,B,A.min(1),A.max(1),B.min(1),B.max(1))))
  counts.append(int(hits(A,A,A.min(1),A.max(1),A.min(1),A.max(1))))
  sc,ir=g.g['meshes'][mi]['primitives'];B=ov[ir['attributes']['POSITION']][g.a(ir['indices']).reshape(-1,3)].astype(float);C=ov.get(sc['attributes']['POSITION'],g.a(sc['attributes']['POSITION']))[g.a(sc['indices']).reshape(-1,3)].astype(float);counts.append(int(hits(B,C,B.min(1),B.max(1),C.min(1),C.max(1))))
  out.append(counts)
 return out
def jfirst(src,dst,shift=.00035,ratio=.99):
 g=JointGL(src);assert g.sha=='963cf0734fbbe1264d1432cbb7f39dfe71e4da890e9b6f5aa8ff1bcac35c6845';ov=jcontact(g,jiris(g,shift,ratio));assert not any(sum(x) for x in jvalidate(g,ov));ip=[jsurface(g,i) for i in [1,2]]
 for pa,d in ov.items():
  prs=[(m,p,k) for m,p,w,uv,k in g.prim() if p['attributes']['POSITION']==pa];mi,p,_=prs[0];f=np.concatenate([i[2] for i in prs]);v=g.a(pa);na=p['attributes']['NORMAL'];n=jc(v,f);nn=jc(d,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>1e-12);N=g.a(na)+jn(d,f)-jn(v,f);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20)
  if mi in [1,2]:
   for t in p['targets']:
    old=g.a(t['POSITION']);T=d.copy();T[:,1]+=old[:,1];T[:,2]+=old[:,2]*ratio;X=np.maximum(np.asarray(ip[mi-1](T[:,1],T[:,2]).filled(np.nan)),np.asarray(ip[2-mi](-T[:,1],T[:,2]).filled(np.nan)));assert np.isfinite(X).all();T[:,0]=X+.00016;nt=jc(T,f);assert np.all((nn*nt).sum(1)>0) and np.all(np.linalg.norm(nt,axis=1)>1e-12);tn=N+jn(T,f)-jn(d,f);tn/=np.maximum(np.linalg.norm(tn,axis=1,keepdims=True),1e-20);g.w(t['POSITION'],T-d);g.w(t['NORMAL'],tn-N)
  if mi==0:
   changed=np.any(d!=v,1);affected=np.unique(f[np.any(changed[f],axis=1)]);oldN=g.a(na);oldN[affected]=N[affected];N=oldN
  g.w(pa,d);g.w(na,N)
 g.g['asset']['extras']['stage01Working']='Unapproved: registered common iris vertical fit and continuous triangle-constrained eyelid contact, strict static crossings checked; reference appearance incomplete.';g.save(dst)
def jfix_sclera(g):
 sc=g.g['meshes'][2]['primitives'][0];pa=sc['attributes']['POSITION'];v=g.a(pa).astype(float);f=g.a(sc['indices']).reshape(-1,3);rim=g.a(1131)[:160];dist=cKDTree(rim[95:151,1:]).query(v[:,1:])[0];w=np.exp(-.5*(dist/.0012)**2);w[(v[:,2]>.4055)|(dist>.0025)]=0;free=np.where(w>0)[0];lookup=np.full(len(v),-1);lookup[free]=np.arange(len(free));F=f[np.any(lookup[f]>=0,axis=1)];rows=[];cols=[];vals=[];rhs=[]
 def add(ids,coef,lim):
  m=lookup[ids]>=0;rows.extend([len(rhs)]*sum(m));cols.extend(lookup[ids[m]]);vals.extend(coef[m]);rhs.append(lim)
 for mi,lid in [(1,1121),(2,1131)]:
  B=[]
  for m,p,z,uv,k in g.prim():
   if p['attributes']['POSITION']==lid or (m==mi and p['material']==30):
    q=z[k].astype(float)
    if mi==1:q[:,:,1]*=-1
    B.extend(q)
  B=np.array(B);polys=[Polygon(t[:,1:]) for t in B];tree=STRtree(polys)
  for tri in F:
   T=v[tri];poly=Polygon(T[:,1:]);M=np.vstack([T[:,1:].T,np.ones(3)])
   if abs(np.linalg.det(M))<1e-18:continue
   inv=np.linalg.inv(M)
   for j in tree.query(poly,predicate='intersects'):
    Q=B[j];inter=poly.intersection(polys[j]);P=np.vstack([Q[:,1:].T,np.ones(3)])
    if inter.is_empty or inter.geom_type!='Polygon' or inter.area<1e-20 or abs(np.linalg.det(P))<1e-18:continue
    pts=np.array(inter.exterior.coords)[:-1];W=np.c_[pts,np.ones(len(pts))]@inv.T;X=np.c_[pts,np.ones(len(pts))]@np.linalg.inv(P).T@Q[:,0]
    for a,x in zip(W,X):add(tri,a,max(0,(x-a@T[:,0]-2e-8)*1e6))
 edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0)
 for i,j in edges:
  if lookup[i]<0 and lookup[j]<0:continue
  lim=np.linalg.norm(v[i,1:]-v[j,1:])*1e6*.08;add(np.array([i,j]),np.array([1.,-1.]),lim);add(np.array([i,j]),np.array([-1.,1.]),lim)
 A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),len(free))).tocsr();res=linprog(-w[free],A_ub=A,b_ub=rhs,bounds=[(0,150*x) for x in w[free]],method='highs');assert res.success
 d=v.copy();d[free,0]+=res.x/1e6;d=d.astype(np.float32);p1=g.g['meshes'][1]['primitives'][0];u=g.a(p1['attributes']['POSITION']);mirror=u.copy();mirror[:,1]*=-1;ix=cKDTree(v).query(mirror)[1];assert np.max(np.linalg.norm(v[ix]-mirror,axis=1))<1e-7;d1=d[ix].copy();d1[:,1]*=-1;return {pa:d,p1['attributes']['POSITION']:d1}
def jdamp_sclera(g,ov):
 s=g.g['meshes'][2]['primitives'][0];pa=s['attributes']['POSITION'];base=g.a(pa);new=ov[pa].copy();d=new-base;s1=g.g['meshes'][1]['primitives'][0];p1=s1['attributes']['POSITION'];old1=g.a(p1);m=old1.copy();m[:,1]*=-1;ix=cKDTree(base).query(m)[1];fs=[g.a(s1['indices']).reshape(-1,3),g.a(s['indices']).reshape(-1,3)];w=np.ones(len(base));Bs=[]
 for mi,lid in [(1,1121),(2,1131)]:
  B=np.concatenate([q[k] for m,p,q,uv,k in g.prim() if p['attributes']['POSITION']==lid or (m==mi and p['material']==30)]).astype(float);Bs.append(B)
 for it in range(16):
  v=base+d*w[:,None];v=v.astype(np.float32);v1=v[ix].copy();v1[:,1]*=-1;bad=[]
  for z,f,B,mapping in [(v1,fs[0],Bs[0],ix),(v,fs[1],Bs[1],np.arange(len(base)))]:
   ff=f[np.any(w[mapping[f]]*d[mapping[f],0]!=0,axis=1)];AA=z[ff].astype(float);bmin=B.min(1);bmax=B.max(1)
   for i,T in enumerate(AA):
    near=B[np.all(bmax>=T.min(0),1)&np.all(bmin<=T.max(0),1)]
    if len(near) and hits(T[None],near,T.min(0)[None],T.max(0)[None],near.min(1),near.max(1)):bad.extend(mapping[ff[i]])
  if not bad:break
  w[np.unique(bad)]*=.6
 else:raise RuntimeError('remaining sclera intersections')
 return {pa:v,p1:v1}
def jfinish(src,dst):
 g=JointGL(src);ov=jdamp_sclera(g,jfix_sclera(g));ov.update({i:g.a(i) for i in [1121,1131,894,1026]});assert not any(sum(x) for x in jvalidate(g,ov));ips=[]
 for mi in [1,2]:
  p=g.g['meshes'][mi]['primitives'][0];pa=p['attributes']['POSITION'];v=g.a(pa);d=ov[pa];f=g.a(p['indices']).reshape(-1,3);n=jc(v,f);nn=jc(d,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>1e-12);na=p['attributes']['NORMAL'];N=g.a(na);affected=np.unique(f[np.any(np.any(d!=v,axis=1)[f],axis=1)]);nnew=N[affected]+jn(d,f)[affected]-jn(v,f)[affected];N[affected]=nnew/np.maximum(np.linalg.norm(nnew,axis=1,keepdims=True),1e-20);g.w(pa,d);g.w(na,N);ips.append(LinearTriInterpolator(Triangulation(d[:,1],d[:,2],f),d[:,0]))
 for mi in [1,2]:
  p=g.g['meshes'][mi]['primitives'][1];v=g.a(p['attributes']['POSITION']);f=g.a(p['indices']).reshape(-1,3);N=g.a(p['attributes']['NORMAL']);geo=jn(v,f);n=jc(v,f)
  def x(q):return np.maximum(np.asarray(ips[mi-1](q[:,1],q[:,2]).filled(np.nan)),np.asarray(ips[2-mi](-q[:,1],q[:,2]).filled(np.nan)))
  off=v[:,0]-x(v);assert np.min(off)>0
  for t in p['targets']:
   T=v+g.a(t['POSITION']);T[:,0]=x(T)+off;assert np.isfinite(T).all();nn=jc(T,f);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>1e-12);nnn=N+jn(T,f)-geo;nnn/=np.maximum(np.linalg.norm(nnn,axis=1,keepdims=True),1e-20);g.w(t['POSITION'],T-v);g.w(t['NORMAL'],nnn-N)
 g.g['asset']['extras']['stage01Working']='Unapproved: registered bilateral iris vertical fit, continuous lid contact, common lower sclera contact envelope; strict static crossings checked, individual iris morphs updated; original appearance incomplete.';g.save(dst)
jfirst(dst,dst);jfinish(dst,dst)

# Stage 01: constrain side opening depth; no new texture or lash geometry.
# Input: exact previous working GLB; output: verified candidate.
import numpy as np,json,struct,hashlib
from pathlib import Path
from numba import njit
from shapely.geometry import Polygon
from shapely import points,distance,contains_xy,polygons
from shapely.strtree import STRtree
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.optimize import linprog
from matplotlib.tri import Triangulation,LinearTriInterpolator
class G:
 def __init__(self,p):
  raw=Path(p).read_bytes();n=struct.unpack_from('<I',raw,12)[0];self.g=json.loads(raw[20:20+n]);self.b=bytearray(raw[28+n:]);self.sha=hashlib.sha256(raw).hexdigest()
 def a(self,i):
  a=self.g['accessors'][i];v=self.g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=self.b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
 def image(self,i):
  v=self.g['bufferViews'][self.g['images'][i]['bufferView']];o=v.get('byteOffset',0);return bytes(self.b[o:o+v['byteLength']])
 def prim(self):
  for m in range(3):
   for p in self.g['meshes'][m]['primitives']:
    v=self.a(p['attributes']['POSITION']);f=self.a(p['indices']).reshape(-1,3).astype(np.int32)
    if m==0:
     for t in p.get('targets',[])[:2]:v+=self.a(t['POSITION'])
    yield m,p,v,f
 def put(self,i,a):
  x=self.g['accessors'][i];v=self.g['bufferViews'][x['bufferView']];a=np.ascontiguousarray(a,dtype=self.a(i).dtype);self.b.extend(b'\0'*((-len(self.b))%4));v['byteOffset']=len(self.b);v['byteLength']=a.nbytes;self.b.extend(a.tobytes());x['count']=len(a);x.pop('byteOffset',None)
  if 'min' in x:x['min']=a.reshape(len(a),-1).min(0).tolist()
  if 'max' in x:x['max']=a.reshape(len(a),-1).max(0).tolist()
 def add(self,a,template):
  import copy
  x=copy.deepcopy(self.g['accessors'][template]);v=copy.deepcopy(self.g['bufferViews'][x['bufferView']]);x['bufferView']=len(self.g['bufferViews']);self.g['bufferViews'].append(v);i=len(self.g['accessors']);self.g['accessors'].append(x);self.put(i,a);return i
 def save(self,p,repl={}):
  old=self.b;new=bytearray();iv={im['bufferView']:i for i,im in enumerate(self.g['images'])}
  for i,v in enumerate(self.g['bufferViews']):
   a=repl.get(iv.get(i,-1),bytes(old[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]));new.extend(b'\0'*((-len(new))%4));v['byteOffset']=len(new);v['byteLength']=len(a);new.extend(a)
  new.extend(b'\0'*((-len(new))%4));self.g['buffers'][0]['byteLength']=len(new);j=json.dumps(self.g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);Path(p).write_bytes(struct.pack('<4sII',b'glTF',2,len(j)+len(new)+28)+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(new),0x004e4942)+new)
def normals(v,f):
 n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for j in range(3):np.add.at(n,f[:,j],c)
 return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20)
@njit
def seg(p,q,a,b,c):
 d=q-p;e1=b-a;e2=c-a;h=np.cross(d,e2);det=np.dot(e1,h)
 if abs(det)<1e-15:return False
 s=p-a;u=np.dot(s,h)/det
 if u<1e-7 or u>1-1e-7:return False
 j=np.cross(s,e1);v=np.dot(d,j)/det
 if v<1e-7 or u+v>1-1e-7:return False
 t=np.dot(e2,j)/det
 return t>1e-7 and t<1-1e-7
@njit
def hits(A,B,amin,amax,bmin,bmax,selftest=False):
 n=0
 for i in range(len(A)):
  for j in range(i+1 if selftest else 0,len(B)):
   if amax[i,0]<bmin[j,0] or amin[i,0]>bmax[j,0] or amax[i,1]<bmin[j,1] or amin[i,1]>bmax[j,1] or amax[i,2]<bmin[j,2] or amin[i,2]>bmax[j,2]:continue
   for k in range(3):
    if seg(A[i,k],A[i,(k+1)%3],B[j,0],B[j,1],B[j,2]) or seg(B[j,k],B[j,(k+1)%3],A[i,0],A[i,1],A[i,2]):n+=1;break
 return n
def field(g):
 polys=[]
 for m in g.g['meshes'][0]['extras']['workingQuadTopology']['patches']:
  v=g.a(m['position_accessor'])[m['patch_boundary_vertex_indices']];v[:,1]=abs(v[:,1]);polys.append(Polygon(v[:,1:]))
 def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
 def fun(v,amp):
  q=v[:,1:].copy();q[:,0]=abs(q[:,0]);d=np.min([np.where(contains_xy(p,q[:,0],q[:,1]),distance(points(q),p.boundary),0) for p in polys],0);w=smooth(d/.0015)*smooth((q[:,0]-.0326)/.0045)*smooth((q[:,1]-.397)/.006)*smooth((.418-q[:,1])/.005);return -amp*w
 return fun

def solve(g,amp=.002):
 # mm coordinates, common bilateral deformation field, fixed neutral iris and socket seam.
 fn=field(g);V={};F={};lookup={};target=[]
 for pa in [1121,1131,960,828,894,1026]:
  v=g.a(pa);V[pa]=v.astype(float)*1000;F[pa]=np.concatenate([f for m,p,v,f in g.prim() if p['attributes']['POSITION']==pa]);d=fn(v,amp)*1000;ix=np.where(abs(d)>1e-8)[0];L=np.full(len(v),-1,int)
  if pa==828:
   q=v.copy();q[:,1]*=-1;near=cKDTree(g.a(960)).query(q)[1];assert np.max(np.linalg.norm(q-g.a(960)[near],axis=1))<1e-7;L=lookup[960][near]
  elif pa not in [894,1026]:L[ix]=np.arange(len(target),len(target)+len(ix));target.extend(d[ix])
  lookup[pa]=L
 target=np.array(target);n=len(target);print('variables',n,flush=True);rows=[];cols=[];values=[];rhs=[]
 def add(ids,coef,lim):
  m=ids>=0;ids=ids[m];coef=coef[m];good=abs(coef)>1e-12;ids=ids[good];coef=coef[good]
  if not len(ids):return
  rows.extend([len(rhs)]*len(ids));cols.extend(ids);values.extend(coef);rhs.append(max(0.,float(lim)))
 def polys(pa):
  f=F[pa];t=V[pa][f];p=polygons(t[:,:,1:]);M=np.concatenate([t[:,:,1:].transpose(0,2,1),np.ones((len(f),1,3))],1);ok=abs(np.linalg.det(M))>1e-10;inv=np.zeros_like(M);inv[ok]=np.linalg.inv(M[ok]);return t,p,inv,ok
 data={pa:polys(pa) for pa in V}
 def constraints(a,b,selftest=False):
  A,AP,AI,AO=data[a];B,BP,BI,BO=data[b];tree=STRtree(BP);f=F[a];k=F[b];L=lookup[a][f];M=lookup[b][k];changedA=np.any(L>=0,axis=1);changedB=np.any(M>=0,axis=1);count=0
  for i in np.where(AO)[0]:
   for j in tree.query(AP[i],predicate='intersects'):
    if (selftest and (j<=i or np.intersect1d(f[i],k[j]).size)) or not BO[j] or not (changedA[i] or changedB[j]):continue
    inter=AP[i].intersection(BP[j]);
    if inter.is_empty or inter.geom_type!='Polygon' or inter.area<1e-10:continue
    pts=np.array(inter.exterior.coords)[:-1];H=np.c_[pts,np.ones(len(pts))];u=H@AI[i].T;w=H@BI[j].T;gap=u@A[i,:,0]-w@B[j,:,0];sg=1. if gap.mean()>=0 else -1.;old=sg*gap
    for x,y,z in zip(u,w,old):add(np.r_[L[i],M[j]],-sg*np.r_[x,-y],z-min(z,.001));count+=1
  # Projectively degenerate wall triangles are line segments, not empty polygons.
  # Constrain each edge over its line overlap with the opposing 2D triangle.
  from shapely.geometry import LineString,Point
  if not selftest:
   for i in np.where(~AO & changedA)[0]:
    for k0,k1 in [(0,1),(1,2),(2,0)]:
     p0=A[i,k0,1:];p1=A[i,k1,1:];vec=p1-p0;ln=float(vec@vec)
     line=LineString([p0,p1]) if ln>1e-18 else Point(p0)
     for j in tree.query(line,predicate='intersects'):
      if not BO[j]:continue
      inter=line.intersection(BP[j]);
      if inter.is_empty or inter.geom_type not in ['Point','LineString']:continue
      pts=np.array(inter.coords);q=np.c_[pts,np.ones(len(pts))]@BI[j].T
      if ln>1e-18:
       t=np.clip((pts-p0)@vec/ln,0,1);u=np.zeros((len(t),3));u[:,k0]=1-t;u[:,k1]=t
      else:
       u=np.zeros((2,3));u[0,k0]=1;u[1,k1]=1;q=np.repeat(q[:1],2,axis=0)
      gap=u@A[i,:,0]-q@B[j,:,0];sg=1. if gap.mean()>=0 else -1.;old=sg*gap
      for x,y,z in zip(u,q,old):add(np.r_[L[i],M[j]],-sg*np.r_[x,-y],z-min(z,.001));count+=1
  print(a,b,'constraints',count,flush=True)
 for a,b,c in [(1121,828,894),(1131,960,1026)]:
  constraints(a,b);constraints(a,c);constraints(b,c);constraints(a,a,True)
 # Preserve each triangle's orientation and bound changes of the actual area vector.
 for pa in [1121,1131,828,960]:
  v=V[pa];L=lookup[pa];f=F[pa];
  for t in f[np.any(L[f]>=0,axis=1)]:
   P=v[t];N=np.cross(P[1]-P[0],P[2]-P[0]);nrm=np.linalg.norm(N);co=[]
   for j in range(3):
    Q=P.copy();Q[j,0]+=1;co.append((np.cross(Q[1]-Q[0],Q[2]-Q[0])-N)/nrm)
   co=np.array(co);add(L[t],-(co@N)/nrm,.65)
   # conservative derivative bound, allows broad smooth depth warp but not abrupt folds
   for i in [1,2]:add(L[t],co[:,i],.7);add(L[t],-co[:,i],.7)
  e=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
  for i,j in e:
   if L[i]<0 and L[j]<0:continue
   # Avoid discontinuous changes in the depth deformation.
   lim=max(.018,float(np.linalg.norm(v[i,1:]-v[j,1:]))*.6);add(L[[i,j]],np.array([1.,-1.]),lim);add(L[[i,j]],np.array([-1.,1.]),lim)
 A=coo_matrix((values,(rows,cols)),shape=(len(rhs),len(target))).tocsr();print('solve',A.shape,A.nnz,flush=True);res=linprog(np.ones(len(target)),A_ub=A,b_ub=rhs,bounds=[(float(x),0) for x in target],method='highs');assert res.success,res.message
 print('target/actual',target.min(),res.x.min(),res.x.sum()/target.sum(),flush=True);ov={}
 for pa in V:
  v=g.a(pa);L=lookup[pa];v[L>=0,0]+=res.x[L[L>=0]]/1000;ov[pa]=v
 return ov

def save(g,ov,dst):
 for pa,d in ov.items():
  v=g.a(pa);pr=next(p for m,p,w,f in g.prim() if p['attributes']['POSITION']==pa);f=np.concatenate([f for m,p,w,f in g.prim() if p['attributes']['POSITION']==pa]);
  if np.array_equal(d,v):continue
  N=g.a(pr['attributes']['NORMAL']);changed=np.any(d!=v,1);affected=np.unique(f[np.any(changed[f],axis=1)]);affected=affected[affected<1840] if pa in [1121,1131] else affected;N[affected]+=normals(d,f)[affected]-normals(v,f)[affected];N[affected]/=np.maximum(np.linalg.norm(N[affected],axis=1,keepdims=True),1e-20);g.put(pa,d);g.put(pr['attributes']['NORMAL'],N);n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);nn=np.cross(d[f[:,1]]-d[f[:,0]],d[f[:,2]]-d[f[:,0]]);print(pa,changed.sum(),((n*nn).sum(1)<=0).sum(),np.max(np.linalg.norm(d-v,axis=1)),flush=True)
 g.save(dst)
def finish(src,solved,dst):
 a=G(src);b=G(solved);oldip=[];newip=[];report={}
 for mi in [1,2]:
  p=a.g['meshes'][mi]['primitives'][0];pa=p['attributes']['POSITION'];f=a.a(p['indices']).reshape(-1,3);v=a.a(pa);w=b.a(pa);oldip.append(LinearTriInterpolator(Triangulation(v[:,1],v[:,2],f),v[:,0]));newip.append(LinearTriInterpolator(Triangulation(w[:,1],w[:,2],f),w[:,0]))
 def dep(ips,q,mi):return np.maximum(np.asarray(ips[mi-1](q[:,1],q[:,2]).filled(np.nan)),np.asarray(ips[2-mi](-q[:,1],q[:,2]).filled(np.nan)))
 for mi in [1,2]:
  p=a.g['meshes'][mi]['primitives'][1];pa=p['attributes']['POSITION'];v=a.a(pa);F=a.a(p['indices']).reshape(-1,3);N=a.a(p['attributes']['NORMAL']);assert np.array_equal(v,b.a(pa));off=v[:,0]-dep(newip,v,mi);assert np.isfinite(off).all() and off.min()>0;mins=[];changed=0
  n=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]])
  for t in p['targets']:
   D=a.a(t['POSITION']);T=v+D;delta=dep(newip,T,mi)-dep(oldip,T,mi);assert np.isfinite(delta).all();U=T.copy();U[:,0]+=delta;mins.append(float(np.min(U[:,0]-dep(newip,U,mi))));assert mins[-1]>0;nn=np.cross(U[F[:,1]]-U[F[:,0]],U[F[:,2]]-U[F[:,0]]);assert np.all((n*nn).sum(1)>0) and np.all(np.linalg.norm(nn,axis=1)>1e-12)
   if not np.array_equal(U,T):
    D2=D.copy();D2[:,0]+=U[:,0]-T[:,0];b.put(t['POSITION'],D2);oldN=a.a(t['NORMAL']);nnn=N+oldN+normals(U,F)-normals(T,F);nnn/=np.maximum(np.linalg.norm(nnn,axis=1,keepdims=True),1e-20);b.put(t['NORMAL'],nnn-N);changed+=1
  report[str(mi)]={'neutral_clearance':float(off.min()),'morph_clearance_min':min(mins),'targets':len(mins),'changed':changed}
  sc=b.g['meshes'][mi]['primitives'][0];S=b.a(sc['attributes']['POSITION'])[b.a(sc['indices']).reshape(-1,3)].astype(float);I=v[F].astype(float);assert hits(S,I,S.min(1),S.max(1),I.min(1),I.max(1))==0
 b.g['asset']['extras']['stage01Working']='Unapproved: shared bilateral constrained depth reconstruction of side-visible outer eyelid and sclera, preserves neutral iris and socket seam; strict static crossings checked; reference appearance incomplete.';b.save(dst);print('morphs',report);return report

def run_side_depth_stage01(src,dst):
 import tempfile
 g=G(src);assert g.sha=='00391f261236a4130abd9d2c0b88948a8dc641b7e1dca829087b921152490382'
 # Preserve the exact pre-stage input even when the pipeline uses the same output path.
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'intermediate.glb';ov=solve(g,.0007);save(g,ov,p);finish(src,p,dst)
run_side_depth_stage01(dst,dst)

# Stage 01 continuation: uncollapse the two inner wall UV strips, preserve geometry.
# Uses the preceding G reader and existing GLB buffer order; no new images or faces.
from shapely.geometry import Polygon
from shapely.strtree import STRtree
from scipy.ndimage import distance_transform_edt
from PIL import Image
import io, hashlib
from numba import njit

def wall_uvcheck(u,f):
 T=u[f].astype(float);A=T[:,1]-T[:,0];B=T[:,2]-T[:,0];area=A[:,0]*B[:,1]-A[:,1]*B[:,0];polys=[Polygon(t) for t in T];tree=STRtree(polys);overlap=0
 for i,p in enumerate(polys):
  if p.area<1e-14:continue
  for j in tree.query(p,predicate='intersects'):
   if j>i and p.intersection(polys[j]).area>1e-12:overlap+=1
 return {'zero_area':int((abs(area)<1e-12).sum()),'positive':int((area>1e-12).sum()),'negative':int((area<-1e-12).sum()),'positive_area_overlaps':overlap,'min_nonzero_abs_double_area':float(np.min(abs(area[abs(area)>=1e-12])))}

@njit
def wall_uvbake(U,oldU,F,T,output,mask):
 h,w=T.shape[:2]
 for a,b,c in F:
  x0,y0=U[a,0]*w,U[a,1]*h;x1,y1=U[b,0]*w,U[b,1]*h;x2,y2=U[c,0]*w,U[c,1]*h;d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(d)<1e-10:continue
  for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(h-1,int(np.ceil(max(y0,y1,y2))))+1):
   for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(w-1,int(np.ceil(max(x0,x1,x2))))+1):
    u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;v=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-v
    if min(u,v,t)<-1e-7:continue
    z=u*oldU[a]+v*oldU[b]+t*oldU[c];xx=int(z[0]*w)%w;yy=int(z[1]*h)%h;output[y,x]=T[yy,xx];mask[y,x]=1

def repair_wall_uv_stage01(src,dst):
 g=G(src);assert g.sha=='addb8169725d0f2fd8a40b6737adfcee6a49fe9587f4f5f2344fbfdd7556dfe5';repl={};stats=[]
 for s,pa in enumerate([1121,1131]):
  prs=[(p,v,f,g.a(p['attributes']['TEXCOORD_0'])) for m,p,v,f in g.prim() if p['attributes']['POSITION']==pa];p,v,_,u=prs[0];f=np.concatenate([x[2] for x in prs]);v0=u[:160].copy();assert np.array_equal(v0,u[160:320]) and np.array_equal(v0,u[320:480]);c=v0.mean(0);d=u.copy();d[:160]=c+(v0-c)*.88;d[160:320]=c+(v0-c)*.94
  before=wall_uvcheck(u,f);after=wall_uvcheck(d,f);assert after['zero_area']==after['positive']==after['positive_area_overlaps']==0,after
  wall=f[np.any(f<320,axis=1)];assert len(wall)==640;ii=37+s;tex=np.asarray(Image.open(io.BytesIO(g.image(ii))).convert('RGB'));new=tex.copy();mask=np.zeros(tex.shape[:2],np.uint8);wall_uvbake(d,u,wall,tex,new,mask)
  other=np.zeros_like(mask);scratch=tex.copy();rest=f[~np.any(f<320,axis=1)];wall_uvbake(u,u,rest,tex,scratch,other);assert not np.any((mask>0)&(other>0));dist,ix=distance_transform_edt(mask==0,return_indices=True);padding=(mask==0)&(other==0)&(dist<=1);new[padding]=new[ix[0][padding],ix[1][padding]];changed=np.any(new!=tex,axis=2);assert not np.any(changed&(other>0));bio=io.BytesIO();Image.fromarray(new).save(bio,format='PNG',compress_level=6);repl[ii]=bio.getvalue()
  ai=p['attributes']['TEXCOORD_0'];acc=g.g['accessors'][ai];view=g.g['bufferViews'][acc['bufferView']];d=np.ascontiguousarray(d,dtype=g.a(ai).dtype);o=view.get('byteOffset',0)+acc.get('byteOffset',0);g.b[o:o+d.nbytes]=d.tobytes()
  if 'min' in acc:acc['min']=d.min(0).tolist()
  if 'max' in acc:acc['max']=d.max(0).tolist()
  stats.append({'position_accessor':pa,'uv_accessor':ai,'before':before,'after':after,'changed_uv_vertices':int(np.any(d!=u,axis=1).sum()),'wall_triangles':len(wall),'wall_uv_texels':int(mask.sum()),'changed_texture_pixels':int(changed.sum()),'changed_outer_texels':0,'image':ii})
 g.g['asset']['extras']['stage01Working']='Unapproved: inner-wall UV uncollapsed into two annular strips; geometry and outer UV preserved; original wall colors rebaked into previously unused atlas area; appearance unresolved.'
 g.save(dst,repl)
 print(json.dumps(stats,indent=2));return stats
repair_wall_uv_stage01(dst,dst)

# Stage01: reconstruct folded outer transition on the fixed inner and face boundaries.
# Direct unit-normal objective; no UV, material, topology, or body edits.
def rebuild_folded_transition_stage01(src,dst):
 import numpy as np,struct,json,hashlib
 from pathlib import Path
 from collections import defaultdict
 from scipy.interpolate import RBFInterpolator
 from scipy.optimize import least_squares
 from scipy.sparse import lil_matrix
 raw=Path(src).read_bytes()
 assert hashlib.sha256(raw).hexdigest()=='fdab732fd5fe079a560d3c8c83efd65a5edfb7881a6986baee08433dddab1fcd'
 n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
 def a(i):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']]
  return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
 def put(i,z):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];z=np.ascontiguousarray(z,dtype=a(i).dtype);assert z.shape==a(i).shape
  o=v.get('byteOffset',0)+x.get('byteOffset',0);b[o:o+z.nbytes]=z.tobytes()
  if 'min' in x:x['min']=z.min(0).tolist()
  if 'max' in x:x['max']=z.max(0).tolist()
 def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
 def geom(v,f):
  n=np.zeros_like(v);c=cross(v,f)
  for j in range(3):np.add.at(n,f[:,j],c)
  return unit(n)
 def emap(f):
  d=defaultdict(list)
  for i,t in enumerate(f):
   for x,y in zip(t,np.roll(t,-1)):d[tuple(sorted((int(x),int(y))))].append(i)
  return d
 bp=g['meshes'][0]['primitives'][0];bv=a(303)
 for t in bp['targets'][:2]:bv+=a(t['POSITION'])
 bf=a(bp['indices']).reshape(-1,3);bn=unit(cross(bv,bf));keys=np.round(bv,7);be=defaultdict(list)
 for i,t in enumerate(bf):
  for x,y in zip(t,np.roll(t,-1)):be[tuple(sorted((tuple(keys[x]),tuple(keys[y]))))].append(i)
 for pa,weight in [(1121,2),(1131,4)]:
  m=next(m for m in g['meshes'][0]['extras']['workingQuadTopology']['patches'] if m['position_accessor']==pa)
  prs=[pr for pr in g['meshes'][0]['primitives'] if pr['attributes']['POSITION']==pa];v=a(pa);f=np.concatenate([a(q['indices']).reshape(-1,3) for q in prs]);na=prs[0]['attributes']['NORMAL'];N=a(na)
  for t in prs[0]['targets'][:2]:v+=a(t['POSITION']);N+=a(t['NORMAL'])
  static=v.copy();v=v.astype(float)*1000;free=np.arange(1440,1840);lookup=np.full(len(v),-1);lookup[free]=np.arange(len(free));fixed=np.r_[np.arange(1280,1440),np.arange(1840,len(v))]
  r=RBFInterpolator(v[fixed,1:],v[fixed,0],smoothing=0,kernel='thin_plate_spline');target=r(v[free,1:])
  em=emap(f);mp=dict(zip(m['patch_boundary_vertex_indices'],m['face_boundary_vertex_indices']));pairs=[];seams=[];bodyids=[]
  for e,ii in em.items():
   if len(ii)==2 and np.any(lookup[f[ii]]>=0):pairs.append(ii)
   if len(ii)==1 and all(i in mp for i in e):
    j=be[tuple(sorted(tuple(keys[mp[i]]) for i in e))][0];seams.append(ii[0]);bodyids.append(j)
  pairs=np.array(pairs);seams=np.array(seams);bodyids=np.array(bodyids)
  def res(x):
   d=v.copy();d[free,0]=x;ng=unit(cross(d,f));return np.r_[(ng[pairs[:,0]]-ng[pairs[:,1]]).ravel(),weight*(ng[seams]-bn[bodyids]).ravel(),.12*(x-target),.07*(x-v[free,0])]
  sp=lil_matrix((3*len(pairs)+3*len(seams)+2*len(free),len(free)),dtype=np.int8)
  for i,ii in enumerate(pairs):
   ids=np.unique(lookup[f[ii]]);ids=ids[ids>=0];sp[3*i:3*i+3,ids]=1
  o=3*len(pairs)
  for i,j in enumerate(seams):
   ids=lookup[f[j]];ids=ids[ids>=0];sp[o+3*i:o+3*i+3,ids]=1
  o+=3*len(seams)
  for i in range(len(free)):sp[o+i,i]=1;sp[o+len(free)+i,i]=1
  x0=v[free,0];sol=least_squares(res,x0,jac_sparsity=sp.tocsr(),bounds=(x0-1.6,x0+1.6),max_nfev=120,ftol=1e-5,gtol=1e-5)
  d=v.copy();d[free,0]=sol.x;d=(d/1000).astype(np.float32);n0=cross(static,f);n1=cross(d,f)
  assert np.all(np.linalg.norm(n1,axis=1)>1e-12) and not np.any(n0[:,0]*n1[:,0]<0)
  changed=np.any(d!=static,axis=1);assert np.all(np.where(changed)[0]<1840) and not changed[:1440].any()
  affected=np.unique(f[np.any(changed[f],axis=1)]);affected=affected[affected<1840]
  # The retained interior has zero static morph deltas; preserve the actual seam attributes.
  for t in prs[0]['targets'][:2]:
   assert not np.any(a(t['POSITION'])[free]) and not np.any(a(t['NORMAL'])[affected])
  base=a(pa);base[free]=d[free];normal=a(na);normal[affected]=geom(d,f)[affected];put(pa,base);put(na,normal)
 g['asset']['extras']['stage01Working']='Unapproved: fixed boundary outer transition reconstructed using unit-normal continuity; pre-existing severe folds corrected, reference appearance and full engine validation incomplete.'
 j=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4)
 Path(dst).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bb))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(bb),0x004e4942)+bb)
 return hashlib.sha256(Path(dst).read_bytes()).hexdigest()
rebuild_folded_transition_stage01(dst,dst)

# Rounded inner wall cross-section, with fixed contact ring and protected canthi.
# Local standalone processing replayed twice with identical output hash.
def round_inner_wall_stage01(src,dst):
 import numpy as np,struct,json,hashlib
 from pathlib import Path
 from matplotlib.tri import Triangulation,LinearTriInterpolator
 raw=Path(src).read_bytes()
 assert hashlib.sha256(raw).hexdigest()=='843966d61b350eac723f38041b50bf273d203aee2606cb1fcb58b3288d0692b1'
 n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
 def a(i):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']]
  return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
 def put(i,z):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];z=np.ascontiguousarray(z,dtype=a(i).dtype);assert z.shape==a(i).shape;o=v.get('byteOffset',0)+x.get('byteOffset',0);b[o:o+z.nbytes]=z.tobytes()
  if 'min' in x:x['min']=z.min(0).tolist()
  if 'max' in x:x['max']=z.max(0).tolist()
 def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-30)
 def normal(v,f):
  n=np.zeros_like(v);c=cross(v,f)
  for j in range(3):np.add.at(n,f[:,j],c)
  return unit(n)
 for mi,pa in [(1,1121),(2,1131)]:
  prs=[p for p in g['meshes'][0]['primitives'] if p['attributes']['POSITION']==pa];p=prs[0];f=np.concatenate([a(p['indices']).reshape(-1,3).astype(np.int32) for p in prs])
  v=a(pa);d=v.copy();V=v[:1760].reshape(11,160,3).astype(float);D=d[:1760].reshape(11,160,3);ips=[]
  for eye in g['meshes'][mi]['primitives']:
   q=a(eye['attributes']['POSITION']);ff=a(eye['indices']).reshape(-1,3);ips.append(LinearTriInterpolator(Triangulation(q[:,1],q[:,2],ff),q[:,0]))
  start=V[0];end=V[5];T=end-start;tan0=np.c_[np.maximum(T[:,0],.0004),np.zeros((160,2))];tan1=V[6]-V[5];tan1*=np.linalg.norm(T,axis=1,keepdims=True)/np.maximum(np.linalg.norm(tan1,axis=1,keepdims=True),1e-10);tan1*=.8
  length=np.linalg.norm(np.diff(V[:6],axis=0),axis=2);par=np.vstack([np.zeros(160),np.cumsum(length,axis=0)]);par/=par[-1]
  for k in range(1,5):
   t=par[k,:,None];D[k]=(2*t**3-3*t**2+1)*start+(t**3-2*t**2+t)*tan0+(-2*t**3+3*t**2)*end+(t**3-t**2)*tan1
  for k in range(1,5):
   q=D[k];surface=np.fmax(*[np.asarray(ip(q[:,1],q[:,2]).filled(np.nan)) for ip in ips]);q[:,0]=np.maximum(q[:,0],np.nan_to_num(surface,nan=-1)+.00003)
  j=np.arange(160);dist=np.minimum.reduce([j,160-j,abs(j-80)]);w=np.clip((dist-5)/12,0,1);w=w*w*(3-2*w);D[1:5]=V[1:5]+w[None,:,None]*(D[1:5]-V[1:5])
  vv=v.copy();dd=d.copy()
  for t in p['targets'][:2]:vv+=a(t['POSITION']);dd+=a(t['POSITION'])
  n0=cross(vv,f);n1=cross(dd,f);assert np.all((n0*n1).sum(1)>0) and np.all(np.linalg.norm(n1,axis=1)>1e-12)
  changed=np.any(dd!=vv,1);affected=np.unique(f[np.any(changed[f],axis=1)]);affected=affected[affected<1840];na=p['attributes']['NORMAL'];N=a(na);N[affected]=unit(N[affected]+normal(dd,f)[affected]-normal(vv,f)[affected]);put(pa,d);put(na,N)
 g['asset']['extras']['stage01Working']='Unapproved: rounded inner-wall cross section, fixed contact rim and canthi, retained outer seam and UV; reference appearance incomplete.'
 j=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4)
 Path(dst).write_bytes(struct.pack('<4sII',b'glTF',2,len(j)+len(bb)+28)+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(bb),0x004e4942)+bb)
 return hashlib.sha256(Path(dst).read_bytes()).hexdigest()
round_inner_wall_stage01(dst,dst)

# Reconstruct local canthus transitions in 3D; fixed contact and outer seam.
# Replay: OPENBLAS_NUM_THREADS=1, NumPy 2.3.5, SciPy 1.17.0.
def reconstruct_canthi_stage01(src,dst):
 import numpy as np,struct,json,hashlib
 from pathlib import Path
 from collections import defaultdict
 from scipy.optimize import least_squares
 from scipy.sparse import lil_matrix
 raw=Path(src).read_bytes()
 assert hashlib.sha256(raw).hexdigest()=='49f70b780585edb17bb4b53806440eb247f6b6e47288a3bf457553e159b32456'
 n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
 def a(i):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']]
  return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
 def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-30)
 def put(i,x):
  t=g['accessors'][i];w=g['bufferViews'][t['bufferView']];x=np.ascontiguousarray(x,dtype=a(i).dtype);o=w.get('byteOffset',0)+t.get('byteOffset',0);assert x.shape==a(i).shape;b[o:o+x.nbytes]=x.tobytes()
  if 'min'in t:t['min']=x.min(0).tolist()
  if 'max'in t:t['max']=x.max(0).tolist()
 def normals(v,f):
  n=np.zeros_like(v);c=cross(v,f)
  for j in range(3):np.add.at(n,f[:,j],c)
  return unit(n)
 for side,pa in enumerate([1121,1131]):
  prs=[p for p in g['meshes'][0]['primitives'] if p['attributes']['POSITION']==pa];f=np.concatenate([a(p['indices']).reshape(-1,3) for p in prs]);v=a(pa).astype(float)*1000;ed=defaultdict(list)
  for i,t in enumerate(f):
   for x,y in zip(t,np.roll(t,-1)):ed[tuple(sorted([x,y]))].append(i)
  pairs=np.array([ix for ix in ed.values() if len(ix)==2]);j=np.arange(160);dist=np.minimum.reduce([j,160-j,abs(j-80)]) if side else abs(j-80);free=np.array([r*160+k for r in range(2,9) for k in range(160) if dist[k]<=7]);L=np.full(len(v),-1);L[free]=np.arange(len(free));pp=pairs[np.any(L[f[pairs]]>=0,axis=(1,2))];ff=f[np.any(L[f]>=0,axis=1)];n0=unit(cross(v,ff));area0=np.linalg.norm(cross(v,ff),axis=1);x0=v[free].ravel()
  def res(x):
   d=v.copy();d[free]=x.reshape(-1,3);n=unit(cross(d,f));c=cross(d,ff);l=np.linalg.norm(c,axis=1);dot=(unit(c)*n0).sum(1);return np.r_[(n[pp[:,0]]-n[pp[:,1]]).ravel(),2*np.minimum(dot-.1,0),2*np.minimum(l/area0-.3,0),.5*(x-x0)]
  sp=lil_matrix((3*len(pp)+2*len(ff)+len(x0),len(x0)),dtype=np.int8)
  for i,p in enumerate(pp):
   ids=np.unique(L[f[p]]);ids=ids[ids>=0];sp[3*i:3*i+3,(ids[:,None]*3+np.arange(3)).ravel()]=1
  o=3*len(pp)
  for i,t in enumerate(ff):
   ids=L[t];ids=ids[ids>=0];ix=(ids[:,None]*3+np.arange(3)).ravel();sp[o+i,ix]=1;sp[o+len(ff)+i,ix]=1
  o+=2*len(ff)
  for i in range(len(x0)):sp[o+i,i]=1
  sol=least_squares(res,x0,jac_sparsity=sp.tocsr(),bounds=(x0-.5,x0+.5),max_nfev=80,ftol=1e-5);d=v.copy();d[free]=sol.x.reshape(-1,3);d=(d/1000).astype(np.float32);v=a(pa);change=np.any(v!=d,axis=1);ix=np.unique(f[np.any(change[f],axis=1)]);na=prs[0]['attributes']['NORMAL'];N=a(na);N[ix]=unit(N[ix]+normals(d,f)[ix]-normals(v,f)[ix]);put(pa,d);put(na,N)
 g['asset']['extras']['stage01Working']='Unapproved: three-dimensional canthus transition reconstruction, fixed contact and outer boundaries; reference appearance incomplete.'
 j=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4);Path(dst).write_bytes(struct.pack('<4sII',b'glTF',2,len(j)+len(bb)+28)+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(bb),0x004e4942)+bb)
 return hashlib.sha256(Path(dst).read_bytes()).hexdigest()
reconstruct_canthi_stage01(dst,dst)

# Stage 01: constrained height-dependent side sections.
# Input: exact prior canthus candidate.
def rebuild_side_sections_stage01(src,dst):
 import hashlib
 import numpy as np,struct,json
 from pathlib import Path
 from collections import defaultdict
 raw=Path(src).read_bytes(); n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
 def a(i):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']];return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
 def cross(v,f):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-30)

 from numba import njit
 from PIL import Image
 import io
 pr=[]
 for mi in range(3):
  for p in g["meshes"][mi]["primitives"]:
   v=a(p["attributes"]["POSITION"]); f=a(p["indices"]).reshape(-1,3).astype(np.int32); uv=a(p["attributes"]["TEXCOORD_0"])
   if mi==0:
    for t in p.get("targets",[])[:2]:v+=a(t["POSITION"])
   pr.append((mi,p,v,f,uv))
 @njit
 def raster(v,uv,f,tex,mat,depth,im,ids):
  H,W=depth.shape;th,tw=tex.shape[:2]
  for i in range(len(f)):
   a,b,c=f[i];x0,y0,z0=v[a];x1,y1,z1=v[b];x2,y2,z2=v[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10 or (mat not in (26,28,30) and d>=0):continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-6:continue
     z=u*z0+w*z1+t*z2
     if z<=depth[y,x]:continue
     depth[y,x]=z;ids[y,x]=mat;tx=int((u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw)%tw;ty=int((u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th)%th;im[y,x]=tex[ty,tx]
 tex={}
 for mi,p,v,f,uv in pr:
  m=p['material'];pbr=g['materials'][m]['pbrMetallicRoughness'];t=pbr.get('baseColorTexture');factor=np.array(pbr.get('baseColorFactor',[1,1,1,1])[:3]);
  if t:
   i=g['textures'][t['index']]['source'];view=g['bufferViews'][g['images'][i]['bufferView']];o=view.get('byteOffset',0);tex[m]=np.ascontiguousarray(np.asarray(Image.open(io.BytesIO(bytes(b[o:o+view['byteLength']]))).convert('RGB')))
  else:tex[m]=np.uint8((factor*255).reshape(1,1,3))
 def render(angle,size=960):
  t=np.deg2rad(angle);c,s=np.cos(t),np.sin(t);depth=np.full((size,size),-1e9,np.float32);im=np.full((size,size,3),240,np.uint8);ids=np.full((size,size),-1,np.int16);sc=6000*size/960
  for mi,p,v,f,uv in pr:
   q=np.empty_like(v);q[:,0]=(v[:,1]*c-v[:,0]*s)*sc+size/2;q[:,1]=(.425-v[:,2])*sc+size/2;q[:,2]=v[:,0]*c+v[:,1]*s;raster(q,uv,f,tex[p['material']],p['material'],depth,im,ids)
  return im,ids


 from scipy.interpolate import PchipInterpolator
 from scipy.ndimage import binary_fill_holes
 from shapely.geometry import Polygon
 from shapely import points,distance,contains_xy
 # independent manual outline landmarks in registered side views, screen coordinates
 Y=np.array([565,570,575,580,585,590,595,600,605,610,615,620,625],float)
 # left-facing side converted into right-facing coordinate system
 reflo=np.array([[603,601,600,601,601,603,604,606,608,611,614,618,621],[599,597,596,596,597,599,600,602,604,607,611,616,621]],float)
 refhi=np.array([[639,639,638,638,637,635,634,632,630,628,626,624,623],[638,637,636,635,634,632,631,629,628,626,625,623,622]],float)
 oldlo=[];oldhi=[]
 for ang in [-90,90]:
  im,ids=render(ang);l=[];h=[]
  for y in Y.astype(int):
   x=np.where(np.isin(ids[y],[26,28,30]))[0];x=x if ang==-90 else 959-x;l.append(x.min());h.append(x.max())
  oldlo.append(l);oldhi.append(h)
 oldlo=np.array(oldlo);oldhi=np.array(oldhi);ol=oldlo.mean(0);oh=oldhi.mean(0);rl=reflo.mean(0);rh=refhi.mean(0)
 # cross section target: monotone map of depth, shared across both eyes; whole section not local Gaussian displacement.
 ys=np.r_[525,550,Y,635,655];aa=np.r_[1,1,(rh-rl)/(oh-ol),1,1];bb=np.r_[0,0,(rh+rl)/2-(oh+ol)/2,0,0];cc=np.r_[np.repeat((oh[0]+ol[0])/2,2),(oh+ol)/2,np.repeat((oh[-1]+ol[-1])/2,2)]
 scale=PchipInterpolator(ys,aa);shift=PchipInterpolator(ys,bb);center=PchipInterpolator(ys,cc)
 pol=[]
 for m in g['meshes'][0]['extras']['workingQuadTopology']['patches']:
  q=a(m['position_accessor'])[m['patch_boundary_vertex_indices']];q[:,1]=abs(q[:,1]);pol.append(Polygon(q[:,1:]))
 def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
 def transform(v,blend):
  d=v.copy();q=v[:,1:].copy();q[:,0]=abs(q[:,0]);p=points(q);dist=np.min([np.where(contains_xy(s,q[:,0],q[:,1]),distance(p,s.boundary),0) for s in pol],axis=0);weight=smooth(dist/.0015);y=np.clip(480+(.425-v[:,2])*6000,525,655);x=480+v[:,0]*6000;dx=(scale(y)-1)*(x-center(y))+shift(y);d[:,0]+=blend*weight*dx/6000;return d

 goal={}
 for mi,p,v,faces,uv in pr:
  pa=p["attributes"]["POSITION"]
  if pa not in [1121,1131,828,960,894,1026]:continue
  d=transform(v,.6)
  if pa in [1121,1131]:d[1840:]=v[1840:]
  goal[str(pa)]=d

 from scipy.spatial import cKDTree
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 from shapely import polygons
 from shapely.geometry import LineString,Point
 from shapely.strtree import STRtree
 from scipy.ndimage import binary_fill_holes
 V={};F={};L={};target=[];ids=[1121,1131,960,828,1026,894]
 for pa in ids:
  v=next(v for m,p,v,f,u in pr if p['attributes']['POSITION']==pa);V[pa]=v.astype(float)*1000;F[pa]=np.concatenate([f for m,p,v,f,u in pr if p['attributes']['POSITION']==pa]);t=(goal[str(pa)][:,0]-v[:,0])*1000;ix=np.where(abs(t)>1e-7)[0];l=np.full(len(v),-1,int)
  if pa in [828,894]:
   q=v.copy();q[:,1]*=-1;other=960 if pa==828 else 1026;dist,near=cKDTree(V[other]/1000).query(q);assert dist.max()<1e-7;l=L[other][near]
  else:l[ix]=np.arange(len(target),len(target)+len(ix));target.extend(t[ix])
  L[pa]=l
 T=np.array(target);rows=[];cols=[];vals=[];rhs=[]
 def add(ids,co,lim):
  m=(ids>=0)&(abs(co)>1e-12);ids=ids[m];co=co[m]
  if not len(ids):return
  rows.extend([len(rhs)]*len(ids));cols.extend(ids);vals.extend(co);rhs.append(max(0,float(lim)))
 def prep(pa):
  t=V[pa][F[pa]];p=polygons(t[:,:,1:]);M=np.concatenate([t[:,:,1:].transpose(0,2,1),np.ones((len(t),1,3))],1);ok=abs(np.linalg.det(M))>1e-10;inv=np.zeros_like(M);inv[ok]=np.linalg.inv(M[ok]);return t,p,inv,ok
 D={pa:prep(pa) for pa in ids}
 def constraints(a,b,selftest=False):
  A,AP,AI,AO=D[a];B,BP,BI,BO=D[b];tree=STRtree(BP);f=F[a];k=F[b];l=L[a][f];m=L[b][k];ca=np.any(l>=0,1);cb=np.any(m>=0,1);start=len(rhs)
  for i in np.where(AO)[0]:
   for j in tree.query(AP[i],predicate='intersects'):
    if (selftest and (j<=i or np.intersect1d(f[i],k[j]).size)) or not BO[j] or not (ca[i] or cb[j]):continue
    inter=AP[i].intersection(BP[j]);
    if inter.is_empty or inter.geom_type!='Polygon' or inter.area<1e-10:continue
    pts=np.array(inter.exterior.coords)[:-1];H=np.c_[pts,np.ones(len(pts))];u=H@AI[i].T;w=H@BI[j].T;gap=u@A[i,:,0]-w@B[j,:,0];sg=1 if gap.mean()>=0 else -1
    for x,y,z in zip(u,w,sg*gap):
     add(np.r_[l[i],m[j]],-sg*np.r_[x,-y],z-min(z,0.00002))
     if a in [1121,1131] and b in [828,960,894,1026] and np.min(f[i])<160 and z<.25:
      add(np.r_[l[i],m[j]],sg*np.r_[x,-y],.002)
  for i in np.where(~AO)[0]:
   for e0,e1 in [(0,1),(1,2),(2,0)]:
    p0=A[i,e0,1:];p1=A[i,e1,1:];vec=p1-p0;ln=vec@vec;line=LineString([p0,p1]) if ln>1e-18 else Point(p0)
    for j in tree.query(line,predicate='intersects'):
     if not BO[j] or not (ca[i] or cb[j]) or (selftest and np.intersect1d(f[i],k[j]).size):continue
     inter=line.intersection(BP[j]);
     if inter.is_empty or inter.geom_type not in ['Point','LineString']:continue
     pts=np.array(inter.coords);q=np.c_[pts,np.ones(len(pts))]@BI[j].T
     if ln>1e-18:
      t=np.clip((pts-p0)@vec/ln,0,1);u=np.zeros((len(t),3));u[:,e0]=1-t;u[:,e1]=t
     else:
      u=np.zeros((2,3));u[0,e0]=1;u[1,e1]=1;q=np.repeat(q[:1],2,0)
     gap=u@A[i,:,0]-q@B[j,:,0];sg=1 if gap.mean()>=0 else -1
     for x,y,z in zip(u,q,sg*gap):add(np.r_[l[i],m[j]],-sg*np.r_[x,-y],z-min(z,0.00002))
  print(a,b,len(rhs)-start,flush=True)
 for pa0,pb0,pc0 in [(1121,828,894),(1131,960,1026)]:
  constraints(pa0,pb0);constraints(pa0,pc0);constraints(pb0,pc0);constraints(pa0,pa0,True)
 for pa in ids:
  v=V[pa];f=F[pa];l=L[pa]
  for t in f[np.any(l[f]>=0,axis=1)]:
   P=v[t];n=np.cross(P[1]-P[0],P[2]-P[0]);length=np.linalg.norm(n);co=[]
   for j in range(3):
    q=P.copy();q[j,0]+=1;co.append((np.cross(q[1]-q[0],q[2]-q[0])-n)/length)
   co=np.array(co);add(l[t],-(co@n)/length,.4)
   for j in [1,2]:add(l[t],co[:,j],.38);add(l[t],-co[:,j],.38)
  e=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0)
  for i,j in e:
   if l[i]<0 and l[j]<0:continue
   lim=max(.005,np.linalg.norm(v[i,1:]-v[j,1:])*.6);add(l[[i,j]],np.array([1.,-1.]),lim);add(l[[i,j]],np.array([-1.,1.]),lim)
 for pa in [1121,1131]:
  f=F[pa];v=V[pa];n=unit(cross(v,f));ed=defaultdict(list)
  for k,t in enumerate(f):
   for i,j in zip(t,np.roll(t,-1)):ed[tuple(sorted((int(i),int(j))))].append(k)
  for p in ed.values():
   if len(p)==2 and n[p[0]]@n[p[1]]<np.cos(np.deg2rad(75)):
    for idx in np.unique(L[pa][f[p]]):
     if idx>=0:add(np.array([idx]),np.array([1.]),0);add(np.array([idx]),np.array([-1.]),0)
 A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),len(T))).tocsr();print(A.shape,A.nnz,flush=True)
 res=linprog(-np.sign(T),A_ub=A,b_ub=rhs,bounds=[(min(x,0.),max(x,0.)) for x in T],method='highs');assert res.success,res.message;print('retained',np.abs(res.x).sum()/np.abs(T).sum(),flush=True)
 ov={}
 for pa in ids:
  v=(V[pa]/1000).astype(np.float32);l=L[pa];v[l>=0,0]+=res.x[l[l>=0]]/1000;ov[pa]=v

 from matplotlib.tri import Triangulation,LinearTriInterpolator
 from scipy.spatial import cKDTree
 assert hashlib.sha256(raw).hexdigest()=='2bdbc736429adacbe15b550898f4ba0860e57702bcb666efdd1d29094182c2b6'
 def write(i,z):
  x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];z=np.ascontiguousarray(z,dtype=a(i).dtype);assert z.shape==a(i).shape;o=v.get('byteOffset',0)+x.get('byteOffset',0);b[o:o+z.nbytes]=z.tobytes()
  if 'min' in x:x['min']=z.reshape(len(z),-1).min(0).tolist()
  if 'max' in x:x['max']=z.reshape(len(z),-1).max(0).tolist()
 def normals(v,f):
  n=np.zeros_like(v);c=cross(v,f)
  for j in range(3):np.add.at(n,f[:,j],c)
  return unit(n)
 # Piecewise actual surfaces, evaluate both mirrored sides to avoid differing triangulation.
 ips=[];olds=[]
 for pa in [828,960]:
  v=a(pa);f=np.concatenate([f for m,p,v,f,u in pr if p['attributes']['POSITION']==pa]);tr=Triangulation(v[:,1],v[:,2],f);olds.append(LinearTriInterpolator(tr,v[:,0]));ips.append(LinearTriInterpolator(tr,ov[pa][:,0]))
 def dep(ips,q,side):return np.maximum(np.asarray(ips[side](q[:,1],q[:,2]).filled(np.nan)),np.asarray(ips[1-side](-q[:,1],q[:,2]).filled(np.nan)))
 report={'morphs':[],'mirror':[],'changed_accessors':[]}
 for pa,d in ov.items():
  m,p,v,f,u=next((m,p,v,f,u) for m,p,v,f,u in pr if p['attributes']['POSITION']==pa);f=np.concatenate([f for m,p,v,f,u in pr if p['attributes']['POSITION']==pa]);base=a(pa);z=base.copy();changed=np.any(v!=d,1);z[changed]=base[changed]+(d[changed]-v[changed]);na=p['attributes']['NORMAL'];N=a(na);ix=np.unique(f[np.any(changed[f],axis=1)]);ix=ix[ix<1840] if m==0 else ix;newN=N.copy();newN[ix]=unit(N[ix]+normals(d,f)[ix]-normals(v,f)[ix]);n=cross(d,f);assert np.all(np.linalg.norm(n,axis=1)>1e-12) and np.all((n*cross(v,f)).sum(1)>0)
  if m in [1,2] and pa in [894,1026]:
   oldoff=v[:,0]-dep(olds,v,m-1);newOff=d[:,0]-dep(ips,d,m-1);assert np.isfinite(newOff).all() and newOff.min()>0,(pa,newOff.min());mn=[];angles=[]
   for t in p['targets']:
    D=a(t['POSITION']);T=v+D;off=T[:,0]-dep(olds,T,m-1);assert np.isfinite(off).all();U=T.copy();U[:,0]=dep(ips,T,m-1)+np.maximum(off+newOff-oldoff,.000002);assert np.isfinite(U).all();nn=cross(U,f);assert np.all(np.linalg.norm(nn,axis=1)>1e-12) and np.all((nn*n).sum(1)>0),(pa,t['POSITION']);mn.append(float(np.min(U[:,0]-dep(ips,U,m-1))));angles.append(float(np.max(np.degrees(np.arccos(np.clip((unit(nn)*unit(n)).sum(1),-1,1))))));TN=unit(newN+a(t['NORMAL'])+normals(U,f)-normals(T,f));write(t['POSITION'],U-z);write(t['NORMAL'],TN-newN);report['changed_accessors']+=[t['POSITION'],t['NORMAL']]
   report['morphs'].append({'pa':pa,'count':len(mn),'neutral_clearance_min':float(newOff.min()),'individual_morph_clearance_min':min(mn),'individual_morph_max_normal_angle':max(angles)})
  write(pa,z);write(na,newN);report['changed_accessors']+=[pa,na]
 for l,r in [(828,960),(894,1026)]:
  q=a(l);q[:,1]*=-1;err=cKDTree(a(r)).query(q)[0].max();report['mirror'].append({'positions':[l,r],'max_error':float(err)});assert err<1e-8
 # Preserve original buffer sizes and metadata (except accessor bounds and stage note).
 g['asset']['extras']['stage01Working']='Unapproved: bilateral height-dependent side section fit; projection-overlap and inner contact constraints, sharp-edge protection; static strict crossings and multi-view background checked; appearance incomplete.'
 j=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4);out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bb))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(bb),0x004e4942)+bb;dest=Path(dst);dest.write_bytes(out);check=dest.read_bytes();assert check==out;report['output_sha256']=hashlib.sha256(check).hexdigest();report['bytes']=len(check);print(json.dumps(report,indent=2),flush=True)
rebuild_side_sections_stage01(dst,dst)

# Radial strip reconstruction: local exact replay verified on pinned source.
def rebuild_radial_section_stage01(src,dst):
 import sys,tempfile
 from pathlib import Path
 with tempfile.TemporaryDirectory() as td:
  intermediate=Path(td)/"opt.glb"
  import numpy as np,json,struct
  from pathlib import Path
  from collections import defaultdict
  raw=Path(src).read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
  def a(i):
   x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']];return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
  def faces(pa):return np.concatenate([a(p['indices']).reshape(-1,3) for m in g['meshes'][:3] for p in m['primitives'] if p['attributes']['POSITION']==pa]).astype(int)
  def normals(v,f):
   n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)
  from scipy.interpolate import PchipInterpolator
  from scipy.ndimage import gaussian_filter1d
  from matplotlib.tri import Triangulation,LinearTriInterpolator
  import hashlib,sys
  assert hashlib.sha256(raw).hexdigest()=='caf848243a381350e714354a3f87a3dc85da8634e23c79bb9753271d1f0cd071'

  def write(i,z):
   x=g['accessors'][i];w=g['bufferViews'][x['bufferView']];z=np.ascontiguousarray(z,dtype=a(i).dtype);o=w.get('byteOffset',0)+x.get('byteOffset',0);assert z.shape==a(i).shape;b[o:o+z.nbytes]=z.tobytes()
   if 'min' in x:x['min']=z.min(0).tolist()
   if 'max' in x:x['max']=z.max(0).tolist()
  def unit(q):return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-30)
  def geom(v,f):
   n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
   for i in range(3):np.add.at(n,f[:,i],c)
   return unit(n)
  def save(path):
   j=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);bb=bytes(b);bb+=b'\0'*((-len(bb))%4);Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,len(j)+len(bb)+28)+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(bb),0x004e4942)+bb)
  def dihedral(v,f):
   n=normals(v,f);ed=defaultdict(list)
   for i,t in enumerate(f):
    for x,y in zip(t,np.roll(t,-1)):ed[tuple(sorted([x,y]))].append(i)
   pairs=np.array([i for i in ed.values() if len(i)==2]);ang=np.degrees(np.arccos(np.clip((n[pairs[:,0]]*n[pairs[:,1]]).sum(1),-1,1)));return [int((ang>60).sum()),int((ang>90).sum()),float(ang.max())]
  from scipy.optimize import least_squares
  from scipy.sparse import lil_matrix
  for pa in [1121,1131]:
   old=a(pa);v=old.astype(float)*1000;f=faces(pa);j=np.arange(160);dist=np.minimum(abs(j-148),160-abs(j-148));free=np.array([r*160+k for r in range(3,10) for k in range(160) if dist[k]<=18]);L=np.full(len(v),-1);L[free]=np.arange(len(free));ed=defaultdict(list)
   for i,t in enumerate(f):
    for x,y in zip(t,np.roll(t,-1)):ed[tuple(sorted([x,y]))].append(i)
   pairs=np.array([i for i in ed.values() if len(i)==2]);pp=pairs[np.any(L[f[pairs]]>=0,axis=(1,2))];ff=f[np.any(L[f]>=0,axis=1)];n0=normals(v,ff);area0=np.linalg.norm(np.cross(v[ff[:,1]]-v[ff[:,0]],v[ff[:,2]]-v[ff[:,0]]),axis=1);x0=v[free].ravel()
   triples=np.array([[(r-1)*160+k,r*160+k,(r+1)*160+k] for r in range(3,10) for k in range(160) if dist[k]<=18]);weight=np.clip((19-dist[free%160])/9,0,1);weight=weight**2*(3-2*weight);rad=np.sin((free//160-2)/8*np.pi);target=v[free].copy();target[:,0]-=.55*weight*rad
   def res(x):
    d=v.copy();d[free]=x.reshape(-1,3);n=normals(d,f);c=np.cross(d[ff[:,1]]-d[ff[:,0]],d[ff[:,2]]-d[ff[:,0]]);l=np.linalg.norm(c,axis=1);dot=(unit(c)*n0).sum(1);t=d[triples];return np.r_[(n[pp[:,0]]-n[pp[:,1]]).ravel(),3*np.minimum(dot-.25,0),2*np.minimum(l/area0-.35,0),.42*(t[:,0]-2*t[:,1]+t[:,2]).ravel(),.75*(d[free]-target).ravel(),.2*(x-x0)]
   sp=lil_matrix((3*len(pp)+2*len(ff)+3*len(triples)+2*len(x0),len(x0)),dtype=np.int8)
   for i,p in enumerate(pp):
    ids=np.unique(L[f[p]]);ids=ids[ids>=0];sp[3*i:3*i+3,(ids[:,None]*3+np.arange(3)).ravel()]=1
   o=3*len(pp)
   for i,t in enumerate(ff):
    ids=L[t];ids=ids[ids>=0];ix=(ids[:,None]*3+np.arange(3)).ravel();sp[o+i,ix]=1;sp[o+len(ff)+i,ix]=1
   o+=2*len(ff)
   for i,t in enumerate(triples):
    ids=L[t];ids=ids[ids>=0];sp[o+3*i:o+3*i+3,(ids[:,None]*3+np.arange(3)).ravel()]=1
   o+=3*len(triples)
   for i in range(len(x0)):sp[o+i,i]=1;sp[o+len(x0)+i,i]=1
   sol=least_squares(res,x0,jac_sparsity=sp.tocsr(),bounds=(x0-.65,x0+.65),max_nfev=55,ftol=1e-5,gtol=1e-5);d=v.copy();d[free]=sol.x.reshape(-1,3);d=(d/1000).astype(np.float32);change=np.any(old!=d,axis=1);ix=np.unique(f[np.any(change[f],axis=1)]);N=a(pa+1);N[ix]=unit(N[ix]+geom(d,f)[ix]-geom(old,f)[ix]);print(pa,dihedral(old,f),dihedral(d,f),'flip',int(((normals(old,f)*normals(d,f)).sum(1)<=0).sum()),'changed',change.sum(),'disp',float(np.linalg.norm(d-old,axis=1).max()),flush=True);write(pa,d);write(pa+1,N)
  g['asset']['extras']['stage01Working']='Unapproved: 3D radial-strip reconstruction using adjacent unit-normal continuity and radial-spacing regularity; provisional.';save(intermediate)
  import numpy as np,json,struct
  from pathlib import Path
  from collections import defaultdict
  raw=Path(src).read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
  def a(i):
   x=g['accessors'][i];v=g['bufferViews'][x['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[x['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[x['type']];return np.ndarray((x['count'],nc),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
  def faces(pa):return np.concatenate([a(p['indices']).reshape(-1,3) for m in g['meshes'][:3] for p in m['primitives'] if p['attributes']['POSITION']==pa]).astype(int)
  def normals(v,f):
   n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)
  raw2=Path(intermediate).read_bytes();n2=struct.unpack_from('<I',raw2,12)[0];b2=raw2[28+n2:];ratio=.65;
  for pa in [1121,1131]:
   v=a(pa);f=faces(pa);x=g['accessors'][pa];view=g['bufferViews'][x['bufferView']];q=np.frombuffer(b2,dtype='<f4',offset=view.get('byteOffset',0)+x.get('byteOffset',0),count=v.size).reshape(v.shape);j=np.arange(len(v))%160;ang=np.minimum(j,160-j);w=np.clip((ang-2)/6,0,1);w=w*w*(3-2*w);d=(v+ratio*w[:,None]*(q-v)).astype(np.float32);N=a(pa+1);ix=np.unique(f[np.any(np.any(d!=v,1)[f],axis=1)]);N[ix]=unit(N[ix]+geom(d,f)[ix]-geom(v,f)[ix]);print(pa,dihedral(v,f),dihedral(d,f));write(pa,d);write(pa+1,N)
  g['asset']['extras']['stage01Working']='Unapproved: 3D radial-strip reconstruction with damped area and normal regularity, provisional.';save(dst)
rebuild_radial_section_stage01(dst,dst)
