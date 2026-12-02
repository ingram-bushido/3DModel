"""Stage 00/01 source-only reference registration and new shared surface reconstruction.
Run: OPENBLAS_NUM_THREADS=1 python source_design_stage01.py INPUT_ROOT OUTPUT_DIR [PREVIOUS_BASELINE_GLB]
Verified incremental replay: INPUT_ROOT OUTPUT_DIR --from-verified-baseline PREDECESSOR_DIRECTORY
No rejected diagnostic inputs. Original body, joint data, source images and animation
bytes are preserved. New eye region topology and preview material; not approved.
"""
import sys, json, struct, hashlib, io, copy

# Exact guarded replay of free-strand reconstruction.
if len(sys.argv)==5 and sys.argv[3]=='--replay-free-strand-stage01':
 import numpy as np,base64,zlib
 from pathlib import Path
 from PIL import Image
 from scipy.spatial.transform import Rotation
 root,out=map(Path,sys.argv[1:3]);raw=Path(sys.argv[4]).read_bytes();orig=(root/'model.glb').read_bytes();out.mkdir(parents=True,exist_ok=True)
 sha=lambda x:hashlib.sha256(x).hexdigest()
 assert sha(raw)=='a33a4b701040582f9a98a079eee6e30b52edbc43e59e4aebd9155a5fb86e9f56'
 assert sha(orig)=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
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
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc

 so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 def q_to_v(q,sg):return np.c_[(q[:,2]+1348-1248-so)/rate,((q[:,0]+1270-1248)/sg-dx)/rate,(zo-q[:,1]-400)/rate]
 def rebuild(sg):
  j=7+int(sg>0);v,f,m,u,n=parts[j];q=project(v,sg)-[1270,400,1348];rootq=q[80:101:5];center=rootq[2];width=rootq-center;end=np.array([center[0]+(3. if sg>0 else 0.),23.,72.]);d=end-center;ctrl=center+d*.5;qq=q.copy();theta=np.deg2rad(-20.);R=np.array([[np.cos(theta),-np.sin(theta),0],[np.sin(theta),np.cos(theta),0],[0,0,1]])
  for k,t in enumerate([.25,.5,.75,1]):
   c=(1-t)**2*center+2*t*(1-t)*ctrl+t*t*end;w=width@R.T;factor=(1-t)**.85+.018;qq[355+5*k:360+5*k]=c+w*factor
  vv=v.copy();vv[355:]=q_to_v(qq,sg)[355:];return vv
 def fac(x,f):return np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
 cg=copy.deepcopy(G);cb=bytearray(B);changes=[]
 for sg in [-1,1]:
  j=7+int(sg>0);v,f,m,u,n=parts[j];vv=rebuild(sg);r=rec[j];pr=cg['meshes'][r['mesh']]['primitives'][r['primitive']];at=pr['attributes'];p0=get(G,B,at['POSITION']);d=np.linalg.solve(r['skin_matrix'][:,:3,:3],(vv-v)[...,None])[...,0];p1=(p0+d).astype('<f4');changed=np.any(p0!=p1,axis=1);assert not changed[:355].any();a,b=fac(p0.astype(float),f),fac(p1.astype(float),f);an=np.linalg.norm(a,axis=1);bn=np.linalg.norm(b,axis=1);dot=np.einsum('ij,ij->i',a,b);assert not np.any((bn<1e-15)&(an>=1e-15)) and not np.any(dot<0)
  n0=get(G,B,at['NORMAL']);dn=np.zeros_like(n0,dtype=float);aa=a/np.maximum(an[:,None],1e-30);bb=b/np.maximum(bn[:,None],1e-30);dd=bb-aa;cnt=np.zeros(len(v))
  for k in range(3):np.add.at(dn,f[:,k],dd);np.add.at(cnt,f[:,k],1)
  n1=n0.copy();nn=n0[changed]+dn[changed]/np.maximum(cnt[changed,None],1);n1[changed]=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-30);assert np.array_equal(n0[:355],n1[:355])
  for key,x in [('POSITION',p1),('NORMAL',n1)]:
   ac=cg['accessors'][at[key]];bv=cg['bufferViews'][ac['bufferView']];off=bv.get('byteOffset',0)+ac.get('byteOffset',0);cb[off:off+x.nbytes]=x.tobytes();changes.append(ac['bufferView'])
   if 'min' in ac:ac['min']=x.min(0).tolist();ac['max']=x.max(0).tolist()
 jb=json.dumps(cg,separators=(',',':')).encode();jb+=b' '*(-len(jb)%4);cb+=b'\0'*(-len(cb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(jb)+len(cb))+struct.pack('<I4s',len(jb),b'JSON')+jb+struct.pack('<I4s',len(cb),b'BIN\0')+cb
 assert sha(payload)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290',sha(payload)
 dest=out/'diagnostic.glb';assert not dest.exists() or sha(dest.read_bytes())==sha(payload),'Refuse to overwrite differing baseline'
 dest.write_bytes(payload);assert sha(dest.read_bytes())==sha(payload);print('Verified free-strand replay',sha(payload));sys.exit(0)

# Replay the verified global ribbon solution from its exact predecessor.
if len(sys.argv)==5 and sys.argv[3]=='--replay-global-lash-depth':
 import numpy as np,base64,zlib
 from pathlib import Path
 from PIL import Image
 from scipy.spatial.transform import Rotation
 root,out=map(Path,sys.argv[1:3]);raw=Path(sys.argv[4]).read_bytes();orig=(root/'model.glb').read_bytes();out.mkdir(parents=True,exist_ok=True)
 sha=lambda x:hashlib.sha256(x).hexdigest()
 assert sha(raw)=='df4a67a3fb5160c72fdf0d28a1707bfa6c9455c7888df1208a93f0817768a953'
 assert sha(orig)=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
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
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc
 d=np.frombuffer(zlib.decompress(base64.b64decode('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')),dtype='<f8').reshape(2,375)
 ps=list(parts)
 for k,j in enumerate([7,8]):
  v,f,m,u,n=parts[j];vv=v.copy();vv[:,0]+=d[k]/rate;ps[j]=(vv,f,m,u,n)
 cg=copy.deepcopy(G);cb=bytearray(B);changes=[]
 for j in [7,8]:
  v,f,m,uv,n=parts[j];vv=ps[j][0];r=rec[j];mats=r['skin_matrix'][:,:3,:3];delta=np.linalg.solve(mats,(vv-v)[...,None])[...,0];pr=cg['meshes'][r['mesh']]['primitives'][r['primitive']];at=pr['attributes'];p0=get(G,B,at['POSITION']);p1=(p0+delta).astype('<f4');changed=np.any(p0!=p1,axis=1)
  def fac(x):return np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
  a,b=fac(p0.astype(float)),fac(p1.astype(float));an=np.linalg.norm(a,axis=1);bn=np.linalg.norm(b,axis=1);dot=np.einsum('ij,ij->i',a,b);assert not np.any((bn<1e-15)&(an>=1e-15)) and not np.any(dot<0)
  n0=get(G,B,at['NORMAL']);dn=np.zeros_like(n0,dtype=float);aa=a/np.maximum(an[:,None],1e-30);bb=b/np.maximum(bn[:,None],1e-30);dd=bb-aa;cnt=np.zeros(len(v))
  for k in range(3):np.add.at(dn,f[:,k],dd);np.add.at(cnt,f[:,k],1)
  n1=n0.copy();nn=n0[changed]+dn[changed]/np.maximum(cnt[changed,None],1);n1[changed]=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-30)
  fixed=((np.arange(len(v))%5==4)&(np.arange(len(v))<350))|((np.arange(len(v))>=310)&(np.arange(len(v))<355));assert np.array_equal(p1[fixed],p0[fixed]) and np.array_equal(n1[fixed],n0[fixed])
  for key,x in [('POSITION',p1),('NORMAL',n1)]:
   ac=cg['accessors'][at[key]];bv=cg['bufferViews'][ac['bufferView']];assert bv.get('byteStride',12)==12;off=bv.get('byteOffset',0)+ac.get('byteOffset',0);cb[off:off+x.nbytes]=x.tobytes();changes.append(ac['bufferView'])
   if 'min' in ac:ac['min']=x.min(0).tolist();ac['max']=x.max(0).tolist()
 j=json.dumps(cg,separators=(',',':')).encode();j+=b' '*(-len(j)%4);cb+=b'\0'*(-len(cb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(j)+len(cb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(cb),b'BIN\0')+cb
 assert sha(payload)=='a33a4b701040582f9a98a079eee6e30b52edbc43e59e4aebd9155a5fb86e9f56',sha(payload)
 dest=out/'diagnostic.glb';assert not dest.exists() or sha(dest.read_bytes())==sha(payload)
 dest.write_bytes(payload);assert sha(dest.read_bytes())==sha(payload);print('Verified global lash depth replay',sha(payload));sys.exit(0)

# Exact byte replay of verified +1-side paired medial rim candidate.
if len(sys.argv)==5 and sys.argv[3]=='--replay-paired-rim-delta':
 import base64,zlib
 from pathlib import Path
 old=Path(sys.argv[4]).read_bytes();assert hashlib.sha256(old).hexdigest()=='afeeca4b8d5f6d6e0c7c091a5e104a86bcee9fa5925ddd5fa83ab8246161671f'
 data=bytearray(old);patch=zlib.decompress(base64.b64decode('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'));i=0;segments=0
 while i<len(patch):
  offset,n=struct.unpack_from('<II',patch,i);i+=8
  assert offset+n<=len(data) and i+n<=len(patch)
  data[offset:offset+n]=patch[i:i+n];i+=n;segments+=1
 assert segments==41 and hashlib.sha256(data).hexdigest()=='df4a67a3fb5160c72fdf0d28a1707bfa6c9455c7888df1208a93f0817768a953'
 out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);dest=out/'diagnostic.glb'
 assert not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest()=='df4a67a3fb5160c72fdf0d28a1707bfa6c9455c7888df1208a93f0817768a953','Refuse to overwrite differing model'
 dest.write_bytes(data);assert hashlib.sha256(dest.read_bytes()).hexdigest()=='df4a67a3fb5160c72fdf0d28a1707bfa6c9455c7888df1208a93f0817768a953'
 print('Verified paired rim replay',len(data),'df4a67a3fb5160c72fdf0d28a1707bfa6c9455c7888df1208a93f0817768a953');sys.exit(0)
# Exact replay of verified strict-nonregression nasal skin refinement.
if len(sys.argv)==5 and sys.argv[3]=='--replay-nasal-skin-delta':
 import base64,zlib
 from pathlib import Path
 old=Path(sys.argv[4]).read_bytes();assert hashlib.sha256(old).hexdigest()=='c4f43d9a89d8254a0d21168a7e20ddb42d832106b91d5f004e62c33a6fc9c01a'
 data=bytearray(old);patch=zlib.decompress(base64.b64decode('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'));i=0;segments=0
 while i<len(patch):
  offset,n=struct.unpack_from('<II',patch,i);i+=8
  assert offset+n<=len(data) and i+n<=len(patch)
  data[offset:offset+n]=patch[i:i+n];i+=n;segments+=1
 assert segments==25 and hashlib.sha256(data).hexdigest()=='afeeca4b8d5f6d6e0c7c091a5e104a86bcee9fa5925ddd5fa83ab8246161671f'
 out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);dest=out/'diagnostic.glb'
 assert not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest()=='afeeca4b8d5f6d6e0c7c091a5e104a86bcee9fa5925ddd5fa83ab8246161671f','Refuse to overwrite differing model'
 dest.write_bytes(data);assert hashlib.sha256(dest.read_bytes()).hexdigest()=='afeeca4b8d5f6d6e0c7c091a5e104a86bcee9fa5925ddd5fa83ab8246161671f'
 print('Verified nasal skin replay',len(data),'afeeca4b8d5f6d6e0c7c091a5e104a86bcee9fa5925ddd5fa83ab8246161671f');sys.exit(0)
# Verified lower-skin byte replay; full solver/audit is in the delivered local script.
if len(sys.argv) == 5 and sys.argv[3] == '--replay-lower-skin-delta':
 import base64, zlib
 from pathlib import Path
 predecessor=Path(sys.argv[4]).read_bytes()
 assert hashlib.sha256(predecessor).hexdigest() == 'df1e78914e8e1e8a9ea6f5d36e94885447a15ba0704987a6602fbacc8b1cf06c'
 data=bytearray(predecessor)
 patch=zlib.decompress(base64.b64decode('eNol1nlczdkbB/BLdLVo3+uWQjVKom3KOc+j5WZJ1kYySoqSjImpqGFkjIgh+za2JlEaaaHNPedrL+WuYUgzBtOQfrLvTL/vz+/f83per3M+zzmv533IaIm0ViKRfG3PiczKliUaaKG+m5OEK9Yst0YDM18L5KdsK7Z6tgbuyM6R56aW7Ct9DaSlnSfZJ8xZQLUapnVfIEn2ZiwuSQ3TN14iR11N2CkHNaS6N5FnxsYs55YKljY2k90vDFjqLyp4Ht1ClhVJWd5cFRTrWomrR38mHaaCT4FKwtb2Zf6vlDCiUEUGT+hVLGpWQtYTNdlt+E5hV6YEo0ItMbF8oTDeqIRI2/0gkfb+7/TNF0j0cRP2b0AbDDc8Rw4GW7Ddbm3w5VtOdsttWLR+G7w4zUhguz1bdE0H4Q0KkvijIytbrQPtjwqCPo6sw0kHFYMUZMkuB3ZK0MLr/gpy7KI9W5eqBcMfFOTVWjuWb6qFoEmM1IbYMqFWAx3xnJg8sGZlYndC/QQSWWrFOvpqQLnzLDlELJlZuRrafc6T3UXmLDdWDY9vXyApx0zZQyM1OP9wiVzaOpBlXVbB+oFNpHWZETuxRgVlm5vJZHcDFhKhAnOzFvL6uD7z1ldBxbtWsuaGHtOqlJDxh5Kk75ewmSVKiLqizgyTSNViG9YaK8hBI3tW7N8GA0acId/0cWL0hQ5+LGgkM0Nl7MQuHRzZ3kjMGpzYUG8ddF6uJ963nFitVgtnU+rImjKxPkcLdy/XkSNpjkzjqIVr8+pJksyBRTANrJ/SQIY227F3YtyLB+rJs5u2rOuDGrx5A3kyy4Zd3q+GPxacIQbVVuxMqBp63Bh5Wm3BpvaowErHifwXM7b0sAoOZJwldnkmTB6jgv0DzxMjX2PWYKACx18vEKMaA7aGK+Fee/OYSIk0SYy1+0gt8VnjwtKHtoFGVktc7Qaxa/U6cNhYSzaHuLB3ETpQ/VlFfNcOYs97tNDpXkEWxbsyvV1ilHEV5FfHQax5hBbccivIKaUz+6NJA0XhJ8mDLBlbEa+BRX8ZT5BIHcWdCodUkiDpEOb6UAea9ZWkuNqNzUjVQfeYo1ejJVJTsWTdg3Kin+rJapzaYNSk8iHTJVJBXM7vG4epFZ/4DKswfjQlAR3GvOdPsopZ1Y14PBT3kZ+rOswWusxGeWsfYXpBFtsrS8CSVZ/4M+sQtmtjIlKbFzzbagerOpCEJ84/5KX3rjCzT8lYYnGPr/jmDnvbMg/bU9t5OJjwUyfm47aZWh71aRhPuZyGl/3OcbdSGQ8csBTTn+7nVm732BjdMvxNlscbyn5S9Ju6HJ1M5/LpxtdpAi5HtyXxfMSyh3SlLAffquP5gTWHf5ohkQ7oI5E4jVyA+764zpddX81WbU3D3TvK+VeNGTDWMR6Vq4q4jfwKLI6OwbNP7vGq4AqAcXL0UboKw4yP0fDzw/FRVpAQi0O4wxwPDJQFC9qQefz2yy/Qq8FfyC5bwbfuGI1r77gJF8cv44O+GYuvtjkK9tbOvGx5GB4qdBHMDYHfLB2NNUs8hfIcX959aDR2VnoKJGI4PxxF0fmumzBvxlx+9wDizWRH4WHdev5GF4abtNbC6ehCrpkVifIUE2GOci9v1puAEaP1BbWymAe6x+DQDXrC6JHJfO++hZhVf5H/mdLJSg2ysN+e7Tw9ql0RV5+NvR75PPZNNJ09SyK9KV5rjdt83Lm0hh/03gS60ng8vKSTt5xNBmevqfhhs6XQtyWGvG4B1K4bIiyoC+D3DUdhffwI4ZpzAq/RDsfHOSOFPcnL+Ieg4fhPwUjhzYyVvOk/w7Frnp8w41YC7wxwxi+j/YXEW9U8uskcq9rkQtuaQh6zwgwD8iOFJ/e28LJwU0w8EirIEk7wsEJTHDYwRIizbeUaFwuM6gkQLm/VcZ831jj2zxGCzr2DLyhwwFelHoLhhYc8e9Vg3HWTCFP9Evnka9EYYm4jPH7XyjwTJNJ0Md8Lj3hszX/PjYtfUkE9Hu8GyQSv0Xasx8cHe1JGCtedM/nSN064vwUFs8g8HllijV/dlAtH36zgzloLpM4RQuO2Hbyj0QINLCKF5pEbeHPgO7C/7y+0rNATyNm/wPtptJDZdfXlXIl0sLhluvc07F1vIoSm9+HffO+GAw56Cr2PVPw/D41x5LgQoWmL9tR8idRWLPU3XIIbbu7lvncduZGpB8rqz/LXcZ5HxgR/NmuWaFZupRXN69VAg2jWituWFE9qYJZo1rKrFjRGHFN/iWat/s6cnjHQwELRrMX9zeimhv+bVbHZhHYvUkOMaFboHWOa566GkuFNxElqRJs6VXDlajPp9jKg1sdUMC2hhRS5S+mUhSrIedRKXv7SjwYGqmDYV0ri9k8fOlGc0MGHVOTO4n/JPzeUcOC+mqTvfEsuVSuhOldLHIueE7PdSigcaBYRLP1XPL168DkyYqIlbQhsg4e/c+JtZ0NT9NrAK5CRyW22dJg44R6fUpAotKOrvtbBvZUKkvvAlk74pAXXD2dIbYMt3VCmhRsDFGSdpS1dFauFrDwFCQuyoe/7a6F1MiOzEqxpabUGtiRwYhdtRX8QOxIsOjXfyZK6iIo3i07tLjGnLqLiv4tO9fUwo0Vz1fBEdCppqQkNsVWDq+jUX7uMqVyngo2iU44NhrRjswoCdjWTD5UD6PGJKqhzbCGvhujTZ+YqmGdwlThTPTrpjhLGtypJiZ+E0holVPymJpGj3pOeTUpI39AxNljaLnbhzvMzxP2RmHBUG6TvaiTzRzrQF7d0sHRlI/Ga4kBDMnWQmN9IRl2ypxWmOjhsX09u5jjQ2aLQ29PriIenA52wUAvft9SRpxH29LGFFkal1hPXeXY0p0EDO6c2kLhJtlQnJr88qZ74LrahXf+qQSaS1dlpRcOKxeQiWZtiLalxlJhcJCtrjzmtfityJJLVr9aUji1XQYlI1i3dQJqdoIJfRbLSLhnRxWJaV5Gso0EGdMEVJQzMbCbfdvenc7YqYc7vpVHB0hliwr0WtWSmoTPtMGuDPw1qyeRyGV2wXwf5ibUkQ+lEtw7XgcH9ClL63JneuqeFntLfyMsvXOiN9VpoEH4j6aOd6QcPLai/PEH2RcvoposauFaSOTn4s1j87kmyaIobHSD+aqLjKslgiSt9PUN8LbcO+08P/izWzcXlZGiOB20zb4PZ08uPzAz+LFbdljl4reU55LK/2flXc9Gw8Ckcb5+uyMhOxH2ql1CxaQrrEiXL1PsIlco5LNteXPd8A8fD2xSWjXNxfMAziEq6pOD6yRg7uRtaV8rZVZNklL7tgnmrCtjq3iSckvwA5CVNzChsPur6XYMVre48aV0aMjWHrnAf/vJqBq5wK4IjIX15R142uk9eDwUz/dnZuOV46vJ8MO3DaG7FMvRhiVC9VQI7i5ejZlwSFHx72mx2sFQqinVtZyp+XXMdAvdUUmdFIpqs6YHqjPu0YNs0TOGmeLCqnqrzxqHhC2ecm92fTV4Xgid3emHoNDP+c60/Tvzoi3WNMp6hDMAhn3xwX7E3j3wVgUs6nfHISQceNicaS/Jt0aT4EMv8KMfcC06ifh78bSdFvRB33Kfw4nJ/xPCSoRja6cTz74/BskY3VPXx5kGXwjBuoQzPLI3hW05HoGqsPT6Zn8qXHInEzTesULsjl58cNgHnKaW45sIBrhGmY8dtCfo9XsVLzNLwcd0VCBrTh7uQTLy7ag9UyaSsNzkb43ML4I6VG817l42ZO7+HjxHnOuYES/8Wb3VRSjJ2b38EL7/tR+3fz8YI7IOnPRzP+P0QixdLDNA7WM4GRYWjqsAJHZxj+R9e/pg21Re7I0ZxlwxfbEj0wye3Cf85xhexxh9fj/uCh2p8sb4wAIsqzfjYDFeUj/DDnmPlvHy0Ff6+IRw/vdrKuakVBufL8dKBdTy+3RKb9cPxjN8u3q2yxGJGcfqsk3x2kjXuTAjBWKznW6LscJRHIPZkCNzmhSO2tHqi6967/H6aOx5UfIleV7/j4ysnYlSJLXo2trCpvWloZ66GBPePitLkYGmimFVp/TWOlenhqNc7mMXcqSi/aI4PFpQxt/ZhaBzujt7bG3lMlRPmqgGHRa7jKXX2GD9FjiqPWfxGiy2+PxSJP5bN5vpHbTBs3XjMaCK8n0EvyJVBGPvkLc9MDf4sVlfVTGza2Be7tE48c6AVzlxpg2qVmbDcyBgNgvzxTdcD//RgqY1YGlr0HWbcXgs574bwqm0DsSpuC8Sc/i/1nwZF'))
 i=0
 while i<len(patch):
  offset,n=struct.unpack_from('<II',patch,i);i+=8
  assert offset+n<=len(data) and i+n<=len(patch)
  data[offset:offset+n]=patch[i:i+n];i+=n
 assert hashlib.sha256(data).hexdigest() == 'c4f43d9a89d8254a0d21168a7e20ddb42d832106b91d5f004e62c33a6fc9c01a'
 out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
 (out/'diagnostic.glb').write_bytes(data)
 assert hashlib.sha256((out/'diagnostic.glb').read_bytes()).hexdigest() == 'c4f43d9a89d8254a0d21168a7e20ddb42d832106b91d5f004e62c33a6fc9c01a'
 print('Verified exact lower-skin replay:', len(data), 'c4f43d9a89d8254a0d21168a7e20ddb42d832106b91d5f004e62c33a6fc9c01a')
 sys.exit(0)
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
if not (len(sys.argv)==5 and sys.argv[3] in ('--from-nasal-constraint-baseline','--from-lash-depth-baseline','--from-upper-profile-baseline','--from-coupled-iris-baseline','--audit-lash-feasibility','--audit-current-strand-corridor','--audit-exclusive-source-replay','--audit-head-registration-stage01','--audit-hinge-replay-stage01','--audit-min-front-change-stage01','--audit-skin-free-rail-stage01','--audit-skin-role-replay')):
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


