"""Native face-local industrial finishes for the R124 layout grammar."""
from src.house_design.material_profiles import checkerboard
import numpy as np
from ..house_design.structure_shader import wall_tones, funnel
from ..house_design.aperture_layout import interior4 as _interior
from ..freight_finish import staircase
from .. import pixel_hints as ph


def finish(m,r,parts,heading,out):
    hits=m['hits']; n=m['normals']; x,y,z=m['world'].transpose(2,0,1)
    safe=~m['equipment']; actual=np.linalg.norm(n,axis=-1)>.5
    par=checkerboard(out.shape)
    shade=wall_tones(n,heading)
    before=out.copy()
    for i,p in enumerate(parts,1):
        name=p['name'];role=p.get('freight_role');v=(hits==i)&actual&safe
        wall=v&(abs(n[...,2])<.25);roof=v&(n[...,2]>.88)
        if role in ('cold-store','crane-plinth'):
            lo,hi,l,rr,z0,z1=p['box']
            out[wall]=np.array([9,11,13] if role=='cold-store' else [8,10,12])[shade[wall]]
            out[roof]=np.array([5,6] if role=='cold-store' else [41,42])[par[roof]]
            if role=='cold-store':
                full_roof=(hits==i)&actual&(n[...,2]>.88)
                rim=full_roof&~_interior(full_roof)
                if (full_roof&~rim).any():out[rim&safe]=13
                # One grille per exposed long transverse face, contained in the face.
                for ax in (0,1):
                    u=y if ax==0 else x; low,high=(l,rr) if ax==0 else (lo,hi)
                    for sign in (-1,1):
                        face=wall&(n[...,ax]*sign>.83)
                        avail=face&(u>low+.55)&(u<high-.55)&(z>z0+.45)&(z<z1-.48)
                        if not avail.any():continue
                        for t in np.linspace(low+.95,high-.95,max(1,int((high-low)/2.5))):
                            cost=(u-t)**2+2*(z-(z0+z1)/2)**2
                            f=avail&(abs(u-t)<.85)
                            if not f.any():continue
                            row,col=np.unravel_index(np.where(f,cost,np.inf).argmin(),out.shape)
                            out[row,col]=5;avail[max(0,row-1):row+2,max(0,col-1):col+2]=False
        elif name in ('after-store','aft-casing','after-store-low') and 'box' in p:
            # Reuse the existing staircase grammar; never erase apertures or lights.
            lo,hi,l,rr,z0,z1=p['box']
            if z1-z0<2.6 or hi-lo<4.5:continue
            for sign in (-1,1):
                face=wall&(n[...,1]*sign>.83)
                blank=face&np.isin(out,[8,9,10,11,12,13,14])
                blank&=~ph._near4(face&~blank)
                avail=blank&(x>max(lo+.35,hi-4.6))&(x<hi-.25)
                plan=staircase(avail,x,z,p['box'])
                if plan:
                    path,toes,_=plan
                    if all(avail[u,w] for u,w in path+toes):
                        for u,w in toes:out[u,w]=5
                        for u,w in path:out[u,w]=14
        elif name.startswith('funnel') and 'cylinder' in p:
            funnel(out,v,n,z,p['cylinder'],heading)
    assert np.array_equal(out!=0,before!=0)
    assert np.array_equal(out[m['equipment']],before[m['equipment']])
    return out
