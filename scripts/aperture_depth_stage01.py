"""Static aperture depth trial. Usage: python aperture_depth_stage01.py INPUT_ROOT SURFACE_B_GLB OUTPUT_DIR"""
from pathlib import Path
import sys,hashlib,json,struct,io,copy
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import distance_transform_edt,gaussian_filter,binary_fill_holes
from numba import njit
import cv2
root,inp,out=map(Path,sys.argv[1:4]);scripts=Path(__file__).parent;s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('sc=1.0165'):s.index('traces=')]);s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('def view(ps,sg,side'):s.index('# Fit pigment')]);
from scipy.interpolate import PchipInterpolator,UnivariateSpline
from shapely.geometry import Polygon,Point
from shapely import points,distance,covers
from scipy.ndimage import binary_erosion
from scipy.sparse import coo_matrix
out.mkdir(parents=True,exist_ok=True);raw=inp.read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest();assert sha(raw)=='efd41e7d82c5b578ee9cf9ed69e377545651b4edabdc60167cc4ff468f62cbed'
def finish_audit():
 from collections import defaultdict
 re,tx,gg=load(out/'diagnostic.glb');report=json.loads((out/'report.json').read_text());assert report['output_sha256']==hashlib.sha256((out/'diagnostic.glb').read_bytes()).hexdigest()
 ss=(scripts/'cel_liner_stage01.py').read_text();exec(ss[ss.index('def angular(ps,sg,angle,tt,zoom=3):'):ss.index('angles=[0,15,30,45,60,75,90]')],globals())
 sweep=[];oblique={}
 for sg in [-1,1]:
  for angle in range(0,91,15):
   i0,b=angular(prior,sg,angle,tex,2);i1,a=angular(re,sg,angle,tx,2);e0=np.isin(i0,[3,4,5,6]);e1=np.isin(i1,[3,4,5,6]);sweep.append(dict(sign=sg,angle=angle,eye_mask_difference=int((e0^e1).sum()),closed_background=int((binary_fill_holes(i1>=0)&(i1<0)).sum())))
   if angle==45:oblique[sg]=(b,a)
 def images(p):
  b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);buf=b[28+n:];return [hashlib.sha256(buf[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]).hexdigest() for im in g['images'] for v in [g['bufferViews'][im['bufferView']]]]
 h0=images(root/'model.glb');h1=images(out/'diagnostic.glb');assert h0==h1[:len(h0)];report['original_images_exact']=len(h0);report['sweep']=sweep
 def angles(v,f):
  a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n=a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-20);e=defaultdict(list)
  for i,t in enumerate(f):
   for x,y in zip(t,np.roll(t,-1)):e[tuple(sorted((int(x),int(y))))].append(i)
  p=np.array([a for a in e.values() if len(a)==2]);ang=np.degrees(np.arccos(np.clip(np.sum(n[p[:,0]]*n[p[:,1]],axis=1),-1,1)));return float(ang.max()),float(np.percentile(ang,95))
 report['lid_curvature']=[dict(part=j,before=angles(*prior[j][:2]),after=angles(*re[j][:2])) for j in [1,2]]
 report['iris_mirror_max_model_units']=float(np.max(abs(re[4][0]*[1,-1,1]-re[6][0])))
 # Full appearance comparison plus isolated visible aperture and oblique views.
 font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,15);canvas=Image.new('RGB',(1480,1600),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,13),'STAGE 01 | Shared-depth aperture reconstruction',font=ImageFont.truetype(bold,28),fill='#14283b');dr.text((20,53),'Upper occluded rows excluded; fixed frontal YZ, exact depth-order constraints. Unapproved static CPU diagnostic.',font=small,fill='#34485a')
 for j,t in enumerate(['Reference','Before | full','After | full','After | lash hidden']):dr.text((20+365*j,92),t,font=head,fill='#14283b')
 def paste(a,j,y,maxh=210):
  im=Image.fromarray(a);fac=min(345/im.width,maxh/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+365*j+(345-im.width)//2,y+25+(maxh-im.height)//2))
 for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
  y=125+k*260;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a')
  for j,a in enumerate([refs[sg,side],view(prior,sg,side,4)[1],view(re,sg,side,4)[1],view(re[:7],sg,side,4)[1]]):paste(a,j,y)
 y=1165;dr.text((20,y),'OBLIQUE 45 degrees | no reference artwork',font=head,fill='#14283b');
 for j,(sg,k) in enumerate([(-1,0),(-1,1),(1,0),(1,1)]):
  dr.text((20+365*j,y+30),f'eye {sg:+d} | '+('before' if k==0 else 'after'),font=small,fill='#34485a');paste(oblique[sg][k],j,y+35,245)
 dr.text((20,1550),'NOT APPROVED | Profile eye silhouette improved; lash/liner and iris appearance remain unresolved.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
 report['comparison_sha256']=hashlib.sha256((out/'comparison.png').read_bytes()).hexdigest();report['script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('EXTRA AUDIT',report['original_images_exact'],report['lid_curvature'],report['iris_mirror_max_model_units'],sum(x['closed_background'] for x in sweep),flush=True)
if '--audit-only' in sys.argv:
 finish_audit();sys.exit(0)
polys=[np.array([[1294,439],[1303,430],[1318,425],[1348,424],[1361,426],[1364,432],[1361,441],[1356,450],[1348,456],[1338,461],[1320,462],[1308,458],[1300,450]]),np.array([[1381,425],[1387,423],[1398,422],[1401,427],[1399,437],[1397,449],[1395,456],[1391,462],[1386,455],[1383,447],[1381,437]])]
refeye={}
for sg in [-1,1]:
 for side in [0,1]:
  a=refs[sg,side].astype(float);r,c,b=a.transpose(2,0,1);poly=np.zeros(r.shape,np.uint8);cv2.fillPoly(poly,[polys[side]-np.array(boxes[side][:2])],1);refeye[sg,side]=(poly>0)&~((r<135)&(c<70)&(b<70)&(r>b*1.18))&((b>r+3)|((r-c<17)&(r-b<20)))
# Side target: actual visible eye footprint, not iris pigment. Fit depth center/width at shared rows; exclude near-tip rows with tiny widths.
ids,_=view(prior[:7],1,1,4);eye=np.isin(ids,[3,4,5,6]);samples=[]
for y in range(426,460):
 t=np.where(refeye[1,1][y-400])[0]+1348+.5; p=np.where(eye[(y-400)*4+2])[0]/4+1348+.125
 if len(t)<5 or len(p)<16:continue
 tl,th=t.min()-.5,t.max()+.5;pl,ph=p.min()-.125,p.max()+.125
 samples.append([y+.5, (pl+ph)/2,(tl+th)/2,(th-tl)/(ph-pl),pl,ph,tl,th])
samples=np.array(samples);ys=samples[:,0];valid=(ys>=432.5)&(ys<=456.5);t=ys[valid];center=np.polynomial.Polynomial.fit(t,samples[valid,1],2);shift=np.polynomial.Polynomial.fit(t,samples[valid,2]-samples[valid,1],2);logscale=np.polynomial.Polynomial.fit(t,np.log(samples[valid,3]),1);ys=t
print('ROWS',samples.tolist(),flush=True)
# Shared monotone x transform in front projection, with fixed seam. Exact common iris front YZ dimensions, no new topology.
def transform(v,sg,inner,outer,amt):
 p=project(v,sg);q=p.copy();pt=points(p[:,:2]);inside=covers(outer,pt);d0=distance(inner,pt);d1=distance(outer.boundary,pt);w=np.where(inside,d1/np.maximum(d0+d1,1e-9),0);w=w*w*(3-2*w);yy=np.clip(p[:,1],ys.min(),ys.max());a=np.clip(np.exp(logscale(yy)),.95,1.05);d=np.clip(shift(yy),-1.2,0.2);c=center(yy);q[:,2]+=amt*w*(d+(a-1)*(p[:,2]-c));vv=unproject(q,sg);vv[:,1:]=v[:,1:];vv[~inside]=v[~inside];return vv,w
pairs=[(-1,1,3,4,7),(1,2,5,6,8)];new=list(prior);stats=[]
for sg,li,wi,ii,la in pairs:
 v,f,m,uv,no=prior[li];nc=len(v)-640;inner=Polygon(project(v[:80],sg)[:,:2]);outer=Polygon(project(v[-nc:],sg)[:,:2]);assert outer.is_valid and inner.is_valid and outer.covers(inner)
 for j in [li,wi,ii,la]:
  v,f,m,uv,no=prior[j];vv,w=transform(v,sg,inner,outer,1.)
  if j==li:vv[-nc:]=v[-nc:]
  a=np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]);nn=np.zeros_like(vv)
  for k in range(3):np.add.at(nn,f[:,k],a)
  nn=unit(nn);nn[np.linalg.norm(nn,axis=1)<.5]=no[np.linalg.norm(nn,axis=1)<.5];new[j]=(vv,f,m,uv,nn);stats.append(dict(part=j,delta_px=float(np.max(abs(vv[:,0]-v[:,0]))*rate),front_YZ_exact=bool(np.array_equal(vv[:,1:],v[:,1:])),seam_fixed=bool(np.array_equal(vv[-nc:],v[-nc:])) if j==li else None))
# Reconcile independent triangulations on their exact shared frontal projections.
# Preserve original depth order on each overlap, using a fraction of the original clearance.
from scipy.optimize import linprog
from scipy.sparse import eye,hstack,vstack,csr_matrix
from shapely.strtree import STRtree
from shapely.geometry import Polygon
reconciliation=[]
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
for sg,li,wi,ii,la in pairs:
 for j,others in [(ii,[0,li,wi]),(la,[0,li,wi,ii])]:
  v,f,m,uv,no=new[j];p=project(v,sg);old=project(prior[j][0],sg);N=len(v);rows=[];cols=[];vals=[];rhs=[]
  for k in others:
   a,ff,*_=new[k];q=project(a,sg);oq=project(prior[k][0],sg);tri=q[ff];told=oq[ff];keep=(tri[:,:,0].max(1)>=p[:,0].min())&(tri[:,:,0].min(1)<=p[:,0].max())&(tri[:,:,1].max(1)>=p[:,1].min())&(tri[:,:,1].min(1)<=p[:,1].max());tt=tri[keep];oo=told[keep];pol=[Polygon(t[:,:2]) for t in tt];valid=[i for i,x in enumerate(pol) if x.area>1e-10];tt=tt[valid];oo=oo[valid];pol=[pol[i] for i in valid];tree=STRtree(pol)
   for f0 in f:
    poly=Polygon(p[f0,:2]);
    if poly.area<1e-10:continue
    for z in tree.query(poly):
     inter=poly.intersection(pol[z]);
     if inter.geom_type!='Polygon' or inter.area<1e-10:continue
     xy=np.asarray(inter.exterior.coords)[:-1];a=np.array([bary(p[f0],pt) for pt in xy]);b=np.array([bary(tt[z],pt) for pt in xy]);orig=a@old[f0,2]-b@oo[z,:,2];sign=1 if orig.mean()>0 else -1
     # Tiny interpolation/float noise at shared boundary is not meaningful.
     if (sign*orig).min() < -.002:raise RuntimeError(f'original depth order reverses {j} {k} {orig}')
     for aa,bb,dd in zip(a,b,orig):
      rows.extend([len(rhs)]*3);cols.extend(f0);vals.extend(-sign*aa);rhs.append(-sign*(bb@tt[z,:,2])-min(.025,max(.001,abs(dd)*.25)))
  A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),N)).tocsr();I=eye(N,format='csr');tar=p[:,2].copy();Z=csr_matrix((len(rhs),N));fit=linprog(np.r_[np.zeros(N),np.ones(N)],A_ub=vstack([hstack([A,Z]),hstack([I,-I]),hstack([-I,-I])]),b_ub=np.r_[rhs,tar,-tar],bounds=[(float(t-3),float(t+3)) for t in tar]+[(0,None)]*N,method='highs');reconciliation.append(dict(part=j,success=bool(fit.success),constraints=len(rhs),message=fit.message));print('RECONCILE',reconciliation[-1],flush=True)
  if not fit.success:continue
  p[:,2]=fit.x[:N];vv=unproject(p,sg);vv[:,1:]=v[:,1:];a=np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]);nn=np.zeros_like(vv)
  for k in range(3):np.add.at(nn,f[:,k],a)
  nn=unit(nn);nn[np.linalg.norm(nn,axis=1)<.5]=no[np.linalg.norm(nn,axis=1)<.5];new[j]=(vv,f,m,uv,nn);reconciliation[-1]['max_adjustment_px']=float(np.max(abs(fit.x[:N]-tar)))
