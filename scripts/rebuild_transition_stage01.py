'''New quad transition from translated ring 5 to fixed face boundary. Static diagnostic.
Usage: OPENBLAS_NUM_THREADS=1 python rebuild_transition_stage01.py INPUT_ROOT JOINT_GLB OUT
'''
from pathlib import Path
import sys,copy
from collections import defaultdict
from scipy.sparse import lil_matrix
from shapely.geometry import LineString,Point,MultiPoint
from shapely import covers,linestrings
from scipy.spatial import cKDTree
src=Path(__file__).with_name('placement_stage01.py').read_text();sys.argv.append('collar')
exec(src[src.index('import sys,json,struct'):src.index("if mode=='collar':")])
ts=Path(__file__).with_name('texture_stage01.py').read_text();exec(ts[ts.index('def strip(inner,outer):'):ts.index('new=[];quads=[]')])
unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def norm(v,f):return unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
def edgemap(f):
 e=defaultdict(list)
 for i,t in enumerate(f):
  for a,b in zip(t,np.roll(t,-1)):e[tuple(sorted([int(a),int(b)]))].append(i)
 return e
body,bf,*_=parts[0];bn=norm(body,bf);bed=defaultdict(list)
for i,t in enumerate(bf):
 for a,b in zip(t,np.roll(t,-1)):bed[tuple(sorted([tuple(body[a]),tuple(body[b])]))].append(i)
