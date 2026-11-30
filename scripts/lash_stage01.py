"""Measured lash structural prototype. Source GLB never overwritten.
Run OPENBLAS_NUM_THREADS=1 python lash_stage01.py INPUT_ROOT OUTPUT_DIR
Requires exact retopology_stage01.py, texture_stage01.py, curvature_stage01.py.
Native reference masks define shared root patch; free tips use exact projected
triangle clearance. A static diagnostic, not a production/rigged model.
"""
from pathlib import Path
import sys,json,copy,io,hashlib,struct,tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2
from scipy.optimize import linprog
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
p=Path(__file__).with_name('retopology_stage01.py');exec(compile(p.read_text().split('def angles(v,f,j):')[0],str(p),'exec'))
assert sha(glb)=='85816e4ece194001c4c8557d758ce25a3b0fcfc8965df318979ca6e308baffe0',sha(glb)
original_parts=[(v.copy(),f.copy(),m,uv.copy(),no.copy()) for v,f,m,uv,no in reloaded]
old_textures=textures.copy();old_g=copy.deepcopy(g);k=2496/1520;step=scale/(6000*k)
# Fixed thresholds are documented. Thin antialiased extremities are separately
# represented by the manual tip landmarks; T3 is liner, not a solid lash.
front_box=(1270,400,1400,470);side_box=(1348,400,1432,470)
def refmask(name,box,mirror=False,th=70):
 a=np.asarray(Image.open(root/name).convert('RGB'));a=a[:,::-1] if mirror else a;x0,y0,x1,y1=box;a=a[y0:y1,x0:x1];r,gg,b=a.transpose(2,0,1).astype(float);m=(r<135)&(gg<th)&(b<th)&(r>b*1.18);n,l,st,c=cv2.connectedComponentsWithStats(m.astype('uint8'),8);return a,l==1+np.argmax(st[1:,4])
