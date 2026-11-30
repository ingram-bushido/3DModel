'''Separate smooth common lash geometry and directional CEL pigment layers.
Static proof of concept, not production or engine-ready. GLB standard fallback is front pigment only.
Usage: python cel_liner_stage01.py INPUT_ROOT SURFACE_LASH_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys,hashlib,json,struct,io,copy
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,map_coordinates,label,binary_fill_holes,distance_transform_edt
from scipy.interpolate import PchipInterpolator
from scipy.optimize import linprog
from scipy.spatial import cKDTree
from numba import njit
import cv2
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
root,inp,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True);scripts=Path(__file__).parent
sha=lambda a:hashlib.sha256(a).hexdigest();raw=inp.read_bytes();assert sha(raw)=='efd41e7d82c5b578ee9cf9ed69e377545651b4edabdc60167cc4ff468f62cbed';assert sha((root/'model.glb').read_bytes())=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp);oldtex=tex.copy()
s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('sc=1.0165'):s.index('traces=')]);s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('def view(ps,sg,side'):s.index('# Fit pigment')]);
# Build a smooth core only in the upper shared visual envelope; line terminals are pigment, not thick solid blocks.
# Control positions derived from joint half-pixel feasible sections (front U, top, bottom), explicitly inside the main component.
tr=np.array([[1300,430.45,430.65],[1306,427.1,428.55],[1312,424.1,426.9],[1318,421.65,426.25],[1324,419.7,423.4],[1330,418.7,422.4],[1336,417.65,422.2],[1342,416.65,421.8],[1348,415.75,422.85],[1354,415.2,423.3],[1360,414.8,425.2],[1366,418.65,427.25],[1372,420.6,429.9],[1378,421.95,426.85],[1384,423.40,423.65]])
xs=np.linspace(tr[0,0],tr[-1,0],85);nr=4;top=PchipInterpolator(tr[:,0],tr[:,1])(xs);bot=PchipInterpolator(tr[:,0],tr[:,2])(xs);P=np.c_[np.repeat(xs,nr),(top[:,None]+(bot-top)[:,None]*np.linspace(0,1,nr)).ravel()];Q=np.array([[i*nr+j,(i+1)*nr+j,(i+1)*nr+j+1,i*nr+j+1] for i in range(len(xs)-1) for j in range(nr-1)]);F=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]);N=len(P)
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
rows=[];rhs=[];lower=[];depthmaps={};skin_samples={}
for sg in [-1,1]:
 for side in [0,1]:
  ids,pos=view(prior[:7],sg,side,3,True);depthmaps[sg,side]=(ids,pos)
 # all true triangle overlaps with core; front depth is a conservative nonpenetration constraint.
 tt=[];pp=[]
 for v,f,*_ in prior[:7]:
  a=project(v,sg)[f];keep=(a[:,:,0].max(1)>=1299)&(a[:,:,0].min(1)<=1385)&(a[:,:,1].max(1)>=413)&(a[:,:,1].min(1)<=432)
  for t in a[keep]:
   poly=Polygon(t[:,:2]);
   if poly.area>1e-9:tt.append(t);pp.append(poly)
 tree=STRtree(pp);lo=[]
 for pt in P:
  po=Point(pt);ls=[bary(tt[j],pt)@tt[j][:,2] for j in tree.query(po) if pp[j].buffer(1e-7).covers(po)];lo.append(max(ls) if ls else np.nan)
 lower.append(lo)
 for f in F:
  poly=Polygon(P[f]);
  for j in tree.query(poly):
   c=poly.intersection(pp[j]);
   if c.geom_type!='Polygon' or c.area<1e-9:continue
   for pt in np.asarray(c.exterior.coords)[:-1]:
    a=bary(P[f],pt);b=bary(tt[j],pt)@tt[j][:,2];r=np.zeros(N);r[f]=a;rows.append(r);rhs.append(b+.07)
 # clean skin color sample cloud on actual visible surfaces, same coordinate system for both atlases.
 coords=[];cols=[]
 for side in [0,1]:
  ii,p0=view(prior[:7],sg,side,2,True);_,rgb=view(prior[:7],sg,side,2);r,c,b=rgb.transpose(2,0,1).astype(float);valid=(ii>=0)&(ii<3)&(r>232)&(c>170)&(b>150)&(r-c>15)&(r-c<85)&(p0[:,:,1]>402)&(p0[:,:,1]<470);coords.append(p0[valid]);cols.append(rgb[valid])
 skin_samples[sg]=(cKDTree(np.concatenate(coords)),np.concatenate(cols).astype(float))
A=np.array(rows);rhs=np.array(rhs);lo=np.nanmax(lower,axis=0);assert np.isfinite(lo).all();low=lo+.08;high=lo+.85
# Select depth that balances front proximity and both profile SDFs. Penalize abrupt second differences.
trgt=lo+.15;D=np.diff(np.eye(N).reshape(-1,4,N),n=2,axis=0).reshape(-1,N);M=len(D);I=np.eye(N);J=np.eye(M);AA=np.vstack([np.c_[-A,np.zeros((len(A),N+M))],np.c_[I,-I,np.zeros((N,M))],np.c_[-I,-I,np.zeros((N,M))],np.c_[D,np.zeros((M,N)),-J],np.c_[-D,np.zeros((M,N)),-J]]);b=np.r_[-rhs,trgt,-trgt,np.zeros(2*M)];fit=linprog(np.r_[np.zeros(N),np.ones(N),3*np.ones(M)],A_ub=AA,b_ub=b,bounds=list(zip(low,high))+[(0,None)]*(N+M),method='highs');print('CORE LP',fit.success,flush=True);assert fit.success
new=list(prior[:7]);depth=fit.x[:N]
for sg in [-1,1]:
 v=unproject(np.c_[P,depth],sg);f=F.copy();n=unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]));
 if n[:,0].mean()<0:f=f[:,[0,2,1]]
 no=np.zeros_like(v);a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for j in range(3):np.add.at(no,f[:,j],a)
 uv=np.c_[np.repeat((xs-xs[0])/(xs[-1]-xs[0]),nr),np.tile(np.linspace(0,1,nr),len(xs))];new.append((v,f,prior[7 if sg<0 else 8][2],uv,unit(no)))
# The mesh is retained as actual geometry. Only line pigment (not geometry visibility) varies by view.
# Same clean skin RGB field in both directions, two independent mask textures, no projected iris/face color transfer.
fronttex=oldtex.copy();sidetex=oldtex.copy();cleanstats=[];n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf)
def add(a,typ):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34963 if typ=='SCALAR' else 34962));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(d);return ai
for i in [7,8]:
 v,f,m,uv,no=new[i];pr=h['meshes'][i]['primitives'][0];pr['attributes']=dict(POSITION=add(v,'VEC3'),NORMAL=add(no,'VEC3'),TEXCOORD_0=add(uv,'VEC2'));pr['indices']=add(f.ravel(),'SCALAR');h['meshes'][i]['extras']={'quad_indices':Q.tolist(),'design':'near-surface shared smooth independent upper lash core; thin two-sided sheet'}
def add_image(a,name):
 stream=io.BytesIO();Image.fromarray(a).save(stream,format='PNG');png=stream.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(png);vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(png)));im=len(h['images']);h['images'].append(dict(bufferView=vi,mimeType='image/png',name=name));t=len(h['textures']);h['textures'].append(dict(source=im));return t
# Extract subpixel ink contours from the RGB source, not a nearest-neighbor native-pixel binary mask.
# The connected component must overlap the original main dark region. Keep pointed terminals;
# use a signed distance field at 8x sampling, smoothed by 0.22 native px.
scale_field=8;fields={};field_stats=[]
for key,mm in mask.items():
 a=cv2.resize(refs[key],None,fx=scale_field,fy=scale_field,interpolation=cv2.INTER_CUBIC);r,c,b=a.transpose(2,0,1).astype(float);ink=(r<158)&(c<95)&(b<100)&(r>b*1.06);n,ll,st,_=cv2.connectedComponentsWithStats(ink.astype(np.uint8),8);seed=cv2.resize(mm.astype(np.uint8),(ink.shape[1],ink.shape[0]),interpolation=cv2.INTER_NEAREST)>0;votes=np.bincount(ll[seed].ravel(),minlength=n);votes[0]=0;sel=ll==int(votes.argmax());sel=binary_fill_holes(sel);sd=(distance_transform_edt(sel)-distance_transform_edt(~sel))/scale_field;fields[key]=gaussian_filter(sd,scale_field*.22);field_stats.append(dict(sign=key[0],profile=bool(key[1]),area_native_equivalent=float(sel.sum()/scale_field**2)))
def ink_rgb(clean,d):
 t=np.clip((d+.42)/.84,0,1);t=t*t*(3-2*t);return np.uint8(np.round(clean*(1-t[...,None])+np.array([44,14,12])*t[...,None]))
# Invariant upper-rim attachment ink: a short smooth 3D surface curve anchors both directional
# layers across intermediate views. It is a pigment band, not extra thickness or welded geometry.
# Width is tapered near both corners; no reference points below the upper opening are added.
rim_trees={}
for sg,i in [(-1,1),(1,2)]:
 rim=project(prior[i][0][:38],sg);ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(rim,axis=0),axis=1))];tt=np.linspace(0,ds[-1],450);q=np.column_stack([PchipInterpolator(ds,rim[:,k])(tt) for k in range(3)]);t=tt/ds[-1];width=.45+3.3*np.sin(np.pi*t)**.65;rim_trees[sg]=(cKDTree(q),width)
for i in [0,1,2]:
 v,f,m,uv,no=prior[i];p=project(v,1);p[:,0]=1248+np.abs(v[:,1])*rate+dx;a=p[f];local=(a[:,:,0].max(1)>1277)&(a[:,:,0].min(1)<1398)&(a[:,:,1].max(1)>405)&(a[:,:,1].min(1)<470)
 base=oldtex[m];H,W=base.shape[:2];q=np.c_[uv*np.array([W,H]),np.zeros(len(uv))];z=np.full((H,W),-1.,np.float32);ids=np.full((H,W),-1,np.int16);val=np.zeros((H,W,3),np.float32);araster(q,f[local],v,z,ids,val,1);cov=ids==1;ids.fill(-1);z.fill(-1);araster(q,f[~local],v,z,ids,val,2);other=ids==2;allow=cov&~other;coords=val[allow].astype(float);ss=np.where(coords[:,1]<0,-1,1);basevals=base[allow].astype(float);clean=basevals.copy();alphas=[np.full(len(coords),-4.),np.full(len(coords),-4.)];active=np.zeros(len(coords),bool)
 for sg in [-1,1]:
  ix=np.where(ss==sg)[0];pp=project(coords[ix],sg);inside=(pp[:,0]>1278)&(pp[:,0]<1396)&(pp[:,1]>406)&(pp[:,1]<468);ii=ix[inside];pp=pp[inside];active[ii]=True;tree,colors=skin_samples[sg]
  for start in range(0,len(ii),20000):
   jj=ii[start:start+20000];pr=pp[start:start+20000];dd,kk=tree.query(pr,k=12);w=np.exp(-.5*(dd/3.0)**2);pred=(w[:,:,None]*colors[kk]).sum(1)/np.maximum(w.sum(1)[:,None],1e-15);bad=w.sum(1)<1e-12;pred[bad]=colors[kk[bad,0]];# blend back at the ROI edge
   border=np.minimum.reduce([pr[:,0]-1278,1396-pr[:,0],pr[:,1]-406,468-pr[:,1]]);blend=np.clip(border/4,0,1);clean[jj]=basevals[jj]*(1-blend[:,None])+pred*blend[:,None];rt,rw=rim_trees[sg];rd,ri=rt.query(pr);root_sd=rw[ri]-rd
   for side in [0,1]:
    box=boxes[side];u=pr[:,2] if side else pr[:,0];yy=pr[:,1];field=fields[sg,side];a0=map_coordinates(field,[(yy-box[1])*scale_field-.5,(u-box[0])*scale_field-.5],order=1,mode='constant',cval=-20);ii0,pos=depthmaps[sg,side];x=(u-box[0])*3-.5;y=(yy-box[1])*3-.5;dmap=pos[:,:,0 if side else 2];d=map_coordinates(dmap,[y,x],order=1,mode='constant',cval=1e6)-(pr[:,0] if side else pr[:,2]);alphas[side][jj]=np.clip(np.maximum(a0,root_sd),-4,4)
 # Fill only unoccupied UV gutter texels to prevent bilinear filtering from sampling old ink across patch seams.
 distance,nearest=distance_transform_edt(~allow,return_indices=True);pad=(distance<=3)&~cov&~other;eligible=allow|pad;cleanimg=base.copy();cleanimg[allow]=np.uint8(np.round(np.clip(clean,0,255)));cleanimg[pad]=cleanimg[nearest[0][pad],nearest[1][pad]];rgb=[];sdfs=[];forbidden=[]
 for side in [0,1]:
  sd=np.zeros((H,W),np.uint8);sd[allow]=np.uint8(np.round((alphas[side]+4)/8*255));sd[pad]=sd[nearest[0][pad],nearest[1][pad]];sdfs.append(sd);paint=cleanimg.copy();paint[eligible]=ink_rgb(cleanimg[eligible].astype(float),sd[eligible].astype(float)*8/255-4);rgb.append(paint);forbidden.append(int(np.any(paint[~eligible]!=base[~eligible],axis=1).sum()))
 fronttex[m],sidetex[m]=rgb;tf=add_image(rgb[0],f'CEL_front_ink_{i}');tc=add_image(cleanimg,f'CEL_clean_skin_{i}');sf=add_image(sdfs[0],f'CEL_front_distance_{i}');ss=add_image(sdfs[1],f'CEL_profile_distance_{i}');h['materials'][m]['pbrMetallicRoughness']['baseColorTexture']['index']=tf;h['materials'][m].setdefault('extras',{})['celLookInk']={'frontFallbackTexture':tf,'cleanSkinTexture':tc,'frontDistanceTexture':sf,'profileDistanceTexture':ss,'distanceDecode':'sample.R * 8 - 4 (linear, not sRGB)','invariantRimInk':'tapered 3D upper-rim band included in both SDF maps','inkColorSRGB':[44,14,12],'weight':'smoothstep(0.25,0.90,abs(dot(viewDirectionHeadLocal,headLateralAxis)))','alpha':'smoothstep(-0.42,0.42,lerp(frontDistance,profileDistance,weight))','standardGltfFallback':'frontFallbackTexture','engineShaderRequired':True};cleanstats.append(dict(part=i,front_texture=tf,clean_texture=tc,front_distance=sf,profile_distance=ss,changed_outside_allowed=forbidden,uv_conflicts=int((cov&other).sum()),active_texels=int(active.sum()),unoccupied_padding_texels=int(pad.sum())));print('INK',cleanstats[-1],flush=True)
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;(out/'diagnostic.glb').write_bytes(rr);re,tx,gg=load(out/'diagnostic.glb');assert all(all(np.array_equal(a[k],b[k]) for k in [0,1,3,4]) for a,b in zip(prior[:7],re[:7]));print('SAVED',sha(rr),flush=True)
# Re-read actual stored SDF/clean layers. Standard GLB viewers use the front fallback only.
rr=(out/'diagnostic.glb').read_bytes();nn=struct.unpack_from('<I',rr,12)[0];rb=rr[28+nn:];fronttex=tx.copy();layer_data={}
def stored(t,mode):
 im=gg['textures'][t]['source'];bv=gg['bufferViews'][gg['images'][im]['bufferView']];o=bv['byteOffset'];return np.asarray(Image.open(io.BytesIO(rb[o:o+bv['byteLength']])).convert(mode)).copy()
for m in [prior[i][2] for i in [0,1,2]]:
 e=gg['materials'][m]['extras']['celLookInk'];clean=stored(e['cleanSkinTexture'],'RGB');a=stored(e['frontDistanceTexture'],'L');b=stored(e['profileDistanceTexture'],'L');idx=np.flatnonzero((a>0)|(b>0));layer_data[m]=(clean,a,b,idx)
def material_preview(weight):
 result=tx.copy()
 for m,(clean,a,b,idx) in layer_data.items():
  t=clean.copy();d=((1-weight)*a.ravel()[idx]+weight*b.ravel()[idx])*8/255-4;t.reshape(-1,3)[idx]=ink_rgb(clean.reshape(-1,3)[idx].astype(float),d);result[m]=t
 return result
sidetex=material_preview(1.);fronttex=material_preview(0.)
assert all(np.array_equal(tx[m],fronttex[m]) for m in layer_data)
# Compare same actual geometry and stored layers in a CPU approximation of the specified shader.
metrics=[];font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,20);small=ImageFont.truetype(font,17);canvas=Image.new('RGB',(1500,1230),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,15),'STAGE 01 | Shared geometry + directional CEL ink',font=ImageFont.truetype(bold,30),fill='#14283b');dr.text((20,57),'Static CPU material preview. Standard GLB fallback uses front ink only; profile requires engine shader.',font=small,fill='#34485a')
for col,lab in enumerate(['Original reference','Previous diagnostic','GLB front fallback','CEL layer preview']):dr.text((20+370*col,96),lab,font=head,fill='#14283b')
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 yy=140+k*260;dr.text((20,yy),('PROFILE' if side else 'FRONT')+(' | mirrored negative side' if sg<0 else ' | positive side'),font=small,fill='#34485a');ims=[Image.fromarray(refs[sg,side])]
 for model,ps,tt in [('before',prior,oldtex),('fallback',re,fronttex),('directional',re,sidetex if side else fronttex)]:
  tex=tt;ids,rgb=view(ps,sg,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);mm=mask[sg,side];metrics.append(dict(sign=sg,profile=bool(side),model=model,dark_iou=float((dark&mm).sum()/max(1,(dark|mm).sum())),dark_extra=int((dark&~mm).sum()),dark_missing=int((~dark&mm).sum()),white=int(np.isin(ids,[3,5]).sum()),iris=int(np.isin(ids,[4,6]).sum())));ims.append(Image.fromarray(view(ps,sg,side,4)[1]))
 for col,im in enumerate(ims):
  fac=min(350/im.width,218/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+370*col+(350-im.width)//2,yy+28))
dr.text((20,1200),'UNAPPROVED | New material behavior is not a standard GLB feature; UE5 and morph not tested.',font=small,fill='#763b2d');canvas.save(out/'comparison.png');print('METRICS',metrics,flush=True)
# Real orthographic oblique rotations about the eye (normalized mirrored side), consistent front/side camera axes.
def angular(ps,sg,angle,tt,zoom=3):
 c=np.cos(np.deg2rad(angle));ss=np.sin(np.deg2rad(angle));cx=(1336-1248)*c-(1390-1248)*ss+1248;box=(cx-70,395,cx+70,480);H=85*zoom;W=140*zoom;dep=np.full((H,W),-1e9);ids=np.full((H,W),-1,np.int16);rgb=np.full((H,W,3),245,np.uint8)
 for j,(v,f,m,uv,no) in enumerate(ps):
  p=project(v,sg);u=(p[:,0]-1248)*c-(p[:,2]-1248)*ss+1248;q=np.c_[(u-box[0])*zoom,(p[:,1]-box[1])*zoom,p[:,2]*c+p[:,0]*ss];a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<W)&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<H);raster(q,f[keep],uv,no,tt[m],True,dep,rgb,ids,j,False,np.array([1.,0,0]))
 return ids,rgb
angles=[0,15,30,45,60,75,90];sweep=[];wide=Image.new('RGB',(1500,640),'#f6f7f9');wd=ImageDraw.Draw(wide);wd.text((20,15),'Intermediate-angle audit | fixed geometry, continuous SDF pigment interpolation',font=head,fill='#14283b');wd.text((20,45),'CPU preview only. Side orientation naturally reverses in a continuous rotation; no oblique source.',font=small,fill='#34485a')
for k,ang in enumerate(angles):
 a=np.clip((abs(np.sin(np.deg2rad(ang)))-.25)/.65,0,1);w=float(a*a*(3-2*a));tt=material_preview(w);wd.text((20+210*k,81),f'{ang} deg | w={w:.2f}',font=small,fill='#34485a')
 for j,sg in enumerate([-1,1]):
  ids,rgb=angular(re,sg,ang,tt);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);sweep.append(dict(sign=sg,angle=ang,profile_weight=w,dark_pixels=int(dark.sum()),white_pixels=int(np.isin(ids,[3,5]).sum()),iris_pixels=int(np.isin(ids,[4,6]).sum())));im=Image.fromarray(rgb);im.thumbnail((205,230),Image.Resampling.LANCZOS);wide.paste(im,(20+210*k,113+j*251));wd.text((20+210*k,113+j*251+im.height+8),('Negative eye' if sg<0 else 'Positive eye'),font=small,fill='#34485a')
combined=Image.new('RGB',(1500,canvas.height+wide.height),'#f6f7f9');combined.paste(canvas,(0,0));combined.paste(wide,(0,canvas.height));combined.save(out/'comparison.png')
ss=(scripts/'curvature_stage01.py').read_text();exec(ss[ss.index('from shapely.strtree import STRtree\n@njit'):ss.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in [7,8]:
 v,f,*_=re[i];A0=v[f];lo0=A0.min((0,1));hi0=A0.max((0,1));e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);cross=np.cross(A0[:,1]-A0[:,0],A0[:,2]-A0[:,0]);d=dict(part=i,open_edges=int((cnt==1).sum()),nonmanifold=int((cnt>2).sum()),degenerate=int((np.linalg.norm(cross,axis=1)<1e-12).sum()),base=[])
 for j in range(7):
  v0,f0,*_=re[j];B=v0[f0];B=B[np.all(B.max(1)>=lo0-1e-8,axis=1)&np.all(B.min(1)<=hi0+1e-8,axis=1)];d['base'].append(dict(part=j,**audit(A0,B)))
 d['self']=audit(A0,A0,True);contacts.append(d);print('CONTACT',d,flush=True)
report=dict(status='unapproved directional pigment proof of concept',source_sha256=sha((root/'model.glb').read_bytes()),input_sha256=sha(raw),output_sha256=sha(rr),preserved_base_geometry=True,original_buffer_prefix_exact=rb[:len(buf)]==buf,core=dict(quads_per_eye=len(Q),vertices_per_eye=len(P),constraints=len(A),min_clearance_constraint=float((A@depth-rhs).min()),max_vertex_front_ray_relief_px=float((depth-lo).max()),control_points=tr.tolist()),texture=cleanstats,reference_field=field_stats,root_ink=dict(method='nearest distance in registered 3D to smooth upper-rim samples',control_points=38,width_px='0.45+3.3*sin(pi*t)^0.65',common_to_both_layers=True),metrics=metrics,angle_sweep=sweep,contacts=contacts,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Directional SDF pigment requires a UE5-specific material; standard GLB uses front fallback. CPU preview is not engine validation; color interpolation is an sRGB approximation.','Reference masks and camera registration approximate; same reference used for fit and evaluation.','New geometry is a thin sheet, not closed volume; intentional open edges.','No rig/morph/UE5/full sweep, no claim of visual approval.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