# GLB accessor-only update.
n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf)
def add(a):
 a=np.ascontiguousarray(a,dtype='<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34962));ai=len(h['accessors']);h['accessors'].append(dict(bufferView=vi,componentType=5126,count=len(a),type='VEC3',min=a.min(0).tolist(),max=a.max(0).tolist()));return ai
for j in range(1,len(new)):
 a=h['meshes'][j]['primitives'][0]['attributes'];a['POSITION']=add(new[j][0]);a['NORMAL']=add(new[j][4]);
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;(out/'diagnostic.glb').write_bytes(rr);re,tx,gg=load(out/'diagnostic.glb');assert rr[28+len(js):28+len(js)+len(buf)]==buf;assert all(np.array_equal(a[1],b[1]) and np.array_equal(a[3],b[3]) and np.array_equal(a[0][:,1:],b[0][:,1:]) for a,b in zip(prior,re));assert all(np.array_equal(prior[0][k],re[0][k]) for k in [0,1,3,4]);
metrics=[]
for sg in [-1,1]:
 for side in [0,1]:
  for label,ps in [('before',prior),('after',re)]:
   ids,rgb=view(ps,sg,side);ids0,_=view(ps[:7],sg,side);e=np.isin(ids,[3,4,5,6]);e0=np.isin(ids0,[3,4,5,6]);mm=refeye[sg,side];r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);metrics.append(dict(sign=sg,side=side,label=label,ref=int(mm.sum()),visible=int(e.sum()),bare=int(e0.sum()),overlap=int((e0&mm).sum()),extra=int((e0&~mm).sum()),missing=int((mm&~e0).sum()),eye_iou=float((e0&mm).sum()/(e0|mm).sum()),lash_eye_difference=int((e^e0).sum()),dark_iou=float((dark&mask[sg,side]).sum()/(dark|mask[sg,side]).sum())))
