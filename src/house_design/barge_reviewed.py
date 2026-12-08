"""Reviewed barge assemblies on their checksummed hulls."""

import json

from ..paths import APP_ROOT
from .barge_reviewed_decals import paint


def compose(hull, seed, index, strength, selection):
    size = hull['length_px']
    generation = hull['generation']
    path = APP_ROOT / 'vocabulary/hulls' / hull['id'] / 'accommodation.json'
    return {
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


def parts(recipe):
    overlays = recipe.get('overlays', {})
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
