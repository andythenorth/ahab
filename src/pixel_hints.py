"""Optional native-pixel paint, using only visible renderer surfaces."""
import numpy as np
from .hull import HEADING_DEGREES

SURFACE_IDS={"background":0,"hull":1,"deck":2,"bulwark_outer":3,"bulwark_inner":4,"bulwark_cap":5}


def classify_hull_faces(spec, faces, hull_rings):
    """Return stable semantic face IDs for the frozen Ahab hull topology."""
    deck_vertices={tuple(ring[i]) for ring in hull_rings(spec) for i in (0,-1)}
    explicit={"bulwark-outer":3,"bulwark-inner":4,"bulwark-cap":5,"loft-deck":2,"loft-bulkhead":4}
    return np.asarray([
        explicit.get(face.part,2 if all(tuple(v) in deck_vertices for v in face.xyz) else 1)
        for face in faces
    ],dtype=np.uint16)


def _near4(mask):
    p=np.pad(np.asarray(mask,dtype=bool),1)
    return p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]


def _shift(values, dy, dx):
    """Return the neighbour at (dy, dx), with zero beyond the image."""
    rows, columns = values.shape[:2]
    pad = [(1, 1), (1, 1)] + [(0, 0)] * (values.ndim - 2)
    return np.pad(values, pad)[1+dy:1+dy+rows, 1+dx:1+dx+columns]


def _shade_curves(paint, ids, normals, eligible, lip, parity):
    hull = (ids == 1) & eligible & (paint >= 136) & (paint <= 142) & ~lip
    rails = np.isin(ids, [2, 3, 4, 5])
    down = hull & (normals[..., 2] < -.18) & (paint > 136) & ~_near4(rails)
    paint[down] -= 1

    tone = paint.astype(int)
    curvature = np.zeros(hull.shape)
    band_edge = np.zeros_like(hull)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        neighbour = _shift(hull, dy, dx)
        band_edge |= neighbour & (_shift(tone, dy, dx) == tone - 1)
        turn = np.linalg.norm(normals - _shift(normals, dy, dx), axis=-1)
        np.maximum(curvature, np.where(neighbour, turn, 0), out=curvature)
    blend = (hull & ~_near4(~hull) & band_edge & (parity == 0)
             & (curvature >= .07) & (curvature <= .55))
    paint[blend] -= 1


def _project_waterline(paint, sides, boot, heights, light, unstriped):
    """Bridge short raster-phase gaps on the Project's lower hull edge."""
    y = np.where(sides, np.arange(paint.shape[0])[:, None], -1).max(axis=0)
    x = np.arange(paint.shape[1])
    valid = y >= 0
    row = y.clip(0)
    confirmed = valid & boot[row, x]
    columns = np.flatnonzero(confirmed)
    connected = confirmed.copy()
    z = heights[row, x]
    for a, b in zip(columns, columns[1:]):
        span = slice(a, b+1)
        if (1 < b-a <= 3 and valid[span].all()
                and (abs(np.diff(y[span])) <= 1).all() and z[span].max() <= 2.25):
            connected[a+1:b] = True

    paint[boot] = unstriped[boot]
    columns = np.flatnonzero(connected)
    breaks = np.flatnonzero((np.diff(columns) != 1) | (abs(np.diff(y[columns])) > 1)) + 1
    for run in np.split(columns, breaks):
        if len(run) >= 3:
            paint[row[run], run] = 179 if np.median(light[row[run], run]) >= -.25 else 178


def apply_overlay(base_pixels, overlay):
    base=np.asarray(base_pixels,dtype=np.uint8);layer=np.asarray(overlay,dtype=np.uint8)
    if base.shape!=layer.shape:raise ValueError("overlay dimensions differ from base")
    painted=layer!=0
    if np.any(painted&(base==0)):raise ValueError("overlay paints outside source silhouette")
    result=base.copy();result[painted]=layer[painted]
    if not np.array_equal(result!=0,base!=0):raise AssertionError("pixel hints changed silhouette")
    return result

def footprint(x,y,p):
 a,b,c,d,_,_=p['box'];ch=p['ch'];poly=np.array(p.get('poly',[(a,c),(b,c),(b,d),(a,d)] if ch==0 else [(a+ch,c),(b-ch,c),(b,c+ch),(b,d-ch),(b-ch,d),(a+ch,d),(a,d-ch),(a,c+ch)]));dist=np.full(x.shape,np.inf);inside=np.zeros(x.shape,bool)
 for (ax,ay),(bx,by) in zip(poly,np.roll(poly,-1,axis=0)):
  dx,dy=bx-ax,by-ay;den=dx*dx+dy*dy
  if den<1e-12:continue
  t=np.clip(((x-ax)*dx+(y-ay)*dy)/den,0,1);dist=np.minimum(dist,np.hypot(x-ax-t*dx,y-ay-t*dy));inside^=((ay>y)!=(by>y))&(x<(bx-ax)*(y-ay)/(dy if dy else 1e-20)+ax)
 return np.where(inside,0,dist)

