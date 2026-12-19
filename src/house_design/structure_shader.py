"""Opt-in native-pixel structure lighting, independent of vessel geometry.

Normals are in vessel-local coordinates; heading maps them to the view.
Material choices and the decision to use these primitives belong to the caller.
"""
from dataclasses import dataclass
from ..component_geometry import box_plan
import numpy as np
from ..hull import HEADING_DEGREES
from .material_profiles import STEAM_BLACK_BODY, STEAM_LIGHT_BAND, funnel_ramp, funnel_band_ramp, FUNNEL_LIVERY, canonical_funnel_enabled


def heading_axes(heading):
    angle = np.deg2rad(HEADING_DEGREES[heading])
    return np.cos(angle), np.sin(angle)


def wall_tones(normals, heading):
    co, si = heading_axes(heading)
    x, y = normals[..., 0], normals[..., 1]
    return np.digitize((x*co-y*si)*.65+(x*si+y*co)*.35, [-.25, .35])


def legacy_house_tones(normals):
    """Reviewed RoPax local-axis three-tone profile; distinct from 1.45 legacy profile."""
    return np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.5),0,2).astype(int)


def legacy_or_view_tones(normals, heading=None):
    """Keep legacy horizontal/trim shading; optionally relight vertical faces."""
    old = np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
    if heading is None:
        return old
    return np.where(abs(normals[...,2]) < .25, wall_tones(normals, heading), old)


def working_craft_light(normals):
    """Reviewed fishing/deck-cargo view-space continuous light profile."""
    n=normals
    return np.clip((n[...,0]*.56+n[...,1]*.35+n[...,2]*.8+1)/1.9,0,.999)


def paint_indexed_ramp(pixels, mask, tone, ramp):
    """Apply a caller-selected indexed material ramp to owned visible hits."""
    values=np.asarray(ramp,np.uint8)
    pixels[mask]=values[np.clip((tone[mask]*len(values)).astype(int),0,len(values)-1)]


@dataclass(frozen=True)
class FunnelMaterial:
    body: tuple[int, int, int, int]
    cap: tuple[int, int, int, int] = (2, 3, 5, 3)
    top: int = 2
    stripe: tuple[int, int, int, int] | None = None
    stripe_limits: tuple[float, float] = (.54, .68)


R124_FUNNEL = FunnelMaterial((60,63,65,62))
# Indexed ramps are explicit; do not infer livery from rendered pixel colours.
MATERIALS = {
    'ochre': R124_FUNNEL,
    'black': FunnelMaterial((2,4,6,4)),
    'red': FunnelMaterial((40,42,44,42)),
    'buff': FunnelMaterial((105,108,111,109)),
    'generic': FunnelMaterial((155,157,160,159)),
}


def legacy_stack_tones(normals):
    """Reviewed four-tone legacy barrel profile in the caller's coordinate frame."""
    dot=normals[...,0]*.78+normals[...,1]*.47
    return np.clip(np.floor((dot+1)*1.9),0,3).astype(int)


def _round_funnel_faces(visible, normals, heading, thresholds):
    co, si = heading_axes(heading)
    side = visible & (abs(normals[...,2]) < .6)
    top = visible & (normals[...,2] > .7)
    t = (normals[...,0]*(co+si)+normals[...,1]*(co-si))/np.sqrt(2)
    return side, top, np.digitize(t, thresholds)


def funnel(pixels, visible, normals, height, cylinder, heading, material=R124_FUNNEL, *, roles=None):
    """Shade the body, geometric black cap, and optional livery stripe together.

    The caller owns the visibility/equipment mask. No topology or alpha edits.
    The default is exactly the R124 final funnel shader.
    """
    if canonical_funnel_enabled():
        return canonical_funnel(pixels, visible, normals, height, cylinder, heading, stripe=material.stripe, stripe_limits=material.stripe_limits, roles=roles)
    _, _, z0, _, h = cylinder
    side, top, q = _round_funnel_faces(visible, normals, heading, [-.65,-.15,.55])
    cap = side & (height > z0+h-min(2.6,h*.26))
    body = side & ~cap
    pixels[body] = np.asarray(funnel_ramp(material.body))[q[body]]
    pixels[cap] = np.asarray(material.cap)[q[cap]]
    pixels[top] = material.top
    if roles is not None:
        roles[body]=1;roles[cap|top]=2
    if material.stripe is not None:
        lo, hi = material.stripe_limits
        stripe = body & (height > z0+h*lo) & (height < z0+h*hi)
        pixels[stripe] = np.asarray(funnel_band_ramp(material.stripe))[q[stripe]]
        if roles is not None:roles[stripe]=3
    return side | top


# Common R124 reflected-edge lighting. Tone order is lighting, not pigment.
ROUND_FUNNEL_TONES = (0, 1, 3, 2)