print('METRICS',metrics,flush=True)
# Audit actual triangles and local topology. Only AABB-local pairs.
s=(scripts/'curvature_stage01.py').read_text();exec(s[s.index('from shapely.strtree import STRtree\n@njit'):s.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for sg,li,wi,ii,la in pairs:
 for j in [li,wi,ii,la]:
  v,f,*_=re[j];A=v[f];lo=A.min((0,1));hi=A.max((0,1));e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);contacts.append(dict(i=j,j=j,**audit(A,A,True),nonmanifold=int((cnt>2).sum()),degenerate=int((np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)<1e-12).sum())))
  for k in [0,li,wi,ii,la]:
   if k>=j:continue
   v0,f0,*_=re[k];B=v0[f0];B=B[np.all(B.max(1)>=lo-1e-8,axis=1)&np.all(B.min(1)<=hi+1e-8,axis=1)];contacts.append(dict(i=j,j=k,**audit(A,B)))
print('CONTACTS',contacts,flush=True)
# compare actual GLB renders with and without lash; overlay reference mask and bare mesh mask.
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,15);canvas=Image.new('RGB',(1480,1200),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,13),'STAGE 01 | Aperture and shared-depth audit',font=ImageFont.truetype(bold,28),fill='#14283b');dr.text((20,53),'Fixed frontal YZ and face seam; one shared profile depth transform. Static CPU diagnostic, not approved.',font=small,fill='#34485a')
for j,t in enumerate(['Reference','Before | no lash','Reconciled | no lash','Reconciled | full']):dr.text((20+365*j,92),t,font=head,fill='#14283b')
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 y=125+k*260;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a')
 for j,a in enumerate([refs[sg,side],view(prior[:7],sg,side,4)[1],view(re[:7],sg,side,4)[1],view(re,sg,side,4)[1]]):
  im=Image.fromarray(a);fac=min(345/im.width,210/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+365*j+(345-im.width)//2,y+25))
dr.text((20,1170),'No production or motion changes. Reference masks are approximate, not anatomical boundaries.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='unapproved shared-depth aperture trial',source_sha256=sha((root/'model.glb').read_bytes()),input_sha256=sha(raw),output_sha256=sha(rr),samples=samples.tolist(),fit_rows=ys.tolist(),deformation=stats,reconciliation=reconciliation,metrics=metrics,contacts=contacts,body_arrays_exact=True,front_yz_exact=True,indices_uv_exact=True,original_buffer_prefix_exact=True,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Approximate eye mask, color predicate, not anatomical opening. Fit excludes upper lash-occluded rows and lower tip; low-degree polynomials.','No new lash design; no UE5 or dynamic verification.','Only paired same-side local contact tests, not full model.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['output_sha256'],flush=True)

finish_audit()
