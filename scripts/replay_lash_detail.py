"""Exact replay of rounded free edge and first temporal strand pair."""
import sys,json,struct,hashlib,copy
from pathlib import Path
import numpy as np
sha=lambda x:hashlib.sha256(x).hexdigest()
raw=Path(sys.argv[1]).read_bytes();assert sha(raw)=='f0804abbde373d0b7261c66e1eff6f28680059e5154234113cb77210d4179677'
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
plans=[{'sign': -1, 'kind': 'rounded free-edge thickness', 'duplicate': [145, 146, 147, 148, 149, 145, 146, 147, 148, 149], 'newq': [[56.4432599333677, 18.169367863379783, 54.99540315640352], [59.267769508503534, 17.415423943786873, 56.23113427722657], [62.15038441397223, 16.941321234066983, 56.63350894901978], [65.1068291424017, 16.74379207579862, 54.0819321333972], [68.03391386910039, 17.297454685136834, 50.657807473398044], [56.4432599333677, 18.256867863379785, 54.87040315640352], [59.267769508503534, 17.695423943786874, 55.831134277226575], [62.15038441397223, 17.29132123406698, 56.13350894901978], [65.1068291424017, 17.02379207579862, 53.681932133397204], [68.03391386910039, 17.384954685136837, 50.532807473398044]], 'quads': [[146, 145, 151, 152], [147, 146, 152, 153], [148, 147, 153, 154], [149, 148, 154, 155], [152, 151, 156, 157], [153, 152, 157, 158], [154, 153, 158, 159], [155, 154, 159, 160]]}, {'sign': -1, 'kind': 'first temporal tapered strand', 'duplicate': [96, 97, 96, 97, 96, 97], 'newq': [[21.714105118675857, 35.750656356057064, 59.39847775270734], [22.360137619083236, 34.97276501204628, 59.788110198209885], [17.886546306412328, 36.835573901884416, 60.95527537242257], [18.1557265149154, 36.51145250854658, 60.92364239368847], [16.276446731755982, 37.42836062191706, 61.66287909865311], [16.32355326824402, 37.37163937808294, 61.720578693584315]], 'quads': [[161, 162, 97, 96], [163, 164, 162, 161], [165, 166, 164, 163]]}, {'sign': 1, 'kind': 'first temporal tapered strand', 'duplicate': [96, 97, 96, 97, 96, 97], 'newq': [[18.408237664826302, 35.80299761562188, 59.43632444481921], [19.269211983263595, 35.07018508729108, 59.423211453764914], [13.942247797539048, 37.05864668217252, 61.724911451864166], [14.300987096887921, 36.75330812870136, 61.58772568178528], [12.068610311306973, 37.72671712342873, 62.25378033987071], [12.131389688693027, 37.67328287657128, 62.217956847801936]], 'quads': [[96, 97, 167, 166], [166, 167, 169, 168], [168, 169, 171, 170]]}]
positions=['7353f73c995bcabce28dd43e4c8cfa3cf3b8d1bc57add43ee198fb3c163dd9bc1ec1d43eb6f1f43c81f2e0bc5cc9d43e1e04ec3c5394e8bc42b2d43e0300f73c995bcabc3c8ad43e4c81f93cf3b8d1bca8a1d43e224bfa3c163dd9bc84b2d43eb6e6f33c81f2e0bcadbdd43eaeb0eb3c5394e8bc9caed43e3e67013dfc9b5fbc6bb0d13e49e9013d6ffa62bcdfd0d13ed36e033d38a64bbc2883d13e4464033d920d4dbcae90d13efc5a043dbf4043bc6d6ad13e3e6e043da27f43bccb6cd13e', 'e073013dd612573c3caed13e806f013d3b905b3ccfccd13eb06f043dc4c83f3cda79d13ee741043daea7413c9786d13e3320053d7803363cfb5dd13e3e14053d4857363c3660d13e']
for s in (-1,1):
 i=int(s>0);pl=[p for p in plans if p['sign']==s];m=g['meshes'][-2+i];p=m['primitives'][0];mm=cg['meshes'][-2+i];pp=mm['primitives'][0];dup=np.array(sum([p['duplicate'] for p in pl],[]));q=np.concatenate([np.array(p['quads'],dtype='<u2') for p in pl]);f=np.vstack([q0 for p0 in pl for q0 in [np.array(p0['quads'],dtype='<u2')[:,[0,1,2]],np.array(p0['quads'],dtype='<u2')[:,[0,2,3]]]])
 # The builder appended triangles per addition, not all first triangles then all second triangles.
 for k,j in p['attributes'].items():
  x=get(j)[dup]
  if k=='POSITION':x=np.frombuffer(bytes.fromhex(positions[i]),dtype='<f4').reshape(-1,3)
  pp['attributes'][k]=put(np.vstack([get(j),x]),j,34962)
 for t,tt in enumerate(p['targets']):
  for k,j in tt.items():pp['targets'][t][k]=put(np.vstack([get(j),get(j)[dup]]),j,34962)
 pp['indices']=put(np.vstack([get(p['indices']),f.reshape(-1,1)]),p['indices'],34963);qi=m['extras']['quad_index_accessor'];mm['extras']['quad_index_accessor']=put(np.vstack([get(qi),q.reshape(-1,1)]),qi);mm['extras']['detail_build']=pl
cb.extend(b'\0'*(-len(cb)%4));cg['buffers'][0]['byteLength']=len(cb);jb=json.dumps(cg,separators=(',',':')).encode();jb+=b' '*(-len(jb)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(jb)+len(cb))+struct.pack('<I4s',len(jb),b'JSON')+jb+struct.pack('<I4s',len(cb),b'BIN\0')+cb
assert sha(payload)=='c9708d245ef573248c0066a17f6fd186f6e3d6f912f13659f5dac61aa0f1bd0b';dest=Path(sys.argv[2]);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload);assert sha(dest.read_bytes())==sha(payload);print(sha(payload),len(payload))