# Read-only head-only independent and common camera holdout audit.
if len(sys.argv)==5 and sys.argv[3]=='--audit-head-registration-stage01':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)



 from scipy.ndimage import binary_fill_holes
 from scipy.optimize import least_squares
 v,f,*_=parts[0];edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0);data={}
 groups=[np.arange(180,260,4)+.5,np.arange(260,340,4)+.5,np.arange(340,390,4)+.5,np.arange(490,540,4)+.5,np.arange(540,590,4)+.5]
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;rgb=np.array(im).astype(np.int16);mask=(rgb.max(2)-rgb.min(2)>15)|(rgb.min(2)<215);n,l,st,c=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8);mask=binary_fill_holes(l==1+np.argmax(st[1:,4]));q=project(v,sg);q=q[:,[2,1,0]] if side else q
   aa,cc=q[edges[:,0],:2],q[edges[:,1],:2];sel=(np.maximum(aa[:,1],cc[:,1])>=130)&(np.minimum(aa[:,1],cc[:,1])<=660);aa,cc=aa[sel],cc[sel];rows=np.arange(130,660,.25);ext=[]
   for yy in rows:
    ok=(np.minimum(aa[:,1],cc[:,1])<=yy)&(np.maximum(aa[:,1],cc[:,1])>yy);p0,p1=aa[ok],cc[ok];x=p0[:,0]+(p1[:,0]-p0[:,0])*(yy-p0[:,1])/(p1[:,1]-p0[:,1]);ext.append([x.min(),x.max()] if len(x) else [np.nan,np.nan])
   ext=np.array(ext);valid=np.isfinite(ext).all(1);rows=rows[valid];ext=ext[valid];data[sg,side]=(rows,ext,mask)
   def target(ys):return np.array([[np.flatnonzero(mask[int(y)])[0]+.5,np.flatnonzero(mask[int(y)])[-1]+.5] for y in ys])
   def pred(ys,p):
    sc,dx0,dy0=p;yy=(ys-400-dy0)/sc+400;return np.c_[np.interp(yy,rows,ext[:,0]),np.interp(yy,rows,ext[:,1])]*sc+(1-sc)*1248+dx0
   def fit(ys):return least_squares(lambda p:(pred(ys,p)-target(ys)).ravel(),[1,0,0],bounds=([.97,-20,-20],[1.03,20,20]),loss='soft_l1',f_scale=2).x
   allrows=np.concatenate(groups);p=fit(allrows);fold=[]
   for k,ys in enumerate(groups):
    pp=fit(np.concatenate([g for i,g in enumerate(groups) if i!=k]));fold.append(dict(group=k,params=pp.tolist(),old=float(np.abs(pred(ys,[1,0,0])-target(ys)).mean()),new=float(np.abs(pred(ys,pp)-target(ys)).mean())))
   print(json.dumps(dict(sign=sg,side=side,params=p.tolist(),folds=fold,all_before=float(np.abs(pred(allrows,[1,0,0])-target(allrows)).mean()),all_after=float(np.abs(pred(allrows,p)-target(allrows)).mean()))),flush=True)
 def joint_pred(side,ys,p):
  rows,ext,mask=data[1,side];sc,dy0,xf,xs=p;xx=xs if side else xf;yy=(ys-400-dy0)/sc+400;return np.c_[np.interp(yy,rows,ext[:,0]),np.interp(yy,rows,ext[:,1])]*sc+(1-sc)*1248+xx
 def joint_target(side,ys):
  mask=data[1,side][2];return np.array([[np.flatnonzero(mask[int(y)])[0]+.5,np.flatnonzero(mask[int(y)])[-1]+.5] for y in ys])
 def joint_fit(ys):return least_squares(lambda p:np.concatenate([(joint_pred(s,ys,p)-joint_target(s,ys)).ravel() for s in [0,1]]),[1,0,0,0],bounds=([.97,-20,-20,-20],[1.03,20,20,20]),loss='soft_l1',f_scale=2).x
 allrows=np.concatenate(groups);jp=joint_fit(allrows);folds=[]
 for k,ys in enumerate(groups):
  pp=joint_fit(np.concatenate([g for i,g in enumerate(groups) if i!=k]));folds.append(dict(group=k,params=pp.tolist(),views=[dict(side=s,old=float(np.abs(joint_pred(s,ys,[1,0,0,0])-joint_target(s,ys)).mean()),new=float(np.abs(joint_pred(s,ys,pp)-joint_target(s,ys)).mean())) for s in [0,1]]))
 print(json.dumps(dict(joint_params=jp.tolist(),folds=folds,views=[dict(side=s,old=float(np.abs(joint_pred(s,allrows,[1,0,0,0])-joint_target(s,allrows)).mean()),new=float(np.abs(joint_pred(s,allrows,jp)-joint_target(s,allrows)).mean())) for s in [0,1]])),flush=True)
 sys.exit(0)

# Read-only replay of rejected side-derived strip and actual pigment mask.
if len(sys.argv)==5 and sys.argv[3]=='--audit-skin-role-replay':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)


 import base64,zlib
 data=json.loads((Path(__file__).resolve().parents[1]/'working/report.json').read_text())['latest_skin_role_audit']['replay_data']
 arr=np.frombuffer(zlib.decompress(base64.b64decode(data['coords'])),dtype='<f8').reshape(data['shape'])
 def upper_role(rgb,side):
  r,g,b=rgb.astype(float).transpose(2,0,1);yy,xx=np.indices(r.shape);x=xx/4;y=yy/4
  mask=(r<135)&(g<70)&(b<70)&(r>b*1.18)&(yy>=9*4)&(yy<64*4)&(xx>=5*4)&(xx<(70 if side else 125)*4)
  _,lab,st,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8);mask=lab==1+np.argmax(st[1:,4]);lower=mask&((x<41)&(y>=23) if side else ((x>=68)&(y>=32)));return mask&~lower
 baseline={(sg,s):render_lash(parts,sg,s) for sg in [-1,1] for s in [0,1]}
 ps=list(parts)
 for k,sg in enumerate([-1,1]):
  j=7+k;q=arr[k][:,[2,1,0]];vv=np.c_[(q[:,2]+1348-1248-so)/rate,((q[:,0]+1270-1248)/sg-dx)/rate,(zo-q[:,1]-400)/rate];ff=[]
  for i in range(17):
   for h in range(2):
    z=[i*3+h,(i+1)*3+h,(i+1)*3+h+1,i*3+h+1];ff.extend([[z[0],z[1],z[2]],[z[0],z[2],z[3]]])
  ff=np.array(ff);nn=np.zeros_like(vv);cr=np.cross(vv[ff[:,1]]-vv[ff[:,0]],vv[ff[:,2]]-vv[ff[:,0]])
  if np.median(cr[:,1])*sg<0:ff=ff[:,[0,2,1]];cr=-cr
  for h in range(3):np.add.at(nn,ff[:,h],cr)
  nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-20);old=parts[j];ps[j]=(vv,ff,old[2],np.tile(old[3][0],(len(vv),1)),nn)
 for record in data['masks']:
  mask=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(record['data'])),dtype=np.uint8)).reshape(record['shape']).astype(bool);assert int(mask.sum())==record['changed_texels'];m=record['material'];tex[m]=tex[m].copy();tex[m][mask]=record['rgb']
 expected=[[.3314737123984647,.7039982568907288],[.45253686844487034,.7009478156661946]]
 for k,sg in enumerate([-1,1]):
  for s in [0,1]:
   rgb,ids,_=render_lash(ps,sg,s);target=upper_role(refs[sg,s],s);pred=upper_role(rgb,s);iou=float((pred&target).sum()/max(1,(pred|target).sum()));print('REJECTED_SIDE_STRIP',sg,s,iou,flush=True);assert abs(iou-expected[k][s])<1e-10,(iou,expected[k][s])
 assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 sys.exit(0)

# Read-only skin-derived free rail reconstruction audit.
if len(sys.argv)==5 and sys.argv[3]=='--audit-skin-free-rail-stage01':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)

 from scipy.interpolate import PchipInterpolator
 def uppermask(rgb,side):
  r,g,b=rgb.astype(float).transpose(2,0,1);yy,xx=np.indices(r.shape);x=xx/4;y=yy/4;m=(r<135)&(g<70)&(b<70)&(r>b*1.18)&(yy>=9*4)&(yy<64*4)&(xx>=5*4)&(xx<(70 if side else 125)*4)
  _,labels,stats,_=cv2.connectedComponentsWithStats(m.astype(np.uint8),8);m=labels==1+np.argmax(stats[1:,4]);return m&((y<25+np.clip((x-35)*.45,0,14)) if side else ((y<38)&((x<90)|(y<29))))
 def construct(sg,variant):
  p=1+int(sg>0);j=7+int(sg>0);v,f,_,u,n=parts[p];old=parts[j];q=project(v,sg)-[1270,400,1348];rings=q[:400].reshape(5,80,3)[:,:36];m=uppermask(refs[sg,0],0);top0=np.array([np.flatnonzero(m[:,i])[0]/4 if m[:,i].any() else np.nan for i in range(m.shape[1])]);valid=np.flatnonzero(np.isfinite(top0));ts=np.linspace(0,4,161);idx=np.arange(36);paths=np.array([[np.interp(ts,np.arange(5),rings[:,k,d]) for d in range(3)] for k in idx]).transpose(0,2,1);xx=paths[:,:,0];yy=paths[:,:,1];ty=np.interp(xx*4,valid,top0[valid]);best=np.clip(ts[abs(yy-ty).argmin(1)],.65,4);stations=np.array([0,4,8,12,16,20,24,29,35]);width=np.interp(idx,stations,gaussian_filter1d(best,1.2)[stations])
  t=.4+(width[:,None]-.4)*np.array([0,.5,1.])[None,:];a=np.array([[[np.interp(tt,np.arange(5),rings[:,k,d]) for d in range(3)] for tt in t[k]] for k in idx]).reshape(-1,3)
  if variant:
   row=a.reshape(36,3,3);r=row[:,0].copy();outer=row[:,2].copy();s=np.linspace(0,1,36);x=outer[:,0]-3*(1-s)**5+9*s**6;yf=np.interp(x*4,valid,top0[valid]);z=PchipInterpolator([0,.12,.28,.44,.60,.76,.9,1],[65,65,63,58,52,45,30,15])(s);ys=np.interp(z,[12,22,32,39,45,51,57,63,66],[18,16.5,14,10.5,10,10.3,11.5,13.5,16]);blend=(min(variant,2)-1)*.4;y=(1-blend)*yf+blend*ys;free=np.c_[x,y,z];free=outer+.6*(free-outer);row[:,1]=.52*r+.48*free+.25*(row[:,1]-(r+outer)*.5);row[:,2]=free
  ff=[]
  for i in range(35):
   for k in range(2):
    z=[i*3+k,(i+1)*3+k,(i+1)*3+k+1,i*3+k+1];ff.extend([[z[0],z[1],z[2]],[z[0],z[2],z[3]]])
  ff=np.array(ff);tri=a[ff];ma=np.stack([tri[:,0,:2]-tri[:,2,:2],tri[:,1,:2]-tri[:,2,:2]],2);ok=abs(np.linalg.det(ma))>1e-10
  if not ok.all():return None
  pa=shapely.polygons(tri[:,:,:2]);inv=np.linalg.inv(ma);rr=[];cc=[];dd=[];bb=[]
  for h in [0,p,near(sg),near(sg)+1]:
   z=project(parts[h][0],sg)-[1270,400,1348];tr=z[parts[h][1]];lo=a[:,:2].min(0);hi=a[:,:2].max(0);keep=((tr[:,:,:2].max(1)>=lo)&(tr[:,:,:2].min(1)<=hi)).all(1);tr=tr[keep];mb=np.stack([tr[:,0,:2]-tr[:,2,:2],tr[:,1,:2]-tr[:,2,:2]],2);ok=abs(np.linalg.det(mb))>1e-10;tr=tr[ok];ib=np.linalg.inv(mb[ok]);pb=shapely.polygons(tr[:,:,:2]);ia,ik=STRtree(pb).query(pa,predicate='intersects');xy,ii=shapely.get_coordinates(shapely.intersection(pa[ia],pb[ik]),return_index=True);ia=ia[ii];ik=ik[ii];wa=np.einsum('nij,nj->ni',inv[ia],xy-a[ff[ia,2],:2]);wa=np.c_[wa,1-wa.sum(1)];wb=np.einsum('nij,nj->ni',ib[ik],xy-tr[ik,2,:2]);wb=np.c_[wb,1-wb.sum(1)];gap=np.einsum('ij,ij->i',wa,a[ff[ia],2])-np.einsum('ij,ij->i',wb,tr[ik,:,2])
   for i,w,g in zip(ia,wa,gap):
    rr.extend([len(bb)]*3);cc.extend(ff[i]);behind=h in [near(sg),near(sg)+1] and g<0 and variant<3;dd.extend(w if behind else -w);bb.append(-g-.02 if behind else g-.04)
  N=len(a)
  if variant:
   for k in range(N):
    rr.extend([len(bb)]*2);cc.extend([k,N+k]);dd.extend([1,-1]);bb.append(0);rr.extend([len(bb)]*2);cc.extend([k,N+k]);dd.extend([-1,-1]);bb.append(0)
   A=coo_matrix((dd,(rr,cc)),shape=(len(bb),2*N)).tocsr();res=linprog(np.r_[np.zeros(N),np.ones(N)],A_ub=A,b_ub=bb,bounds=[(-5,14)]*N+[(0,None)]*N,method='highs')
  else:
   A=coo_matrix((dd,(rr,cc)),shape=(len(bb),N)).tocsr();res=linprog(np.ones(N),A_ub=A,b_ub=bb,bounds=[(.02,4)]*N,method='highs')
  print('LP',sg,variant,res.success,flush=True)
  if not res.success:return None
  a[:,2]+=res.x[:N];vv=np.c_[(a[:,2]+1348-1248-so)/rate,((a[:,0]+1270-1248)/sg-dx)/rate,(zo-a[:,1]-400)/rate];nn=np.zeros_like(vv);cross=np.cross(vv[ff[:,1]]-vv[ff[:,0]],vv[ff[:,2]]-vv[ff[:,0]])
  if np.median(cross[:,0])<0:ff=ff[:,[0,2,1]];cross=-cross
  for k in range(3):np.add.at(nn,ff[:,k],cross)
  nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-20);ps=list(parts);ps[j]=(vv,ff,old[2],np.tile(old[3][0],(len(vv),1)),nn);return ps
 for variant in [0,1,2,3]:
  for sg in [-1,1]:
   ps=construct(sg,variant)
   if ps is None:continue
   for side in [0,1]:
    t=uppermask(refs[sg,side],side);a=uppermask(render_lash(ps,sg,side)[0],side);print('UPPER_IOU',sg,variant,side,float((a&t).sum()/max(1,(a|t).sum())),flush=True)
 assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 sys.exit(0)

# Read-only minimum frontal change set-cover audit.
if len(sys.argv)==5 and sys.argv[3]=='--audit-min-front-change-stage01':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)


 from scipy.ndimage import binary_dilation,binary_erosion,shift
 import base64,zlib
 A=json.loads("{\"(-1, 0)\":{\"opening\":[[29,40],[35,36.5],[45,32],[55,29],[65,27.5],[78,27],[95,28],[98,29],[96,37],[91,46],[84,54],[76,59],[65,62],[52,62],[43,60.5],[36,56],[31,50],[28.5,44]],\"iris\":[[35,36],[45,32],[55,29],[65,27.5],[80,27],[80,36],[78,43],[75,51],[70,57],[65,60.5],[58,62],[50,62],[43,60.5],[38,57],[35.5,52],[34.5,44]],\"belt\":[[17,36.5],[25,31],[35,25],[47,20.5],[60,17],[75,14.5],[88,14],[94,11.5],[91,15],[103,18.5],[114,21],[120,23],[114,25],[103,27.5],[99,29],[95,28],[78,27],[65,27.5],[55,29],[45,32],[35,36.5],[29,40],[24,39]],\"strands\":[[[17,36.5],[28,31],[25,34],[16,38]],[[19,43],[29,36.5],[34,35.5],[28,40],[19,44]],[[26,45],[34,39],[35,38],[33,42]]],\"lower\":[[98,29],[103,27.5],[110,26],[106,31],[102,39],[96,47],[88,55],[79,60],[72,62],[76,59],[84,54],[91,46],[96,37]]},\"(1, 0)\":{\"opening\":[[24,40],[30,36],[39,32],[49,29],[63,26],[76,26],[91,27],[93,29],[92,36],[87,45],[80,53],[72,58],[63,61],[51,62],[43,62],[36,59],[30,53],[25,47]],\"iris\":[[30,36],[39,32],[49,29],[63,26],[76,26],[75,36],[73,45],[69,52],[64,57],[58,60],[51,62],[43,62],[36,59],[31,54],[29.5,49],[29.5,40]],\"belt\":[[13,37.5],[20,31],[30,25],[40,21],[55,17],[70,14.5],[88,13.5],[94,13],[91,16],[102,20],[116,23],[117,24],[105,26],[96,28],[93,29],[91,27],[76,26],[63,26],[49,29],[39,32],[30,36],[24,40],[21,39]],\"strands\":[[[12,37],[21,31],[25,30],[21,35],[12,39]],[[11,46],[22,37],[28,35],[24,40],[11,47]],[[20,45],[28,39],[31,38],[29,42]]],\"lower\":[[93,29],[96,28],[105,26],[108,25],[103,32],[99,39],[93,47],[85,54],[76,59],[70,62],[72,58],[80,53],[87,45],[92,36]]},\"(-1, 1)\":{\"opening\":[[33,25],[39,24],[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41,60],[38,55],[35,49],[33,42],[33,32]],\"iris\":[[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41.5,60],[41.5,54],[42,46],[43,37],[44,29]],\"belt\":[[12,18],[19,16.5],[28,15],[38,11.5],[42,10.5],[50,10.5],[58,12],[64,14.5],[65,16.5],[65,20],[65,24],[65,29],[65.5,35.5],[62.5,32.5],[59,28],[55,25],[50,24],[45,23.5],[39,24],[33,25],[29,25],[26,24],[22,21],[19,20]],\"strands\":[[[64,19],[70,22],[72,25],[67,23],[64,21]],[[65,27],[69,34],[66,33],[65,30]]],\"lower\":[[29,25],[33,25],[33,32],[33,42],[35,49],[35,55],[32,51],[29,44],[27,36],[25,29],[23,24]],\"nasal_uncertain\":[[53,26],[59,33],[58,38],[56,44],[52,51],[48,56],[44,61],[45,56],[48,49],[51,40],[53,32]]},\"(1, 1)\":{\"opening\":[[33,25],[39,24],[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41,60],[38,55],[35,49],[33,42],[33,32]],\"iris\":[[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41.5,60],[41.5,54],[42,46],[43,37],[44,29]],\"belt\":[[12,18],[19,16.5],[28,15],[38,11.5],[42,10.5],[50,10.5],[58,12],[64,14.5],[65,16.5],[65,20],[65,24],[65,29],[65.5,35.5],[62.5,32.5],[59,28],[55,25],[50,24],[45,23.5],[39,24],[33,25],[29,25],[26,24],[22,21],[19,20]],\"strands\":[[[64,19],[70,22],[72,25],[67,23],[64,21]],[[65,27],[69,34],[66,33],[65,30]]],\"lower\":[[29,25],[33,25],[33,32],[33,42],[35,49],[35,55],[32,51],[29,44],[27,36],[25,29],[23,24]],\"nasal_uncertain\":[[53,26],[59,33],[58,38],[56,44],[52,51],[48,56],[44,61],[45,56],[48,49],[51,40],[53,32]]}}")
 def pm(p,shape):
  a=np.zeros(shape,np.uint8);cv2.fillPoly(a,[np.round(np.array(p)*4).astype(np.int32)],1);return a.astype(bool)
 base={(sg,s):render_lash(parts,sg,s) for sg in [-1,1] for s in [0,1]}
 labels={};belts={}
 for sg in [-1,1]:
  for s in [0,1]:
   key=sg,s;t=A[str(key)];shape=base[key][1].shape;eye=pm(t['opening'],shape);ir=pm(t['iris'],shape);belt=pm(t['belt'],shape);strand=np.logical_or.reduce([pm(p,shape) for p in t['strands']]);lower=pm(t['lower'],shape);conflict=eye&(belt|strand|lower);unc=conflict.copy()
   for m in [eye,ir,belt,strand,lower]:unc|=binary_dilation(m,iterations=4)&~binary_erosion(m,iterations=4)
   if 'nasal_uncertain' in t:unc|=pm(t['nasal_uncertain'],shape)
   lab=np.zeros(shape,np.uint8);lab[eye]=1;lab[eye&ir]=2;lab[belt&~eye]=3;lab[strand&~eye&~belt]=4;lab[lower&~eye&~belt&~strand]=5;lab[unc]=255;labels[key]=lab;belts[key]=belt|strand
   print('PARTITION',key,int(conflict.sum()),int(unc.sum()),[(lab==i).sum().item() for i in range(1,6)],flush=True)

 from scipy.ndimage import map_coordinates
 from scipy.spatial.transform import Rotation
 independent={(t[0],t[1]):t[2:] for t in [[-1,0,0.9911066785547961,0.42720158321347423,1.0713237829820712],[1,0,0.9911066777582898,-0.42720158321347423,1.071322560882691],[-1,1,1.009479413758523,-0.2583910695981623,2.8067592440868054],[1,1,1.009479413758523,-0.2583910695981623,2.8067592440868054]]}
 common=[1.0003741666766985,1.4265005028594893,-0.3246713311550005,-0.23316168376144664]
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 env={}
 for sg in [-1,1]:
  for s in [0,1]:
   lab=labels[sg,s];yy,xx=np.indices(lab.shape);x=(xx+.5)/4+boxes[s][0];y=(yy+.5)/4+400;vv=[]
   for a,b,c in [[1,0,0],independent[sg,s],[common[0],common[3] if s else sg*common[2],common[1]]]:
    xp=(a*x+(1-a)*1248+b-boxes[s][0])*4-.5;yp=(a*y+(1-a)*400+c-400)*4-.5;vv.append(map_coordinates(lab,[yp,xp],order=0,mode='constant',cval=255))
   vv=np.array(vv);yes=np.isin(vv,[3,4]);no=(vv!=255)&~yes;env[sg,s]=(yes.all(0),no.all(0))
   j=7+int(sg>0);ids=base[sg,s][1];req,exc=env[sg,s];print('STABLE',sg,s,int(req.sum()),int((req&(ids!=j)).sum()),int((exc&(ids==j)).sum()),flush=True)

 from scipy.optimize import milp, Bounds, LinearConstraint
 for sg in [-1,1]:
  j=7+int(sg>0);w=near(sg);fr=base[sg,0];si=base[sg,1];fd=fr[2]-1348;sd=si[2]-1270;fi=fr[1];side=si[1];yes,no=env[sg,1];fy,fn=env[sg,0];missing=yes&(side!=j);X=(np.arange(fd.shape[1])+.5)/4;Z=(np.arange(sd.shape[1])+.5)/4;tot=np.zeros(5,int);okall=True
  for y in np.flatnonzero(missing.any(1)):
   iz=np.flatnonzero(missing[y]);z=Z[iz];outward=X[:,None]>sd[y,iz][None,:]+.05;hidden=z[None,:]<fd[y,:,None]-.05;frontvis=z[None,:]>fd[y,:,None]+.05;covered=(fi[y,:,None]==j);safe=~np.isin(fi[y],[w,w+1])[:,None];no_new=(outward&(hidden|(covered&frontvis))).any(0);possible=outward&frontvis&~covered&safe&~fn[y,:,None];poss=possible.any(0);need=(~no_new)&poss;impossible=(~no_new)&~poss;sub=possible[:,need].T;need_n=int(need.sum());nsel=0
   if need_n:
    cols=np.flatnonzero(sub.any(0));mat=sub[:,cols];_,u=np.unique(mat.T,axis=0,return_index=True);cols=cols[u];mat=sub[:,cols];res=milp(np.ones(len(cols)),integrality=np.ones(len(cols)),bounds=Bounds(0,1),constraints=LinearConstraint(mat.astype(float),np.ones(need_n),np.inf*np.ones(need_n)),options={'time_limit':2.0});okall&=bool(res.success)
    if res.x is not None:nsel=int((res.x>.5).sum())
   tot+=np.array([len(iz),int(no_new.sum()),need_n,int(impossible.sum()),nsel])
  print('MIN_FRONT',sg,tot.tolist(),okall,flush=True)
 assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 sys.exit(0)

