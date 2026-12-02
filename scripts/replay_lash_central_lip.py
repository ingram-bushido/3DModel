"""Exact replay of either central six-quad anterior lip, selected by verified predecessor SHA."""
import sys,json,struct,hashlib,copy
from pathlib import Path
import numpy as np
sha=lambda x:hashlib.sha256(x).hexdigest()
raw=Path(sys.argv[1]).read_bytes(); plus=sha(raw)=='9820c2fd549294eda8b9587ed8c6e8c3b47420f8d6f5166abda83581e292cfd7'; assert plus or sha(raw)=='c827a33546855cf6e7f0a02586b181d5632fbe93cae5a7942a63cce1478187fd'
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
m=g['meshes'][-1 if plus else -2];p=m['primitives'][0];mm=cg['meshes'][-1 if plus else -2];pp=mm['primitives'][0];skin=g['meshes'][0]['primitives'][2 if plus else 1];add=np.arange(336,343);at=skin['attributes']
for k,idx in p['attributes'].items():
 x=get(at[k])[add]
 if k=='POSITION':x=np.frombuffer(bytes.fromhex('0d2cf53cb1cac23c2788d43eb48cf73c59e9c93c37a9d43e5346fb3c4381d13c3cbbd43ef981fc3cbb44d93c5dcad43e89acf53cc03fe13c9fdad43edc3eec3c4d37e93cd7d6d43ebac6e43ccf17f13c20d0d43e' if plus else '6e2df53c1777c3bcaa66d43edb8df73c995bcabc1b87d43e3247fb3cf3b8d1bca597d43e8182fc3c163dd9bc00a6d43e9cacf53c81f2e0bcaab3d43e863eec3c5394e8bc7babd43e1bc6e43c3e1af0bc56a2d43e'),dtype='<f4').reshape(7,3)
 pp['attributes'][k]=put(np.vstack([get(idx),x]),idx,34962)
for i,t in enumerate(p['targets']):
 for k,idx in t.items():pp['targets'][i][k]=put(np.vstack([get(idx),get(skin['targets'][i][k])[add]]),idx,34962)
f=np.array([[41,42,150],[42,43,151],[43,44,152],[44,45,153],[45,46,154],[46,47,155],[41,150,149],[42,151,150],[43,152,151],[44,153,152],[45,154,153],[46,155,154]] if plus else [[41,145,42],[42,146,43],[43,147,44],[44,148,45],[45,149,46],[46,150,47],[41,144,145],[42,145,146],[43,146,147],[44,147,148],[45,148,149],[46,149,150]],dtype='<u2');q=np.array([[41,42,150,149],[42,43,151,150],[43,44,152,151],[44,45,153,152],[45,46,154,153],[46,47,155,154]] if plus else [[41,42,145,144],[42,43,146,145],[43,44,147,146],[44,45,148,147],[45,46,149,148],[46,47,150,149]],dtype='<u2')
pp['indices']=put(np.vstack([get(p['indices']),f.reshape(-1,1)]),p['indices'],34963);qi=m['extras']['quad_index_accessor'];mm['extras']['quad_index_accessor']=put(np.vstack([get(qi),q.reshape(-1,1)]),qi);mm['extras']['source_vertex_indices']+=add.tolist();mm['extras']['source_quad_indices']+=[256,257,258,259,260,261];mm['extras']['status']='central + nasal + outer band; +1 central anterior lip appended; intentionally open surface' if plus else 'central + nasal + outer band; -1 central anterior lip appended; intentionally open surface'
cb.extend(b'\0'*(-len(cb)%4));cg['buffers'][0]['byteLength']=len(cb);jb=json.dumps(cg,separators=(',',':')).encode();jb+=b' '*(-len(jb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(jb)+len(cb))+struct.pack('<I4s',len(jb),b'JSON')+jb+struct.pack('<I4s',len(cb),b'BIN\0')+cb
assert sha(payload)==('276d09c85aea6d17edae5d166739d3537f5d3703812628c7b85c13912a6c8b0a' if plus else '9820c2fd549294eda8b9587ed8c6e8c3b47420f8d6f5166abda83581e292cfd7');dest=Path(sys.argv[2]);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload);assert sha(dest.read_bytes())==sha(payload);print(sha(payload),len(payload))
