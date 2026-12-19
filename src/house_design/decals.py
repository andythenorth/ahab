"""Paint role-specific details on visible projected faces."""
from .aperture_layout import clearance4
from .navigation_lights import housed_centres, paint_lamp
from ..composition.decals import paint_access, paint_recess
from .material_profiles import DECK_BROWN, DECK_NEUTRAL, DECK_BROWN_CONTRAST, STEAM_ROOF
import numpy as np
from .aperture_layout import interior4 as _interior
from ..composition.decals import paint_glazing, paint_window, paint_fitted, get as decal

MAIL_CABIN_FRACTIONS = (.10,.55)
MAIL_CABIN_PHASE = 1.1
MAIL_CABIN_PITCH = 3.45
MAIL_CABIN_OPENING = 1.8

# Compatibility view for historical recipes and study callers.
ROOF = {"steam-deck": DECK_NEUTRAL, "steam-roof": STEAM_ROOF, "deck": DECK_BROWN,
        "warm": DECK_BROWN_CONTRAST, "cargo-grey": DECK_NEUTRAL}


def _span(mask):
    xs = np.flatnonzero(mask)
    if not xs.size:
        return xs
    return max(np.split(xs, np.flatnonzero(np.diff(xs) != 1)+1), key=len)




def _row_columns(span, width, gap, reserved):
    free = span[~reserved[span]]
    painted = []
    for group in np.split(free, np.flatnonzero(np.diff(free) != 1)+1):
        count = (len(group)+gap)//(width+gap)
        if not count:
            continue
        used = count*width+(count-1)*gap
        start = (len(group)-used)//2
        for j in range(count):
            a = start+j*(width+gap)
            cols = group[a:a+width]
            painted.append(int(cols[0]))
    return painted


