"""Stage01 static redesign: resampled common core and individual face transitions.
Run: OPENBLAS_NUM_THREADS=1 python retopology_stage01.py /mnt/data OUTPUT
Uses the exact locally executed texture_stage01.py in the same directory. Source is read-only.
"""
from pathlib import Path
import sys,json
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicHermiteSpline
src=Path(__file__).with_name('texture_stage01.py').read_text()
exec(src.split('# Existing atlas transfer:')[0])
oldparts=[(v.copy(),f.copy(),m) for v,f,m in parts];oldV=V.copy();oldW=W.copy();oldnew=[(v.copy(),f.copy(),m) for v,f,m in new];oldquad=[q.copy() for q in quads]
# Keep previously validated common eye and lid core exactly. Rebuild only the outer transition.
inner_t=fractions.copy()
# Construct the outer collar from the ACTUAL three-dimensional body tangent planes.
# It is deliberately not a projected radial ring. Width is measured in model units.
new=[];quads=[];collar_info=[]
for j,p in enumerate(common):
 sign=-1 if j==0 else 1;edge_in=[]
 for k,(a,b) in enumerate(zip(seams[j],np.roll(seams[j],-1,axis=0))):
  key=tuple(sorted([tuple(np.round(a,7)),tuple(np.round(b,7))]));fidx=bed[key][0];q=body[bf[fidx]];c=q[np.argmax([min(np.linalg.norm(t-a),np.linalg.norm(t-b)) for t in q])];e=unit(b-a);off=c-a-((c-a)@e)*e;iv=-unit(off);iv[1]*=sign;edge_in.append(iv)
 dirs3=unit(np.array(edge_in)+np.roll(np.array(edge_in),1,axis=0));width=.0010
 # Geometric feasibility: use a tangent collar only when its projected polygon is
 # simple, contained in the old face boundary, covers the shared inner core, and
 # all one-to-one projected quad triangles have consistent winding.
 ppoly=Polygon(p[:,1:]);cpoly=Polygon(V[-N:,1:]);k0=len(p);q0=np.array([[k,k0+k,k0+(k+1)%k0,(k+1)%k0] for k in range(k0)],int);good=False
 for _ in range(16):
  R=p+width*dirs3;rp=Polygon(R[:,1:]);v0=np.vstack([R,p]);ff0=orient(v0,tri(q0));nx=np.cross(v0[ff0[:,1]]-v0[ff0[:,0]],v0[ff0[:,2]]-v0[ff0[:,0]])[:,0]
  if rp.is_valid and ppoly.buffer(1e-11).covers(rp) and rp.covers(cpoly) and np.all(nx>1e-13):good=True;break
  width*=.7
 assert good,('collar has no valid projected strip',j,width)
 v=np.vstack([V,R,p]);q,f=strip(V[-N:],R);mp=np.r_[np.arange(len(V)-N,len(V)),np.arange(len(V),len(V)+len(R))];qq=np.vstack([Q,mp[q],q0+len(V)]);ff=orient(v,np.vstack([F,mp[f],ff0+len(V)]))
 if sign<0:v[:,1]*=-1;ff=ff[:,[0,2,1]];qq=qq[:,[0,3,2,1]]
 new.append((v,ff,31 if sign<0 else 32));quads.append(qq);collar_info.append(dict(side=j,width_model_units=width,vertices=k0,min_projected_area=float(nx.min())))
