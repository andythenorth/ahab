"""Shared selection mechanics for frozen collier arrangements, not allocation."""
import copy
import json
from functools import lru_cache
from ..paths import APP_ROOT
from .operations import rng
from .resolved import build_resolved_parts


@lru_cache(maxsize=16)
def load_arrangements(filename):
    variants = json.loads((APP_ROOT / 'vocabulary/collier-g2' / filename).read_text())
    for recipe in variants:
        recipe['preview_parts'] = build_resolved_parts(recipe['house_graph'])
    return variants


def select_arrangement(n, variants, version, seed, index, strength, selection, arrangement_index=None):
    ordinal=index if arrangement_index is None else arrangement_index
    # Sample reviewed modules without perturbing their supported footprints.
    order=list(range(len(variants)))
    if strength:rng(seed,f'collier-r{version}',n,ordinal//len(order)).shuffle(order)
    slot=order[ordinal%len(order)] if strength else 0
    r=copy.deepcopy(variants[slot]);rid=f'g2-bulker-{n}-{index:04d}'
    r.update(id=rid,seed=seed,ordinal=index,strength=strength,hull_selection=selection,variant='generated',grammar_version=version,label=f'R{version} / '+r['reviewed_arrangement'],collier_trial=f'{seed}:{index}',architecture='reviewed collier',primitive_ids={'arrangement':r['reviewed_arrangement']})
    r['house_graph']['candidate']=rid
    r['geometry_source'] = 'house_graph'
    return r
