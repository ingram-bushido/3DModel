# Piecewise-linear thin-plate reconstruction with fixed aperture/seam and shared eye partition.
from pathlib import Path
import sys,json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.optimize import lsq_linear
source=Path(__file__).with_name('texture_stage01.py').read_text()
if '# Existing atlas transfer:' not in source: raise RuntimeError('texture baseline missing')
exec(source.split('# Existing atlas transfer:')[0])
oldparts=[(v.copy(),f.copy(),m) for v,f,m in parts];oldV=V.copy();nv=len(V);protected=np.array([80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 186, 187, 188, 189, 190, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 249, 250, 251, 252, 253, 254, 255, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 285, 288, 289, 290, 291, 292, 306, 307, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 355, 356, 365, 366, 370, 371, 372, 373, 435, 436, 450, 451, 515, 516],dtype=int) if "--protect-envelope" in sys.argv else np.array([],dtype=int);free=np.setdiff1d(np.arange(N,nv),protected);nf=len(free);idx={int(v):i for i,v in enumerate(free)}
# A triangle's projected affine gradient is linear in its depth. Penalize gradient jumps
# over each actual triangle edge, plus mismatch to the neighboring face tangent.
# Fixed rim and fixed face boundaries are exact Dirichlet constraints.
rows=[];cols=[];vals=[];rhs=[]
def equation(terms,target,weight):
 row=len(rhs);b=target
 for ids,coeff in terms:
  for k,c in zip(ids,coeff):
   if k in idx:rows.append(row);cols.append(idx[k]);vals.append(c*weight)
   else:b-=c*v[k,0]*1000
 rhs.append(b*weight)
def grad_coeff(v,f):
 yz=v[f][:,:,1:]*1000
 a=np.stack([yz[:,1]-yz[:,0],yz[:,2]-yz[:,0]],axis=1)
 inv=np.linalg.inv(a);return np.concatenate([-inv.sum(axis=2)[:,:,None],inv],axis=2)
def angles(v,f,j):
 n=norm(v,f);ps=np.array([a for a in edges(f).values() if len(a)==2]);seam=info[j][-2];bt=info[j][-1];a=np.degrees(np.arccos(np.clip(np.sum(n[ps[:,0]]*n[ps[:,1]],axis=1),-1,1)));b=np.degrees(np.arccos(np.clip(np.sum(n[seam]*bn[bt],axis=1),-1,1)));return dict(max=float(a.max()),p95=float(np.percentile(a,95)),over30=int((a>30).sum()),seam_max=float(b.max()),seam_p95=float(np.percentile(b,95)))
for j,(v,f,m) in enumerate(new):
 C=grad_coeff(v,f);ed=edges(f)
 for (u,w),ks in ed.items():
  if len(ks)!=2:continue
  a,b=ks;length=np.linalg.norm((v[u]-v[w])*1000);weight=np.sqrt(max(length,.05))
  # Scale gradient jumps by local surface slope so nearly vertical skin is not over-penalized.
  for d in range(2):equation([(f[a],C[a,d]),(f[b],-C[b,d])],0,weight)
 for a,b in zip(info[j][-2],info[j][-1]):
  if bn[b,0]<=.15:continue
  target=-bn[b,1:]/bn[b,0]
  for d in range(2):equation([(f[a],C[a,d])],target[d],1.8)
# Anchor near the retained curve, but allow the previously frozen lip rings to move.
for k in free:
 row=len(rhs);rows.append(row);cols.append(idx[k]);vals.append(.18);rhs.append(.18*V[k,0]*1000)
A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),nf)).tocsr();b=np.array(rhs);x0=V[free,0]*1000
fit2=lsq_linear(A,b,bounds=(x0-1.2,x0+1.2),tol=1e-9,lsmr_tol=1e-10,max_iter=150)
delta=np.zeros(nv);delta[free]=fit2.x/1000-V[free,0]
print('fit',fit2.success,fit2.cost,'displacement',abs(delta).max(),flush=True)
V[:,0]+=delta;W[len(P):,0]+=delta[N:]
for j,(t,w) in enumerate(iris_sources):IR[j,0]=w@W[t,0]+.000025
curv=[]
for j,(v,f,m) in enumerate(new):
 q=v.copy();q[:nv,0]=V[:,0];curv.append(dict(before=angles(v,f,j),after=angles(q,f,j)));new[j]=(q,f,m)
print('ANGLES',curv,flush=True)
parts=[(body,bf,20)]+new
for sign in [-1,1]:
 w=W.copy();i=IR.copy();f=WF.copy();q=IRF.copy()
 if sign<0:w[:,1]*=-1;i[:,1]*=-1;f=f[:,[0,2,1]];q=q[:,[0,2,1]]
 parts.extend([(w,f,26 if sign<0 else 28),(i,q,30 if sign<0 else 33)])
