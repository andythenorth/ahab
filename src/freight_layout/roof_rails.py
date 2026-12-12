"""R107 roof finish study; uses the common reviewed shared-rail shader."""
from shapely.geometry import Polygon
import numpy as np
from src.house_design.rail_ownership import roof_contacts, removal_mask, MODES
from src.house_design.aperture_layout import interior4 as _interior
MASS={'accommodation','aft-casing','after-store','after-store-low','aft-promenade-house','aft-promenade-access'}
def roof_sweep(p):
    if 'sweep' in p:return np.asarray(p['sweep'])
    a,b,c,d,e,f=p['box'];t=p['ch'];poly=p.get('poly',[(a,c),(b,c),(b,d),(a,d)] if t==0 else [(a+t,c),(b-t,c),(b,c+t),(b,d-t),(b-t,d),(a+t,d),(a,d-t),(a,c+t)])
    return np.array([[(x,y,z) for x,y in poly] for z in (e,f)])
def rails(m,r,parts,b):
    ids=m['hits'];norm=m['normals'];safe=~m['equipment'];vis=(ids>0)&(norm[...,2]>.88);par=np.indices(b.shape).sum(0)%2
    # Perimeter computed before equipment occlusion: a mast or vent cannot create a rim.
    field=np.zeros_like(vis);rim=np.zeros_like(vis);eligible=[];tiny=[]
    for i,p in enumerate(parts,1):
        if p['name'] not in MASS or 'box' not in p:continue
        roof=vis&(ids==i);interior=_interior(roof)
        if not interior.any():
            if roof.any():tiny.append(p['name'])
            continue
        field|=roof;rim|=roof&~interior;eligible.append(i)
    roofs={}
    for i in eligible:
        p=parts[i-1];top=roof_sweep(p)[-1];assert np.ptp(top[:,2])<1e-6
        roofs[i]=(p['name'],float(top[0,2]),Polygon(top[:,:2]))
    palette=np.array([7,8] if r['r89_kind']=='reefer' else [42,43],np.uint8);deck=np.array([5,6] if r['r89_kind']=='reefer' else [41,42],np.uint8)
    flat=b.copy();flat[field&safe]=palette[par[field&safe]];strict=flat.copy();strict[rim&safe]=13
    pairs,_=roof_contacts(roofs,*MODES['subpixel'])
    removed=removal_mask(np.where(field&safe,ids,0),rim&safe,pairs)
    strict[removed]=flat[removed]
    interior=field&safe&(~rim|removed)
    strict[interior]=deck[par[interior]]
    return strict,dict(rail_pixels=int((rim&safe).sum()),removed=int(removed.sum()))
