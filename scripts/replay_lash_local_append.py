"""Exact replay of +1 local four-quad tapered append from the verified preceding checkpoint."""
import sys,json,struct,hashlib,copy
from pathlib import Path
import numpy as np
sha=lambda x:hashlib.sha256(x).hexdigest()
raw=Path(sys.argv[1]).read_bytes();assert sha(raw)=='680ae2f5d5f1574864b11dc386bd6b610382aa1a725687300e0aef5a9868f393'
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=raw[28+n:];cg=copy.deepcopy(g);cb=bytearray(b)
def get(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.ndarray((a['count'],c),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',c*dt.itemsize),dt.itemsize)).copy()
def put(x,idx,target=None):
 ac=copy.deepcopy(g['accessors'][idx]);ac.pop('sparse',None);ac.pop('byteOffset',None);ac['count']=len(x);ac['bufferView']=len(cg['bufferViews']);cb.extend(b'\0'*(-len(cb)%4));bv={'buffer':0,'byteOffset':len(cb),'byteLength':x.nbytes}
 if target:bv['target']=target
 cg['bufferViews'].append(bv);cb.extend(x.tobytes())
 for k,fun in [('min',np.min),('max',np.max)]:
  if k in ac:ac[k]=fun(x,axis=0).tolist()
 cg['accessors'].append(ac);return len(cg['accessors'])-1
m=g['meshes'][-1];p=m['primitives'][0];mm=cg['meshes'][-1];pp=mm['primitives'][0];skin=g['meshes'][0]['primitives'][2];add=np.arange(347,352);at=skin['attributes']
for k,idx in p['attributes'].items():
 x=get(at[k])[add]
 if k=='POSITION':x=np.frombuffer(bytes.fromhex('1d72d23ccc3a0a3d258dd43e561cd03c792b0f3d70bdd43edde3cc3c7fe6123d1abfd43ef6a4c33c541c173d36c7d43e14bcc03cd396173d4365d43e'),dtype='<f4').reshape(5,3)
 pp['attributes'][k]=put(np.vstack([get(idx),x]),idx,34962)
for i,t in enumerate(p['targets']):
 for k,idx in t.items():pp['targets'][i][k]=put(np.vstack([get(idx),get(skin['targets'][i][k])[add]]),idx,34962)
f=np.array([[135,136,145],[136,137,146],[137,138,147],[138,139,148],[135,145,144],[136,146,145],[137,147,146],[138,148,147]],dtype='<u2');q=np.array([[135,136,145,144],[136,137,146,145],[137,138,147,146],[138,139,148,147]],dtype='<u2')
pp['indices']=put(np.vstack([get(p['indices']),f.reshape(-1,1)]),p['indices'],34963);qi=m['extras']['quad_index_accessor'];mm['extras']['quad_index_accessor']=put(np.vstack([get(qi),q.reshape(-1,1)]),qi);mm['extras']['source_vertex_indices']+=add.tolist();mm['extras']['source_quad_indices']+=[267,268,269,270];mm['extras']['status']='central + nasal + outer band; +1 local fourth row appended; intentionally open surface'
cb.extend(b'\0'*(-len(cb)%4));cg['buffers'][0]['byteLength']=len(cb);jb=json.dumps(cg,separators=(',',':')).encode();jb+=b' '*(-len(jb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(jb)+len(cb))+struct.pack('<I4s',len(jb),b'JSON')+jb+struct.pack('<I4s',len(cb),b'BIN\0')+cb
assert sha(payload)=='c827a33546855cf6e7f0a02586b181d5632fbe93cae5a7942a63cce1478187fd';dest=Path(sys.argv[2]);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload);assert sha(dest.read_bytes())==sha(payload);print(sha(payload),len(payload))
