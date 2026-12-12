"""Production Gen 2 colliers: frozen deck profiles and discrete arrangements."""
import copy,json
from functools import lru_cache
from pathlib import Path
import numpy as np
from ..paths import APP_ROOT
from ..hull import SCALE
from .. import deck_gear
from .operations import rng, top
from .resolved import build_resolved_parts

@lru_cache(maxsize=16)
def _library(n,layout=None):
    name=f"{n}-r20-{layout.lower()}.json" if layout else f"{n}.json"
    return json.loads((APP_ROOT/"vocabulary/collier-g2"/name).read_text())

def compose(h,seed,index,strength,selection,arrangement_index=None):
    n=h['length_px']; layout=h.get("collier_layout_variant"); variants=_library(n,layout)
    ordinal=index if arrangement_index is None else arrangement_index
    version=20 if layout else 19
    # Sample reviewed modules without perturbing their supported footprints.
    order=list(range(len(variants)))
    if strength:rng(seed,f'collier-r{version}',n,ordinal//len(order)).shuffle(order)
    slot=order[ordinal%len(order)] if strength else 0
    r=copy.deepcopy(variants[slot]);rid=f'g2-bulker-{n}-{index:04d}'
    r.update(id=rid,seed=seed,ordinal=index,strength=strength,hull_selection=selection,variant='generated',grammar_version=version,label=f'R{version} / '+r['reviewed_arrangement'],collier_trial=f'{seed}:{index}',architecture='reviewed collier',primitive_ids={'arrangement':r['reviewed_arrangement']})
    r['house_graph']['candidate']=rid
    if layout:
        # R21 H: preserve the centre and seating; top follows the actual bridge roof.
        stack=next(p for p in r['preview_parts'] if p['name']=='funnel-stack')
        cx,cy,z,rad,height=stack['cylinder']
        roof=max(top(p) for p in r['preview_parts'] if p['name'] in ('wheelhouse','crown-bridge'))
        stack['cylinder']=[cx,cy,z,rad*1.45,roof+2-z]
        stack['funnel_finish']='r21-h'
        next(node for node in r['house_graph']['nodes'] if node['id']==stack['name'])['part']=copy.deepcopy(stack)
        # R23 frozen architectural modes; independent of the reviewed house slot.
        from .collier_r23 import prepare, FROZEN_MODES
        modes=list(FROZEN_MODES[n])
        if strength:
            rng(seed,'collier-r23',n,ordinal//len(modes)).shuffle(modes)
        mode=modes[ordinal%len(modes)] if strength else modes[0]
        prepare(r,mode,n)
        # R26: activate the reviewed face-owned glazing in normal recipes.
        from .collier_r26 import prepare as prepare_glazing
        prepare_glazing(r,n)
        if n==112:
            from .collier_r25 import prepare as prepare_poop
            prepare_poop(r, "G-low-cabin" if r["reviewed_arrangement"].endswith("/112-B4") else "H-open-poop")
    assert build_resolved_parts(r['house_graph'])==r['preview_parts']
    return r

def equipment(s,r,parts):
    meta=json.loads((Path(s['_hull_dir'])/'profile.json').read_text());cy=s['beam']*SCALE/2
    def deck(x):return float(np.interp(x,meta['profile_x'],meta['profile_z']))
    R=deck_gear.rect;opt=r['overlays'];h=[];masts=[];mast_solids=[];gear=[]
    t=1.20
    if opt.get('hatches'):
        for i,(a,b,w,height) in enumerate(r['study_equal_holds']):
            floor=max(deck(a),deck(b))+.10;bottom=min(deck(a),deck(b))-.12;top=floor+height;l,u=cy-w/2,cy+w/2
            for role,box in [('floor',(a+t,b-t,l+t,u-t,bottom,floor)),('port',(a,b,l,l+t,bottom,top)),('starboard',(a,b,u-t,u,bottom,top)),('fore',(a,a+t,l+t,u-t,bottom,top)),('aft',(b-t,b,l+t,u-t,bottom,top))]:
                p=R(('hold-' if role=='floor' else 'coaming-')+f'{i}-{role}',*box);p.update(hold_style=role,hold_span=[a,b]);h.append(p)
    x=r['collier_layout']['fore']*.60;z=deck(x);H=r['r18']['mast_height']
    if opt.get('masts'):
        masts=[([x,cy,z+H*.54],[x,cy,z+H],1,65),([x,cy,z+H-.9],[x,cy,z+H],1,67)]
        mast_solids=[dict(name='foremast-lower',cylinder=[x,cy,z-.08,.69,H*.55],segments=12,fixed=True,smooth=True)]
    if opt.get('gear'):
        gear=[R('mast-step',x-.65,x+.65,cy-.65,cy+.65,z-.10,z+.65)]
    finish=r.get('hold_finish','r22-unified') if r.get('collier_layout_variant') else None
    spec = dict(hold_finish=finish,hatches=h,gear_solids=gear,gear_lines=[],mast_lines=masts,mast_solids=mast_solids,styles=['open'],role_ramps=True,r18=True,r19=dict(lip=.65,colour=150,thickness=t),coaming_ramp=[145,146,148,150],hold_ramp=[2,3,4,5])

    if r.get("r23_mode"):
        from .collier_r23 import add_equipment
        return add_equipment(r,parts,deck,cy,spec)
    return spec