can=list(parts);details=[]
for j in [1,2]:
 sg=-1 if j==1 else 1;delta=d*[1,sg,1];v,f,m,uv,no=parts[j];nc=(len(v)-560)//2;seam=v[-nc:];su=uv[-nc:];inner=v[400:480]+delta;iu=uv[400:480];center=inner[:,1:].mean(0);poly=Polygon(seam[:,1:]);assert poly.covers(Polygon(inner[:,1:]));end=[];enduv=[]
 for pt in inner:
  vec=pt[1:]-center;u=vec/np.linalg.norm(vec);hit=poly.boundary.intersection(LineString([center,center+u*.15]));ps=[hit] if hit.geom_type=='Point' else list(hit.geoms);rr0=min((np.array(p.coords[0])-center)@u for p in ps if p.geom_type=='Point' and (np.array(p.coords[0])-center)@u>0);yz=center+rr0*u;best=None
  for k in range(nc):
   a,b=seam[k],seam[(k+1)%nc];e=b[1:]-a[1:];t=np.clip((yz-a[1:])@e/(e@e),0,1);err=np.linalg.norm(yz-(a[1:]+t*e));
   if best is None or err<best[0]:best=(err,(1-t)*a+t*b,(1-t)*su[k]+t*su[(k+1)%nc])
  end.append(best[1]);enduv.append(best[2])
 end=np.array(end);enduv=np.array(enduv);fractions=[.28,.54];q=np.vstack([v[:480]+delta,*[inner+(end-inner)*t for t in fractions],seam]);uq=np.vstack([uv[:480],*[iu+(enduv-iu)*t for t in fractions],su]);coref=f[np.max(f,axis=1)<480];quads=[];tris=[]
 for r in [5,6]:
  for k in range(80):
   a,b,c,e=r*80+k,r*80+(k+1)%80,(r+1)*80+(k+1)%80,(r+1)*80+k;quads.append([a,b,c,e]);tris.extend([[a,b,c],[a,c,e]])
 oq,of=strip(q[560:640],seam);mp=np.r_[np.arange(560,640),np.arange(640,640+nc)];quads.extend(mp[oq].tolist());tris.extend(mp[of].tolist());ft=np.array(tris);neg=np.cross(q[ft[:,1]]-q[ft[:,0]],q[ft[:,2]]-q[ft[:,0]])[:,0]<0;ft[neg]=ft[neg][:,[0,2,1]];ff=np.vstack([coref,ft]);assert np.all(np.cross(q[ff[:,1]]-q[ff[:,0]],q[ff[:,2]]-q[ff[:,0]])[:,0]>1e-13)
 ed=edgemap(ff);pairs=np.array([a for a in ed.values() if len(a)==2]);free=np.arange(480,640);local=np.array([a for a in pairs if np.any(np.isin(ff[a],free))]);sf=[];bt=[]
 for (a,b),ids in ed.items():
  if len(ids)==1 and min(a,b)>=640:sf.append(ids[0]);bt.append(bed[tuple(sorted([tuple(q[a]),tuple(q[b])]))][0])
 sf=np.array(sf);bt=np.array(bt);z=q*1000;x0=z[free,0].copy();idx={int(k):i for i,k in enumerate(free)}
 def res(x):
  vv=z.copy();vv[free,0]=x;n=norm(vv,ff);dn=n[local[:,0]]-n[local[:,1]];sn=n[sf]-bn[bt];return np.r_[(dn*(1+2*np.sum(dn*dn,axis=1)[:,None])).ravel(),(1.8*sn*(1+2*np.sum(sn*sn,axis=1)[:,None])).ravel(),.06*(x-x0)]
 spm=lil_matrix((len(res(x0)),len(free)),dtype=np.int8);row=0
 for a,b in local:
  spm[row:row+3,[idx[k] for k in np.unique(ff[[a,b]]) if k in idx]]=1;row+=3
 for a in sf:
  spm[row:row+3,[idx[k] for k in ff[a] if k in idx]]=1;row+=3
 for k in range(len(free)):spm[row+k,k]=1
 fit2=least_squares(res,x0,jac_sparsity=spm.tocsr(),bounds=(x0-6,x0+6),max_nfev=100,ftol=1e-6);q[free,0]=fit2.x/1000
 ar=(uq[ff[:,1],0]-uq[ff[:,0],0])*(uq[ff[:,2],1]-uq[ff[:,0],1])-(uq[ff[:,1],1]-uq[ff[:,0],1])*(uq[ff[:,2],0]-uq[ff[:,0],0]);sign=np.sign(np.median(ar[:len(coref)]));bad=int((ar*sign<=1e-10).sum())
 si=2*j+1;w,wf,wm,wu,wn=parts[si];iv,iff,im,iuv,ino=parts[si+1];dist,mpw=cKDTree(v[:560,1:]).query(w[:,1:]);match=np.where(dist<1e-9)[0];oldouter=match[mpw[match]>=480];keep=np.setdiff1d(np.arange(len(w)),oldouter);keepf=np.all(np.isin(wf,keep),axis=1);iris=MultiPoint(iv[:,1:]).convex_hull;assert all(Polygon(w[t,1:]).intersection(iris).area<1e-16 for t in wf[~keepf]);remap=np.full(len(w),-1,int);remap[keep]=np.arange(len(keep));w2=w[keep]+delta;wuv=wu[keep];mp2=np.full(len(q),-1,int)
 for k in match:
  if mpw[k]<480:mp2[mpw[k]]=remap[k]
 assert np.all(mp2[400:480]>=0);neww=q[480:640].copy();neww[:,0]-=.0002;mp2[480:640]=np.arange(len(w2),len(w2)+160);w2=np.vstack([w2,neww]);wuv=np.vstack([wuv,np.tile(wu[0],(160,1))]);wf2=np.vstack([remap[wf[keepf]],mp2[ft[:320]]]);assert wf2.min()>=0
 def vn(v,f):
  n=np.zeros_like(v);a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
  for k in range(3):np.add.at(n,f[:,k],a)
  return unit(n)
 nq=vn(q,ff);nq[-nc:]=no[-nc:];can[j]=(q,ff,m,uq,nq);can[si]=(w2,wf2,wm,wuv,vn(w2,wf2));can[si+1]=(iv+delta,iff,im,iuv,ino)
 for l in ([7,8] if j==1 else [9,10]):
  lv,lf,lm,lu,ln=parts[l];can[l]=(lv+delta,lf,lm,lu,ln)
 n=norm(q,ff);an=np.degrees(np.arccos(np.clip(np.sum(n[pairs[:,0]]*n[pairs[:,1]],axis=1),-1,1)));se=np.degrees(np.arccos(np.clip(np.sum(n[sf]*bn[bt],axis=1),-1,1)));details.append(dict(part=j,inner_ring=5,margin_mm=float(min(Point(x).distance(poly.boundary) for x in inner[:,1:])*1000),new_quads=len(quads),new_quad_indices=quads,new_triangles=len(ft),internal_max=float(an.max()),internal_p95=float(np.percentile(an,95)),seam_max=float(se.max()),uv_reversed_or_small=bad,white_removed_triangles=int((~keepf).sum()),iris_support_preserved=True,fit_cost=float(fit2.cost),fit_nfev=fit2.nfev));print('NEW TOPOLOGY',{k:v for k,v in details[-1].items() if k!='new_quad_indices'},flush=True)
