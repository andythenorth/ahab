"""Reviewed face-owned wheelhouse decal grammar."""
import os, json
from ..composition import materials
import numpy as np
from .structure_shader import legacy_or_view_tones

FROZEN_MODES = {80: 'D', 96: 'D', 112: 'C', 128: 'C'}

def prepare(recipe, size):
    mode = FROZEN_MODES[size]
    cab = next(p for p in recipe['preview_parts'] if p['name'] == 'wheelhouse')
    cab['r26_mode'] = mode
    cab['r26_label'] = recipe['reviewed_arrangement']
    node = next(p for p in recipe['house_graph']['nodes'] if p['id'] == 'wheelhouse')
    node['part'].update(r26_mode=mode, r26_label=cab['r26_label'])
    recipe['r26_mode'] = mode
    return recipe

# Compatibility exports for existing consumers of the reviewed fitter.
from ..composition.face_apertures import patterns, layout, paint as paint_apertures


def paint(pix,hits,norm,world,parts,windows,heading=None):
    cab=next((p for p in parts if p['name']=='wheelhouse' and p.get('r26_mode')),None)
    if cab is None:return
    own=hits==parts.index(cab)+1;wall=own&(abs(norm[...,2])<.25)
    def audit(axis,sign,face,ps,z):
        rr,cc=np.where(face); record=dict(label=cab.get("r26_label"),axis=axis,sign=sign,face_width=int(np.ptp(cc)+1),face_height=int(np.ptp(rr)+1),panes=[list(p) for p in ps],left=int(cc.min()),right=int(cc.max()),top_z=[float(z[r,c:c+w].mean()) for r,c,w,h,d in ps]);
        with open(os.environ["R26_AUDIT"]+str(os.getpid())+".jsonl","a") as f:f.write(json.dumps(record)+"\n")
    callback=audit if os.environ.get("R26_AUDIT") else None
    if 'reference_wheelhouse' in cab:
        from ..composition.reference_wheelhouse import selected
        selected(cab).paint_walls(pix,windows,part=cab,visible=own,normals=norm,world=world,heading=heading,audit=callback)
    else:
        tone=legacy_or_view_tones(norm,heading);materials.get('house.'+('timber' if cab['r15_finish']=='ochre' else cab['r15_finish'])).apply(pix,wall,normals=norm,heading=heading);windows[wall]=False
        paint_apertures(pix,windows,visible=own,normals=norm,world=world,mode=cab['r26_mode'],audit=callback,heading=heading)
