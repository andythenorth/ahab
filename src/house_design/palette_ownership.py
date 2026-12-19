"""Cross-heading palette ownership evidence from native indexed render layers.

An index does not identify its material or owner. A visible component mask
and final composite are required, with later equipment occlusion excluded.
"""
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image


def evidence(pixels, owned):
    pixels=np.asarray(pixels);owned=np.asarray(owned,dtype=bool)
    if pixels.ndim!=2 or pixels.shape!=owned.shape or pixels.dtype!=np.uint8:
        raise ValueError('Expected matching native indexed pixels and owner mask')
    return {'funnel':dict(Counter(map(int,pixels[owned&(pixels!=0)]))),
            'other':dict(Counter(map(int,pixels[~owned&(pixels!=0)])))}


def combine(rows, palette):
    funnel=Counter();other=Counter()
    for row in rows:
        funnel.update({int(k):v for k,v in row['funnel'].items()})
        other.update({int(k):v for k,v in row['other'].items()})
    rgb=np.asarray(palette).reshape(256,3)
    chromatic={i for i in funnel if np.ptp(rgb[i])>0}
    shared=set(funnel)&set(other)
    return dict(funnel=dict(funnel),other=dict(other),chromatic=sorted(chromatic),
                shared_chromatic=sorted(shared&chromatic),shared_neutral=sorted(shared-chromatic))


def _array(path):
    with Image.open(path) as im:return np.array(im)


def rendered_ownership(root, record, parts, *, hinted=True):
    """Return final pixels and visible stack ownership, or None if unsupported.

    Conventional named cylinders and explicit RoPax stack roles only. An
    equipment overlay with the same colour still owns its pixel, not the stack.
    """
    if not record.get('layer_dir'):return None
    root=Path(root);layer=root/record['layer_dir']
    ids=[i for i,p in enumerate(parts,1) if (p.get('name','').startswith('funnel') and 'cylinder' in p)
         or p.get('house_decals',{}).get('role')=='stack']
    required=('components.png','hatches.png','gear.png','masts.png')
    if not ids or not all((layer/name).is_file() for name in required):return None
    pixels=_array(root/(record.get('pixel_hint_applied',record['file']) if hinted else record['file']))
    owned=np.isin(_array(layer/'components.png'),ids)
    for name in required[1:]:owned &= _array(layer/name)==0
    return pixels,owned


def remap_owned(pixels, owned, mapping):
    """Experimental, simultaneous indexed livery substitution on owned hits.

    Mapping must never include transparency. No adaptive palette allocation,
    no change to the palette itself, and no modifications to other owners.
    """
    if any(not 1<=int(i)<=255 or not 1<=int(j)<=255 for i,j in mapping.items()):
        raise ValueError('Cannot remap transparent or invalid index')
    evidence(pixels,owned)
    out=pixels.copy()
    for i,j in mapping.items():out[owned&(pixels==i)]=j
    return out


def role_evidence(pixels, owned, roles):
    """Final observed palette by actual painted regions, not colour inference."""
    evidence(pixels,owned)
    roles=np.asarray(roles)
    if roles.shape!=owned.shape or not np.isin(roles,[0,1,2,3]).all():
        raise ValueError('Invalid funnel material role map')
    counts=lambda m:dict(Counter(map(int,pixels[m&(pixels!=0)])))
    return {**{name:counts(owned&(roles==i)) for i,name in enumerate(('unclassified','body','cap','band'))},'other':counts(~owned)}


def combine_roles(rows):
    """Count cross-heading overlaps; never identify an unclassified hit as cap."""
    from .material_profiles import FUNNEL_RESERVED
    totals={name:Counter() for name in ('unclassified','body','cap','band','other')}
    for row in rows:
        for name,c in totals.items():c.update({int(i):n for i,n in row[name].items()})
    other=set(totals['other']);body=set(totals['body']);reserved=set(FUNNEL_RESERVED)
    return dict(counts={k:dict(v) for k,v in totals.items()},
                body_outside_reserved=sorted(body-reserved),body_shared=sorted(body&other),
                reserved_outside_funnel=sorted(other&reserved),
                cap_shared=sorted(set(totals['cap'])&other),band_shared=sorted(set(totals['band'])&other),
                complete=bool(body and not totals['unclassified']))
