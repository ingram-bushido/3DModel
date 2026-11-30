import sys,ast
from pathlib import Path
p=Path('/mnt/data/stage01/scripts/refine_lash_stage01.py');src=p.read_text();sys.argv=[str(p),'/mnt/data','/mnt/data/stage01/working/diagnostic.glb','/tmp/lash_new/out'];__file__=str(p);exec(src[:src.index('# high-confidence')]);
rr=(out/'diagnostic.glb').read_bytes();nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);oldbin=binbuf;binbuf=rr[28+nn:];candidate=loadparts();newtex={m:texture(m) for m in set(p[2] for p in candidate)};assert binbuf[:len(oldbin)]==oldbin;assert all(all(np.array_equal(x[i],y[i]) for i in [0,1,3,4]) for x,y in zip(prior[:7],candidate[:7]));exec(ts[ts.index('@njit\ndef raster('):ts.index('def render(parts,ang')]);
# Crop the projection before rasterization, which is equivalent for pixels in the crop.
def cropview(ps,tex,ang,crop,size=1600,solid=False):
 t=np.deg2rad(ang);c,s=np.cos(t),np.sin(t);x0,y0,x1,y1=[round(x*size/960) for x in crop];z=np.full((y1-y0,x1-x0),-1e9);ids=np.full(z.shape,-1,np.int16);rgb=np.full((*z.shape,3),245,np.uint8);sc=6000*size/960
 for i,(v,f,m,uv,no) in enumerate(ps):
  q=np.c_[(v[:,1]*c-v[:,0]*s)*sc+size/2-x0,(.425-v[:,2])*sc+size/2-y0,v[:,0]*c+v[:,1]*s];a=q[f];keep=(a[:,:,0].max(1)>=0)&(a[:,:,0].min(1)<z.shape[1])&(a[:,:,1].max(1)>=0)&(a[:,:,1].min(1)<z.shape[0]);tt=tex[m] if not solid else np.array([[[224,174,155] if i<3 else [246,246,245] if i in [3,5] else [69,142,189] if i in [4,6] else [44,14,12]]],np.uint8);raster(q,f[keep],uv,no,tt,g['materials'][m].get('doubleSided',False),z,rgb,ids,i,False,np.array([1.,0,0]))
 return rgb,ids
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';im=Image.new('RGB',(1440,1250),(246,247,249));d=ImageDraw.Draw(im);title=ImageFont.truetype(bold,29);head=ImageFont.truetype(bold,18);small=ImageFont.truetype(font,16);d.text((20,15),'STAGE 01 | Independent lash / sharper liner diagnostic',font=title,fill='#14283b');d.text((20,54),'Reference / previous / refined / separate geometry. CPU base-color, not UE5.',font=small,fill='#34485a')
for i,label in enumerate(['Reference','Previous','Refined','Separate geometry']):d.text((20+355*i,92),label,font=head,fill='#14283b')
raws=[Image.open(root/p).convert('RGB').resize((1520,round(3360*1520/2496)),Image.Resampling.LANCZOS) for p in ['ph3_00078_.png','ph3_00084_.png','ph3_00084_1.png']];sz=1600;z=sz/960
for row,(ang,crop) in enumerate([(0,(185,495,775,675)),(-90,(500,490,710,675)),(90,(250,490,460,675)),(-45,(190,495,790,675)),(45,(170,495,770,675))]):
 y=120+row*220;d.text((20,y),f'VIEW {ang:+d} deg',font=head,fill='#34485a');ref=None
 if ang==0:ref=raws[0].transform((sz,sz),Image.Transform.AFFINE,(1/(scale*z),0,760-480/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==-90:ref=raws[2].transform((sz,sz),Image.Transform.AFFINE,(1/(scale*z),0,-tx/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 elif ang==90:ref=raws[1].transform((sz,sz),Image.Transform.AFFINE,(1/(scale*z),0,1520-(960-tx)/scale,0,1/(scale*z),-ty/scale),Image.Resampling.BICUBIC)
 if ref is not None:ref=ref.crop(tuple(round(x*z) for x in crop))
 for i,a in enumerate([ref,Image.fromarray(cropview(prior,prevtex,ang,crop)[0]),Image.fromarray(cropview(candidate,newtex,ang,crop)[0]),Image.fromarray(cropview(candidate,newtex,ang,crop,solid=True)[0])]):
  if a is None:continue
  fac=min(335/a.width,180/a.height);a=a.resize((round(a.width*fac),round(a.height*fac)),Image.Resampling.LANCZOS);im.paste(a,(20+i*355+(335-a.width)//2,y+28))
d.text((20,1220),'UNAPPROVED | Eye occlusion remains. No rig/morph or engine integration.',font=small,fill='#763b2d');im.save(out/'comparison.png')
log=Path('/tmp/lash_new/log').read_text().splitlines();read=lambda name:ast.literal_eval(next(l[len(name)+1:] for l in log if l.startswith(name+' ')))
report=dict(status='unapproved refinement; pigment improvement only; eye occlusion unresolved',input_sha256=sha(raw),production_sha256=sha(source),output_sha256=sha(rr),base_geometry_exact=True,input_buffer_prefix_exact=True,reference_aperture_method='approximate front and side manual enclosing polygons, neutral/blue color predicate',trim_minimum=[float(l.split()[-1]) for l in log if l.startswith('TRIM ')],pigment=read('PIGMENT'),contacts=read('CONTACT'),native_metrics=read('METRICS'),comparison_sha256=sha((out/'comparison.png').read_bytes()),lash_vertex_max_displacements=[float(np.abs(a[0]-b[0]).max()) for a,b in zip(prior[7:],candidate[7:])],limitations=['Previous diagnostic source, not production model.','48-condition full-image render timed out after native metrics and contact audit; five eye-region crops rendered separately.','Approximate manual registration and high-confidence reference eye mask.','No rig/morph/UE5.'])
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['contacts','native_metrics','pigment']},indent=2))
