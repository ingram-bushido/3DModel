'''Static separated lash and surface-field test. Usage: python surface_lash_stage01.py INPUT_ROOT TRANSITION_GLB OUTPUT_DIR'''
from pathlib import Path
import sys,hashlib,json,struct,io,copy
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.optimize import linprog
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt,gaussian_filter,map_coordinates
from scipy.spatial import cKDTree
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
from numba import njit
import cv2
root,inp,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True);scripts=Path(__file__).parent
sha=lambda x:hashlib.sha256(x).hexdigest();raw=inp.read_bytes();assert sha(raw)=='c45fa64416107f48a1310a3ad064454db8cc7ad2055d01ac1a1c2c49ae517433';assert sha((root/'model.glb').read_bytes())=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp);n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf);oldtex=tex.copy()
sc=1.01650740022;dy=5.906373097;dx=-.834178623;ds=-15.770334409;rate=6000*(2496/1520)/3.187733459448194*sc;so=((480+2087.645979287237)*(2496/1520)/3.187733459448194-1248)*sc+ds;zo=(.425*6000+480+260.7883875466915)/3.187733459448194*(2496/1520)*sc+(1-sc)*400+dy
unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def project(v,sg):return np.c_[1248+sg*v[:,1]*rate+dx,zo-v[:,2]*rate,1248+v[:,0]*rate+so]
def unproject(q,sg):return np.c_[(q[:,2]-1248-so)/rate,sg*(q[:,0]-1248-dx)/rate,(zo-q[:,1])/rate]
boxes=[(1270,400,1400,470),(1348,400,1432,470)];refs={};mask={};dist={}
for sg in [-1,1]:
 for side in [0,1]:
  name='ph3_00078_.png' if not side else ('ph3_00084_1.png' if sg==1 else 'ph3_00084_.png');im=Image.open(root/name).convert('RGB');im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else im;a=np.asarray(im.crop(boxes[side]));refs[sg,side]=a;r,c,b=a.transpose(2,0,1).astype(float);mm=(r<135)&(c<70)&(b<70)&(r>b*1.18);nn,ll,st,_=cv2.connectedComponentsWithStats(mm.astype('uint8'),8);mm=ll==1+np.argmax(st[1:,4]);mask[sg,side]=mm;dist[sg,side]=gaussian_filter(distance_transform_edt(mm)-distance_transform_edt(~mm),.65)
