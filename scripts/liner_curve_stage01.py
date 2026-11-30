'''Continuous rim-relative liner, fit on actual visible skin in front/profile. Static diagnostic only.
Usage: python liner_curve_stage01.py INPUT_ROOT INDEPENDENT_GLB JOINT_GLB OUTPUT_DIR
'''
import sys
from pathlib import Path
args=sys.argv[:];p=Path(__file__).with_name('joint_lash_stage01.py');s=p.read_text();sys.argv=[str(p),args[1],args[2],args[4]];exec(compile(s[:s.index('# Instead of a one-view')],str(p),'exec'));sys.argv=args
rr=Path(args[3]).read_bytes();assert sha(rr)=='762ed184ce267ef7fc2ebeaa9eed07c4c46416120ecc94b064f169a34a5558fa';jointsha=sha(rr);nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);binbuf=rr[28+nn:];bb=bytearray(binbuf);prior=loadparts();prevtex={m:texture(m) for m in set(p[2] for p in prior)};h=copy.deepcopy(g)
from scipy.special import expit
from scipy.optimize import minimize
from scipy.interpolate import CubicSpline
attrs={}
for i in [1,2]:
 v=rawcoords(prior[i][0],-1 if i==1 else 1);r=v[:560].reshape(7,80,3);dist=np.r_[np.zeros((1,80)),np.cumsum(np.linalg.norm(np.diff(r,axis=0),axis=2),axis=0)];a=np.arange(80)*2*np.pi/80;att=np.zeros((len(v),3));att[:560]=np.c_[np.tile(np.cos(a),7),np.tile(np.sin(a),7),dist.ravel()];att[560:,2]=100;attrs[i]=att
@njit
def araster(q,f,att,z,ids,vals,idx):
 H,W=z.shape
 for t in f:
  a,b,c=t;A,B,C=q[a],q[b],q[c];d=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1]);
  if abs(d)<1e-10:continue
  for y in range(max(0,int(np.floor(min(A[1],B[1],C[1])))),min(H-1,int(np.ceil(max(A[1],B[1],C[1]))))+1):
   for x in range(max(0,int(np.floor(min(A[0],B[0],C[0])))),min(W-1,int(np.ceil(max(A[0],B[0],C[0]))))+1):
    u=((B[1]-C[1])*(x+.5-C[0])+(C[0]-B[0])*(y+.5-C[1]))/d;v=((C[1]-A[1])*(x+.5-C[0])+(A[0]-C[0])*(y+.5-C[1]))/d;w=1-u-v
    if min(u,v,w)<-1e-7:continue
    zz=u*A[2]+v*B[2]+w*C[2]
    if zz<=z[y,x]:continue
    z[y,x]=zz;ids[y,x]=idx;vals[y,x]=u*att[a]+v*att[b]+w*att[c]
def av(sign,side):
 box=side_box if side else front_box;shape=(box[3]-box[1],box[2]-box[0]);z=np.full(shape,-1e9);ids=np.full(shape,-1,np.int16);val=np.zeros((*shape,3))
 for i,(v,f,m,uv,no) in enumerate(prior):
  q=rawcoords(v,sign);q=q[:,[2,1,0]] if side else q;q[:,:2]-=box[:2];a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<shape[1])&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<shape[0]);araster(q,f[keep],attrs.get(i,np.zeros((len(v),3))),z,ids,val,i)
 return ids,val
K=20;basis=CubicSpline(np.arange(K+1)*80/K,np.vstack([np.eye(K),np.eye(K)[0]]),bc_type='periodic',axis=0)
X=[];D=[];Y=[];weights=[]
for sign in [-1,1]:
 for side in [False,True]:
  ids,val=av(sign,side);mask=([sm,slm] if side else [flm,fm])[int(sign>0)];ok=(ids==1+int(sign>0))&(val[:,:,2]<30)&(np.linalg.norm(val[:,:,:2],axis=2)>.9);v=val[ok];j=np.mod(np.arctan2(v[:,1],v[:,0]),2*np.pi)*80/(2*np.pi);X.append(basis(j));D.append(v[:,2]);Y.append(mask[ok].astype(float));weights.append(np.full(len(j),1.0 if side else .65))
X=np.concatenate(X);D=np.concatenate(D);Y=np.concatenate(Y);wt=np.concatenate(weights);L=np.eye(K)*2-np.roll(np.eye(K),1,axis=1)-np.roll(np.eye(K),-1,axis=1);priorw=np.array([1,2,3,4,5,6,6,5,6,9,8,5,2,.5,.4,.4,.4,.4,.6,.8]);
def loss(w):
 z=(X@w-D)/.65;reg=L@w;return np.sum(wt*(np.logaddexp(0,z)-Y*z))+3*np.sum(reg**2)+.15*np.sum((w-priorw)**2),X.T@(wt*(expit(z)-Y)/.65)+6*L.T@reg+.3*(w-priorw)