def requested(recipe):
    return bool(recipe.get('_render_pixel_hints') or recipe.get('pixel_hints') == 'semantic')


def deck_breaks(spec):
    """Find steep authored ramp segments in native hull coordinates."""
    if spec.get('_collier_reviewed_hull'):
        import json
        from pathlib import Path
        return json.loads((Path(spec['_hull_dir'])/'profile.json').read_text())['breaks']
    if not spec.get('rectangular_deck'):
        return ()
    length = spec['length_px']
    draft = spec['draft'] * 64
    return tuple((a[0] * length, b[0] * length)
                 for a, b in zip(spec['stations'], spec['stations'][1:])
                 if abs(b[5] - a[5]) * draft >= .12 * (b[0] - a[0]) * length)


def paint(ids, normals, loc, draft, deck_height, parts=(), grey=False, *,
          blocked=None, generation=3, heading=None, project=False, breaks=()):
    """Study contact treatment. Heights and contact distances are in native pixels."""
    visible = ids != 0
    deck = ids == 2
    side = (ids == 1) | (ids == 3)
    inner = ids == 4
    cap = ids == 5
    x, y, z = loc.transpose(2, 0, 1)
    parity = (np.indices(ids.shape).sum(axis=0) % 2).astype(np.uint8)
    horizontal = normals.copy()
    horizontal[..., 2] = 0
    horizontal /= np.maximum(np.linalg.norm(horizontal, axis=-1, keepdims=True), 1e-8)
    light = horizontal @ np.array([.72, -.33, 0.])
    bottom = visible & ~np.pad(visible, ((0, 1), (0, 0)))[1:]
    boot = side & ((z < draft * .64) | (bottom & (z < draft + .25)))
    tops = side & ~boot
    height = np.clip((z - draft * .64) / max(deck_height - draft * .64, .1), 0, 1.3)
    levels = np.clip(np.floor(.75 + 2.65 * height + 1.65 * light + .15), 0, 6).astype(np.uint8)

    paint = np.zeros(ids.shape, np.uint8)
    paint[tops] = 136 + levels[tops]
    paint[boot] = np.where((bottom | (light < -.05))[boot], 178, 179)
    paint[inner] = 137
    paint[cap] = 142
    paint[deck] = (6 if grey else 71) + parity[deck]
    lip = tops & _near4(deck)
    far = deck & _near4(~visible) & ~_near4(side)
    dark = deck & _near4(side | inner) & ~far
    bright = deck & ~(far | dark) & _near4(far | cap)
    for part in parts:
        if 'hull_side_run' in part:
            start, end = part['hull_side_run']
            lip &= ~((x >= start) & (x <= end) & (footprint(x, y, part) < .55))
    paint[lip] = np.where(light[lip] > 0, 142, 141)
    paint[far] = 141
    paint[bright] = (7 if grey else 72) + parity[bright]
    contact = np.zeros_like(deck)
    for part in parts:
        if 'box' in part:
            distance = footprint(x, y, part)
            contact |= deck & (abs(z - part['box'][4]) < 1.2) & (distance > 1e-6) & (distance < 1.65)
    step_shadow = np.zeros_like(deck)
    for start, end in breaks:
        step_shadow |= (x >= start) & (x < end)
    shadow = dark | ((contact | (deck & step_shadow)) & ~far)
    paint[shadow] = (5 if grey else 70) + parity[shadow]

    eligible = ~blocked if blocked is not None else visible
    _shade_curves(paint, ids, normals, eligible, lip, parity)
    if project:
        _project_waterline(paint, (ids == 1) & eligible, boot & eligible,
                           z, light, 136 + levels)
    else:
        if generation == 2:
            diagonal = heading in ('N', 'E', 'S', 'W')
            paint[boot] = np.where(diagonal & (light[boot] >= -.05), 42, 41)
        if generation in (2, 3):
            stripe = boot & eligible
            lower = stripe & _shift(stripe, -1, 0) & ~_shift(stripe, 1, 0)
            paint[lower] = 71
    assert np.array_equal(paint != 0, visible)
    return paint


def delta(base, paint, blocked):
    eligible = (base != 0) & (paint != 0) & ~blocked
    return np.where(eligible & (base != paint), paint, 0).astype(np.uint8)


def structure_paint(roof, cap):
    marker = np.where(roof, np.where(_near4(~roof), 43, 42), 0).astype(np.uint8)
    return marker, np.where(cap, 2, 0).astype(np.uint8)


