"""Experimental production bridge from reviewed collier graph selection to the component.
The component and its constituent operations do not depend on this adapter.
"""
from copy import deepcopy
import numpy as np
from ..composition import components
from ..composition.mesh_geometry import match_r26
from .resolved import recipe_graph_parts, build_resolved_parts
from .collier_r23 import roof_mast_height

def from_recipe(recipe):
    """Resolve existing reviewed choices; no new style combinations sampled."""
    cab=next(p for p in recipe_graph_parts(recipe) if p['name']=='wheelhouse')
    n=recipe['r23_size'];mode=recipe['r23_mode']
    height=roof_mast_height(n,mode)
    finish='timber' if cab['r15_finish']=='ochre' else cab['r15_finish']
    key=f'{match_r26(cab)}-{finish}-mast-{height:g}'
    definition=components.get('wheelhouse.r26-reference').resolve(key)
    if definition.aperture_mode!=cab['r26_mode']:raise ValueError('Reference aperture policy mismatch')
    return definition


def substitute(recipe, *, in_place=False):
    """Experimental production graph substitution, preserving parent/supports.

    Dimensions come from the independent geometry table. The legacy
    adapter preserves coincident endpoint representations. Historic metadata is retained
    for the preceding collier-specific painter stages, which also paint the
    surrounding accommodation. The wheelhouse-first production composer uses
    from_recipe before constructing its support; this substitution remains
    available for compatibility and regression studies.
    """
    definition=from_recipe(recipe);r=recipe if in_place else deepcopy(recipe)
    node=next(n for n in r['house_graph']['nodes'] if n['id']=='wheelhouse')
    old=node['part'];a,b,l,u,z,t=old['box'];p=definition.instantiate((a,l,z))
    # Preserve the historical IEEE-754 endpoint representations for the
    # reviewed graph, after an independent dimensional check. This is not
    # dimensional fitting: even a 1e-10 change is rejected. Native rays and
    # aperture scoring can distinguish endpoints just one ULP apart.
    if not np.allclose(p['box'],old['box'],rtol=0,atol=1e-12):
        raise ValueError('Reference dimensions disagree with reviewed mounting interface')
    p['box']=list(old['box'])
    node['part']={**old,**p}
    r['preview_parts']=build_resolved_parts(r['house_graph'])
    return r
