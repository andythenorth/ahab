"""R99 frozen geometry library. No dependency on disposable study generators.
The resolved native-coordinate parts remain authoritative for heading transforms;
canonical NPZ meshes and checksums are retained for regression and inspection.
"""
import copy
import hashlib
import json
import random
from pathlib import Path
from .paths import APP_ROOT

ROOT = APP_ROOT / 'vocabulary/gen2-cargo-liner'

def catalog():
    return json.loads((ROOT/'catalog.json').read_text())

def verify():
    c=catalog()
    for name, digest in c['sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Frozen freight checksum mismatch: '+name)
    return c

def load(size, variant, kind):
    """Return exact frozen hull input, heading scales and resolved recipe.
    The ordinary renderer applies the integrated R99 finish when pixel hints are enabled.
    """
    if kind not in ('liner','reefer'):
        raise ValueError('Expected liner or reefer')
    c=catalog()
    row=next((v for v in c['arrangements'] if v['size']==size and v['variant']==variant),None)
    if row is None: raise ValueError('Unknown R99 arrangement')
    d=ROOT/row['directory']; h=d.parent
    for name in ('spec.json','headings.json','hull-mesh.npz'):
        p=h/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=c['sha256'][str(p.relative_to(ROOT))]:raise ValueError('Frozen hull checksum mismatch: '+str(p))
    for name in ('recipes.json','gear.json','house-mesh.npz'):
        p=d/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=c['sha256'][str(p.relative_to(ROOT))]:raise ValueError('Frozen arrangement checksum mismatch: '+str(p))
    spec=json.loads((h/'spec.json').read_text());spec.update(_mesh=str(h/'hull-mesh.npz'),_frozen_freight_hull=True,new_hull=True)
    headings=json.loads((h/'headings.json').read_text());rs=json.loads((d/'recipes.json').read_text());gs=json.loads((d/'gear.json').read_text())
    i=next(i for i,r in enumerate(rs) if r['r89_kind']==kind);r=rs[i]
    r['frozen_freight']=f'{size}/{variant}/{kind}';r['frozen_freight_gear']=gs[i]
    return spec,headings,r

def select(size,kind,seed,index=0,*,experimental=False):
    """Discrete deterministic selection, not new dimensional synthesis."""
    pool=[r['variant'] for r in catalog()['arrangements'] if r['size']==size and (experimental or r['status']!='experimental')]
    if not pool:raise ValueError('No frozen arrangements for size')
    offset=random.Random(f'R99:{size}:{seed}').randrange(len(pool))
    return load(size,pool[(offset+index)%len(pool)],kind)

def equipment(recipe,parts=None,*,spec=None):
    from .house_design.equipment_attachments import resolve
    g=resolve(recipe,recipe['frozen_freight_gear'],parts); opt=recipe['overlays']
    graph=recipe.get('house_graph',{})
    if recipe.get('geometry_source')=='house_graph' and 'freight_cargo' in graph:
        from .freight_layout.cargo_authority import resolve as resolve_cargo
        from .house_design.resolved import recipe_graph_parts
        if spec is None:
            from .composer import HULLS,hull_input
            spec,_=hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
        g=resolve_cargo(spec,graph['freight_cargo'],parts if parts is not None else recipe_graph_parts(recipe),g,graph['equipment_attachments'])
    for toggle,keys in (('hatches',('hatches',)),('gear',('gear_solids','gear_lines')),('masts',('mast_lines',))):
        if not opt.get(toggle):
            for key in keys:g[key]=[]
    return g