traces=[[[1283,436.6,437.1],[1290,429.7,434.2],[1298,424.4,431.6],[1308,420.2,427.9],[1320,416.8,425.2],[1333,414.2,424.1],[1347,413.1,424.4],[1358,413.1,426.1],[1365,415.4,427.6],[1374,418,426.4],[1381,420,424],[1388,422.1,422.5]],[[1283,444.3,444.7],[1290,438.9,440.8],[1297,433.8,436],[1304,429.4,432],[1311,426.7,428]]]
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
new=list(prior);fits=[];surface_nasal="--nasal-surface" in sys.argv
for k,tr in enumerate(map(np.array,traces)):
 if surface_nasal and k==1:continue
 xs=np.linspace(tr[0,0],tr[-1,0],int(np.ceil((tr[-1,0]-tr[0,0])/2))+1);nr=4;top=PchipInterpolator(tr[:,0],tr[:,1])(xs);bot=PchipInterpolator(tr[:,0],tr[:,2])(xs);P=np.c_[np.repeat(xs,nr),(top[:,None]+(bot-top)[:,None]*np.linspace(0,1,nr)).ravel()];Q=np.array([[i*nr+j,(i+1)*nr+j,(i+1)*nr+j+1,i*nr+j+1] for i in range(len(xs)-1) for j in range(nr-1)]);F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]);rows=[];rhs=[];lower=[]
 for sg in [-1,1]:
  tt=[];pp=[]
  for v,f,*_ in prior[:7]:
   a=project(v,sg)[f];keep=(a[:,:,0].max(1)>=1278)&(a[:,:,0].min(1)<=1390)&(a[:,:,1].max(1)>=408)&(a[:,:,1].min(1)<=450)
   for t in a[keep]:
    poly=Polygon(t[:,:2]);
    if poly.area>1e-9:tt.append(t);pp.append(poly)
  tree=STRtree(pp);low=[]
  for pt in P:
   po=Point(pt);v=[bary(tt[j],pt)@tt[j][:,2] for j in tree.query(po) if pp[j].buffer(1e-7).covers(po)];low.append(max(v) if v else np.nan)
  lower.append(low)
  for f in F:
   poly=Polygon(P[f]);
   for j in tree.query(poly):
    c=poly.intersection(pp[j]);
    if c.geom_type!='Polygon' or c.area<1e-9:continue
    for pt in np.asarray(c.exterior.coords)[:-1]:
     a=bary(P[f],pt);b=bary(tt[j],pt)@tt[j][:,2];r=np.zeros(len(P));r[f]=a;rows.append(r);rhs.append(b+.08)
 A=np.array(rows);rhs=np.array(rhs);lo=np.nanmax(lower,axis=0);assert np.isfinite(lo).all();low=lo+.10;high=lo+2.4
 # Choose near-surface depth nearest the joint profile silhouette, then solve linear L1 fit with exact triangle constraints and smoothness penalty.
 cand=low[:,None]+np.linspace(0,2.3,24);H=np.broadcast_to(P[:,1,None],cand.shape);sd=(dist[-1,1]+dist[1,1])/2;vv=map_coordinates(sd,[H-400-.5,cand-1348-.5],order=1,mode='nearest');tar=cand[np.arange(len(P)),np.argmin(np.maximum(.15-vv,0)**2+.25*(cand-low[:,None])**2,axis=1)];N=len(P);D=np.diff(np.eye(N).reshape(-1,4,N),n=2,axis=0).reshape(-1,N);M=len(D);Z=np.zeros((len(A),N+M));I=np.eye(N);J=np.eye(M);AA=np.vstack([np.c_[-A,Z],np.c_[I,-I,np.zeros((N,M))],np.c_[-I,-I,np.zeros((N,M))],np.c_[D,np.zeros((M,N)),-J],np.c_[-D,np.zeros((M,N)),-J]]);b=np.r_[-rhs,tar,-tar,np.zeros(2*M)];fit=linprog(np.r_[np.zeros(N),np.ones(N),2*np.ones(M)],A_ub=AA,b_ub=b,bounds=list(zip(low,high))+[(0,None)]*(N+M),method='highs');print('FIT',k,fit.success,flush=True)
 if not fit.success:fits.append(dict(part=k,status='infeasible'));continue
 d=fit.x[:N]
 for sg in [-1,1]:
  v=unproject(np.c_[P,d],sg);f=F.copy();n=unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]));
  if n[:,0].mean()<0:f=f[:,[0,2,1]]
  no=np.zeros_like(v);nn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);
  for j in range(3):np.add.at(no,f[:,j],nn)
  uv=np.c_[np.repeat((xs-xs[0])/(xs[-1]-xs[0]),nr),np.tile(np.linspace(0,1,nr),len(xs))];idx=7+2*int(sg>0)+k;new[idx]=(v,f,prior[idx][2],uv,unit(no));h['meshes'][idx]['extras']['quad_indices']=Q.tolist()
 fits.append(dict(part=k,quads=len(Q),constraints=len(A),max_front_relief_px=float((d-lo).max()),min_constraint=float(np.min(A@d-rhs))))
def add(a,typ):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34963 if typ=='SCALAR' else 34962));ai=len(h['accessors']);z=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':z.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(z);return ai
for i in range(7,11):
 v,f,m,uv,no=new[i];p=h['meshes'][i]['primitives'][0];p['attributes']=dict(POSITION=add(v,'VEC3'),NORMAL=add(no,'VEC3'),TEXCOORD_0=add(uv,'VEC2'));p['indices']=add(f.ravel(),'SCALAR')
