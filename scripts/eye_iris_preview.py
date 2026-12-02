"""Derive a shared toon preview for the iris without editing the packed source image."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
folder=Path(sys.argv[1])
image=Image.open(folder/'shared_iris_input.png').convert('RGBA')
base=np.array(image,dtype=float)/255.
h,w=base.shape[:2]
y,x=np.mgrid[0:h,0:w]
x=(x+.5)/w-.5
y=.5-(y+.5)/h
radius=np.hypot(x,y)
def smooth(lo,hi,value):
    t=np.clip((value-lo)/(hi-lo),0,1)
    return t*t*(3-2*t)
rgb=base[:,:,:3]
light=smooth(.52,.84,rgb.max(2))
shadow=smooth(-.01,.33,y)*(.71-.56*light)
rgb[:]=rgb*(1-shadow[:,:,None])+np.array([.05,.075,.135])*shadow[:,:,None]
# Radial ink is independent of gaze and view direction. Preserve pupil and UV origin.
rim=smooth(.420,.467,radius)
tone=np.array([.10,.12,.20])+(.5-y)[:,:,None]*np.array([.12,.14,.15])
rgb[:]=rgb*(1-rim[:,:,None])+tone*rim[:,:,None]
Image.fromarray(np.uint8(np.clip(base,0,1)*255+.5)).save(folder/'shared_iris_preview.png')
