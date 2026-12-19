"""Reviewed indexed material profiles, independent of lighting and geometry.

These named ramps preserve existing palette indices. Similar-looking ramps
are not merged: doing so could change livery, contrast or overpaint semantics.
The family still chooses the profile and owns its surface visibility mask.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache, wraps
import numpy as np

WHITE_HOUSE = (11, 13, 14)
TIMBER_WHEELHOUSE = (107, 109, 111)
HOUSE_FINISHES = {
    'white': WHITE_HOUSE,
    'ochre': TIMBER_WHEELHOUSE,
    'timber': TIMBER_WHEELHOUSE,
}

DECK_BROWN = (71, 72)
DECK_TAN = DECK_BROWN
DECK_NEUTRAL = (8, 9)
DECK_BROWN_CONTRAST = DECK_BROWN
STEAM_ROOF = DECK_NEUTRAL
HOUSE_ROOF_RESERVED = tuple(range(40, 48))
WHEELHOUSE_ROOF = (40, 42, 43, 44)
HULL_PURPLE = tuple(range(136, 143))


def checkerboard(shape):
    """Native canvas phase, never reset at a face's visible bounding box."""
    h,w = shape
    return (np.arange(h)[:, None] + np.arange(w)[None, :]) % 2

# Named funnel profiles retain the exact legacy tone order. These are
# material selections, not reservations: some overlap other components.
LEGACY_FUNNEL_RED = (40, 42, 43, 44)
LEGACY_FUNNEL_OCHRE = (62, 63, 64, 65)
LEGACY_FUNNEL_GENERIC = (155, 157, 159, 160)
LEGACY_FUNNEL_CAP = (2, 4, 7)
STEAM_BLACK_BODY = (3, 4, 6)
STEAM_LIGHT_BAND = (10, 12, 13)
STEAM_BUFF_BODY = (107, 109, 111)
STEAM_RED_BAND = (40, 41, 43)
# Already reviewed for RoPax; not a global palette reservation.
ROPAX_FUNNEL_RANGE = tuple(range(170, 178))

# P026: provisional globally reserved funnel-body indices. Do not use these
# for waterlines, lights, equipment, roofs or other materials. Caps and
# neutral bands are intentionally not part of the recolourable ramp.
FUNNEL_RESERVED = tuple(range(162, 170))
# Experimental selection: keep the four darkest tones of the reserved ramp.
FUNNEL_LIVERY = (162, 163, 164, 165)

_historical_funnel = ContextVar('historical_funnel_livery', default=False)
def canonical_funnel_enabled():
    return not _historical_funnel.get()


@contextmanager
def funnel_render_policy(recipe):
    """Canonical funnel rendering is unconditional outside explicit historical replay."""
    ident = recipe.get('funnel_material')
    if ident not in (None, 'funnel.painted-steel'):
        raise ValueError(f'Unknown production funnel material: {ident}')
    yield


def recipe_funnel_policy(fn):
    """Preserve the recipe-scoped wrapper used by existing painters."""
    @wraps(fn)
    def render(recipe, *args, **kwargs):
        with funnel_render_policy(recipe):
            return fn(recipe, *args, **kwargs)
    return render


@lru_cache(maxsize=None)
def funnel_body_ramp(tone_count):
    """One ordered paint ramp, sampled by the caller's lighting resolution."""
    if tone_count < 1:
        raise ValueError('Funnel lighting requires at least one tone')
    slots = np.rint(np.linspace(0, len(FUNNEL_LIVERY)-1, tone_count)).astype(int) if tone_count>1 else [2]
    return tuple(FUNNEL_LIVERY[i] for i in slots)


@contextmanager
def historical_funnel_livery():
    """Replay pre-0.6.66 raster fixtures only; not a Studio option."""
    token = _historical_funnel.set(True)
    try:
        yield
    finally:
        _historical_funnel.reset(token)

@lru_cache(maxsize=None)
def _reserved_ramp(legacy):
    # Preserve the legacy shade ordering, including non-monotone reflected
    # light profiles and repeated tones. Compress longer ramps to four tones.
    values = sorted(set(legacy))
    slots = np.rint(np.linspace(0, len(FUNNEL_LIVERY)-1, len(values))).astype(int) if len(values)>1 else [2]
    mapping = {v: FUNNEL_LIVERY[i] for v,i in zip(values,slots)}
    return tuple(mapping[v] for v in legacy)

def funnel_ramp(legacy):
    """Material selection at the funnel-body painter, never a sprite remap."""
    legacy = tuple(legacy)
    if _historical_funnel.get():
        return legacy
    if canonical_funnel_enabled():
        return funnel_body_ramp(len(legacy))
    return _reserved_ramp(legacy)

def funnel_band_ramp(legacy):
    """Keep neutral bands; chromatic bands use the lower red livery tones."""
    legacy = tuple(legacy)
    if _historical_funnel.get() or all(1 <= v <= 15 for v in legacy):
        return legacy
    # One red band is deliberately darker than the adjacent red body.
    tones = sorted(set(legacy))
    slots = np.rint(np.linspace(0,2,len(tones))).astype(int)
    mapping = {v:FUNNEL_LIVERY[i] for v,i in zip(tones,slots)}
    return tuple(mapping[v] for v in legacy)
