"""Reproduce both rejected stage-01 curvature trials on pinned textured baseline.
Usage: OPENBLAS_NUM_THREADS=1 python scripts/curvature_stage01.py INPUT_ROOT OUTPUT_DIR [--protect-envelope]
Remote composition of the locally executed standalone baseline; not yet independently executed.
"""
from pathlib import Path
import sys,json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.optimize import lsq_linear
texture_script=Path(__file__).with_name('texture_stage01.py').read_text()
marker='# Existing atlas transfer:'
exec(compile(texture_script.split(marker)[0],str(Path(__file__).with_name('texture_stage01.py')),'exec'))
norm=_norm;edges=_edges
oldparts=[(v.copy(),f.copy(),m) for v,f,m in parts]
oldV=V.copy();nv=len(V)
lock=[80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119,120,121,122,123,124,125,126,127,128,129,143,144,145,146,147,148,149,150,151,152,153,154,155,156,157,158,159,160,161,162,163,164,165,166,167,168,169,170,171,172,173,174,175,176,177,186,187,188,189,190,193,194,195,196,197,198,199,200,201,202,203,204,205,206,207,208,209,210,211,212,224,225,226,227,228,229,230,231,232,233,234,235,236,237,238,239,240,241,242,243,249,250,251,252,253,254,255,274,275,276,277,278,279,280,281,282,283,285,288,289,290,291,292,306,307,309,310,311,312,313,314,315,316,317,318,319,355,356,365,366,370,371,372,373,435,436,450,451,515,516]
protected=np.array(lock if '--protect-envelope' in sys.argv else [],int)
free=np.setdiff1d(np.arange(N,nv),protected);nf=len(free);idx={int(v):i for i,v in enumerate(free)}
# Affine per-triangle projected depth gradient; solve all shared depths together.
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
 n=norm(v,f);ps=np.array([a for a in edges(f).values() if len(a)==2]);seam=info[j][-2];bt=info[j][-1]
 a=np.degrees(np.arccos(np.clip(np.sum(n[ps[:,0]]*n[ps[:,1]],axis=1),-1,1)));b=np.degrees(np.arccos(np.clip(np.sum(n[seam]*bn[bt],axis=1),-1,1)))
 return dict(max=float(a.max()),p95=float(np.percentile(a,95)),over30=int((a>30).sum()),seam_max=float(b.max()),seam_p95=float(np.percentile(b,95)))
for j,(v,f,m) in enumerate(new):
 C=grad_coeff(v,f)
 for (u,w),ks in edges(f).items():
  if len(ks)!=2:continue
  a,b=ks;weight=np.sqrt(max(np.linalg.norm((v[u]-v[w])*1000),.05))
  for d in range(2):equation([(f[a],C[a,d]),(f[b],-C[b,d])],0,weight)
 for a,b in zip(info[j][-2],info[j][-1]):
  if bn[b,0]<=.15:continue
  target=-bn[b,1:]/bn[b,0]
  for d in range(2):equation([(f[a],C[a,d])],target[d],1.8)
for k in free:
 row=len(rhs);rows.append(row);cols.append(idx[k]);vals.append(.18);rhs.append(.18*V[k,0]*1000)
A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),nf)).tocsr();b=np.array(rhs);x0=V[free,0]*1000
fit2=lsq_linear(A,b,bounds=(x0-1.2,x0+1.2),tol=1e-9,lsmr_tol=1e-10,max_iter=150)
delta=np.zeros(nv);delta[free]=fit2.x/1000-V[free,0]
V[:,0]+=delta;W[len(P):,0]+=delta[N:]
for j,(t,w) in enumerate(iris_sources):IR[j,0]=w@W[t,0]+.000025
curv=[]
for j,(v,f,m) in enumerate(new):
 q=v.copy();q[:nv,0]=V[:,0];curv.append(dict(before=angles(v,f,j),after=angles(q,f,j)));new[j]=(q,f,m)
parts=[(body,bf,20)]+new
for sign in [-1,1]:
 w=W.copy();i=IR.copy();f=WF.copy();q=IRF.copy()
 if sign<0:w[:,1]*=-1;i[:,1]*=-1;f=f[:,[0,2,1]];q=q[:,[0,2,1]]
 parts.extend([(w,f,26 if sign<0 else 28),(i,q,30 if sign<0 else 33)])
