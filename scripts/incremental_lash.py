"""Rebuild incremental lash checkpoint: root, --central-band, --nasal-band (append without changing central vertices)."""
import sys, json, struct, hashlib, copy
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
root=Path(sys.argv[1]); src=root/'diagnostic_202612021717.glb'; dest=Path(sys.argv[sys.argv.index('--output')+1]) if '--output' in sys.argv else root/'working/diagnostic.glb'
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=src.read_bytes(); assert sha(raw)=='3c3251aa223e50c475bf4ce78fadbaccbd900779e256bd3e9e870f46ed2ff290'
n=struct.unpack_from('<I',raw,12)[0]; g=json.loads(raw[20:20+n]); orig=g; g=copy.deepcopy(g); b=raw[28+n:]; buf=bytearray(b)
types={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}; nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def get(i):
 a=orig['accessors'][i];v=orig['bufferViews'][a['bufferView']];dt=np.dtype(types[a['componentType']]);c=nc[a['type']];return np.ndarray((a['count'],c),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',c*dt.itemsize),dt.itemsize)).copy()
def put(x,template,target=None):
 a=copy.deepcopy(template);a.pop('sparse',None);a.pop('byteOffset',None);a['count']=len(x);a['bufferView']=len(g['bufferViews']);buf.extend(b'\0'*(-len(buf)%4));v={'buffer':0,'byteOffset':len(buf),'byteLength':x.nbytes};
 if target:v['target']=target
 g['bufferViews'].append(v);buf.extend(x.tobytes());
 for k,fn in [('min',np.min),('max',np.max)]:
  if k in a:a[k]=fn(x,axis=0).tolist()
 g['accessors'].append(a);return len(g['accessors'])-1
def local(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape(4,4).T
 a=np.eye(4);a[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()*np.array(n.get('scale',[1,1,1]));a[:3,3]=n.get('translation',[0,0,0]);return a
world={}
def walk(i,p):
 world[i]=p@local(orig['nodes'][i]);
 for j in orig['nodes'][i].get('children',[]):walk(j,world[i])
for i in orig['scenes'][0]['nodes']:walk(i,np.eye(4))
ib=get(orig['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);mats=np.array([np.linalg.inv(world[69])@world[j]@a for j,a in zip(orig['skins'][0]['joints'],ib)])
rate=6000*(2496/1520)/3.187733459448194*1.0165067773169767; outer='--outer-band' in sys.argv[2:]; nasal=outer or '--nasal-band' in sys.argv[2:]; band=nasal or '--central-band' in sys.argv[2:]; sel=np.r_[14:27,94:107,174:187,254:267] if band else np.r_[14:27,94:107]; sel=np.r_[sel,0:14,80:94,160:174,240:254] if nasal else sel; sel=np.r_[sel,27:36,107:116,187:196,267:276] if outer else sel; mapping={int(v):i for i,v in enumerate(sel)}
for i,sg in [(1,-1),(2,1)]:
 p=orig['meshes'][0]['primitives'][i]; at=p['attributes']; qi=orig['meshes'][0]['extras']['workingQuadTopology']['patches'][i-1]['quad_index_accessor']; q=get(qi).reshape(-1,4); q=q[np.all(np.isin(q,sel),axis=1)]; f=get(p['indices']).reshape(-1,3);f=f[np.all(np.isin(f,sel),axis=1)];assert len(q)==(105 if outer else 78 if nasal else 36 if band else 12) and len(f)==(210 if outer else 156 if nasal else 72 if band else 24)
 sm=np.einsum('ni,niab->nab',get(at['WEIGHTS_0'])[sel],mats[get(at['JOINTS_0'])[sel]]);delta=np.linalg.solve(sm[:,:3,:3],np.broadcast_to([.08/rate,0,0],(len(sel),3))[...,None])[...,0]
 aa={}
 for k,idx in at.items():
  x=get(idx)[sel];x=(x+delta).astype(x.dtype) if k=='POSITION' else x;aa[k]=put(x,orig['accessors'][idx],34962)
 targets=[{k:put(get(idx)[sel],orig['accessors'][idx],34962) for k,idx in t.items()} for t in p['targets']]
 fi=put(np.vectorize(mapping.get)(f).astype('<u2').reshape(-1,1),{'componentType':5123,'type':'SCALAR','min':[0],'max':[len(sel)-1]},34963);qa=put(np.vectorize(mapping.get)(q).astype('<u2').reshape(-1,1),{'componentType':5123,'type':'SCALAR'})
 m={'name':f'Incremental_LashRoot_{sg:+d}','primitives':[{'attributes':aa,'indices':fi,'material':orig['meshes'][9+(sg>0)]['primitives'][0]['material'],'targets':targets}],'weights':[1,1],'extras':{'targetNames':orig['meshes'][0]['extras']['targetNames'],'quad_index_accessor':qa,'source_mesh':0,'source_primitive':i,'source_vertex_indices':sel.tolist(),'source_quad_indices':[k for k in range(14,26)]+([k for k in range(94,106)]+[k for k in range(174,186)] if band else [])+([k for r in (0,80,160) for k in range(r,r+14)] if nasal else [])+([k for r in (0,80,160) for k in range(r+26,r+35)] if outer else []),'front_clearance_native_px':.08,'status':'central + nasal + outer band; intentionally open surface' if outer else 'central + nasal band; intentionally open surface' if nasal else 'central root + central band; intentionally open surface' if band else 'central root only; intentionally open surface'}}
 node=copy.deepcopy(orig['nodes'][69]);node.update(name=m['name'],mesh=len(g['meshes']),extras={'incremental_checkpoint':'outer band' if outer else 'nasal band' if nasal else 'central band' if band else 'central root'});g['meshes'].append(m);g['nodes'][2]['children'].append(len(g['nodes']));g['nodes'].append(node)
g['nodes'][2]['children']=[i for i in g['nodes'][2]['children'] if i not in (80,81)] # preserve old data, remove from active scene only
buf.extend(b'\0'*(-len(buf)%4));g['buffers'][0]['byteLength']=len(buf);j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(j)+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
assert payload[28+len(j):28+len(j)+len(b)]==b;dest.parent.mkdir(exist_ok=True);dest.write_bytes(payload);assert sha(dest.read_bytes())==sha(payload);print(sha(payload),len(payload))
