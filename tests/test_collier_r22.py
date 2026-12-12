"""R22 depth and rib finish: native surface masks and geometric station rules."""
import unittest
import numpy as np
from src.house_design.hold_shader import paint_interior, paint_coaming

class HoldFinish(unittest.TestCase):
    def test_continuous_depth(self):
        # Side-on samples follow the far wall down to the floor, then towards
        # the near edge. A single depth ramp may only darken along that path.
        x=np.full((1,8),4.0);y=np.array([[1,1,1,1,2,4,6,9.]])
        z=np.array([[3,2,1,0,0,0,0,0.]])
        pix=np.full((1,8),99,dtype=np.uint8);mask=np.ones_like(pix,dtype=bool)
        paint_interior(pix,mask,x,y,z,[0,10,1,9,-.2,0],3,np.array([0,-.5,.866]),1,stiffeners=False)
        self.assertTrue(np.all(np.diff(pix.astype(int),axis=1)<=0));self.assertGreater(pix[0,0],pix[0,-1])
    def test_ribs_survive_subpixel_phase(self):
        p={'box':[0,21,0,1.2,0,3],'hold_span':[0,21],'hold_style':'port'}
        for projection in (1,.7071):
            for phase in (0,.25,.5,.75):
                x=(np.arange(1,21*projection-1)/projection+phase)[None,:]
                mask=np.ones_like(x,dtype=bool);z=np.ones_like(x);shade=np.ones_like(x,dtype=int);pix=np.zeros_like(x,dtype=np.uint8)
                paint_coaming(pix,~mask,mask,shade,x,z,p,0,projection)
                self.assertTrue((pix==144).any());self.assertTrue((pix==146).any())
                self.assertTrue(np.all(np.isin(pix,[144,146])))
if __name__=='__main__':unittest.main()
