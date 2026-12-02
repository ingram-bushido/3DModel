"""Compare fixed registered crop renders produced by build_eye_checkpoint.py."""
import json
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
root=Path(__file__).resolve().parents[1]
scratch=Path(tempfile.gettempdir())/'character-eye-blender'
canvas=Image.new('RGB',(1300,1044),'#20242a')
draw=ImageDraw.Draw(canvas)
metrics={}
def tile(im,x,y,w,h,label):
    draw.text((x,y),label,fill='white',font_size=17)
    canvas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y+28))
for row,(view,src,crop) in enumerate([
    ('EyeFront','ph3_00078_.png',(1270,400,1398,480)),
    ('EyePlus','ph3_00084_1.png',(1348,400,1432,470)),
    ('EyeMinus','ph3_00084_.png',(1348,400,1432,470))]):
    ref=Image.open(root/'reference'/src).convert('RGB')
    if view=='EyeMinus': ref=ImageOps.mirror(ref)
    ref=ref.crop(crop)
    ref=ref.resize((ref.width*4,ref.height*4),Image.Resampling.BICUBIC)
    imgs=[Image.open(scratch/f'{stage}_{view}.png').convert('RGB') for stage in ('before','after')]
    if view=='EyePlus': imgs=[ImageOps.mirror(im) for im in imgs]
    r=np.asarray(ref)[:,:,0]<165
    y,x=np.indices(r.shape)/4
    roi=((x>=12)&(x<23)&(y>=32)&(y<39)) if row==0 else ((x>=60)&(x<68)&(y>=32)&(y<39))
    for stage,im in zip(('before','after'),imgs):
        m=np.asarray(im)[:,:,0]<125
        cols=np.where((r&roi).any(0)&(m&roi).any(0))[0]
        mae=np.mean(abs((r&roi)[:,cols].argmax(0)-(m&roi)[:,cols].argmax(0)))/4 if len(cols) else None
        metrics[view+'_'+stage]=dict(excess_px2=int((m&~r&roi).sum())/16,missing_px2=int((r&~m&roi).sum())/16,upper_edge_mae_px=mae,overlapping_columns_4x=len(cols))
    overlay=np.asarray(ref).copy()
    overlay[m&~r]=[26,169,213]
    overlay[r&~m]=[235,95,82]
    for col,(im,label) in enumerate(zip([ref,*imgs,Image.fromarray(overlay)],['Reference','Before','Edited','Cyan excess / coral missing'])):
        w,h=(320,200) if row==0 else (240,200)
        tile(im,325*col,8+row*236,w,h,view.replace('Eye','')+' | '+label)
wire=Image.open(scratch/'after_EyeFront.png').convert('RGB')
wd=ImageDraw.Draw(wire)
for edge in json.loads((scratch/'wire.json').read_text()): wd.line([tuple(p) for p in edge],fill='#edab48')
for j,(im,label) in enumerate([(Image.open(scratch/'after_EyeOblique.png'),'Oblique | edited'),(Image.open(scratch/'solid_EyeOblique.png'),'Oblique | solid'),(wire,'Front | quad edges'),(wire.crop((40,114,125,161)),'Band junction | enlarged')]):
    tile(im,325*j,722,320,200,label)
draw.text((10,970),'Stage 01    + side    |    Upper lash band and first medial strand',fill='white',font_size=23)
draw.text((10,1008),'Orthographic Blender Workbench  /  profile views normalized to look right  /  dark-color overlay includes adjacent lines',fill='#ced1d7',font_size=16)
canvas.save(root/'working/comparison.png')
(scratch/'metrics.json').write_text(json.dumps(metrics))
print(metrics)
