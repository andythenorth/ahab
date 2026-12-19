"""Reviewed R25, face-owned upper poop materials."""
import numpy as np
from ..composition.decals import paint_fitted,get as decal
from .structure_shader import legacy_or_view_tones

def paint(pix,hits,norm,world,parts,heading=None):
 x,y,z=world.transpose(2,0,1);tone=legacy_or_view_tones(norm,heading)
 for i,p in enumerate(parts,1):
  style=p.get('r25_finish')
  if not style:continue
  v=hits==i;roof=v&(norm[...,2]>.88);wall=v&~roof;a,b,l,u,z0,z1=p['box'];edge=np.minimum.reduce([x-a,b-x,y-l,u-y])
  ramp={'timber':(107,109,110),'casing':(4,6,8),'cabin':(5,7,9),'low-cabin':(5,7,8),'service':(5,7,8),'skylight':(3,5,8),'vent':(8,11,13)}[style]
  pix[roof]=ramp[1];pix[roof&(y>(l+u)/2)]=ramp[2];pix[roof&(edge<.55)]=ramp[0]
  if style in ('service','skylight','vent'):
   pix[wall]=np.asarray([9,11,13] if style=='service' else [5,8,11] if style=='skylight' else [6,9,12])[tone[wall]]
  if style=='skylight':
   pane=roof&(edge>.45);pix[pane]=np.where(np.abs((x[pane]-a)%2.2-1.1)<.35,9,4)

  if style=='low-cabin':
   pix[wall]=np.asarray([9,11,13])[tone[wall]]
   side=wall&(abs(norm[...,1])>.85);safe=side&(x>a+.8)&(x<b-.8)&(z>z0+.3)&(z<z1-.4)
   for t in (a+(b-a)*.33,a+(b-a)*.67):
    for sign in (-1,1):
     eligible=safe&(norm[...,1]*sign>.85)&(abs(x-t)<.9)
     if eligible.any():
      rr,cc=np.unravel_index(np.where(eligible,abs(x-t)+abs(z-(z0+z1)/2),np.inf).argmin(),v.shape);paint_fitted(decal("porthole.single"),pix,int(rr),int(cc),face=eligible,normals=norm,heading=heading)


def prepare(r, mode):
    """Apply reviewed G/H to 112px R20 upper machinery decks only.

    E retains the study's exact fitting positions. A has a shorter forward
    weatherdeck, so the same fittings are packed transversely into its span.
    """
    import copy
    from .operations import top
    assert mode in ('G-low-cabin', 'H-open-poop')
    parts=r['preview_parts']; nodes=r['house_graph']['nodes']
    by={p['name']:p for p in parts}
    m=by['aft-machinery']; c=by['boiler-casing']; stack=by['funnel-stack']
    a,b,l,u,z0,z1=c['box']; cy=(l+u)/2; cx,_,_,rad,_=stack['cylinder']; base=top(m)
    def sync(p):
        next(q for q in nodes if q['id']==p['name'])['part']=copy.deepcopy(p)
    def add(name,bounds,style):
        p=dict(name=name,box=list(bounds),ch=.15,window=False,r25_finish=style)
        parts.append(p); nodes.append(dict(id=name,on='aft-machinery',part=copy.deepcopy(p)))
    def remove(p):
        parts.remove(p); nodes[:]=[q for q in nodes if q['id']!=p['name']]
    m['r25_finish']='timber'; sync(m)
    c['r25_finish']='casing'; c['box'][0]=cx-rad-1.05; sync(c)
    # E is the original study, A fits the same equipment across the narrow deck.
    if c['box'][0]-a>=7.35:
        sa,sb,va,vb=a+.6,a+5.3,a+5.7,a+7.0
    else:
        sa,sb=a+.45,c['box'][0]-.40
        va,vb=(sa+sb)/2-.65,(sa+sb)/2+.65
    add('r25-deck-skylight',(sa,sb,cy-2.1,cy+2.1,base-.08,base+1.25),'skylight')
    for sign in (-1,1):
        y=cy+sign*3.35
        add('r25-deck-vent-'+str(sign),(va,vb,y-.65,y+.65,base-.08,base+2.0),'vent')
    cab=by.get('aft-service-cabin'); locker=by.get('aft-locker')
    if mode=='G-low-cabin':
        assert cab is not None and locker is None
        cab['box'][5]-=.8; cab['r25_finish']='low-cabin'; sync(cab)
    else:
        # B5 already has the open deck; replace its original small locker
        # with the reviewed H locker, referenced to the same stern casing.
        if cab is not None:
            ca,cb,_,_,cz,_=cab['box']; remove(cab)
        else:
            ca,cb,cz=b+.4,m['box'][1]-1.4,base-.08
        if locker is not None: remove(locker)
        add('r25-aft-locker',(ca+.65,cb-.55,cy-2.3,cy+2.3,cz,cz+1.35),'service')
    r['r25_mode']=mode
    r['label']+=' / '+mode
    r['primitive_ids']['upper_poop']=mode
    return r