exec(compile(texture_script[texture_script.index(marker):texture_script.index("font='/usr/share/fonts")],str(Path(__file__).with_name('texture_stage01.py')),'exec'))
prior=[]
for j,(v,f,m) in enumerate(oldparts):
 _,_,mat,uv,no=textured[j];no=vertex_normals(v,f) if j else no
 if j in [1,2]:no[-len(seams[j-1]):]=base[0][4][metas[j-1]['face_boundary_vertex_indices']]
 prior.append((v,f,mat,uv,no))
from scipy.ndimage import binary_fill_holes
metrics=[]
for size,angleset in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for angle in angleset:
  _,a=render(prior,angle,size,False);_,b=render(reloaded,angle,size,False)
  def counts(x):return [int(np.isin(x,[26,28]).sum()),int((x==30).sum()),int((binary_fill_holes(x>=0,structure=np.ones((3,3)))&(x<0)).sum())]
  metrics.append(dict(size=size,angle=angle,before=counts(a),after=counts(b),id_difference=int((a!=b).sum())))
# Use the existing static triangle-contact implementation on serialized geometry.
design_text=Path(__file__).with_name('design_stage01.py').read_text()
cand=[(v,f,m) for v,f,m,uv,no in reloaded]
exec(compile(design_text[design_text.index('# Extended static audit of saved/reloaded prototype:'):design_text.index('all_views=[]')],str(Path(__file__).with_name('design_stage01.py')),'exec'))
from shapely.strtree import STRtree
uv_overlap=[]
for v,f,m,uv,no in reloaded[1:3]:
 pp=[Polygon(x) for x in uv[f]];tree=STRtree(pp);ct=0;maxa=0.;total=0.
 for i,j in tree.query(pp).T:
  if i>=j:continue
  ar=pp[i].intersection(pp[j]).area
  if ar>1e-12:ct+=1;maxa=max(maxa,ar);total+=ar
 uv_overlap.append(dict(material=m,pairs=ct,max_area=maxa,total_area=total,threshold=1e-12))
# Check bilateral white/iris with separate diagnostic ID for the second iris.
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
# Same-scale before/after, identical texture coordinates, flat vs smooth shading.
texorig=textures.copy()
def solid(parts,angle,size=1600):
 global textures
 textures={m:np.array([[[224,174,155] if m in [20,31,32] else [246,246,245] if m in [26,28] else [69,142,189]]],np.uint8) for m in textures}
 flat=[(v[f].reshape(-1,3),np.arange(f.size).reshape(-1,3),m,uv[f].reshape(-1,2),np.repeat(norm(v,f),3,axis=0)) for v,f,m,uv,no in parts]
 r=render(flat,angle,size);textures=texorig.copy();return r
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';canvas=Image.new('RGB',(1560,1420),(241,244,246));draw=ImageDraw.Draw(canvas);title=ImageFont.truetype(bold,30);head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,17)
draw.text((24,18),'STAGE 01 | Shared eyelid curvature reconstruction',font=title,fill='#14283b');draw.text((24,57),'Fixed aperture and face seam; actual geometry, identical UVs. Static diagnostic only.',font=small,fill='#34485a')
for j,t in enumerate(['Before | textured','After | textured','Before | flat normals','After | flat normals']):draw.text((24+j*385,100),t,font=head,fill='#14283b')
for k,(ang,crop) in enumerate([(0,(185,495,775,675)),(-90,(500,490,710,675)),(90,(250,490,460,675)),(-45,(190,495,790,675)),(45,(170,495,770,675))]):
 y=135+k*245;draw.text((24,y),f'VIEW {ang:+d} degrees',font=head,fill='#34485a')
 for j,(ps,flat) in enumerate([(prior,False),(reloaded,False),(prior,True),(reloaded,True)]):
  im=Image.fromarray((solid(ps,ang,1600) if flat else render(ps,ang,1600))[0]);q=im.crop(tuple(int(round(x*1600/960)) for x in crop));factor=min(365/q.width,210/q.height);q=q.resize((round(q.width*factor),round(q.height*factor)),Image.Resampling.LANCZOS);canvas.paste(q,(24+j*385+(365-q.width)//2,y+28))
draw.text((24,1380),'NOT APPROVED: geometry candidate, no rig/morph integration or final lash/texture design.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='rejected curvature trial; retained core and production unchanged',source_sha256=sha(raw),baseline_sha256=sha(proto),diagnostic_sha256=sha(glb),curvature=curv,max_displacement=float(abs(delta).max()),fit_success=bool(fit2.success),fit_cost=float(fit2.cost),protected_vertices=protected.tolist(),uv=uvstats,metrics=metrics,static_contact=static,uv_overlap=uv_overlap,visibility=visibility,comparison_sha256=sha((out/'comparison.png').read_bytes()))
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
