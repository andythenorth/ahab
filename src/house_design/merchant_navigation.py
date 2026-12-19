"""Select one symmetric light pair using native all-heading evidence."""
import numpy as np
from .navigation_lights import plan_pair, paint_pair, face_mask
from .aperture_layout import clearance4

CORE = {'NE':94, 'N':94, 'E':94, 'SW':183, 'S':183, 'W':183}


def applies(recipe):
    return recipe.get('collier_reviewed') and recipe.get('navigation_policy') == 'merchant-pair'


def plan(recipe, parts, faces, unoccluded, landings, mast_faces=None):
    from .collier_reviewed_decals import paint_faces
    blocked={}
    actual={hd:(ids,norm,world,unoccluded[hd]) for hd,(ids,norm,world,visible) in faces.items()}
    for hd,(ids,norm,world,visible) in faces.items():
        protected=np.zeros_like(visible)
        pixels=np.zeros_like(ids,dtype=np.uint8)
        shader=recipe.get('structure_shader',{})
        kwargs={}
        if shader.get('walls') and recipe.get('collier_g2'):kwargs['lighting_heading']=hd
        if shader.get('funnel_rail_clearance'):kwargs['funnel_rail_clearance']=shader['funnel_rail_clearance']
        paint_faces(pixels,np.where(visible,ids,0),norm,world,parts,landings[hd],
                    deck_colour=recipe.get('deck_colour','warm'),navigation={'capture_protected':protected},**kwargs)
        # TODO(owner review): navigation-light decals can still clip companionway
        # decals. Trace the final companionway occupancy through this prepass
        # and reject any overlapping light/backing; do not move stairs yet.
        # Like the existing accommodation painter, no overlap with stairs or
        # rail rims; a stair may abut a light but a door/window may not.
        apertures=protected&np.isin(pixels,[2,3,16,17,18,19,70,71])
        blocked[hd]=protected|clearance4(apertures)
    result=choose(parts,actual,blocked)
    if result['status']=='unplaced':
        mast=choose_mast(mast_faces or {})
        if mast:return mast
        result['reason']+='; no eligible existing T-mast crossbar'
    return result


def choose(parts, faces, blocked):
    by={p['name']:(i,p) for i,p in enumerate(parts,1)}
    for names, upper_only in ((('bridge-wing-port','bridge-wing-starboard'),False),
                              (('bridge-island','bridge-island'),True),
                              (('bridge-island','bridge-island'),False)):
        if not all(name in by for name in names):continue
        i,p=by[names[0]];j,q=by[names[1]]
        a,b,l,r,z0,zt=p['box'];a1,b1,l1,r1,z01,zt1=q['box']
        lo,hi=max(a,a1),min(b,b1);bottom,top=max(z0,z01),min(zt,zt1)
        if hi<=lo or top<=bottom:continue
        logical=dict(name=p['name'],box=[lo,hi,l,r1,bottom,top])
        evidence={}
        for hd,face in faces.items():
            ids,norm,world,visible=face
            eligible=face_mask(face,i,1,-1)|face_mask(face,j,1,1)
            x,y,z=world.transpose(2,0,1)
            eligible &= (x>lo+.28)&(x<hi-.28)&(z>bottom+.12)&(z<top-.12)
            if upper_only:eligible &= z>top-3.3
            evidence[hd]=(np.where(eligible,1,0),norm,world,visible&eligible)
        result=plan_pair([(1,logical)],evidence,blocked,lo+1.2,
                         require_both=True,
                         required_core=len(CORE),preferred_z=top-.85,blocked_is_forbidden=True,
                         full_span=True,
                         anchor_bounds=(lo+.15,hi-.15))
        if result:
            result.update(status='placed',mount='wing' if i!=j else 'support',component_id=i,owners={'183':names[0],'94':names[1]})
            return result
    return dict(status='unplaced',reason='No paired wall anchor with clearance, full housed footprints and all six lateral headings',locations={})


def paint(pixels, face, plan, heading, parts):
    """Resolve actual owners by name, including the no-funnel layer trace."""
    placed=[]
    for index,name in plan.get('owners',{}).items():
        owner=next((i for i,p in enumerate(parts,1) if p['name']==name),None)
        if owner is None:continue
        locations=[q for q in plan['locations'].get(heading,[]) if q[2]==int(index)]
        placed.extend(paint_pair(pixels,face,dict(plan,component_id=owner,locations={heading:locations}),heading))
    return placed


def choose_mast(evidence):
    """Last resort: actual exposed end of an existing solid roof T-crossbar.

    Never add or enlarge a mast. Require a native light on the crossbar in every lateral heading. Strokes that overwrite
    the solid hits have already been excluded by the equipment painter.
    """
    locations={};owner=None;anchors={}
    for hd,index in CORE.items():
        e=evidence.get(hd,{})
        if not e:return None
        candidates=[(i,p) for i,p in enumerate(e['parts'],1)
                    if p.get('r23_role')=='crossbar' and p['name'].startswith('r23-bridge-mast-')]
        if len(candidates)!=1:return None
        i,p=candidates[0];name=p['name']
        if owner is not None and owner!=name:return None
        owner=name
        a,b,l,r,z0,zt=p['box'];mid=(l+r)/2;sign=-1 if index==183 else 1
        target=np.array([(a+b)/2,l+.15 if sign<0 else r-.15,(z0+zt)/2])
        anchors[str(index)]=target.tolist()
        ids=e['ids'];world=e['world'];visible=e['visible']
        tip=visible&(ids==i)&((world[...,1]-mid)*sign>0.25)
        rows,cols=np.where(tip)
        options=[]
        for row,col in zip(rows,cols):
            cost=float(np.sum((world[row,col]-target)**2))
            if cost<=1.75**2:options.append((cost,int(row),int(col)))
        if not options:return None
        _,row,col=min(options)
        locations[hd]=[[row,col,index,[]]]
    return dict(status='placed',mount='mast',component=owner,anchors=anchors,locations=locations)


def paint_mast(layer, plan, heading):
    for row,col,index,backs in plan['locations'].get(heading,[]):
        from .navigation_lights import paint_lamp
        if layer[row,col]!=0:paint_lamp(layer,row,col,index,layer!=0,mast=True)
