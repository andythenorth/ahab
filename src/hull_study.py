"""Opt-in hull design adapters and physical deck landings, in native pixels.

No production dispatch. Rebuild from authored inputs, not arbitrary mesh edits.
Canonical study frame: x=0 bow, y=0 centreline, z=datum, units native pixels.
"""
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from .composer import HULLS, hull_input
from .hull import SCALE, ship_faces, hull_rings
from .mesh import compile_faces, Mesh
from .pixel_hints import classify_hull_faces
from .house_design.support_geometry import horizontal_deck_surfaces, PlanarSurface, plan_contact
from .hull_profile import move_profile_transition, rebuild_deck_profile
from .vessels import deck_cargo_geometry as dc
from shapely.affinity import scale as scale_plan
from shapely.geometry.polygon import orient

EPS=1e-7  # geometric contact only; not a raster tolerance

# These are deliberately scoped donors, not universal shape limits.
PRESETS={
    'collier': dict(hull='collier-g2-112-r20-a', adapter='profile',
                    parameters={'transition_delta':[-4.,4.]}, span=[44.,64.], width=12., margin=1.),
    'barge': dict(hull='barge-reviewed-g2-80-v1', adapter='contours',
                  parameters={'beam_scale':[.90,1.10],'freeboard_delta':[-.5,.75],
                              'bow_run_scale':[.8,1.2],'stern_run_scale':[.8,1.2]}, span=[54.,67.], width=12., margin=1.),
    'trawler': dict(hull='trawler-g2-64-v1', adapter='stations',
                    parameters={'beam_scale':[.90,1.10],'bow_rake_ratio':[0.,.06],
                                'stern_overhang_ratio':[0.,.06], 'freeboard_delta':[-.5,.75],
                                'bow_run_scale':[.8,1.2],'stern_run_scale':[.8,1.2]}, span=[26.,39.], width=10., margin=1.),
    'deck-cargo': dict(hull='deck-cargo-g3-80-northsea', adapter='native-deck-cargo',
                       parameters={'beam_delta':[-2.,2.], 'fore_end_delta':[-4.,4.],
                                   'fore_h_delta':[-1.,1.], 'rail_delta':[-1.,.5]}, span=[15.,26.],width=16.,margin=1.2),
    'raised-ends': dict(hull='coastal-g2-128-continuous-v2', adapter='raised-ends',
                        parameters={'bow_lift':[0,2],'poop_lift':[1,2]},
                        choices={'bow_lift':[0,1,1.5,2],'poop_lift':[1,1.5,2]},
                        span=[119.3,125.8],width=12.,margin=1.,assembly='house-only'),
}

@dataclass
class Candidate:
    preset: str
    parameters: dict
    spec: dict
    headings: dict
    mesh: Mesh                # renderer's original coordinate frame
    deck_ids: np.ndarray
    y_origin: float           # native renderer y of centreline
    profile: dict | None=None

    def deck(self):
        return DeckLandings(self.mesh,self.deck_ids,self.y_origin)


