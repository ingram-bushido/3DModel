'''Independent near-surface upper crease plus a fixed white-eye shadow material.
Static, camera-independent GLB diagnostic; no production model replacement.
Usage: OPENBLAS_NUM_THREADS=1 python crease_shadow_stage01.py INPUT_ROOT SURFACE_B_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys,hashlib,json,struct,io,copy
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,distance_transform_edt,binary_erosion
from scipy.interpolate import PchipInterpolator
from scipy.optimize import linprog,minimize
from scipy.sparse import coo_matrix,eye,hstack,vstack,csr_matrix
from scipy.special import expit
from numba import njit
import cv2
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
root,inp,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True);scripts=Path(__file__).parent
sha=lambda x:hashlib.sha256(x).hexdigest();raw=inp.read_bytes();assert sha(raw)=='efd41e7d82c5b578ee9cf9ed69e377545651b4edabdc60167cc4ff468f62cbed';assert sha((root/'model.glb').read_bytes())=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp);oldtex=tex.copy();s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('sc=1.0165'):s.index('traces=')]);s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('def view(ps,sg,side'):s.index('# Fit pigment')]);
# Native reference coordinates, hand-traced central line and half-width; the side trace is held out.
ctrl=np.array([[1282.5,420.1,.10],[1287,416.8,.55],[1293,413.5,.95],[1300,410.7,1.05],[1310,408.0,.85],[1320,406.4,.70],[1330,405.5,.48],[1340,405.15,.28],[1350,405.3,.08]])
side_pts=np.array([[1405,404.4],[1409,405.7],[1412,408.0],[1414.5,410.9],[1416.5,414.3]])
xs=np.linspace(ctrl[0,0],ctrl[-1,0],85);c=PchipInterpolator(ctrl[:,0],ctrl[:,1])(xs);w=PchipInterpolator(ctrl[:,0],ctrl[:,2])(xs);P=np.c_[np.repeat(xs,3),(c[:,None]+w[:,None]*np.array([-1,0,1])).ravel()];Q=np.array([[i*3+j,(i+1)*3+j,(i+1)*3+j+1,i*3+j+1] for i in range(len(xs)-1) for j in range(2)]);F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]);N=len(P)
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
new=list(prior);crease=[];n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf)
def add(a,typ):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34963 if typ=='SCALAR' else 34962));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(d);return ai
def addtex(a,name):
 stream=io.BytesIO();Image.fromarray(a).save(stream,format='PNG');png=stream.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(png);vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(png)));im=len(h['images']);h['images'].append(dict(bufferView=vi,mimeType='image/png',name=name));t=len(h['textures']);h['textures'].append(dict(source=im));return t
def mat(a,name):
 t=addtex(a,name);m=len(h['materials']);h['materials'].append(dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=t),metallicFactor=0,roughnessFactor=1),extensions={'KHR_materials_unlit':{}}));tex[m]=a;return m
# A narrow opaque brown crease, independent from the main lash. Not welded to skin.
crease_mat=mat(np.array([[[139,76,69]]],np.uint8),'CEL_independent_upper_crease')
for sg in [-1,1]:
 tt=[];pp=[]
 for v,f,*_ in prior[:3]:
  a=project(v,sg)[f];keep=(a[:,:,0].max(1)>=1282)&(a[:,:,0].min(1)<=1351)&(a[:,:,1].max(1)>=403)&(a[:,:,1].min(1)<=422)
  for t in a[keep]:
   poly=Polygon(t[:,:2]);
   if poly.area>1e-9:tt.append(t);pp.append(poly)
 tree=STRtree(pp);lo=[];rows=[];cols=[];vals=[];rhs=[]
 for p in P:
  po=Point(p);z=[bary(tt[j],p)@tt[j][:,2] for j in tree.query(po) if pp[j].buffer(1e-7).covers(po)];lo.append(max(z) if z else np.nan)
 lo=np.array(lo);assert np.isfinite(lo).all()
 for f in F:
  poly=Polygon(P[f])
  for j in tree.query(poly):
   inter=poly.intersection(pp[j]);
   if inter.geom_type!='Polygon' or inter.area<1e-10:continue
   for p in np.asarray(inter.exterior.coords)[:-1]:
    a=bary(P[f],p);b=bary(tt[j],p)@tt[j][:,2];rows.extend([len(rhs)]*3);cols.extend(f);vals.extend(a);rhs.append(b+.045)
 A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),N)).tocsr();rhs=np.array(rhs);I=eye(N,format='csr');D=csr_matrix(np.diff(np.eye(N).reshape(-1,3,N),n=2,axis=0).reshape(-1,N));M=D.shape[0];J=eye(M,format='csr');Z=lambda a,b:csr_matrix((a,b));tar=lo+.065;AA=vstack([hstack([-A,Z(len(rhs),N+M)]),hstack([I,-I,Z(N,M)]),hstack([-I,-I,Z(N,M)]),hstack([D,Z(M,N),-J]),hstack([-D,Z(M,N),-J])]);rhs2=np.r_[-rhs,tar,-tar,np.zeros(2*M)];fit=linprog(np.r_[np.zeros(N),np.ones(N),1.5*np.ones(M)],A_ub=AA,b_ub=rhs2,bounds=list(zip(lo+.05,lo+.65))+[(0,None)]*(N+M),method='highs');assert fit.success,fit.message
 v=unproject(np.c_[P,fit.x[:N]],sg);f=F.copy();a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 if a[:,0].mean()<0:f=f[:,[0,2,1]];a=-a
 no=np.zeros_like(v)
 for j in range(3):np.add.at(no,f[:,j],a)
 uv=np.c_[np.repeat(np.linspace(0,1,len(xs)),3),np.tile([0,.5,1],len(xs))];pr=dict(attributes=dict(POSITION=add(v,'VEC3'),NORMAL=add(unit(no),'VEC3'),TEXCOORD_0=add(uv,'VEC2')),indices=add(f.ravel(),'SCALAR'),material=crease_mat);i=len(h['meshes']);h['meshes'].append(dict(name=f'Independent_crease_{sg}',primitives=[pr],extras=dict(quad_indices=Q.tolist(),intentional_open_sheet=True)));h['nodes'].append(dict(mesh=i,name=f'Independent_crease_{sg}'));h['scenes'][h.get('scene',0)]['nodes'].append(len(h['nodes'])-1);new.append((v,f,crease_mat,uv,unit(no)));cent=project(v,sg)[1::3];err=np.linalg.norm(side_pts[:,None]-cent[None,:][:,:,[2,1]],axis=2).min(1);crease.append(dict(sign=sg,quads=len(Q),constraints=len(rhs),min_clearance_margin=float((A@fit.x[:N]-rhs).min()),max_front_relief_px=float((fit.x[:N]-lo).max()),held_out_profile_centerline_distance_px=err.tolist(),held_out_profile_mean_px=float(err.mean())))
# Fit a single shared 3D plane to white-eye tone samples. No view-dependent material.
# Restrict to white mesh, reference near-neutral colors, interior white mask; hold out a checkerboard.
samples=[];colors=[];labels=[];groups=[];hold=[]
for sg in [-1,1]:
 for side in [0,1]:
  ids,pts=view(prior,sg,side,1,True);rgb=refs[sg,side].astype(float);r,c,b=rgb.transpose(2,0,1);white=binary_erosion(np.isin(ids,[3,5]),iterations=1);yy,xx=np.indices(white.shape);y=yy+boxes[side][1]+.5;neutral=(rgb.max(2)-rgb.min(2)<28)&(r>145);shadow=white&neutral&(r<217)&(y<442);light=white&neutral&(r>235)&(y>431);ok=shadow|light;pp=pts[ok];samples.append(np.c_[np.ones(len(pp)),(pp[:,0]-1336)/25,(pp[:,2]-1390)/10]);colors.append(rgb[ok]);labels.append(shadow[ok]);groups.append(np.full(len(pp),2*int(sg>0)+side));hold.append(((xx+2*yy)%4==0)[ok]);
X=np.concatenate(samples);Y=np.concatenate(labels).astype(float);C=np.concatenate(colors);G=np.concatenate(groups);H=np.concatenate(hold);# reconstruct heights from same selected sample order
heights=[]
for sg in [-1,1]:
 for side in [0,1]:
  ids,p=view(prior,sg,side,1,True);rgb=refs[sg,side].astype(float);r=rgb[:,:,0];white=binary_erosion(np.isin(ids,[3,5]),iterations=1);yy,xx=np.indices(white.shape);y=yy+boxes[side][1]+.5;neutral=(rgb.max(2)-rgb.min(2)<28)&(r>145);ok=(white&neutral&(r<217)&(y<442))|(white&neutral&(r>235)&(y>431));heights.append(p[ok,1])
height=np.concatenate(heights);target=(X[:,0]*0+height);weights=np.array([1/max(1,((G==k)&~H).sum()) for k in G]);
def loss(b):
 l=(X@b-target)/.85;return np.sum(weights[~H]*(np.logaddexp(0,l[~H])-Y[~H]*l[~H]))+.008*np.sum(b[1:]**2)
fit=minimize(loss,[437,0,0],method='L-BFGS-B',bounds=[(431,444),(-5,5),(-5,5)]);b=fit.x;assert fit.success
shade=np.median(C[(Y==1)&~H],axis=0);lit=np.median(C[(Y==0)&~H],axis=0);d=X@b-target;pred=d>0;score=lambda sel:float((pred[sel]==Y[sel]).mean());shadowreport=dict(coefficients=b.tolist(),shadow_rgb=shade.tolist(),white_rgb=lit.tolist(),train_count=int((~H).sum()),holdout_count=int(H.sum()),train_accuracy=score(~H),holdout_accuracy=score(H),groups=[dict(sign=-1 if k<2 else 1,profile=bool(k%2),heldout_count=int(((G==k)&H).sum()),heldout_accuracy=score((G==k)&H)) for k in range(4)])
# Same physical surface, new fixed UV for a one-dimensional shade texture. The original image stays in the GLB.
R=512;dtex=np.linspace(-70,70,R);alpha=np.clip((dtex+.6)/1.2,0,1);alpha=alpha*alpha*(3-2*alpha);img=np.uint8(np.round(lit[None,:]*(1-alpha[:,None])+shade[None,:]*alpha[:,None]))[None,:,:];shadow_mat=mat(img,'CEL_white_fixed_3D_shadow')
for i,sg in [(3,-1),(5,1)]:
 v,f,m,uv,no=prior[i];p=project(v,sg);d=b[0]+b[1]*(p[:,0]-1336)/25+b[2]*(p[:,2]-1390)/10-p[:,1];uv2=np.c_[(np.clip(d,-70,70)+70)/140,np.full(len(v),.5)];pr=h['meshes'][i]['primitives'][0];pr['attributes']['TEXCOORD_0']=add(uv2,'VEC2');pr['material']=shadow_mat;new[i]=(v,f,shadow_mat,uv2,no)
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;(out/'diagnostic.glb').write_bytes(rr);re,tx,gg=load(out/'diagnostic.glb');assert all(all(np.array_equal(a[k],b[k]) for k in [0,1,4]) for a,b in zip(prior,re));assert all(np.array_equal(prior[i][3],re[i][3]) for i in range(len(prior)) if i not in [3,5]);print('SAVED',sha(rr),crease,shadowreport,flush=True)
# Exact local contact audit for newly created independent crease parts.
ss=(scripts/'curvature_stage01.py').read_text();exec(ss[ss.index('from shapely.strtree import STRtree\n@njit'):ss.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in range(len(prior),len(re)):
 v,f,*_=re[i];A0=v[f];lo0=A0.min((0,1));hi0=A0.max((0,1));e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);d=dict(part=i,open_edges=int((cnt==1).sum()),nonmanifold=int((cnt>2).sum()),degenerate=int((np.linalg.norm(np.cross(A0[:,1]-A0[:,0],A0[:,2]-A0[:,0]),axis=1)<1e-12).sum()),base=[])
 for j in range(i):
  v0,f0,*_=re[j];B=v0[f0];B=B[np.all(B.max(1)>=lo0-1e-8,axis=1)&np.all(B.min(1)<=hi0+1e-8,axis=1)];d['base'].append(dict(part=j,**audit(A0,B)))
 d['self']=audit(A0,A0,True);contacts.append(d)
# Compare standard GLB with fixed materials. No view-dependent shader.
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,16);canvas=Image.new('RGB',(1480,1340),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,15),'STAGE 01 | Fixed-material crease and upper-eye shadow',font=ImageFont.truetype(bold,28),fill='#14283b');dr.text((20,55),'Independent crease geometry; identical eye and skin surfaces. No view-dependent shader.',font=small,fill='#34485a');metrics=[]
for col,t in enumerate(['Original reference','Before | fixed GLB','After | fixed GLB','New crease only']):dr.text((20+365*col,91),t,font=head,fill='#14283b')
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 y=130+k*285;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a');tex=oldtex;id0,a=view(prior,sg,side,4);tex=tx;id1,b1=view(re,sg,side,4);solid=b1.copy();solid[id1<len(prior)]=[232,216,207];im=[Image.fromarray(refs[sg,side]),Image.fromarray(a),Image.fromarray(b1),Image.fromarray(solid)];
 for col,ii in enumerate(im):
  fac=min(345/ii.width,235/ii.height);ii=ii.resize((round(ii.width*fac),round(ii.height*fac)),Image.Resampling.LANCZOS);canvas.paste(ii,(20+365*col+(345-ii.width)//2,y+27))
 metrics.append(dict(sign=sg,profile=bool(side),eye_id_pixels_before_after=[int(np.isin(id0,[3,4,5,6]).sum()),int(np.isin(id1,[3,4,5,6]).sum())],crease_visible_pixels_4x=int((id1>=len(prior)).sum())))
dr.text((20,1290),'UNAPPROVED | Main lash silhouette remains unresolved; static CPU base color preview, not UE5.',font=small,fill='#763b2d')
# Independent tip audit: side-directed surface samples and their projection into front-reference mask.
tip=[];tippts=np.array([[1360,418],[1364,419],[1368,420],[1372,421],[1376,422],[1380,423]],float)
for sg in [-1,1]:
 ids,vs=view(prior[:7],sg,1,4,True);p=np.round((tippts-np.array(boxes[1][:2]))*4-.5).astype(int);pr=vs[p[:,1],p[:,0]];tip.append(dict(sign=sg,side_requested=tippts.tolist(),surface_points_front_height_side=pr.tolist(),skin_part_ids=ids[p[:,1],p[:,0]].tolist(),front_mask_at_projection=[bool(mask[sg,0][int(y)-400,int(u)-1270]) for u,y,z in pr]))
# Oblique sweep from actual serialized geometry, fixed colors. Compare eye ID masks exactly.
cs=(scripts/'cel_liner_stage01.py').read_text();exec(cs[cs.index('def angular(ps,sg,angle,tt,zoom=3):'):cs.index('angles=[0,15,30,45,60,75,90]')]);sweep=[];wide=Image.new('RGB',(1480,580),'#f6f7f9');wd=ImageDraw.Draw(wide);wd.text((20,12),'Intermediate views | fixed materials, actual saved triangles',font=head,fill='#14283b')
for k,ang in enumerate([0,15,30,45,60,75,90]):
 wd.text((20+208*k,50),f'{ang} degrees',font=small,fill='#34485a')
 for j,sg in enumerate([-1,1]):
  i0,r0=angular(prior,sg,ang,oldtex,3);i1,r1=angular(re,sg,ang,tx,3);eye0=np.isin(i0,[3,4,5,6]);eye1=np.isin(i1,[3,4,5,6]);sweep.append(dict(sign=sg,angle=ang,eye_id_mask_difference=int((eye0!=eye1).sum()),crease_visible_pixels=int((i1>=len(prior)).sum())));im=Image.fromarray(r1);im.thumbnail((204,215),Image.Resampling.LANCZOS);wide.paste(im,(20+208*k,80+j*245))
combined=Image.new('RGB',(1480,canvas.height+wide.height),'#f6f7f9');combined.paste(canvas,(0,0));combined.paste(wide,(0,canvas.height));combined.save(out/'comparison.png')
# Explicitly verify original images from original input and saved candidate, not only BIN prefix.
def image_hashes(raw):
 n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=raw[28+n:];return [sha(buf[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]) for i in g['images'][:39] for v in [g['bufferViews'][i['bufferView']]]]
assert image_hashes(rr)==image_hashes((root/'model.glb').read_bytes())
report=dict(original_39_image_hashes_match=True,tip_audit=tip,angle_sweep=sweep,status='unapproved static crease and fixed shadow diagnostic',input_sha256=sha(raw),output_sha256=sha(rr),source_sha256=sha((root/'model.glb').read_bytes()),reference_hashes={f:sha((root/f).read_bytes()) for f in ['ph3_00078_.png','ph3_00084_.png','ph3_00084_1.png','ph3_00087_.png']},preserved_all_prior_geometry=True,original_buffer_prefix_exact=rr[28+len(js):28+len(js)+len(buf)]==buf,crease_trace_native=ctrl.tolist(),profile_trace_holdout_native=side_pts.tolist(),crease=crease,shadow=shadowreport,contacts=contacts,metrics=metrics,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Unapproved main lash and eye outline unchanged; old crease pigment may remain.','Thin open crease sheet intentionally independent; front trace manual, side trace approximate and not same 3D points.','Plane fitted on reference tone samples where projected white mesh coincides; checkerboard holdout is not independent source.','White UV changed only for diagnostic tone texture; original images and source GLB preserved. No rig/morph/UE5.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['output_sha256'],contacts,metrics,flush=True)