def paint_funnel_cap(pixels, cap, top, tones):
    """Neutral R124 cap and actual top face, independent of the body material."""
    pixels[cap] = np.asarray(R124_FUNNEL.cap)[tones[cap]]
    pixels[top] = R124_FUNNEL.top


def paint_funnel_band(pixels, body, height, cylinder, tones, stripe, limits):
    """Applied band on body-owned hits only; never overwrite the cap."""
    _, _, base, _, h = cylinder
    lo, hi = limits
    mask = body & (height > base+h*lo) & (height < base+h*hi)
    pixels[mask] = np.asarray(funnel_band_ramp(stripe))[tones[mask]]
    return mask


def canonical_funnel(pixels, visible, normals, height, cylinder, heading, *, stripe=None, stripe_limits=(.54,.68), roles=None):
    """Shared conventional cylinder lighting plus independent cap/band operations."""
    _, _, base, _, h = cylinder
    side, top, q = _round_funnel_faces(visible, normals, heading, [-.65,-.15,.55])
    cap = side & (height > base+h-min(2.6,h*.26))
    body = side & ~cap
    pixels[body] = np.asarray(FUNNEL_LIVERY)[np.asarray(ROUND_FUNNEL_TONES)[q[body]]]
    paint_funnel_cap(pixels, cap, top, q)
    if roles is not None:
        roles[body] = 1; roles[cap|top] = 2
    if stripe is not None:
        band = paint_funnel_band(pixels, body, height, cylinder, q, stripe, stripe_limits)
        if roles is not None: roles[band] = 3
    return side | top


def rounded_funnel(pixels, visible, normals, height, cylinder, heading, material=R124_FUNNEL, *, roles=None):
    """Reviewed R21 H: face-local round barrel and deep black cap."""
    if canonical_funnel_enabled():
        return canonical_funnel(pixels, visible, normals, height, cylinder, heading, roles=roles)
    _, _, base, _, h = cylinder
    side, roof, q = _round_funnel_faces(visible, normals, heading, [-.67,-.18,.52])
    barrel = (2,4,7,5) if material.body==(2,4,6,4) else (40,42,44,43) if material.body==(40,42,44,42) else material.body
    capdepth = min(2.2,max(1.35,h*.24))
    cap = side & (height > base+h-capdepth)
    body = side & ~cap
    pixels[body] = np.asarray(funnel_ramp(barrel))[q[body]]
    pixels[cap] = np.asarray((1,2,4,3))[q[cap]]
    pixels[roof] = 2
    if roles is not None:
        roles[body]=1;roles[cap|roof]=2
    return side | roof



def legacy_banded_body(pixels, wall, height, cylinder, shade, body_ramp, stripe_ramp, stripe_limits):
    """Three-tone steam-body overlay; retain existing cap and top pixels.

    The legacy painters use a strict upper-body cutoff, distinct from the
    newer radial material shader. The family owns the ramp and stripe limits.
    """
    _,_,lo,_,h=cylinder
    body=wall&(height<lo+h-min(1.8,h*.23))
    pixels[body]=np.asarray(funnel_ramp(body_ramp))[shade[body]]
    start,end=stripe_limits
    band=body&(height>lo+h*start)&(height<lo+h*end)
    pixels[band]=np.asarray(funnel_band_ramp(stripe_ramp))[shade[band]]


def legacy_collier_body(pixels, wall, height, part, shade):
    ramp={'black':STEAM_BLACK_BODY,'ochre':(62,63,64),'red':(42,43,44)}[part.get('collier_stack','ochre')]
    legacy_banded_body(pixels,wall,height,part['cylinder'],shade,ramp,STEAM_LIGHT_BAND,(.54,.68))

def vessel_funnel_band(part, banded=False):
    """Translate established livery marking intent independently of body paint."""
    style = part.get('collier_stack') or part.get('stack_finish')
    if banded and style:
        stripe = (7,8,10,9) if style != 'buff' else (40,41,43,42)
        limits = (.58,.71) if part.get('stack_finish') else (.54,.68)
        return stripe, limits
    return None, (.54,.68)


def vessel_funnel_material(part, banded=False, default='ochre'):
    """Replay adapter for older steam stack grammars."""
    from dataclasses import replace
    style = part.get('collier_stack') or part.get('stack_finish') or default
    material = MATERIALS[style]
    stripe, limits = vessel_funnel_band(part, banded)
    if stripe is not None:
        material = replace(material,stripe=stripe,stripe_limits=limits)
    return material


def roof_polygon(part):
    return np.asarray(box_plan(part))


def _contains(x,y,poly):
    inside=np.zeros(x.shape,bool)
    for (a,b),(c,d) in zip(poly,np.roll(poly,-1,axis=0)):
        inside ^= ((b>y)!=(d>y)) & (x<(c-a)*(y-b)/(d-b if d!=b else 1e-20)+a)
    return inside


