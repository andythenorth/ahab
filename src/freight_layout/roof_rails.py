"""R107 roof finish study; adapts the production RoPax shared-rail shader."""
from types import SimpleNamespace
import numpy as np
from src.house_design import ropax_decals as rp
from src.house_design.decals import _interior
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
    proxy=[]
    for i,p in enumerate(parts,1):
        q={'name':p['name'],'house_decals':{'role':'saloon' if i in eligible else 'stack'}}
        if i in eligible:q['sweep']=roof_sweep(p).tolist()
        proxy.append(q)
    rec={'preview_parts':proxy};mesh=SimpleNamespace(component_names=[p['name'] for p in parts]);palette=np.array([7,8] if r['r89_kind']=='reefer' else [42,43],np.uint8);deck=np.array([5,6] if r['r89_kind']=='reefer' else [41,42],np.uint8)
    flat=b.copy();flat[field&safe]=palette[par[field&safe]];ind=flat.copy();ind[rim&safe]=13
    # Existing production function restricts restored checkerboard to its own palette.
    # Use neutral proxy and apply only the semantic removal mask to freight paint.
    stub=np.zeros_like(b);stub[field&safe]=8+par[field&safe];stub[rim&safe]=13
    stubflat=np.zeros_like(b);stubflat[field&safe]=8+par[field&safe]
    def shared(mode):
        _,counts,remove,contacts=rp.shared_rails(stub,stubflat,ids,norm,vis&safe,mesh,rec,mode)
        out=ind.copy();out[remove]=flat[remove]
        return out,remove,contacts,counts
    strict,removed,contacts,counts=shared('subpixel')
    interior=field&safe&(~rim|removed)
    strict[interior]=deck[par[interior]]
    return strict,dict(rail_pixels=int((rim&safe).sum()),removed=int(removed.sum()))
