"""Exact replay of +1 curved return shell from preceding verified checkpoint."""
import sys,json,struct,hashlib,copy
from pathlib import Path
import numpy as np
sha=lambda x:hashlib.sha256(x).hexdigest()
raw=Path(sys.argv[1]).read_bytes();assert sha(raw)=='276d09c85aea6d17edae5d166739d3537f5d3703812628c7b85c13912a6c8b0a'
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
m=g['meshes'][-1];p=m['primitives'][0];mm=cg['meshes'][-1];pp=mm['primitives'][0];edge=np.arange(150,155);dup=np.r_[edge,edge]
for k,i in p['attributes'].items():
 x=get(i)[dup]
 if k=='POSITION':x=np.frombuffer(bytes.fromhex('ec30f73c59e9c93cefafd43ea020fa3c4381d13c02d3d43ed912fb3cbb44d93c62e3d43ed686f43cc03fe13ca9fad43e14e3eb3c4d37e93c68e4d43e24d5f63c59e9c93c91abd43eedfaf83c4381d13c8ec3d43ebaa3f93cbb44d93c1fd3d43e2361f33cc03fe13cd6e5d43e4c87eb3c4d37e93c96dbd43e'),dtype='<f4').reshape(10,3)
 pp['attributes'][k]=put(np.vstack([get(i),x]),i,34962)
for j,t in enumerate(p['targets']):
 for k,i in t.items():pp['targets'][j][k]=put(np.vstack([get(i),get(i)[dup]]),i,34962)
q=np.array([[150,151,157,156],[151,152,158,157],[152,153,159,158],[153,154,160,159],[156,157,162,161],[157,158,163,162],[158,159,164,163],[159,160,165,164]],dtype='<u2');f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]);pp['indices']=put(np.vstack([get(p['indices']),f.reshape(-1,1)]),p['indices'],34963);qi=m['extras']['quad_index_accessor'];mm['extras']['quad_index_accessor']=put(np.vstack([get(qi),q.reshape(-1,1)]),qi);mm['extras']['local_return_shell']={'source_lip_indices':edge.tolist(),'new_vertex_indices':list(range(156,166)),'quads':q.tolist(),'intended_open_boundary':True}
cb.extend(b'\0'*(-len(cb)%4));cg['buffers'][0]['byteLength']=len(cb);jb=json.dumps(cg,separators=(',',':')).encode();jb+=b' '*(-len(jb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(jb)+len(cb))+struct.pack('<I4s',len(jb),b'JSON')+jb+struct.pack('<I4s',len(cb),b'BIN\0')+cb
assert sha(payload)=='f0804abbde373d0b7261c66e1eff6f28680059e5154234113cb77210d4179677';dest=Path(sys.argv[2]);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload);assert sha(dest.read_bytes())==sha(payload);print(sha(payload),len(payload))