print('COLLAR',collar_info,flush=True)
# Solve the correspondence, not only the coordinates. For fixed 3-D inner and collar
# boundaries, dynamic programming minimizes the worst actual triangle normal angle
# over the full quad strip, including the previous/next triangles on both boundaries.
# Unlike the earlier aspect-only correspondence, this optimizes the joint connectivity.
def normal_strip(v,inner,outer,innerfaces,outerfaces):
 ni,no=len(inner),len(outer);I0=v[inner];O0=v[outer];pp=Polygon(O0[:,1:],holes=[I0[:,1:]]);assert pp.is_valid
 area=lambda p:np.sum(p[:,1]*np.roll(p[:,2],-1)-p[:,2]*np.roll(p[:,1],-1))
 if area(I0)<0:inner=inner[::-1];I0=v[inner]
 if area(O0)<0:outer=outer[::-1];O0=v[outer]
 a=np.broadcast_to(I0[:,None,1:],(ni,no,2));b=np.broadcast_to(O0[None,:,1:],(ni,no,2));valid=covers(pp.buffer(1e-10),linestrings(np.stack([a,b],2).reshape(-1,2,2))).reshape(ni,no)
 dist=np.linalg.norm(I0[:,None]-O0[None,:],axis=2);i0,j0=np.unravel_index(np.argmin(np.where(valid,dist,np.inf)),dist.shape);I=np.r_[np.roll(np.arange(ni),-i0),i0];J=np.r_[np.roll(np.arange(no),-j0),j0]
 edge=lambda a,b:tuple(sorted([int(a),int(b)]));fixed={}
 for fs,loop in [(innerfaces,inner),(outerfaces,outer)]:
  ns=norm(v,fs);ed=edges(fs)
  for a,b in zip(loop,np.roll(loop,-1)):
   k=edge(a,b);assert len(ed[k])==1;fixed[k]=ns[ed[k][0]]
 def ang(a,b):return float(np.degrees(np.arccos(np.clip(a@b,-1,1))))
 def variants(i,j):
  if i==ni and j==no:return []
  a,b=inner[I[i]],outer[J[j]];out=[]
  for di,dj in [(1,1),(2,0),(0,2)]:
   if i+di>ni or j+dj>no or not valid[I[i+di],J[j+dj]]:continue
   c,d=inner[I[i+di]],outer[J[j+dj]]
   if di==2:
    m=inner[I[i+1]]
    if not valid[I[i+1],J[j]]:continue
    q=[c,m,a,b];choices=[[[c,m,b],[m,a,b]]]
   elif dj==2:
    m=outer[J[j+1]]
    if not valid[I[i],J[j+1]]:continue
    q=[a,b,m,d];choices=[[[a,b,m],[a,m,d]]]
   else:
    q=[c,a,b,d];choices=[]
    if valid[I[i],J[j+1]]:choices.append([[c,a,d],[a,b,d]])
    if valid[I[i+1],J[j]]:choices.append([[c,a,b],[c,b,d]])
   for tr in choices:
    tr=np.array(tr);p=v[tr];cr=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);
    if np.any(cr[:,0]<=1e-13):continue
    ns=unit(cr);ed=edges(tr);ein=edge(a,b);eout=edge(c,d)
    if ein not in ed or eout not in ed:continue
    angles=[ang(ns[0],ns[1])]
    for k,ix in ed.items():
     if k in fixed:angles.append(ang(ns[ix[0]],fixed[k]))
    lengths=np.linalg.norm(p-np.roll(p,1,axis=1),axis=2);aspect=float(np.sum(lengths**2/np.maximum(np.linalg.norm(cr,axis=1)[:,None],1e-20)))
    out.append((i+di,j+dj,np.array(q),tr,ns[ed[ein][0]],ns[ed[eout][0]],max(angles),sum(t*t for t in angles)+4*aspect))
  return out
 candidates={(i,j):variants(i,j) for i in range(ni+1) for j in range(no+1) if valid[I[i],J[j]]}
 best=None
 for first in candidates[(0,0)]:
  # State is the last quad choice, so the shared bridge normal is known exactly.
  records={(first[0],first[1]):[(first,first[6],first[7],[first])]}
  for i in range(ni+1):
   for j in range(no+1):
    if (i,j) not in records:continue
    states=records[(i,j)]
    if i==ni and j==no:
     for last,mx,ss,path in states:
      t=ang(last[5],first[4]);score=(max(mx,t),ss+t*t)
      if best is None or score<best[0]:best=(score,path)
     continue
    for step in candidates.get((i,j),[]):
     opts=[]
     for last,mx,ss,path in states:
      t=ang(last[5],step[4]);opts.append((max(mx,step[6],t),ss+step[7]+t*t,path))
     # Keep best prefix for this particular last step (lexicographic bottleneck).
     mx,ss,path=min(opts,key=lambda q:q[:2]);records.setdefault((step[0],step[1]),[]).append((step,mx,ss,path+[step]))
 assert best is not None
 score,path=best;return np.stack([x[2] for x in path]),np.vstack([x[3] for x in path]),score
new_connectivity=[]
for j,(v,f,m) in enumerate(new):
 sign=-1 if j==0 else 1;vc=v.copy();vc[:,1]*=sign;nc=len(seams[j]);ncore=len(V);inner=np.arange(ncore-N,ncore);outer=np.arange(ncore,ncore+nc);ff0=f[-2*nc:].copy();fc=F.copy()
 if sign<0:ff0=ff0[:,[0,2,1]]
 qq,ft,score=normal_strip(vc,inner,outer,fc,ff0);q0=quads[j][-nc:].copy()
 if sign<0:ft=ft[:,[0,2,1]];qq=qq[:,[0,3,2,1]];fc=fc[:,[0,2,1]];ff0=ff0[:,[0,2,1]]
 new[j]=(v,np.vstack([fc,ft,ff0]),m);quads[j]=np.vstack([quads[j][:len(Q)],qq,q0]);new_connectivity.append(dict(side=j,bottleneck_degrees=float(score[0]),secondary_cost=float(score[1]),transition_quads=len(qq)))
