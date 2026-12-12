"""Experimental R83: finish actual raised walls separately from deck tops.
Inputs are Ahab's visible structure and hull semantic ray hits, in native pixels.
No sprite-coordinate constants, equipment edits or silhouette changes.
"""
from src.house_design.material_profiles import checkerboard
import numpy as np
from .pixel_hints import _shift
from .hull import HEADING_DEGREES


def apply(m, recipe, parts, heading, *, bow_taper=False, white_deck=False):
    base=m['hinted'];out=base.copy();prior=m['prior'];hits=m['hits'];x,y,z=m['world'].transpose(2,0,1)
    hx,hy,hz=m['loc'].transpose(2,0,1);hids=m['hids'];eligible=m['eligible'];equipment=m['equipment'];norm=m['normals'];parity=checkerboard(base.shape)
    purple=(base>=136)&(base<=142);angle=np.deg2rad(HEADING_DEGREES[heading]);side=-np.sin(angle)-np.cos(angle)
    # Foundation join can reclassify a base lip as island. Require an actual
    # ray hit normal for both deck and wall; zero normals identify synthetic joins.
    actual=np.linalg.norm(norm,axis=-1)>.5; audit={}
    for i,p in enumerate(parts,1):
        if p['name']=='aft-casing':
            casing=(hits==i)&actual&~equipment&purple&(abs(norm[...,2])<.25)
            out[casing]=np.where(norm[...,1][casing]>.2,10,12)
            audit['casing_white']=int(casing.sum())
        if p['name']!='island':continue
        rings=np.asarray(p['sweep']);prof=np.asarray(p['loft_profile']);xx=rings[:,0,0];left=np.interp(x,xx,rings[:,0,1]);right=np.interp(x,xx,rings[:,1,1]);height=np.interp(x,prof[:,0],prof[:,1]);centre=(left+right)/2
        peak=prof[:,1].max();flat=prof[np.isclose(prof[:,1],peak),0];f,a=flat[0],flat[-1]
        island=(hits==i)&actual&~equipment;roof=island&(norm[...,2]>.88)&(abs(z-height)<.18);wall=island&(abs(norm[...,2])<.25);flat_roof=roof&(x>=f-.05)&(x<=a+.05)
        # The lateral top surface is deck, not purple foundation. Preserve
        # existing white caps, cabin decals, and the non-flat sloping shoulders.
        deck=flat_roof&purple
        out[deck]=(12 if white_deck else 42)+parity[deck]
        # Near rail from existing final white pixels on the actual outer wall.
        near=wall&((y-centre)*side>=0) if abs(side)>1e-6 else wall
        rail=near&(base==14);extra=near&purple&_shift(rail,-1,0)
        out[extra]=14
        # Purple cap pixels on the high end of each ramp: select nearest actual
        # top hit to authored shoulder, independently per side. Do not extend
        # onto neighbouring houses, gear or base hull.
        cap=np.zeros_like(island)
        sloping=island&(norm[...,2]>.25)&(norm[...,2]<.88)&(abs(z-height)<.22)
        for end,zone in ((f,x<=f+.05),(a,x>=a-.05)):
            for sign,edge in ((-1,left),(1,right)):
                cand=sloping&zone&(abs(x-end)<=1.4)&(abs(y-edge)<1.6)&(purple|(base==14))
                r,c=np.where(cand)
                if len(r):
                    k=np.argmin(abs(x[r,c]-end)+.25*abs(y[r,c]-edge[r,c]));cap[r[k],c[k]]=True
        out[cap]=142
        audit.update(deck=int(deck.sum()),central_white=int(extra.sum()),central_caps=int(cap.sum()))
    bow=(m['fittings']==14)&(base==14)&eligible&np.isin(hids,[1,2,3,4,5])
    toe=recipe['r65_toe'];high=13.7 # overridden below from geometric rise in recipe context if supplied
    high=recipe.get('r83_bow_shoulder',high)
    # Native fore bulwark: thicken only on the extension outer wall, at the
    # aft end of the raised section. The last subpixel toe stays one pixel.
    near_bow=bow&((hy-recipe.get('r96_centre_y',9))*side>=0) if abs(side)>1e-6 else bow
    extra_bow=(hids==3)&eligible&purple&(hx>=high-4)&(hx<=toe)&_shift(near_bow,-1,0)
    if bow_taper:out[extra_bow]=14
    # Contrast shoulder cap at the start of descent, not the rail toe.
    cap=np.zeros_like(bow)
    if abs(side)>1e-6:
        # Near shoulder: one inset cap immediately behind its visible white
        # wall edge. Far shoulder: contrast the exposed inner return.
        near_cap=eligible&(hids==6)&_shift(near_bow,1,0)&(abs(hx-high)<=1.5)
        far_bow=bow&~near_bow
        far_cap=eligible&(hids==4)&_shift(far_bow,-1,0)&(abs(hx-high)<=1.5)
        for candidates in (near_cap,far_cap):
            rr,cc=np.where(candidates)
            if len(rr):
                k=np.argmin(abs(hx[rr,cc]-high));cap[rr[k],cc[k]]=True
    out[cap]=142
    changed=out!=base
    assert not np.any(changed&equipment)
    assert np.array_equal(out!=0,base!=0)
    assert not np.any(changed & (hits==0)&(hids==1))
    audit.update(bow_white=int(extra_bow.sum()) if bow_taper else 0,bow_caps=int(cap.sum()),changed=int(changed.sum()))
    return out,audit
