"""Fixed wheelhouse roof finish; reserved red indices, recoloured at GRF compilation."""
import numpy as np
from ..house_design.material_profiles import WHEELHOUSE_ROOF

def paint(pix, roof, world, bounds):
    from ..pixel_hints import _shift
    yy,xx=np.indices(roof.shape)
    far=roof&~_shift(roof,-1,0);near=roof&~_shift(roof,1,0)&~far
    dark,mid,lit,highlight=WHEELHOUSE_ROOF
    x,y,z=world.transpose(2,0,1);a,b,l,u,_,_=bounds
    edge=np.minimum.reduce([x-a,b-x,y-l,u-y])
    tone=(xx+2*yy)%5==0
    pix[roof]=np.where(tone[roof],lit,mid)
    pix[far]=dark;pix[near]=highlight;pix[roof&(edge<.50)]=dark
    return roof
