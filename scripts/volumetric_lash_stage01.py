'''Independent visibility-constrained volumetric lash test. Static diagnostic only.
Usage: python volumetric_lash_stage01.py INPUT_ROOT SURFACE_LASH_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys,hashlib,json,struct,io,copy
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,map_coordinates,label
from numba import njit
import cv2
from shapely.geometry import Polygon
from shapely.strtree import STRtree
root,inp,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True);scripts=Path(__file__).parent
sha=lambda a:hashlib.sha256(a).hexdigest();raw=inp.read_bytes();assert sha(raw)=='efd41e7d82c5b578ee9cf9ed69e377545651b4edabdc60167cc4ff468f62cbed';assert sha((root/'model.glb').read_bytes())=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
from scipy.ndimage import distance_transform_edt
s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp)
s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('sc=1.0165'):s.index('traces=')]);s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('def view(ps,sg,side'):s.index('# Fit pigment')]);
def nets(s):
 # One vertex per mixed grid cell; one quad around each sign-changing grid edge.
 shape=np.array(s.shape)-1;corners=np.array(list(np.ndindex(2,2,2)));cs=np.stack([s[a:a+shape[0],b:b+shape[1],c:c+shape[2]] for a,b,c in corners],axis=-1);ijk=np.argwhere((cs.min(-1)<0)&(cs.max(-1)>=0));val=cs[tuple(ijk.T)];p=np.zeros_like(ijk,dtype=float);n=np.zeros(len(ijk))
 for i,c in enumerate(corners):
  for d in range(3):
   if c[d]:continue
   u=c.copy();u[d]=1;j=np.flatnonzero(np.all(corners==u,axis=1))[0];ok=(val[:,i]>=0)!=(val[:,j]>=0);p[ok]+=c+(val[ok,i]/(val[ok,i]-val[ok,j]))[:,None]*(u-c);n[ok]+=1
 v=ijk+p/n[:,None];cid=np.full(shape,-1,int);cid[tuple(ijk.T)]=np.arange(len(v));quads=[]
 for d in range(3):
  a=np.argwhere(np.diff(s>=0,axis=d));p0=(d+1)%3;p1=(d+2)%3;keep=(a[:,p0]>0)&(a[:,p0]<shape[p0])&(a[:,p1]>0)&(a[:,p1]<shape[p1]);a=a[keep];q=[]
  for u,w in [(1,1),(0,1),(0,0),(1,0)]:
   b=a.copy();b[:,p0]-=u;b[:,p1]-=w;q.append(cid[tuple(b.T)])
  q=np.array(q).T;ok=np.min(q,axis=1)>=0;rev=s[tuple(a.T)]<0;q[rev]=q[rev,::-1];quads.append(q[ok])
 return v,np.vstack(quads)
new=list(prior[:7]);details=[]
# Feasibility grid at half-pixel; output geometry on a one-pixel grid after anti-alias filtering.
X=1270+(np.arange(260)+.5)/2;Y=400+(np.arange(140)+.5)/2;Z=1348+(np.arange(168)+.5)/2
x,y,z=np.meshgrid(X,Y,Z,indexing='ij',sparse=True);axes=np.array([X[0],Y[0],Z[0]])
for sg in [-1,1]:
 ids,fp=view(prior[:7],sg,0,2,True);sid,sp=view(prior[:7],sg,1,2,True);df=z-fp[:,:,2].T[:,:,None];ds=x-sp[:,:,0][None,:,:]
 mf=map_coordinates(dist[sg,0],np.meshgrid(Y-400-.5,X-1270-.5,indexing='ij'),order=1).T[:,:,None];ms=map_coordinates(dist[sg,1],np.meshgrid(Y-400-.5,Z-1348-.5,indexing='ij'),order=1)[None,:,:];m0=mf[:,:,0].T>0;m1=ms[0]>0
 skinf=(ids<3)&(ids>=0);skins=(sid<3)&(sid>=0);near=np.minimum(np.where(skinf.T[:,:,None],abs(df),1e6),np.where(skins[None,:,:],abs(ds),1e6));good=(np.maximum(mf,-df-.05)>0)&(np.maximum(ms,-ds-.05)>0)&((df>.12)|(ds>.12));feas=[]
 for limit in [1,2,4,8,16,100]:
  sel=good&(near<limit);fv=np.any(sel&(df>.12),axis=2).T;sv=np.any(sel&(ds>.12),axis=0);feas.append(dict(ray_relief_px=limit,front_coverage=float((fv&m0).sum()/m0.sum()),side_coverage=float((sv&m1).sum()/m1.sum())))
 # Allow some intentional root embedding; do not replace skin. The long descending line remains pigment.
 valid=good&(near<4)&(df>=-.25)&~((~skinf.T[:,:,None])&(df<.2))&~((~skins[None,:,:])&(ds<.2))&(y<435.5)
 L,n=label(valid);cnt=np.bincount(L.ravel());cnt[0]=0;solid=L==cnt.argmax();field=gaussian_filter(solid.astype(np.float32),1.2)[::2,::2,::2]-.4;field[[0,-1],:,:]=-1;field[:,[0,-1],:]=-1;field[:,:,[0,-1]]=-1
 p,Q=nets(field);p=p+axes;v=unproject(p,sg);f=np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]]);vol=np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6
 if vol<0:f=f[:,[0,2,1]];Q=Q[:,::-1]
 no=np.zeros_like(v);a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for j in range(3):np.add.at(no,f[:,j],a)
 uv=np.c_[(p[:,0]-1270)/130,(p[:,1]-400)/70];mat=prior[7 if sg<0 else 8][2];new.append((v,f,mat,uv,unit(no)));details.append(dict(sign=sg,feasibility=feas,components_before_smoothing=int(n),largest_voxels=int(solid.sum()),vertices=len(v),quads=len(Q),quad_indices=Q.tolist(),volume=abs(float(vol)),bounds_projected=[p.min(0).tolist(),p.max(0).tolist()]));print('NET',sg,len(v),len(Q),feas,flush=True)
n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf)
def add(a,typ):
 a=np.ascontiguousarray(a,dtype='<u4' if typ=='SCALAR' else '<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34963 if typ=='SCALAR' else 34962));ai=len(h['accessors']);d=dict(bufferView=vi,componentType=5125 if typ=='SCALAR' else 5126,count=len(a),type=typ)
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 h['accessors'].append(d);return ai
for i in [7,8]:
 v,f,m,uv,no=new[i];pr=h['meshes'][i]['primitives'][0];pr['attributes']=dict(POSITION=add(v,'VEC3'),NORMAL=add(no,'VEC3'),TEXCOORD_0=add(uv,'VEC2'));pr['indices']=add(f.ravel(),'SCALAR');h['meshes'][i]['extras']={'quad_indices':details[i-7].pop('quad_indices'),'design':'independent closed visual envelope diagnostic'}
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;(out/'diagnostic.glb').write_bytes(rr);re,tx,gg=load(out/'diagnostic.glb');assert all(all(np.array_equal(a[k],b[k]) for k in [0,1,3,4]) for a,b in zip(prior[:7],re[:7]));print('SAVED',sha(rr),flush=True)
metrics=[]
for sg in [-1,1]:
 for side in [0,1]:
  mm=mask[sg,side]
  for model,ps in [('before',prior),('after',re)]:
   ids,rgb=view(ps,sg,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);metrics.append(dict(sign=sg,profile=bool(side),model=model,dark_iou=float((dark&mm).sum()/max(1,(dark|mm).sum())),dark_extra=int((dark&~mm).sum()),dark_missing=int((~dark&mm).sum()),white=int(np.isin(ids,[3,5]).sum()),iris=int(np.isin(ids,[4,6]).sum())))
print('METRICS',metrics,flush=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,22);small=ImageFont.truetype(font,17);canvas=Image.new('RGB',(1500,1230),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,15),'STAGE 01 | Independent 3D silhouette envelope',font=ImageFont.truetype(bold,30),fill='#14283b');dr.text((20,57),'Two-view visibility constraints, closed quad surface nets; unchanged skin, eyes and pigment.',font=small,fill='#34485a')
for col,lab in enumerate(['Original reference','Previous diagnostic','3D envelope','Lash geometry only']):dr.text((20+370*col,96),lab,font=head,fill='#14283b')
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 yy=140+k*260;dr.text((20,yy),('PROFILE' if side else 'FRONT')+(' | mirrored negative side' if sg<0 else ' | positive side'),font=small,fill='#34485a');ids,rgb=view(re,sg,side,4);part=rgb.copy();part[ids<7]=[230,218,211];ims=[Image.fromarray(refs[sg,side]),Image.fromarray(view(prior,sg,side,4)[1]),Image.fromarray(rgb),Image.fromarray(part)]
 for col,im in enumerate(ims):
  fac=min(350/im.width,218/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+370*col+(350-im.width)//2,yy+28))
dr.text((20,1200),'UNAPPROVED | Static diagnostic; attachment, morph and UE5 not validated.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
ss=(scripts/'curvature_stage01.py').read_text();exec(ss[ss.index('from shapely.strtree import STRtree\n@njit'):ss.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in [7,8]:
 v,f,*_=re[i];A=v[f];lo=A.min((0,1));hi=A.max((0,1));e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);cross=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]);d=dict(part=i,open_edges=int((cnt==1).sum()),nonmanifold=int((cnt>2).sum()),degenerate=int((np.linalg.norm(cross,axis=1)<1e-12).sum()),base=[])
 for j in range(7):
  v0,f0,*_=re[j];B=v0[f0];B=B[np.all(B.max(1)>=lo-1e-8,axis=1)&np.all(B.min(1)<=hi+1e-8,axis=1)];d['base'].append(dict(part=j,**audit(A,B)))
 d['self']=audit(A,A,True);contacts.append(d);print('CONTACT',d,flush=True)
report=dict(status='unapproved volumetric diagnostic',source_sha256=sha((root/'model.glb').read_bytes()),input_sha256=sha(raw),output_sha256=sha(rr),preserved_base_geometry=True,original_buffer_prefix_exact=rr[28+struct.unpack_from('<I',rr,12)[0]:][:len(buf)]==buf,details=details,metrics=metrics,contacts=contacts,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Envelope feasibility is a voxel approximation with approximate original registration and masks; ray clearance is not shortest surface distance.','Same pigment as prior; only independent lash geometry replaced.','No proof of root-only contact; no rig/morph/UE5/full sweep.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