def projected_roof_perimeter(roof, candidates, world, part):
    """Keep only candidate pixels adjoining the actual projected footprint.

    A hole in the visible roof mask is not a perimeter. Return None when
    the visible samples cannot establish an affine roof projection.
    Supports planar box/polygon roofs; not arbitrary swept or curved surfaces.
    """
    rr,cc=np.where(roof)
    mat=np.c_[rr,cc,np.ones(len(rr))]
    result=np.zeros_like(roof)
    if len(rr)<3 or np.linalg.matrix_rank(mat)<3:
        return None
    coef=np.linalg.lstsq(mat,world[roof,:2],rcond=None)[0]
    if np.max(abs(mat@coef-world[roof,:2]))>1e-5:
        return None
    er,ec=np.where(candidates & roof)
    perimeter=np.zeros(len(er),bool);poly=roof_polygon(part)
    for dr,dc in ((-1,0),(1,0),(0,-1),(0,1)):
        x,y=(np.c_[er+dr,ec+dc,np.ones(len(er))]@coef).T
        perimeter |= ~_contains(x,y,poly)
    result[er[perimeter],ec[perimeter]]=True
    return result


def physical_roof_edges(roof, candidates, world, part):
    """Legacy study adapter: unsupported projection returns an empty mask."""
    result=projected_roof_perimeter(roof,candidates,world,part)
    return np.zeros_like(roof) if result is None else result


def funnel_rail_exclusion(hits, normals, world, parts, clearance=1.35, *, casing=False, strict=False):
    """Suppress decorative roof rail at the actual stack/deck junction.

    A local footprint and support-plane test protects unrelated roof edges,
    even when a tall funnel happens to occlude them in projection. Only
    visible horizontal supporting faces qualify; callers supply deck material.
    """
    x,y,z=world.transpose(2,0,1)
    roof=(hits>0)&(normals[...,2]>.88)
    out=np.zeros_like(roof)
    for i,p in enumerate(parts,1):
        if not p['name'].startswith('funnel') or 'cylinder' not in p:
            continue
        cx,cy,base,r,_=p['cylinder']
        stack=hits==i
        if not stack.any():continue
        pad=np.pad(stack,1)
        adjacent=np.logical_or.reduce([pad[dy:dy+hits.shape[0],dx:dx+hits.shape[1]]
            for dy in range(3) for dx in range(3) if (dy,dx)!=(1,1)])
        if strict:
            out |= roof & (abs(z-base)<.45) & (np.hypot(x-cx,y-cy)<=r+2.75)
        else:
            out |= roof & adjacent & (abs(z-base)<.45) & (np.hypot(x-cx,y-cy)<=r+clearance)
        if casing:
            for j,q in enumerate(parts,1):
                if q['name']!='boiler-casing' or 'box' not in q:continue
                a,b,l,h,_,top=q['box']
                if abs(top-base)<.45 and a<=cx<=b and l<=cy<=h:
                    out |= roof & (hits==j)
    return out

_DECK_RAMPS=((5,6,7,8,9,10,11),(40,41,42,43,44),(70,71,72,73,74,75),(105,106,107,108,109,110,111))

def _stack_support(parts, stack):
    cx,cy,z,_,_=stack['cylinder']
    for j,p in enumerate(parts,1):
        if 'box' in p and abs(p['box'][5]-z)<.45 and _contains(np.array(cx),np.array(cy),roof_polygon(p)):
            return j,p
    return None

def _deck_fallback(part, recipe):
    if recipe.get('freight_layout'):return 5 if recipe.get('r89_kind')=='reefer' else 71
    if part.get('collier_finish'):return 71 if part['collier_finish']=='deck' else 109
    if part.get('weather_finish'):return 71 if part['weather_finish']=='deck' else 109
    spec=part.get('house_decals',{}).get('roof')
    return {'steam-deck':8,'steam-roof':10,'deck':71,'warm':71,'cargo-grey':8,'weather-deck':109 if recipe.get('deck_colour','warm')=='warm' else 8}.get(spec)

def _local_deck_colour(pixels, support, distance, radius, part, recipe, palette):
    for sample in (support & (distance<=radius+4.5),support):
        counts=[np.count_nonzero(sample & np.isin(pixels,r)) for r in _DECK_RAMPS]
        if max(counts,default=0):
            ramp=_DECK_RAMPS[int(np.argmax(counts))]
            candidates=np.unique(pixels[sample & np.isin(pixels,ramp)])
            rgb=np.asarray(palette).reshape(256,3)[candidates]
            return int(candidates[np.argmin(rgb@np.array([.2126,.7152,.0722]))])
    return _deck_fallback(part,recipe)