print('NORMAL_CONNECTIVITY',new_connectivity,flush=True)
# Joint independent 3-D shape solve of the new collar. Neither the common eye,
# nor any of its lid rings, nor any original face vertex is a free variable.
# Positive projected area is an explicit constraint penalty, checked after serialization.
fit_info=[]
for j,(v,f,m) in enumerate(new):
 nc=len(seams[j]);ids=np.arange(len(V),len(V)+nc);mp={int(k):i for i,k in enumerate(ids)};x0=v[ids].copy()*1000;z0=v.copy()*1000;ed=edges(f);pairs=np.array([a for a in ed.values() if len(a)==2 and any(k in mp for k in f[a].ravel())]);seam=[];bt=[]
 for (u,w),ks in ed.items():
  if len(ks)==1 and min(u,w)>=len(v)-nc:
   key=tuple(sorted([tuple(np.round(v[u],7)),tuple(np.round(v[w],7))]));seam.append(ks[0]);bt.append(bed[key][0])
 seam=np.array(seam);bt=np.array(bt);faces=np.where(np.any(np.isin(f,ids),axis=1))[0];p0=z0[f[faces]];area0=np.cross(p0[:,1]-p0[:,0],p0[:,2]-p0[:,0])[:,0];assert area0.min()>0
 def res(x):
  z=z0.copy();z[ids]=x.reshape(-1,3);n=norm(z,f);dn=n[pairs[:,0]]-n[pairs[:,1]];sn=n[seam]-bn[bt];t=z[f[faces]];ar=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,0];barrier=np.maximum(.15*area0-ar,0)/np.maximum(area0,.002)
  return np.r_[(dn*(1+3*np.sum(dn*dn,axis=1)[:,None])).ravel(),(1.8*sn*(1+3*np.sum(sn*sn,axis=1)[:,None])).ravel(),15*barrier,.2*(x-x0.ravel())]
 sp=lil_matrix((len(res(x0.ravel())),3*len(ids)),dtype=np.int8);row=0
 for a,b in pairs:
  ks=[mp[k] for k in np.unique(np.r_[f[a],f[b]]) if k in mp];sp[row:row+3,[3*k+d for k in ks for d in range(3)]]=1;row+=3
 for a in seam:
  ks=[mp[k] for k in f[a] if k in mp];sp[row:row+3,[3*k+d for k in ks for d in range(3)]]=1;row+=3
 for a in faces:
  ks=[mp[k] for k in f[a] if k in mp];sp[row,[3*k+d for k in ks for d in range(3)]]=1;row+=1
 for k in range(3*len(ids)):sp[row+k,k]=1
 fit2=least_squares(res,x0.ravel(),jac_sparsity=sp.tocsr(),bounds=(x0.ravel()-1.2,x0.ravel()+1.2),max_nfev=160,ftol=1e-7,gtol=1e-7);v=v.copy();v[ids]=fit2.x.reshape(-1,3)/1000;new[j]=(v,f,m);fit_info.append(dict(side=j,cost=float(fit2.cost),evaluations=fit2.nfev,max_displacement=float(np.linalg.norm(v[ids]-x0/1000,axis=1).max())))
print('JOINT_3D_FIT',fit_info,flush=True)
parts=[(body,bf,20)]+new
for sign in [-1,1]:
 w=W.copy();i=IR.copy();f=WF.copy();q=IRF.copy()
 if sign<0:w[:,1]*=-1;i[:,1]*=-1;f=f[:,[0,2,1]];q=q[:,[0,2,1]]
 parts.extend([(w,f,26 if sign<0 else 28),(i,q,30 if sign<0 else 33)])
# Compare actual serialized surfaces, transferring original UVs on both.
newsave=new;partsave=parts;quad_save=quads;new=oldnew;parts=oldparts;quads=oldquad
rest=src[src.index('# Existing atlas transfer:'):src.index('# Same-scale views:')];exec(rest);prior=reloaded;baseline_diagnostic_sha=sha(glb)
new=newsave;parts=partsave;quads=quad_save;exec(rest)
def angles(v,f,j):
 n=norm(v,f);ed=edges(f);ps=np.array([a for a in ed.values() if len(a)==2]);seam=[];bt=[]
 for (u,w),ks in ed.items():
  if len(ks)==1 and min(u,w)>=len(v)-len(seams[j]):
   key=tuple(sorted([tuple(np.round(v[u],7)),tuple(np.round(v[w],7))]));ix=bed[key];assert len(ix)==1;seam.append(ks[0]);bt.append(ix[0])
 a=np.degrees(np.arccos(np.clip(np.sum(n[ps[:,0]]*n[ps[:,1]],axis=1),-1,1)));b=np.degrees(np.arccos(np.clip(np.sum(n[seam]*bn[bt],axis=1),-1,1)))
 return dict(max=float(a.max()),p95=float(np.percentile(a,95)),over30=int((a>30).sum()),seam_max=float(b.max()),seam_p95=float(np.percentile(b,95)))
