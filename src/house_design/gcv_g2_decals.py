"""Face-local Gen 2 GCV decal grammar; native visibility and palette indices."""
from ..composition.decals import paint_access
from src.house_design.material_profiles import STEAM_BLACK_BODY, STEAM_LIGHT_BAND, STEAM_BUFF_BODY, STEAM_RED_BAND
import numpy as np
from ..composition.decals import paint_glazing
from ..composition.materials import get as material
from .structure_shader import legacy_or_view_tones, legacy_banded_body
from . import steam_glazing as sg
from .decals import paint_faces as native_paint
def finish_paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=native_paint(pixels,hits,normals,world,parts,landing,**kw);yy,xx=np.indices(hits.shape);x,y,z=world.transpose(2,0,1);shade=legacy_or_view_tones(normals)
 for i,p in enumerate(parts,1):
  style=p.get('finish');v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof;d=p.get('gcv_paint',{});name=p['name']
  if not style or 'box' not in p:continue
  a,b,l,r,z0,z1=p['box'];side=v&(abs(normals[...,1])>.84)&(abs(normals[...,2])<.2)
  if name=='wheelhouse':
   material('house.white' if style!='Ochre' else 'house.timber').apply(pixels,wall&~windows,normals=normals);pixels[roof]=8 if style=='Slate' else 40 if style=='Ochre' else 10;pixels[wall&~windows&(z>z1-.35)]=8
  elif d:
   outline=np.asarray(d['outline']);edge=np.minimum(y-np.interp(x,outline[:,0],outline[:,1]),np.interp(x,outline[:,0],outline[:,2])-y);inner=roof&(edge>=d['inset']);deck='deck.brown' if d['kind']=='hull' or style=='Ochre' else 'deck.neutral';pixels[roof]=141 if d['kind']=='hull' else 13;material(deck).apply(pixels,inner,parity=(xx[inner]+yy[inner])%2)
   if d['kind']!='hull':
    colors=[7,9,11] if style=='Ivory' else [105,107,109] if style=='Ochre' else [5,7,9];pixels[wall]=np.asarray(colors)[shade[wall]];pixels[wall&(z>z1-.62)]=13 if style!='Slate' else 11
    door=side&(abs(x-(a+min(2.,(b-a)*.26)))<.65)&(z>z0+.2)&(z<z0+min(2.65,(z1-z0)*.82));paint_access(pixels,door,legacy_low=71 if style=='Ochre' else 5);panes=side&~door&sg.row(x,a+2.,b,6.2,1.1,1.15)&(abs(z-(z0+z1)*.5)<.62);paint_glazing(pixels,panes,normals,heading=kw.get("decal_heading"));windows|=panes
 return windows

def hybrid_paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=finish_paint(pixels,hits,normals,world,parts,landing,**kw);x,y,z=world.transpose(2,0,1);shade=legacy_or_view_tones(normals);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof
  if p.get('stack_finish'):
   black=p['stack_finish']=='black';legacy_banded_body(pixels,wall,z,p['cylinder'],shade,STEAM_BLACK_BODY if black else STEAM_BUFF_BODY,STEAM_LIGHT_BAND if black else STEAM_RED_BAND,(.58,.71))
  elif p['name']=='wheelhouse':
   pixels[roof]=42;material("house.white").apply(pixels,wall&~windows,normals=normals)
  elif p['name'] in ('accommodation','aft-casing'):
   a,b,c,d,z0,z1=p['box'];door_or_glass=windows|np.isin(pixels,[5,16,17,18,19,70,71]);fac=wall&~door_or_glass&(z<z1-.62);pixels[fac]=np.asarray([6,8,10])[shade[fac]];pixels[wall&(z>z1-.62)]=13
 return windows

