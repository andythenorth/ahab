"""Production collier roof finish and mast arrangements."""
from shapely.geometry import box
from .operations import footprint,top,bottom
from ..deck_gear import rect
# Preserve the reviewed identifiers and ordering for seeded selection.
MODES = {
    'P-roof-mast': ('tonal-rich', False),
    'Q-combined': ('tonal-rich', True),
    'T-charcoal': ('tonal-grey', True),
}
FROZEN_MODES={80:("P-roof-mast",),96:("P-roof-mast","Q-combined","T-charcoal"),112:("Q-combined","T-charcoal"),128:("Q-combined","T-charcoal")}


def roof_mast_height(n, mode):
    """Existing collier selection policy, distinct from reusable mast geometry."""
    return ({80:7.5,96:9.5,112:11.8,128:13.0} if mode in ('Q-combined','T-charcoal') else {80:5.4,96:6.7,112:8.2,128:9.5})[n]


def prepare(r, mode, n):
    colour, cargo = MODES[mode]
    r.update(r23_mode=mode, r23_size=n)
    roof = max((p for p in r['preview_parts'] if p['name'] in ('wheelhouse','crown-bridge')), key=top)
    roof['r23_roof'] = colour
    node = next(q for q in r['house_graph']['nodes'] if q['id']==roof['name'])
    node['part']['r23_roof'] = colour
    return cargo


def add_equipment(r,parts,deck,cy,spec):
 colour,cargo=MODES[r['r23_mode']];n=r['r23_size'];roof=max((p for p in parts if p['name'] in ('wheelhouse','crown-bridge')),key=top)
 def solid(target,name,x,y,z,dx,dy,h,role):
  p=rect(name,x-dx/2,x+dx/2,y-dy/2,y+dy/2,z-.035,z+h);p['r23_role']=role;target.append(p)
 def mast(prefix,x,y,z,h):
  if r['overlays'].get('gear'):solid(spec['gear_solids'],prefix+'-foot',x,y,z,1.7,1.7,.58,'foot')
  solid(spec['mast_solids'],prefix+'-shaft',x,y,z+.54,1.18,1.18,h*.55,'shaft')
  cross=.7
  spec['mast_lines'].extend([([x,y,z+h*.54],[x,y,z+h],1,65),([x,y-cross,z+h*.78],[x,y+cross,z+h*.78],1,5),([x,y,z+h-.65],[x,y,z+h],1,67)])
 from ..composition.roof_fittings import roof_equipment
 height=roof_mast_height(n,r['r23_mode'])
 if 'reference_wheelhouse' in roof:
  from ..composition.reference_wheelhouse import selected
  eq=selected(roof).equipment(roof,gear=bool(r['overlays'].get('gear')),masts=bool(r['overlays'].get('masts')))
 else:
  eq=roof_equipment(roof,height=height,gear=bool(r['overlays'].get('gear')),masts=bool(r['overlays'].get('masts')))
 for layer in ('gear_solids','mast_solids'):spec[layer].extend(eq[layer])
 if cargo and r['overlays'].get('masts'):
  xx=r['r23_cargo_x'];zz=deck(xx);h=r['r18']['mast_height']*.89
  for aa,bb,_,_ in r['study_equal_holds']:assert xx+.85<aa or xx-.85>bb
  for p in parts:
   if bottom(p)<zz+h and top(p)>zz:assert footprint(p).intersection(box(xx-.85,cy-.85,xx+.85,cy+.85)).area<1e-7,(n,p['name'])
  mast('r23-cargo-mast',xx,cy,zz,h)
 return spec

def roof_paint(pix,hits,norm,world,parts):
 from ..composition import roof_shader
 for i,p in enumerate(parts,1):
  mode=p.get('r23_roof')
  if not mode:continue
  roof=(hits==i)&(norm[...,2]>.88)
  if 'reference_wheelhouse' in p:
   from ..composition.reference_wheelhouse import selected
   selected(p).paint_roof(pix,roof,world,p)
  else:
   roof_shader.paint(pix,roof,world,p['box'])
