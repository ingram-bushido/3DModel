"""Measure Blender ID passes against the pinned native-pixel reference tracings."""
import json,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps,ImageDraw
from scipy.ndimage import binary_erosion,distance_transform_edt
root=Path(__file__).resolve().parents[1]
tmp=Path(tempfile.gettempdir())/'eye-stage01-dec03'
labels=json.loads((root/'working/report.json').read_text(encoding='utf8'))['latest_exclusive_source_design']['source_polygons']
def oriented(im,view):
    return ImageOps.mirror(im) if view in ('EyePlus','FrontMinus') else im
def read(name,view):
    return oriented(Image.open(tmp/(name+'_'+view+'.png')),view)
def masks(im,s):
    a=np.asarray(im.convert('RGBA'));r,g,b=(a[:,:,i] for i in range(3))
    visible=a[:,:,3]>127
    if s==1:iris=(r>180)&(g<80)&(b<80);white=(g>180)&(r<80)&(b<80);lash=(b>180)&(r<80)&(g<80)
    else:iris=(r>180)&(g>180)&(b<80);white=(r>195)&(g>195)&(b>195);lash=(b>180)&(g>180)&(r<80)
    # Anti-aliased red/green transition samples belong to the eye opening.
    # Otherwise their unclassified interior boundary contaminates contour MAE.
    opening=iris|white
    if s==1:
        opening|=(b<95)&(r.astype(float)+g>205)&((r<178)|(g<178))
        iris=opening&(r>g)
    else:
        opening|=(r>180)&(g>180)
        iris=opening&(b<180)
    return {k:m&visible for k,m in [('iris',iris),('opening',opening),('belt',lash)]}
def compare(a,b):
    ea=a^binary_erosion(a);eb=b^binary_erosion(b)
    err=np.r_[distance_transform_edt(~ea)[eb],distance_transform_edt(~eb)[ea]]/4
    return dict(contour_mae_px=round(float(err.mean()),3),p95_px=round(float(np.percentile(err,95)),3),missing_px2=int((a&~b).sum())/16,excess_px2=int((~a&b).sum())/16)
def draw_trace(size,polys):
    img=Image.new('1',size)
    draw=ImageDraw.Draw(img)
    for poly in polys:draw.polygon([(4*x,4*y) for x,y in poly],fill=1)
    return np.asarray(img)
results={}
board=Image.new('RGB',(1424,1540),'#20252b')
draw=ImageDraw.Draw(board)
def tile(im,x,y,w,h,title):
    draw.text((x,y),title,fill='white',font_size=17)
    im.thumbnail((w,h),Image.Resampling.LANCZOS)
    board.paste(im,(x,y+27))
for row,(view,s,side) in enumerate([('EyeFront',1,0),('FrontMinus',-1,0),('EyePlus',1,1),('EyeMinus',-1,1)]):
    src='ph3_00078_.png' if not side else ('ph3_00084_1.png' if s==1 else 'ph3_00084_.png')
    ref=Image.open(root/'reference'/src).convert('RGB')
    if s==-1:ref=ImageOps.mirror(ref)
    ref=ref.crop((1348,400,1432,470) if side else (1270,400,1398,480))
    ref=ref.resize((ref.width*4,ref.height*4))
    label=labels[str((s,side))]
    expected={k:draw_trace(ref.size,[label[k]]+(label['strands'] if k=='belt' else [])) for k in ['opening','iris','belt']}
    result={}
    for stage in ['before','final']:
        im=read(stage+'_id',view)
        shapes=masks(im,s)
        result[stage]={k:compare(v,shapes[k]) for k,v in expected.items()}
        result[stage]['background_px_in_reference_opening']=int(((np.asarray(im)[:,:,3]<128)&expected['opening']).sum())/16
    results[view]=result
    overlay=ref.copy()
    pixels=np.array(overlay)
    for k,col in [('belt',[255,153,41]),('opening',[65,220,144]),('iris',[44,164,245])]:
        pixels[shapes[k]^binary_erosion(shapes[k],iterations=2)]=col
    vp=('Front' if not side else 'Profile')+(' +' if s==1 else ' -')
    for j,(im,title) in enumerate([(ref,'Drawing'),(read('before_tex',view),'Before'),(read('final_tex',view),'Edited'),(Image.fromarray(pixels),'Edited edges on drawing')]):
        tile(im.copy(),10+355*j,6+row*249,345,215,vp+'   '+title)
for j,view in enumerate(['EyeOblique','ObliqueMinus','EyePlus','EyeFront']):
    solid=j>=2
    tile(read('final_solid' if solid else 'final_tex',view),10+355*j,1003,345,215,('Solid   ' if solid else 'Oblique   ')+view)
wire=read('final_tex','EyeFront').convert('RGB')
wd=ImageDraw.Draw(wire)
for e in json.loads((tmp/'eye_wire.json').read_text()):
    wd.line([tuple(p) for p in e],fill='#dca140')
tile(wire.crop((40,44,445,192)),10,1251,345,215,'Edited upper lash | quad wire')
for j,(name,view,label) in enumerate([('profile_trial','EyeFront','Rejected wing | front'),('profile_trial','EyePlus','Rejected wing | profile'),('profile_trial','EyeOblique','Rejected wing | oblique')],1):
    im=read(name,view).convert('RGB')
    tile(im,10+355*j,1251,345,215,label)
draw.text((10,1502),'Orange  upper lash     Green  visible eye opening     Blue  visible iris     |     Stage 01   /   orthographic mesh renders',fill='white',font_size=19)
board.save(root/'working/comparison.png')
sweep={}
for s in (-1,1):
    sweep[s]={}
    for a in range(0,91,5):
        im=Image.open(tmp/f'final_sweep_{s}_{a}.png')
        near=masks(im,s);far=masks(im,-s)
        sweep[s][a]=dict(near_eye_px=int(near['opening'].sum()),far_eye_px=int(far['opening'].sum()))
out=dict(method='Contours of mutually registered source annotation versus visible material-ID mask at 4x. Symmetric nearest silhouette-pixel distance converted to native px. Missing/excess = source-native px2. Annotations approximate and used for design. Sweep in 256x160 eye crops at 5-degree intervals.',metrics=results,sweep=sweep)
front=Image.open(root/'reference/ph3_00078_.png').convert('RGB')
profile=Image.open(root/'reference/ph3_00084_1.png').convert('RGB')
out['drawing_witnesses']={}
for s in (-1,1):
    im=front if s==1 else ImageOps.mirror(front)
    r,g,b=np.asarray(im)[418,1270:1398].astype(float).T
    dark=np.where((r<130)&(g<78)&(r>.85*b))[0]
    out['drawing_witnesses'][s]=dict(rightmost_dark_x_at_row18=int(dark.max()),
        skin_rgb_at_x123_y18=im.getpixel((1393,418)),side_dark_rgb_at_x16_y18=profile.getpixel((1364,418)))
out['nose_drawing_x_by_full_y']={y:1370+int(np.flatnonzero(np.asarray(profile)[y,1370:1510,0]<182)[-1]) for y in [440,460,475,480,485,490,493,495,500,510,525,540]}
(tmp/'appearance.json').write_text(json.dumps(out,indent=2))
for k,v in results.items():print(k,[(p,v['before'][p]['contour_mae_px'],v['final'][p]['contour_mae_px']) for p in ('opening','iris','belt')],v['final']['background_px_in_reference_opening'])
print('far at 90',sweep[-1][90],sweep[1][90])