def paint_faces(pixels, hits, normals, world, parts, landing, *, grouped_family=None, deck_colour="warm", funnel_rail_clearance=False, storeys_by_part=None, physical_funnel_rails=False, physical_roof_perimeters=False, audit=None, navigation=None, decal_heading=None):
    """Paint before equipment occlusion. Inputs are visible IDs and hull-local hits.

    Reserve door and light spans before placing windows. The returned
    window mask lets the normal hint pass keep paint off the glazing.
    """
    windows = np.zeros(hits.shape, bool)
    from ..composition.materials import ROOF_MATERIALS, get as material
    from .structure_shader import funnel_rail_exclusion
    clear = funnel_rail_exclusion(hits,normals,world,parts,casing=funnel_rail_clearance in ("casing","strict"),strict=funnel_rail_clearance=="strict") if funnel_rail_clearance else np.zeros_like(hits,dtype=bool)
    for i, part in enumerate(parts, 1):
        if part.get('production_component'):
            from ..composition.components import get
            windows |= get(part['production_component']).apply(pixels,part=part,visible=hits==i,normals=normals,world=world,heading=decal_heading)
            continue
        spec = part.get('house_decals')
        if not spec:
            continue
        visible = hits == i
        roof = visible & (normals[...,2] > .9)
        if spec.get('roof') in ROOF_MATERIALS:
            inside = _interior(roof)
            if inside.any() or (funnel_rail_clearance=="strict" and (roof & clear).any()):
                if physical_roof_perimeters:
                    from .rail_ownership import physical_perimeter_rim
                    rim=roof & ~inside
                    inside |= rim & ~physical_perimeter_rim(roof,rim,world,part)
                elif physical_funnel_rails:
                    from .rail_ownership import funnel_occlusion_rim
                    rim=roof & ~inside
                    inside |= rim & ~funnel_occlusion_rim(roof,rim,hits,world,part,parts)
                pixels[roof & ~clear] = 13
                deck_mask = inside | (roof & clear)
                y,x = np.where(deck_mask)
                material(ROOF_MATERIALS[spec['roof']]).apply(pixels, deck_mask, parity=(x+y)%2)
        if spec.get('roof') == 'weather-deck':
            x,y,z = world.transpose(2,0,1)
            outline=np.asarray(spec['side_outline'])
            left=np.interp(x,outline[:,0],outline[:,1]); right=np.interp(x,outline[:,0],outline[:,2])
            edge=np.minimum(y-left,right-y)
            # A solid pale edge stands in for railings at sprite scale.
            deck=roof & ((edge>=spec['edge_inset']) | clear)
            pixels[roof & ~clear]=13
            rr,cc=np.where(deck)
            material('deck.brown' if deck_colour=='warm' else 'deck.neutral').apply(pixels,deck,parity=(rr+cc)%2)
            continue
        facade = spec.get('facade')
        if facade == 'mail-end-ports':
            a,b,l,r,z0,z1=part['box']; x,y,z=world.transpose(2,0,1)
            side=visible & (abs(normals[...,1])>.55) & (abs(normals[...,2])<.2)
            # Each port is at most one pixel, with physical edge margins.
            for sign in (-1,1):
                chosen=[]
                for t in np.arange(a+1.55,b-1.0,spec.get('port_pitch',3.4)):
                    target=z1-min(1.25,spec.get('port_height',2.6)*.48)
                    avail=side & (normals[...,1]*sign>.55) & (abs(x-t)<1.0) & (abs(z-target)<.65) & (x>a+.6) & (x<b-.6)
                    if not avail.any():continue
                    cost=(x-t)**2+2*(z-target)**2; rr,cc=np.unravel_index(np.where(avail,cost,np.inf).argmin(),cost.shape)
                    if any(max(abs(rr-u),abs(cc-v))<2 for u,v in chosen):continue
                    windows |= paint_fitted(decal("porthole.single"),pixels,int(rr),int(cc),face=side,normals=normals,heading=decal_heading);chosen.append((rr,cc))
            continue
        if spec.get('steam_glazing'):
            from . import steam_glazing, steam_mail
            if spec['steam_glazing'] not in steam_glazing.STYLES:
                steam_mail.finish(pixels,visible,normals,world,part)
            windows |= steam_glazing.paint(pixels, visible=visible, normals=normals, world=world, part=part,heading=decal_heading)
            continue
        if facade == 'full-storey-bulwark':
            a,b,top = spec['saloon_span_top']
            x,y,z = world.transpose(2,0,1)
            side = visible & (abs(normals[...,1])>.82) & (abs(normals[...,2])<.2)
            u=(x-a)/(b-a)
            panes=side & (u>.07)&(u<.94)&~((u>.44)&(u<.49)) & ((x-a-2.)%3.65<2.1)&(z>top-2.5)&(z<top-.65)
            if spec.get('centred_storey'):
                profile=np.asarray(spec['centred_storey']); base=np.interp(x,profile[:,0],profile[:,1]); wall_top=part['box'][5]
                height=wall_top-base; centre=(base+wall_top)*.5
                half=np.minimum(.95,np.maximum(.42,height*.30))
                panes=side & (u>.07)&(u<.94)&~((u>.44)&(u<.49)) & ((x-a-2.)%3.65<2.1)&(abs(z-centre)<half)
            paint_glazing(pixels,panes,normals,heading=decal_heading)
            windows |= panes
            continue
        if spec.get('roof') == 'aft-terrace':
            aft = world[...,0] > part['box'][1]-5.4
            pixels[_interior(roof) & aft] = 73
        if spec.get('roof') == 'bridge-marker':
            pixels[roof] = 42
            pixels[_interior(roof)] = 43
        if grouped_family and facade in ('lower-mail', 'lower-pax', 'saloon'):
            windows |= _grouped_bays(pixels, visible, normals, world, part, facade, grouped_family, audit=audit, decal_heading=decal_heading, reserved_bay=(navigation or {}).get("reserved_bay") if part["name"]=="upper-saloon" else None)
            continue
        if facade:
            a,b,left,right,base,top=part['box']
            x,y,z=world.transpose(2,0,1)
            lateral=visible & (abs(normals[...,1])>.88) & (abs(normals[...,2])<.2)
            forward=visible & (normals[...,0]<-.64) & (abs(normals[...,2])<.2)
            end=visible & (abs(normals[...,0])>.85) & (abs(normals[...,2])<.2)
            if facade=='wheelhouse':
                panes=(forward & (y>left+.6) & (y<right-.6) & ((y-left-.6)%2.8<2.0))
                panes|=lateral & (x>a+.65) & (x<b-.7) & ((x-a-.65)%3.0<2.0)
                panes&=(z>top-2.55)&(z<top-.50)
                paint_glazing(pixels,panes,normals,heading=decal_heading,highlight=z>top-1.54)
                windows|=panes
                for sign in ((-1,1) if spec.get('lights',True) and navigation is None else ()):
                    eligible=lateral&(normals[...,1]*sign>.88)&~clearance4(windows)
                    light=housed_centres(eligible)&(abs(x-a-1.0)<3.0)&(abs(z-base-.68)<.73)
                    if light.any():
                        rr,cc=np.unravel_index(np.where(light,(x-a-1.0)**2+(z-base-.68)**2,np.inf).argmin(),light.shape)
                        index=183 if sign<0 else 94
                        if audit is None or not audit.get('suppress_generic_lights'):
                            paint_lamp(pixels,int(rr),int(cc),index,eligible)
                        if audit is not None:audit["lights"].append((rr,cc,index,[int(cc)-1,int(cc)+1],part["name"]))
                continue
            if facade in ('lower-mail','lower-pax','saloon'):
                regular=facade!='lower-mail'
                margin=2.8 if facade.startswith('lower') else 1.5
                pitch,opening=(3.8,2.25) if regular else (4.2,1.65)
                usable=(x>a+margin)&(x<b-margin)
                bay=spec.get('access')=='short-bay'
                if bay:
                    bay_length=spec.get('bay_length',7.2)
                    baymask=lateral & (x>b-bay_length)&(x<b-.8)&(z>base+.35)&(z<top-.48)
                    pixels[baymask]=7
                    usable&=x<b-bay_length-1.25
                panes=lateral & usable & ((x-a-margin)%pitch<opening) & (z>top-2.55)&(z<top-.85)
                paint_glazing(pixels,panes,normals,heading=decal_heading,highlight=z>top-1.68)
                windows|=panes
                if spec.get('access')=='end-door':
                    ym=(left+right)*.5
                    door=end & (abs(y-ym)<.78)&(z>base+.60)&(z<base+3.05)
                    paint_access(pixels,door,legacy_high=z>=base+1.43)
                    if audit is not None:audit["doors"] |= door
                continue
        for axis in (0,1):
            face = visible & (abs(normals[...,axis]) > .85) & (abs(normals[...,2]) < .2)
            ys = np.flatnonzero(face.any(axis=1))
            if len(ys) < 2:
                continue
            y = int(ys[len(ys)//3])
            span = _span(face[y])
            if len(span) < 4:
                continue
            passage = spec.get('passage')
            if axis == 1 and passage and len(ys) >= 3:
                start, end = passage['span']
                wall = face & (world[...,0] >= start) & (world[...,0] <= end)
                if np.count_nonzero(wall[y]) >= 6:
                    pixels[wall] = 5
                    if passage.get('post'):
                        columns = np.flatnonzero(wall[y])
                        x = columns[len(columns)//2]
                        pixels[wall[:,x],x] = 11
                        face[:,x] = False
            spare = np.zeros(hits.shape[1], bool)
            if axis == 1 and spec.get('running_light') and len(span) >= 6 and navigation is None:
                indices=np.flatnonzero(housed_centres(face)[y])
                if len(indices):
                    a=int(indices[np.argmin(world[y,indices,0])])
                    port=normals[y,a,1]<0;index=183 if port else 94
                    if audit is None or not audit.get('suppress_generic_lights'):
                        paint_lamp(pixels,int(y),a,index,face)
                    if audit is not None:audit["lights"].append((y,a,index,[a-1,a+1],part["name"]))
                    spare[max(0,a-2):a+3]=True
            door = spec.get('door')
            if door == ('end' if axis == 0 else 'side') and len(ys) >= 3:
                bottom = int(ys[-1])
                for x in span[1:-1]:
                    if x < 1 or x + 1 >= face.shape[1]:
                        continue
                    if bottom+1 >= face.shape[0] or not landing[bottom+1,x-1:x+2].any():
                        continue
                    if spare[x-1:x+2].any() or not face[bottom-2:bottom+1,x].all():
                        continue
                    if not (face[bottom-1,x-1] and face[bottom-1,x+1]):
                        continue
                    paint_fitted(decal("door.panelled-1x3"),pixels,bottom-2,int(x),face=face)
                    if audit is not None:audit["doors"][bottom-2:bottom+1,x]=True
                    spare[x-1:x+2] = True
                    break
            if spec.get('glazing') in ('bridge','cabin'):
                width = 2 if spec['glazing']=='bridge' and len(span)>=7 else 1
                for col in _row_columns(span[1:-1],width,1 if spec["glazing"]=="bridge" else 2,spare):
                    windows |= paint_window(pixels,y,col,width,1,face=face,normals=normals,heading=decal_heading)
    return paint_ferry_faces(pixels,hits,normals,world,parts,windows,grouped_family=grouped_family,rail_clear=clear,storeys_by_part=storeys_by_part,decal_heading=decal_heading)


def paint_ferry_faces(pixels,hits,normals,world,parts,windows,*,grouped_family=None,rail_clear=None,storeys_by_part=None,decal_heading=None):
 from ..composition.materials import get as material
 x,y,z=world.transpose(2,0,1)
 for i,p in enumerate(parts,1):
  sp=p.get('ferry_decal')
  if not sp:continue
  a,b,l,r,z0,z1=p['box'];v=hits==i;side=v&(abs(normals[...,1])>.86)&(abs(normals[...,2])<.22);end=v&(abs(normals[...,0])>.72)&(abs(normals[...,2])<.22);roof=v&(normals[...,2]>.88);role=sp['role'];h=z1-z0
  if role=='vehicle':
   pixels[side&(z>z1-.62)]=10;vents=side&(x>a+1.5)&(x<b-1.5)&((x-a-1.5)%8<4.1)&(z>z0+h*.48)&(z<z0+h*.74);paint_recess(pixels,vents)
  elif role in ('saloon','bridge'):
   levels=(storeys_by_part or {}).get(p['name'], ((z0,z1),))
   for base,upper in levels:
    _paint_ferry_storey(pixels,windows,p,sp,role,grouped_family,v,side,end,normals,world,base,upper,decal_heading=decal_heading)
  if sp.get('roof'):
   inside=_interior(roof);inside |= roof & rail_clear if rail_clear is not None else False;pixels[roof & ~rail_clear if rail_clear is not None else roof]=12;rr,cc=np.where(inside);material('deck.brown' if sp['roof']=='warm' else 'deck.neutral').apply(pixels,inside,parity=(rr+cc)%2)
 return windows


def _paint_ferry_storey(pixels,windows,p,sp,role,grouped_family,v,side,end,normals,world,z0,z1,*,decal_heading=None):
 """Paint an occupied interval, not the entire bounding envelope.

 Keep the reviewed horizontal cadence and native vertical margins. Each
 interval has independent aperture placement; roof treatment stays outside.
 """
 a,b,l,r,_,_=p['box'];x,y,z=world.transpose(2,0,1);h=z1-z0
 if role=='saloon' and grouped_family:
  level_part=dict(p,box=[a,b,l,r,z0,z1]);windows|=_grouped_bays(pixels,v,normals,world,level_part,'saloon',grouped_family,allow_door=False,decal_heading=decal_heading)
 elif role=='saloon':
  margin=1.6;pitch=4.5 if b-a>22 else 3.8;opening=2.5 if b-a>22 else 2.05;dx=b-2.35
  if sp.get("glazing")=="wide":pitch+=.65;opening+=.45
  elif sp.get("glazing")=="paired":pitch=3.5;opening=1.85
  # Only reserve an end door where it can read as an opening.
  if b-a<7:dx=b+.65
  panes=side&(x>a+margin)&(x<dx-2.1)&((x-a-margin)%pitch<opening)&((sp.get("glazing")!="paired")|(((x-a-margin)//pitch)%3!=2))&(z>z1-2.6)&(z<z1-.8)&(z>z0+.65);paint_glazing(pixels,panes,normals,heading=decal_heading,highlight=z>z1-1.65);windows|=panes
  if h>=2.8 and b-a>=8:
   door=side&(abs(x-dx)<.8)&(z>z0+.25)&(z<min(z0+2.6,z1-.5));paint_access(pixels,door,legacy_high=z>=z0+.75)
  panes=end&(y>l+.9)&(y<r-.9)&((y-l-.9)%3.8<1.65)&(z>z1-2.3)&(z<z1-.9)&(z>z0+.7);paint_glazing(pixels,panes,normals,heading=decal_heading);windows|=panes
 elif role=='bridge':
  ends=end if sp.get('double') else end&(normals[...,0]<-.65)
  bp=3.1 if sp.get('glazing')=='wide' else 2.8; bw=2.05 if sp.get('glazing')=='wide' else 1.85
  panes=(ends&(y>l+.55)&(y<r-.55)&((y-l-.55)%bp<bw))|(side&(x>a+.6)&(x<b-.6)&((x-a-.6)%3<1.95));panes&=(z>z1-2.6)&(z<z1-.48)&(z>z0+.4);paint_glazing(pixels,panes,normals,heading=decal_heading,highlight=z>z1-1.5);windows|=panes


def _grouped_bays(pixels, visible, normals, world, part, role, family, *, allow_door=True, audit=None, reserved_bay=None,decal_heading=None):
    """Project the selected composed-bay study onto eligible visible walls."""
    a,b,_,_,base,top=part['box']
    x,_,z=world.transpose(2,0,1)
    wall=visible & (abs(normals[...,2])<.1)
    side=wall & (abs(normals[...,1])>.92)
    span=b-a
    u=(x-a)/span
    panes=np.zeros_like(visible)
    if role=='saloon' and family=='pax':
        ranges=[(.075,.43),(.53,.88)]
        for start,stop in ranges:
            start,stop=a+span*start,a+span*stop
            n=max(1,int((stop-start)/3.4))
            pitch=(stop-start)/n
            selected=side & (x>=start)&(x<stop) & ((x-start)%pitch<pitch*.69)
            panes|=selected & (z>=base+.87)&(z<=top-.45)
            sill=selected & (z>base+.42)&(z<base+.87)
            pixels[sill]=12
        paint_glazing(pixels,panes,normals,heading=decal_heading,highlight=z>top-1.18)
    elif role=='saloon':
        # Passenger cabin ahead; the solid aft bay reads as service space.
        panes=side & (u>MAIL_CABIN_FRACTIONS[0])&(u<MAIL_CABIN_FRACTIONS[1])&((x-a-MAIL_CABIN_PHASE)%MAIL_CABIN_PITCH<MAIL_CABIN_OPENING)&(z>base+.85)&(z<top-.55)
        if reserved_bay is not None:
            panes &= ~((x>=reserved_bay[0]) & (x<reserved_bay[1]))
        paint_glazing(pixels,panes,normals,heading=decal_heading,highlight=z>top-1.17)
        if allow_door and span>=8:
            # Single framed recess terminating the wall at the usable lower roof.
            frame=side & (abs(x-b+2.1)<1.03) & (z>=base+.18)&(z<min(top-.4,base+2.72))
            door=frame & (abs(x-b+2.1)<.62) & (z<min(top-.58,base+2.24))
            pixels[frame]=12
            paint_access(pixels,door,legacy_high=z>base+1.4)
            if audit is not None:audit["doors"] |= frame
    else:
        # Passenger lower hull gets discrete portholes. Mail gets one cabin group.
        if family=='pax':
            uok=(u>.11)&(u<.89)
            cadence=5.8
        else:
            uok=(u>.15)&(u<.37)
            cadence=4.6
        if part.get('house_decals',{}).get('centred_storey'):
            profile=np.asarray(part['house_decals']['centred_storey']); base=np.interp(x,profile[:,0],profile[:,1]); height=top-base; centre=(base+top)*.5
            half=np.minimum(.95,np.maximum(.42,height*.30))
            panes=side & (u>.07)&(u<.94)&~((u>.44)&(u<.49)) & ((x-a-2.)%3.65<2.1)&(abs(z-centre)<half)
        elif part.get('house_decals',{}).get('steam_refined'):
            cadence=3.65 if family=='pax' else 5.2
            it=part.get('house_decals',{}).get('steam_iterated')
            if it and family=='pax':
                uok=(u>.07)&(u<.94)&~((u>.44)&(u<.49))
            panes=side & uok & ((x-a-2.0)%cadence<((2.1 if it else 1.65) if family=='pax' else 1.1)) & (z>top-(2.5 if it and family=='pax' else 2.05))&(z<top-.65)
        else:
            panes=side & uok & ((x-a-2.0)%cadence<1.25) & (z>=base+1.60)&(z<base+2.55)
        paint_glazing(pixels,panes,normals,heading=decal_heading)
    return panes
