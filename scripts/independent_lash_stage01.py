"""Independent cel-look ribbons. Static diagnostic; no baseline skin/eye deletion.
OPENBLAS_NUM_THREADS=1 python independent_lash_stage01.py INPUT_ROOT OUTPUT_DIR
"""
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Point,Polygon
from shapely.strtree import STRtree
p=Path(__file__).with_name('lash_stage01.py'); lash_src=p.read_text()
exec(compile(lash_src.split('# Root topology is selected')[0],str(p),'exec'))
traces=[('upper_band',False,1.1,[[1284,436.4,437.1],[1290,431,434.4],[1298,425.5,431.2],[1308,420.9,427.3],[1320,417.2,425.1],[1333,414.7,423.6],[1347,413.7,424.8],[1358,413.2,426],[1365,416,426.5],[1374,418.7,426],[1381,420.6,424.1],[1388,422.5,423]]),('nasal_lower',False,.65,[[1284,444.8,445.4],[1290,439.3,441.5],[1297,434.2,437],[1305,429.4,432.2],[1311,426.9,429.6]]),('temporal_liner',False,.16,[[1340,458.7,459.3],[1346,453.7,455],[1352,447,449.1],[1357,440.5,443.8],[1361,433,438.3],[1365,426.6,433.9],[1371,425.4,429]]),('temporal_side',True,.65,[[1360,417.7,418.4],[1365,416.8,419.4],[1371,416,421.4],[1377,414.5,423.3],[1383,412.8,423.5],[1388,411.5,423],[1394,411.1,422.6]]),('nasal_side',True,.55,[[1400,416,424],[1406,417.8,429.5],[1410,419.3,433.6],[1415,423.1,435.5],[1419,425.1,426]])]
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
def strip(tr,sign,side,relief):
 tt=[];pp=[];box=side_box if side else front_box
 for v,f,m,uv,no in original_parts:
  q=rawcoords(v,sign);q=q[:,[2,1,0]] if side else q;z=q[f];keep=(z[:,:,0].max(1)>=box[0]-5)&(z[:,:,0].min(1)<=box[2]+5)&(z[:,:,1].max(1)>=box[1]-5)&(z[:,:,1].min(1)<=box[3]+5)
  for a in z[keep]:
   poly=Polygon(a[:,:2]);
   if poly.area>1e-8:tt.append(a);pp.append(poly)
 tree=STRtree(pp);xs=np.linspace(tr[0,0],tr[-1,0],max(5,int(np.ceil((tr[-1,0]-tr[0,0])/(1.2 if side else 3)))+1));top=PchipInterpolator(tr[:,0],tr[:,1])(xs);bot=PchipInterpolator(tr[:,0],tr[:,2])(xs);nr=4;yy=top[:,None]+(bot-top)[:,None]*np.linspace(0,1,nr)[None,:];P=np.c_[np.repeat(xs,nr),yy.ravel()];Q=np.array([[i*nr+j,(i+1)*nr+j,(i+1)*nr+j+1,i*nr+j+1] for i in range(len(xs)-1) for j in range(nr-1)],int);F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]);lower=[]
 for pt in P:
  po=Point(pt);vals=[float(bary(tt[j],pt)@tt[j][:,2]) for j in tree.query(po) if pp[j].buffer(1e-7).covers(po)];lower.append(max(vals) if vals else np.nan)
 lower=np.array(lower);assert np.isfinite(lower).all();target=lower+np.tile(np.linspace(relief,.14,nr),len(xs));rows=[];rhs=[]
 for f in F:
  z=P[f];poly=Polygon(z)
  for j in tree.query(poly):
   c=poly.intersection(pp[j]);
   if c.geom_type!='Polygon' or c.area<1e-10:continue
   for pt in np.asarray(c.exterior.coords)[:-1]:
    a=bary(z,pt);b=bary(tt[j],pt)@tt[j][:,2];r=np.zeros(len(P));r[f]=-a;rows.append(r);rhs.append(-b-.08)
 fit=linprog(np.ones(len(P)),A_ub=np.asarray(rows),b_ub=np.asarray(rhs),bounds=[(float(x),float(x+12)) for x in target],method='highs');assert fit.success,fit.message
 d=fit.x;rawp=np.c_[P,d];rawp=rawp[:,[2,1,0]] if side else rawp;v=fromraw(rawp);v[:,1]*=sign;no=vertex_normals(v,F);axis=1 if side else 0;desired=sign if side else 1
 if np.mean(no[:,axis])*desired<0:F=F[:,[0,2,1]];Q=Q[:,[0,3,2,1]];no=vertex_normals(v,F)
 uv=np.c_[(P[:,0]-xs[0])/(xs[-1]-xs[0]),np.tile(np.linspace(0,1,nr),len(xs))];return v,F,uv,no,Q,dict(max_clearance_px=float(np.max(d-lower)),min_clearance_px=float(np.min(d-lower)),constraints=len(rows),quads=len(Q),vertices=len(v),intentional_boundary_edges=2*(len(xs)+nr-2))