def darker_contact_colour(colour, palette, strength):
    rgb=np.asarray(palette,dtype=float).reshape(256,3)
    lum=rgb@np.array([.2126,.7152,.0722]); candidates=np.array([*range(1,10),*range(70,76),*range(104,112)])
    candidates=candidates[lum[candidates]<lum[colour]]
    if not len(candidates):return colour
    return int(candidates[np.argmin(np.sum((rgb[candidates]-rgb[colour]*strength)**2,axis=1))])


def funnel_contact_finish(pixels,hits,normals,world,parts,recipe,palette,protected,*,scale=1.,centres=None,mode='shadow'):
    """Shade visible horizontal supporting faces; never existing walls."""
    x,y,z=world.transpose(2,0,1)
    roof=(hits>0)&(normals[...,2]>.9)&~protected
    before=pixels.copy();changed=np.zeros_like(roof)
    for i,p in enumerate(parts,1):
        if not p['name'].startswith('funnel') or 'cylinder' not in p:continue
        support=_stack_support(parts,p)
        if support is None:continue
        j,q=support;cx,cy,base,r,_=p['cylinder'];cx,cy=(centres or {}).get(i,(cx,cy))
        dx=(x-cx)*scale;dy=y-cy;rx=r if p.get('fixed') else r*scale
        d=np.hypot(dx*r/max(rx,1e-6),dy)
        same=roof&(hits==j)&(abs(z-q['box'][5])<.15)
        colour=_local_deck_colour(before,same,d,r,q,recipe,palette)
        if colour is None:continue
        if mode=='plinth':
            sel=np.zeros_like(roof)
            for k,part in enumerate(parts,1):
                if part.get('stack_foundation_for')==p['name']:sel|=(hits==k)&~protected
        elif mode=='faceted':
            u=abs(dx);v=abs(dy);a=rx+1.;b=r+1.
            sel=same&(u<=a)&(v<=b)&(u/a+v/b<=1.42)
        else:
            sel=same & ((dx/(rx+1.))**2+(dy/(r+1.))**2<=1.)
            if mode=='shadow-trim':
                # Wider reach only for pale roof trim, not deck texture.
                sel |= same & np.isin(before,[12,13,14,15]) & ((dx/(rx+2.25))**2+(dy/(r+2.25))**2<=1.)
        if mode in ('dark','deep','deep-monotone'):
            # Shadow never hides residual pale trim.
            sel &= ~np.isin(before,[12,13,14,15])
            colour=darker_contact_colour(colour,palette,.65 if mode=='dark' else .40)
        if mode=='deep-monotone':
            # Strictly darken the current material; never overwrite a darker pixel.
            luminance=np.asarray(palette,dtype=float).reshape(256,3)@np.array([.2126,.7152,.0722])
            sel &= luminance[before]>luminance[colour]
        pixels[sel]=colour;changed|=sel&(before!=colour)
    return changed

def study_stack_foundations(parts):
    """Study-only raised 1px chamfered plate; skip supports too narrow."""
    from copy import deepcopy
    out=deepcopy(parts)
    for p in parts:
        if not p['name'].startswith('funnel') or 'cylinder' not in p:continue
        s=_stack_support(parts,p)
        if s is None:continue
        _,q=s;cx,cy,_,r,_=p['cylinder'];z=q['box'][5];a=r+1.;ch=a*.58
        plate={'name':'stack-foundation-'+p['name'],'box':[cx-a,cx+a,cy-a,cy+a,z-.05,z+1.], 'ch':ch,'window':False,'stack_foundation_for':p['name']}
        poly=roof_polygon(plate);parent=roof_polygon(q)
        if not _contains(poly[:,0],poly[:,1],parent).all():continue
        blocked=False
        for other in parts:
            if other is p or other is q or 'box' not in other:continue
            l,h,b,t,lo,hi=other['box']
            if hi>z+.02 and lo<z+1 and l<cx+a and h>cx-a and b<cy+a and t>cy-a:blocked=True;break
        if not blocked:out.append(plate)
    return out


# Reviewed D3 policy for newly generated conventional vessels. Small sprites
# and specialised rendering paths remain on their existing finishes.
D3_FAMILIES = {2: frozenset(('tanker', 'bulker', 'gcv', 'packet', 'reefer', 'mail', 'pax')),
               3: frozenset(('gcv', 'pax', 'roro', 'bidi'))}

def default_structure_shader(recipe):
    """Return independent, family-scoped shader choices, not a global override."""
    g, f, n = recipe['generation'], recipe['family'], recipe['length_px']
    if n not in (80, 96, 112, 128) or f not in D3_FAMILIES.get(g, ()):
        return {}
    options = {'funnel_rail_clearance': 'strict', 'funnel_contact': 'deep'}
    if g == 2 and f in ('tanker', 'bulker', 'gcv'):
        options.update(funnel='plain', roof_edges=True)
    return options
