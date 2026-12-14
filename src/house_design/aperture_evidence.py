"""Diagnostic evidence for the conventional painter's returned mask.

The legacy mask can include stairs, ports and other protected details; it
is not an exhaustive or typed record of doors/windows. Record observations,
not pass/fail certification. The local floor profile is more precise than
an occupied bounding envelope on sheer-following houses.
"""
import numpy as np
from .resolved import authored_storey_intervals


def inspect_aperture_mask(recipe, parts, hits, normals, world, mask):
    intervals = authored_storey_intervals(recipe) or {}
    rows = []
    for i, part in enumerate(parts, 1):
        name = part['name']
        if name not in intervals:
            continue
        own = mask & (hits == i)
        wall = own & (abs(normals[..., 2]) < .25)
        x, _, z = world.transpose(2, 0, 1)
        inside = np.zeros_like(mask)
        for lo, hi in intervals[name]:
            inside |= (z >= lo-1e-7) & (z <= hi+1e-7)
        profile = part.get('house_decals', {}).get('centred_storey')
        if profile:
            p = np.asarray(profile)
            inside &= z >= np.interp(x,p[:,0],p[:,1])-1e-7
        rows.append(dict(component=name, masked_pixels=int(own.sum()),
                         nonwall_pixels=int((own & ~wall).sum()),
                         wall_pixels_outside_envelope=int((wall & ~inside).sum()),
                         floor_source='centred_storey' if profile else 'authored-envelope',
                         status='observed' if own.any() else 'unchecked'))
    return dict(components=rows, mask_kind='legacy-protected-details',
                door_window_separation='unchecked',
                unassigned_mask_pixels=int((mask & ~np.isin(hits, [i for i,p in enumerate(parts,1) if p['name'] in intervals])).sum()))
