"""Reviewed indexed material profiles, independent of lighting and geometry.

These named ramps preserve existing palette indices. Similar-looking ramps
are not merged: doing so could change livery, contrast or overpaint semantics.
The family still chooses the profile and owns its surface visibility mask.
"""
import numpy as np

WHITE_HOUSE = (11, 13, 14)
OCHRE_WHEELHOUSE = (105, 108, 110)
TIMBER_WHEELHOUSE = (107, 109, 111)
HOUSE_FINISHES = {
    'white': WHITE_HOUSE,
    'ochre': OCHRE_WHEELHOUSE,
    'timber': TIMBER_WHEELHOUSE,
}

DECK_BROWN = (71, 72)
DECK_TAN = (109, 110)
DECK_NEUTRAL = (8, 9)
DECK_BROWN_CONTRAST = (71, 73)


def checkerboard(shape):
    """Native canvas phase, never reset at a face's visible bounding box."""
    h,w = shape
    return (np.arange(h)[:, None] + np.arange(w)[None, :]) % 2
