'''A fixed-root spatial taper test, with side-surface constraints. Static only.
Usage: python temporal_tip_stage01.py INPUT_ROOT CREASE_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys,hashlib,json,struct,copy,io
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,distance_transform_edt,binary_fill_holes
from scipy.optimize import linprog
from scipy.sparse import coo_matrix,csr_matrix,eye,hstack,vstack
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
from numba import njit
import cv2
root,inp,out=map(Path,sys.argv[1:4]);scripts=Path(__file__).parent;out.mkdir(parents=True,exist_ok=True);sha=lambda x:hashlib.sha256(x).hexdigest();raw=inp.read_bytes();assert sha(raw)=='e3cedf8d6fc01b997da94f6c2a574e541c58b50f10cb2a83d086cf48dc1013f7';source=(root/'model.glb').read_bytes();assert sha(source)=='a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da'
s=(scripts/'rebuild_transition_stage01.py').read_text();exec(s[s.index('def load(p):'):s.index('base,tb,gb=load')]);prior,tex,g=load(inp)
s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('sc=1.0165'):s.index('traces=')]);s=(scripts/'texture_stage01.py').read_text();exec(s[s.index('@njit\ndef raster'):s.index('def render(parts,ang')]);s=(scripts/'liner_curve_stage01.py').read_text();exec(s[s.index('@njit\ndef araster'):s.index('def av(sign,side):')]);s=(scripts/'surface_lash_stage01.py').read_text();exec(s[s.index('def view(ps,sg,side'):s.index('# Fit pigment')]);
def bary(t,p):return np.linalg.solve(np.vstack([t[:,:2].T,np.ones(3)]),np.r_[p,1.])
def color_metrics(ps):
 ret=[]
 for sg in [-1,1]:
  for side in [0,1]:
   ids,rgb=view(ps,sg,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);mm=mask[sg,side];ret.append(dict(sign=sg,side=side,iou=float((dark&mm).sum()/max(1,(dark|mm).sum())),extra=int((dark&~mm).sum()),missing=int((mm&~dark).sum()),lash_visible=int((ids==7+int(sg>0)).sum())))
 return ret
before=color_metrics(prior);new=list(prior);fits=[]
# Existing root column x=1376 is fixed. Bend the free tail backwards and up, then constrain lateral depth in the side projection.
for sg,idx in [(-1,7),(1,8)]:
 v,f,m,uv,no=prior[idx];p=project(v,sg);orig=p.reshape(-1,4,3);start=len(orig)-7;tail=orig[start:].copy();N=tail.shape[0]*4;t=np.linspace(0,1,len(tail));w=t*t*(3-2*t);tail[:,:,2]-=5.0*w[:,None];tail[:,:,1]-=3.0*w[:,None];P=tail.reshape(-1,3)[:,[2,1,0]].copy();F=f[np.all(f>=start*4,axis=1)]-start*4
 tt=[];pp=[]
 for a,ff,*_ in prior[:7]+prior[9:]:
  q=project(a,sg)[:,[2,1,0]][ff];k=(q[:,:,0].max(1)>1358)&(q[:,:,0].min(1)<1390)&(q[:,:,1].max(1)>412)&(q[:,:,1].min(1)<432)
  for tr in q[k]:
   poly=Polygon(tr[:,:2]);
   if poly.area>1e-9:tt.append(tr);pp.append(poly)
 tree=STRtree(pp);lo=[];rows=[];cols=[];vals=[];rhs=[]
 for pt in P[:,:2]:
  po=Point(pt);z=[bary(tt[j],pt)@tt[j][:,2] for j in tree.query(po) if pp[j].buffer(1e-7).covers(po)];lo.append(max(z) if z else np.nan)
 lo=np.array(lo);assert np.isfinite(lo).all()
 for ff in F:
  poly=Polygon(P[ff,:2]);
  if poly.area<1e-9:continue
  for j in tree.query(poly):
   inter=poly.intersection(pp[j]);
   if inter.geom_type!='Polygon' or inter.area<1e-10:continue
   for pt in np.asarray(inter.exterior.coords)[:-1]:
    a=bary(P[ff],pt);b=bary(tt[j],pt)@tt[j][:,2];rows.extend([len(rhs)]*3);cols.extend(ff);vals.extend(a);rhs.append(b+.025)
 A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),N)).tocsr();rhs=np.array(rhs);I=eye(N,format='csr');D=csr_matrix(np.diff(np.eye(N).reshape(-1,4,N),n=2,axis=0).reshape(-1,N));M=D.shape[0];J=eye(M,format='csr');Z=lambda a,b:csr_matrix((a,b));tar=np.maximum(lo+.05,P[:,2]);AA=vstack([hstack([-A,Z(len(rhs),N+M)]),hstack([I,-I,Z(N,M)]),hstack([-I,-I,Z(N,M)]),hstack([D,Z(M,N),-J]),hstack([-D,Z(M,N),-J])]);bounds=list(zip(lo+.025,np.maximum(lo+1.0,P[:,2]+.2)));bounds[:4]=[(float(x),float(x)) for x in P[:4,2]];fit=linprog(np.r_[np.zeros(N),np.ones(N),1.4*np.ones(M)],A_ub=AA,b_ub=np.r_[-rhs,tar,-tar,np.zeros(2*M)],bounds=bounds+[(0,None)]*(N+M),method='highs');print('fit',sg,fit.success,fit.message,flush=True)
 if not fit.success:fits.append(dict(sign=sg,success=False,message=fit.message));continue
 P[:,2]=fit.x[:N];q=p.copy();q[start*4:]=P[:,[2,1,0]];vv=unproject(q,sg);vv[:start*4+4]=v[:start*4+4];a=np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,2]]-vv[f[:,0]]);nn=np.zeros_like(vv)
 for j in range(3):np.add.at(nn,f[:,j],a)
 nn=unit(nn);nn[:start*4]=no[:start*4];new[idx]=(vv,f,m,uv,nn);fits.append(dict(sign=sg,success=True,root_fixed=bool(np.array_equal(vv[:start*4+4],v[:start*4+4])),changed_vertices=int(np.any(vv!=v,axis=1).sum()),constraints=len(rhs),max_lateral_shift_px=float(abs(q[:,0]-p[:,0]).max()),max_forward_shift_px=float(abs(q[:,2]-p[:,2]).max()),max_height_shift_px=float(abs(q[:,1]-p[:,1]).max()),max_side_relief_px=float((fit.x[:N]-lo).max()),min_constraint=float((A@fit.x[:N]-rhs).min())))
# Save only successful geometry edits in a static diagnostic; original buffer and all other accessors intact.
n=struct.unpack_from('<I',raw,12)[0];buf=raw[28+n:];h=copy.deepcopy(g);bb=bytearray(buf)
def add(a):
 a=np.ascontiguousarray(a,dtype='<f4');bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(a.tobytes());vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=34962));ai=len(h['accessors']);h['accessors'].append(dict(bufferView=vi,componentType=5126,count=len(a),type='VEC3',min=a.min(0).tolist(),max=a.max(0).tolist()));return ai
for i in [7,8]:
 if np.array_equal(new[i][0],prior[i][0]):continue
 at=h['meshes'][i]['primitives'][0]['attributes'];at['POSITION']=add(new[i][0]);at['NORMAL']=add(new[i][4])
h['buffers'][0]['byteLength']=len(bb);js=json.dumps(h,separators=(',',':')).encode();js+=b' '*((-len(js))%4);bb.extend(b'\0'*((-len(bb))%4));rr=struct.pack('<4sIIII',b'glTF',2,12+8+len(js)+8+len(bb),len(js),0x4e4f534a)+js+struct.pack('<II',len(bb),0x004e4942)+bb;(out/'diagnostic.glb').write_bytes(rr);re,tx,gg=load(out/'diagnostic.glb');assert all(all(np.array_equal(a[k],b[k]) for k in [0,1,3,4]) for i,(a,b) in enumerate(zip(prior,re)) if i not in [7,8]);assert rr[28+len(js):28+len(js)+len(buf)]==buf
assert all(np.array_equal(a[1],b[1]) and np.array_equal(a[3],b[3]) for a,b in zip(prior,re));after=color_metrics(re)
ss=(scripts/'curvature_stage01.py').read_text();exec(ss[ss.index('from shapely.strtree import STRtree\n@njit'):ss.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in [7,8]:
 v,f,*_=re[i];A=v[f];lo=A.min((0,1));hi=A.max((0,1));e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,cnt=np.unique(e,axis=0,return_counts=True);contacts.append(dict(part=i,self=audit(A,A,True),nonmanifold=int((cnt>2).sum()),degenerate=int((np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)<1e-12).sum())))
 for j in range(len(re)):
  if j==i:continue
  v0,f0,*_=re[j];B=v0[f0];B=B[np.all(B.max(1)>=lo-1e-8,axis=1)&np.all(B.min(1)<=hi+1e-8,axis=1)];contacts.append(dict(part=i,other=j,**audit(A,B)))
cs=(scripts/'cel_liner_stage01.py').read_text();exec(cs[cs.index('def angular(ps,sg,angle,tt,zoom=3):'):cs.index('angles=[0,15,30,45,60,75,90]')]);sweep=[]
for sg in [-1,1]:
 for ang in range(0,91,15):
  i0,_=angular(prior,sg,ang,tex,2);i1,_=angular(re,sg,ang,tx,2);sweep.append(dict(sign=sg,angle=ang,eye_mask_difference=int((np.isin(i0,[3,4,5,6])!=np.isin(i1,[3,4,5,6])).sum()),closed_background=int((binary_fill_holes(i1>=0)&(i1<0)).sum())))
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';head=ImageFont.truetype(bold,19);small=ImageFont.truetype(font,16);canvas=Image.new('RGB',(1480,1250),'#f6f7f9');dr=ImageDraw.Draw(canvas);dr.text((20,15),'STAGE 01 | Fixed-root spatial temporal tip test',font=ImageFont.truetype(bold,28),fill='#14283b');dr.text((20,55),'Tail bent in depth and height; side visibility constrained. Unapproved CPU static test.',font=small,fill='#34485a')
for col,t in enumerate(['Reference','Before','Bent tip trial','Tip geometry only']):dr.text((20+365*col,91),t,font=head,fill='#14283b')
for k,(sg,side) in enumerate([(-1,0),(1,0),(-1,1),(1,1)]):
 y=125+k*270;dr.text((20,y),('PROFILE' if side else 'FRONT')+f' | eye {sg:+d}',font=small,fill='#34485a')
 for j,a in enumerate([refs[sg,side],view(prior,sg,side,4)[1],view(re,sg,side,4)[1],view(re[7:9],sg,side,4)[1]]):
  im=Image.fromarray(a);fac=min(345/im.width,225/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(20+365*j+(345-im.width)//2,y+25))
dr.text((20,1220),'UNAPPROVED | No production, motion or UE5 validation.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='unapproved static tip trial',source_sha256=sha(source),input_sha256=sha(raw),output_sha256=sha(rr),fits=fits,before=before,after=after,contacts=contacts,sweep=sweep,nonlash_arrays_exact=True,all_faces_uv_exact=True,original_buffer_prefix_exact=True,comparison_sha256=sha((out/'comparison.png').read_bytes()),script_sha256=sha(Path(__file__).read_bytes()),limitations=['Only tail geometry edited; prior pigment remains.','Side constraint is not complete visual matching.','Static CPU; no production skin or morph integration.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',fits,before,after,flush=True)