def build(preset, parameters=None):
    """Validate bounded options and rebuild using the existing native builder."""
    p=PRESETS[preset]; overrides=dict(parameters or {})
    unknown=set(overrides)-set(p['parameters'])
    if unknown: raise ValueError(f'Unsupported options for {preset}: {sorted(unknown)}')
    for k,v in overrides.items():
        lo,hi=p['parameters'][k]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not np.isfinite(v) or not lo<=v<=hi:
            raise ValueError(f'{k} must be in [{lo},{hi}]')
        if k in p.get('choices',{}) and v not in p['choices'][k]:
            raise ValueError(f'{k} must be one of {p["choices"][k]}')
    s,heads=hull_input(next(h for h in HULLS if h['id']==p['hull']))
    source=Path(s['_hull_dir']); s={k:deepcopy(v) for k,v in s.items() if not k.startswith('_')}
    mode=p['adapter']; profile=None
    if mode=='native-deck-cargo':
        r=s['deck_cargo_base']
        for key,param in [('B','beam_delta'),('fore_end','fore_end_delta'),('fore_h','fore_h_delta'),('rail','rail_delta')]:
            r[key]+=overrides.get(param,0.)
        if not 0<r['fore_end']<r['L'] or r['rail']<=0 or r['fore_h']<=0:
            raise ValueError('Infeasible working-craft hull')
        caps=[];faces=dc.hull(r,deck_caps=caps); m=compile_faces(faces)
        ids=np.ones(len(m.vertices),np.uint8);ids[caps]=2;y0=0.
    else:
        y0=s['beam']*SCALE/2
        if mode=='profile':
            profile=json.loads((source/'profile.json').read_text())
            if overrides.get('transition_delta',0.):
                profile=move_profile_transition(profile,3,overrides['transition_delta'])
            m,ids=rebuild_deck_profile(s,profile)
        elif mode=='raised-ends':
            # Existing tangent-wall/loft operator, restricted to its validated donor.
            lifts={'bow':overrides.get('bow_lift',0),'poop':overrides.get('poop_lift',1)}
            s['raised_ends']=[k for k,v in lifts.items() if v]
            s['raised_end_lifts_px']={k:v for k,v in lifts.items() if v}
            faces=ship_faces(s);m=compile_faces(faces);ids=classify_hull_faces(s,faces,hull_rings)
        else:
            scale=overrides.get('beam_scale',1.);dz=overrides.get('freeboard_delta',0.)
            s['beam']*=scale;y0=s['beam']*SCALE/2
            water=s['draft']*SCALE; old=s['deck_z']*SCALE
            if old+dz<=water: raise ValueError('Deck below waterline')
            s['deck_z']+=dz/SCALE
            # Piecewise-monotone remap of longitudinal station positions.
            # Preserve endpoints and ordinate values; do not resculpt the section.
            n=s['length_px']; old_knots=[0,.2,.78,1]
            new_knots=[0,.2*overrides.get('bow_run_scale',1.),1-.22*overrides.get('stern_run_scale',1.),1]
            def remap(x):return float(np.interp(x,old_knots,new_knots))
            if mode=='contours':
                for layer in s['horizontal_contours']:
                    for point in layer['half_outline']:
                        point[1]*=scale
                        if any(k in overrides for k in ('bow_run_scale','stern_run_scale')):point[0]=remap(point[0]/n)*n
                    if layer['z']>water:layer['z']+=dz*(layer['z']-water)/(old-water)
            else:
                if any(k in overrides for k in ('bow_run_scale','stern_run_scale')):
                    for row in s['stations']:row[0]=remap(row[0])
                for key in ('bow_rake_ratio','stern_overhang_ratio'):
                    if key in overrides:s[key]=overrides[key]
            faces=ship_faces(s);m=compile_faces(faces);ids=classify_hull_faces(s,faces,hull_rings)
    if not np.isfinite(m.vertices).all() or not np.isfinite(m.normals).all():raise ValueError('Nonfinite hull')
    if np.any(np.linalg.norm(np.cross(m.vertices[:,1]-m.vertices[:,0],m.vertices[:,2]-m.vertices[:,0]),axis=1)<=1e-12):
        raise ValueError('Degenerate hull triangle')
    c=Candidate(preset,overrides,s,heads,m,ids,y0,profile)
    if not c.deck().surfaces:raise ValueError('No evidenced flat deck landing')
    return c


