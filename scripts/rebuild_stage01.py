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
