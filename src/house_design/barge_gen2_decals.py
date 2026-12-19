"""Face-local timber, hold ribs and access fittings for Gen 2 barges."""
import copy
from ..composition import materials
from . import steam_mail, steam_glazing
import numpy as np

from . import barge_reviewed
from .surface_geometry import distpoly

def period_structure(pixels, ids, normals, local, parts, *, fore_roof=None,heading=None):
    windows = barge_reviewed.paint(pixels, ids, normals, local, parts, fore_roof=fore_roof,heading=heading)
    z = local[...,2]
    for number, part in enumerate(parts, 1):
        face = ids == number
        name = part['name']
        if name in ('wheelhouse-roof', 'fore-crew-cabin'):
            # Keep the original face shading and trim while changing the painted roof.
            for old,new in ((40,88),(41,89),(42,90),(43,91),(44,92)):
                # Green destination indices are disjoint from the red source ramp.
                pixels[face & (pixels==old)] = new
        if name in ('aft-living-cabin', 'wheelhouse', 'fore-crew-cabin'):
            # Keep the canonical glass and separate timber door finish.
            sash = face & windows
            vertical = face & (abs(normals[...,2])<.2)
            pixels[vertical & (pixels==53)] = 109
            if name == 'wheelhouse':
                lower,top = part['box'][4:]
                pixels[vertical & ~sash & (pixels==1)] = 104
                pixels[vertical & ~sash & (z<lower+1.0) & (pixels>=9) & (pixels<=13)] = 110
        elif name == 'bridge-plinth':
            roof = face & (normals[...,2]>.9)
            pixels[face] = np.where(normals[...,1][face]<0,10,11)
            pixels[roof] = 12
            if part['walkaround']:
                a,b,l,r,_,_ = part['box']
                x,y,_ = local.transpose(2,0,1)
                rim_distance = np.minimum.reduce((x-a,b-x,y-l,r-y))
                deck = roof & (rim_distance>=1.0)
                materials.get("deck.brown").apply(pixels, deck)
        elif name == 'exhaust':
            pixels[face] = np.where(normals[...,2][face]>.85, 2,
                                    np.where(normals[...,0][face]<0, 4, 5))
        elif name in ('foremast','aft-flagstaff'):
            timber = face & np.isin(pixels, [63,64,65,66,67])
            pixels[timber] = 110
    return windows

def paint(pixels, ids, normals, local, parts, *, fore_roof=None,heading=None):
    illumination = pixels.copy()
    timber = illumination.copy()
    windows = period_structure(pixels,ids,normals,local,parts,fore_roof=fore_roof,heading=heading)
    bridge = ids==2
    part = copy.deepcopy(parts[1])
    part['house_decals'] = {'facade':'wheelhouse','steam_glazing':'C1'}
    steam_mail.finish(timber,bridge,normals,local,part)
    mail_panes = steam_glazing.paint(timber, part=part, visible=bridge, normals=normals, world=local,heading=heading)
    timber[mail_panes] = np.where(illumination[mail_panes]<8,105,
                                 np.where(illumination[mail_panes]<11,108,110))
    pixels[bridge & ~windows] = timber[bridge & ~windows]

    x,y,_ = local.transpose(2,0,1)
    for number,part in enumerate(parts,1):
        name=part['name']
        if name not in ('hold-port','hold-starboard'):
            continue
        start,_,left,right,_,_=part['box']
        edge=left if name=='hold-port' else right
        wall=(ids==number)&(abs(normals[...,1])>.9)&np.isclose(y,edge)
        pixels[wall & (np.mod(x-start-2,5.0)<1.0)] = 6
    if any(part['name'].startswith('access-step-') for part in parts):
        roof=(ids==1)&(normals[...,2]>.9)
        rim=roof & (distpoly(x,y,parts[0]['poly'])<1.1)
        pixels[rim]=13
        for number,part in enumerate(parts,1):
            name=part['name']
            if not name.startswith('access-'):
                continue
            visible=ids==number
            top=visible & (normals[...,2]>.9)
            step=name.startswith('access-step-')
            pixels[visible]=8 if step else 108
            pixels[top]=11 if step else 12
    return windows
