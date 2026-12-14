"""Reviewed barge assemblies on their checksummed hulls."""

import json

from ..paths import APP_ROOT
from .barge_reviewed_decals import paint
from .resolved import build_resolved_parts, recipe_graph_parts
from copy import deepcopy


def compose(hull, seed, index, strength, selection):
    size = hull['length_px']
    generation = hull['generation']
    path = APP_ROOT / 'vocabulary/hulls' / hull['id'] / 'accommodation.json'
    recipe = {
        'id': f'g{generation}-barge-{size}-{index:04d}',
        'hull_id': hull['id'],
        'hull_selection': selection,
        'generation': generation,
        'family': 'barge',
        'length_px': size,
        'seed': seed,
        'ordinal': index,
        'strength': strength,
        'variant': 'generated',
        'grammar_version': 3,
        'architecture_family': 'barge',
        'architecture': 'reviewed',
        'label': 'Reviewed motor barge',
        'barge_reviewed': True,
        'preview_parts': json.loads(path.read_text()),
        'pixel_hints': 'semantic',
        'deck_colour': 'warm',
        'overlays': {'hatches': True, 'gear': True, 'masts': True},
    }
    recipe['house_graph'] = assembly_graph(recipe, recipe['preview_parts'])
    recipe['geometry_source'] = 'house_graph'
    recipe['preview_parts'] = build_resolved_parts(recipe['house_graph'])
    return recipe



def assembly_graph(recipe, parts):
    """Reviewed assembly ownership, not inferred from proximity or raster masks.

    The Gen 2 split bridge rests on its own plinth. Exhausts and flagstaffs
    follow their actual supporting cabin/roof. The 44px boom attaches to
    the foremast laterally; that edge is not a planar support assertion.
    Cargo reservations and hull-rooted deck equipment remain fixed.
    """
    names = {p['name'] for p in parts}
    split = 'bridge-plinth' in names
    nodes = []
    for part in parts:
        name = part['name']
        parent = 'hull'
        category = None
        role = None
        occupied = False
        if name in ('aft-living-cabin', 'fore-crew-cabin'):
            role, occupied = 'accommodation', True
        elif name == 'wheelhouse':
            role, occupied = 'wheelhouse', True
            parent = 'bridge-plinth' if split else 'aft-living-cabin'
        elif name == 'wheelhouse-roof':
            role, parent = 'wheelhouse-roof', 'wheelhouse'
        elif name == 'bridge-plinth':
            role = 'base'
        elif name == 'exhaust':
            role, parent = 'exhaust', 'aft-living-cabin'
        elif name == 'foremast':
            role, category = 'mast', 'masts'
        elif name == 'aft-flagstaff':
            role, category = 'mast', 'masts'
            parent = 'wheelhouse-roof' if recipe['length_px'] <= 64 else 'aft-living-cabin'
        elif name == 'cargo-boom':
            role, category, parent = 'derrick', 'gear', 'foremast'
        elif name.startswith('hold-'):
            role, category = 'hold', 'hatches'
        elif name.startswith('access-step-'):
            role = 'access'
        elif name.startswith('access-locker-'):
            role, parent = 'store', name.replace('locker', 'step')
        else:
            raise ValueError(f'Unmapped reviewed barge component: {name}')
        node = dict(id=name, on=parent, part=deepcopy(part), semantic_role=role)
        if occupied:
            node['storeys'] = [dict(id='occupied', z=part['box'][4:6])]
        if category:
            node['overlay_group'] = category
        nodes.append(node)
    return dict(version=1, kind='resolved-house', hull_id=recipe['hull_id'],
                family=recipe['family'], candidate=recipe['id'],
                layout={'support': [[n['on'],n['id']] for n in nodes]}, nodes=nodes)


def parts(recipe):
    overlays = recipe.get('overlays', {})
    if recipe.get('geometry_source') == 'house_graph':
        # Validate the complete graph before filtering. Keep independent gear
        # and mast visibility toggles as in the reviewed production path.
        resolved = recipe_graph_parts(recipe)
        groups = {n['id']: n.get('overlay_group') for n in recipe['house_graph']['nodes']}
        return [p for p in resolved if overlays.get(groups[p['name']], True)]
    names = {
        'foremast': 'masts',
        'aft-flagstaff': 'masts',
        'cargo-boom': 'gear',
    }
    result = []
    for part in recipe['preview_parts']:
        name = part['name']
        category = 'hatches' if name.startswith('hold-') else names.get(name)
        if category is None or overlays.get(category, True):
            result.append(part)
    return result