# Read-only stable-envelope and rejected section-hinge replay.
if len(sys.argv)==5 and sys.argv[3]=='--audit-hinge-replay-stage01':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)


 from scipy.ndimage import binary_dilation,binary_erosion,shift
 import base64,zlib
 A=json.loads("{\"(-1, 0)\":{\"opening\":[[29,40],[35,36.5],[45,32],[55,29],[65,27.5],[78,27],[95,28],[98,29],[96,37],[91,46],[84,54],[76,59],[65,62],[52,62],[43,60.5],[36,56],[31,50],[28.5,44]],\"iris\":[[35,36],[45,32],[55,29],[65,27.5],[80,27],[80,36],[78,43],[75,51],[70,57],[65,60.5],[58,62],[50,62],[43,60.5],[38,57],[35.5,52],[34.5,44]],\"belt\":[[17,36.5],[25,31],[35,25],[47,20.5],[60,17],[75,14.5],[88,14],[94,11.5],[91,15],[103,18.5],[114,21],[120,23],[114,25],[103,27.5],[99,29],[95,28],[78,27],[65,27.5],[55,29],[45,32],[35,36.5],[29,40],[24,39]],\"strands\":[[[17,36.5],[28,31],[25,34],[16,38]],[[19,43],[29,36.5],[34,35.5],[28,40],[19,44]],[[26,45],[34,39],[35,38],[33,42]]],\"lower\":[[98,29],[103,27.5],[110,26],[106,31],[102,39],[96,47],[88,55],[79,60],[72,62],[76,59],[84,54],[91,46],[96,37]]},\"(1, 0)\":{\"opening\":[[24,40],[30,36],[39,32],[49,29],[63,26],[76,26],[91,27],[93,29],[92,36],[87,45],[80,53],[72,58],[63,61],[51,62],[43,62],[36,59],[30,53],[25,47]],\"iris\":[[30,36],[39,32],[49,29],[63,26],[76,26],[75,36],[73,45],[69,52],[64,57],[58,60],[51,62],[43,62],[36,59],[31,54],[29.5,49],[29.5,40]],\"belt\":[[13,37.5],[20,31],[30,25],[40,21],[55,17],[70,14.5],[88,13.5],[94,13],[91,16],[102,20],[116,23],[117,24],[105,26],[96,28],[93,29],[91,27],[76,26],[63,26],[49,29],[39,32],[30,36],[24,40],[21,39]],\"strands\":[[[12,37],[21,31],[25,30],[21,35],[12,39]],[[11,46],[22,37],[28,35],[24,40],[11,47]],[[20,45],[28,39],[31,38],[29,42]]],\"lower\":[[93,29],[96,28],[105,26],[108,25],[103,32],[99,39],[93,47],[85,54],[76,59],[70,62],[72,58],[80,53],[87,45],[92,36]]},\"(-1, 1)\":{\"opening\":[[33,25],[39,24],[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41,60],[38,55],[35,49],[33,42],[33,32]],\"iris\":[[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41.5,60],[41.5,54],[42,46],[43,37],[44,29]],\"belt\":[[12,18],[19,16.5],[28,15],[38,11.5],[42,10.5],[50,10.5],[58,12],[64,14.5],[65,16.5],[65,20],[65,24],[65,29],[65.5,35.5],[62.5,32.5],[59,28],[55,25],[50,24],[45,23.5],[39,24],[33,25],[29,25],[26,24],[22,21],[19,20]],\"strands\":[[[64,19],[70,22],[72,25],[67,23],[64,21]],[[65,27],[69,34],[66,33],[65,30]]],\"lower\":[[29,25],[33,25],[33,32],[33,42],[35,49],[35,55],[32,51],[29,44],[27,36],[25,29],[23,24]],\"nasal_uncertain\":[[53,26],[59,33],[58,38],[56,44],[52,51],[48,56],[44,61],[45,56],[48,49],[51,40],[53,32]]},\"(1, 1)\":{\"opening\":[[33,25],[39,24],[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41,60],[38,55],[35,49],[33,42],[33,32]],\"iris\":[[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41.5,60],[41.5,54],[42,46],[43,37],[44,29]],\"belt\":[[12,18],[19,16.5],[28,15],[38,11.5],[42,10.5],[50,10.5],[58,12],[64,14.5],[65,16.5],[65,20],[65,24],[65,29],[65.5,35.5],[62.5,32.5],[59,28],[55,25],[50,24],[45,23.5],[39,24],[33,25],[29,25],[26,24],[22,21],[19,20]],\"strands\":[[[64,19],[70,22],[72,25],[67,23],[64,21]],[[65,27],[69,34],[66,33],[65,30]]],\"lower\":[[29,25],[33,25],[33,32],[33,42],[35,49],[35,55],[32,51],[29,44],[27,36],[25,29],[23,24]],\"nasal_uncertain\":[[53,26],[59,33],[58,38],[56,44],[52,51],[48,56],[44,61],[45,56],[48,49],[51,40],[53,32]]}}")
 def pm(p,shape):
  a=np.zeros(shape,np.uint8);cv2.fillPoly(a,[np.round(np.array(p)*4).astype(np.int32)],1);return a.astype(bool)
 base={(sg,s):render_lash(parts,sg,s) for sg in [-1,1] for s in [0,1]}
 labels={};belts={}
 for sg in [-1,1]:
  for s in [0,1]:
   key=sg,s;t=A[str(key)];shape=base[key][1].shape;eye=pm(t['opening'],shape);ir=pm(t['iris'],shape);belt=pm(t['belt'],shape);strand=np.logical_or.reduce([pm(p,shape) for p in t['strands']]);lower=pm(t['lower'],shape);conflict=eye&(belt|strand|lower);unc=conflict.copy()
   for m in [eye,ir,belt,strand,lower]:unc|=binary_dilation(m,iterations=4)&~binary_erosion(m,iterations=4)
   if 'nasal_uncertain' in t:unc|=pm(t['nasal_uncertain'],shape)
   lab=np.zeros(shape,np.uint8);lab[eye]=1;lab[eye&ir]=2;lab[belt&~eye]=3;lab[strand&~eye&~belt]=4;lab[lower&~eye&~belt&~strand]=5;lab[unc]=255;labels[key]=lab;belts[key]=belt|strand
   print('PARTITION',key,int(conflict.sum()),int(unc.sum()),[(lab==i).sum().item() for i in range(1,6)],flush=True)

 from scipy.ndimage import map_coordinates
 from scipy.spatial.transform import Rotation
 independent={(t[0],t[1]):t[2:] for t in [[-1,0,0.9911066785547961,0.42720158321347423,1.0713237829820712],[1,0,0.9911066777582898,-0.42720158321347423,1.071322560882691],[-1,1,1.009479413758523,-0.2583910695981623,2.8067592440868054],[1,1,1.009479413758523,-0.2583910695981623,2.8067592440868054]]}
 common=[1.0003741666766985,1.4265005028594893,-0.3246713311550005,-0.23316168376144664]
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 env={}
 for sg in [-1,1]:
  for s in [0,1]:
   lab=labels[sg,s];yy,xx=np.indices(lab.shape);x=(xx+.5)/4+boxes[s][0];y=(yy+.5)/4+400;vv=[]
   for a,b,c in [[1,0,0],independent[sg,s],[common[0],common[3] if s else sg*common[2],common[1]]]:
    xp=(a*x+(1-a)*1248+b-boxes[s][0])*4-.5;yp=(a*y+(1-a)*400+c-400)*4-.5;vv.append(map_coordinates(lab,[yp,xp],order=0,mode='constant',cval=255))
   vv=np.array(vv);yes=np.isin(vv,[3,4]);no=(vv!=255)&~yes;env[sg,s]=(yes.all(0),no.all(0))
   j=7+int(sg>0);ids=base[sg,s][1];req,exc=env[sg,s];print('STABLE',sg,s,int(req.sum()),int((req&(ids!=j)).sum()),int((exc&(ids==j)).sum()),flush=True)
 for sg in [-1,1]:
  j=7+int(sg>0);w=near(sg);fd=render_lash(parts,sg,0,skip=(7,8))[2]-1348;sd=render_lash(parts,sg,1,skip=(7,8))[2]-1270;sy,sn=env[sg,1];fy,fn=env[sg,0];fe=np.isin(base[sg,0][1],[w,w+1]);se=np.isin(base[sg,1][1],[w,w+1]);X=(np.arange(fd.shape[1])+.5)/4;Z=(np.arange(sd.shape[1])+.5)/4;missing=sy&(base[sg,1][1]!=j);cnt=[0,0,0]
  fullfd=base[sg,0][2]-1348;fullsd=base[sg,1][2]-1270;fi=base[sg,0][1]
  for y in np.flatnonzero(missing.any(1)):
   fv=Z[None,:]>fd[y,:,None]+.05;fh=Z[None,:]<fd[y,:,None]-.05;sv=X[:,None]>sd[y,None,:]+.05;sideok=sv&~se[y,None,:];broad=(((fv&~fn[y,:,None]&~fe[y,:,None])|fh)&sideok).any(0);strict=(((fv&fy[y,:,None]&~fe[y,:,None])|fh)&sideok).any(0);lock=(((Z[None,:]<fullfd[y,:,None]-.05)|(fi[y,:,None]==j))&(X[:,None]>fullsd[y,None,:]+.05)).any(0)
   cnt[0]+=int((broad&missing[y]).sum());cnt[1]+=int((strict&missing[y]).sum());cnt[2]+=int((lock&missing[y]).sum())
  print('CORRIDOR',sg,int(missing.sum()),cnt,flush=True)
 trials=[[-1,1,[-21,-3,0,0,0,0,0,9,0,0,0,0,0,0,0,0]],[1,1,[-6,3,0,3,0,0,0,21,0,0,0,0,0,0,0,0]],[-1,2,[-18,0,0,-9,0,0,0,9,-0.21,-0.06,0.03,0.09,0.18,0,-0.06,-0.09]],[1,2,[0,0,-3,-6,0,0,0,21,-0.21,0.06,0.09,0.12,0.03,0,0,0.06]]]
 for sg,mode,p in trials:
  j=7+int(sg>0);w=near(sg);v,f,m,u,n=parts[j];q=project(v,sg)-[1270,400,1348];rows=q[:355].reshape(71,5,3);roots=rows[:,4];tang=np.gradient(roots,axis=0);tang/=np.maximum(np.linalg.norm(tang,axis=1,keepdims=True),1e-9);rel=rows-roots[:,None,:];ys=np.arange(71);centers=np.array([5,12,25,34,43,52,61,67]);weight=np.exp(-.5*((ys[:,None]-centers)/4.5)**2);weight/=weight.sum(1,keepdims=True);gate=np.ones(71);gate[:2]=0;gate[-2:]=0;gate[15:22]=0;gate[13:15]=[.67,.33];gate[22:24]=[.33,.67];gate[2:4]=[.33,.67];gate[-4:-2]=[.67,.33];weight*=gate[:,None];p=np.array(p);a=np.deg2rad(weight@p[:8]);ss=np.exp(weight@p[8:]) if mode==2 else np.ones(71);rot=Rotation.from_rotvec(tang*a[:,None]).as_matrix();new=q.copy();new[:355]=(roots[:,None]+np.einsum('nij,nkj->nki',rot,rel*ss[:,None,None])).reshape(-1,3)
  vv=v+np.c_[(new-q)[:,2],sg*(new-q)[:,0],-(new-q)[:,1]]/rate;ps=list(parts);ps[j]=(vv,f,m,u,n)
  for s in [0,1]:
   b=base[sg,s][1];z=render_lash(ps,sg,s)[1];yes,no=env[sg,s];vis=z==j;print('REJECTED_HINGE',sg,mode,s,int((yes&~vis).sum()),int((no&vis).sum()),int((np.isin(z,[w,w+1])^np.isin(b,[w,w+1])).sum()),int(((z==w+1)^(b==w+1)).sum()),flush=True)
 assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 sys.exit(0)

# Read-only exclusive source partition and exact rejected path replay.
if len(sys.argv)==5 and sys.argv[3]=='--audit-exclusive-source-replay':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)


 from scipy.ndimage import binary_dilation,binary_erosion,shift
 import base64,zlib
 A=json.loads("{\"(-1, 0)\":{\"opening\":[[29,40],[35,36.5],[45,32],[55,29],[65,27.5],[78,27],[95,28],[98,29],[96,37],[91,46],[84,54],[76,59],[65,62],[52,62],[43,60.5],[36,56],[31,50],[28.5,44]],\"iris\":[[35,36],[45,32],[55,29],[65,27.5],[80,27],[80,36],[78,43],[75,51],[70,57],[65,60.5],[58,62],[50,62],[43,60.5],[38,57],[35.5,52],[34.5,44]],\"belt\":[[17,36.5],[25,31],[35,25],[47,20.5],[60,17],[75,14.5],[88,14],[94,11.5],[91,15],[103,18.5],[114,21],[120,23],[114,25],[103,27.5],[99,29],[95,28],[78,27],[65,27.5],[55,29],[45,32],[35,36.5],[29,40],[24,39]],\"strands\":[[[17,36.5],[28,31],[25,34],[16,38]],[[19,43],[29,36.5],[34,35.5],[28,40],[19,44]],[[26,45],[34,39],[35,38],[33,42]]],\"lower\":[[98,29],[103,27.5],[110,26],[106,31],[102,39],[96,47],[88,55],[79,60],[72,62],[76,59],[84,54],[91,46],[96,37]]},\"(1, 0)\":{\"opening\":[[24,40],[30,36],[39,32],[49,29],[63,26],[76,26],[91,27],[93,29],[92,36],[87,45],[80,53],[72,58],[63,61],[51,62],[43,62],[36,59],[30,53],[25,47]],\"iris\":[[30,36],[39,32],[49,29],[63,26],[76,26],[75,36],[73,45],[69,52],[64,57],[58,60],[51,62],[43,62],[36,59],[31,54],[29.5,49],[29.5,40]],\"belt\":[[13,37.5],[20,31],[30,25],[40,21],[55,17],[70,14.5],[88,13.5],[94,13],[91,16],[102,20],[116,23],[117,24],[105,26],[96,28],[93,29],[91,27],[76,26],[63,26],[49,29],[39,32],[30,36],[24,40],[21,39]],\"strands\":[[[12,37],[21,31],[25,30],[21,35],[12,39]],[[11,46],[22,37],[28,35],[24,40],[11,47]],[[20,45],[28,39],[31,38],[29,42]]],\"lower\":[[93,29],[96,28],[105,26],[108,25],[103,32],[99,39],[93,47],[85,54],[76,59],[70,62],[72,58],[80,53],[87,45],[92,36]]},\"(-1, 1)\":{\"opening\":[[33,25],[39,24],[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41,60],[38,55],[35,49],[33,42],[33,32]],\"iris\":[[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41.5,60],[41.5,54],[42,46],[43,37],[44,29]],\"belt\":[[12,18],[19,16.5],[28,15],[38,11.5],[42,10.5],[50,10.5],[58,12],[64,14.5],[65,16.5],[65,20],[65,24],[65,29],[65.5,35.5],[62.5,32.5],[59,28],[55,25],[50,24],[45,23.5],[39,24],[33,25],[29,25],[26,24],[22,21],[19,20]],\"strands\":[[[64,19],[70,22],[72,25],[67,23],[64,21]],[[65,27],[69,34],[66,33],[65,30]]],\"lower\":[[29,25],[33,25],[33,32],[33,42],[35,49],[35,55],[32,51],[29,44],[27,36],[25,29],[23,24]],\"nasal_uncertain\":[[53,26],[59,33],[58,38],[56,44],[52,51],[48,56],[44,61],[45,56],[48,49],[51,40],[53,32]]},\"(1, 1)\":{\"opening\":[[33,25],[39,24],[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41,60],[38,55],[35,49],[33,42],[33,32]],\"iris\":[[45,23.5],[50,24],[53,26],[53,32],[51,40],[48,49],[45,56],[43,61],[41.5,60],[41.5,54],[42,46],[43,37],[44,29]],\"belt\":[[12,18],[19,16.5],[28,15],[38,11.5],[42,10.5],[50,10.5],[58,12],[64,14.5],[65,16.5],[65,20],[65,24],[65,29],[65.5,35.5],[62.5,32.5],[59,28],[55,25],[50,24],[45,23.5],[39,24],[33,25],[29,25],[26,24],[22,21],[19,20]],\"strands\":[[[64,19],[70,22],[72,25],[67,23],[64,21]],[[65,27],[69,34],[66,33],[65,30]]],\"lower\":[[29,25],[33,25],[33,32],[33,42],[35,49],[35,55],[32,51],[29,44],[27,36],[25,29],[23,24]],\"nasal_uncertain\":[[53,26],[59,33],[58,38],[56,44],[52,51],[48,56],[44,61],[45,56],[48,49],[51,40],[53,32]]}}")
 def pm(p,shape):
  a=np.zeros(shape,np.uint8);cv2.fillPoly(a,[np.round(np.array(p)*4).astype(np.int32)],1);return a.astype(bool)
 base={(sg,s):render_lash(parts,sg,s) for sg in [-1,1] for s in [0,1]}
 labels={};belts={}
 for sg in [-1,1]:
  for s in [0,1]:
   key=sg,s;t=A[str(key)];shape=base[key][1].shape;eye=pm(t['opening'],shape);ir=pm(t['iris'],shape);belt=pm(t['belt'],shape);strand=np.logical_or.reduce([pm(p,shape) for p in t['strands']]);lower=pm(t['lower'],shape);conflict=eye&(belt|strand|lower);unc=conflict.copy()
   for m in [eye,ir,belt,strand,lower]:unc|=binary_dilation(m,iterations=4)&~binary_erosion(m,iterations=4)
   if 'nasal_uncertain' in t:unc|=pm(t['nasal_uncertain'],shape)
   lab=np.zeros(shape,np.uint8);lab[eye]=1;lab[eye&ir]=2;lab[belt&~eye]=3;lab[strand&~eye&~belt]=4;lab[lower&~eye&~belt&~strand]=5;lab[unc]=255;labels[key]=lab;belts[key]=belt|strand
   print('PARTITION',key,int(conflict.sum()),int(unc.sum()),[(lab==i).sum().item() for i in range(1,6)],flush=True)
 paths=np.frombuffer(zlib.decompress(base64.b64decode('eNrtV3tIU2EU15VFYBIWGJKWPc0iNbHXyrsyJUqx/EMsxcwew4gE10PL3rZeIvZuURBlUZhiJZVa3CIKIpFqaWkv0roZWbu1XOlyC/Keb+0cL62ImLLvr93fLuee8zu/c8533Nw6P0EhcUrPiEbuflBd/jSVngOcW+qX551m4r4uzN6UvUNgeMmeh5mxQyzSs8jwWR6Fnrp6K+cxN1IVee0Ld2dCTdyx3QF8j9xE9ySLlTOFjf2UE2LmBie3F2dfyuTbtmWE3mi2crVR6eUj+1m54KjHDwPNxfz6WZWcpt3Cwf/bwm+/rVfq+TXf1lqDp7cxvFmd2NCaKvDgB9hpKVizSWj7wI/2H6JQmWvZdwGfnzWnZ1VgKfMT7NR45BRUcxoWF3xXioPxAH7a86dncbl1swPx42cpXobDs8QPw+EZeAJc4pfoq0N3AtFXh+4+srzZ687A8gx4sUKZ8NZiYLqwj0rkChXx2pgPFE/Y4leksVJc+qFyFlzOT6gPjENdYRzqqvPvigSHusI8Q13hvNjXlS2PWFf70hrCxywWOKw/Y9CG6rNaPcE7dHVd9n3oP9g+rlPwB9c1+A99AMcr6ZTH/Ej2CH5MkX75wlMDbx+3yF3ceG/4KG+RT//5I5Phm5Vln2IMIl+k8zleXljE8KQHqe8vV37hK3SPjr7/Vs1wX/Pd7Tnj2njzgdUhs3fWMTw24tXVhHmt5H0pPmYf4to67FCJV2st8wd4kPLL/AfepPzyuH4x/7j+//bI2bHvG7aD9Ebyi/UAPCzzHZVxybOE5DEmxLhuba6e4PUvPo5IGdREcK+6W2NnGj4T+w3qDO+FcSbiT/6ALP+9L4xEn8MjemXpnomEZ8kej/uq+67Dg5YF2HQIfbhz3Tr/wfMGx4Vx4AH3GeAN20N9gPQxrDvII55fv+ufeH4BjucXvtd01fnlLHMKcDynII94TkHesX5AJ472H9Cho7qV0zn2w7nvi6EycW11eI4/m6I8cG5yI8G1y28eKZpqIvgCn9Nvjqq+O/y+nH05f/5sPrn2Kdc+1bX3qRMXvaL7hNJ9KizSJ6x+KO3b6pRVwr6VtP8nq3eMD1crCD53fu9TuUc8CN58siy5/87eBI93Hx15xkTx8zfya8qtjuOWm1cGpv5iB+J6t2TFas1GGw485LW/nhHhY/MTeMNzGXgOqjgUXWcQSV50/Z809Y1+TPLYkqaJ3xtaSvKO5xHopKvMge5Sn397/+yYL3qZeSTIzK9mh9+Xu1c42z4FdYf7vLT3kv26+lpT1YjnItlTJu1foPF7aST79UFhykTtIhPbZxn/B8+3plcZyX4EfmK8MK2sJlUrEDvAD/6ua59y7VP/c28CfvDeBHzivQn4x3uT3H0A8ov3Jsgf3ptcc8p1/uX5AfGCMoU=')),dtype='<f8').reshape(2,2,71,3)
 for variant in [1,2]:
  trial=list(parts)
  for k,sg in enumerate([-1,1]):
   j=7+k;v,f,m,u,n=parts[j];q=project(v,sg)-[1270,400,1348];rows=q[:355].reshape(71,5,3);path=paths[variant-1,k];new=q.copy();t=np.linspace(0,1,5)[None,:,None];edge=rows[:,0];rootq=rows[:,4]
   if variant==1:new[:355]=(rows+path[:,None,:]*np.array([1,.75,.5,.25,0])[None,:,None]).reshape(-1,3)
   else:
    line=(1-t)*(edge+path)[:,None,:]+t*rootq[:,None,:];oldline=(1-t)*edge[:,None,:]+t*rootq[:,None,:];bend=rows-oldline;blend=np.clip(np.linalg.norm(path,axis=1)/2,0,1)[:,None,None]*.6;new[:355]=(line+(1-blend)*bend).reshape(-1,3)
   vv=v+np.c_[(new-q)[:,2],sg*(new-q)[:,0],-(new-q)[:,1]]/rate;trial[j]=(vv,f,m,u,n)
  for sg in [-1,1]:
   j=7+int(sg>0);w=near(sg)
   for s in [0,1]:
    key=sg,s;ib=base[key][1];ic=render_lash(trial,sg,s)[1];lab=labels[key];target=np.isin(lab,[3,4]);not_lash=(lab!=255)&~target;err=[int((target&(ids!=j)).sum()+(not_lash&(ids==j)).sum()) for ids in [ib,ic]]
    print('REJECTED_TRIAL',variant,key,err,int((np.isin(ib,[w,w+1])^np.isin(ic,[w,w+1])).sum()),int(((ib==w+1)^(ic==w+1)).sum()),flush=True)
 for sg in [-1,1]:
  w=near(sg);j=7+int(sg>0);target=np.isin(labels[sg,1],[3,4]);fm=binary_dilation(belts[sg,0],iterations=4);sm=binary_dilation(belts[sg,1],iterations=4);fe=np.isin(base[sg,0][1],[w,w+1]);se=np.isin(base[sg,1][1],[w,w+1]);newfe=np.isin(labels[sg,0],[1,2]);newse=np.isin(labels[sg,1],[1,2]);X=(np.arange(fm.shape[1])+.5)/4;Z=(np.arange(sm.shape[1])+.5)/4
  def count(tar,sa,fd,sd,fep,sep):
   missing=tar&(base[sg,1][1]!=j);possible=np.zeros_like(tar)
   for y in np.flatnonzero(missing.any(axis=1)):
    fv=Z[None,:]>fd[y,:,None]+.05;sv=X[:,None]>sd[y,None,:]+.05;fh=Z[None,:]<fd[y,:,None]-.05;possible[y]=np.any(((fv&fm[y,:,None]&~fep[y,:,None])|fh)&sv&sa[y,None,:]&~sep[y,None,:],axis=0)
   return int(missing.sum()),int((possible&missing).sum())
  for name,extra,fep,sep in [('protected',(),fe,se),('source_eye_only',(),newfe,newse),('without_near_skin',(1+int(sg>0),),fe,se),('without_body',(0,),fe,se),('without_eyes',(3,4,5,6),fe,se),('without_skin',(0,1,2),fe,se)]:
   fd=render_lash(parts,sg,0,skip=(7,8)+extra)[2]-1348;sd=render_lash(parts,sg,1,skip=(7,8)+extra)[2]-1270;print('FEAS',sg,name,count(target,sm,fd,sd,fep,sep),flush=True)
  fd=render_lash(parts,sg,0,skip=(7,8))[2]-1348;sd=render_lash(parts,sg,1,skip=(7,8))[2]-1270
  for dytest in [-3,0,3]:
   tar=shift(target.astype(np.uint8),(dytest*4,0),order=0,mode='constant',cval=0).astype(bool);sa=shift(sm.astype(np.uint8),(dytest*4,0),order=0,mode='constant',cval=0).astype(bool);print('SENSITIVITY',sg,dytest,count(tar,sa,fd,sd,fe,se),flush=True)
 assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
 sys.exit(0)