# Reuse UV and GLB serialization of the tested diagnostic; compare both with identical shading.
rest=source[source.index('# Existing atlas transfer:'):source.index('# Same-scale views:')]
exec(rest)
# Baseline uses identical UV coordinates, positions and recomputed normals, so only shape differs.
prior=[]
for j,(v,f,m) in enumerate(oldparts):
 _,_,mat,uv,no=textured[j];no=vertex_normals(v,f) if j else no
 if j in [1,2]:no[-len(seams[j-1]):]=base[0][4][metas[j-1]['face_boundary_vertex_indices']]
 prior.append((v,f,mat,uv,no))
from scipy.ndimage import binary_fill_holes
# material-ID render and flat-shading diagnostic with constant texels.
texorig=textures.copy()
def solid(parts,angle,size=960):
 global textures
 textures={m:np.array([[[224,174,155] if m in [20,31,32] else [246,246,245] if m in [26,28] else [69,142,189]]],np.uint8) for m in textures}
 # per-face normals, distinct vertices for each triangle
 flat=[]
 for v,f,m,uv,no in parts:
  flat.append((v[f].reshape(-1,3),np.arange(f.size).reshape(-1,3),m,uv[f].reshape(-1,2),np.repeat(norm(v,f),3,axis=0)))
 r=render(flat,angle,size);textures=texorig.copy();return r
metrics=[]
for size,angleset in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for angle in angleset:
  _,a=render(prior,angle,size,False);_,b=render(reloaded,angle,size,False)
  def m(x):return [int(np.isin(x,[26,28]).sum()),int((x==30).sum()),int((binary_fill_holes(x>=0,structure=np.ones((3,3)))&(x<0)).sum())]
  metrics.append(dict(size=size,angle=angle,before=m(a),after=m(b),id_difference=int((a!=b).sum()),far_eye_white=int((b==(28 if angle==-90 else 26)).sum()) if abs(angle)==90 else None))
