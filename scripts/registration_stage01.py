'''Independent non-eye head silhouette registration audit. No geometry change.
Usage: python registration_stage01.py INPUT_ROOT INDEPENDENT_GLB JOINT_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys
args=sys.argv[:];p=Path(__file__).with_name('joint_lash_stage01.py');s=p.read_text();sys.argv=[str(p),args[1],args[2],args[4]];exec(compile(s[:s.index('# Instead of a one-view')],str(p),'exec'));sys.argv=args
from scipy.optimize import least_squares
from scipy.ndimage import binary_fill_holes
rr=Path(args[3]).read_bytes();assert sha(rr)=='762ed184ce267ef7fc2ebeaa9eed07c4c46416120ecc94b064f169a34a5558fa';jointsha=sha(rr);nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);binbuf=rr[28+nn:];prior=loadparts();prevtex={m:texture(m) for m in set(p[2] for p in prior)}
# Outer extent of actual projected mesh at each row. Do not use eye-region rows.
v,f,*_=prior[0];edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);rows=np.arange(110,680,dtype=float)+.5;cx=1248.;cy=400.;results=[];preview=[]
views=[('Front','ph3_00078_.png',1,False),('Right profile','ph3_00084_1.png',1,True),('Left profile (mirrored)','ph3_00084_.png',-1,True)]
for label,name,sg,side in views:
 img=Image.open(root/name).convert('RGB');img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if sg<0 else img;a=np.asarray(img);af=a.astype(np.int16);mask=(af.max(2)-af.min(2)>15)|(af.min(2)<215);n,l,st,c=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8);mask=binary_fill_holes(l==1+np.argmax(st[1:,4]));q=rawcoords(v,sg);q=q[:,[2,1,0]] if side else q;A=q[edges[:,0],:2];B=q[edges[:,1],:2];lo=[];hi=[]
 for y in rows:
  ok=(np.minimum(A[:,1],B[:,1])<=y)&(np.maximum(A[:,1],B[:,1])>y);a0=A[ok];b0=B[ok];x=a0[:,0]+(b0[:,0]-a0[:,0])*(y-a0[:,1])/(b0[:,1]-a0[:,1]);lo.append(x.min() if len(x) else np.nan);hi.append(x.max() if len(x) else np.nan)
 lo=np.array(lo);hi=np.array(hi);good=np.isfinite(lo+hi)
 def target(y):
  t=[]
  for yy in y:
   x=np.where(mask[int(yy)])[0];t.append([x.min()+.5,x.max()+.5] if len(x) else [np.nan,np.nan])
  t=np.array(t);ok=np.isfinite(t).all(1);return y[ok],t[ok]
 def predict(x,y):
  sc,dx,dy=x;yy=(y-cy-dy)/sc+cy;return np.c_[np.interp(yy,rows[good],lo[good]),np.interp(yy,rows[good],hi[good])]*sc+(1-sc)*cx+dx
 train,t=target(np.r_[np.arange(190,385,5),np.arange(490,585,5)].astype(float)+.5);test,te=target(np.r_[np.arange(192,385,5),np.arange(492,585,5)].astype(float)+.5)
 fit=least_squares(lambda x:(predict(x,train)-t).ravel(),[1,0,0],bounds=([.90,-60,-50],[1.10,60,50]),loss='soft_l1',f_scale=3.)
 def err(y,t):
  a=predict([1,0,0],y);b=predict(fit.x,y);return dict(count=int(t.size),mae_before=float(abs(a-t).mean()),mae_after=float(abs(b-t).mean()),median_before=float(np.median(abs(a-t))),median_after=float(np.median(abs(b-t))),max_before=float(abs(a-t).max()),max_after=float(abs(b-t).max()))
 rec=dict(view=label,reference=name,reference_sha256=sha((root/name).read_bytes()),transform=fit.x.tolist(),fit_success=bool(fit.success),training=err(train,t),holdout=err(test,te),fit_rows=train.tolist(),holdout_rows=test.tolist(),reference_fit_extents=t.tolist(),reference_holdout_extents=te.tolist(),old_holdout_extents=predict([1,0,0],test).tolist(),new_holdout_extents=predict(fit.x,test).tolist());results.append(rec);print(label,rec['transform'],rec['training'],rec['holdout'],flush=True)
 # Both transforms use the same serialized 3D mesh, no movement in model coordinates.
 def render_native(box,sign=sg,parameters=(1,0,0)):
  sc,dx,dy=parameters;shape=(box[3]-box[1],box[2]-box[0]);z=np.full(shape,-1e9);ids=np.full(shape,-1,np.int16);rgb=np.full((*shape,3),245,np.uint8)
  if not side and sign<0:dx=-dx
  for i,(v,f,m,uv,no) in enumerate(prior):
   q=rawcoords(v,sign);q=q[:,[2,1,0]] if side else q;q[:,:2]=q[:,:2]*sc+(1-sc)*np.array([cx,cy])+np.array([dx,dy]);q[:,:2]-=box[:2];a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<shape[1])&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<shape[0]);raster(q,f[keep],uv,no,prevtex[m],True,z,rgb,ids,i,False,np.array([1.,0,0]))
  return ids,rgb
 eye_stats=[]
 for sign in ([sg] if side else [-1,1]):
  j=int(sign>0);box=side_box if side else front_box;ref=([sm,slm] if side else [flm,fm])[j];eye=(side_eye if side else front_eye)[j]
  for tag,par in [('old',[1,0,0]),('head_fit',fit.x)]:
   ids,rgb=render_native(box,sign,par);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);ey=np.isin(ids,[3,4,5,6]);yy,xx=np.where(ey);eye_stats.append(dict(sign=sign,registration=tag,dark_iou=float((dark&ref).sum()/max(1,(dark|ref).sum())),eye_overlap=int((eye&ey).sum()),ref_eye_pixels=int(eye.sum()),lash_over_eye=int((eye&(ids>=7)).sum()),eye_bbox=[int(xx.min()+box[0]),int(yy.min()+box[1]),int(xx.max()+box[0]),int(yy.max()+box[1])] if len(xx) else None))
 rec['eye_diagnostic']=eye_stats
 # Visualize eye crops and holdout silhouette on same reference, without changing 3D.
 box=(1055,390,1440,490) if not side else (1335,390,1440,490);r0=img.crop(box);_,a0=render_native(box,sg,[1,0,0]);_,a1=render_native(box,sg,fit.x)
 headbox=(1020,145,1490,620) if not side else (1040,145,1470,620);overlay=img.crop(headbox);d=ImageDraw.Draw(overlay);yy=np.r_[train,test];yy=np.sort(yy)
 for par,col in [([1,0,0],(203,91,60)),(fit.x,(37,130,155))]:
  coords=predict(par,yy)
  for colidx in range(2):
   for y,x in zip(yy,coords[:,colidx]):d.ellipse((x-headbox[0]-1.8,y-headbox[1]-1.8,x-headbox[0]+1.8,y-headbox[1]+1.8),fill=col)
 preview.append((label,r0,Image.fromarray(a0),Image.fromarray(a1),overlay))
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';title=ImageFont.truetype(bold,29);head=ImageFont.truetype(bold,18);small=ImageFont.truetype(font,16);canvas=Image.new('RGB',(1500,1060),(246,247,249));d=ImageDraw.Draw(canvas);d.text((22,16),'STAGE 01 | Non-eye registration audit',font=title,fill='#14283b');d.text((22,58),'Identical serialized mesh; no geometry changes. Fit using head outline only; eye rows excluded.',font=small,fill='#34485a');
for j,t in enumerate(['Original reference','Old registration','Head-outline fit','Non-eye contour samples']):d.text((22+j*375,100),t,font=head,fill='#14283b')
for i,(label,*ims) in enumerate(preview):
 y=135+i*295;d.text((22,y),label,font=head,fill='#14283b');
 for j,im in enumerate(ims):
  fac=min(350/im.width,240/im.height);im=im.resize((round(im.width*fac),round(im.height*fac)),Image.Resampling.LANCZOS);canvas.paste(im,(22+j*375+(350-im.width)//2,y+30+(240-im.height)//2))
 d.text((22,y+275),f"Holdout contour MAE: {results[i]['holdout']['mae_before']:.2f} -> {results[i]['holdout']['mae_after']:.2f} native px",font=small,fill='#34485a')
d.text((22,1034),'Orange: old mesh contour. Blue: fitted mesh contour. Eye appearance not approved; camera not calibrated.',font=small,fill='#763b2d');canvas.save(out/'comparison.png')
report=dict(status='registration audit, geometry unchanged, not approved',production_sha256=sha(source),diagnostic_sha256=jointsha,views=results,comparison_sha256=sha((out/'comparison.png').read_bytes()),method='Robust isotropic scale + 2-D translation fit of actual head mesh outer extents to reference foreground scanline endpoints. Train rows 190..384,490..584 every 5 px. Held-out rows offset by 2 px. No eye pixels used for fit.',limitations=['Reference silhouette color threshold and robust fit are approximate; not camera calibration or exact correspondence. Held-out rows are from same views.','Model may differ in head proportions; non-eye silhouette fit does not prove original camera or true 3-D eye landmarks.','Front and side fits independent; vertical difference remains.','Two-sided CPU base-color diagnostic. No mesh modification, dynamic or UE5.']);(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['comparison_sha256'],flush=True)