# Read-only current fine-strand corridor audit.
if len(sys.argv)==5 and sys.argv[3]=='--audit-current-strand-corridor':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='a33a4b701040582f9a98a079eee6e30b52edbc43e59e4aebd9155a5fb86e9f56'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)

 traces=json.loads("[{\"sign\":-1,\"side\":0,\"belt\":[[16,37.5],[24,32],[35,26],[45,21.5],[55,18],[65,15],[75,14],[85,13.2],[91,12.5],[95,16],[104,18.3],[114,21],[119,23.5],[114,26],[102,27.5],[98,28],[95,27],[80,27],[65,28],[52,30.5],[41,34],[33,37.5],[25,40],[23,39],[19,39]],\"strands\":[[[16,38],[23,34],[29,33],[21,39],[16,38]],[[16,44],[25,38],[32,37],[25,41],[16,44]],[[25,44],[32,39],[37,37],[31,41],[25,44]]]},{\"sign\":-1,\"side\":1,\"belt\":[[12,18],[22,16.5],[32,14],[39,10.5],[45,10],[51,10.3],[57,11.5],[63,13.5],[66,16],[66,19],[72,25],[66,24.5],[66,37.5],[63,34],[60,29],[56,25],[51,22],[45,22],[39,23],[34,25],[32,26],[27,25],[25,23],[20,20]],\"strands\":[[[65,19],[71,23],[73,25],[70,24],[65,21]],[[65,27],[69,34],[66,33],[65,30]]]},{\"sign\":1,\"side\":0,\"belt\":[[13,36.5],[22,30],[33,24.5],[44,20],[54,16.5],[64,15],[74,14.5],[85,13.5],[90,13],[95,16],[104,18],[114,21],[118,23],[111,26],[100,27.5],[93,26.5],[79,26],[65,27],[50,29],[39,33],[31,36],[24,39],[20,38],[16,38]],\"strands\":[[[12,38],[21,32],[26,32],[19,38],[12,38]],[[11,46],[21,39],[28,36],[23,41],[11,46]],[[21,45],[28,39],[34,36],[29,41],[21,45]]]},{\"sign\":1,\"side\":1,\"belt\":[[12,18],[22,16.5],[32,14],[39,10.5],[45,10],[51,10.3],[57,11.5],[63,13.5],[66,16],[66,19],[72,25],[66,24.5],[66,37.5],[63,34],[60,29],[56,25],[51,22],[45,22],[39,23],[34,25],[32,26],[27,25],[25,23],[20,20]],\"strands\":[[[65,19],[71,23],[73,25],[70,24],[65,21]],[[65,27],[69,34],[66,33],[65,30]]]}]")
 def pm(poly,shape):
  m=np.zeros(shape,np.uint8);cv2.fillPoly(m,[np.round(np.array(poly)*4).astype(np.int32)],1);return m.astype(bool)
 points=[[16,38],[16,44],[25,44],[11,46],[21,45],[20,40],[25,40],[30,39],[22,42],[28,41],[32,37]]
 for sg in [-1,1]:
  fr=render_lash(parts,sg,0,skip=(7,8));si=render_lash(parts,sg,1,skip=(7,8));fd=fr[2]-1348;sd=si[2]-1270;ts=next(t for t in traces if t['sign']==sg and t['side']==1);target=pm(ts['belt'],si[1].shape)|np.logical_or.reduce([pm(t,si[1].shape) for t in ts['strands']]);rows=[]
  for x,y in points:
   ix=int(x*4);iy=int(y*4);z=fd[iy,ix]+np.arange(.125,8.001,.125);iz=np.floor(z*4).astype(int);inside=(iz>=0)&(iz<sd.shape[1]);iz=np.clip(iz,0,sd.shape[1]-1);hidden=x<sd[iy,iz]-.05;ok=inside&(hidden|target[iy,iz]);rows.append(dict(x=x,y=y,front_depth=float(fd[iy,ix]),compatible_depths=z[ok].tolist()))
  print(json.dumps(dict(sign=sg,compatible_points=sum(bool(t['compatible_depths']) for t in rows),points=rows)),flush=True)
 sys.exit(0)

# Read-only feasibility screen for upper lash attachment corridor.
if len(sys.argv)==5 and sys.argv[3]=='--audit-lash-feasibility':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='df1e78914e8e1e8a9ea6f5d36e94885447a15ba0704987a6602fbacc8b1cf06c'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)

 traces=json.loads("[{\"sign\":-1,\"side\":0,\"belt\":[[16,37.5],[24,32],[35,26],[45,21.5],[55,18],[65,15],[75,14],[85,13.2],[91,12.5],[95,16],[104,18.3],[114,21],[119,23.5],[114,26],[102,27.5],[98,28],[95,27],[80,27],[65,28],[52,30.5],[41,34],[33,37.5],[25,40],[23,39],[19,39]],\"strands\":[[[16,38],[23,34],[29,33],[21,39],[16,38]],[[16,44],[25,38],[32,37],[25,41],[16,44]],[[25,44],[32,39],[37,37],[31,41],[25,44]]]},{\"sign\":-1,\"side\":1,\"belt\":[[12,18],[22,16.5],[32,14],[39,10.5],[45,10],[51,10.3],[57,11.5],[63,13.5],[66,16],[66,19],[72,25],[66,24.5],[66,37.5],[63,34],[60,29],[56,25],[51,22],[45,22],[39,23],[34,25],[32,26],[27,25],[25,23],[20,20]],\"strands\":[[[65,19],[71,23],[73,25],[70,24],[65,21]],[[65,27],[69,34],[66,33],[65,30]]]},{\"sign\":1,\"side\":0,\"belt\":[[13,36.5],[22,30],[33,24.5],[44,20],[54,16.5],[64,15],[74,14.5],[85,13.5],[90,13],[95,16],[104,18],[114,21],[118,23],[111,26],[100,27.5],[93,26.5],[79,26],[65,27],[50,29],[39,33],[31,36],[24,39],[20,38],[16,38]],\"strands\":[[[12,38],[21,32],[26,32],[19,38],[12,38]],[[11,46],[21,39],[28,36],[23,41],[11,46]],[[21,45],[28,39],[34,36],[29,41],[21,45]]]},{\"sign\":1,\"side\":1,\"belt\":[[12,18],[22,16.5],[32,14],[39,10.5],[45,10],[51,10.3],[57,11.5],[63,13.5],[66,16],[66,19],[72,25],[66,24.5],[66,37.5],[63,34],[60,29],[56,25],[51,22],[45,22],[39,23],[34,25],[32,26],[27,25],[25,23],[20,20]],\"strands\":[[[65,19],[71,23],[73,25],[70,24],[65,21]],[[65,27],[69,34],[66,33],[65,30]]]}]")
 def pm(poly,shape):
  m=np.zeros(shape,np.uint8);cv2.fillPoly(m,[np.round(np.array(poly)*4).astype(np.int32)],1);return m.astype(bool)
 for sg in [-1,1]:
  j=7+int(sg>0);a=render_lash(parts,sg,1);b=render_lash(parts,sg,0);ts=next(t for t in traces if t['sign']==sg and t['side']==1);tf=next(t for t in traces if t['sign']==sg and t['side']==0)
  side=pm(ts['belt'],a[1].shape);frontmask=pm(tf['belt'],b[1].shape)|np.logical_or.reduce([pm(p,b[1].shape) for p in tf['strands']]);yy,xx=np.indices(side.shape);missing=side&(a[1]!=j);ear=missing&(xx/4<30);frontdep=render_lash(parts,sg,0,skip=(7,8))[2]-1348;sidedep=render_lash(parts,sg,1,skip=(7,8))[2]-1270;stats={}
  for name,mask in [('all',missing),('ear',ear)]:
   sy,sx=np.where(mask);d=sidedep[sy,sx];has=(d>-1e5);sy,sx,d=sy[has],sx[has],d[has];z=(sx+.5)/4;steps=np.arange(.125,4.001,.125);x=d[:,None]+steps;fi=np.floor(x*4).astype(int);inside=(fi>=0)&(fi<frontdep.shape[1]);fi=np.clip(fi,0,frontdep.shape[1]-1);covered=inside&frontmask[sy[:,None],fi];hidden=inside&(z[:,None]<frontdep[sy[:,None],fi]-.05);ok=(covered|hidden).any(1);stats[name]=dict(missing_samples=int(mask.sum()),with_side_surface=len(sy),feasible_sampled=int(ok.sum()),incompatible_sampled=int((~ok).sum()),covered_sampled=int(covered.any(1).sum()),hidden_sampled=int(hidden.any(1).sum()))
  print(json.dumps(dict(sign=sg,regions=stats)),flush=True)
 sys.exit(0)