h=copy.deepcopy(g);bb=bytearray(buf)
def add(a,typ):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34963 if typ=='SCALAR' else 34962));ai=len(h['accessors']);z=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':z.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(z);return ai
for j in range(1,11):
 v,f,m,uv,no=can[j];pr=h['meshes'][j]['primitives'][0];pr['attributes']={'POSITION':add(v,'VEC3'),'NORMAL':add(no,'VEC3'),'TEXCOORD_0':add(uv,'VEC2')};pr['indices']=add(f.ravel(),'SCALAR')
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb
(out/'diagnostic.glb').write_bytes(rr);rr=(out/'diagnostic.glb').read_bytes();n=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+n]);origbuf=buf;buf=rr[28+n:];assert buf[:len(origbuf)]==origbuf;reloaded=[]
for m in g['meshes']:
 p0=m['primitives'][0];a=p0['attributes'];reloaded.append((acc(a['POSITION']).astype(float),acc(p0['indices']).reshape(-1,3).astype(int),p0['material'],acc(a['TEXCOORD_0']).astype(float),acc(a['NORMAL']).astype(float)))
assert all(np.array_equal(a,b) for a,b in zip(reloaded[0],parts[0]) if isinstance(a,np.ndarray));print('SAVED',sha(rr),flush=True)
mode='new transition';curvature=details
exec(src[src.index('newchecks=[]'):src.index("report['worst_saved_edges']")].replace("('After | translated core' if mode=='collar' else 'After | distributed shift')","'After | new transition'").replace("('One scale and vertical origin. Rigid eye/lash displacement; outer collar rebuilt. Static diagnostic.' if mode=='collar' else 'One scale and vertical origin. Visible eye/iris rigid; displacement distributed over lid. Static diagnostic.')","'New quad transition; eye/iris support retained; static diagnostic.'").replace('uv_indices_unchanged=True','uv_indices_unchanged=False'))
report['worst_saved_edges']=worst;report['contacts']=contact;report['status']='unapproved new transition; static diagnostic only';report['new_connectivity']=details;report['script_sha256']=sha(Path(__file__).read_bytes());(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('FINAL',report['output_sha256'],flush=True)

# Five-view supersampled rendering and saved UV audit
# use exact reconstruction context without rerunning fit; load actual saved GLB
from pathlib import Path
import sys,copy, json,struct,hashlib,io
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit
from scipy.ndimage import binary_fill_holes
from shapely.geometry import Polygon
from shapely.strtree import STRtree
sdir=Path(__file__).parent;root=Path(sys.argv[1]);out=Path(sys.argv[3])
s=(sdir/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')])
def load(p):
 raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=raw[28+n:]
 def acc(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],nc),dtype=dt,buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize)).copy()
 parts=[];tex={}
 for me in g['meshes']:
  p=me['primitives'][0];a=p['attributes'];m=p['material'];parts.append((acc(a['POSITION']).astype(float),acc(p['indices']).reshape(-1,3).astype(int),m,acc(a['TEXCOORD_0']).astype(float),acc(a['NORMAL']).astype(float)))
  if m not in tex:
   mat=g['materials'][m]['pbrMetallicRoughness'];t=mat.get('baseColorTexture')
   if t is None:tex[m]=np.uint8(np.array(mat['baseColorFactor'][:3]).reshape(1,1,3)*255+.5)
   else:
    i=g['textures'][t['index']]['source'];b=g['bufferViews'][g['images'][i]['bufferView']];o=b.get('byteOffset',0);tex[m]=np.ascontiguousarray(np.asarray(Image.open(io.BytesIO(buf[o:o+b['byteLength']])).convert('RGB')))
 return parts,tex,g
base,tb,gb=load(Path(sys.argv[2]));can,tc,gc=load(out/'diagnostic.glb');report=json.loads((out/'report.json').read_text());sc,dy,dx,ds=report['common_registration'];rate=6000*(2496/1520)/3.187733459448194
# Registered virtual camera rotates about the head, preserving the exact front and side transformations.
# Positive angle shows positive lateral side; mirrored negative angle displayed as-is.
X0=(480+2087.645979287237)/6000; # actual origin shift below computed from native raw projection
# native horizontal: front 1248 + y*rate; side (x*6000+480+2087...)*k/scale.
side0=(480+2087.645979287237)*(2496/1520)/3.187733459448194
# y camera center and x camera center derived from the shared projected origin.
front_offset=dx;side_offset=(side0-1248)*sc+ds
unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def render(ps,tx,ang,box,zoom=3,flat=False,ids_only=False):
 c=np.cos(np.deg2rad(ang));s=np.sin(np.deg2rad(ang));H=(box[3]-box[1])*zoom;W=(box[2]-box[0])*zoom;dep=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
 for j,(v,f,m,uv,no) in enumerate(ps):
  x,y,z=v.T;u=1248+(y*c+x*s)*rate*sc+front_offset*c+side_offset*s;h=((.425-z)*6000+480+260.7883875466915)/3.187733459448194*(2496/1520);h=h*sc+(1-sc)*400+dy;q=np.c_[(u-box[0])*zoom,(h-box[1])*zoom,(y if ang==90 else -y if ang==-90 else x*c-y*s)];a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);f=f[keep]
  if not len(f):continue
  tex=tx[m];shade=False
  if flat:
   col=[224,174,155] if j<3 else [246,246,245] if j in [3,5] else [69,142,189] if j in [4,6] else [44,14,12];tex=np.uint8([[col]]);n=unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]));q=q[f].reshape(-1,3);uv=uv[f].reshape(-1,2);no=np.repeat(n,3,axis=0);f=np.arange(len(q)).reshape(-1,3);shade=True
  raster(q,f,uv,no,tex,True,dep,rgb,ids,j,shade,unit(np.array([c,(s if abs(ang)==90 else -s),.55])))
 return ids,rgb
