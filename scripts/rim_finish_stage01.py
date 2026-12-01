'''Fixed, 3D-rim anchored color cleanup; static diagnostic only.
Usage: python rim_finish_stage01.py INPUT_ROOT CREASE_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys,hashlib,json,struct,io,copy
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,distance_transform_edt,binary_fill_holes
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from numba import njit
import cv2
root,inp,out=map(Path,sys.argv[1:4]);scripts=Path(__file__).parent;out.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest();raw=inp.read_bytes();assert sha(raw)=='e3cedf8d6fc01b997da94f6c2a574e541c58b50f10cb2a83d086cf48dc1013f7';source=(root/'model.glb').read_bytes();assert sha(source)=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp);oldtex=tex.copy();s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('sc=1.0165'):s.index('traces=')]);s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('def view(ps,sg,side'):s.index('# Fit pigment')]);
n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf)
width=PchipInterpolator([0,8,22,30,35,40,46,52,58,65,73,79],[1.1,2.9,3.1,5.2,6.4,5.4,2.9,.65,.05,.05,.05,.5]);curves={};sample={};lash={}
for sg,i in [(-1,1),(1,2)]:
 p=project(prior[i][0][:80],sg);p=np.vstack([p,p[:1]]);t=np.linspace(0,79.9999,801);curves[sg]=(cKDTree(np.stack([np.interp(t,np.arange(81),p[:,j]) for j in range(3)],1)),width(np.minimum(t,79)))
 lash[sg]=cKDTree(project(prior[7+int(sg>0)][0],sg));X=[];C=[]
 for side in [0,1]:
  ids,p=view(prior[:7],sg,side,2,True);_,rgb=view(prior[:7],sg,side,2);r,c,b=rgb.astype(float).transpose(2,0,1);ok=np.isin(ids,[0,1,2])&(r>226)&(c>174)&(b>161)&(r-c>7)&(r-c<78);q=p[ok];a=rgb[ok];sel=(q[:,0]>1275)&(q[:,0]<1405)&(q[:,1]>404)&(q[:,1]<475);X.append(q[sel]);C.append(a[sel])
 sample[sg]=(cKDTree(np.concatenate(X)),np.concatenate(C).astype(float))
stats=[]
for i in [0,1,2]:
 v,f,m,uv,no=prior[i];base=oldtex[m];H,W=base.shape[:2];p=project(v,1);p[:,0]=1248+abs(v[:,1])*rate+dx;a=p[f];local=(a[:,:,0].max(1)>1278)&(a[:,:,0].min(1)<1400)&(a[:,:,1].max(1)>406)&(a[:,:,1].min(1)<471);q=np.c_[uv*np.array([W,H]),np.zeros(len(v))];z=np.full((H,W),-1.,np.float32);ids=np.full((H,W),-1,np.int16);val=np.zeros((H,W,3),np.float32);araster(q,f[local],v,z,ids,val,1);cov=ids==1;ids.fill(-1);z.fill(-1);araster(q,f[~local],v,z,ids,val,2);other=ids==2;allow=cov&~other;coords=val[allow].astype(float);paint=base.copy();old=base[allow].astype(float);updated=old.copy();weights=np.zeros(len(coords));alphas=np.zeros(len(coords))
 for sg in [-1,1]:
  ix=np.where((coords[:,1]*sg)>0)[0];pp=project(coords[ix],sg);tree,ww=curves[sg];dd,kk=tree.query(pp);dl=lash[sg].query(pp)[0];a0=np.maximum(np.clip((20-dd)/5,0,1),np.clip((10-dl)/3,0,1));a0=a0*a0*(3-2*a0);y=pp[:,1];a0*=np.clip((y-408)/3,0,1)*np.clip((471-y)/4,0,1)*np.clip((pp[:,0]-1277)/5,0,1)*np.clip((1400-pp[:,0])/5,0,1);cur=old[ix];r,c,b=cur.T;bad=np.maximum.reduce([np.clip((228-r)/28,0,1),np.clip((174-c)/24,0,1),np.clip((161-b)/24,0,1)]);a0*=np.clip(bad+.65,0,1);a1=np.clip((ww[kk]+.45-dd)/.9,0,1);a1=a1*a1*(3-2*a1);weights[ix]=a0;alphas[ix]=a1;ids2=np.where((a0>1e-5)|(a1>1e-5))[0];tt,cc=sample[sg]
  for st in range(0,len(ids2),16000):
   jj=ids2[st:st+16000];ds,ind=tt.query(pp[jj],k=24);w=np.exp(-.5*(ds/4.)**2);avg=(w[:,:,None]*cc[ind]).sum(1)/np.maximum(w.sum(1)[:,None],1e-12);badw=w.sum(1)<1e-10;avg[badw]=cc[ind[badw,0]];cl=cur[jj]*(1-a0[jj,None])+avg*a0[jj,None];updated[ix[jj]]=cl*(1-a1[jj,None])+np.array([55,17,16])*a1[jj,None]
 paint[allow]=np.uint8(np.clip(np.round(updated),0,255));assert np.array_equal(paint[~allow],base[~allow]);stream=io.BytesIO();Image.fromarray(paint).save(stream,format='PNG');png=stream.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(png);vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(png)));im=len(h['images']);h['images'].append(dict(bufferView=vi,mimeType='image/png',name='Rim_relative_skin_'+str(i)));t=len(h['textures']);h['textures'].append(dict(source=im));h['materials'][m]['pbrMetallicRoughness']['baseColorTexture']['index']=t;stats.append(dict(part=i,changed=int(np.any(paint!=base,axis=2).sum()),cleanup=int((weights>.01).sum()),rim=int((alphas>.01).sum()),uv_conflict=int((cov&other).sum()),outside_changed=0));print(stats[-1],flush=True);del z,ids,val,cov,other,allow,paint,updated,old,coords
# Rebuild upper strip using the actual rim as its lower boundary, rather than the reference lower edge alone.
from scipy.optimize import linprog
from scipy.sparse import coo_matrix,csr_matrix,eye,hstack,vstack
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
rootfits=[];new=list(prior)
if '--root' in sys.argv:
 def add(a,typ):
  a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34963 if typ=='SCALAR' else 34962));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
  if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  h['accessors'].append(d);return ai
 def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
 tr=np.array([[1283,436.6,437.1],[1290,429.7,434.2],[1298,424.4,431.6],[1308,420.2,427.9],[1320,416.8,425.2],[1333,414.2,424.1],[1347,413.1,424.4],[1358,412.7,426.1],[1365,414.2,427.6],[1374,418,426.4],[1381,420,424],[1388,422.1,422.5]])
 xs=np.unique(np.r_[np.linspace(1283,1388,90),1292.5,1363.5]);nr=4;top=PchipInterpolator(tr[:,0],tr[:,1])(xs);oldbot=PchipInterpolator(tr[:,0],tr[:,2])(xs);Q=np.array([[i*nr+j,(i+1)*nr+j,(i+1)*nr+j+1,i*nr+j+1] for i in range(len(xs)-1) for j in range(nr-1)]);F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]);N=len(xs)*nr
 for sg,idx in [(-1,7),(1,8)]:
  rim=project(prior[1+int(sg>0)][0][:37],sg);# strictly monotonic upper rim including the temporal corner
  lower=np.interp(xs,rim[:,0],rim[:,1])-.20;w=np.clip((xs-1285)/7,0,1)*np.clip((1373-xs)/10,0,1);bot=oldbot*(1-w)+np.maximum(top+.20,lower)*w;P=np.c_[np.repeat(xs,nr),(top[:,None]+(bot-top)[:,None]*np.linspace(0,1,nr)).ravel()]
  tt=[];pp=[]
  for v,f,*_ in prior[:7]+prior[9:]:
   a=project(v,sg)[f];keep=(a[:,:,0].max(1)>=1282)&(a[:,:,0].min(1)<=1389)&(a[:,:,1].max(1)>=410)&(a[:,:,1].min(1)<=441)
   for t in a[keep]:
    poly=Polygon(t[:,:2]);
    if poly.area>1e-9:tt.append(t);pp.append(poly)
  tree=STRtree(pp);lo=[];rows=[];cols=[];vals=[];rhs=[]
  for pt in P:
   po=Point(pt);zz=[bary(tt[j],pt)@tt[j][:,2] for j in tree.query(po) if pp[j].buffer(1e-7).covers(po)];lo.append(max(zz) if zz else np.nan)
  lo=np.array(lo);assert np.isfinite(lo).all()
  for f in F:
   poly=Polygon(P[f])
   for j in tree.query(poly):
    inter=poly.intersection(pp[j]);
    if inter.geom_type!='Polygon' or inter.area<1e-10:continue
    for pt in np.asarray(inter.exterior.coords)[:-1]:
     a=bary(P[f],pt);b=bary(tt[j],pt)@tt[j][:,2];rows.extend([len(rhs)]*3);cols.extend(f);vals.extend(a);rhs.append(b+.045)
  A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),N)).tocsr();rhs=np.array(rhs);I=eye(N,format='csr');D=csr_matrix(np.diff(np.eye(N).reshape(-1,nr,N),n=2,axis=0).reshape(-1,N));M=D.shape[0];J=eye(M,format='csr');Z=lambda a,b:csr_matrix((a,b));tar=lo+.07;AA=vstack([hstack([-A,Z(len(rhs),N+M)]),hstack([I,-I,Z(N,M)]),hstack([-I,-I,Z(N,M)]),hstack([D,Z(M,N),-J]),hstack([-D,Z(M,N),-J])]);rhs2=np.r_[-rhs,tar,-tar,np.zeros(2*M)];fit=linprog(np.r_[np.zeros(N),np.ones(N),1.8*np.ones(M)],A_ub=AA,b_ub=rhs2,bounds=list(zip(lo+.05,lo+2.2))+[(0,None)]*(N+M),method='highs');print('root fit',sg,fit.success,flush=True)
  if not fit.success:rootfits.append(dict(sign=sg,success=False,message=fit.message));continue
  v=unproject(np.c_[P,fit.x[:N]],sg);f=F.copy();a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);
  if a[:,0].mean()<0:f=f[:,[0,2,1]];a=-a
  no=np.zeros_like(v)
  for j in range(3):np.add.at(no,f[:,j],a)
  uv=np.c_[np.repeat(np.linspace(0,1,len(xs)),nr),np.tile(np.linspace(0,1,nr),len(xs))];pr=h['meshes'][idx]['primitives'][0];pr['attributes']=dict(POSITION=add(v,'VEC3'),NORMAL=add(unit(no),'VEC3'),TEXCOORD_0=add(uv,'VEC2'));pr['indices']=add(f.ravel(),'SCALAR');h['meshes'][idx]['extras']['quad_indices']=Q.tolist();new[idx]=(v,f,prior[idx][2],uv,unit(no));rootfits.append(dict(sign=sg,success=True,quads=len(Q),constraints=len(rhs),max_front_relief_px=float((fit.x[:N]-lo).max()),min_constraint=float((A@fit.x[:N]-rhs).min())))

h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;(out/'diagnostic.glb').write_bytes(rr);re,tx,gg=load(out/'diagnostic.glb');assert all(all(np.array_equal(a[k],b[k]) for k in [0,1,3,4]) for i,(a,b) in enumerate(zip(prior,re)) if i not in [7,8]);assert rr[28+len(js):28+len(js)+len(buf)]==buf

def ih(r):
 n=struct.unpack_from('<I',r,12)[0];g=json.loads(r[20:20+n]);b=r[28+n:];return [sha(b[x.get('byteOffset',0):x.get('byteOffset',0)+x['byteLength']]) for i in g['images'][:39] for x in [g['bufferViews'][i['bufferView']]]]
assert ih(rr)==ih(source);print('saved',sha(rr),flush=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,21);small=ImageFont.truetype(font,17);canvas=Image.new('RGB',(1480,1500),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,15),'STAGE 01 | Geometry-anchored rim color and residue removal',font=ImageFont.truetype(bold,28),fill='#14283b');dr.text((20,57),'Fixed color; upper strip rebuilt from actual rim when enabled. Static CPU preview.',font=small,fill='#34485a')
for col,t in enumerate(['Reference','Before','After','Skin color only']):dr.text((20+365*col,92),t,font=head,fill='#14283b')
metrics=[]
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 y=126+k*270;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a');tex=oldtex;id0,a=view(prior,sg,side,4);tex=tx;id1,b=view(re,sg,side,4);_,c=view(re[:7],sg,side,4);ims=[Image.fromarray(refs[sg,side]),Image.fromarray(a),Image.fromarray(b),Image.fromarray(c)]
 for col,im in enumerate(ims):
  fac=min(345/im.width,230/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+365*col+(345-im.width)//2,y+28))
 for name,t,ps in [('before',oldtex,prior),('after',tx,re)]:
  tex=t;ids,rgb=view(ps,sg,side);r,gc,b=rgb.astype(float).transpose(2,0,1);dark=(r<135)&(gc<70)&(b<70)&(r>b*1.18);mm=mask[sg,side];metrics.append(dict(sign=sg,profile=bool(side),model=name,dark_iou=float((dark&mm).sum()/max(1,(dark|mm).sum())),extra=int((dark&~mm).sum()),missing=int((mm&~dark).sum())))
cs=(scripts/'cel_liner_stage01.py').read_text();exec(cs[cs.index('def angular(ps,sg,angle,tt,zoom=3):'):cs.index('angles=[0,15,30,45,60,75,90]')]);sweep=[]
dr.text((20,1210),'Intermediate views | fixed color, actual saved triangles',font=head,fill='#14283b')
for k,ang in enumerate([0,15,30,45,60,75,90]):
 dr.text((20+208*k,1240),f'{ang} deg',font=small,fill='#34485a');i0,_=angular(prior,1,ang,oldtex,2);i1,rgb=angular(re,1,ang,tx,2);sweep.append(dict(sign=1,angle=ang,id_difference=int((i0!=i1).sum())));im=Image.fromarray(rgb);im.thumbnail((205,180));canvas.paste(im,(20+208*k,1270))
for sg in [-1,1]:
 for ang in range(0,91,15):
  i0,_=angular(prior,sg,ang,oldtex,2);i1,_=angular(re,sg,ang,tx,2);sweep.append(dict(sign=sg,angle=ang,id_difference=int((i0!=i1).sum()),eye_mask_difference=int((np.isin(i0,[3,4,5,6])!=np.isin(i1,[3,4,5,6])).sum()),closed_background=int((binary_fill_holes(i1>=0)&(i1<0)).sum())))
dr.text((20,1465),'UNAPPROVED | Static diagnostic; no dynamic or UE5 verification.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
ss=(scripts/'curvature_stage01.py').read_text();exec(ss[ss.index('from shapely.strtree import STRtree\n@njit'):ss.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in [7,8]:
 v,f,*_=re[i];A=v[f];lo=A.min((0,1));hi=A.max((0,1));e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);contacts.append(dict(part=i,self=audit(A,A,True),nonmanifold=int((cnt>2).sum()),degenerate=int((np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)<1e-12).sum())))
 for j in range(len(re)):
  if j==i:continue
  v0,f0,*_=re[j];B=v0[f0];B=B[np.all(B.max(1)>=lo-1e-8,axis=1)&np.all(B.min(1)<=hi+1e-8,axis=1)];contacts.append(dict(part=i,other=j,**audit(A,B)))
report=dict(contacts=contacts,status='unapproved static geometry-anchored rim cleanup',input_sha256=sha(raw),source_sha256=sha(source),output_sha256=sha(rr),base_and_nonlash_geometry_uv_normals_exact=True,rootfits=rootfits,original_39_image_hashes_exact=True,source_buffer_prefix_exact=True,texture=stats,metrics=metrics,sweep=sweep,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Original profile tip conflict not resolved; root strip is an exploratory fit.','Color cleanup is a static diagnostic; no final UV, rig, morph, or engine test.','Rim thickness parameters manually selected in native projection units; common 3D spatial field.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',metrics,flush=True)