# Native reference pigment mapped to existing UV surface, never modify source
# image bytes. Visibility and normal weighting distinguish the two projections.
# Only atlas texels hit by target-region triangles, and no nonlocal UV overlap,
# are changed. This is a diagnostic material, not final texture work.
from scipy.ndimage import gaussian_filter
frontmask=np.stack([flm,fm]).astype(np.float64);sidemask=np.stack([sm,slm]).astype(np.float64)
frontmask=np.stack([gaussian_filter(a,.55) for a in frontmask]);sidemask=np.stack([gaussian_filter(a,.55) for a in sidemask]);
fd=[];sd=[]
for ss in [-1,1]:
 d,_=depthview(original_parts,ss);fd.append(d);d,_=depthview(original_parts,ss,True);sd.append(d)
fd=np.stack(fd);sd=np.stack(sd)
@njit
def uv_bake(v,f,uv,no,local,texsize,fd,sd,fm,sm):
 H,W=texsize;coverage=np.zeros((H,W),np.uint8);nonlocal_mask=np.zeros((H,W),np.uint8);alpha=np.zeros((H,W));
 for ti in range(len(f)):
  inds=f[ti];a,b,c=uv[inds]*np.array([W,H]);det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
  if abs(det)<1e-10:continue
  for y in range(max(0,int(np.floor(min(a[1],b[1],c[1])))),min(H-1,int(np.ceil(max(a[1],b[1],c[1]))))+1):
   for x in range(max(0,int(np.floor(min(a[0],b[0],c[0])))),min(W-1,int(np.ceil(max(a[0],b[0],c[0]))))+1):
    u=((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/det;w=((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/det;t=1-u-w
    if min(u,w,t)<-1e-7:continue
    if not local[ti]:nonlocal_mask[y,x]=1;continue
    p=u*v[inds[0]]+w*v[inds[1]]+t*v[inds[2]];normal=u*no[inds[0]]+w*no[inds[1]]+t*no[inds[2]];j=1 if p[1]>=0 else 0;sign=1 if j else -1
    px=(abs(p[1])*6000/scale+760)*k;py=((.425-p[2])*6000+480-ty)/scale*k;pz=(p[0]*6000+480-tx)/scale*k
    if not (1270<=px<1400 and 400<=py<470):continue
    coverage[y,x]=1;ix=int(px)-1270;iy=int(py)-400;iz=int(pz)-1348;fw=0.;sw=0.;fval=0.;sval=0.
    if pz>=fd[j,iy,ix]-1.2:fw=max(0.,normal[0])**2;fval=fm[j,iy,ix]
    if 0<=iz<sm.shape[2] and px>=sd[j,iy,iz]-1.2:sw=max(0.,normal[1]*sign)**2;sval=sm[j,iy,iz]
    if fw+sw>1e-8:alpha[y,x]=max(alpha[y,x],(fw*fval+sw*sval)/(fw+sw))
 return coverage,nonlocal_mask,alpha
pigment_stats=[]
for v,f,m,uv,no in original_parts[:3]:
 coords=rawcoords(v);coords[:,0]=(np.abs(v[:,1])*6000/scale+760)*k;z=coords[f];local=(z[:,:,0].max(1)>=1270)&(z[:,:,0].min(1)<=1400)&(z[:,:,1].max(1)>=400)&(z[:,:,1].min(1)<=470)
 tex=old_textures[m];cov,other,alpha=uv_bake(v,f,uv,no,local,tex.shape[:2],fd,sd,frontmask,sidemask);allowed=(cov>0)&(other==0)
 r,gg,b=tex.transpose(2,0,1).astype(float);dark=((r<145)&(gg<85)&(b<85)&(r>b*1.18));clear=(cv2.dilate((dark&allowed).astype(np.uint8),np.ones((3,3),np.uint8))>0)&allowed
 clean=cv2.inpaint(tex,clear.astype(np.uint8),5,cv2.INPAINT_TELEA);paint=clean.copy();al=(alpha*allowed)[:,:,None];paint=np.uint8(np.round(paint*(1-al)+np.array([44,14,12])[None,None,:]*al));paint[~allowed]=tex[~allowed];textures[m]=paint
 pigment_stats.append(dict(material=m,allowed_texels=int(allowed.sum()),uv_conflict_texels=int(((cov>0)&(other>0)).sum()),old_dark_cleaned=int(clear.sum()),changed_texels=int(np.any(paint!=tex,axis=2).sum()),nonlocal_changes=int(np.any(paint[~allowed]!=tex[~allowed],axis=1).sum())))
print('PIGMENT',pigment_stats,flush=True)
M_LASH=len(g['materials']);M_ACC=M_LASH+1
for m,ds in [(M_LASH,True),(M_ACC,False)]:
 g['materials'].append(dict(name='Independent cel-look lash' if ds else 'Independent side accent',doubleSided=ds,pbrMetallicRoughness=dict(baseColorFactor=[44/255,14/255,12/255,1],metallicFactor=0.,roughnessFactor=.85)));textures[m]=np.array([[[44,14,12]]],np.uint8)
newparts=list(original_parts);lashstats=[];rejected=[]
for sign in [-1,1]:
 for kind,side,relief,tr in traces[:2]:
  try:v,f,uv,no,Q,stats=strip(np.array(tr),sign,side,relief)
  except AssertionError as exc:rejected.append(dict(kind=kind,side=sign,reason=str(exc)));print("INFEASIBLE",rejected[-1],flush=True);continue
  m=M_ACC if side else M_LASH;newparts.append((v,f,m,uv,no));stats.update(kind=kind,side=sign,trace=tr,quad_indices=Q.tolist());lashstats.append(stats);print('STRIP',sign,kind,stats['max_clearance_px'],flush=True)
s=lash_src[lash_src.index('h={a:copy.deepcopy(old_g[a])'):lash_src.index('assert all(np.array_equal(candidate')]
s=s.replace('matmap[M_LASH]=len(h[\'materials\']);mat=copy.deepcopy(g[\'materials\'][M_LASH]);mat[\'pbrMetallicRoughness\'][\'baseColorFactor\']=[44/255,14/255,12/255,1];h[\'materials\'].append(mat)',"for m in [M_LASH,M_ACC]:\n matmap[m]=len(h['materials']);h['materials'].append(copy.deepcopy(g['materials'][m]))")
s=s.replace("h['meshes'].append(dict(primitives=[pr]));h['nodes'].append(dict(mesh=i));", "name='baseline_'+str(i) if i<7 else str(lashstats[i-7]['side'])+'_'+lashstats[i-7]['kind'];me=dict(primitives=[pr],name=name);\n if i>=7:me['extras']={'quad_indices':lashstats[i-7]['quad_indices'],'intentional_sheet':True}\n h['meshes'].append(me);h['nodes'].append(dict(mesh=i,name=name));")
s=s.replace("for m in [31,32]:\n stream=", "for m in [20,31,32]:\n stream=")
s=s.replace("fp=Path(td)/'lash_diagnostic.glb';", "fp=out/'diagnostic.glb';")
exec(s)
assert all(all(np.array_equal(candidate[i][j],original_parts[i][j]) for j in [0,1,3,4]) for i in range(7));print('PRESERVED',sha(glb2),flush=True)
validation=Path(__file__).with_name('curvature_stage01.py').read_text();exec(validation[validation.index('from shapely.strtree import STRtree\n@njit'):validation.index('static=[]\nfor lid,sc,ir')]);static=[]
for i,(v,f,m,uv,no) in enumerate(candidate[7:],7):
 A=v[f];lo=A.min((0,1));hi=A.max((0,1));D=np.concatenate([b[bf] for b,bf,*_ in candidate[:7]]);D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];e=edges(f);res=dict(index=i,base=audit(A,D),self=audit(A,A,True),degenerate=int((np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)<1e-12).sum()),nonmanifold=sum(len(x)>2 for x in e.values()),open_edges=sum(len(x)==1 for x in e.values()));static.append(res);print('STATIC',res,flush=True)
mutual=[]
for i in range(7,len(candidate)):
 for j in range(i+1,len(candidate)):
  a,af,*_=candidate[i];b,bf,*_=candidate[j];A=a[af];B=b[bf]
  if np.any(A.max((0,1))<B.min((0,1))) or np.any(B.max((0,1))<A.min((0,1))):continue
  mutual.append(dict(i=i,j=j,**audit(A,B)))
print('MUTUAL',mutual,flush=True)
fitrows=[]
for sign,fmask,smask in [(1,fm,slm),(-1,flm,sm)]:
 for side,mask in [(False,fmask),(True,smask)]:
  box=side_box if side else front_box;z=np.full(mask.shape,-np.inf);ids=np.full(z.shape,-1,np.int16)
  for v,f,m,uv,no in candidate:
   q=rawcoords(v,sign);q=q[:,[2,1,0]] if side else q
   if m==M_ACC:
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);f=f[n[:,1]*sign>0] if side else f[n[:,0]>0]
   depth_raster(q,f,box,z,ids,m)
  pred=np.isin(ids,[M_LASH,M_ACC]);fitrows.append(dict(sign=sign,view='side' if side else 'front',target=int(mask.sum()),pred=int(pred.sum()),intersection=int((pred&mask).sum()),iou=float((pred&mask).sum()/max(1,(pred|mask).sum()))))
print('FIT',fitrows,flush=True)
colorfit=[]
for sign,fmask,smask in [(1,frontmask[1]>.5,sidemask[1]>.5),(-1,frontmask[0]>.5,sidemask[0]>.5)]:
 for side,mask in [(False,fmask),(True,smask)]:
  box=side_box if side else front_box
  for label,ps,texs in [('before',original_parts,old_textures),('after',candidate,textures)]:
   z=np.full(mask.shape,-1e9);ids=np.full(mask.shape,-1,np.int16);rgb=np.full((*mask.shape,3),245,np.uint8)
   for v,f,m,uv,no in ps:
    q=rawcoords(v,sign);q=q[:,[2,1,0]] if side else q;q[:,:2]-=box[:2];raster(q,f,uv,no,texs[m],True,z,rgb,ids,m,False,np.array([1.,0,0]))
   r,gg,b=rgb.transpose(2,0,1).astype(float);pred=(r<135)&(gg<70)&(b<70)&(r>b*1.18);colorfit.append(dict(sign=sign,view='side' if side else 'front',mesh=label,target=int(mask.sum()),pred=int(pred.sum()),iou=float((pred&mask).sum()/max(1,(pred|mask).sum()))))
print('COLORFIT',colorfit,flush=True)
s=lash_src[lash_src.index('from scipy.ndimage import binary_fill_holes'):lash_src.index('report=dict(status=')];s=s.replace('out0=render(ps,ang,size,True)','out0=render(ps,ang,size,flat)').replace('(b==M_LASH).sum()','np.isin(b,[M_LASH,M_ACC]).sum()').replace('STAGE 01 | Measured root band and tapered lash geometry','STAGE 01 | Independent lash and surface liner').replace('Original image / previous pigment-only / explicit 3D geometry / solid geometry. Diagnostic only.','Unchanged skin and eyes. Independent upper lash / nasal taper; local projected liner pigment.').replace("'New | texture'","'Independent | base color'").replace("'Previous | texture'","'Previous | base color'")
exec(s)
report=dict(status='unapproved independent cel-look diagnostic',source_sha256=sha(raw),baseline_sha256=sha(glb),diagnostic_sha256=sha(glb2),baseline_all_seven_parts_exact=True,original_buffer_prefix_exact=True,topology=lashstats,pigment=pigment_stats,rejected_strips=rejected,static_contact=static,mutual_contact=mutual,mask_fit=fitrows,color_fit=colorfit,render_metrics=metrics,derived_texture_hashes=cleaned,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Static diagnostic, no rig or UE5; all baseline geometry unchanged.','Intentional open ribbon boundaries and root clearance are design assumptions; no dynamic attachment.','Native masks include liner; derived local surface pigment uses approximate multi-view registration and is not final texture.','CPU base-color preview, not actual toon shader.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['diagnostic_sha256'],flush=True)
