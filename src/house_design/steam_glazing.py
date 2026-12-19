"""Face-native Gen 2 passenger glazing, in native units."""
import numpy as np
STYLES = {
 'period-regular': dict(lower_pitch=4.8,lower_width=1.20,lower_half=.63,upper_pitch=2.65,upper_width=1.55,upper_fraction=.64,grouped=False),
 'period-grouped': dict(lower_pitch=4.4,lower_width=1.35,lower_half=.72,upper_pitch=2.9,upper_width=1.65,upper_fraction=.66,grouped=True),
 'period-open': dict(lower_pitch=5.4,lower_width=1.25,lower_half=.62,upper_pitch=3.15,upper_width=2.0,upper_fraction=.70,grouped=False),
}
def apply_style(parts,style):
 if style not in STYLES: raise ValueError(style)
 for p in parts:
  d=p.get('house_decals',{})
  if d.get('facade') in ('full-storey-bulwark','lower-pax','saloon'):d['steam_glazing']=style

from .aperture_layout import row

def paint(pixels,visible,normals,world,part,*,heading=None):
 from ..composition.decals import paint_glazing
 d=part['house_decals']
 if d['steam_glazing'] in ('C1','C2','D1','D2','D3','D4'):
  from .steam_mail import paint as mail_paint
  return mail_paint(pixels,visible,normals,world,part,heading=heading)
 style=STYLES[d['steam_glazing']];role=d['facade']
 x,y,z=world.transpose(2,0,1);a,b,l,r,base,top=part['box']
 side=visible&(abs(normals[...,1])>(.82 if role=='full-storey-bulwark' else .88))&(abs(normals[...,2])<.2)
 if role!='saloon':
  if role=='full-storey-bulwark':a,b,_=d['saloon_span_top']
  if d.get('centred_storey'):
   profile=np.asarray(d['centred_storey']);base=np.interp(x,profile[:,0],profile[:,1])
  h=top-base;centre=(top+base)/2;half=np.minimum(style['lower_half'],h*.29)
  panes=side&row(x,a,b,style['lower_pitch'],style['lower_width'],2.4)&(abs(z-centre)<half)
  paint_glazing(pixels,panes,normals,heading=heading)
 else:
  h=top-base;centre=(base+top)/2;half=min(1.35,h*style['upper_fraction']/2);span=b-a
  if style['grouped'] and span>=19:
   mid=(a+b)/2;bays=row(x,a,mid-.6,style['upper_pitch'],style['upper_width'],1.3)|row(x,mid+.6,b,style['upper_pitch'],style['upper_width'],1.3)
  else:bays=row(x,a,b,style['upper_pitch'],style['upper_width'],1.4)
  panes=side&bays&(abs(z-centre)<half)
  paint_glazing(pixels,panes,normals,heading=heading,highlight=z>centre)
 return panes

PRODUCTION_STYLES=('period-regular','period-grouped')
def set_recipe_style(r,style):
 from .resolved import graph_from_parts, edit_resolved_decoration
 if r.get('geometry_source')=='house_graph':
  edit_resolved_decoration(r,lambda parts:apply_style(parts,style))
 else:
  apply_style(r['preview_parts'],style)
  r['house_graph']=graph_from_parts(r,r['preview_parts'],r['house_graph']['layout'])
 r['window_style']=style
 r['house_graph']['decal_style']=r.get('decal_style','grouped-bays')
 return r

def reroll(r,seed):
 from .operations import rng
 choices=[s for s in PRODUCTION_STYLES if s!=r.get('window_style')]
 return set_recipe_style(r,rng(seed,'pax',r['length_px'],'steam-glazing').choice(choices))