class DeckLandings:
    """Conservative horizontal landings, from labelled triangles only.

    Remove any plan occupied by higher hull triangles (including bulwarks and
    upper decks). Sloping deck contact and foundations are intentionally not
    inferred. Unknown surfaces are not treated as support.
    """
    def __init__(self, mesh, ids, y_origin):
        from shapely.affinity import translate
        v=np.asarray(mesh.vertices)*SCALE;v=v.copy();v[:,:,1]-=y_origin
        raw=horizontal_deck_surfaces(mesh,SCALE,surface_ids=ids,provenance='study-authored-deck')
        self.surfaces=[]
        for surface in raw:
            plan=translate(surface.plan,yoff=-y_origin)
            blockers=[]
            for tri in v[np.max(v[:,:,2],axis=1)>surface.level+EPS]:
                poly=Polygon(tri[:,:2])
                if poly.is_valid and poly.area>1e-10 and poly.intersects(plan):blockers.append(poly)
            if blockers:plan=plan.difference(unary_union(blockers))
            if not plan.is_empty and plan.area>EPS:
                self.surfaces.append(PlanarSurface(plan,surface.level,surface.provenance))
        self.surfaces.sort(key=lambda s:s.level,reverse=True)

    def height_at(self,x,y=0.):
        """Highest exposed horizontal landing, or None (not a guessed height)."""
        return next((s.level for s in self.surfaces if s.plan.covers(Point(x,y))),None)

    def usable_width(self,x,level,margin=0.):
        """Width of the contiguous centreline interval at a known level."""
        if not np.isfinite([x,level,margin]).all() or margin<0:raise ValueError('Invalid query')
        for s in self.surfaces:
            if abs(s.level-level)>EPS:continue
            plan=s.plan.buffer(-margin) if margin else s.plan
            if plan.is_empty:continue
            _,lo,_,hi=plan.bounds
            cut=plan.intersection(LineString([(x,lo-1),(x,hi+1)]))
            pieces=list(cut.geoms) if hasattr(cut,'geoms') else [cut]
            return max((p.length for p in pieces if p.geom_type=='LineString' and p.distance(Point(x,0))<=EPS),default=0.)
        return 0.

    def place_box(self,name,a,b,width,height,*,margin=1.,min_width=None):
        """Fit only width, never move the requested longitudinal interval.

        A single flat exposed deck must support the entire footprint plus margin.
        Width reduction is opt-in via min_width; strict by default.
        """
        minimum=width if min_width is None else min_width
        if not np.isfinite([a,b,width,height,margin,minimum]).all() or not (0<=a<b and 0<minimum<=width and height>0 and margin>=0):
            raise ValueError('Invalid house dimensions')
        def footprint(w):return box(a,-w/2,b,w/2)
        for s in self.surfaces:
            region=s.plan.buffer(-margin) if margin else s.plan
            def fits(w):return region.buffer(EPS).covers(footprint(w))
            if not fits(minimum):continue
            lo,hi=minimum,width
            if fits(hi):lo=hi
            else:
                for _ in range(28):
                    mid=(lo+hi)/2
                    if fits(mid):lo=mid
                    else:hi=mid
            w=lo;z=s.level;contact=plan_contact(s.plan,z,footprint(w),z)
            if contact.coverage<1-EPS:raise ValueError('Incomplete deck contact')
            return dict(name=name,box=[a,b,-w/2,w/2,z,z+height],ch=0,window='saloon'),dict(
                requested_width=width,actual_width=w,level=z,coverage=contact.coverage,offset=contact.offset,margin=margin,
                provenance=s.provenance)
        raise ValueError(f'{name}: no single exposed deck landing for {a:g}..{b:g}, width >= {minimum:g}, margin {margin:g}')


    def place_tapered(self,name,a,b,width,height,*,margin=1.,min_width=None):
        """Fit an inset hull-following plan on one evidenced flat landing.

        The footprint retains its longitudinal span and a minimum continuous
        centreline width. No unsupported wings, filled holes, or clipping of
        a disconnected footprint. No policy for deck steps or curved roofs.
        """
        minimum=width if min_width is None else min_width
        if not np.isfinite([a,b,width,height,margin,minimum]).all() or not (0<=a<b and 0<minimum<=width and height>0 and margin>=0):
            raise ValueError('Invalid house dimensions')
        core=box(a,-minimum/2,b,minimum/2)
        for s in self.surfaces:
            region=s.plan.buffer(-margin) if margin else s.plan
            region=region.intersection(scale_plan(region,xfact=1,yfact=-1,origin=(0,0)))
            if not region.buffer(EPS).covers(core):continue
            clipped=region.intersection(box(a,-width/2,b,width/2))
            if clipped.geom_type!='Polygon' or len(clipped.interiors) or not clipped.is_valid:continue
            clipped=orient(clipped.simplify(EPS/10,preserve_topology=True),sign=1.)
            if not region.buffer(EPS).covers(clipped) or not clipped.buffer(EPS).covers(core):continue
            x0,l,x1,r=clipped.bounds;z=s.level
            contact=plan_contact(s.plan,z,clipped,z)
            if contact.coverage<1-EPS:raise ValueError('Incomplete tapered deck contact')
            return dict(name=name,box=[x0,x1,l,r,z,z+height],poly=[list(p) for p in clipped.exterior.coords[:-1]],ch=0,window='saloon'),dict(
                requested_width=width,actual_width=r-l,minimum_width=minimum,level=z,coverage=contact.coverage,offset=contact.offset,margin=margin,
                provenance=s.provenance,style='tapered')
        raise ValueError(f'{name}: no single exposed tapered deck landing for {a:g}..{b:g}')


def renderer_parts(candidate, parts):
    """Translate all geometry, not just bounds, into the renderer's y frame."""
    result=deepcopy(parts);dy=candidate.y_origin
    for p in result:
        if 'box' in p:p['box'][2]+=dy;p['box'][3]+=dy
        if 'poly' in p:p['poly']=[[x,y+dy] for x,y in p['poly']]
        if 'cylinder' in p:p['cylinder'][1]+=dy
        if 'sweep' in p:
            ring=np.asarray(p['sweep'],dtype=float).copy();ring[...,1]+=dy;p['sweep']=ring.tolist()
    return result


def probe(c, placement=None):
    """Neutral house + helm + funnel; not a new vessel grammar."""
    p=PRESETS[c.preset];a,b=p['span'];width=p['width'];margin=p['margin']
    request=dict(a=a,b=b,width=width,height=3.5,margin=margin,min_width=width*.65)
    if placement is not None:request.update(placement)
    assembly=request.pop('assembly',p.get('assembly','probe'));style=request.pop('style','box')
    if style not in ('box','tapered') or assembly not in ('probe','house-only'):
        raise ValueError('Unsupported probe style or assembly')
    base,contact=(c.deck().place_tapered if style=='tapered' else c.deck().place_box)('accommodation',**request)
    if assembly=='house-only':return [base],contact
    a,b=base['box'][:2]
    if b-a<10:raise ValueError('Use house-only for short landings; probe helm and funnel would overlap')
    _,_,l,r,_,top=base['box'];w=r-l
    helm=dict(name='wheelhouse',box=[a+1,a+(b-a)*.53,-w*.38,w*.38,top,top+3.2],ch=.4,window='bridge')
    funnel=dict(name='funnel-study',cylinder=[b-2.6,0.,top,min(1.4,w*.18),4.8],segments=24,fixed=False,smooth=True)
    from .house_design.support_geometry import part_contact
    for part in (helm,funnel):
        evidence=part_contact(base,part)
        if evidence is None or evidence.coverage<1-EPS or abs(evidence.offset)>EPS:
            raise ValueError('Probe roof attachment unsupported')
    return [base,helm,funnel],contact