# Stage01 coupled iris/sclera depth refinement; exact input and output guards.
if len(sys.argv)==5 and sys.argv[3]=='--from-coupled-iris-baseline':
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)=='79924934cc7de6de3bb683cf4ed0b38391eb08484cba7bc5cbc118f8423d8e0d'
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)

 from scipy.sparse import coo_matrix,csr_matrix
 from scipy.ndimage import gaussian_filter1d
 import tempfile
 profile={'iris':[[45,24],[50,23.5],[53,25],[53.5,31],[52,39],[49,48],[47,54],[44.5,60],[43,61],[41.5,60],[41.5,54],[42,46],[43,38],[44,29]]}
 def poly_mask(p,shape):
  a=np.zeros(shape,np.uint8);cv2.fillPoly(a,[np.round(np.array(p)*4).astype(np.int32)],1);return a.astype(bool)
 def limits(m):
  return np.array([(np.flatnonzero(row)[0]/4,(np.flatnonzero(row)[-1]+1)/4) if row.any() else (np.nan,np.nan) for row in m])
 base={(sg,side):render_lash(parts,sg,side) for sg in [-1,1] for side in [0,1]}
 y=np.arange(280)/4+.125;limit=np.array([limits(base[sg,1][1]==near(sg)+1) for sg in [-1,1]]);valid=np.isfinite(limit).all((0,2));avg=np.zeros((280,2));avg[valid]=limit[:,valid].mean(0);ref_lim=limits(poly_mask(profile['iris'],base[1,1][1].shape));valid&=np.isfinite(ref_lim).all(1)&(y>=30)&(y<=60)
 by=y[valid];src=avg[valid];dst=ref_lim[valid];delta=gaussian_filter1d(dst-src,4,axis=0)
 def interp_support(sg):
  w=near(sg);i=w+1;qw=project(parts[w][0],sg)-[1270,400,1348];qi=project(parts[i][0],sg)-[1270,400,1348];f=parts[w][1];a=qw[f];mat=np.stack([a[:,0,:2]-a[:,2,:2],a[:,1,:2]-a[:,2,:2]],2);ok=abs(np.linalg.det(mat))>1e-10;f=f[ok];a=a[ok];inv=np.linalg.inv(mat[ok]);polys=shapely.polygons(a[:,:,:2]);tree=STRtree(polys);p=shapely.points(qi[:,:2]);pair=tree.query(p,predicate='intersects');pi,fi=pair;ww=np.einsum('nij,nj->ni',inv[fi],qi[pi,:2]-a[fi,2,:2]);ww=np.c_[ww,1-ww.sum(1)];z=np.einsum('ij,ij->i',ww,a[fi,:,2]);order=np.lexsort((-z,pi));pp=pi[order];_,k=np.unique(pp,return_index=True);sel=order[k];idx=pi[sel];assert len(idx)==len(qi),(len(idx),len(qi));M=csr_matrix((ww[sel].ravel(),(np.repeat(idx,3),f[fi[sel]].ravel())),shape=(len(qi),len(qw)));return M,qw,qi
 def target_field(sg,qw,qi):
  x,yy,z=qw.T;lo=np.interp(yy,by,src[:,0]);hi=np.interp(yy,by,src[:,1]);dlo=np.interp(yy,by,delta[:,0]);dhi=np.minimum(np.interp(yy,by,delta[:,1]),0);t=np.clip((z-lo)/np.maximum(hi-lo,1),0,1);dz=dlo*(1-t)+dhi*t;dz*=np.clip((hi+3-z)/3,0,1)
  cx=(qi[:,0].max()+qi[:,0].min())/2;cy=(qi[:,1].max()+qi[:,1].min())/2;r=np.sqrt(((x-cx)/22)**2+((yy-cy)/21.8)**2);weight=np.clip((1.5-r)/.45,0,1);weight=weight*weight*(3-2*weight);vertical=np.clip((yy-24)/6,0,1)*np.clip((64-yy)/4,0,1);dz*=weight*vertical;dz[:40]=0
  return dz
 def solve(sg):
  w=near(sg);i=w+1;p=1+int(sg>0);l=7+int(sg>0);M,qw,qi=interp_support(sg);target=target_field(sg,qw,qi);N=len(qw);mov=np.abs(target)>.005;mov[:40]=False;target[~mov]=0
  qs=[project(v,sg)-[1270,400,1348] for v,*_ in parts];polys={};faces={};xyz={};inv={};matrices={w:csr_matrix(np.eye(N)),i:M};rr=[];cc=[];dd=[];bb=[];stats={}
  for j in [0,p,w,i,l]:
   f=parts[j][1];a=qs[j][f];sel=(a[:,:,0].max(1)>5)&(a[:,:,0].min(1)<115)&(a[:,:,1].max(1)>10)&(a[:,:,1].min(1)<75);f=f[sel];a=a[sel];mat=np.stack([a[:,0,:2]-a[:,2,:2],a[:,1,:2]-a[:,2,:2]],2);ok=abs(np.linalg.det(mat))>1e-10;faces[j]=f[ok];xyz[j]=a[ok];inv[j]=np.linalg.inv(mat[ok]);polys[j]=shapely.polygons(a[ok,:,:2])
  def add(c,v,b):
   rr.extend([len(bb)]*len(c));cc.extend(c);dd.extend(v);bb.append(b)
  def rows_for(j,ids,weight):
   if j==w:return csr_matrix((weight.ravel(),(np.repeat(np.arange(len(ids)),3),ids.ravel())),shape=(len(ids),N))
   if j==i:
    a=csr_matrix((weight.ravel(),(np.repeat(np.arange(len(ids)),3),ids.ravel())),shape=(len(ids),len(qi)));return a@M
   return csr_matrix((len(ids),N))
  for ja,jb in [(w,0),(w,p),(w,l),(w,i),(i,0),(i,p),(i,l),(w,w),(i,i)]:
   aa=faces[ja];ab=faces[jb];support_mov=mov if ja==w else np.asarray(abs(M)@mov.astype(float)).ravel()>1e-8;idx=np.flatnonzero(support_mov[aa].any(1));pair=STRtree(polys[jb]).query(polys[ja][idx],predicate='intersects');ia=idx[pair[0]];ib=pair[1]
   if ja==jb:
    keep=(ia<ib)&(~np.any(aa[ia,:,None]==ab[ib,None,:],axis=(1,2)));ia=ia[keep];ib=ib[keep]
   inter=shapely.intersection(polys[ja][ia],polys[jb][ib]);xy,ii=shapely.get_coordinates(inter,return_index=True);ia=ia[ii];ib=ib[ii];wa=np.einsum('nij,nj->ni',inv[ja][ia],xy-xyz[ja][ia,2,:2]);wa=np.c_[wa,1-wa.sum(1)];wb=np.einsum('nij,nj->ni',inv[jb][ib],xy-xyz[jb][ib,2,:2]);wb=np.c_[wb,1-wb.sum(1)];gap=np.einsum('ij,ij->i',wa,xyz[ja][ia,:,2])-np.einsum('ij,ij->i',wb,xyz[jb][ib,:,2]);sgn=np.where(gap>=0,1.,-1.);A=(rows_for(ja,aa[ia],wa)-rows_for(jb,ab[ib],wb)).multiply(-sgn[:,None]).tocoo();bound=np.maximum(0,np.abs(gap)-np.minimum(.02,np.abs(gap)));start=len(bb);rr.extend((A.row+start).tolist());cc.extend(A.col.tolist());dd.extend(A.data.tolist());bb.extend(bound.tolist());stats[f'{ja}-{jb}']=len(bound)
  for j,mat in [(w,matrices[w]),(i,matrices[i])]:
   f=parts[j][1];q=qs[j];tri=q[f];nn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);coef=[]
   for k in range(3):
    unit=tri.copy();unit[:,:,2]=0;unit[:,k,2]=1;nc=np.cross(unit[:,1]-unit[:,0],unit[:,2]-unit[:,0]);nc[:,2]=0;coef.append(np.einsum('ij,ij->i',nn,nc))
   A=-rows_for(j,f,np.array(coef).T);A=A.tocoo();start=len(bb);rr.extend((A.row+start).tolist());cc.extend(A.col.tolist());dd.extend(A.data.tolist());bb.extend((.8*np.einsum('ij,ij->i',nn,nn)).tolist())
  edges=np.unique(np.sort(np.vstack([parts[w][1][:,[0,1]],parts[w][1][:,[1,2]],parts[w][1][:,[2,0]]]),1),axis=0)
  for a,b in edges:
   if not (mov[a] or mov[b]):continue
   lim=min(.75,abs(target[a]-target[b])+.15);add([a,b],[1,-1],lim);add([a,b],[-1,1],lim)
  for k in range(N):add([k,N+k],[1,-1],target[k]);add([k,N+k],[-1,-1],-target[k])
  A=coo_matrix((dd,(rr,cc)),shape=(len(bb),2*N)).tocsr();bounds=[(min(0,float(t)),max(0,float(t))) if m else (0,0) for t,m in zip(target,mov)]+[(0,None)]*N;res=linprog(np.r_[np.zeros(N),np.ones(N)],A_ub=A,b_ub=np.array(bb),bounds=bounds,method='highs');assert res.success,res.message;d=res.x[:N]
  ps=list(parts)
  for j,dd in [(w,d),(i,M@d)]:
   v,f,m,uv,n=parts[j];vv=v.copy();vv[:,0]+=dd/rate;ps[j]=(vv,f,m,uv,n)
  return ps
 ps=list(parts)
 for sg in [-1,1]:
  pp=solve(sg)
  for j in [near(sg),near(sg)+1]:ps[j]=pp[j]
 cg=copy.deepcopy(G);cb=bytearray(B);changes=[];geom=[]
 for j in [3,4,5,6]:
  v,f,m,uv,n=parts[j];vv=ps[j][0];r=rec[j];mats=r['skin_matrix'][:,:3,:3];d=np.linalg.solve(mats,(vv-v)[...,None])[...,0];pr=cg['meshes'][r['mesh']]['primitives'][r['primitive']];at=pr['attributes'];p0=get(G,B,at['POSITION']);p1=(p0+d).astype('<f4');changed=np.any(p0!=p1,axis=1)
  def fac(x):return np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
  a,b=fac(p0.astype(float)),fac(p1.astype(float));an=np.linalg.norm(a,axis=1);bn=np.linalg.norm(b,axis=1);dot=np.einsum('ij,ij->i',a,b)
  assert not np.any((bn<1e-15)&(an>=1e-15)) and not np.any(dot<0)
  n0=get(G,B,at['NORMAL']);dn=np.zeros_like(n0,dtype=float);aa=a/np.maximum(an[:,None],1e-30);bb=b/np.maximum(bn[:,None],1e-30);dd=bb-aa;cnt=np.zeros(len(v))
  for k in range(3):np.add.at(dn,f[:,k],dd);np.add.at(cnt,f[:,k],1)
  n1=n0.copy();nn=n0[changed]+dn[changed]/np.maximum(cnt[changed,None],1);n1[changed]=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-30)
  if j in [3,5]:assert np.array_equal(p1[:40],p0[:40]) and np.array_equal(n1[:40],n0[:40])
  for key,x in [('POSITION',p1),('NORMAL',n1)]:
   ac=cg['accessors'][at[key]];bv=cg['bufferViews'][ac['bufferView']];assert bv.get('byteStride',12)==12;off=bv.get('byteOffset',0)+ac.get('byteOffset',0);cb[off:off+x.nbytes]=x.tobytes();changes.append(ac['bufferView'])
   if 'min' in ac:ac['min']=x.min(0).tolist();ac['max']=x.max(0).tolist()
 j=json.dumps(cg,separators=(',',':')).encode();j+=b' '*(-len(j)%4);cb+=b'\0'*(-len(cb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(j)+len(cb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(cb),b'BIN\0')+cb
 assert sha(payload)=='df1e78914e8e1e8a9ea6f5d36e94885447a15ba0704987a6602fbacc8b1cf06c',sha(payload)
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'diagnostic.glb';p.write_bytes(payload);rr=p.read_bytes()
 rg,rb=unpack(rr);rp,rt,_=load(rg,rb);tex.update(rt);assert rb[:len(OB)]==OB and all(B[x.get('byteOffset',0):x.get('byteOffset',0)+x['byteLength']]==rb[x.get('byteOffset',0):x.get('byteOffset',0)+x['byteLength']] for i,x in enumerate(G['bufferViews']) if i not in changes)
 clean=copy.deepcopy(rg)
 for a,b in zip(clean['accessors'],G['accessors']):
  if a['bufferView'] in changes:
   for key in ['min','max']:
    if key in b:a[key]=b[key]
 assert clean==G
 for sg in [-1,1]:
  w=near(sg);i=w+1;j=7+int(sg>0);M,qw,qi=interp_support(sg);qwa=project(rp[w][0],sg)-[1270,400,1348];qia=project(rp[i][0],sg)-[1270,400,1348];assert abs((qia[:,2]-M@qwa[:,2])-(qi[:,2]-M@qw[:,2])).max()<1e-5
  for angle in range(0,91,5):
   a=render_lash(parts,sg,int(angle==90),angle=angle if 0<angle<90 else None)[1];b=render_lash(rp,sg,int(angle==90),angle=angle if 0<angle<90 else None)[1]
   assert np.array_equal(np.isin(a,[w,i]),np.isin(b,[w,i])) and not np.any((a!=-1)&(b==-1)) and not np.any((a==j)&(b!=j))
   if angle==0:assert np.array_equal(a==i,b==i)
   if angle==90:assert not np.any(np.isin(b,[near(-sg),near(-sg)+1]))
 p=out/'diagnostic.glb';assert not p.exists() or sha(p.read_bytes())==sha(rr),'Refuse to overwrite differing file';p.write_bytes(rr);assert sha(p.read_bytes())==sha(rr);print('SAVED',sha(rr),len(rr),flush=True)
 sys.exit(0)

# Stage01 constrained lash depth reconstruction. Original fixed registration,
# actual front/profile RGB raster, largest connected main-pigment boundary.
# Input exact preceding model; reproduce adopted SHA before writing.
if len(sys.argv)==5 and sys.argv[3] in ('--from-lash-depth-baseline','--from-upper-profile-baseline'):
 upper_profile_mode=sys.argv[3]=='--from-upper-profile-baseline'
 from scipy.ndimage import gaussian_filter1d
 from scipy.sparse import coo_matrix
 from scipy.optimize import linprog
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes();assert sha(raw)==('f9268262a7ebc169caeb5c01f104e66372e2ac53ffba90fb275b8f73a407ee2d' if upper_profile_mode else '7cbb362e3fe9511ee1f56f9644845d74c5fdcf2640819c001cc2ff30c79b5134')
 assert [sha((root/p).read_bytes()) for p in names[:3]]==['381863f5152ba8a7e0983af17758f9829eec321a94984e05c5515d6142b3a4c3','a0e58b66474b658a63b79f876e2566cb731573d6c7b60496567efc95ffd39cc9','d2318a58a6b2bd0626a29cec26491589a4e1ef24e1b33a89babec1b90651ef22']
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B);assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 boxes=[(1270,400,1400,470),(1348,400,1432,470)]
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 @njit
 def raster_lash(q,f,uv,tex,dep,rgb,ids,m):
  H,W=dep.shape;th,tw=tex.shape[:2]
  for a,b,c in f:
   x0,y0,z0=q[a];x1,y1,z1=q[b];x2,y2,z2=q[c];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
   if abs(d)<1e-10:continue
   for y in range(max(0,int(np.floor(min(y0,y1,y2)))),min(H-1,int(np.ceil(max(y0,y1,y2))))+1):
    for x in range(max(0,int(np.floor(min(x0,x1,x2)))),min(W-1,int(np.ceil(max(x0,x1,x2))))+1):
     u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d;t=1-u-w
     if min(u,w,t)<-1e-7:continue
     z=u*z0+w*z1+t*z2
     if z<=dep[y,x]:continue
     dep[y,x]=z;ids[y,x]=m;tx=(u*uv[a,0]+w*uv[b,0]+t*uv[c,0])*tw-.5;ty=(u*uv[a,1]+w*uv[b,1]+t*uv[c,1])*th-.5;ix=int(np.floor(tx));iy=int(np.floor(ty));fx=tx-ix;fy=ty-iy
     for ch in range(3):rgb[y,x,ch]=np.uint8((1-fx)*(1-fy)*tex[iy%th,ix%tw,ch]+fx*(1-fy)*tex[iy%th,(ix+1)%tw,ch]+(1-fx)*fy*tex[(iy+1)%th,ix%tw,ch]+fx*fy*tex[(iy+1)%th,(ix+1)%tw,ch])
 def render_lash(ps,sg,side=0,angle=None,skip=(),zoom=4):
  box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
  for i,(v,f,m,uv,no) in enumerate(ps):
   if i in skip:continue
   p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
   if angle is not None:
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
   q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster_lash(q,f[keep],uv,tex[m],z,rgb,ids,i)
  return rgb,ids,z
 refs={}
 for sg in [-1,1]:
  for side in [0,1]:
   im=Image.open(root/('ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg>0 else 'ph3_00084_.png'))).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;box=boxes[side];refs[sg,side]=np.array(im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST))
 def near(sg):return 3+2*int(sg>0)
 def dark(rgb,side):
  r,g,b=rgb.astype(float).transpose(2,0,1);yy,xx=np.indices(r.shape)
  return (r<135)&(g<70)&(b<70)&(r>b*1.18)&(yy>=9*4)&(yy<64*4)&(xx>=5*4)&(xx<(70 if side else 125)*4)
 def main_dark(rgb,side):
  m=dark(rgb,side);n,l,s,c=cv2.connectedComponentsWithStats(m.astype(np.uint8),8);return l==1+np.argmax(s[1:,4])
 def split(m,side):
  yy,xx=np.indices(m.shape);x=xx/4;y=yy/4
  up=m & ((y<25+np.clip((x-35)*.45,0,14)) if side else ((y<38)&((x<90)|(y<29))))
  return up,m&~up
 def top(m):
  return np.array([np.flatnonzero(m[:,i])[0]/4 if m[:,i].any() else np.nan for i in range(m.shape[1])])
 base2={};tar={}
 for sg in [-1,1]:
  for side in [0,1]:
   base2[sg,side]=split(main_dark(render_lash(parts,sg,side)[0],side),side)[0];tar[sg,side]=split(main_dark(refs[sg,side],side),side)[0]
 def warp(sg):
  j=7+int(sg>0);v,f,m,u,n=parts[j];q=(project(v,sg)-[1270,400,1348]).reshape(-1,5,3);old=q.copy();a=q[:70,0];xx,yy,zz=a.T
  def sample(vec,pos):
   k=np.flatnonzero(np.isfinite(vec));return np.interp(pos*4,k,vec[k])
  front_delta=sample(top(tar[sg,0]),xx)-sample(top(base2[sg,0]),xx)
  side_delta=sample(top(tar[sg,1]),zz)-sample(top(base2[sg,1]),zz)
  wf=np.exp(-.5*((yy-sample(top(base2[sg,0]),xx))/2)**2);ws=np.exp(-.5*((yy-sample(top(base2[sg,1]),zz))/2)**2)
  dy=(wf*np.clip(front_delta,-5,5)+ws*np.clip(side_delta,-5,5))/(wf+ws+.7)
  def edges(mask):
   return np.array([(np.flatnonzero(row)[0]/4,np.flatnonzero(row)[-1]/4) if row.any() else (np.nan,np.nan) for row in mask]).T
  e=edges(base2[sg,1]);t=edges(tar[sg,1]);lo,hi=sample(e[0],yy),sample(e[1],yy);tl,th=sample(t[0],yy),sample(t[1],yy);wl=np.exp(-.5*((zz-lo)/3)**2);wr=np.exp(-.5*((zz-hi)/3)**2)
  dz=(wl*np.clip(tl-lo,-7,7)+wr*np.clip(th-hi,-7,7))/(wl+wr+.6)
  e=edges(base2[sg,0]);t=edges(tar[sg,0]);lo,hi=sample(e[0],yy),sample(e[1],yy);tl,th=sample(t[0],yy),sample(t[1],yy);wl=np.exp(-.5*((xx-lo)/3)**2);wr=np.exp(-.5*((xx-hi)/3)**2);dx0=(wl*np.clip(tl-lo,-5,5)+wr*np.clip(th-hi,-5,5))/(wl+wr+.6)
  d=np.stack([dx0,dy,dz],1);d=gaussian_filter1d(d,2,axis=0);d*=.85
  q[:70]+=d[:,None,:]*np.array([1,.75,.45,.15,0])[None,:,None]
  diff=(q-old).reshape(-1,3);vv=v+np.c_[diff[:,2],sg*diff[:,0],-diff[:,1]]/rate
  return (vv,f,m,u,n),d
 def upper_target(sg,q):
  y=q[:350:5,1];x=q[:350:5,2];m=tar[sg,1]
  hi=np.array([np.flatnonzero(r).max()/4 if r.any() else np.nan for r in m]);ok=np.isfinite(hi)
  right=np.interp(y*4,np.flatnonzero(ok),hi[ok]);w=np.exp(-.5*((y-15.0)/2.0)**2)
  d=np.clip(right-x,0,10)*w;d=gaussian_filter1d(d,2);z=q[:,2].copy()
  z[:350]+=(d[:,None]*np.array([1,.75,.45,.15,0])[None,:]).ravel()
  return z
 def depth_solve(sg):
  j=7+int(sg>0);v,f,m,u,n=parts[j];original=project(v,sg)-[1270,400,1348];target=original.copy();target[:,2]=upper_target(sg,original) if upper_profile_mode else (project(warp(sg)[0][0],sg)-[1270,400,1348])[:,2];q=target.copy();N=len(v);target_z=target[:,2].copy();fixed=np.arange(N)%5==4;fixed[350:]=True
  q[fixed]=original[fixed];a=q[f];mat=np.stack([a[:,0,:2]-a[:,2,:2],a[:,1,:2]-a[:,2,:2]],2);valid=abs(np.linalg.det(mat))>1e-9;ff=f[valid];a=a[valid];inv=np.linalg.inv(mat[valid]);polys=shapely.polygons(a[:,:,:2]);rr=[];cc=[];dd=[];bb=[];stats={}
  def add(cols,vals,b):
   rr.extend([len(bb)]*len(cols));cc.extend(cols);dd.extend(vals);bb.append(b)
  for k in [0,1+int(sg>0),near(sg),near(sg)+1]:
   qk=project(parts[k][0],sg)-[1270,400,1348];fk=parts[k][1];ak=qk[fk];lo=a[:,:,:2].min((0,1));hi=a[:,:,:2].max((0,1));sel=((ak[:,:,:2].max(1)>=lo)&(ak[:,:,:2].min(1)<=hi)).all(1);ak=ak[sel];mk=np.stack([ak[:,0,:2]-ak[:,2,:2],ak[:,1,:2]-ak[:,2,:2]],2);ok=abs(np.linalg.det(mk))>1e-9;ak=ak[ok];ik=np.linalg.inv(mk[ok]);pk=shapely.polygons(ak[:,:,:2]);pairs=STRtree(pk).query(polys,predicate='intersects');ia,ib=pairs;inter=shapely.intersection(polys[ia],pk[ib]);xy,ii=shapely.get_coordinates(inter,return_index=True);ia=ia[ii];ib=ib[ii];wa=np.einsum('nij,nj->ni',inv[ia],xy-a[ia,2,:2]);wa=np.c_[wa,1-wa.sum(1)];wb=np.einsum('nij,nj->ni',ik[ib],xy-ak[ib,2,:2]);wb=np.c_[wb,1-wb.sum(1)];z=np.einsum('ij,ij->i',wb,ak[ib,:,2]);start=len(bb)
   for idx,w,depth in zip(ia,wa,z):
    ids=ff[idx]
    if fixed[ids].all():continue
    if np.sum(w[~fixed[ids]])<1e-8:continue
    add(ids.tolist(),(-w).tolist(),-float(depth)-.005*float(np.sum(w[~fixed[ids]])))
   stats[str(k)]=len(bb)-start
  pair=STRtree(polys).query(polys,predicate='intersects');ia,ib=pair;keep=ia<ib;ia,ib=ia[keep],ib[keep];inter=shapely.intersection(polys[ia],polys[ib]);xy,ii=shapely.get_coordinates(inter,return_index=True);ia,ib=ia[ii],ib[ii];wa=np.einsum('nij,nj->ni',inv[ia],xy-a[ia,2,:2]);wa=np.c_[wa,1-wa.sum(1)];wb=np.einsum('nij,nj->ni',inv[ib],xy-a[ib,2,:2]);wb=np.c_[wb,1-wb.sum(1)];za=np.einsum('ij,ij->i',wa,original[ff[ia],2]);zb=np.einsum('ij,ij->i',wb,original[ff[ib],2]);gaps=za-zb;start=len(bb)
  for ia0,ib0,wa0,wb0,gap in zip(ia,ib,wa,wb,gaps):
   if abs(gap)<1e-9:continue
   sign=1 if gap>0 else -1;add(ff[ia0].tolist()+ff[ib0].tolist(),(-sign*wa0).tolist()+(sign*wb0).tolist(),-min(.005,abs(float(gap))))
  stats['self']=len(bb)-start
  for tri in f:
   qq=original[tri];oldnormal=np.cross(qq[1]-qq[0],qq[2]-qq[0]);fixed_normal=oldnormal[2]**2;coeff=[]
   for k in range(3):
    unit=qq.copy();unit[:,2]=0;unit[k,2]=1;nc=np.cross(unit[1]-unit[0],unit[2]-unit[0]);nc[2]=0;coeff.append(float(np.dot(oldnormal,nc)))
   add(tri.tolist(),(-np.array(coeff)).tolist(),float(fixed_normal-.2*np.dot(oldnormal,oldnormal)))
  for i in range(N):
   add([i,N+i],[1,-1],target_z[i]);add([i,N+i],[-1,-1],-target_z[i])
  edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0)
  for a0,b0 in edges:
   lim=abs(original[a0,2]-original[b0,2])+1.0
   od=float(original[a0,2]-original[b0,2]);add([a0,b0],[1,-1],od+.75);add([a0,b0],[-1,1],-od+.75)
   add([a0,b0],[1,-1],lim);add([a0,b0],[-1,1],lim)
  bounds=[(float(z),float(z)) if fix else (float(z-8),float(z+8)) for z,fix in zip(original[:,2],fixed)]+[(0,None)]*N
  A=coo_matrix((dd,(rr,cc)),shape=(len(bb),2*N)).tocsr();res=linprog(np.r_[np.zeros(N),np.ones(N)],A_ub=A,b_ub=np.array(bb),bounds=bounds,method='highs');assert res.success,res.message
  q[:,2]=res.x[:N];d=q-original;vv=v+np.c_[d[:,2],sg*d[:,0],-d[:,1]]/rate
  print('DEPTH SOLVER',sg,stats,float(np.max(abs(d[:,2]))),float((A@res.x-np.array(bb)).max()),flush=True)
  return (vv,f,m,u,n)
 z={str(7+int(sg>0)):depth_solve(sg)[0] for sg in [-1,1]};cg=copy.deepcopy(G);cb=bytearray(B);changes=[];geom=[]
 for j in [7,8]:
  v,f,m,uv,n=parts[j];vv=z[str(j)];r=rec[j];mats=r['skin_matrix'][:,:3,:3];delta=np.linalg.solve(mats,(vv-v)[...,None])[...,0];pr=cg['meshes'][r['mesh']]['primitives'][r['primitive']];at=pr['attributes'];p0=get(G,B,at['POSITION']);p1=(p0+delta).astype('<f4');changed=np.any(p0!=p1,axis=1);fixed=np.arange(len(v))%5==4;fixed[350:]=True
  def fac(v):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
  a,b=fac(p0.astype(float)),fac(p1.astype(float));an=np.linalg.norm(a,axis=1);bn=np.linalg.norm(b,axis=1);edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);_,counts=np.unique(edges,axis=0,return_counts=True)
  g=dict(part=j,new_degenerate=int(((bn<1e-15)&(an>=1e-15)).sum()),negative_face_normal_dot=int((np.einsum('ij,ij->i',a,b)<0).sum()),changed_vertices=int(changed.sum()),open_edges=int((counts==1).sum()),nonmanifold_edges=int((counts>2).sum()),duplicate_index_faces=int(len(f)-len(np.unique(np.sort(f,axis=1),axis=0))),front_projection_sign_changes=int((fac(v)[:,0]*fac(vv)[:,0]<0).sum()),fixed_vertices=int(fixed.sum()),max_depth_delta_native_px=float(np.max(abs(vv[:,0]-v[:,0]))*rate));geom.append(g)
  n0=get(G,B,at['NORMAL']);dn=np.zeros_like(n0,dtype=float);aa=a/np.maximum(an[:,None],1e-30);bb=b/np.maximum(bn[:,None],1e-30);dd=bb-aa;cnt=np.zeros(len(v))
  for k in range(3):np.add.at(dn,f[:,k],dd);np.add.at(cnt,f[:,k],1)
  n1=n0.copy();nn=n0[changed]+dn[changed]/np.maximum(cnt[changed,None],1);n1[changed]=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-30)
  assert np.array_equal(p1[fixed],p0[fixed]) and np.array_equal(n1[fixed],n0[fixed])
  for key,x in [('POSITION',p1),('NORMAL',n1)]:
   ac=cg['accessors'][at[key]];bv=cg['bufferViews'][ac['bufferView']];assert bv.get('byteStride',12)==12;off=bv.get('byteOffset',0)+ac.get('byteOffset',0);cb[off:off+x.nbytes]=x.tobytes();changes.append(ac['bufferView'])
   if 'min' in ac:ac['min']=x.min(0).tolist();ac['max']=x.max(0).tolist()
 assert all(x['new_degenerate']==0 and x['negative_face_normal_dot']==0 and x['nonmanifold_edges']==0 and x['duplicate_index_faces']==0 and x['front_projection_sign_changes']==0 for x in geom)
 j=json.dumps(cg,separators=(',',':')).encode();j+=b' '*(-len(j)%4);cb+=b'\0'*(-len(cb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(j)+len(cb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(cb),b'BIN\0')+cb
 assert sha(payload)==('79924934cc7de6de3bb683cf4ed0b38391eb08484cba7bc5cbc118f8423d8e0d' if upper_profile_mode else 'f9268262a7ebc169caeb5c01f104e66372e2ac53ffba90fb275b8f73a407ee2d'),sha(payload)
 p=out/'diagnostic.glb';assert not p.exists() or sha(p.read_bytes())==sha(payload),'Refuse to overwrite differing file'
 p.write_bytes(payload);rr=p.read_bytes();rg,rb=unpack(rr);rp,rt,_=load(rg,rb);tex.update(rt)
 assert all(B[x.get('byteOffset',0):x.get('byteOffset',0)+x['byteLength']]==rb[x.get('byteOffset',0):x.get('byteOffset',0)+x['byteLength']] for i,x in enumerate(G['bufferViews']) if i not in changes) and rb[:len(OB)]==OB
 clean=copy.deepcopy(rg)
 for a,b in zip(clean['accessors'],G['accessors']):
  if a['bufferView'] in changes:
   for key in ['min','max']:
    if key in b:a[key]=b[key]
 assert clean==G and sha(rr)==('79924934cc7de6de3bb683cf4ed0b38391eb08484cba7bc5cbc118f8423d8e0d' if upper_profile_mode else 'f9268262a7ebc169caeb5c01f104e66372e2ac53ffba90fb275b8f73a407ee2d')
 print('SAVED',sha(rr),len(rr),geom,flush=True)
 sys.exit(0)

# Verified incremental generation core, derived from the separately executed local
# extract. The wrapper bypasses refitting the camera and does not require the
# missing original rear view. Writes only a new or identical diagnostic.glb.
if len(sys.argv)==5 and sys.argv[3]=='--from-nasal-constraint-baseline':
 from scipy.spatial import cKDTree
 from scipy.optimize import linprog
 from scipy.sparse import coo_matrix
 import shapely
 from shapely import STRtree
 orig=raw;raw=Path(sys.argv[4]).read_bytes()
 assert sha(raw)=='514af0d6100cfe0050f48b1eae1552c76db6aae220459f8d9e442170ca4aa3a5'
 G,B=unpack(raw);OG,OB=unpack(orig);parts,tex,rec=load(G,B)
 assert B[:len(OB)]==OB
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703];scale=3.187733459448194;ty=-260.7883875466915;tx=-2087.645979287237;k=2496/1520;rate0=6000*k/scale;rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 def project(v,sg):return np.c_[1248+sg*(v[:,1]*rate+dx),zo-v[:,2]*rate,1248+v[:,0]*rate+so]
 def near(sg):return 3+2*int(sg>0)
 def constrain(sg,amp=6):
  p=1+int(sg>0);w=near(sg);l=7+int(sg>0);js=[p,w];off={p:0,w:len(parts[p][0])};N=sum(len(parts[j][0]) for j in js);target=np.zeros(N)
  qs=[project(v,sg)-[1270,400,1348] for v,*_ in parts];cx=(qs[w+1][:,0].max()+qs[w+1][:,0].min())/2;cy=(qs[w+1][:,1].max()+qs[w+1][:,1].min())/2;tree=cKDTree(parts[p][0][480:]*rate)
  for j in js:
   q=qs[j];x,y=q[:,:2].T;left=cx-22*np.sqrt(np.maximum(0,1-((y-cy)/21.8)**2));a=np.clip((left-x-.4)/6,0,1);a=a*a*(3-2*a);t=np.clip(tree.query(parts[j][0]*rate)[0]/12,0,1);t=t*t*(3-2*t);dz=amp*a*np.exp(-.5*((x-27)/10)**2-.5*((y-43)/11)**2)*t;dz[dz<.005]=0;target[off[j]:off[j]+len(q)]=dz
  polys={};faces={};xyz={};inv={}
  for j in [0,p,w,w+1,l]:
   f=parts[j][1];a=qs[j][f];sel=(a[:,:,0].max(1)>5)&(a[:,:,0].min(1)<65)&(a[:,:,1].max(1)>10)&(a[:,:,1].min(1)<75);f=f[sel];a=a[sel];mat=np.stack([a[:,0,:2]-a[:,2,:2],a[:,1,:2]-a[:,2,:2]],2);ok=abs(np.linalg.det(mat))>1e-9;faces[j]=f[ok];xyz[j]=a[ok];inv[j]=np.linalg.inv(mat[ok]);polys[j]=shapely.polygons(a[ok,:,:2])
  rr=[];cc=[];dd=[];bb=[];stats={}
  def add(cols,vals,b):
   rr.extend([len(bb)]*len(cols));cc.extend(cols);dd.extend(vals);bb.append(b)
  for ja,jb in [(p,0),(p,w),(p,w+1),(p,l),(w,0),(w,w+1),(w,l),(p,p),(w,w)]:
   aa=faces[ja];ab=faces[jb];idx=np.flatnonzero((target[off[ja]+aa]>0).any(1));pair=STRtree(polys[jb]).query(polys[ja][idx],predicate='intersects');ia=idx[pair[0]];ib=pair[1]
   if ja==jb:
    keep=(ia!=ib)&(~np.any(aa[ia,:,None]==ab[ib,None,:],axis=(1,2)));ia=ia[keep];ib=ib[keep]
   inter=shapely.intersection(polys[ja][ia],polys[jb][ib]);xy,ii=shapely.get_coordinates(inter,return_index=True);ia=ia[ii];ib=ib[ii];wa=np.einsum('nij,nj->ni',inv[ja][ia],xy-xyz[ja][ia,2,:2]);wa=np.c_[wa,1-wa.sum(1)];wb=np.einsum('nij,nj->ni',inv[jb][ib],xy-xyz[jb][ib,2,:2]);wb=np.c_[wb,1-wb.sum(1)];gap=np.einsum('ij,ij->i',wa,xyz[ja][ia,:,2])-np.einsum('ij,ij->i',wb,xyz[jb][ib,:,2]);start=len(bb)
   for a,b,wa0,wb0,g in zip(ia,ib,wa,wb,gap):
    sign=1 if g>=0 else -1;cols=(off[ja]+aa[a]).tolist();vals=(-sign*wa0).tolist()
    if jb in off:cols+=(off[jb]+ab[b]).tolist();vals+=(sign*wb0).tolist()
    add(cols,vals,max(0,abs(g)-min(.03,abs(g))))
   stats[f'{ja}-{jb}']=len(bb)-start
  for k in range(40):
   add([k,off[w]+k],[1,-1],.02);add([k,off[w]+k],[-1,1],.02)
  for j in js:
   f=parts[j][1];edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0)+off[j]
   for a,b in edges:
    if target[a]+target[b]<1e-8:continue
    lim=min(1.,abs(target[a]-target[b])+.12);add([a,b],[1,-1],lim);add([a,b],[-1,1],lim)
  mat=coo_matrix((dd,(rr,cc)),shape=(len(bb),N)).tocsr();res=linprog(-np.ones(N),A_ub=mat,b_ub=np.array(bb),bounds=list(zip(np.zeros(N),target)),method='highs');assert res.success,res.message
  result=list(parts)
  for j in js:
   v,f,m,uv,no=parts[j];vv=v.copy();vv[:,0]+=res.x[off[j]:off[j]+len(v)]/rate;result[j]=(vv,f,m,uv,no)
  print(dict(sign=sg,amp=amp,constraints=stats,variables=N,max_shift=float(res.x.max()),target_sum=float(target.sum()),achieved_sum=float(res.x.sum()),max_violation=float((mat@res.x-np.array(bb)).max())),flush=True)
  return result
 ps=list(parts)
 for sg in [-1,1]:
  q=constrain(sg)
  for j in [1+int(sg>0),near(sg)]:ps[j]=q[j]
 cg=copy.deepcopy(G);cb=bytearray(B);changes=[]
 for j in [1,2,3,5]:
  v,f,m,uv,n=parts[j];vv=ps[j][0];r=rec[j];mats=r['skin_matrix'][:,:3,:3];delta=np.linalg.solve(mats,(vv-v)[...,None])[...,0];pr=cg['meshes'][r['mesh']]['primitives'][r['primitive']];at=pr['attributes'];p0=get(G,B,at['POSITION']);p1=(p0+delta).astype('<f4');changed=np.any(p0!=p1,axis=1)
  def fac(v):return np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
  a,b=fac(p0.astype(float)),fac(p1.astype(float));an=np.linalg.norm(a,axis=1);bn=np.linalg.norm(b,axis=1)
  n0=get(G,B,at['NORMAL']);dn=np.zeros_like(n0,dtype=float);aa=a/np.maximum(an[:,None],1e-30);bb=b/np.maximum(bn[:,None],1e-30);dd=bb-aa;cnt=np.zeros(len(v))
  for k in range(3):np.add.at(dn,f[:,k],dd);np.add.at(cnt,f[:,k],1)
  n1=n0.copy();nn=n0[changed]+dn[changed]/np.maximum(cnt[changed,None],1);n1[changed]=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-30)
  if j in [1,2]:assert np.array_equal(p1[480:],p0[480:]) and np.array_equal(n1[480:],n0[480:])
  for key,x in [('POSITION',p1),('NORMAL',n1)]:
   ac=cg['accessors'][at[key]];bv=cg['bufferViews'][ac['bufferView']];assert bv.get('byteStride',12)==12;off=bv.get('byteOffset',0)+ac.get('byteOffset',0);cb[off:off+x.nbytes]=x.tobytes();changes.append(ac['bufferView'])
   if 'min' in ac:ac['min']=x.min(0).tolist();ac['max']=x.max(0).tolist()
 j=json.dumps(cg,separators=(',',':')).encode();j+=b' '*(-len(j)%4);cb+=b'\0'*(-len(cb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(j)+len(cb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(cb),b'BIN\0')+cb
 assert sha(payload)=='7cbb362e3fe9511ee1f56f9644845d74c5fdcf2640819c001cc2ff30c79b5134',sha(payload)
 path=out/'diagnostic.glb'
 assert not path.exists() or sha(path.read_bytes())==sha(payload),'Refuse to overwrite differing file'
 path.write_bytes(payload);assert sha(path.read_bytes())==sha(payload)
 print('verified',sha(payload),len(payload),flush=True)
 sys.exit(0)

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
# Design coordinates deliberately stay unchanged to preserve the 3D geometry.
# A normalized mirrored image uses the reflected camera translation, NOT the
# same translation for both signs. This corrects reference evaluation only.
def camera_project(v,sg):
 p=project(v,sg);p[:,0]+=(sg-1)*dx;return p
def render(ps,sg,side,zoom=2,solid=False,angle=None,return_depth=False):
 box=boxes[side];W=(box[2]-box[0])*zoom;H=(box[3]-box[1])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
 for i,(v,f,m,uv,no) in enumerate(ps):
  p=camera_project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy()
  if angle is not None:
   c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));q=np.c_[1331+c*(p[:,0]-1331)-s*(p[:,2]-1390),p[:,1],c*(p[:,2]-1390)+s*(p[:,0]-1331)]
  q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);t=np.uint8([[[222,174,157] if m in (20,31,32,33,36,39) else [247,245,244] if m in (26,28,34,37) else [75,145,191] if m==30 else [65,23,21]]]) if solid else tex[m];raster(q,f[keep],uv,no,t,True,z,rgb,ids,i,False,np.array([1.,0,0]))
 return (rgb,ids,z) if return_depth else (rgb,ids)


