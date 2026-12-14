"""Sample actual frozen hull surfaces below horizontal architectural bases.

This is not a deck classifier. A hit on a hull-labelled triangle establishes
only the height of the uppermost intersected hull surface at that sample.
Bulwark components are not included in this measurement. No claim of complete
footprint coverage, load bearing, or intended penetration follows from hits.
"""
from dataclasses import dataclass
import numpy as np
from shapely.geometry import Point


@dataclass(frozen=True)
class HullEnvelope:
    origin: np.ndarray
    edges: np.ndarray
    inverse: np.ndarray
    lower: np.ndarray
    upper: np.ndarray

    @classmethod
    def from_mesh(cls,mesh,scale,*,y_offset=0.):
        names=tuple(getattr(mesh,'component_names',()))
        ids=[i for i,name in enumerate(names,1) if name=='hull']
        if not ids:return None
        v=np.array(mesh.vertices[np.isin(mesh.component_ids,ids)],dtype=float)*scale
        if not len(v):return None
        v[:,:,1]+=y_offset
        edges=v[:,1:]-v[:,:1]
        matrices=edges[:,:,:2].transpose(0,2,1)
        # Vertical projected faces cannot define a unique height along a
        # vertical ray. Exclude these geometrically degenerate projections.
        mask=np.abs(np.linalg.det(matrices))>1e-10
        if not mask.any():return None
        v=v[mask]
        return cls(v[:,0],edges[mask],np.linalg.inv(matrices[mask]),v[:,:,:2].min(axis=1),v[:,:,:2].max(axis=1))

    def height(self,x,y):
        point=np.array([x,y]);tol=1e-9
        candidate=np.flatnonzero(((self.lower-tol<=point)&(point<=self.upper+tol)).all(axis=1))
        if not len(candidate):return None
        delta=point-self.origin[candidate,:2]
        uv=np.einsum('nij,nj->ni',self.inverse[candidate],delta)
        inside=(uv>=-tol).all(axis=1)&(uv.sum(axis=1)<=1+tol)
        if not inside.any():return None
        hit=candidate[inside]
        z=self.origin[hit,2]+np.einsum('ni,ni->n',uv[inside],self.edges[hit,:,2])
        return float(z.max())

    def measure(self,base,*,step=.5):
        if base is None:return None
        if not np.isfinite(step) or step<=0:raise ValueError('Invalid hull sample step')
        a,b,c,d=base.plan.bounds
        # Grid centres in the physical base footprint; representative point
        # ensures even a smaller-than-grid footprint receives one sample.
        point=base.plan.representative_point()
        points={(float(point.x),float(point.y))}
        for x in np.arange(a+step/2,c,step):
            for y in np.arange(b+step/2,d,step):
                if base.plan.contains(Point(x,y)):points.add((float(x),float(y)))
        hits=[self.height(x,y) for x,y in sorted(points)]
        heights=[z for z in hits if z is not None]
        result=dict(provenance='sampled-frozen-hull-component',sample_step=step,
                    sample_count=len(hits),hit_count=len(heights))
        if heights:
            low,high=min(heights),max(heights)
            result.update(surface_height_range=[low,high],vertical_offset_range=[base.level-high,base.level-low])
        return result