print('METRICS',[(m['angle'],m['before'],m['after']) for m in metrics if m['size']==960 and m['angle'] in [0,-90,90]],flush=True)
# Compare flat and textured at the same crop and scale.
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';canvas=Image.new('RGB',(1560,1420),(241,244,246));draw=ImageDraw.Draw(canvas);title=ImageFont.truetype(bold,30);head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,17)
draw.text((24,18),'STAGE 01 | Shared eyelid curvature reconstruction',font=title,fill='#14283b');draw.text((24,57),'Fixed aperture and face seam; actual geometry, identical UVs. Static diagnostic only.',font=small,fill='#34485a')
for j,t in enumerate(['Before | textured','After | textured','Before | flat normals','After | flat normals']):draw.text((24+j*385,100),t,font=head,fill='#14283b')
for k,(ang,crop) in enumerate([(0,(185,495,775,675)),(-90,(500,490,710,675)),(90,(250,490,460,675)),(-45,(190,495,790,675)),(45,(170,495,770,675))]):
 y=135+k*245;draw.text((24,y),f'VIEW {ang:+d} degrees',font=head,fill='#34485a')
 for j,(ps,flat) in enumerate([(prior,False),(reloaded,False),(prior,True),(reloaded,True)]):
  im=Image.fromarray((solid(ps,ang,1600) if flat else render(ps,ang,1600))[0]);q=im.crop(tuple(int(round(x*1600/960)) for x in crop));factor=min(365/q.width,210/q.height);q=q.resize((round(q.width*factor),round(q.height*factor)),Image.Resampling.LANCZOS);canvas.paste(q,(24+j*385+(365-q.width)//2,y+28))
draw.text((24,1380),'NOT APPROVED: geometry candidate, no rig/morph integration or final lash/texture design.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='unapproved curvature trial',source_sha256=sha(raw),baseline_sha256=sha(proto),diagnostic_sha256=sha(glb),curvature=curv,max_displacement=float(abs(delta).max()),fit_success=bool(fit2.success),fit_cost=float(fit2.cost),uv=uvstats,metrics=metrics,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['static diagnostic, no engine test or rig integration','same projected partition and fixed rim/seam; no full intersection audit yet'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('REPORT',report['diagnostic_sha256'],flush=True)
# Contact audit on serialized mesh, not on analytic surfaces.
from shapely.strtree import STRtree
@njit
def seg_hit(p,q,a,b,c):
 d=q-p;e=b-a;f=c-a;h=np.cross(d,f);det=np.dot(e,h)
 if abs(det)<1e-15:return 0
 s=p-a;u=np.dot(s,h)/det
 if u< -1e-7 or u>1+1e-7:return 0
 j=np.cross(s,e);v=np.dot(d,j)/det;t=np.dot(f,j)/det
 if v< -1e-7 or u+v>1+1e-7 or t< -1e-7 or t>1+1e-7:return 0
 return 2 if u>1e-7 and v>1e-7 and u+v<1-1e-7 and t>1e-7 and t<1-1e-7 else 1
@njit
def hits(A,B,amin,amax,bmin,bmax,selftest):
 out=[];tol=1e-8
 for i in range(len(A)):
  for j in range(i+1 if selftest else 0,len(B)):
   if amax[i,0]+tol<bmin[j,0] or amin[i,0]-tol>bmax[j,0] or amax[i,1]+tol<bmin[j,1] or amin[i,1]-tol>bmax[j,1] or amax[i,2]+tol<bmin[j,2] or amin[i,2]-tol>bmax[j,2]:continue
   t=A[i];q=B[j];knd=0;sh=False
   for k in range(3):
    for l in range(3):
     if np.max(np.abs(t[k]-q[l]))<tol:sh=True
   for k in range(3):knd=max(knd,seg_hit(t[k],t[(k+1)%3],q[0],q[1],q[2]),seg_hit(q[k],q[(k+1)%3],t[0],t[1],t[2]))
   if knd==2:out.append((i,j,2,sh));continue
   n=np.cross(t[1]-t[0],t[2]-t[0]);n=n/max(np.sqrt(np.dot(n,n)),1e-30);m=np.cross(q[1]-q[0],q[2]-q[0]);m=m/max(np.sqrt(np.dot(m,m)),1e-30)
   if abs(np.dot(n,m))>1-1e-8 and max(abs(np.dot(q[0]-t[0],n)),abs(np.dot(q[1]-t[0],n)),abs(np.dot(q[2]-t[0],n)))<tol:out.append((i,j,3,sh))
   elif knd==1 and not sh:out.append((i,j,1,sh))
 return out
def audit(A,B,selftest=False):
 result=hits(A,B,A.min(1),A.max(1),B.min(1),B.max(1),selftest);d=dict(strict=0,nonshared_boundary=0,near_coplanar_overlap=0,near_coplanar_nonshared=0)
 for i,j,k,sh in result:
  if k==2:d['strict']+=1
  elif k==1:d['nonshared_boundary']+=1
  else:
   n=np.cross(A[i,1]-A[i,0],A[i,2]-A[i,0]);ix=np.delete(np.arange(3),np.argmax(abs(n)));p=Polygon(A[i][:,ix]);q=Polygon(B[j][:,ix]);inter=p.intersection(q)
   if inter.area>1e-14:d['near_coplanar_overlap']+=1
   elif not sh and not inter.is_empty:d['near_coplanar_nonshared']+=1
 return d
static=[]
for lid,sc,ir in [(1,3,4),(2,5,6)]:
 A,B,C=[reloaded[i][0][reloaded[i][1]].astype(float) for i in [lid,sc,ir]];D=reloaded[0][0][reloaded[0][1]].astype(float);lo=np.min([A.min((0,1)),B.min((0,1)),C.min((0,1))],axis=0);hi=np.max([A.max((0,1)),B.max((0,1)),C.max((0,1))],axis=0);D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];d={}
 for name,x,y,st in [('face_lid',D,A,False),('lid_self',A,A,True),('lid_white',A,B,False),('lid_iris',A,C,False),('white_iris',B,C,False),('face_white',D,B,False),('face_iris',D,C,False),('white_self',B,B,True),('iris_self',C,C,True)]:d[name]=audit(x,y,st)
 static.append(d);print('STATIC',lid,d,flush=True)
uv_overlap=[]
for v,f,m,uv,no in reloaded[1:3]:
 pp=[Polygon(x) for x in uv[f]];tree=STRtree(pp);ct=0;maxa=0.;total=0.
 for i,j in tree.query(pp).T:
  if i>=j:continue
  ar=pp[i].intersection(pp[j]).area
  if ar>1e-12:ct+=1;maxa=max(maxa,ar);total+=ar
 uv_overlap.append(dict(material=m,pairs=ct,max_area=maxa,total_area=total,threshold=1e-12))
print('UV_OVERLAP',uv_overlap,flush=True)
# Geometry actual positive area and connectivity, shared seam unchanged.
shape=[]
for j,(v,f,m,uv,no) in enumerate(reloaded[1:3]):
 cr=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);area=np.linalg.norm(cr,axis=1);count=np.array([len(a) for a in edges(f).values()]);shape.append(dict(material=m,quads=len(quads[j]),degenerate=int((area<1e-12).sum()),negative_front=int((cr[:,0]<=0).sum()),nonmanifold=int((count>2).sum()),boundary_edges=int((count==1).sum()),seam_position_error=float(abs(v[-len(seams[j]):]-np.asarray(seams[j],np.float32)).max())))
# Distinguish iris sides without changing any texture.
def separate(parts):
 q=list(parts);v,f,m,uv,no=q[6];q[6]=(v,f,33,uv,no);return q
textures[33]=textures[30];g['materials'].append(dict(g['materials'][30]))
visibility=[]
for label,ps in [('before',prior),('after',reloaded)]:
 _,ids=render(separate(ps),0,960,False);nasal=[]
 for sign,white,blue in [(-1,26,30),(1,28,33)]:
  n=o=0
  for row in ids:
   ir=np.where(row==blue)[0];wh=np.where(row==white)[0]
   if len(ir):n+=int((wh>ir.max()).sum() if sign<0 else (wh<ir.min()).sum());o+=int((wh<ir.min()).sum() if sign<0 else (wh>ir.max()).sum())
  nasal.append([n,o])
 far=[]
 for size in [960,1600]:
  for angle in [-90,90]:
   _,ids=render(separate(ps),angle,size,False);far.append(dict(size=size,angle=angle,pixels=int(np.isin(ids,[28,33] if angle==-90 else [26,30]).sum())))
 visibility.append(dict(label=label,nasal_temporal=nasal,far=far))
g['materials'].pop();textures.pop(33)
print('VISIBILITY',visibility,flush=True)
report.update(static_contact=static,uv_overlap=uv_overlap,shape=shape,visibility=visibility,limitations=['No production skin, weights or morph integration, UE5 or final lash design.','Contact test uses limited 18 pairs, 1e-8 tolerance, near-coplanar area threshold 1e-14; intended shared vertex contacts excluded.','Curvature improves but side white decreases; candidate unapproved.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')

# Locate raster gaps and verify backface-culling cause without altering material settings permanently.
gaps=[]
for angle in [-45,45]:
 _,b=render(reloaded,angle,1600,False);_,a=render(prior,angle,1600,False);mask=binary_fill_holes(b>=0,structure=np.ones((3,3)))&(b<0)
 orig=[m.get('doubleSided',False) for m in g['materials']]
 for m in g['materials']:m['doubleSided']=True
 _,c=render(reloaded,angle,1600,False)
 for m,vv in zip(g['materials'],orig):m['doubleSided']=vv
 for y,x in zip(*np.where(mask)):
  rec=dict(angle=angle,y=int(y),x=int(x),before_material=int(a[y,x]),two_sided_material=int(c[y,x]),covering=[])
  theta=np.deg2rad(angle);co,si=np.cos(theta),np.sin(theta);sc=6000*1600/960
  for j,(v,f,m,uv,no) in enumerate(reloaded):
   q=np.c_[(v[:,1]*co-v[:,0]*si)*sc+800,(.425-v[:,2])*sc+800,v[:,0]*co+v[:,1]*si];t=q[f];a0,b0,c0=t[:,0],t[:,1],t[:,2];d=(b0[:,1]-c0[:,1])*(a0[:,0]-c0[:,0])+(c0[:,0]-b0[:,0])*(a0[:,1]-c0[:,1]);ok=abs(d)>1e-10;u=np.divide((b0[:,1]-c0[:,1])*(x+.5-c0[:,0])+(c0[:,0]-b0[:,0])*(y+.5-c0[:,1]),d,out=np.zeros_like(d),where=ok);w=np.divide((c0[:,1]-a0[:,1])*(x+.5-c0[:,0])+(a0[:,0]-c0[:,0])*(y+.5-c0[:,1]),d,out=np.zeros_like(d),where=ok);ix=np.where(ok&(u>=-1e-7)&(w>=-1e-7)&(1-u-w>=-1e-7))[0]
   for i in ix:rec['covering'].append(dict(part=j,material=m,triangle=int(i),vertices=f[i].tolist(),projected_determinant=float(d[i])))
  gaps.append(rec)
report.update(status='rejected curvature trial; prior retained core and production unchanged',gap_root_cause=gaps,reference_hashes=dict(zip([p.name for p in refs],refhash)),baseline_script_sha256=sha(Path(__file__).with_name('texture_stage01.py').read_bytes()),protected_vertices=protected.tolist())
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