fa,fm=refmask('ph3_00078_.png',front_box);fla,flm=refmask('ph3_00078_.png',front_box,True);sa,sm=refmask('ph3_00084_1.png',side_box);sla,slm=refmask('ph3_00084_.png',side_box,True)
def rawcoords(v,sign=1):return np.c_[(v[:,1]*sign*6000/scale+760)*k,((.425-v[:,2])*6000+480-ty)/scale*k,(v[:,0]*6000+480-tx)/scale*k]
def fromraw(a):return np.c_[depth(a[:,2]/k),lateral(a[:,0]/k),height(a[:,1]/k)]
@njit
def depth_raster(q,f,box,z,ids,part):
 x0,y0,x1,y1=box
 for t in f:
  a,b,c=q[t];d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
  if abs(d)<1e-10:continue
  for y in range(max(y0,int(np.floor(min(a[1],b[1],c[1])))),min(y1-1,int(np.ceil(max(a[1],b[1],c[1]))))+1):
   for x in range(max(x0,int(np.floor(min(a[0],b[0],c[0])))),min(x1-1,int(np.ceil(max(a[0],b[0],c[0]))))+1):
    u=((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/d;v=((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/d;w=1-u-v
    if min(u,v,w)<-1e-7:continue
    h=u*a[2]+v*b[2]+w*c[2]
    if h>z[y-y0,x-x0]:z[y-y0,x-x0]=h;ids[y-y0,x-x0]=part

def depthview(ps,sign,side=False):
 box=side_box if side else front_box;x0,y0,x1,y1=box;z=np.full((y1-y0,x1-x0),-np.inf);ids=np.full(z.shape,-1,np.int16)
 for i,(v,f,m,uv,no) in enumerate(ps):
  q=rawcoords(v,sign);q=q[:,[2,1,0]] if side else q;depth_raster(q,f,box,z,ids,m)
 return z,ids
feas=[]
for sign,fmask,smask in [(1,fm,slm),(-1,flm,sm)]:
 fd,fi=depthview(original_parts,sign);sd,si=depthview(original_parts,sign,True);possible=np.zeros(fmask.shape,bool);sidepossible=np.zeros(smask.shape,bool)
 for yy,xx in np.argwhere(fmask):
  xs=np.where(smask[yy])[0];x=xx+front_box[0]+.5;ok=(xs+side_box[0]+.5>=fd[yy,xx]+.25)&(x>=sd[yy,xs]+.25);possible[yy,xx]=ok.any();sidepossible[yy,xs[ok]]=True
 feas.append(dict(sign=sign,front_pixels=int(fmask.sum()),front_lid_pixels=int((np.isin(fi,[31,32])&fmask).sum()),both_visible_feasible_front=int(possible.sum()),both_visible_feasible_side=int(sidepossible.sum()),side_pixels=int(smask.sum()),note='Two-sided depth-buffer test without material culling, simultaneous visibility only; occluded projections may still be valid. 0.25 native pixel clearance. Not proof of global impossibility.'))
 print('FEASIBILITY',feas[-1],flush=True)
# Root topology is selected from the actual quadrilateral patch, based on both
# registered front masks. Retain a continuous arc; do not extrude T3 lower liner.
q=quads[1][:480];vr=original_parts[2][0];rc=rawcoords(vr);cent=rc[q].mean(1)
def coverage(row):
 x,y=np.floor(row[:2]).astype(int);ix=x-front_box[0];iy=y-front_box[1];return float(fm[iy,ix])+float(flm[iy,ix]) if 0<=ix<fm.shape[1] and 0<=iy<fm.shape[0] else 0.
score=np.array([coverage(c) for c in cent]).reshape(6,80);selected=[]
# The upper edge runs in j=0..35; the 36..79 region is canthus/lower liner.
# At least ring 2 connects the arc; choose a contiguous root interval per sample.
for j in range(36):
 hit=np.where(score[:,j]>=1)[0];hi=max(2,int(hit.max())) if len(hit) else 2
 lo=0 if score[0,j]>0 or score[1,j]>0 else 1
 selected.extend([r*80+j for r in range(lo,hi+1)])
selected=np.array(selected,int);sq=q[selected]
# Selected root triangles exactly use existing diagonals; preserve orientation.
def root_faces(f,qq):
 ids=[];lookup={tuple(sorted(t)):i for i,t in enumerate(f)}
 for z in qq:
  for diag in [([0,1,2],[0,2,3]),([0,1,3],[1,2,3])]:
   keys=[tuple(sorted(z[ix])) for ix in diag]
   if all(key in lookup for key in keys):ids.extend([lookup[key] for key in keys]);break
  else:raise RuntimeError('quad triangles not found')
 return np.array(ids,int)
def oriented_boundary(f):
 ed={}
 for a,b,c in f:
  for u,v in [(a,b),(b,c),(c,a)]:
   key=tuple(sorted((int(u),int(v))));ed.setdefault(key,[]).append((int(u),int(v)))
 return [x[0] for x in ed.values() if len(x)==1]
sel_f=root_faces(original_parts[2][1],sq);edge=oriented_boundary(original_parts[2][1][sel_f]);rootpoly=unary_union([Polygon(rc[t,:2]) for t in original_parts[2][1][sel_f]])
assert rootpoly.geom_type=='Polygon' and not rootpoly.interiors
# The root/cap has its own thickness. The body-side root is not a duplicate
# surface: selected skin triangles are replaced by a cap and connecting walls.
# Thickness tapers at the nasal/temporal ends. Thickness units are model units.
rootids=np.unique(sq);capmap={int(i):len(vr)+j for j,i in enumerate(rootids)}
# Tip projection targets from previous manual native readings, mirrored to a
# common coordinate frame. Semantic labels across views are NOT forced to match.
targets={'T1':[float(np.mean([1388,2496-1106])),float(np.mean([422,425]))], 'N1':[float(np.mean([1283,2496-1209])),float(np.mean([438,437]))], 'N2':[float(np.mean([1281,2496-1209])),float(np.mean([447,445]))]}
# The root attachment edge must point outward toward the target. It is chosen
# by geometric containment, alignment and distance, not repeated visual trials.
choices={};used=set()
for name,target in targets.items():
 target=np.array(target);opts=[]
 for a,b in edge:
  if a in used or b in used:continue
  A,B=rc[[a,b],:2];mid=(A+B)/2;d=target-mid;length=np.linalg.norm(d);w=np.linalg.norm(B-A)
  if length<2 or length>25 or w<.7:continue
  if name.startswith('T') and mid[0]<1352:continue
  if name.startswith('N') and mid[0]>1305:continue
  if rootpoly.buffer(1e-6).covers(Point(mid+.15*d)):continue
  overlap=LineString([mid,target]).intersection(rootpoly).length
  if overlap>.05:continue
  align=abs(np.dot((B-A)/w,d/length));opts.append((length+6*align+3/max(w,1),a,b))
 if opts:
  _,a,b=min(opts);choices[name]=(a,b);used.update([a,b])
print('ROOT',len(selected),len(rootids),'tip root edges',choices,flush=True)
# Build local actual surface constraints in canonical native coordinates for
# both sides, including body, lid and eye. Native x-depth is linear per triangle.
# An overhang may be hidden in one view; side targets are assessed after render.
alltri=[];allpoly=[]
for sign in [-1,1]:
 for v,f,m,uv,no in original_parts:
  z=rawcoords(v,sign)[f];keep=(z[:,:,0].max(1)>=1270)&(z[:,:,0].min(1)<=1400)&(z[:,:,1].max(1)>=400)&(z[:,:,1].min(1)<=470)
  for a in z[keep]:
   pp=Polygon(a[:,:2]);
   if pp.area>1e-8:alltri.append(a);allpoly.append(pp)
tree=STRtree(allpoly)
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
def surfaces(points):
 out=[]
 for P in points:
  pt=Point(P);val=[]
  for j in tree.query(pt):
   if allpoly[j].buffer(1e-7).covers(pt):val.append(float(bary(alltri[j],P)@alltri[j][:,2]))
  out.append(max(val) if val else -1e6)
 return np.array(out)
# Solve each continuous taper's underside clearance using all overlap polygon
# vertices, which is exact for the piecewise-linear height fields. No skin
# intersections are permitted. Root is fixed to the actual shared edge.
tipplans={};tipresults=[];occupied=[]
for name,(a,b) in choices.items():
 A,B=rc[[a,b]];mid=(A[:2]+B[:2])/2;T=np.array(targets[name]);D=T-mid;normd=np.linalg.norm(D);w=(B[:2]-A[:2]);wlen=np.linalg.norm(w);perp=np.array([-D[1],D[0]])/normd
 if perp@w<0:perp=-perp
 # Smooth width direction from actual root edge to perpendicular to tip axis.
 rows=[np.stack([A[:2],B[:2]])];ts=[.32,.66,1.]
 for t,fac in zip(ts,[.72,.36,.045]):
  wd=(1-t)*w/wlen+t*perp;wd/=np.linalg.norm(wd);c=mid+t*D;rows.append(np.array([c-wd*wlen*fac/2,c+wd*wlen*fac/2]))
 Y=np.vstack(rows);tf=[]
 for j in range(3):
  a0,b0=2*j,2*j+1;c0,d0=2*j+2,2*j+3;tf.extend([[a0,b0,d0],[a0,d0,c0]])
 tf=np.array(tf);polys=[Polygon(Y[t]) for t in tf]
 if any(p.area<1e-7 for p in polys):tipresults.append(dict(name=name,status='rejected projected taper degeneracy'));continue
 region=unary_union(polys)
 if region.intersection(rootpoly).area>1e-5 or any(region.intersection(x).area>1e-5 for x in occupied):tipresults.append(dict(name=name,status='rejected projected overlap with root/another tip'));continue
 # Triangle pairs with all actual body/eye geometry. Depth of fixed root
 # points is identical on the shared core; require increasing clearance away.
 lower=np.r_[A[2],B[2],surfaces(Y[2:])+.20];C=[];rhs=[]
 for t,pp in zip(tf,polys):
  for j in tree.query(pp):
   o=pp.intersection(allpoly[j]);
   if o.is_empty:continue
   geoms=[o] if o.geom_type in ['Polygon','LineString','Point'] else list(o.geoms)
   for geom in geoms:
    pts=np.asarray(geom.exterior.coords if geom.geom_type=='Polygon' else geom.coords) if geom.geom_type in ['Polygon','LineString','Point'] else np.empty((0,2))
    for P in pts:
     bw=bary(np.c_[Y[t],np.zeros(3)],P);sw=bary(alltri[j],P);surf=sw@alltri[j][:,2];c=np.zeros(8);c[t]=bw;gapreq=.15*max(0.,min(1.,float(bw@np.repeat([0.,.32,.66,1.],2)[t])));rhs.append(-(surf+gapreq-c[:2]@lower[:2]) + 1e-5);C.append(-c[2:])
 # Root x fixed, solve minimal nonpenetrating underside; upper bound 8 native
 # px beyond the local surface prevents absurdly floating wings.
 fit=linprog(np.ones(6),A_ub=np.asarray(C),b_ub=np.asarray(rhs),bounds=[(float(x),float(x+8)) for x in lower[2:]],method='highs')
 if not fit.success:tipresults.append(dict(name=name,status='infeasible exact clearance',constraints=len(C),solver_message=fit.message));continue
 X=np.r_[lower[:2],fit.x];P3=np.c_[Y,X];tipplans[name]=(choices[name],P3);occupied.append(region);tipresults.append(dict(name=name,status='constructed',root_edge=choices[name],target_native_front=targets[name],constraints=len(C),max_extra_clearance_px=float(np.max(X[2:]-lower[2:])),tip_native_depth=float(X[-2:].mean()),projected_tip_width_px=float(np.linalg.norm(Y[-1]-Y[-2]))))
print('TIPS',tipresults,flush=True)
# Existing source images are immutable. Only the derived diagnostic skin atlas
# is cleaned for diagnosis. No final lower liner is reapplied.
# Inpainting is not used to claim a shape improvement; compare geometry IDs.
for m in [31,32]:
 tex=old_textures[m];r,gg,b=tex.transpose(2,0,1).astype(float);mask=((r<145)&(gg<85)&(b<85)&(r>b*1.18)).astype(np.uint8);mask=cv2.dilate(mask,np.ones((5,5),np.uint8));textures[m]=cv2.inpaint(tex,mask,7,cv2.INPAINT_TELEA)
# New material, actual 3D lash has a separate ID. Use same dark pigment as original.
M_LASH=len(g['materials']);g['materials'].append(dict(name='Measured lash relief diagnostic',doubleSided=False,pbrMetallicRoughness=dict(baseColorFactor=[.12,.032,.025,1],metallicFactor=0.,roughnessFactor=.85)));textures[M_LASH]=np.array([[[44,14,12]]],np.uint8)
newparts=[original_parts[0]];lashstats=[];combined=[]
for ji,sign in enumerate([-1,1]):
 v,f,m,uv,no=original_parts[ji+1];qj=quads[ji][selected];sel=root_faces(f,qj);ef=oriented_boundary(f[sel]);rootids=np.unique(qj);capmap={int(i):len(v)+j for j,i in enumerate(rootids)}
 caps=v[rootids].copy();jidx=rootids%80;thick=.00010+.00018*np.sin(np.pi*np.clip((jidx+.5)/36,0,1))**.65;caps[:,0]+=thick
 verts=list(v)+list(caps);capfaces=np.array([[capmap[x] for x in t] for t in f[sel]]);lashfaces=list(capfaces);lashq=[tuple(capmap[x] for x in qq) for qq in qj];tipedge={tuple(sorted(e)):name for name,(e,P3) in tipplans.items()}
 for a,b in ef:
  ring=[a,b,capmap[b],capmap[a]];name=tipedge.get(tuple(sorted((a,b))))
  if name:
   (a0,b0),P3=tipplans[name];rows=P3.reshape(4,2,3);rev=(a,b)!=(a0,b0);rows=rows[:,::-1] if rev else rows
   for ix,row in enumerate(rows[1:]):
    low=fromraw(row);low[:,1]*=sign;high=low.copy();high[:,0]+=[.00014,.000085,.000035][ix];newring=list(range(len(verts),len(verts)+4));verts+=list(low)+list(high[::-1]);
    for ii in range(4):
     qq=[ring[ii],ring[(ii+1)%4],newring[(ii+1)%4],newring[ii]];lashq.append(tuple(qq));lashfaces.extend([[qq[0],qq[1],qq[2]],[qq[0],qq[2],qq[3]]])
    ring=newring
   lashq.append(tuple(ring));lashfaces.extend([[ring[0],ring[1],ring[2]],[ring[0],ring[2],ring[3]]])
  else:
   lashq.append(tuple(ring));lashfaces.extend([[ring[0],ring[1],ring[2]],[ring[0],ring[2],ring[3]]])
 verts=np.asarray(verts);lf=np.asarray(lashfaces,int);sf=np.delete(f,sel,axis=0);allf=np.vstack([sf,lf]);nn=vertex_normals(verts,allf);nn[:len(v)]=no # preserve skin normals; lash normals computed below
 # Use separate render/material primitives, but topology is validated welded by original vertex IDs.
 luv=np.zeros((len(verts),2));luv[:len(v)]=uv;luv[len(v):]=np.c_[abs(verts[len(v):,1])/.1,verts[len(v):,2]/.5];ln=vertex_normals(verts,lf);ln[np.linalg.norm(ln,axis=1)<1e-10]=[1,0,0]
 newparts.append((verts,sf,m,luv,nn));newparts.append((verts,lf,M_LASH,luv,ln));combined.append((verts,allf,lf,sf))
 ec=edges(allf);baseec=edges(f);ct=np.array([len(x) for x in ec.values()]);ar=np.linalg.norm(np.cross(verts[allf[:,1]]-verts[allf[:,0]],verts[allf[:,2]]-verts[allf[:,0]]),axis=1);orientation=sum(len(vv)==2 and sum(1 if (u,w) in [(int(t[0]),int(t[1])),(int(t[1]),int(t[2])),(int(t[2]),int(t[0]))] else 0 for t in allf[vv])!=1 for (u,w),vv in ec.items());lashstats.append(dict(side=sign,root_quads_removed=len(qj),lash_quads=len(lashq),shared_root_edges=len(ef),open_edges_before=sum(len(x)==1 for x in baseec.values()),open_edges_after=int((ct==1).sum()),nonmanifold=int((ct>2).sum()),degenerate=int((ar<1e-12).sum()),inconsistent_oriented_edges=int(orientation),thickness_model_units=[float(thick.min()),float(thick.max())],tip_quads_by_plan=len(tipplans)*13))
newparts+=original_parts[3:]
print('TOPOLOGY',lashstats,flush=True)
# Serialize actual candidate and original texture bytes. Derived cleaned atlas
# appended as new images/materials; original images/materials remain unchanged.
h={a:copy.deepcopy(old_g[a]) for a in ['asset','accessors','bufferViews','buffers','images','textures','samplers','materials'] if a in old_g};bb=bytearray(binbuf);h['meshes']=[];h['nodes']=[];h['scenes']=[{'nodes':[]}];h['scene']=0
matmap={};cleaned={}
for m in [31,32]:
 stream=io.BytesIO();Image.fromarray(textures[m]).save(stream,format='PNG');png=stream.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(png);bv=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(png)));im=len(h['images']);h['images'].append(dict(bufferView=bv,mimeType='image/png',name='diagnostic_clean_skin_'+str(m)));tex=len(h['textures']);h['textures'].append(dict(source=im));mat=copy.deepcopy(old_g['materials'][m]);mat['pbrMetallicRoughness']['baseColorTexture']['index']=tex;matmap[m]=len(h['materials']);h['materials'].append(mat);cleaned[m]=sha(png)
matmap[M_LASH]=len(h['materials']);mat=copy.deepcopy(g['materials'][M_LASH]);mat['pbrMetallicRoughness']['baseColorFactor']=[44/255,14/255,12/255,1];h['materials'].append(mat)
for i,(v,f,m,uv,no) in enumerate(newparts):
 pr=dict(attributes=dict(POSITION=add(v,'VEC3',34962),NORMAL=add(no,'VEC3',34962),TEXCOORD_0=add(uv,'VEC2',34962)),indices=add(f.ravel(),'SCALAR',34963),material=matmap.get(m,m));h['meshes'].append(dict(primitives=[pr]));h['nodes'].append(dict(mesh=i));h['scenes'][0]['nodes'].append(i)
h['buffers'][0]['byteLength']=len(bb);jj=json.dumps(h,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);bb.extend(b'\0'*((-len(bb))%4));glb2=struct.pack('<4sII I4s',b'glTF',2,12+8+len(jj)+8+len(bb),len(jj),b'JSON')+jj+struct.pack('<I4s',len(bb),b'BIN\0')+bb
with tempfile.TemporaryDirectory() as td:
 fp=Path(td)/'lash_diagnostic.glb';fp.write_bytes(glb2);rr=fp.read_bytes();nn=struct.unpack_from('<I',rr,12)[0];gg=json.loads(rr[20:20+nn]);bbb=rr[28+nn:];assert bbb[:len(binbuf)]==binbuf
 def readacc(i):
  a=gg['accessors'][i];b=gg['bufferViews'][a['bufferView']];return np.frombuffer(bbb,dtype='<u4' if a['componentType']==5125 else '<f4',offset=b['byteOffset'],count=a['count']*{'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]).reshape(a['count'],-1).astype(float if a['componentType']==5126 else int)
 candidate=[]
 for me,orig in zip(gg['meshes'],newparts):
  pp=me['primitives'][0];a=pp['attributes'];vv,ff,uu,nn=readacc(a['POSITION']),readacc(pp['indices']).reshape(-1,3),readacc(a['TEXCOORD_0']),readacc(a['NORMAL']);assert np.array_equal(ff,orig[1]) and np.max(abs(vv-orig[0]))<4e-8;candidate.append((vv,ff,orig[2],uu,nn))
assert all(np.array_equal(candidate[i+2][0],original_parts[i][0]) for i in range(3,7))
# Audit actual saved triangles, including skin/lash combined surface and eyes.
validation=Path(__file__).with_name('curvature_stage01.py').read_text();exec(validation[validation.index('from shapely.strtree import STRtree\n@njit'):validation.index('static=[]\nfor lid,sc,ir')]);static=[]
for ji in range(2):
 lid_i=1+ji*2;vv=candidate[lid_i][0];ff=np.vstack([candidate[lid_i][1],candidate[lid_i+1][1]]);A=vv[ff];B=candidate[5+ji*2][0][candidate[5+ji*2][1]];C=candidate[6+ji*2][0][candidate[6+ji*2][1]];D=candidate[0][0][candidate[0][1]];lo=A.min((0,1));hi=A.max((0,1));D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];d={}
 for name,x,y,st in [('face_lid_lash',D,A,False),('lid_lash_self',A,A,True),('lid_lash_white',A,B,False),('lid_lash_iris',A,C,False)]:d[name]=audit(x,y,st)
 static.append(d);print('STATIC',ji,d,flush=True)
# Native raster material-ID overlap and visibility, independently from color.
fitrows=[]
for sign,fmask,smask in [(1,fm,slm),(-1,flm,sm)]:
 for side,mask0 in [(False,fmask),(True,smask)]:
  _,ids=depthview(candidate,sign,side);pred=ids==M_LASH;fitrows.append(dict(sign=sign,view='side' if side else 'front',target_dark_pixels=int(mask0.sum()),lash_pixels=int(pred.sum()),intersection=int((pred&mask0).sum()),union=int((pred|mask0).sum()),iou=float((pred&mask0).sum()/max(1,(pred|mask0).sum()))))
print('MASK FIT',fitrows,flush=True)
# Actual visible 3D lash ID distance to each previously measured tip. These
# landmarks include antialiased extremities; distance uses pixel centers.
landmarks={1:{'front':{'T1':[1388,422],'T2':[1361,413],'T3':[1338,463],'N1':[1283,438],'N2':[1281,447]},'side':{'T1':[2496-1136,418],'T3':[2496-1113,455],'N1':[2496-1076,425],'N2':[2496-1082,438]}},-1:{'front':{'T1':[2496-1106,425],'T2':[2496-1129,411],'T3':[2496-1152,463],'N1':[2496-1209,437],'N2':[2496-1209,445]},'side':{'T1':[1360,418],'T3':[1382,455],'N1':[1421,425],'N2':[1414,438]}}}
tip_error=[]
for sign in [1,-1]:
 for side in [False,True]:
  box=side_box if side else front_box;_,ids=depthview(candidate,sign,side);pix=np.argwhere(ids==M_LASH)[:,::-1]+np.array(box[:2])+.5
  view='side' if side else 'front'
  for name,pt in landmarks[sign][view].items():
   ix=np.argmin(np.linalg.norm(pix-np.asarray(pt),axis=1));tip_error.append(dict(sign=sign,view=view,name=name,reference=pt,nearest_visible_lash=pix[ix].tolist(),distance_native_px=float(np.linalg.norm(pix[ix]-pt)),note='T3 is surface liner, not required to be solid' if name=='T3' else 'nearest visible lash ID, not anatomical correspondence'))
print('TIP ERRORS',tip_error,flush=True)
from scipy.ndimage import binary_fill_holes
# Use actual original raster, material culling and smooth/flat normal displays.
# Old texture render uses original atlas; new render uses cleaned derivatives.
def rr(ps,ang,size=1600,old=False,flat=False):
 global textures
 keep=textures.copy();textures=old_textures.copy() if old else keep.copy()
 if flat:
  textures={m:np.array([[[224,174,155] if m in [20,31,32] else [246,246,245] if m in [26,28] else [69,142,189] if m==30 else [70,34,29]]],np.uint8) for m in textures};ps=[(v[f].reshape(-1,3),np.arange(f.size).reshape(-1,3),m,uv[f].reshape(-1,2),np.repeat(norm(v,f),3,axis=0)) for v,f,m,uv,no in ps]
 out0=render(ps,ang,size,True);textures=keep;return out0
metrics=[]
for size,angset in [(960,range(-90,91,5)),(1600,[0,-45,45,-70,70,-85,85,-90,90]),(2400,[-70,70])]:
 for ang in angset:
  _,a=rr(original_parts,ang,size,True);_,b=rr(candidate,ang,size)
  def cnt(i):return [int(np.isin(i,[26,28]).sum()),int((i==30).sum()),int((binary_fill_holes(i>=0,structure=np.ones((3,3)))&(i<0)).sum())]
  metrics.append(dict(size=size,angle=ang,before=cnt(a),after=cnt(b),lash_pixels=int((b==M_LASH).sum())))
print('RENDER',[(x['size'],x['angle'],x['before'],x['after']) for x in metrics if x['angle'] in [0,-90,90] or x['after'][2]],flush=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';canvas=Image.new('RGB',(1440,1325),(241,244,246));draw=ImageDraw.Draw(canvas);title=ImageFont.truetype(bold,29);head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,16);draw.text((24,15),'STAGE 01 | Measured root band and tapered lash geometry',font=title,fill='#14283b');draw.text((24,54),'Original image / previous pigment-only / explicit 3D geometry / solid geometry. Diagnostic only.',font=small,fill='#34485a')
for j,t in enumerate(['Reference','Previous | texture','New | texture','New | solid geometry']):draw.text((24+j*350,95),t,font=head,fill='#14283b')
raws=[Image.open(p).convert('RGB').resize((1520,round(3360*1520/2496)),Image.Resampling.LANCZOS) for p in refs];z=1600/960
for ki,(ang,crop) in enumerate([(0,(185,495,775,675)),(-90,(500,490,710,675)),(90,(250,490,460,675)),(-45,(190,495,790,675)),(45,(170,495,770,675))]):
 y=125+ki*230;draw.text((24,y),f'VIEW {ang:+d} degrees',font=head,fill='#34485a')
 if ang==0:ref=raws[0].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,760-480/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==-90:ref=raws[2].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,-tx/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==90:ref=raws[1].transform((1600,1600),Image.Transform.AFFINE,(1/(scale*z),0,1520-(960-tx)/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 else:ref=None
 for j,im in enumerate([ref,Image.fromarray(rr(original_parts,ang,old=True)[0]),Image.fromarray(rr(candidate,ang)[0]),Image.fromarray(rr(candidate,ang,flat=True)[0])]):
  if im is None:continue
  q0=im.crop(tuple(int(round(x*z)) for x in crop));fac=min(335/q0.width,193/q0.height);q0=q0.resize((round(q0.width*fac),round(q0.height*fac)),Image.Resampling.LANCZOS);canvas.paste(q0,(24+j*350+(335-q0.width)//2,y+28))
draw.text((24,1288),'NOT APPROVED | actual serialized geometry; no production rig/morphs; temporary skin cleanup, not final color.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='unapproved measured root-band and tip trial; production unchanged',source_sha256=sha(raw),reference_hashes=refhash,baseline_diagnostic_sha256=sha(glb),diagnostic_sha256=sha(glb2),original_buffer_prefix_exact=True,measurement=dict(native_size=[2496,3360],front_box=front_box,side_box=side_box,mask_threshold='R<135 G,B<70 R>1.18B; largest 8-connected component; mirrored reference',registration=dict(scale=scale,ty=ty,tx=tx),manual_tip_targets=targets,feasibility=feas),root_quad_ids=selected.tolist(),tip_results=tipresults,topology=lashstats,static_contact=static,mask_fit=fitrows,tip_visible_distance=tip_error,render_metrics=metrics,derived_texture_hashes=cleaned,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Mask contains surface liner as well as lash; IoU is geometry coverage against combined visible pigment, not a final acceptance metric.','Root cap projected area is limited to existing quads. Only selected root edges can support tapered tips. Root relief thickness is a design assumption.','Simultaneous-visibility feasibility excludes occluded points; not a proof of global impossibility. Registration remains approximate.','Original body and eyes unchanged; cleanup on derived patch atlases is diagnostic only, no new final liner texture. Old pigment on the body atlas remains, so solid/material-ID views are necessary to distinguish new geometry.','No rig/morph, no dynamic or UE5 tests, no production GLB replacement.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['diagnostic_sha256'],flush=True)
