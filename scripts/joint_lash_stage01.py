'''Joint front/profile lash-envelope fit. Static, independent parts, no production replacement.
Run: OPENBLAS_NUM_THREADS=1 python joint_lash_stage01.py INPUT_ROOT BASELINE_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys
p=Path(__file__).with_name('refine_lash_stage01.py');src=p.read_text();exec(compile(src[:src.index('# use exact existing')],str(p),'exec'))
from scipy.optimize import minimize, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
from scipy.ndimage import map_coordinates
# Work in native image pixels: lateral, height (down), depth. Preserve lateral
# sampling, allow height AND depth, and constrain the two views simultaneously.
# Fit only the upper band; leave lower nasal accent untouched unless it is responsible.
exec(ts[ts.index('@njit\ndef raster('):ts.index('def render(parts,ang')]);
# IDs use mesh indices rather than shared material IDs.
def native(ps,tex,s,side,solid=False):
 box=side_box if side else front_box;shape=(box[3]-box[1],box[2]-box[0]);z=np.full(shape,-1e9);ids=np.full(shape,-1,np.int16);rgb=np.full((*shape,3),245,np.uint8)
 for i,(v,f,m,uv,no) in enumerate(ps):
  q=rawcoords(v,s);q=q[:,[2,1,0]] if side else q;q[:,:2]-=box[:2];a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<shape[1])&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<shape[0]);tt=tex[m] if not solid else np.array([[[224,174,155] if i<3 else [246,246,245] if i in [3,5] else [69,142,189] if i in [4,6] else [44,14,12]]],np.uint8);raster(q,f[keep],uv,no,tt,True,z,rgb,ids,i,False,np.array([1.,0,0]))
 return ids,rgb
# Instead of a one-view projected strip, derive a profile exclusion envelope
# from the measured visible-eye mask. Solve upper/lower endpoints jointly.
# At active projected side pixels, the upper edge of the eye is the nearest
# permissible boundary (or the outer end for the nasal accent).
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
def front_clearance(q,f,sign,target):
 # exact triangle-overlap constraints for x-depth as a function of front projection
 tt=[];pp=[]
 for v,bf,*_ in original_parts:
  a=rawcoords(v,sign)[bf];keep=(a[:,:,0].max(1)>=q[:,0].min())&(a[:,:,0].min(1)<=q[:,0].max())&(a[:,:,1].max(1)>=q[:,1].min())&(a[:,:,1].min(1)<=q[:,1].max())
  for t in a[keep]:
   poly=Polygon(t[:,:2]);
   if poly.area>1e-9:tt.append(t);pp.append(poly)
 tree=STRtree(pp);rows=[];rhs=[];n=len(q)
 for t in f:
  poly=Polygon(q[t,:2]);
  if poly.area<1e-9:raise ValueError('degenerate front projection')
  for j in tree.query(poly):
   c=poly.intersection(pp[j]);
   if c.geom_type!='Polygon' or c.area<1e-10:continue
   for pt in np.array(c.exterior.coords)[:-1]:
    a=bary(q[t],pt);b=bary(tt[j],pt)@tt[j][:,2];r=np.zeros(n);r[t]=-a;rows.append(r);rhs.append(-b-.065)
 # minimize change from joint profile fit, not maximize forward floating.
 A=np.asarray(rows);C=np.vstack([np.c_[A,np.zeros_like(A)],np.c_[np.eye(n),-np.eye(n)],np.c_[-np.eye(n),-np.eye(n)]]);b=np.r_[rhs,target,-target];fit=linprog(np.r_[np.zeros(n),np.ones(n)],A_ub=C,b_ub=b,bounds=[(float(t-2.5),float(t+2.5)) for t in target]+[(0,None)]*n,method='highs');return fit.x[:n] if fit.success else None,len(rows)
# Use the measured profile top envelope, with local slope (both height and depth
# can vary). Interpolate gaps in the high-confidence eye mask, not dark pigment.
results=[];candidate=list(prior);frozen=[a[0].copy() for a in prior[:7]]
for sign in [-1,1]:
 j=int(sign>0);eye=side_eye[j];top=np.full(eye.shape[1],np.nan)
 for x in range(eye.shape[1]):
  y=np.where(eye[:,x])[0];
  if len(y):top[x]=y.min()+400
 ok=np.where(np.isfinite(top))[0];top=np.interp(np.arange(len(top)),ok,top[ok]);top=gaussian_filter1d(top,.8);xp=np.arange(len(top))+1348+.5
 for part in [7+2*j,8+2*j]:
  v,f,m,uv,no=prior[part];q=rawcoords(v,sign);nc=len(q)//4;orig=q.copy();# use current visible pixels to choose triangles to constrain
  ids,_=native(candidate,prevtex,sign,True);ys,xs=np.where(eye&(ids==part));records=[]
  for y,x in zip(ys,xs):
   pt=np.array([x+1348+.5,y+400+.5]);hits=[]
   for t in f:
    a=q[t][:,[2,1,0]];poly=Polygon(a[:,:2]);
    if poly.area>1e-8 and poly.buffer(1e-7).covers(Point(pt)):
     w=bary(a,pt);hits.append((float(w@a[:,2]),t,w))
   if hits:
    _,t,w=max(hits,key=lambda r:r[0]);records.append((pt,t,w))
  if not records:results.append(dict(part=part,active_pixels=0,changed=False));continue
  # Parameterize each column by top/bottom endpoint displacements, with linear
  # interpolation through its four rows. This retains quad topology.
  n=2*nc;M=np.zeros((len(q),n));
  for i in range(nc):
   for k0 in range(4):M[4*i+k0,2*i:2*i+2]=[1-k0/3,k0/3]
  rows=[];ub=[]
  for pt,t,w in records:
   a=w@M[t];d,y=pt
   # side nasal extremity: allow depth to move out of the measured aperture.
   if part%2==0 or d>=1400.5:
    edge=1402.0;rows.append(np.r_[np.zeros(n),-a]);ub.append(d-edge)
   else:
    slope=float(np.interp(d,xp,np.gradient(top)));limit=float(np.interp(d,xp,top))-.50
    rows.append(np.r_[a,-slope*a]);ub.append(limit-y)
  # prevent vertical reversal in each cross section; keep at least 35% width.
  for i in range(nc):
   a=np.zeros(2*n);a[2*i]=1;a[2*i+1]=-1;rows.append(a);ub.append(.65*(q[4*i+3,1]-q[4*i,1]))
  # Smooth change between columns, regularize vertical movement more than depth.
  B=np.zeros((2*max(nc-2,0),n));
  for i in range(nc-2):
   for k0 in range(2):B[2*i+k0,2*i+k0:2*i+k0+5:2]=[1,-2,1]
  H=np.eye(2*n);H[:n,:n]*=2.;H[:n,:n]+=3*B.T@B;H[n:,n:]+=3*B.T@B
  fit=minimize(lambda x:.5*x@H@x,np.zeros(2*n),jac=lambda x:H@x,method='SLSQP',bounds=Bounds(np.r_[np.full(n,-4.),np.full(n,-3.)],np.r_[np.full(n,1.),np.full(n,3.)]),constraints=[LinearConstraint(np.array(rows),-np.inf,np.array(ub))],options={'maxiter':150,'ftol':1e-9})
  if not fit.success:
   if sign>0 and part==9 and results[0].get('changed'):
    q=rawcoords(candidate[7][0],-1).copy();method='mirrored common upper band after independent solver failed'
   else:results.append(dict(part=part,active_pixels=len(records),changed=False,reason=fit.message));continue
  else:
   q[:,1]+=M@fit.x[:n];q[:,2]+=M@fit.x[n:];method='joint local linear constraints'
  d,ct=front_clearance(q,f,sign,q[:,2]);
  if d is None:results.append(dict(part=part,active_pixels=len(records),changed=False,reason='exact front clearance infeasible'));continue
  q[:,2]=d;nv=fromraw(q);nv[:,1]*=sign;nn=vertex_normals(nv,f);candidate[part]=(nv,f,m,uv,nn);results.append(dict(part=part,active_pixels=len(records),changed=True,method=method,max_vertical_px=float(abs(q[:,1]-orig[:,1]).max()),max_depth_px=float(abs(q[:,2]-orig[:,2]).max()),exact_constraints=ct))
print('FIT',results,flush=True)
# save by appending modified accessors; preserve all original bytes and all textures.
h=copy.deepcopy(g)
exec(src[src.index('def add(a,typ,target):'):src.index('for i in range(7,11):')]);
for i in range(7,11):
 v,f,m,uv,no=candidate[i];a=h['meshes'][i]['primitives'][0]['attributes'];a['POSITION']=add(v,'VEC3',34962);a['NORMAL']=add(no,'VEC3',34962)
# unlit for preview, no texture changes
for m in set(p[2] for p in prior):h['materials'][m].setdefault('extensions',{})['KHR_materials_unlit']={}
h['extensionsUsed']=sorted(set(h.get('extensionsUsed',[])+['KHR_materials_unlit']));bb.extend(b'\0'*((-len(bb))%4));h['buffers'][0]['byteLength']=len(bb);jj=json.dumps(h,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);rr=struct.pack('<4sII I4s',b'glTF',2,12+8+len(jj)+8+len(bb),len(jj),b'JSON')+jj+struct.pack('<I4s',len(bb),b'BIN\0')+bb
(out/'diagnostic.glb').write_bytes(rr);rr=(out/'diagnostic.glb').read_bytes();nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);oldbin=binbuf;binbuf=rr[28+nn:];assert binbuf[:len(oldbin)]==oldbin;candidate=loadparts();assert all(all(np.array_equal(x[i],y[i]) for i in [0,1,3,4]) for x,y in zip(prior[:7],candidate[:7]));newtex=prevtex
# metrics at the same native reference coordinates
metrics=[]
for s in [-1,1]:
 for side in [False,True]:
  mask=([sm,slm] if side else [flm,fm])[int(s>0)];eye=(side_eye if side else front_eye)[int(s>0)]
  for label,ps in [('previous',prior),('new',candidate)]:
   ids,rgb=native(ps,prevtex,s,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);metrics.append(dict(sign=s,side=side,mesh=label,eye_pixels=int(eye.sum()),eye_overlap=int((eye&np.isin(ids,[3,4,5,6])).sum()),lash_over_eye=int((eye&(ids>=7)).sum()),white=int(np.isin(ids,[3,5]).sum()),iris=int(np.isin(ids,[4,6]).sum()),dark_iou=float((dark&mask).sum()/max(1,(dark|mask).sum()))))
print('METRICS',metrics,flush=True)
# actual triangle intersections after reloading
validation=(scripts/'curvature_stage01.py').read_text();exec(validation[validation.index('from shapely.strtree import STRtree\n@njit'):validation.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in range(7,11):
 A=candidate[i][0][candidate[i][1]];lo=A.min((0,1));hi=A.max((0,1));D=np.concatenate([v[f] for v,f,*_ in candidate[:7]]);D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];contacts.append(dict(i=i,base=audit(A,D),self=audit(A,A,True)))
 for k0 in range(7,i):contacts.append(dict(i=i,j=k0,mutual=audit(A,candidate[k0][0][candidate[k0][1]])))
print('CONTACT',contacts,flush=True)
# Crop rendering from previous verified utility, no external paths in execution.
rendersrc=(scripts/'refine_lash_render.py').read_text();exec(rendersrc[rendersrc.index('def cropview'):rendersrc.index("font='/usr/share/fonts")]);
vis=[]
for size,angles in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for ang in angles:
  # Full eye region; no claim about holes beyond crop.
  _,a=cropview(prior,prevtex,ang,(120,450,840,720),size);_,b=cropview(candidate,newtex,ang,(120,450,840,720),size);vis.append(dict(size=size,angle=ang,white_before=int(np.isin(a,[3,5]).sum()),white_after=int(np.isin(b,[3,5]).sum()),iris_before=int(np.isin(a,[4,6]).sum()),iris_after=int(np.isin(b,[4,6]).sum()),closed_background=int((binary_fill_holes(b>=0,structure=np.ones((3,3)))&(b<0)).sum())))
print('VIS',len(vis),sum(x['closed_background'] for x in vis),flush=True)
rrs=rendersrc[rendersrc.index("font='/usr/share/fonts"):rendersrc.index("log=Path(")];rrs=rrs.replace('Independent lash / sharper liner diagnostic','Joint front / profile lash fit').replace('UNAPPROVED | Eye occlusion remains. No rig/morph or engine integration.','UNAPPROVED | Joint silhouette trial. No rig/morph or engine integration.');exec(rrs)
report=dict(status='unapproved joint front/profile diagnostic',input_sha256=sha(raw),production_sha256=sha(source),output_sha256=sha(rr),base_geometry_exact=True,input_buffer_prefix_exact=True,fit=results,native_metrics=metrics,contacts=contacts,render_metrics=vis,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Manual high-confidence eye mask and approximate registration, not complete segmentation.','Side top envelope local linearization and exact front clearance; not global optimum.','All 48 render tests cropped to eye region; no whole-frame guarantee.','No change to existing pigment. No skin/morph/UE5 integration.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['output_sha256'],flush=True)