def fitting_paint(recipe, paint, ids, loc, local_normals, eligible, centre_y, deck_z):
    """Place small marks at fixed stations when the correct face is exposed."""
    length = recipe['length_px']
    family = recipe['family']
    out = np.zeros_like(paint)
    x, y, z = loc.transpose(2, 0, 1)
    y = y - centre_y
    deck = (ids == 2) & eligible & (local_normals[..., 2] > .85)
    # Require a patch of deck clear of the house, fittings and hull edge.
    deck_centre = deck & ~_near4(~deck)
    beam = recipe.get('B', 20)
    if recipe.get('tanker_g2'):
        stations = recipe.get('tanker_stations', []) if recipe.get('overlays', {}).get('gear') else []
    elif family == 'deck-cargo':
        stations = [(length*.88, beam*.34)]
    elif family == 'bidi':
        stations = [(length*.15, -2.5), (length*.85, 2.5)]
    else:
        fore = {'barge':.13, 'trawler':.18, 'tanker':.19}.get(family, .12)
        stations = [(length*fore, 0)]
    for sx, sy in stations:
        distance = (x-sx)**2 + (y-sy)**2
        good = deck_centre & (distance <= 2.25)
        if not good.any():
            continue
        row, col = np.unravel_index(np.where(good, distance, np.inf).argmin(), good.shape)
        # A highlight above a darker base is enough to suggest a deck fitting.
        if deck[row+1, col] and abs(z[row+1, col] - z[row, col]) < .6:
            out[row, col], out[row+1, col] = 63, 60

    if family in ('gcv', 'bulker', 'packet', 'deck-cargo'):
        bow_x = length * .072
        bow_z = deck_z - 1.6
        distance = (x-bow_x)**2 + (z-bow_z)**2
        shell = ((ids == 1) & eligible & (paint > 136) & (paint <= 142)
                 & (abs(x-bow_x) < 1.38) & (abs(z-bow_z) < 1.1))
        for sign in (-1, 1):
            on_side = shell & (y*sign > 2) & (local_normals[..., 1]*sign > .23)
            if on_side.any():
                out.flat[np.where(on_side, distance, np.inf).argmin()] = 136
    return out


def terrace_paint(ids, eligible, part_ids):
    """Give each exposed terrace a warm interior and retain its pale perimeter."""
    paint = np.zeros(ids.shape, np.uint8)
    parity = np.indices(ids.shape).sum(axis=0) % 2
    for part_id in part_ids:
        visible = eligible & (ids == part_id)
        interior = visible & ~_near4(~visible)
        paint[interior] = 71 + parity[interior]
    return paint


def finish(base, painted, blocked, roof, cap, fittings, *, terrace=None):
    marker, cap_paint = structure_paint(roof, cap)
    overlay = delta(base, painted, blocked)
    layers = (cap_paint, marker, fittings) if terrace is None else (terrace, cap_paint, marker, fittings)
    for layer in layers:
        visible = (layer != 0) & (base != 0)
        overlay[visible] = layer[visible]
    details = {'roof-marker': marker, 'fittings': fittings}
    if terrace is not None:
        details['terrace-roof'] = terrace
    return overlay, details


def special_layers(recipe, hull_data, full_data, composite, windows, deck_height, draft, heading, *, preserve_hull=False):
    """Map the dedicated vessel renderer's hull hits to study surface IDs."""
    ids, normals, loc, names = hull_data
    full_ids, full_normals, _, full_names = full_data
    surface = np.zeros(ids.shape, np.uint8)
    for index, name in enumerate(names, 1):
        mask = ids == index
        surface[mask] = {'inner': 4, 'lip': 5, 'bulwark': 3, 'bulwark-inner': 4, 'bulwark-cap': 5, 'bulwark-outer': 3, 'loft-deck': 2, 'loft-bulkhead': 4}.get(name, 1)
        if name == 'hull':
            surface[mask & (normals[..., 2] > .8) & (loc[..., 2] >= deck_height - .1)] = 2
    blocked = full_ids != ids
    stop = recipe.get('fore_end', 0)
    breaks = ((stop, stop + 1.25),) if recipe.get('deck_cargo') and stop else ()
    painted = paint(surface, normals, loc, draft, deck_height,
                    grey=recipe.get('deck_colour') == 'grey', blocked=blocked,
                    generation=recipe['generation'], heading=heading, breaks=breaks,
                    project=recipe.get('anchor') in ('g3-112-project', 'g3-128-project'))
    roof = (full_ids == full_names.index('roof')+1) & (full_normals[..., 2] > .85) if 'roof' in full_names else np.zeros_like(blocked)
    cap = (full_ids == full_names.index('cap')+1) if 'cap' in full_names else np.zeros_like(blocked)
    # Dedicated meshes are centred transversely at zero.
    angle = np.radians(HEADING_DEGREES[heading])
    rot = np.array([[np.cos(angle), -np.sin(angle), 0],
                    [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
    fittings = fitting_paint(recipe, painted, surface, loc, normals @ rot,
                             ~blocked, 0, deck_height)
    return finish(composite, composite if preserve_hull else painted, blocked, roof & (windows == 0), cap, fittings)