def _paint_faces(pixels,hits,normals,world,parts,landing,**kw):
 windows=hybrid_paint(pixels,hits,normals,world,parts,landing,**kw)
 x,y,z=world.transpose(2,0,1);yy,xx=np.indices(hits.shape)
 for i,p in enumerate(parts,1):
  style=p.get('cargo_decals')
  finish=p.get('weather_finish','warm')
  if not style or style=='control' or p['name'] not in ('accommodation','aft-casing'):continue
  a,b,l,r,z0,z1=p['box'];span=b-a;v=hits==i
  wall=v&(abs(normals[...,2])<.2);side=wall&(abs(normals[...,1])>.76);front=wall&(normals[...,0]<-.76)
  roof=v&(normals[...,2]>.9);outline=np.array(p['gcv_paint']['outline']);edge=np.minimum(y-np.interp(x,outline[:,0],outline[:,1]),np.interp(x,outline[:,0],outline[:,2])-y)
  interior=roof&(edge>.72)&(x>a+.6)&(x<b-.6)
  material('deck.brown' if finish=='deck' else 'deck.brown').apply(pixels,interior,parity=(xx[interior]+yy[interior])%2);pixels[roof&~interior]=13
  profile=np.array(p['decal_deck_profile']);floor=np.interp(x,profile[:,0],profile[:,1]);h=z1-floor;dz=z-floor
  shade=legacy_or_view_tones(normals)
  pixels[wall]=np.array([9,11,13] if style in ('bays','gallery') else [7,9,11],np.uint8)[shade[wall]];windows[wall]=False;pixels[wall&(z>z1-.65)]=13
  avail=wall&(h>2.4)&(dz>.05)&(z<z1-.55)
  door=side&avail&(abs(x-(a+min(2.1,span*.25)))<1.15)&(dz<np.minimum(4.0,h-.55))
  if span>11:door|=side&avail&(abs(x-(b-1.7))<1.05)&(dz<np.minimum(4.0,h-.55))
  if p['name']=='accommodation':door|=front&avail&(abs(y-(l+r)/2)<1.10)&(dz<np.minimum(4.0,h-.55))
  gallery=np.zeros_like(v);aft=a+max(4.5,span*.36);end=b-3.0
  has_gallery=style in ('bays','gallery','grey') and p['name']=='accommodation' and end-aft>=3.4
  if has_gallery:
   length=end-aft;count=max(1,min(3,int(length/3.6)));pitch=length/count
   half=min(1.35,pitch*.31) if style=='bays' else pitch/2-.52
   bay=(x>=aft)&(x<=end)&(abs((x-aft)%pitch-pitch/2)<half)
   gallery=side&avail&bay&(dz>.12)&(dz<np.minimum(4.45,h-.55))&~door
  pixels[gallery]=2;pixels[gallery&(dz<.70)]=7;paint_access(pixels,door,legacy_low=3,legacy_bright=5,legacy_high=dz>np.minimum(4.0,h-.55)-.6)
  upper=aft-.5 if has_gallery else b-2.5
  if upper>a+4.1:
   light=side&avail&sg.row(x,a+3.3,upper,5.4,1.15,.7)&(abs(dz-np.minimum(h*.65,2.65))<.65)&~door&~gallery
   paint_glazing(pixels,light,normals,heading=kw.get("decal_heading"));windows|=light
  windows|=gallery|door
 return windows


def paint_faces(pixels,hits,normals,world,parts,landing,**kw):
    from .aperture_layout import interior4 as inner
    windows=_paint_faces(pixels,hits,normals,world,parts,landing,**kw)
    x,y,z=world.transpose(2,0,1)
    shade=legacy_or_view_tones(normals)
    for i,p in enumerate(parts,1):
        v=hits==i;wall=v&(abs(normals[...,2])<.2)
        if p['name']=='wheelhouse':
            windows[v]=False; material("house.white").apply(pixels,wall,normals=normals)
            windows |= paint_gcv_fitted(pixels,v,normals,world,p,heading=kw.get("decal_heading"))
        elif 'box' in p:
            for ax in (0,1):
                for sign in (-1,1):
                    face=wall&(normals[...,ax]*sign>.83);bad=face&windows&np.isin(pixels,[16,17,18,19])&~inner(face)
                    pixels[bad]=np.asarray([9,11,13])[shade[bad]];windows[bad]=False
    return windows


def paint_gcv_fitted(pixels, visible, normals, world, p, *, heading=None):
    """Existing GCV fitted panes on an owned vertical face; no roof or wall repaint."""
    from .aperture_layout import interior4 as inner
    from ..composition.decals import paint_window
    windows=np.zeros_like(visible);wall=visible&(abs(normals[...,2])<.2);z=world[...,2]
    a,b,l,r,z0,z1=p['box']; centre=(z0+z1)/2
    for ax in (0,1):
        for sign in (-1,1):
            face=wall&(normals[...,ax]*sign>.83);safe=inner(face);band=safe&(abs(z-centre)<1.45);cols=np.flatnonzero(band.any(axis=0))
            if not len(cols):continue
            mid=(cols[0]+cols[-1])/2;choices=[]
            for start in cols:
                cs=[int(start)]
                while len(cs)<4 and cs[-1]+2 in cols:cs.append(cs[-1]+2)
                choices.append((-len(cs),abs(np.mean(cs)-mid),cs))
            for c in min(choices)[2]:
                rows=np.flatnonzero(band[:,c]);row=min(rows,key=lambda j:abs(z[j,c]-centre));top=row;h=1
                if z1-z0>=4.1:
                    other=[j for j in rows if abs(j-row)==1]
                    if other:
                        j=min(other,key=lambda j:abs(z[j,c]-centre));top=min(row,j);h=2
                windows |= paint_window(pixels,top,int(c),1,h,face=band,normals=normals,heading=heading)
    return windows
