"""Gen 2 bridge islands and Gen 3 aft-house tankers."""
import numpy as np

from . import freight
from .passenger import graph_from_parts, shell
from ..composer import hull_input
from ..hull import SCALE, hull_rings
from ..render_variants import rect


def compose(hull, seed, index, strength, selection):
    generation, length = hull['generation'], hull['length_px']
    if generation == 2 and hull['id'] == f'coastal-g2-{length}-v1':
        from . import tanker_g2
        return tanker_g2.compose(hull, seed, index, strength, selection)
    if generation == 3:
        # Share the complete aft-house grammar and role seeds with Gen 3 mini bulkers.
        # Keep tanker identity and its independent cargo-deck equipment.
        recipe = freight.compose(hull, 'bulker', seed, index, strength, selection)
        recipe.update(id=f'g3-tanker-{length}-{index:04d}', family='tanker',
                      architecture_family='bulker')
        recipe['house_graph']['family'] = 'tanker'
    else:
        recipe = freight.compose(hull, 'tanker', seed, index, strength, selection, study=True)
    recipe['tank_deck'] = 'parcel' if generation == 3 and strength and (int(seed) + index) % 2 else 'standard'
    if generation == 2 and length >= 96:
        add_bridge_island(hull, recipe, forward=bool(strength and (int(seed) + index) % 2))
    else:
        recipe['architecture'] = 'aft house'
    recipe['label'] = f"{recipe['architecture']} / {recipe['tank_deck']} tank deck"
    return recipe


def add_bridge_island(hull, recipe, *, forward):
    spec, _ = hull_input(hull)
    length = recipe['length_px']
    rings = np.asarray(hull_rings(spec)) * SCALE
    x, deck = rings[:, 0, 0], rings[:, 0, 2]
    half = (rings[:, -1, 1] - rings[:, 0, 1]) / 2
    centre = spec['beam'] * SCALE / 2
    anchor = length * (.315 if forward else .43)
    island_length = 13 if length == 96 else 16
    start, end = anchor - island_length / 2, anchor + island_length / 2
    stations = np.unique(np.r_[start, x[(x > start) & (x < end)], end])
    widths = np.interp(stations, x, half) - .02
    terrain = np.interp(stations, x, deck)
    roof = float(terrain.max()) + 3.65
    island = shell('bridge-island', stations, widths, centre, terrain.min() - .25, roof)
    island['hull_side_run'] = [start, end]
    half_bridge = min(widths) * .47
    cabin_length = 7.6 if length == 96 else 8.9
    wheelhouse = rect('wheelhouse', anchor - cabin_length / 2, anchor + cabin_length / 2,
                      centre - half_bridge, centre + half_bridge, roof - .08, roof + 3.65, .43)
    wheelhouse['house_decals'] = dict(glazing='bridge', running_light=True, roof='deck')
    discarded = {'main-saloon', 'wheelhouse'}
    parts = [p for p in recipe['preview_parts'] if p['name'] not in discarded]
    support = []
    parts.extend((island, wheelhouse))
    support.append(['bridge-island', 'wheelhouse'])
    for part in parts:
        if 'cylinder' in part:
            support.append(['aft-saloon-step', part['name']])
    if length >= 112:
        service = rect('bridge-service-room', wheelhouse['box'][1] + .12, end - .35,
                       centre - half_bridge * .88, centre + half_bridge * .88,
                       roof - .08, roof + 1.25, .18)
        service['house_decals'] = dict(roof='warm')
        parts.append(service)
        support.append(['bridge-island', service['name']])
    recipe.update(preview_parts=parts, architecture=f'{"forward" if forward else "midships"} bridge island')
    recipe['house_graph'] = graph_from_parts(recipe, parts, dict(support=support))


def tank_equipment(free, deck, beam, centre, options, style, hatch, lines):
    """Break each pipe run before the occupied house footprints."""
    for a, b in free:
        if b - a < 8:
            continue
        start, end = a + .8, b - .8
        offset = min(3.2, beam(start, end) * .24)
        count = max(1, round((end - start) / 12))
        cuts = np.linspace(start, end, count + 1)
        parcel = style == 'parcel'
        for left, right in zip(cuts, cuts[1:]):
            x = (left + right) / 2
            if options.get('hatches'):
                z = deck(x)
                hatch.append(rect('tank-access', x - .9, x + .9, centre - 1, centre + 1,
                                  z - .12, z + .66, .18))
            if parcel and options.get('gear'):
                stop = right - .55
                for lateral in (-1, -.48, .48, 1):
                    y = centre + offset * lateral
                    color = 155 if abs(lateral) == 1 else 18
                    lines.append(([left+.3, y, deck(left+.3)+1.25],
                                  [stop, y, deck(stop)+1.25], 1, color))
                z = deck(stop) + 1.27
                lines.append(([stop, centre-offset, z], [stop, centre+offset, z], 1, 18))
        if not parcel and options.get('gear'):
            for y in (centre - offset, centre + offset):
                lines.append(([start, y, deck(start)+.65], [end, y, deck(end)+.65], 1, 17))