curv=[dict(before=angles(v,f,j),after=angles(*new[j][:2],j)) for j,(v,f,m) in enumerate(oldnew)];print('ANGLES',curv,flush=True)
from scipy.ndimage import binary_fill_holes
metrics=[]
for size,angleset in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for angle in angleset:
  _,a=render(prior,angle,size,False);_,b=render(reloaded,angle,size,False)
  def counts(x):return [int(np.isin(x,[26,28]).sum()),int((x==30).sum()),int((binary_fill_holes(x>=0,structure=np.ones((3,3)))&(x<0)).sum())]
  metrics.append(dict(size=size,angle=angle,before=counts(a),after=counts(b),id_difference=int((a!=b).sum())))
print('METRICS',[(m['size'],m['angle'],m['before'],m['after']) for m in metrics if m['angle'] in [0,-90,90] or m['after'][2]],flush=True)
validation=Path(__file__).with_name('curvature_stage01.py').read_text();exec(validation[validation.index('# Contact audit on serialized mesh,'):validation.index('report.update(static_contact=static')]);
texorig=textures.copy()
def solid(parts,angle,size=1600):
 global textures
 textures={m:np.array([[[224,174,155] if m in [20,31,32] else [246,246,245] if m in [26,28] else [69,142,189]]],np.uint8) for m in textures};flat=[(v[f].reshape(-1,3),np.arange(f.size).reshape(-1,3),m,uv[f].reshape(-1,2),np.repeat(norm(v,f),3,axis=0)) for v,f,m,uv,no in parts];r=render(flat,angle,size);textures=texorig.copy();return r
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';canvas=Image.new('RGB',(1620,1220),(241,244,246));draw=ImageDraw.Draw(canvas);title=ImageFont.truetype(bold,28);head=ImageFont.truetype(bold,18);small=ImageFont.truetype(font,16);draw.text((20,15),'STAGE 01 | Independent 3D tangent transition',font=title,fill='#14283b');draw.text((20,54),'Static prototype. Existing textures, fixed opening and original body boundary.',font=small,fill='#34485a')
for j,t in enumerate(['Reference','Retained | textured','3D transition | textured','Retained | flat','3D transition | flat']):draw.text((20+j*320,92),t,font=head,fill='#14283b')
raws=[Image.open(p).convert('RGB').resize((1520,round(3360*1520/2496)),Image.Resampling.LANCZOS) for p in refs];z=1600/960
for k,(ang,crop) in enumerate([(0,(185,495,775,675)),(-90,(500,490,710,675)),(90,(250,490,460,675)),(-45,(190,495,790,675)),(45,(170,495,770,675))]):
 y=125+k*210;draw.text((20,y),f'VIEW {ang:+d} degrees',font=head,fill='#34485a')
 if ang==0:ref=raws[0].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,760-480/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==-90:ref=raws[2].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,-tx/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==90:ref=raws[1].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,1520-(960-tx)/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 else:ref=None
 for j,im in enumerate([ref,Image.fromarray(render(prior,ang,1600)[0]),Image.fromarray(render(reloaded,ang,1600)[0]),Image.fromarray(solid(prior,ang)[0]),Image.fromarray(solid(reloaded,ang)[0])]):
  if im is None:continue
  q=im.crop(tuple(int(round(x*z)) for x in crop));factor=min(310/q.width,170/q.height);q=q.resize((round(q.width*factor),round(q.height*factor)),Image.Resampling.LANCZOS);canvas.paste(q,(20+j*320+(310-q.width)//2,y+28))
draw.text((20,1190),'Unapproved static diagnostic; actual serialized geometry, no skin/morph/engine integration.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='unapproved retopology diagnostic',source_sha256=sha(raw),baseline_sha256=sha(proto),diagnostic_sha256=sha(glb),baseline_textured_sha256=baseline_diagnostic_sha,inner_ring_fractions=inner_t.tolist(),outer_design='3D tangent collar from adjacent original body triangles',collar=collar_info,connectivity=new_connectivity,joint_3d_fit=fit_info,curvature=curv,uv=uvstats,metrics=metrics,static_contact=static,uv_overlap=uv_overlap,shape=shape,visibility=visibility,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Static diagnostic only. Only the independent collar vertices are modified; the common core is fixed. No rig or morph transfer.','Original image bytes preserved; old pigment remains. No final lash design.']);(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['diagnostic_sha256'],flush=True)
