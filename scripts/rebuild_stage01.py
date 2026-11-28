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
