"""Semantic paint for the reviewed barge hull family."""
import math
import numpy as np
from . import pixel_hints as ph, hull

def paint(s, ids, norm, loc, draft, deck_height, heading, grey=False):
    p = ph.paint(ids, norm, loc, draft, deck_height, grey=grey, generation=s['generation'], heading=heading, breaks=ph.deck_breaks(s))
    x, _, z = loc.transpose(2, 0, 1)
    side = ids == 1
    deck = ids == 2
    rail = np.isin(ids, [3, 4, 5])
    outer = (ids == 3) | (ids == 5)
    p[rail] = np.where(norm[..., 2][rail] > 0.85, 13, np.where(norm[..., 0][rail] > 0.05, 11, 10))
    eligible = side & ~np.isin(p, [178, 179, 70, 71])
    yy, xx = np.indices(ids.shape)
    top = np.where(eligible, yy, ids.shape[0]).min(axis=0)
    near = outer & (yy <= top[None, :]) & (yy >= top[None, :] - 2)
    near_edge = side & ph._shift(deck, -1, 0) & ~ph._near4(rail)
    far_edge = deck & ph._near4(ids == 0) & ~ph._near4(side | rail)
    strake = np.zeros_like(side)
    separator = np.zeros_like(side)
    cols = np.flatnonzero(near.any(axis=0))
    e = s.get('fore_bulwark', {}).get('end_x', 0)
    for c in np.flatnonzero(eligible.any(axis=0)):
        rows = np.flatnonzero(eligible[:, c])
        t = rows[0]
        if len(rows) < 3:
            continue
        if s['length_px'] <= 64 and len(rows) == 3:
            if near_edge[t, c]:
                p[t, c] = 142 if norm[t, c, 0] > 0.0 else 141
            continue
        if heading == 'SW':
            step = bool(len(cols) and c <= cols.max())
        elif heading == 'NE':
            step = bool(len(cols) and c >= cols.min())
        else:
            step = bool(near[:, c].any())
        rr = t + 2 - int(step)
        if rr not in rows or rr >= rows[-1]:
            continue
        if rr - 1 in rows:
            p[rr - 1, c] = 137
            separator[rr - 1, c] = 1
        p[rr, c] = 140 if norm[rr, c, 0] > -0.65 else 139
        strake[rr, c] = 1
        if step and rr + 1 in rows and (rr + 1 < rows[-1]):
            p[rr + 1, c] = min(int(p[rr + 1, c]), 138)
        if t < rr - 1 and near_edge[t, c]:
            p[t, c] = 142 if norm[t, c, 0] > 0.0 else 141
    bowmask = (near_edge | far_edge) & (x >= e) & (x < s.get('bow_rail_end', 17)) & ~strake & ~separator
    sternmask = (near_edge | far_edge) & (x >= s.get('stern_rail_start', 99)) & ~strake & ~separator
    for mask in (bowmask, sternmask):
        p[mask] = np.where(near_edge[mask], 11, 10)
    return finish_hull(s, p, ids, norm, loc, draft, heading, strake | separator)

def finish_hull(s, p, ids, norm, loc, draft, heading, structural):
    valid = ids == 1
    x, _, z = loc.transpose(2, 0, 1)
    a = math.radians(hull.HEADING_DEGREES[heading])
    co, si = (math.cos(a), math.sin(a))
    nx = norm[..., 0] * co + norm[..., 1] * si
    ny = -norm[..., 0] * si + norm[..., 1] * co
    bottom = valid & ~ph._shift(ids != 0, 1, 0)
    visible = p != 0
    p[valid & np.isin(p, [178, 179, 70, 71])] = 136
    brown = bottom & (abs(nx) < 0.2) & (abs(ny) > 0.55) & (z < draft + 0.5) & ~structural
    if heading in ('SE', 'NW'):
        brown[:] = False
    elif heading in ('SW', 'NE'):
        brown &= ph._shift(brown, 0, -1) & ph._shift(brown, 0, 1)
    else:
        left = ph._shift(brown, -1, -1) | ph._shift(brown, 0, -1) | ph._shift(brown, 1, -1)
        right = ph._shift(brown, -1, 1) | ph._shift(brown, 0, 1) | ph._shift(brown, 1, 1)
        brown &= left & right
    if s['length_px'] < 128 and heading in ('SW', 'NE'):
        cols = np.flatnonzero(brown.any(axis=0))
        runs = np.split(cols, np.flatnonzero(np.diff(cols) != 1) + 1)
        if len(cols):
            keep = max(runs, key=len)
            brown &= np.isin(np.arange(brown.shape[1]), keep)[None, :]
    p[brown] = 70
    edge = bottom & (~ph._shift(ids != 0, 0, -1) | ~ph._shift(ids != 0, 0, 1))
    end = (abs(nx) > 0.22) | ((x < s.get('aa_end_span', 12)) | (x > s['length_px'] - s.get('aa_end_span', 12)))
    aa = edge & end & ~brown & ~structural & np.isin(p, [136, 137, 138, 139])
    aa &= z < draft + 1.3
    p[aa] = 4
    lower = valid & ~structural & ~aa & ~brown & np.isin(p, [136, 137, 138, 139]) & (z < draft + 1.1)
    p[lower] = 136
    assert np.array_equal(p != 0, visible)
    return p


GEN2_HULL_RAMP = np.arange(256, dtype=np.uint8)
GEN2_HULL_RAMP[136:143] = [2, 3, 4, 5, 6, 7, 8]


def gen2_colours(pixels):
    """Charcoal finish over the same semantic faces and strake."""
    return GEN2_HULL_RAMP[pixels]
