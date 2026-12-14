"""Explicit R19 donor selection and historical replay; never used by R20 allocation.

Frozen donor files remain available for the R20 rebuild tool and saved recipes.
"""
from .collier_arrangements import load_arrangements, select_arrangement


def donor_arrangements(n):
    return load_arrangements(f'{n}.json')


def compose(h, seed, index, strength, selection, arrangement_index=None):
    n = h['length_px']
    if h.get('collier_layout_variant') or h.get('auto_eligible', True):
        raise ValueError('Expected a superseded explicit collier donor')
    return select_arrangement(n, donor_arrangements(n), 19, seed, index,
                              strength, selection, arrangement_index)