# native front/profile and both obliques. use crop centered on model projected eye positions.
views=[(0,(1070,395,1425,485),'FRONT'),(-90,(1056,395,1156,485),'LEFT PROFILE'),(90,(1340,395,1440,485),'RIGHT PROFILE'),(-45,(1040,395,1290,485),'LEFT OBLIQUE'),(45,(1206,395,1456,485),'RIGHT OBLIQUE')]
refs={0:Image.open(root/'ph3_00078_.png').convert('RGB'),90:Image.open(root/'ph3_00084_1.png').convert('RGB'),-90:Image.open(root/'ph3_00084_.png').convert('RGB')}
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,20);small=ImageFont.truetype(font,17);canvas=Image.new('RGB',(1600,1410),(246,247,249));dr=ImageDraw.Draw(canvas);dr.text((22,15),'STAGE 01 | Rebuilt outer eyelid transition',font=ImageFont.truetype(bold,31),fill='#14283b');dr.text((22,56),'Relocated visible eye/iris, new covered strip and outer quads. Static CPU render, not final toon shading.',font=small,fill='#34485a')
for k,label in enumerate(['Original reference','Before | textured','After | textured','After | face normals']):dr.text((22+395*k,98),label,font=head,fill='#14283b')
for r,(ang,box,label) in enumerate(views):
 y=138+244*r;dr.text((22,y),label,font=head,fill='#34485a');ims=[refs[ang].crop(box) if ang in refs else None,Image.fromarray(render(base,tb,ang,box)[1]),Image.fromarray(render(can,tc,ang,box)[1]),Image.fromarray(render(can,tc,ang,box,flat=True)[1])]
 for j,im in enumerate(ims):
  if im is None:dr.text((35,y+100),'No oblique original',font=small,fill='#77838c');continue
  fac=min(374/im.width,208/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(22+j*395+(374-im.width)//2,y+29+(208-im.height)//2))
dr.text((22,1374),'NOT APPROVED | Lash/liner silhouette remains rough; no dynamic or UE5 validation.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
# UV overlap + geometric checks on reloaded triangles, body fixed.
uvstat=[]
for j in [1,2]:
 v,f,m,uv,no=can[j];a=uv[f];area=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]);polys=[Polygon(t) for t in a];tree=STRtree(polys);over=0;maxover=0
 for i,k in tree.query(polys).T:
  if i>=k:continue
  ar=polys[i].intersection(polys[k]).area
  if ar>1e-12:over+=1;maxover=max(maxover,ar)
 e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);cr=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);uvstat.append(dict(part=j,opposite=int((area*np.sign(np.median(area))<0).sum()),small=int((abs(area)<1e-10).sum()),overlap_pairs=over,max_overlap=maxover,nonmanifold=int((cnt>2).sum()),open_edges=int((cnt==1).sum()),degenerate=int((np.linalg.norm(cr,axis=1)<1e-12).sum()),negative_front=int((cr[:,0]<=0).sum())))
report['saved_uv_and_topology']=uvstat;report['script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();report['comparison_sha256']=hashlib.sha256((out/'comparison.png').read_bytes()).hexdigest();report['comparison_render']='Registered orthographic native crops supersampled 3x; unlit base color and actual triangle normals, double sided; oblique no source';report['limitations']=['No full 48-view sweep, no rig/morph/UE5.','Original registration approximate. Visible eye placement improved but dark outer lash/liner silhouette not approved.','New covered white strip is not a rigid copy; actual iris support triangles preserved.','UV only checked on lid atlases; no full-body or color continuity certification.'];(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(uvstat,flush=True)
