"""Collier face decals, adapted for tanker weather-deck perimeters."""
import numpy as np
from .collier_g2_decals import paint_faces as collier_paint
from .aperture_layout import interior4 as inner
from .rail_ownership import funnel_occlusion_rim

def paint_faces(pixels,hits,normals,world,parts,landing,**kw):
    if any(p['name']=='accommodation' for p in parts):
        from .gcv_g2_decals import paint_faces as gcv_paint
        w=gcv_paint(pixels,hits,normals,world,parts,landing,**kw)
    else:w=collier_paint(pixels,hits,normals,world,parts,landing,**kw)
    for i,p in enumerate(parts,1):
        if 'box' not in p or p['name']=='wheelhouse' or p.get('island_foundation'):continue
        roof=(hits==i)&(normals[...,2]>.9);deck=roof&np.isin(pixels,[71,72,109,110]);pixels[funnel_occlusion_rim(roof,deck&~inner(roof),hits,world,p,parts)]=13
    return w