# Read-only medial white redesign trials; never overwrite baseline.
# Requires the four original source images for the existing registration loader.
if len(sys.argv)==5 and sys.argv[3]=='--audit-nasal-redesign':
 from scipy.spatial import cKDTree
 from scipy.ndimage import binary_erosion,distance_transform_edt
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703]
 rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 ar=Path(sys.argv[4]).read_bytes();assert sha(ar)=='514af0d6100cfe0050f48b1eae1552c76db6aae220459f8d9e442170ca4aa3a5'
 ag,ab=unpack(ar);ap,at,_=load(ag,ab);tex.update(at);assert ab[:len(B)]==B
 def near(sg):return 3+2*int(sg>0)
 def maskpoly(poly,shape):
  m=np.zeros(shape,np.uint8);cv2.fillPoly(m,[np.round(np.array(poly)*4).astype(np.int32)],1);return m.astype(bool)
 def compare(a,b):
  x=a^binary_erosion(a);y=b^binary_erosion(b)
  if not x.any() or not y.any():return None
  d=np.r_[distance_transform_edt(~x)[y],distance_transform_edt(~y)[x]]/4
  return dict(iou=float((a&b).sum()/(a|b).sum()),mae=float(d.mean()),max=float(d.max()))
 tr_n=[[53.5,31],[59,34],[58,38],[56.5,42],[54,46],[51.5,50],[48.5,54],[46,58],[44,61],[44.5,60],[47,54],[49,48],[52,39]]
 tr_i=[[45,24],[50,23.5],[53,25],[53.5,31],[52,39],[49,48],[47,54],[44.5,60],[43,61],[41.5,60],[41.5,54],[42,46],[43,38],[44,29]]
 tr_o=[[34,25],[39,24],[44,23.5],[49,23.5],[53,25],[54,29],[53,36],[51,44],[48,52],[45,59],[43,61],[41,60],[38,55],[35,49],[33,41],[33,33]]
 def nasal(ids,sg,full=None):
  w=near(sg);i=w+1;full=ids if full is None else full;counts=[]
  for y in range(26*4,61*4):
   a=np.flatnonzero(full[y]==i)
   if len(a):counts.append(int(np.sum(ids[y,a.max()+1:]==w)))
  return [sum(counts)/16,sum(counts)/4/max(1,len(counts))]
 def make(amp,fixed):
  ps=list(ap)
  for sg in [-1,1]:
   w=near(sg);p=1+int(sg>0);l=7+int(sg>0);tree=cKDTree(ap[p][0][480:]*rate)
   iq=camera_project(ap[w+1][0],sg)-[1270,400,1348];cx=(iq[:,0].max()+iq[:,0].min())/2;cy=(iq[:,1].max()+iq[:,1].min())/2
   for j in ([p,w,l] if fixed else [p,w,w+1,l]):
    v,f,m,uv,no=ap[j];q=camera_project(v,sg)-[1270,400,1348];x,y=q[:,:2].T
    dist=tree.query(v*rate)[0];taper=np.clip(dist/12,0,1);taper=taper*taper*(3-2*taper)
    if fixed:
     left=cx-22*np.sqrt(np.maximum(0,1-((y-cy)/21.8)**2));a=np.clip((left-x-.4)/6,0,1);a=a*a*(3-2*a)
     dz=amp*a*np.exp(-.5*((x-27)/10)**2-.5*((y-43)/11)**2)*taper
    else:dz=amp*np.exp(-.5*((x-27)/9)**2-.5*((y-43)/12)**2)*taper
    vv=v.copy();vv[:,0]+=dz/rate;ps[j]=(vv,f,m,uv,no)
  return ps
 for sg in [-1,1]:
  w=near(sg);full=render(ap,sg,1,4)[1]
  for skip in [(),(0,),(1,),(2,),(7,8)]:
   ps=[(v,f[:0] if n in skip else f,m,uv,no) for n,(v,f,m,uv,no) in enumerate(ap)]
   print(json.dumps(dict(sign=sg,skip=skip,nasal=nasal(render(ps,sg,1,4)[1],sg,full))),flush=True)
  front=render(ap,sg,0,4)[1]
  for amp,fixed in [(0,False),(3,False),(5.5,False),(4,True)]:
   ps=ap if not amp else make(amp,fixed);i=render(ps,sg,0,4)[1];ii=render(ps,sg,1,4)[1]
   target=maskpoly(tr_n,ii.shape);iris=maskpoly(tr_i,ii.shape);op=maskpoly(tr_o,ii.shape)|target;ns=np.zeros(ii.shape,bool)
   for y in range(26*4,61*4):
    a=np.flatnonzero(ii[y]==w+1)
    if len(a):ns[y,a.max()+1:]=ii[y,a.max()+1:]==w
   print(json.dumps(dict(sign=sg,amp=amp,fixed=fixed,nasal=nasal(ii,sg),nasal_target=compare(ns,target),front_open=compare(np.isin(i,[w,w+1]),np.isin(front,[w,w+1])),front_iris=compare(i==w+1,front==w+1),profile_open=compare(np.isin(ii,[w,w+1]),op),profile_iris=compare(ii==w+1,iris),far=float(np.isin(ii,[near(-sg),near(-sg)+1]).sum()/16))),flush=True)
 sys.exit(0)

# Read-only nasal sclera visibility audit. Hide parts in the renderer only.
# Compare all diagnostic passes with the full-render iris edge held fixed.
if len(sys.argv)==5 and sys.argv[3]=='--audit-nasal-white':
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703]
 rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 ar=Path(sys.argv[4]).read_bytes()
 assert sha(ar)=='514af0d6100cfe0050f48b1eae1552c76db6aae220459f8d9e442170ca4aa3a5'
 ag,ab=unpack(ar);ap,at,_=load(ag,ab);tex.update(at)
 assert ab[:len(B)]==B and len(ap)==9
 for sg in (-1,1):
  w=3+2*int(sg>0);i=w+1
  def visible(skip):
   # Preserve the original part IDs by using empty face arrays for omitted parts.
   ps=[(v,f[:0] if n in skip else f,m,uv,no) for n,(v,f,m,uv,no) in enumerate(ap)]
   return render(ps,sg,1,4)[1]
  views={k:visible(s) for k,s in [('full',()),('no_lash',(7,8)),('no_skin',(0,1,2)),('no_iris',(i,)),('support_only',tuple(j for j in range(9) if j!=w))]}
  full=views['full'];tot=dict.fromkeys(views,0);nonzero=dict.fromkeys(views,0);rows=[];nrows=0
  for y in range(26*4,61*4):
   a=np.flatnonzero(full[y]==i)
   if not len(a):continue
   nrows+=1;end=a.max();counts={k:int(np.sum(ids[y,end+1:]==w)) for k,ids in views.items()}
   for k,n in counts.items():tot[k]+=n;nonzero[k]+=int(n>0)
   if y%16==2:rows.append(dict(y=(y+.5)/4,iris_nasal_edge=(end+.5)/4,**{k:n/4 for k,n in counts.items()}))
  print(json.dumps(dict(sign=sg,rows_with_iris=nrows,nasal_white_area_px={k:n/16 for k,n in tot.items()},mean_nasal_width_px={k:n/4/nrows for k,n in tot.items()},rows_with_nasal_white=nonzero,far_eye_area_px=float(np.isin(full,[3+2*int(sg<0),4+2*int(sg<0)]).sum()/16),sample_rows=rows)),flush=True)
 sys.exit(0)

# Read-only audit of the available frontal-facing lash depth envelope.
# This is a necessary-condition screen, not correspondence or collision proof.
# Reuses the corrected projection and raster; no additional files are written.
if len(sys.argv)==5 and sys.argv[3]=='--audit-lash-envelope':
 auditraw=Path(sys.argv[4]).read_bytes()
 assert sha(auditraw)=='540581cab8dd774303b41697a984b035c8707986c13f0aab902fae352b611ca8'
 ag,ab=unpack(auditraw);ap,at,_=load(ag,ab);tex.update(at)
 def audit_ref(sg,side,shape):
  im=Image.open(root/(names[0] if not side else names[1 if sg>0 else 2])).convert('RGB')
  if sg<0:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
  r,g,b=np.asarray(im.crop(boxes[side]).resize((shape[1],shape[0]),Image.Resampling.NEAREST)).astype(float).transpose(2,0,1)
  return (r<135)&(g<70)&(b<70)&(r>b*1.18)
 for sg in [-1,1]:
  a,ids,z=render(ap[:7],sg,0,4,return_depth=True)
  f=audit_ref(sg,0,a.shape);r=audit_ref(sg,1,(280,336))
  x=1270+(np.arange(f.shape[1])+.5)/4;xp=1348+(np.arange(r.shape[1])+.5)/4;yp=400+(np.arange(f.shape[0])+.5)/4
  f&=(x>=1290)&(x<=1390)&(z>-1e8);r&=(xp>=1360)&(xp<=1418);r&=(yp[:,None]>=412)&(yp[:,None]<425)
  missing=0;need=[];caps=[1,3,5.5,8,10,15];counts={str(cap):0 for cap in caps}
  for y in range(len(yp)):
   dep=z[y,f[y]]
   for x0 in xp[r[y]]:
    dd=x0-dep;dd=dd[dd>=.08]
    if not len(dd):missing+=1;continue
    v=float(dd.min());need.append(v)
    for cap in caps:counts[str(cap)]+=int(v<=cap)
  print(json.dumps(dict(sign=sg,side_dark_samples=int(r.sum()),possible_within_depth_cap=counts,unreachable_in_front_mask=missing,required_forward_clearance_percentiles=np.percentile(need,[0,25,50,75,90,95,100]).tolist())),flush=True)
 sys.exit(0)

# Measured lower-liner outer contour, applied only to the two derived skin atlases.
# These are native design coordinates; per-eye camera dx is separately corrected.
LOWER_OUTER_CONTROLS = {-1: [[424, 1384], [426, 1380], [429, 1376], [432, 1373], [436, 1370.5], [440, 1368], [444, 1365.7], [448, 1362.1], [452, 1357.4], [456, 1350.5], [459, 1342.5], [462, 1330]], 1: [[424, 1382], [426, 1378], [429, 1374], [432, 1372], [436, 1369.7], [440, 1367.3], [444, 1365.3], [448, 1361.7], [452, 1357], [456, 1350], [459, 1342.5], [462, 1330]]}
LOWER_FIT_OBSERVATIONS = {'-1': {'y': [425.5, 426.5, 427.5, 428.5, 429.5, 430.5, 431.5, 432.5, 433.5, 434.5, 435.5, 436.5, 437.5, 438.5, 439.5, 440.5, 441.5, 442.5, 443.5, 444.5, 445.5, 446.5, 447.5, 448.5, 449.5, 450.5, 451.5, 452.5, 453.5, 454.5, 455.5, 456.5, 457.5, 458.5, 459.5, 460.5], 'width': [18.0, 18.0, 18.0, 17.0, 15.0, 13.25, 10.75, 9.0, 8.25, 8.0, 7.25, 7.25, 7.25, 7.5, 7.0, 7.0, 7.25, 7.25, 6.75, 6.5, 5.5, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'counts': [[0, 425.5, 84, 84], [0, 426.5, 131, 131], [0, 427.5, 238, 238], [0, 428.5, 284, 208], [0, 429.5, 279, 176], [0, 430.5, 351, 160], [0, 431.5, 350, 144], [0, 432.5, 352, 144], [0, 433.5, 352, 144], [0, 434.5, 353, 128], [0, 435.5, 353, 128], [0, 436.5, 351, 112], [0, 437.5, 354, 112], [0, 438.5, 354, 112], [0, 439.5, 354, 96], [0, 440.5, 354, 96], [0, 441.5, 354, 96], [0, 442.5, 353, 80], [0, 443.5, 352, 80], [0, 444.5, 352, 80], [0, 445.5, 352, 80], [0, 446.5, 352, 64], [0, 447.5, 354, 64], [0, 448.5, 352, 48], [0, 449.5, 351, 32], [0, 450.5, 354, 48], [0, 451.5, 354, 48], [0, 452.5, 352, 48], [0, 453.5, 353, 32], [0, 454.5, 350, 32], [0, 455.5, 351, 16], [0, 456.5, 351, 32], [0, 457.5, 351, 32], [0, 458.5, 351, 16], [0, 459.5, 351, 0], [0, 460.5, 350, 0], [1, 425.5, 17, 17], [1, 426.5, 44, 44], [1, 427.5, 120, 105], [1, 428.5, 151, 120], [1, 429.5, 165, 123], [1, 430.5, 297, 128], [1, 431.5, 340, 96], [1, 432.5, 368, 96], [1, 433.5, 372, 96], [1, 434.5, 375, 96], [1, 435.5, 376, 80], [1, 436.5, 378, 80], [1, 437.5, 380, 80], [1, 438.5, 384, 80], [1, 439.5, 386, 64], [1, 440.5, 389, 64], [1, 441.5, 392, 64], [1, 442.5, 395, 64], [1, 443.5, 396, 48], [1, 444.5, 400, 48], [1, 445.5, 402, 48], [1, 446.5, 404, 48], [1, 447.5, 408, 48], [1, 448.5, 411, 32], [1, 449.5, 414, 32], [1, 450.5, 419, 32], [1, 451.5, 424, 32], [1, 452.5, 430, 16], [1, 453.5, 436, 16], [1, 454.5, 443, 0], [1, 455.5, 451, 0], [1, 456.5, 458, 0], [1, 457.5, 447, 0], [1, 458.5, 418, 0], [1, 459.5, 385, 0], [1, 460.5, 344, 0]], 'cost': 302.12750000000005}, '1': {'y': [425.5, 426.5, 427.5, 428.5, 429.5, 430.5, 431.5, 432.5, 433.5, 434.5, 435.5, 436.5, 437.5, 438.5, 439.5, 440.5, 441.5, 442.5, 443.5, 444.5, 445.5, 446.5, 447.5, 448.5, 449.5, 450.5, 451.5, 452.5, 453.5, 454.5, 455.5, 456.5, 457.5, 458.5, 459.5, 460.5], 'width': [15.0, 15.5, 14.75, 13.25, 12.0, 11.0, 9.25, 8.25, 7.75, 7.5, 7.0, 7.0, 7.0, 7.25, 6.75, 7.0, 7.0, 7.25, 6.75, 6.25, 5.5, 5.5, 5.75, 5.25, 3.0, 1.5, 0.25, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], 'counts': [[0, 425.5, 87, 67], [0, 426.5, 139, 91], [0, 427.5, 243, 173], [0, 428.5, 288, 192], [0, 429.5, 272, 160], [0, 430.5, 338, 144], [0, 431.5, 353, 144], [0, 432.5, 352, 128], [0, 433.5, 352, 112], [0, 434.5, 352, 116], [0, 435.5, 352, 104], [0, 436.5, 354, 110], [0, 437.5, 352, 96], [0, 438.5, 352, 108], [0, 439.5, 352, 96], [0, 440.5, 352, 92], [0, 441.5, 352, 96], [0, 442.5, 352, 80], [0, 443.5, 351, 80], [0, 444.5, 350, 80], [0, 445.5, 350, 80], [0, 446.5, 352, 64], [0, 447.5, 352, 80], [0, 448.5, 351, 64], [0, 449.5, 354, 64], [0, 450.5, 352, 64], [0, 451.5, 352, 48], [0, 452.5, 351, 48], [0, 453.5, 352, 48], [0, 454.5, 352, 48], [0, 455.5, 351, 32], [0, 456.5, 353, 32], [0, 457.5, 352, 32], [0, 458.5, 351, 32], [0, 459.5, 352, 32], [0, 460.5, 349, 16], [1, 425.5, 18, 18], [1, 426.5, 43, 43], [1, 427.5, 118, 103], [1, 428.5, 151, 120], [1, 429.5, 147, 120], [1, 430.5, 314, 124], [1, 431.5, 374, 96], [1, 432.5, 372, 96], [1, 433.5, 372, 96], [1, 434.5, 375, 96], [1, 435.5, 376, 80], [1, 436.5, 378, 80], [1, 437.5, 380, 80], [1, 438.5, 384, 80], [1, 439.5, 386, 64], [1, 440.5, 389, 64], [1, 441.5, 392, 64], [1, 442.5, 395, 64], [1, 443.5, 396, 48], [1, 444.5, 400, 48], [1, 445.5, 402, 48], [1, 446.5, 404, 48], [1, 447.5, 408, 48], [1, 448.5, 411, 32], [1, 449.5, 414, 32], [1, 450.5, 419, 32], [1, 451.5, 424, 32], [1, 452.5, 430, 16], [1, 453.5, 436, 16], [1, 454.5, 443, 0], [1, 455.5, 451, 0], [1, 456.5, 458, 0], [1, 457.5, 447, 0], [1, 458.5, 418, 0], [1, 459.5, 385, 0], [1, 460.5, 344, 0]], 'cost': 241.2725}}
UPPER_TRIAL = {'status':'rejected, in-memory evaluated triangle preview only','front_dark_iou_before_after': [[0.41595092024539876,0.6807261078483716],[0.6196589975349219,0.7381988253208615]],'profile_dark_iou_before_after':[[0.33689538807649044,0.29559748427672955],[0.3375263527758257,0.3605061605061605]],'eye_id_sample_deltas_4x_front':[-3425,-1012],'eye_id_sample_deltas_4x_profile':[-925,-254],'reason':'side bulges, unilateral profile regression, changed visible eye; not serialized or adopted; preflight reference used bilinear resize, scores are not final evaluation'}
LOWER_PLAN = {'scope':'retain aperture, white, iris, lash and body geometry; isolate upper lash and fixed lower liner','fit':'4x actual skin visibility, per-row front and profile dark label fit; widths 0..18px step .25; profile weight 2; smoothness penalty .65; max adjacent change 3.5px; raw fit did not constrain source seam or prove anatomical correspondence','selected':'continuous monotone outer contour with taper, anchored to upper junction; keep all previous lower pigment, extend on derived skin only','roi':'eye-only: native x <1393 front, <1420 profile, excludes nose contour','acceptance':'all four view dark masks non-regression, no extra gap/abrupt lower taper, visible eye and all geometry unchanged; no stage01 approval from color-only improvement'}
def apply_smooth_lower(baseline):
 from scipy.interpolate import PchipInterpolator
 from scipy.spatial import cKDTree
 g,b=unpack(baseline);ps,tx,_=load(g,b);updates=[];rep=[]
 for sg in (-1,1):
  ix=int(sg>0);v,f,material,uv,no=ps[1+ix];q=project(v,sg);rim=q[:80,:2];t=tx[material];H,W=t.shape[:2];lo=q[:,:2].min(0)-1;hi=q[:,:2].max(0)+1
  xx,yy=np.meshgrid(lo[0]+(np.arange(W)+.5)*(hi[0]-lo[0])/W,lo[1]+(np.arange(H)+.5)*(hi[1]-lo[1])/H);pts=np.c_[xx.ravel(),yy.ravel()];dist,j=cKDTree(rim).query(pts);near=rim[j];y=near[:,1];x=near[:,0];width=5*np.clip((462-y)/29,0,1)*np.clip((x-1332)/14,0,1)*np.clip((y-425)/4,0,1);old=np.clip((width-dist+.3)/.6,0,1)
  def rowspan(y0):
   a=rim;b0=np.roll(rim,-1,axis=0);ok=(np.minimum(a[:,1],b0[:,1])<=y0)&(np.maximum(a[:,1],b0[:,1])>y0);a=a[ok];b0=b0[ok]
   if len(a)<2:return np.nan
   return np.max(a[:,0]+(b0[:,0]-a[:,0])*(y0-a[:,1])/(b0[:,1]-a[:,1]))
  c=np.array(LOWER_OUTER_CONTROLS[sg]);Y=pts[:,1];X=pts[:,0];boundary=PchipInterpolator(c[:,0],c[:,1])(np.clip(Y,424,462));rx=np.repeat(np.array([rowspan(y0) for y0 in yy[:,0]]),W);aa=np.clip((X-rx+.22)/.44,0,1)*np.clip((boundary-X+.25)/.5,0,1);fade=np.clip((Y-424)/1.8,0,1);fade=fade*fade*(3-2*fade);aa=np.where((Y>=424)&(Y<=462)&np.isfinite(rx)&(X>=1338),np.nan_to_num(aa)*fade,0);extra=np.divide(np.maximum(0,aa-old),1-old,out=np.zeros_like(old),where=(1-old)>1e-8).reshape(H,W);img=np.uint8(np.clip(t*(1-extra[:,:,None])+np.array([68,22,22])*extra[:,:,None],0,255)+.5)
  ti=g['materials'][material]['pbrMetallicRoughness']['baseColorTexture']['index'];im=g['textures'][ti]['source'];bi=g['images'][im]['bufferView'];assert im>=len(G['images']);f0=io.BytesIO();Image.fromarray(img).save(f0,format='PNG');updates.append((bi,f0.getvalue()));changed=np.any(t!=img,axis=2);assert np.all(~changed|(extra>0));rep.append({'sign':sg,'derived_image_index':im,'changed_texels':int(changed.sum()),'changed_outside_extension':0,'before_rgb_sha256':sha(t.tobytes()),'after_rgb_sha256':sha(img.tobytes())})
 # Replace image payloads rather than adding new files or images. Shift only
 # downstream bufferView offsets; keep every non-target byte and accessor.
 for bi,payload in sorted(updates,key=lambda a:g['bufferViews'][a[0]]['byteOffset'],reverse=True):
  view=g['bufferViews'][bi];o=view['byteOffset'];n=view['byteLength'];end=o+((n+3)//4)*4;pad=payload+b'\0'*((-len(payload))%4);delta=len(pad)-(end-o);assert o>=len(B)
  assert not any(j!=bi and o<=v.get('byteOffset',0)<end for j,v in enumerate(g['bufferViews']));b=b[:o]+pad+b[end:];view['byteLength']=len(payload)
  for j,v in enumerate(g['bufferViews']):
   if j!=bi and v.get('byteOffset',0)>=end:v['byteOffset']+=delta
 g['buffers'][0]['byteLength']=len(b);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*((-len(js))%4);assert b[:len(B)]==B
 result=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(b),len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b
 return result,rep


# Provisional side-oriented lash tip, from the user's retained verified baseline.
# Replace existing payloads in place; no new views, accessors, material or node.
def add_side_tip(baseline):
 assert sha(baseline)=='540581cab8dd774303b41697a984b035c8707986c13f0aab902fae352b611ca8'
 g,b=unpack(baseline);ps,tx,recs=load(g,b);changes=[];spec=[]
 for sg in (-1,1):
  i=7+int(sg>0);v,f,mat,uv,no=ps[i];q=camera_project(v,sg);roots=np.arange(16,21)*5;r=q[roots].copy();center=r.mean(0);tip=np.array([center[0]+1.0,424.4,1411.8]);newq=[];qds=[];last=roots.tolist();newuv=[]
  for t in [.25,.50,.75,1.0]:
   ct=center*(1-t)+tip*t;factor=(1-t)*.96+.04;off=(r-center)*factor;off[:,0]*=.8;off[:,1]*=1+1.5*np.sin(np.pi*t);off[:,2]*=.8
   if t==1:off=np.c_[np.linspace(-.08,.08,5),np.linspace(.10,-.10,5),np.zeros(5)]
   idx=len(v)+len(newq);newq.extend(ct+off);nxt=list(range(idx,idx+5));qds.extend([[last[j],last[j+1],nxt[j+1],nxt[j]] for j in range(4)]);last=nxt;newuv.extend(uv[roots])
  a=np.array(newq);newv=np.c_[(a[:,2]-1248-so)/rate,sg*(a[:,0]-1248-sg*dx)/rate,(zo-a[:,1])/rate];nv=np.vstack([v,newv]);nq=np.array(qds);nf=np.vstack([nq[:,[0,1,2]],nq[:,[0,2,3]]]);a,c=roots[:2]
  for tri in f:
   for j in range(3):
    if tri[j]==a and tri[(j+1)%3]==c:nf=nf[:,[0,2,1]]
  ff=np.vstack([f,nf]);t=np.cross(nv[ff[:,1]]-nv[ff[:,0]],nv[ff[:,2]]-nv[ff[:,0]]);ns=np.zeros_like(nv)
  for j in range(3):np.add.at(ns,ff[:,j],t)
  ns=ns/np.maximum(np.linalg.norm(ns,axis=-1,keepdims=True),1e-25)
  mesh=g['meshes'][recs[i]['mesh']];p=mesh['primitives'][0];at=p['attributes'];assert not p.get('targets');sm=recs[i]['skin_matrix'];assert np.array_equal(sm,np.broadcast_to(sm[0],sm.shape));jt=get(g,b,at['JOINTS_0']);w=get(g,b,at['WEIGHTS_0']);assert np.array_equal(jt,np.broadcast_to(jt[0],jt.shape)) and np.array_equal(w,np.broadcast_to(w[0],w.shape));m=sm[0];pos=np.linalg.solve(m[:3,:3],(newv-m[:3,3]).T).T;norm=np.linalg.solve(m[:3,:3],ns[len(v):].T).T
  arrays={at['POSITION']:pos,at['NORMAL']:norm,at['TEXCOORD_0']:np.asarray(newuv),at['JOINTS_0']:np.tile(jt[0],(len(newv),1)),at['WEIGHTS_0']:np.tile(w[0],(len(newv),1)),p['indices']:nf.reshape(-1,1),mesh['extras']['quad_index_accessor']:nq.reshape(-1,1)}
  for ai,tail in arrays.items():
   ac=g['accessors'][ai];bi=ac['bufferView'];bv=g['bufferViews'][bi];old=get(g,b,ai);assert not ac.get('byteOffset') and not bv.get('byteStride') and old.nbytes==bv['byteLength'];assert sum(x.get('bufferView')==bi for x in g['accessors'])==1;result=np.vstack([old,tail.astype(old.dtype)]);assert result[:len(old)].tobytes()==old.tobytes();ac['count']=len(result)
   if 'min' in ac:ac['min']=result.min(0).tolist()
   if 'max' in ac:ac['max']=result.max(0).tolist()
   changes.append((bi,result.tobytes()))
  spec.append(dict(sign=sg,root_indices=roots.tolist(),tip_native_px=tip.tolist(),added_vertices=20,added_quads=16,added_triangles=32))
 for bi,payload in sorted(changes,key=lambda a:g['bufferViews'][a[0]]['byteOffset'],reverse=True):
  view=g['bufferViews'][bi];o=view['byteOffset'];n=view['byteLength'];end=o+((n+3)//4)*4;pad=payload+b'\0'*((-len(payload))%4);delta=len(pad)-(end-o);assert not any(j!=bi and o<=v.get('byteOffset',0)<end for j,v in enumerate(g['bufferViews']));b=b[:o]+pad+b[end:];view['byteLength']=len(payload)
  for j,v in enumerate(g['bufferViews']):
   if j!=bi and v.get('byteOffset',0)>=end:v['byteOffset']+=delta
 g['buffers'][0]['byteLength']=len(b);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*((-len(js))%4);result=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(b),len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b
 return result,spec,sorted(x[0] for x in changes)

if len(sys.argv)==5 and sys.argv[3]=='--from-side-tip-baseline':
 # Lock the established approximate registration exactly as used in the local replay.
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703]
 rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 prior=Path(sys.argv[4]).read_bytes()
 if sha(prior)=='e30734efdb76697fbd713eed6a137845addc1b7b99b2a0a26f8006bd08658176':prior,_=apply_smooth_lower(prior)
 saved,side_tip_spec,changed=add_side_tip(prior);assert sha(saved)=='d6d6de3eb88c24c526a995796b0e0b3eb4eb4d11db03602f5f81ddab9f68168e'
 pg,pb=unpack(prior);ag,ab=unpack(saved)
 assert ab[:len(B)]==B and all(pg[k]==ag[k] for k in pg if k not in ('accessors','buffers','bufferViews'))
 for j,(v,w) in enumerate(zip(pg['bufferViews'],ag['bufferViews'])):
  old=pb[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];new=ab[w.get('byteOffset',0):w.get('byteOffset',0)+w['byteLength']]
  assert (old==new if j not in changed else old==new[:len(old)])
 (out/'diagnostic.glb').write_bytes(saved);assert sha((out/'diagnostic.glb').read_bytes())==sha(saved)
 print('REPLAY SIDE TIP',sha(saved),side_tip_spec,changed,flush=True)
 sys.exit(0)



# Lateral-only refinement: existing topology, lower root, depth and height fixed.
def persist_lateral(baseline):
 from scipy.interpolate import PchipInterpolator
 assert sha(baseline)=='d6d6de3eb88c24c526a995796b0e0b3eb4eb4d11db03602f5f81ddab9f68168e'
 g,b=unpack(baseline);p,tx0,r=load(g,b);spec=[];changes=[]
 for sg in [-1,1]:
  i=7+int(sg>0);v,f,m,uv,no=p[i];q=camera_project(v,sg);q2=q.copy();c=np.arange(71)
  ctrl=[0,6,8,12,16,22,28,34,40,46,52,70];amp=[0,0,0,3.5,8,10,8.5,6,3,1,0,0] if sg<0 else [0,0,0,1.4,3.4,4,3,2,1,.3,0,0]
  s=PchipInterpolator(ctrl,amp)(c);ramp=1-np.clip((c-2)/6,0,1);ramp=ramp*ramp*(3-2*ramp);w=(1-np.arange(5)/4)**1.5;W=w[None,:]+ramp[:,None]*(1-w[None,:]);D=s[:,None]*W;q2[:355,0]+=D.ravel();roots=np.arange(16,21)*5;rootshift=q2[roots,0]-q[roots,0]
  for j in range(4):
   t=(j+1)/4;q2[355+j*5:360+j*5,0]+=rootshift*(1-t)+rootshift.mean()*t
  move=abs(q2[:,0]-q[:,0])>1e-12;nv=v.copy();a=q2[move];nv[move]=np.c_[(a[:,2]-1248-so)/rate,sg*(a[:,0]-1248-sg*dx)/rate,(zo-a[:,1])/rate]
  nn=no.copy();touch=np.unique(f[np.any(move[f],axis=1)]);a=np.cross(nv[f[:,1]]-nv[f[:,0]],nv[f[:,2]]-nv[f[:,0]]);n=np.zeros_like(nv)
  for j in range(3):np.add.at(n,f[:,j],a)
  nn[touch]=(n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-25))[touch]
  mv=np.any(nv!=v,axis=1);mn=np.any(nn!=no,axis=1);mesh=g['meshes'][r[i]['mesh']];pr=mesh['primitives'][0];at=pr['attributes'];assert not pr.get('targets');sm=r[i]['skin_matrix'];assert np.array_equal(sm,np.broadcast_to(sm[0],sm.shape));mat=sm[0]
  assert np.max(abs(camera_project(nv,sg)[:,1:]-q[:,1:]))<1e-9
  for ai,sel,arr in [(at['POSITION'],mv,np.linalg.solve(mat[:3,:3],(nv[mv]-mat[:3,3]).T).T),(at['NORMAL'],mn,np.linalg.solve(mat[:3,:3],nn[mn].T).T)]:
   ac=g['accessors'][ai];bi=ac['bufferView'];bv=g['bufferViews'][bi];old=get(g,b,ai);assert not ac.get('byteOffset') and not bv.get('byteStride') and old.nbytes==bv['byteLength'];assert sum(x.get('bufferView')==bi for x in g['accessors'])==1;new=old.copy();new[sel]=arr.astype(old.dtype);assert np.array_equal(new[~sel],old[~sel]);off=bv.get('byteOffset',0);b=b[:off]+new.tobytes()+b[off+bv['byteLength']:];assert len(new.tobytes())==bv['byteLength'];changes.append(bi)
   if 'min' in ac:ac['min']=new.min(0).tolist()
   if 'max' in ac:ac['max']=new.max(0).tolist()
  spec.append(dict(sign=sg,ctrl=ctrl,amp=amp,moved=int(move.sum()),max_lateral=float(abs(q2[:,0]-q[:,0]).max())))
 js=json.dumps(g,separators=(',',':')).encode();js+=b' '*((-len(js))%4);result=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(b),len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b
 return result,spec,sorted(changes)

if len(sys.argv)==5 and sys.argv[3]=='--from-lateral-baseline':
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703]
 rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 prior=Path(sys.argv[4]).read_bytes()
 if sha(prior)=='e30734efdb76697fbd713eed6a137845addc1b7b99b2a0a26f8006bd08658176':prior,_=apply_smooth_lower(prior)
 if sha(prior)=='540581cab8dd774303b41697a984b035c8707986c13f0aab902fae352b611ca8':prior,_,_=add_side_tip(prior)
 saved,spec,changed=persist_lateral(prior);assert sha(saved)=='55026d237add16a8feb057837031b77a554152feac7a880e6e3f6095e6da107c'
 pg,pb=unpack(prior);ag,ab=unpack(saved);assert ab[:len(B)]==B and all(pg[k]==ag[k] for k in pg if k!='accessors')
 for j,v in enumerate(pg['bufferViews']):
  if j not in changed:
   off=v.get('byteOffset',0);end=off+v['byteLength'];assert pb[off:end]==ab[off:end]
 (out/'diagnostic.glb').write_bytes(saved);assert sha((out/'diagnostic.glb').read_bytes())==sha(saved)
 print('REPLAY LATERAL',sha(saved),spec,changed,flush=True);sys.exit(0)