if surface_nasal:
 # Treat the finest nasal accent as pigment, rather than a free sheet that produces a hook in profile.
 keep=[0,1,2,3,4,5,6,7,9];new=[new[i] for i in keep];h['meshes']=[h['meshes'][i] for i in keep];h['nodes']=[dict(mesh=i,name=h['meshes'][i].get('name',str(i))) for i in range(len(keep))];h['scenes']=[dict(nodes=list(range(len(keep))))];h['scene']=0
 for sg in [-1,1]:
  a=np.array(traces[1]);xs=np.linspace(a[0,0],a[-1,0],100);t=PchipInterpolator(a[:,0],a[:,1])(xs);b=PchipInterpolator(a[:,0],a[:,2])(xs);poly=np.vstack([np.c_[xs,t],np.c_[xs[::-1],b[::-1]]]);mm=mask[sg,0].astype(np.uint8);cv2.fillPoly(mm,[np.round(poly-np.array(boxes[0][:2])).astype(np.int32)],1);mask[sg,0]=mm.astype(bool);dist[sg,0]=gaussian_filter(distance_transform_edt(mm>0)-distance_transform_edt(mm==0),.65)
s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);
def view(ps,sg,side,zoom=1,attrs=False):
 box=boxes[side];H=(box[3]-box[1])*zoom;W=(box[2]-box[0])*zoom;z=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);vals=np.zeros((H,W,3));rgb=np.full((H,W,3),245,np.uint8)
 for i,(v,f,m,uv,no) in enumerate(ps):
  p=project(v,sg);q=p[:,[2,1,0]].copy() if side else p.copy();q[:,:2]=(q[:,:2]-box[:2])*zoom;a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H)
  if attrs:araster(q,f[keep],p,z,ids,vals,i)
  else:raster(q,f[keep],uv,no,tex[m],True,z,rgb,ids,i,False,np.array([1.,0,0]))
 return ids,vals if attrs else rgb
# Fit pigment at visible 3D skin sample positions, not by blending projections in UV.
samples={};stats=[]
for sg in [-1,1]:
 X=[];Y=[]
 for side in [0,1]:
  ids,vs=view(new,sg,side,attrs=True);ok=(ids==1+int(sg>0))|(ids==0);q=vs[ok];vv=dist[sg,side][ok];region=(q[:,0]>1279)&(q[:,0]<1393)&(q[:,1]>409)&(q[:,1]<466);X.append(q[region]);Y.append(np.clip(vv[region],-3,3))
 X=np.concatenate(X);Y=np.concatenate(Y);samples[sg]=(cKDTree(X),Y);print('SURFACE',sg,len(X),flush=True)
