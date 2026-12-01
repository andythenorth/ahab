"""Camera and native indexed sprite helpers for dedicated renderers."""
import numpy as np
from PIL import Image

from .hull import SCALE as S
from .palette import load_palette

PAL=load_palette()
HEAD={'NW':-45,'N':-90,'NE':-135,'E':180,'SE':135,'S':90,'SW':45,'W':0}
CAM=np.array([np.sqrt(.75/2),-np.sqrt(.75/2),.5]);RIGHT=np.array([1.,1.,0])/np.sqrt(2);UP=np.cross(CAM,RIGHT)
xx,yy=np.meshgrid((np.arange(128)+.5-64)/S,(64-np.arange(128)-.5)/S)


def img(a):
    im=Image.fromarray(a,'P');im.putpalette(PAL);return im

def bounds(a):
    y,x=np.where(a!=0);return int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)
def save(a,path):img(a).save(path,transparency=0)
