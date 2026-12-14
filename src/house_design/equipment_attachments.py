"""Graph-owned fixed equipment with explicit roof-relative reference coordinates.

The authored equipment remains the immutable reference, preserving line order,
float values and overlay behaviour. Resolve before filtering overlays. This is
not a clearance solver or a general affine transformation of cargo gear.
"""
from copy import deepcopy
from math import isfinite

from ..component_geometry import translate_vertical
from collections import Counter
import numpy as np

KEYS = ('gear_solids', 'mast_lines', 'gear_lines')


def attachment(owner, part, equipment, starts):
    """Capture records appended since starts, at the owner's authored roof."""
    return dict(owner=owner, roof_z=part['box'][5], records={
        key: list(range(starts[key], len(equipment[key]))) for key in starts
        if len(equipment[key]) > starts[key]})


def roof_centre(part):
    a,b,l,r,*_=part['box']
    return [(a+b)/2,(l+r)/2]


def mast_attachment(owner, part, records):
    """Independent roof mast and optional foot move with the support in plan.

    Cargo-serving booms are deliberately excluded: their targets have a
    separate reservation/clearance contract.
    """
    if set(records)-{'mast_lines','gear_solids'}:
        raise ValueError('Roof mast cannot include cargo-serving gear lines')
    return dict(owner=owner,roof_z=part['box'][5],roof_xy=roof_centre(part),records=records)


def translate_mast_foot(part,dx,dy):
    """Rigid plan motion for native foot solids, retaining geometry order."""
    if 'box' in part:
        for i,d in enumerate((dx,dx,dy,dy)):
            if d:part['box'][i]+=d
    if 'cylinder' in part:
        for i,d in enumerate((dx,dy)):
            if d:part['cylinder'][i]+=d
    if 'poly' in part:
        part['poly']=(np.asarray(part['poly'],dtype=float)+[dx,dy]).tolist()
    if 'sweep' in part:
        part['sweep']=(np.asarray(part['sweep'],dtype=float)+[dx,dy,0]).tolist()


def resolve(recipe, equipment, parts=None):
    """Return a private equipment copy with declared roof-relative offsets.

    Legacy recipes without attachments retain their original fixed coordinates.
    The optional roof_xy declaration permits rigid plan motion only for
    independent mast groups. Legacy and cargo-serving groups retain fixed
    longitudinal and transverse coordinates (including boom reach).
    """
    result = deepcopy(equipment)
    groups = recipe.get('house_graph', {}).get('equipment_attachments')
    if groups is None or recipe.get('geometry_source') != 'house_graph':
        return result
    if parts is None:
        from .resolved import recipe_graph_parts
        parts = recipe_graph_parts(recipe)
    counts=Counter(p['name'] for p in parts)
    by_name = {p['name']: p for p in parts if counts[p['name']]==1}
    used = set()
    for group in groups:
        owner = group['owner']
        part = by_name.get(owner)
        if part is None or 'box' not in part or not isfinite(group['roof_z']):
            raise ValueError(f'Invalid equipment attachment owner: {owner}')
        delta = part['box'][5] - group['roof_z']
        if not isfinite(delta):
            raise ValueError(f'Invalid equipment attachment height: {owner}')
        dx=dy=0
        if 'roof_xy' in group:
            xy=group['roof_xy']
            if not isinstance(xy,(tuple,list)) or len(xy)!=2 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) for v in xy) or set(group['records'])-{'mast_lines','gear_solids'}:
                raise ValueError(f'Invalid independent roof mast reference: {owner}')
            dx,dy=(a-b for a,b in zip(roof_centre(part),xy))
            if not all(isfinite(v) for v in (dx,dy)):
                raise ValueError(f'Invalid equipment plan offset: {owner}')
        for key, indices in group['records'].items():
            if key not in KEYS:
                raise ValueError(f'Invalid attachment record type: {key}')
            for index in indices:
                if type(index) is not int or not 0 <= index < len(result[key]) or (key,index) in used:
                    raise ValueError(f'Invalid or duplicate equipment attachment: {key}/{index}')
                used.add((key,index))
                if delta == 0 and dx == 0 and dy == 0:
                    continue  # preserve reference numbers exactly, including types
                entry = result[key][index]
                if key == 'gear_solids':
                    if delta:translate_vertical(entry, delta)
                    if dx or dy:translate_mast_foot(entry,dx,dy)
                else:
                    for point in entry[:2]:
                        for i,d in enumerate((dx,dy,delta)):
                            if d:point[i]+=d
    return result