for i in [0,1,2]:
 v,f,m,uv,no=prior[i];p=project(v,1);p[:,0]=1248+np.abs(v[:,1])*rate+dx;a=p[f];local=(a[:,:,0].max(1)>1277)&(a[:,:,0].min(1)<1396)&(a[:,:,1].max(1)>407)&(a[:,:,1].min(1)<469)
 base=tex[m];base=cv2.resize(base,(base.shape[1]*3,base.shape[0]*3),interpolation=cv2.INTER_CUBIC) if i else base.copy();H,W=base.shape[:2];q=np.c_[uv*np.array([W,H]),np.zeros(len(uv))];z=np.full((H,W),-1.,np.float32);ids=np.full((H,W),-1,np.int16);val=np.zeros((H,W,3),np.float32);araster(q,f[local],v,z,ids,val,1);cov=ids==1;ids.fill(-1);z.fill(-1);araster(q,f[~local],v,z,ids,val,2);other=ids==2;allow=cov&~other
 r,c,b=base.transpose(2,0,1).astype(np.float32);dark=(r<195)&(c<150)&(b<150)&(r>b*1.06);clear=(cv2.dilate((dark&allow).astype(np.uint8),np.ones((9 if i else 5,9 if i else 5),np.uint8))>0)&allow;clean=cv2.inpaint(base,clear.astype(np.uint8),9 if i else 5,cv2.INPAINT_TELEA)
 if surface_nasal:
  # Remove both the dark center and the lighter fringe. Extrapolate nearby clean skin, not ghost pigment.
  r,c,b=base.transpose(2,0,1).astype(np.float32);healthy=(r>224)&(c>166)&(b>150)&(r-c>8)&(r-c<88);clear2=allow&(~healthy);yy,xx=np.where(allow)
  if len(yy):
   y0=max(0,yy.min()-80);y1=min(H,yy.max()+81);x0=max(0,xx.min()-80);x1=min(W,xx.max()+81);hh=healthy[y0:y1,x0:x1];cc=base[y0:y1,x0:x1].astype(np.float32);idx=distance_transform_edt(~hh,return_distances=False,return_indices=True);fill=cc[idx[0],idx[1]];fill=cv2.GaussianBlur(fill,(0,0),4 if i else 2);z=clear2[y0:y1,x0:x1];clean[y0:y1,x0:x1][z]=np.uint8(np.round(fill[z]));clear|=clear2
 clean[~allow]=base[~allow];paint=clean.copy();coords=val[allow].astype(float);ss=np.where(coords[:,1]<0,-1,1);alpha=np.zeros(len(coords))
 for sg in [-1,1]:
  ix=np.where(ss==sg)[0];pp=project(coords[ix],sg);inside=(pp[:,0]>1279)&(pp[:,0]<1393)&(pp[:,1]>409)&(pp[:,1]<466);ii=ix[inside];pp=pp[inside];tree,Y=samples[sg]
  for start in range(0,len(ii),25000):
   j=ii[start:start+25000];pr=pp[start:start+25000];dd,kk=tree.query(pr,k=12);w=np.exp(-.5*(dd/1.2)**2);sdf=(w*Y[kk]).sum(1)/np.maximum(w.sum(1),1e-10);alpha[j]=np.clip(.5+sdf/.9,0,1)*(dd[:,0]<3.)
 paint[allow]=np.uint8(np.round(clean[allow]*(1-alpha[:,None])+np.array([44,14,12])*alpha[:,None]));tex[m]=paint;stream=io.BytesIO();Image.fromarray(paint).save(stream,format='PNG');png=stream.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(png);vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(png)));im=len(h['images']);h['images'].append(dict(bufferView=vi,mimeType='image/png',name='Surface_liner_field_'+str(i)));t=len(h['textures']);h['textures'].append(dict(source=im));h['materials'][m]['pbrMetallicRoughness']['baseColorTexture']['index']=t;stats.append(dict(part=i,cleared=int(clear.sum()),changed=int(np.any(paint!=base,axis=2).sum()),nonlocal_changed=int(np.any(paint[~allow]!=base[~allow],axis=1).sum()),conflict=int((cov&other).sum())));print('BAKE',stats[-1],flush=True)
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;(out/'diagnostic.glb').write_bytes(rr);re,tx,gg=load(out/'diagnostic.glb');assert all(all(np.array_equal(a[k],b[k]) for k in [0,1,3,4]) for a,b in zip(prior[:7],re[:7]));print('SAVE',sha(rr),flush=True)
metrics=[]
for sg in [-1,1]:
 for side in [0,1]:
  for label,ps,tt in [('before',prior,oldtex),('after',re,tx)]:
   tex=tt;ids,rgb=view(ps,sg,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);mm=mask[sg,side];metrics.append(dict(side=sg,profile=bool(side),model=label,dark_iou=float((dark&mm).sum()/max(1,(dark|mm).sum())),dark_extra=int((dark&~mm).sum()),dark_missing=int((~dark&mm).sum()),white=int(np.isin(ids,[3,5]).sum()),iris=int(np.isin(ids,[4,6]).sum())))
