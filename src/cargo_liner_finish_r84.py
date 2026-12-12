"""R84: roof/weather-deck and rail finishing on visible native Ahab hits.
Reuses R83 wall/deck separation and existing RoPax/barge edge methods.
Study replay, no mesh or sprite-coordinate edits.
"""
import numpy as np
from .raised_bulwark_finish import apply as r83
from .house_design.aperture_layout import interior4 as _interior
from .house_design.surface_geometry import distpoly
from .hull import HEADING_DEGREES

WEATHER={'accommodation','aft-casing','bridge-wing','wheelhouse','after-store','after-store-low'}

def apply(m,recipe,parts,heading,*,roof_mode='selected',roof_colour='green',short_bow=False,deck_palette='rose'):
    base=m['hinted'];out,audit=r83(m,recipe,parts,heading,bow_taper=False)
    hits=m['hits'];norm=m['normals'];x,y,z=m['world'].transpose(2,0,1)
    hx,hy,hz=m['loc'].transpose(2,0,1);hids=m['hids'];eligible=m['eligible'];equipment=m['equipment'];yy,xx=np.indices(base.shape);par=(xx+yy)%2
    actual=np.linalg.norm(norm,axis=-1)>.5
    # End the bow white cap before it joins the base hull contrast line.
    # Short-bow mode also removes the low half of the extension ramp.
    high=recipe['r83_bow_shoulder'];toe=recipe['r65_toe']
    bow=(m['fittings']==14)&(base==14)&eligible&~equipment&(hx>=high-.15)&(hx<=toe+.15)&np.isin(hids,[1,2,3,4,5])
    tail=bow&((hids==1)|(hids==2)|(hx>=(high+toe)/2 if short_bow else False))
    out[tail]=142
    audit['bow_tail_elided']=int(tail.sum())
    for i,p in enumerate(parts,1):
        name=p['name'];v=(hits==i)&actual&~equipment
        if name=='island':
            prof=np.asarray(p['loft_profile']);peak=prof[:,1].max();flat=prof[np.isclose(prof[:,1],peak),0];f,a=flat[0],flat[-1]
            ramp=(hits==i)&~equipment&((x<f)|(x>a));height=np.interp(x,prof[:,0],prof[:,1]);tail=ramp&(out==14)&(height<peak-.70)
            # A purple shoulder/fillet joins the hull line without a white tail.
            out[tail]=142
            audit['central_tail_elided']=int(tail.sum())
            continue
        if name not in WEATHER and name!='crown-bridge':continue
        if 'box' not in p:continue
        aa,bb,ll,rr,z0,zt=p['box'];poly=p.get('poly',[[aa,ll],[bb,ll],[bb,rr],[aa,rr]])
        roof=v&(norm[...,2]>.88)&(abs(z-zt)<.18)
        if not roof.any():continue
        d=distpoly(x,y,poly)
        if name=='crown-bridge':
            # Barge reviewed roof: same edge distances, same four-tone pattern.
            # Only roof faces: the crown is a house, not a thin roof mesh.
            ramp=np.array([88,89,90,91,92] if roof_colour=='green' else [5,6,7,8,9],np.uint8)
            inside=roof&(d>.85);edge=roof&~inside
            out[inside]=ramp[np.array([2,3,4,3])[(xx[inside]+2*yy[inside])%4]]
            out[edge]=ramp[np.where(y[edge]<(ll+rr)/2,0,2)]
            audit[name+'_roof']=int(roof.sum());continue
        # RoPax-style white outline. The visible mask alone can introduce a
        # fake rail at occlusion edges, so require proximity to real plan edge.
        # Extended mode uses a geometrical edge on all selected weather roofs.
        geometric=roof&(d<1.2)
        boundary=roof&~_interior((hits==i)&actual&(norm[...,2]>.88))
        edge=geometric if roof_mode=='extended' else (boundary&geometric)
        if name=='bridge-wing':
            out[roof]=13
        else:
            # Deck colour matches the rose working-deck family. A very narrow
            # roof can legitimately be all edging; leave existing shade at
            # occluded edges rather than outlining another component.
            out[roof]=(109 if deck_palette=='tan' else 41)+par[roof]
            out[edge]=13 if roof_mode=='extended' else 12
        audit[name+'_edge']=int(edge.sum())
    changed=out!=base
    assert not np.any(changed&equipment)
    assert np.array_equal(out!=0,base!=0)
    audit['changed']=int(changed.sum());return out,audit