# Registered full eye-opening fit. Exact baseline, shared topology, curve-following iris.
def persist_full_contour(baseline):
 assert sha(baseline)=='55026d237add16a8feb057837031b77a554152feac7a880e6e3f6095e6da107c'
 from scipy.ndimage import gaussian_filter1d
 from scipy.optimize import linprog
 from scipy.sparse import coo_matrix, eye, csr_matrix, vstack, hstack
 from shapely import polygons, points, intersection, area, get_coordinates, STRtree
 TRACES={
 (-1,0):([[28,40],[34,37],[42,33],[52,29],[65,27.5],[79,27],[90,28],[98,29],[96,36],[93,43],[89,50],[84,55],[78,59],[70,61.5],[60,62.5],[49,62.5],[42,61.5],[36,58],[31,53],[28,47]],[[34,38],[43,33],[55,29],[67,27.5],[80,27],[79,37],[77,46],[74,53],[69,59],[63,62],[53,62.5],[45,61],[39,57],[35,51],[33,44]]),
 (1,0):([[27,39],[32,35.5],[43,31],[54,27.5],[65,26],[78,26],[88,27],[93,29],[92.5,35],[90,43],[86,50],[81,55.5],[74,59.5],[65,62],[55,62.5],[46,62],[40,59.5],[34,55],[30,50],[27.5,44]],[[31,36],[43,31],[54,28],[65,26],[77,26],[76,36],[74,45],[70,53],[66,58],[60,61],[52,62],[44,61],[38,57],[34,51],[31,45]]),
 (-1,1):([[34,25],[39,24],[44,23.5],[49,23.5],[53,25],[54,29],[53,36],[51,44],[48,52],[45,59],[43,61],[41,60],[38,55],[35,49],[33,41],[33,33]],[[45,24],[50,23.5],[53,25],[53.5,31],[52,39],[49,48],[47,54],[44.5,60],[43,61],[41.5,60],[41.5,54],[42,46],[43,38],[44,29]]),
 (1,1):([[34,25],[39,24],[44,23.5],[49,23.5],[53,25],[54,29],[53,36],[51,44],[48,52],[45,59],[43,61],[41,60],[38,55],[35,49],[33,41],[33,33]],[[45,24],[50,23.5],[53,25],[53.5,31],[52,39],[49,48],[47,54],[44.5,60],[43,61],[41.5,60],[41.5,54],[42,46],[43,38],[44,29]])}
 def prep(q,f):
  t=q[f];a=np.cross(t[:,1,:2]-t[:,0,:2],t[:,2,:2]-t[:,0,:2]);keep=np.abs(a)>1e-8;f=f[keep];t=t[keep];p=polygons(t[:,:,:2]);M=np.linalg.inv(np.concatenate([t[:,:,:2].transpose(0,2,1),np.ones((len(t),1,3))],axis=1));return f,t,p,STRtree(p),M

 def lookup(xy,prepared):
  f,t,p,tree,M=prepared;i,j=tree.query(points(xy));w=np.einsum('nij,nj->ni',M[j],np.c_[xy[i],np.ones(len(i))]);ok=(w.min(1)>=-1e-6);i,j,w=i[ok],j[ok],w[ok];z=np.einsum('ni,ni->n',w,t[j,:,2]);out=np.full(len(xy),-np.inf);np.maximum.at(out,i,z);return out

 def normals(v,f):
  a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n=np.zeros_like(v)
  for k in range(3):np.add.at(n,f[:,k],a)
  return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-25)
 def uncamera(q,sg):return np.c_[(q[:,2]-1248-so)/rate,sg*(q[:,0]-1248-sg*dx)/rate,(zo-q[:,1])/rate]
 def radial(xy,poly,center):
  a=poly-center;edge=np.roll(a,-1,axis=0)-a;d=xy-center;cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0];den=cross(d[:,None,:],edge[None,:,:]);ok=abs(den)>1e-10;den=np.where(ok,den,1);u=cross(a,edge)[None,:]/den;t=cross(a[None,:,:],d[:,None,:])/den;ok&=(u>=0)&(t>=-1e-7)&(t<=1+1e-7);u=np.where(ok,u,np.inf);i=u.argmin(1);rows=np.arange(len(xy));return u[rows,i],i,np.clip(t[rows,i],0,1)
 def raydist(mask,ctr,theta):
  d=np.arange(0,60,.125);xy=ctr[None,None,:]+np.stack([np.cos(theta),np.sin(theta)],1)[:,None,:]*d[None,:,None];i=np.floor(xy*4).astype(int);ok=(i[:,:,0]>=0)&(i[:,:,0]<mask.shape[1])&(i[:,:,1]>=0)&(i[:,:,1]<mask.shape[0]);z=mask[np.clip(i[:,:,1],0,mask.shape[0]-1),np.clip(i[:,:,0],0,mask.shape[1]-1)]&ok;return np.max(z*d,axis=1)
 def opening_masks(sg,side):
  rgb,ids,_=render(p,sg,side,4,return_depth=True);m=np.zeros(ids.shape,np.uint8);cv2.fillPoly(m,[np.rint(np.array(TRACES[(sg,side)][0])*4).astype(np.int32)],1);return m>0,np.isin(ids,[3,4,5,6])
 def front_field(sg):
  a,m=opening_masks(sg,0);ctr=np.array([61+sg*dx,44.]);th=np.linspace(0,2*np.pi,360,endpoint=False);diff=gaussian_filter1d(raydist(a,ctr,th)-raydist(m,ctr,th),3,mode='wrap');q=camera_project(p[1+int(sg>0)][0],sg)[20,:2];ctr=np.array([1331+sg*dx,444]);theta=np.arctan2(*(q-ctr)[::-1]);d=np.angle(np.exp(1j*(th-theta)));diff=diff+.45*np.exp(-.5*(d/np.deg2rad(4))**2);return th,diff
 def side_field(sg):
  a,m=opening_masks(sg,1);ys=np.arange(24,61);vals=[]
  for y in ys:
   x0=np.flatnonzero(a[y*4+2]);x1=np.flatnonzero(m[y*4+2]);vals.append([(x0.min()-x1.min())/4,(x0.max()-x1.max())/4] if len(x0) and len(x1) else [0,0])
  ds=gaussian_filter1d(np.array(vals),2,axis=0);ys=ys+400;return np.r_[417,421,ys,463,467],np.vstack([[0,0],ds[0]*.5,ds,ds[-1]*.65,[0,0]])
 def build(factor=1.,sd=.8,iris=True):
  out=list(p);spec=[]
  for sg in [-1,1]:
   k=int(sg>0);s=1+k;w=3+2*k;l=7+k;irisid=w+1
   skin=camera_project(p[s][0],sg);rim=skin[:80,:2];bids=g['meshes'][0]['extras']['workingQuadTopology']['patches'][k]['patch_boundary_vertex_indices'];outer=skin[bids,:2];ctr=np.array([1331+sg*dx,444.]);th,diff=front_field(sg);ys,ds=side_field(sg);spec.append(dict(sign=sg,front_radial_diff=diff.tolist(),side_y=ys.tolist(),side_diff=ds.tolist()))
   for j in [s,w,l]:
    v,f,m,uv,no=p[j];q=camera_project(v,sg);q2=q.copy();rr,i,a=radial(q[:,:2],rim,ctr);oo,_,_=radial(q[:,:2],outer,ctr);good=np.isfinite(rr)&np.isfinite(oo)&(oo>rr+1e-6);weight=np.zeros(len(q));inside=good&(rr>=1);weight[inside]=1/rr[inside]**2;ext=good&(rr<1)&(oo>1);weight[ext]=(oo[ext]-1)/(oo[ext]-rr[ext]);weight=np.clip(weight,0,1)
    ray=q[:,:2]-ctr;theta=np.mod(np.arctan2(ray[:,1],ray[:,0]),2*np.pi);d=np.interp(theta,np.r_[th,2*np.pi],np.r_[diff,diff[0]]);unit=ray/np.maximum(np.linalg.norm(ray,axis=1,keepdims=True),1e-9);delta=d[:,None]*unit
    if j==l:
     weight[:355]*=np.tile(np.array([.25,.4,.6,.8,1.]),71);weight[355:]*=.25
    q2[:,:2]+=factor*delta*weight[:,None]
    z=q[:,2]-1348;u=np.clip((z-34)/18,0,1);v0=np.interp(q[:,1],ys,ds[:,0],left=0,right=0);v1=np.interp(q[:,1],ys,ds[:,1],left=0,right=0);q2[:,2]+=sd*weight*(v0*(1-u)+v1*u)
    if j==s:q2[bids]=q[bids]
    moved=np.linalg.norm(q2-q,axis=1)>1e-8;nv=v.copy();nv[moved]=uncamera(q2[moved],sg);nn=no.copy();touch=np.unique(f[np.any(moved[f],axis=1)]);nn[touch]=normals(nv,f)[touch];out[j]=(nv,f,m,uv,nn)
   if iris:
    v,f,m,uv,no=p[irisid];q=camera_project(v,sg);q[:,0]-=2.5;q[:,1]+=1.;q[:,2]+=1.4;nv=uncamera(q,sg);out[irisid]=(nv,f,m,uv,normals(nv,f))
  return out,spec
 def smooth_constraint(q,f,lower,upper,clear=.05,limit=6):
  F,T,P,Tree,M=prep(q,f);n=len(q);ri=[];ci=[];vv=[];rhs=[]
  for sign,seq in [(1,lower),(-1,upper)]:
   for sf,st,sp,tree,sm in seq:
    ii,jj=tree.query(P,predicate='intersects');ints=intersection(P[ii],sp[jj]);ok=area(ints)>1e-9;ii,jj,ints=ii[ok],jj[ok],ints[ok];xy,k=get_coordinates(ints,return_index=True);a,b=ii[k],jj[k];xyh=np.c_[xy,np.ones(len(xy))];wa=np.einsum('nij,nj->ni',M[a],xyh);wb=np.einsum('nij,nj->ni',sm[b],xyh);src=np.einsum('ni,ni->n',wb,st[b,:,2]);offset=len(rhs);ri.extend(np.repeat(np.arange(offset,offset+len(a)),3));ci.extend(F[a].ravel());vv.extend((-sign*wa).ravel());rhs.extend(-sign*src-clear)
  L=coo_matrix((vv,(ri,ci)),shape=(len(rhs),n)).tocsr();I=eye(n,format='csr');edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);e=len(edges);D=coo_matrix((np.tile([1,-1],e),(np.repeat(np.arange(e),2),edges.ravel())),shape=(e,n)).tocsr();E=eye(e,format='csr');Z=lambda a,b:csr_matrix((a,b));target=q[:,2].copy();rhs0=np.asarray(rhs)-L@target
  if rhs0.min(initial=0)>=-1e-8:return q.copy(),dict(constraints=len(rhs),max_adjustment=0.,min_slack=float(rhs0.min(initial=0)))
  # L1 smallest motion + total variation of displacement; no arbitrary minimax extremes.
  A=vstack([hstack([L,Z(len(rhs),n),Z(len(rhs),e)]),hstack([I,-I,Z(n,e)]),hstack([-I,-I,Z(n,e)]),hstack([D,Z(e,n),-E]),hstack([-D,Z(e,n),-E])]).tocsr()
  res=linprog(np.r_[np.zeros(n),np.ones(n),np.full(e,1.5)],A_ub=A,b_ub=np.r_[rhs0,np.zeros(2*n+2*e)],bounds=[(-limit,limit)]*n+[(0,None)]*(n+e),method='highs');assert res.success,res.message;q=q.copy();q[:,2]+=res.x[:n];return q,dict(constraints=len(rhs),max_adjustment=float(abs(res.x[:n]).max()),min_slack=float((rhs0-L@res.x[:n]).min()))

 def smooth_follow(a,sg):
  k=int(sg>0);s=1+k;w=3+2*k;i=w+1;l=7+k
  def pr(j):
   v,f,*_=a[j];q=camera_project(v,sg)
   if j==0:
    T=q[f];keep=(T[:,:,0].max(1)>1278)&(T[:,:,0].min(1)<1393)&(T[:,:,1].max(1)>409)&(T[:,:,1].min(1)<467);f=f[keep]
   return prep(q,f)
  stats=[]
  for j,lower,upper,limit in [(w,[],[pr(s)],5),(i,[pr(w)],[],2),(l,[pr(s),pr(w),pr(i),pr(0)],[],6)]:
   v,f,m,uv,no=a[j];q=camera_project(v,sg)
   if j==i:
    lower=[pr(w)];dep=lookup(q[:,:2],lower[0]);assert np.isfinite(dep).all();q[:,2]=dep+.12
   if j==l:lower=[pr(s),pr(w),pr(i),pr(0)]
   q2,st=smooth_constraint(q,f,lower,upper,clear=.05,limit=limit);print('depth',sg,j,st,flush=True);nv=uncamera(q2,sg);moved=np.linalg.norm(nv-v,axis=1)>1e-10;nv[~moved]=v[~moved];nn=no.copy();touch=np.unique(f[np.any(moved[f],axis=1)]);nn[touch]=normals(nv,f)[touch];a[j]=(nv,f,m,uv,nn);stats.append(dict(sign=sg,part=j,**st))
  return a,stats
 g,b=unpack(baseline);p,t,rec=load(g,b);tex.update(t)
 a,spec=build(1,.8,True);a,st0=smooth_follow(a,-1);a,st1=smooth_follow(a,1)
 # Match preserved outer face boundary normals as well as positions.
 for k in range(2):
  j=1+k;ids=g['meshes'][0]['extras']['workingQuadTopology']['patches'][k]['patch_boundary_vertex_indices'];assert np.array_equal(a[j][0][ids],p[j][0][ids]);a[j][4][ids]=p[j][4][ids]
 h=copy.deepcopy(g);c=bytearray(b);changed=[];changed_accessors=[]
 for i in range(1,9):
  v,f,m,uv,no=a[i];pv,_,_,_,pn=p[i];r=rec[i];pr=h['meshes'][r['mesh']]['primitives'][r['primitive']];at=pr['attributes'];mat=r['skin_matrix'][:,:3,:3]
  for key,x,x0 in [('POSITION',v,pv),('NORMAL',no,pn)]:
   ai=at[key];ac=h['accessors'][ai];bi=ac['bufferView'];bv=h['bufferViews'][bi];old=get(g,b,ai);mask=np.linalg.norm(x-x0,axis=1)>1e-10;new=old.copy();delta=np.linalg.solve(mat[mask],(x[mask]-x0[mask])[...,None])[...,0];new[mask]=(old[mask].astype(float)+delta).astype(old.dtype);assert np.isfinite(new).all();assert not ac.get('byteOffset') and not bv.get('byteStride') and old.nbytes==bv['byteLength'];assert sum(x.get('bufferView')==bi for x in g['accessors'])==1;off=bv.get('byteOffset',0);c[off:off+len(new.tobytes())]=new.tobytes();changed.append(bi);changed_accessors.append(ai)
   if 'min' in ac:ac['min']=new.min(0).tolist()
   if 'max' in ac:ac['max']=new.max(0).tolist()
 js=json.dumps(h,separators=(',',':'),allow_nan=False).encode();js+=b' '*((-len(js))%4);saved=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(c),len(js),0x4e4f534a)+js+struct.pack('<II',len(c),0x004e4942)+c
 assert c[:len(B)]==B;assert all(g[k]==h[k] for k in g if k!='accessors');assert all(x==y for n,(x,y) in enumerate(zip(g['accessors'],h['accessors'])) if n not in changed_accessors);assert all(b[x.get('byteOffset',0):x.get('byteOffset',0)+x['byteLength']]==c[x.get('byteOffset',0):x.get('byteOffset',0)+x['byteLength']] for n,x in enumerate(g['bufferViews']) if n not in changed)
 return saved,sorted(changed),spec,st0+st1

if len(sys.argv)==5 and sys.argv[3]=='--from-full-contour-baseline':
 sc,dy,dx,ds=[1.0165067773169767,5.9066730053755,-0.834208057801102,-15.770326599766703]
 rate=rate0*sc;so=((480-tx)*k/scale-1248)*sc+ds;zo=(.425*6000+480-ty)*k/scale*sc+(1-sc)*400+dy
 prior=Path(sys.argv[4]).read_bytes()
 if sha(prior)=='e30734efdb76697fbd713eed6a137845addc1b7b99b2a0a26f8006bd08658176':prior,_=apply_smooth_lower(prior)
 if sha(prior)=='540581cab8dd774303b41697a984b035c8707986c13f0aab902fae352b611ca8':prior,_,_=add_side_tip(prior)
 if sha(prior)=='d6d6de3eb88c24c526a995796b0e0b3eb4eb4d11db03602f5f81ddab9f68168e':prior,_,_=persist_lateral(prior)
 saved,changed,spec,depth=persist_full_contour(prior);assert sha(saved)=='514af0d6100cfe0050f48b1eae1552c76db6aae220459f8d9e442170ca4aa3a5'
 (out/'diagnostic.glb').write_bytes(saved);assert sha((out/'diagnostic.glb').read_bytes())==sha(saved)
 print('FULL CONTOUR REPLAY',sha(saved),changed,depth,flush=True);sys.exit(0)