print('METRICS',metrics,flush=True)
canvas=Image.new('RGB',(1500,1280),'#f6f7f9');dr=ImageDraw.Draw(canvas);font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,24);small=ImageFont.truetype(font,17);dr.text((20,15),'STAGE 01 | Independent lash and surface liner field',font=ImageFont.truetype(bold,30),fill='#14283b');dr.text((20,57),'Fixed eyelids and eyes; native-pixel unlit comparison.',font=small,fill='#34485a')
for col,lab in enumerate(['Original','Previous','New candidate','Independent lashes only']):dr.text((20+370*col,96),lab,font=head,fill='#14283b')
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 yy=140+k*276;dr.text((20,yy),('PROFILE' if side else 'FRONT')+(' | mirrored negative side' if sg<0 else ' | positive side'),font=small,fill='#34485a');ims=[Image.fromarray(refs[sg,side])];tex=oldtex;ims.append(Image.fromarray(view(prior,sg,side,4)[1]));tex=tx;ims.append(Image.fromarray(view(re,sg,side,4)[1]));ids,rgb=view(re,sg,side,4);rgb[ids<7]=[230,218,211];ims.append(Image.fromarray(rgb));
 for col,im in enumerate(ims):
  fac=min(350/im.width,220/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+370*col+(350-im.width)//2,yy+30))
dr.text((20,1250),'UNAPPROVED | Static diagnostic. No rig, morph, full sweep or UE5 test.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
ss=(scripts/'curvature_stage01.py').read_text();exec(ss[ss.index('from shapely.strtree import STRtree\n@njit'):ss.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in range(7,len(re)):
 v,f,*_=re[i];A=v[f];D=np.concatenate([v[f] for v,f,*_ in re[:7]]);lo=A.min((0,1));hi=A.max((0,1));D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];contacts.append(dict(part=i,base=audit(A,D),self=audit(A,A,True),degenerate=int((np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)<1e-12).sum())))
 for j in range(7,i):
  v2,f2,*_=re[j];B=v2[f2];contacts.append(dict(pair=[i,j],**audit(A,B)))
report=dict(status='unapproved independent lash and surface field diagnostic',input_sha256=sha(raw),output_sha256=sha(rr),source_sha256=sha((root/'model.glb').read_bytes()),source_geometry_7_parts_exact=True,source_buffer_prefix_exact=rr[28+struct.unpack_from('<I',rr,12)[0]:][:len(buf)]==buf,fit=fits,surface_nasal=surface_nasal,texture=stats,metrics=metrics,contacts=contacts,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Native reference masks approximate; registration approximate.','Same reference masks used for fit/evaluation.','No rig/morph/UE5 or full sweep; original production unchanged.']);(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('CONTACTS',contacts,flush=True)
# Distinguish missing surface pigment from silhouette and quantify feasibility of side-only sheets.
if surface_nasal:
 tex=tx;missing=[];feasibility=[]
 for sg in [-1,1]:
  fids,fp=view(re,sg,0,attrs=True);ids,rgb=view(re,sg,1);_,pos=view(re,sg,1,attrs=True);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);miss=mask[sg,1]&~dark;skin=miss&(ids>=0)&(ids<3);q=pos[skin];a=np.floor(q[:,:2]-np.array(boxes[0][:2])).astype(int);valid=(a[:,0]>=0)&(a[:,0]<fp.shape[1])&(a[:,1]>=0)&(a[:,1]<fp.shape[0]);q=q[valid];a=a[valid];vis=np.abs(q[:,2]-fp[a[:,1],a[:,0],2])<1.;missing.append(dict(sign=sg,side_missing=int(miss.sum()),skin_samples=int(skin.sum()),front_visible_approx=int(vis.sum()),front_visible_outside_dark=int((vis&~mask[sg,0][a[:,1],a[:,0]]).sum())))
  # Front-facing normal x = -d(lateral)/d(profile depth), after orienting sheet toward the side.
  # Solve for minimum possible max separation while requiring positive depth slope on EVERY triangle.
  tt=[];pp=[]
  for v,f,*_ in re:
   a=project(v,sg)[f][:,:,[2,1,0]];keep=(a[:,:,0].max(1)>=1358)&(a[:,:,0].min(1)<=1420)&(a[:,:,1].max(1)>=409)&(a[:,:,1].min(1)<=440)
   for t in a[keep]:
    poly=Polygon(t[:,:2]);
    if poly.area>1e-9:tt.append(t);pp.append(poly)
  tree=STRtree(pp)
  profiles=[('temporal',[[1360,417.3,417.8],[1365,416.9,419.5],[1370,416.3,421.7],[1375,415.1,422.5],[1380,413.8,423.0]]),('nasal',[[1403,412.2,421.4],[1407,413.4,427.8],[1411,415.7,433.5],[1414,419.4,429.3],[1418,425.0,425.5]])]
  for name,tr in profiles:
   tr=np.array(tr);xs=np.linspace(tr[0,0],tr[-1,0],int(np.ceil((tr[-1,0]-tr[0,0])/1.5))+1);top=PchipInterpolator(tr[:,0],tr[:,1])(xs);bot=PchipInterpolator(tr[:,0],tr[:,2])(xs);P=np.c_[np.repeat(xs,3),(top[:,None]+(bot-top)[:,None]*np.linspace(0,1,3)).ravel()];N=len(P);Q=np.array([[i*3+j,(i+1)*3+j,(i+1)*3+j+1,i*3+j+1] for i in range(len(xs)-1) for j in range(2)]);F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]);lo=[];AA=[];rhs=[]
   for pt in P:
    po=Point(pt);ls=[bary(tt[j],pt)@tt[j][:,2] for j in tree.query(po) if pp[j].buffer(1e-7).covers(po)];lo.append(max(ls) if ls else np.nan)
   lo=np.array(lo)
   if not np.isfinite(lo).all():feasibility.append(dict(sign=sg,kind=name,status='outside side surface'));continue
   for f in F:
    poly=Polygon(P[f]);mat=np.c_[P[f],np.ones(3)];coef=np.linalg.inv(mat)[0];r=np.zeros(N+1);r[f]=-coef;AA.append(r);rhs.append(-.015)
    for j in tree.query(poly):
     cut=poly.intersection(pp[j]);
     if cut.geom_type!='Polygon' or cut.area<1e-9:continue
     for pt in np.asarray(cut.exterior.coords)[:-1]:
      r=np.zeros(N+1);r[f]=-bary(P[f],pt);AA.append(r);rhs.append(-float(bary(tt[j],pt)@tt[j][:,2])-.08)
   # Vertex clearance upper bound relative to foremost base geometry: a necessary, not sufficient, attachment test.
   AA=np.vstack([AA,np.c_[np.eye(N),-np.ones(N)]]);rhs=np.r_[rhs,lo];ft=linprog(np.r_[np.zeros(N),1.],A_ub=AA,b_ub=rhs,bounds=[(float(x+.08),None) for x in lo]+[(0,None)],method='highs');feasibility.append(dict(sign=sg,kind=name,success=bool(ft.success),minimum_max_vertex_relief_px=float(ft.x[-1]) if ft.success else None,near_surface_limit_px=1.,near_surface_possible=bool(ft.success and ft.x[-1]<=1.),constraints=len(AA)))
 report['profile_missing_surface_audit']=missing;report['profile_sheet_front_culling_feasibility']=feasibility;report['limitations'].append('Front visibility audit uses approximate raster correspondence (1 native pixel depth tolerance). Side LP tests only the selected traced ribbons and vertex relief limit; no side-only sheet added.');report['script_sha256']=sha(Path(__file__).read_bytes());(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('MISSING',missing,'CULL',feasibility,flush=True)
