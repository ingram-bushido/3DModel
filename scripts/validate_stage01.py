# Static contact and orthographic visibility audit (input GLB, output JSON).
import sys
import numpy as np,struct,json
from pathlib import Path
from collections import defaultdict
raw=Path(sys.argv[1]).read_bytes(); n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:])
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


from scipy.ndimage import binary_fill_holes
from shapely.geometry import Polygon
from numba import njit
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
def candidates(A,B,amin,amax,bmin,bmax,selftest):
 # class 2 strict interior; class 1 edge/vertex; class 3 near-coplanar, for exact 2D test.
 out=[];tol=1e-8;shared=0
 for i in range(len(A)):
  for j in range(i+1 if selftest else 0,len(B)):
   if amax[i,0]+tol<bmin[j,0] or amin[i,0]-tol>bmax[j,0] or amax[i,1]+tol<bmin[j,1] or amin[i,1]-tol>bmax[j,1] or amax[i,2]+tol<bmin[j,2] or amin[i,2]-tol>bmax[j,2]:continue
   t=A[i];q=B[j];knd=0;sh=False
   for k in range(3):
    for l in range(3):
     if np.max(np.abs(t[k]-q[l]))<tol:sh=True
   for k in range(3):
    knd=max(knd,seg(t[k],t[(k+1)%3],q[0],q[1],q[2]),seg(q[k],q[(k+1)%3],t[0],t[1],t[2]))
   if knd==2:out.append((i,j,2,sh));continue
   n=np.cross(t[1]-t[0],t[2]-t[0]);n=n/max(np.sqrt(np.dot(n,n)),1e-30);m=np.cross(q[1]-q[0],q[2]-q[0]);m=m/max(np.sqrt(np.dot(m,m)),1e-30)
   if abs(np.dot(n,m))>1-1e-8 and max(abs(np.dot(q[0]-t[0],n)),abs(np.dot(q[1]-t[0],n)),abs(np.dot(q[2]-t[0],n)))<tol:out.append((i,j,3,sh))
   elif knd==1 and not sh:out.append((i,j,1,sh))
   elif sh:shared+=1
 return out,shared

def audit(A,B,selftest=False):
 out,shared=candidates(A,B,A.min(1),A.max(1),B.min(1),B.max(1),selftest);r={'strict':0,'nonshared_boundary_contact':0,'coplanar_positive_area_overlap':0,'coplanar_nonshared_contact':0,'shared_vertex_candidate_pairs':shared,'examples':[]}
 for i,j,k,sh in out:
  if k==2:r['strict']+=1
  elif k==1:r['nonshared_boundary_contact']+=1
  else:
   n=np.cross(A[i,1]-A[i,0],A[i,2]-A[i,0]);ix=np.delete(np.arange(3),np.argmax(abs(n)));a=Polygon(A[i][:,ix]);b=Polygon(B[j][:,ix]);inter=a.intersection(b)
   if inter.area>1e-14:r['coplanar_positive_area_overlap']+=1;k=4
   elif not sh and not inter.is_empty:r['coplanar_nonshared_contact']+=1;k=5
   else:continue
  if len(r['examples'])<20:r['examples'].append([int(i),int(j),int(k),bool(sh)])
 return r
V={};F={}
for m,p,v,f,u in pr:
 pa=p['attributes']['POSITION'];V[pa]=v;F.setdefault(pa,[]).append(f)
F={pa:np.concatenate(f) for pa,f in F.items()};rep={'model_sha256':__import__('hashlib').sha256(raw).hexdigest(),'method':'strict interior edge-triangle; inclusive nonshared endpoint/edge checks; near-coplanar 2D intersection projected on dominant plane; tolerance 1e-8 model units plane/shared; positive projected overlap >1e-14; not distance-based near contact or continuous animation','sides':[],'render':[]}
for lid,sc,ir in [(1121,828,894),(1131,960,1026)]:
 A=V[lid][F[lid]].astype(float);B=V[sc][F[sc]].astype(float);C=V[ir][F[ir]].astype(float);D=V[303][F[303]].astype(float);D=D[np.all(D.max(1)>=A.min((0,1))-1e-8,1)&np.all(D.min(1)<=A.max((0,1))+1e-8,1)];data={}
 for name,x,y,st in [('face',A,D,False),('self',A,A,True),('sclera',A,B,False),('iris',A,C,False),('iris_sclera',B,C,False)]:
  data[name]=audit(x,y,st);print(lid,name,data[name],flush=True)
 rep['sides'].append(data)
for size,angs in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for angle in angs:
  im,x=render(angle,size);h=binary_fill_holes(x>=0,structure=np.ones((3,3)))&(x<0);rep['render'].append(dict(size=size,angle=angle,holes=int(h.sum())))
print('renders',len(rep['render']),sum(i['holes'] for i in rep['render']),flush=True);Path(sys.argv[2]).write_text(json.dumps(rep,indent=2))