fit=minimize(loss,priorw,jac=True,method='L-BFGS-B',bounds=[(0.,18.)]*K,options={'maxiter':200,'ftol':1e-12});w=fit.x;print('FIT',fit.success,w.tolist(),flush=True)
# Use actual UV triangles and protect texels shared with unrelated faces.
# Rasterize two sets independently and remove overlapping texels from edit region.
stats=[];newtex=prevtex.copy()
for i in range(3):
 v,f,m,uv,no=prior[i];q=rawcoords(v);q[:,0]=(abs(v[:,1])*6000/scale+760)*k;z=q[f];local=(z[:,:,0].max(1)>=1270)&(z[:,:,0].min(1)<=1400)&(z[:,:,1].max(1)>=410)&(z[:,:,1].min(1)<=470)
 base=old_textures[[20,31,32][i]];base=cv2.resize(base,(base.shape[1]*3,base.shape[0]*3),interpolation=cv2.INTER_CUBIC) if i else base.copy();H,W=base.shape[:2];q=np.c_[uv*np.array([W,H]),np.zeros(len(uv))];att=attrs.get(i,np.zeros((len(v),3)));ids=np.full((H,W),-1,np.int16);val=np.zeros((H,W,3),np.float32);z=np.full((H,W),-1.,np.float32);araster(q,f[local],att,z,ids,val,1);cov=ids==1;ids.fill(-1);z.fill(-1);araster(q,f[~local],att,z,ids,val,2);other=ids==2;allowed=cov&~other
 r,c,b=base.transpose(2,0,1).astype(float);dark=(r<155)&(c<95)&(b<95)&(r>b*1.12);clear=(cv2.dilate((dark&allowed).astype(np.uint8),np.ones((7 if i else 3,7 if i else 3),np.uint8))>0)&allowed;clean=cv2.inpaint(base,clear.astype(np.uint8),8 if i else 5,cv2.INPAINT_TELEA);clean[~allowed]=base[~allowed];paint=clean.copy()
 if i:
  valid=allowed&(np.linalg.norm(val[:,:,:2],axis=2)>.9)&(val[:,:,2]<30);qq=val[valid];j=np.mod(np.arctan2(qq[:,1],qq[:,0]),2*np.pi)*80/(2*np.pi);width=np.maximum(0,basis(j)@w);alpha=np.clip(.5+(width-qq[:,2])/.65,0,1);paint[valid]=np.uint8(np.round(clean[valid]*(1-alpha[:,None])+np.array([44,14,12])*alpha[:,None]))
 stream=io.BytesIO();Image.fromarray(paint).save(stream,format='PNG');data=stream.getvalue();bb.extend(b'\0'*((-len(bb))%4));o=len(bb);bb.extend(data);vi=len(h['bufferViews']);h['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(data)));ii=len(h['images']);h['images'].append(dict(bufferView=vi,mimeType='image/png',name=f'RimCurve_{i}'));ti=len(h['textures']);h['textures'].append(dict(source=ii));h['materials'][m]['pbrMetallicRoughness']['baseColorTexture']['index']=ti;newtex[m]=paint;stats.append(dict(part=i,changed=int(np.any(paint!=base,axis=2).sum()),cleared=int(clear.sum()),nonlocal_changed=int(np.any(paint[~allowed]!=base[~allowed],axis=1).sum()),uv_conflicts=int((cov&other).sum())))
 print('BAKE',stats[-1],flush=True)
bb.extend(b'\0'*((-len(bb))%4));h['buffers'][0]['byteLength']=len(bb);jj=json.dumps(h,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);rr=struct.pack('<4sII I4s',b'glTF',2,12+8+len(jj)+8+len(bb),len(jj),b'JSON')+jj+struct.pack('<I4s',len(bb),b'BIN\0')+bb
(out/'diagnostic.glb').write_bytes(rr);rr=(out/'diagnostic.glb').read_bytes();nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);oldbin=binbuf;binbuf=rr[28+nn:];assert binbuf[:len(oldbin)]==oldbin;candidate=loadparts();assert all(all(np.array_equal(x[i],y[i]) for i in [0,1,3,4]) for x,y in zip(prior,candidate));newtex={m:texture(m) for m in set(p[2] for p in candidate)}
metrics=[]
for sign in [-1,1]:
 for side in [False,True]:
  mask=([sm,slm] if side else [flm,fm])[int(sign>0)];eye=(side_eye if side else front_eye)[int(sign>0)]
  for label,ps,tex in [('before',prior,prevtex),('after',candidate,newtex)]:
   ids,rgb=native(ps,tex,sign,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);metrics.append(dict(sign=sign,side=side,mesh=label,eye_overlap=int((eye&np.isin(ids,[3,4,5,6])).sum()),lash_over_eye=int((eye&(ids>=7)).sum()),dark_iou=float((dark&mask).sum()/max(1,(dark|mask).sum()))))
print('METRICS',metrics,flush=True)
rendersrc=(scripts/'refine_lash_render.py').read_text();exec(rendersrc[rendersrc.index('def cropview'):rendersrc.index("font='/usr/share/fonts")]);rrs=rendersrc[rendersrc.index("font='/usr/share/fonts"):rendersrc.index('log=Path(')];rrs=rrs.replace('Independent lash / sharper liner diagnostic','Continuous rim-relative liner').replace('UNAPPROVED | Eye occlusion remains. No rig/morph or engine integration.','UNAPPROVED | Geometry unchanged. No rig/morph or engine integration.');exec(rrs)
report=dict(status='unapproved rim-relative continuous curve diagnostic',input_sha256=jointsha,output_sha256=sha(rr),source_sha256=sha(source),geometry_all_parts_exact=True,original_buffer_prefix_exact=True,fit_success=bool(fit.success),width_controls=w.tolist(),native_metrics=metrics,texture_stats=stats,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Approximate registration; fitted 20 periodic width controls, same original images and separate lash geometry.','No geometry changes; no new intersection audit performed; no dynamic/UE5 check.','Surface liner curve only, not final texture; no independent validation set.']);(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['output_sha256'],flush=True)