# Optional deterministic incremental replay: only the pinned, source-generated
# predecessor is accepted. All geometry and all non-target bytes are compared.
# Full source-only generation remains the default path below.
if len(sys.argv)>4 and sys.argv[3]=='--from-verified-baseline':
 baseline_dir=Path(sys.argv[4]);baseline=baseline_dir/'diagnostic.glb';assert sha(baseline.read_bytes())=='e30734efdb76697fbd713eed6a137845addc1b7b99b2a0a26f8006bd08658176';assert sha((baseline_dir/'design.json').read_bytes())=='f36acc48e4565c64ea36159391213cfd973010e1ae9af5ddfb9e30eaf95540cb';assert sha((baseline_dir/'report.json').read_bytes())=='8c89261809f5f6cad005e0380bfe3c524d449ca4557a442ef8b1c94c5614c2af';p=Path(__file__);s=p.read_text();g,b=unpack(baseline.read_bytes());previous,pt,prec=load(g,b);saved,lower_change=apply_smooth_lower(baseline.read_bytes());(out/'diagnostic.glb').write_bytes(saved);H2,B2=unpack(saved);after,tex2,rec2=load(H2,B2);tex.update(tex2);tex.update({m+100:t for m,t in pt.items()});previous=[(v,f,m+100,uv,no) for v,f,m,uv,no in previous];assert len(previous)==len(after);exact=[all(np.array_equal(x[k],y[k]) for k in (0,1,3,4)) for x,y in zip(previous,after)];assert all(exact);assert H2['skins']==g['skins']==G['skins'] and H2['animations']==g['animations']==G['animations'];assert B2[:len(B)]==B;assert H2['images'][:len(G['images'])]==G['images'];print('geometry exact all',exact,flush=True)
 # Full primitive attributes including skinning and morph targets, not only rendered arrays.
 for a,c in zip(g['meshes'],H2['meshes']):
  for q,r in zip(a['primitives'],c['primitives']):
   assert all(np.array_equal(get(g,b,q['attributes'][k]),get(H2,B2,r['attributes'][k])) for k in q['attributes'])
   assert np.array_equal(get(g,b,q['indices']),get(H2,B2,r['indices']))
   for t,u in zip(q.get('targets',[]),r.get('targets',[])):
    assert all(np.array_equal(get(g,b,t[k]),get(H2,B2,u[k])) for k in t)
 print('all attributes indices morphs exact',flush=True)
 # Verify every non-target bufferView byte, all non-buffer JSON metadata and
 # all original images. Only two derived PNG payloads and offsets may differ.
 changed_views={g['images'][r['derived_image_index']]['bufferView'] for r in lower_change}
 assert len(g['bufferViews'])==len(H2['bufferViews'])
 assert all(g[k]==H2[k] for k in g if k not in ('bufferViews','buffers'))
 for j,(v,w) in enumerate(zip(g['bufferViews'],H2['bufferViews'])):
  if j in changed_views:continue
  assert {k:x for k,x in v.items() if k!='byteOffset'}=={k:x for k,x in w.items() if k!='byteOffset'}
  assert b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]==B2[w.get('byteOffset',0):w.get('byteOffset',0)+w['byteLength']]
 print('Non-target bufferViews exact',len(g['bufferViews'])-len(changed_views),flush=True)
 lock=json.load(open(baseline_dir/'design.json'));lock.update(selected_change='measured fixed lower liner with monotone outer contour; preserve all existing geometry and previous pigment; upper-lash preflight rejected',lower_liner_plan=LOWER_PLAN,lower_liner_outer_controls_px=LOWER_OUTER_CONTROLS,lower_liner_fit_observations=LOWER_FIT_OBSERVATIONS,upper_lash_preflight=UPPER_TRIAL);(out/'design.json').write_text(json.dumps(lock,indent=2)+'\n');front=np.array(lock['front_opening_controls_px']);profile=np.array(lock['side_visible_eye_controls_px']);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([front,front[0]]),axis=0),axis=1))];front_curve=CubicSpline(arc,np.vstack([front,front[0]]),bc_type='periodic')(np.linspace(0,arc[-1],720,endpoint=False));metrics=[]
 exec(s[s.rindex("font='/usr/share/fonts"):s.rindex('# Preserve exact source images')]);print('METRICS',metrics,flush=True)
 exec(s[s.rindex('# Preserve exact source images'):s.rindex('report=dict(status=')]);print('SWEEP',len(sweep),sum(x['closed_background'] for x in sweep),sum(x['far_eye_pixels'] or 0 for x in sweep),flush=True)
 prior=json.load(open(baseline_dir/'report.json'));lock=json.load(open(out/'design.json'));report=dict(status='source-only measured monotone fixed lower liner; no geometry change; stage01 unapproved',previous_baseline_sha256=sha(baseline.read_bytes()),previous_all_geometry_arrays_exact=all(exact),all_existing_primitive_attributes_indices_morphs_exact=True,all_non_target_bufferViews_exact=True,changed_bufferViews=sorted(changed_views),reference_eye_observations=lock['reference_eye_observations'],design=lock,design_sha256=sha((out/'design.json').read_bytes()),source_sha256=sha(raw),candidate_sha256=sha(saved),lower_liner_texture_changes=lower_change,preservation=prior['preservation'],construction=prior['construction'],seams=prior['seams'],geometry=prior['geometry'],contacts=prior['contacts'],contact_audit_basis='Prior exact static triangle audit is transferable: evaluated vertices and triangle indices bit-identical for all nine active primitives. No new triangle-pair execution in this run.',metrics=metrics,angle_sweep=sweep,iris_dimensions_native_px=dims,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(p.read_bytes()),limitations=['CPU two-sided static rendering, no UE5 or dynamics. Final helper executed on verified previous source-generated baseline; full source-only rerun of final code not performed. Saved-GLB validation verified geometry and all primitive attributes/indices/morphs exactly and reran all 48 views.','Lower liner fitted on skin from measured native-pixel reference dark predicate; reference used for fitting, not independent. Nose excluded from eye ROI; not comparable with previous wider-ROI scores.','Upper lash geometric trial rejected (in-memory only). First lower liner width trial saved (SHA-256 30431f42f2efbb3fd8583ad952832b068caeeeec3b38d008e17ffc068024f3d1) but not retained due to abrupt taper. Final fixed material smoother but side contour still not fully matching.'])
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 sys.exit(0)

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
trace=np.array([[1283,436.6,437.1],[1290,429.7,434.2],[1298,424.4,431.6],[1308,420.2,427.9],[1320,416.8,425.2],[1333,414.2,424.1],[1347,413.1,424.4],[1358,413.1,426.1],[1365,415.4,427.6],[1374,418,426.4],[1381,420,424],[1388,422.1,422.5]])
xs=np.linspace(trace[0,0],trace[-1,0],71);top=PchipInterpolator(trace[:,0],trace[:,1])(xs);bot=PchipInterpolator(trace[:,0],trace[:,2])(xs)
# Upper opening y at each x is the actual root constraint; avoid exposed gap.
for j,x in enumerate(xs):
 z=span(rim[:,::-1],x)
 if z is not None:bot[j]=max(top[j]+.25,z[0]+.18)
nr=5;lp=np.c_[np.repeat(xs,nr),(top[:,None]+(bot-top)[:,None]*np.linspace(0,1,nr)).ravel()];lq=np.array([[i*nr+j,(i+1)*nr+j,(i+1)*nr+j+1,i*nr+j+1] for i in range(len(xs)-1) for j in range(nr-1)]);lf0=triang(lq)
for idx,sg in enumerate([-1,1]):
 bodyq=project(parts[0][0],sg);bf=parts[0][1];t=bodyq[bf];keep=(t[:,:,0].max(1)>=1278)&(t[:,:,0].min(1)<=1393)&(t[:,:,1].max(1)>=409)&(t[:,:,1].min(1)<=445);surfs=[prep(bodyq,bf[keep]),prep(skins[idx]['q'],skins[idx]['f']),prep(whites[idx]['q'],whites[idx]['f']),prep(irises[idx]['q'],irises[idx]['f'])];dep=np.max([lookup(lp,s) for s in surfs],axis=0);assert np.isfinite(dep).all();q=np.c_[lp,dep+.15];lf=orient(unproject(q,sg),lf0);q,stat=constrained_depth(q,lf,surfs,[],clear=.08,limit=1.8);v=unproject(q,sg);lashes.append(dict(sign=sg,q=q,v=v,f=lf,quads=lq,no=normals(v,lf),uv=np.c_[np.repeat(np.linspace(0,1,len(xs)),nr),np.tile(np.linspace(0,1,nr),len(xs))]));geo[idx]['lash']=dict(quads=len(lq),**stat);print('LASH',sg,stat,flush=True)
# Check the left/right reference images independently before using a symmetric
# construction. Visible color is an approximate subset of the aperture, not a
# measurement of eyelid anatomy hidden behind pigment. Keep common iris sizes.
def reference_eye_observations():
 from scipy.ndimage import shift
 ref=images[0];masks=[];obs=[];crop=(1270,400,1400,470)
 for sg in (-1,1):
  im=ref.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else ref;rgb=np.array(im.crop(crop)).astype(float);R,Gc,Bc=rgb.transpose(2,0,1);yy,xx=np.indices(R.shape);xx+=crop[0];yy+=crop[1];m=(((Bc>R+10)&(Bc>Gc+2))|((R>110)&(abs(R-Gc)<13)&(abs(R-Bc)<22)))&(xx>=1290)&(xx<=1374)&(yy>=423)&(yy<=466);n,lab,st,ct=cv2.connectedComponentsWithStats(m.astype(np.uint8),8);m=binary_fill_holes(lab==1+np.argmax(st[1:,4]));masks.append(m);Y,X=np.where(m)
  runs=[];a=np.asarray(im)
  for y0 in range(428,461,2):
   r,g,b=a[y0].astype(float).T;u=np.arange(len(r));z=np.flatnonzero((r<150)&(g<90)&(b<90)&(r>b*1.10)&(u>=1335)&(u<1385));groups=np.split(z,np.where(np.diff(z)>1)[0]+1);groups=[x for x in groups if len(x)];group=max(groups,key=len) if groups else np.array([]);runs.append([y0,int(group.min()) if len(group) else None,int(group.max()) if len(group) else None])
  obs.append(dict(sign=sg,visible_color_subset_pixels=int(m.sum()),center_px=[float(X.mean()+crop[0]),float(Y.mean()+crop[1])],bounds_px=[int(X.min()+crop[0]),int(Y.min()+crop[1]),int(X.max()+crop[0]),int(Y.max()+crop[1])],lower_outer_pigment_runs_px=runs))
 best=(-1.,0.,0.)
 for sx in np.arange(-8,8.1,.25):
  for sy in np.arange(-4,4.1,.25):
   mm=shift(masks[1].astype(float),(sy,sx),order=1,prefilter=False)>.5;io=float((mm&masks[0]).sum()/max(1,(mm|masks[0]).sum()));best=max(best,(io,float(sx),float(sy)))
 return dict(eyes=obs,mirror_camera_translation_px=float(dx),old_left_display_error_px=float(2*dx),corrected_left_display_shift_px=float(-2*dx),visible_color_subset_unshifted_iou=float((masks[0]&masks[1]).sum()/(masks[0]|masks[1]).sum()),visible_color_subset_best_translation_px=[best[1],best[2]],visible_color_subset_best_iou=best[0],limitations='Color-selected visible subset; dark iris and thin lashes excluded. Apparent asymmetry is not assumed anatomical; retain common iris dimensions and existing geometry pending contour validation.')
reference_eye_audit=reference_eye_observations()
# Design lock is generated before serializing the candidate. The source-only
# operational design is not itself an assertion that visual stage01 has passed.
lock=dict(status='Stage00 operational baseline fixed; original camera and hidden anatomy remain approximate',source_sha256=sha(raw),reference_sha256={p:sha((root/p).read_bytes()) for p in names},registration_parameters=fit.x.tolist(),registration_holdout=registration,coordinate_system='source mesh-local X depth, signed Y lateral, Z height; common scale and vertical origin; design projection retains old coordinates for geometric reproducibility; camera_project reflects dx correctly for left-image normalization',reference_eye_observations=reference_eye_audit,selected_change='measured fixed lower liner with monotone outer contour; preserve all existing geometry and previous pigment; upper-lash preflight rejected',lower_liner_plan=LOWER_PLAN,lower_liner_outer_controls_px=LOWER_OUTER_CONTROLS,lower_liner_fit_observations=LOWER_FIT_OBSERVATIONS,upper_lash_preflight=UPPER_TRIAL,front_opening_controls_px=front.tolist(),side_visible_eye_controls_px=profile.tolist(),iris_center_px=iris_center.tolist(),iris_radii_px=iris_radius.tolist(),support_coefficients=coef.tolist(),support_slope_range=[float(rr.min()),float(rr.max())],support_observations=observations,ring_fractions=fracs,lash_outline_controls_px=trace.tolist(),role_design={'body':'source body primitive immutable, original face boundary exact','skin':'continuous new quad patch, shared radial opening and boundary','white':'new fixed nonspherical quad support; covered ring depth below skin','iris':'original shared UV, existing triangulation, identical ellipse; projected overlap constrained to support','lash':'independent quad sheet with root and tapered tips; fixed view-independent pigment','texture':'clean derived local skin atlas; limited eye-region source body residue cleanup on a new 4K atlas; original images not changed'},acceptance={'appearance':'major contour mean error <=2% of eye width target, visual agreement front/side/oblique; no local improvement used to accept worsening','geometry':'no new degeneration, nonmanifold, unintended overlap or background; skin/body seam fixed','protection':'body, 67 joints, inverse bind matrices, original body skin weights and original 4K image exact','dynamic':'not qualified in stage01; eye movement vectors preserved by target names and regenerated depth, later full validation required','files':'one source-only script, one working candidate, report and comparison; no rejected inputs'},limitations=['Common registration is approximate, not camera calibration. Side references are mirror-equivalent.','Upper opening hidden by lash; its provisional design boundary is the visible silhouette.','Reference-derived projected eye ellipse and fixed outline are design choices, not unique anatomical solutions.'])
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
for idx,(s,w,i,l) in enumerate(zip(skins,whites,irises,lashes)):
 sg=s['sign'];q=s['q'];p=parts[s['source_part']];srcq=project(p[0],sg);lo=q[:,:2].min(0)-1;hi=q[:,:2].max(0)+1;W=768;Hh=512;xx,yy=np.meshgrid(lo[0]+(np.arange(W)+.5)*(hi[0]-lo[0])/W,lo[1]+(np.arange(Hh)+.5)*(hi[1]-lo[1])/Hh);pts=np.c_[xx.ravel(),yy.ravel()];col=skin_predict(pts,skin_fields[sg]);bd=s['q'][s['outer'],:2];uv0=parts[0][3][s['source_body_indices']];ds,bu=nearest_boundary_uv(pts,bd,uv0);bc=sample_tex(body_img,bu);w0=np.exp(-(ds/4.0)**2);col=(col*(1-w0[:,None])+bc*w0[:,None]).reshape(Hh,W,3);
 d,j=cKDTree(rim).query(pts);near=rim[j];# Continuous lower temporal liner, taper to lower center, independent of view.
 y=near[:,1];x=near[:,0];width=5.0*np.clip((462-y)/29,0,1)*np.clip((x-1332)/14,0,1);width=width*np.clip((y-425)/4,0,1);alpha=np.clip((width-d+.3)/.6,0,1).reshape(Hh,W);col=col*(1-alpha[:,:,None])+np.array([68.,22.,22.])*alpha[:,:,None]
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
 p1,il,inorm=simple_primitive(i['v'],i['f'],i['no'],i['uv'],30,*headarrays(len(i['v'])));oldp=G['meshes'][1+idx]['primitives'][1];targets=[]
 for t in oldp['targets']:
  # Original gaze Y/Z displacement preserved; depth follows the new support
  # analytic tangent. Continuous and compound states must be verified in stage05.
  delta=get(G,B,t['POSITION']).astype(float);uq=i['q'].copy();uq[:,0]+=sg*delta[:,1]*rate;uq[:,1]-=delta[:,2]*rate;uq[:,2]+=depth(*uq[:,:2].T)-depth(*i['q'][:,:2].T);v0=unproject(uq,sg);ln=np.linalg.solve(headsm[:3,:3],(v0-i['v']).T).T;ln[:,1:]=delta[:,1:];targets.append(dict(POSITION=add(ln,'VEC3'),NORMAL=add(np.zeros_like(ln),'VEC3')))
 p1['targets']=targets;eyep.append((p0,p1));
 # A real independent skinned upper lash. Existing disconnected old lash nodes
 # are preserved but not reactivated. No new view-dependent material.
 lashmat=mat(np.array([[[56,18,18]]],np.uint8),f'new_upper_lash_{sg}');pl,_,_=simple_primitive(l['v'],l['f'],l['no'],l['uv'],lashmat,*headarrays(len(l['v'])));mi=len(H['meshes']);H['meshes'].append(dict(name=f'SourceDesign_UpperLash_{sg}',primitives=[pl],extras=dict(quad_index_accessor=add(l['quads'].ravel(),'SCALAR',5125),intentional_thin_sheet=True)));node=copy.deepcopy(G['nodes'][69]);node.pop('weights',None);node['name']=f'SourceDesign_UpperLash_{sg}';node['mesh']=mi;H['nodes'].append(node);H['nodes'][2]['children'].append(len(H['nodes'])-1);geo[idx]['material_ids']=[skinmat,white_mat,lashmat]
H['meshes'][0]['primitives']=[copy.deepcopy(G['meshes'][0]['primitives'][0]),*patchprim];H['meshes'][0]['extras']['workingQuadTopology']=dict(description='Source-only continuous new quad skin patches; original face boundary and body primitive protected',patches=patchmeta)
for idx,(p0,p1) in enumerate(eyep):H['meshes'][idx+1]['primitives']=[p0,p1];H['meshes'][idx+1]['extras']['white_quad_index_accessor']=add(whites[idx]['quads'].ravel(),'SCALAR',5125)
bodymat=mat(body_img,'source_body_eye_residue_cleanup');newti=H['materials'][bodymat]['pbrMetallicRoughness']['baseColorTexture']['index'];H['materials'][bodymat]=copy.deepcopy(G['materials'][20]);H['materials'][bodymat]['name']='source_body_eye_residue_cleanup';H['materials'][bodymat]['pbrMetallicRoughness']['baseColorTexture']['index']=newti;H['meshes'][0]['primitives'][0]['material']=bodymat
H['buffers'][0]['byteLength']=len(bb);js=json.dumps(H,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));result=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb
assert sha(result)=='e30734efdb76697fbd713eed6a137845addc1b7b99b2a0a26f8006bd08658176',('reproduced baseline mismatch',sha(result));result,lower_change=apply_smooth_lower(result);path=out/'diagnostic.glb';path.write_bytes(result);saved=path.read_bytes();H2,B2=unpack(saved);after,tex2,rec2=load(H2,B2);tex.update(tex2);assert B2[:len(B)]==B;assert H2['skins']==G['skins'] and H2['animations']==G['animations'] and H2['images'][:len(G['images'])]==G['images'];assert {k:v for k,v in H2['meshes'][0]['primitives'][0].items() if k!='material'}=={k:v for k,v in G['meshes'][0]['primitives'][0].items() if k!='material'};assert all(H2['meshes'][j]==G['meshes'][j] for j in range(3,len(G['meshes'])));assert np.array_equal(after[0][0],parts[0][0]);print('SAVED',sha(saved),flush=True)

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
 li=1+ix;wi=3+2*ix;ii=wi+1;la=7+ix;local_parts=[li,wi,ii,la];A={j:after[j][0][after[j][1]].astype(float) for j in local_parts};lo=np.min([a.min((0,1)) for a in A.values()],axis=0);hi=np.max([a.max((0,1)) for a in A.values()],axis=0);D=after[0][0][after[0][1]].astype(float);A[0]=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];cc=[]
 for z,a in enumerate(local_parts):
  for b in [0]+local_parts[:z+1]:
   val=audit(A[a],A[b],a==b);cc.append(dict(part_a=a,part_b=b,**val));print('CONTACT',a,b,val,flush=True)
 contacts.extend(cc)
 s=skins[ix];lid=after[li];ids=s['source_body_indices'];oo=s['outer'];err=float(np.max(abs(lid[0][oo]-after[0][0][ids])));pr=H2['meshes'][0]['primitives'][li];bp=H2['meshes'][0]['primitives'][0];at=pr['attributes'];ba=bp['attributes'];weight_match=all(np.array_equal(get(H2,B2,at[k])[oo],get(H2,B2,ba[k])[ids]) for k in ['JOINTS_0','WEIGHTS_0','POSITION','NORMAL']);target_match=all(np.array_equal(get(H2,B2,t[k])[oo],get(H2,B2,u[k])[ids]) for t,u in zip(pr['targets'],bp['targets']) for k in ['POSITION','NORMAL']);assert err<1e-8 and weight_match and target_match;seamstats.append(dict(sign=sg,vertices=len(ids),position_max_model_units=err,source_base_position_normal_joints_weights_exact=weight_match,source_morph_endpoint_arrays_exact=target_match))
 for j in local_parts:
  v,f,*_=after[j];tri=v[f];ar=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ed=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,ct=np.unique(ed,axis=0,return_counts=True);geometry.append(dict(part=j,sign=sg,vertices=len(v),triangles=len(f),degenerate=int((np.linalg.norm(ar,axis=1)<1e-12).sum()),nonmanifold=int((ct>2).sum()),boundary_edges=int((ct==1).sum()),reverse_front_triangles=int((ar[:,0]<=0).sum())))
previous=None;previous_sha=None;previous_geometry_exact=None
if len(sys.argv)>3:
 prevraw=Path(sys.argv[3]).read_bytes();previous_sha=sha(prevraw);assert previous_sha=='e30734efdb76697fbd713eed6a137845addc1b7b99b2a0a26f8006bd08658176'
 PG,PB=unpack(prevraw);previous,pt,prec=load(PG,PB);tex.update({m+100:t for m,t in pt.items()});previous=[(v,f,m+100,uv,no) for v,f,m,uv,no in previous];previous_geometry_exact=all(all(np.array_equal(x[k],y[k]) for k in (0,1,3,4)) for x,y in zip(previous,after));assert len(previous)==len(after) and previous_geometry_exact;assert H2['skins']==PG['skins'] and H2['animations']==PG['animations'];print('PREVIOUS GEOMETRY EXACT',previous_geometry_exact,flush=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,20);small=ImageFont.truetype(font,16);canvas=Image.new('RGB',(1540,1540),'#f5f7f8');dr=ImageDraw.Draw(canvas);dr.text((20,14),'MEASURED LOWER LINER | continuous outer contour',font=ImageFont.truetype(bold,30),fill='#14283b');dr.text((20,54),'All geometry retained. Lower liner tapers smoothly; fixed material, not view-dependent.',font=small,fill='#34485a')
for j,t in enumerate(['Reference','Previous rigged GLB' if previous is not None else 'Original GLB','Selected rigged GLB','Selected geometry (flat)']):dr.text((20+380*j,94),t,font=head,fill='#14283b')
def paste(a,col,y,h=245):
 im=Image.fromarray(a) if isinstance(a,np.ndarray) else a;fac=min(360/im.width,h/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+380*col+(360-im.width)//2,y+(h-im.height)//2))
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 box=boxes[side];ref=Image.open(root/(names[0] if not side else names[1 if sg>0 else 2])).convert('RGB');ref=ref.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else ref;ref=ref.crop(box);r0,i0=render(parts,sg,side,4);r1,i1=render(after,sg,side,4);rp,ip=render(previous,sg,side,4) if previous is not None else (r0,i0);flat,_=render(after,sg,side,4,True);mask=np.zeros(i0.shape,np.uint8);cv2.fillPoly(mask,[np.round(((profile if side else front_curve)-box[:2])*4).astype(np.int32)],1);mask=mask>0
 def score(i,eye_ids):
  e=np.isin(i,eye_ids);yy,xx=np.where(e);return dict(iou=float((mask&e).sum()/max(1,(mask|e).sum())),center=[float(xx.mean()/4+box[0]),float(yy.mean()/4+box[1])],closed_background=int((binary_fill_holes(i>=0)&(i<0)).sum()))
 
 def dark(a):
  r,g,b=np.asarray(a).astype(float).transpose(2,0,1);return (r<135)&(g<70)&(b<70)&(r>b*1.18)
 roi=(np.arange(i0.shape[1])/4+box[0] < (1420 if side else 1393));refd=dark(np.array(ref.resize((i0.shape[1],i0.shape[0]),Image.Resampling.NEAREST)))&roi;d0=dark(r0);d1=dark(r1);di=lambda d:float(((d&roi)&refd).sum()/max(1,((d&roi)|refd).sum()))
 metrics.append(dict(sign=sg,profile=bool(side),before=score(i0,[5,6,7,8]),after=score(i1,[3,4,5,6]),dark_iou_before=di(d0),dark_iou_after=di(d1),previous_dark_iou=di(dark(rp)) if previous is not None else None,previous_eye_id_difference=int(np.count_nonzero(np.isin(ip,[3,4,5,6])!=np.isin(i1,[3,4,5,6]))) if previous is not None else None));y=125+k*285;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a');
 for j,a in enumerate([ref,rp,r1,flat]):paste(a,j,y+22)
for j,(sg,ps) in enumerate([(-1,previous if previous is not None else parts),(-1,after),(1,previous if previous is not None else parts),(1,after)]):
 dr.text((20+380*j,1270),f'OBLIQUE 45 | {sg:+d} | '+(('previous' if previous is not None else 'original') if j%2==0 else 'selected'),font=small,fill='#34485a');paste(render(ps,sg,0,4,angle=45)[0],j,1294,202)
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
report=dict(status='source-only working baseline with measured monotone fixed lower liner, NOT APPROVED',previous_baseline_sha256=previous_sha,previous_all_geometry_arrays_exact=previous_geometry_exact,reference_eye_observations=reference_eye_audit,design=lock,design_sha256=sha((out/'design.json').read_bytes()),source_sha256=sha(raw),candidate_sha256=sha(saved),preservation=dict(original_binary_prefix=True,body_geometry_and_skin_primitive_exact=True,body_material_derived_eye_cleanup=body_cleanup,joints=len(G['skins'][0]['joints']),source_nodes=len(G['nodes']),output_nodes=len(H2['nodes']),animations=len(G['animations']),images=len(ih),original_image_hashes=ih,skin_and_inverse_bind_exact=True,body_skin_weights_exact=True,inactive_meshes_exact=True,body_morphs_exact=True),lower_liner_texture_changes=lower_change,construction=geo,seams=seamstats,geometry=geometry,contacts=contacts,metrics=metrics,angle_sweep=sweep,iris_dimensions_native_px=dims,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['New eye-region topology, skin UV, preview textures and eye targets differ from source. Existing source animations retained, no claim of working blink/wink/continuous gaze; old disconnected eyelid/lash animation nodes unchanged, new lashes lack blink targets.','Eye iris uses retained original fan triangulation; all new skin/white/lash editing faces are quads.','CPU two-sided base-color rest-pose preview, not UE5.','Source aperture fit target was used in construction, so polygon overlap is not independent reference validation.','Approximate registration and manually traced visible boundary. Per-eye reference color observations are not anatomical contours. Design coordinates retained; corrected camera projection used for comparison. Upper-lash preflight rejected. Eye-only dark ROI excludes nose contour; prior scores cannot be compared directly.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('METRICS',metrics,flush=True);print('GEOMETRY',geometry,flush=True);print('IRIS',dims,flush=True)
