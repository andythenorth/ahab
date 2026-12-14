"""Translate a support graph into the existing renderer's part format."""
import numpy as np

from ..hull import SCALE, hull_rings
from ..component_geometry import station_plan


def part_name(node):
    """Canonical renderer name for a parametric graph node (not its graph ID)."""
    role = node['role']
    if role == 'bridge':
        return 'wheelhouse'
    if role == 'funnel':
        return f"funnel-{node['id']}"
    return node['id']


def build_parts(hull, graph):
    """Build ordered parts in native hull units. x=0 is bow.

    Nodes name an earlier supporting node or the hull. Positions are hull
    coordinates; height is measured above the supporting surface.
    """
    if graph.get('version') != 1:
        raise ValueError('Expected house graph version 1')
    rings = np.asarray(hull_rings(hull)) * SCALE
    xs, near, z = rings[:, 0, :].T
    far = rings[:, -1, 1]
    centre = hull['beam'] * SCALE / 2
    parts = {}
    bridges = []
    funnels = []
    for node in graph['nodes']:
        name, parent, role = (node[key] for key in ('id', 'on', 'role'))
        if not name or name == 'hull' or name in parts:
            raise ValueError(f'Invalid or duplicate node ID: {name}')
        if parent != 'hull' and (parent not in parts or 'box' not in parts[parent]):
            raise ValueError(f'{name}: support must be hull or an earlier box')
        a, b = map(float, node['span'])
        width = float(node['width'])
        height = float(node['height'])
        if not np.isfinite([a, b, width, height]).all() or not (
            xs[0] <= a < b <= xs[-1] and b-a >= 1 and width >= 1 and height > 0
        ):
            raise ValueError(f'{name}: invalid span, width or height')
        # A computed span endpoint can differ from a frozen hull station by
        # a few floating-point ULPs. Do not emit a near-zero contour edge.
        tolerance = 1e-7  # native pixels, far below render resolution
        interior = xs[(xs > a + tolerance) & (xs < b - tolerance)]
        interior = interior[np.r_[True, np.diff(interior) > tolerance]] if len(interior) else interior
        sample = np.r_[a, interior, b]
        dy = float(node.get('offset_y', 0)) if role == 'funnel' else 0
        if not np.isfinite(dy):
            raise ValueError(f'{name}: invalid funnel offset')
        y = centre + dy
        left = np.maximum(np.interp(sample, xs, near) + .15, y-width/2)
        right = np.minimum(np.interp(sample, xs, far) - .15, y+width/2)
        if np.any(right-left < 1):
            raise ValueError(f'{name}: insufficient deck width')
        bottom = float(np.interp(sample, xs, z).min()) - .15
        top = float(np.interp(sample, xs, z).max()) + height
        tapered = bool(node.get('fit_stern'))
        if parent != 'hull':
            support = parts[parent]
            sa, sb, lo, hi, _, level = support['box']
            if a < sa or b > sb:
                raise ValueError(f'{name}: extends beyond its support')
            if 'poly' in support:
                p = np.asarray(support['poly'])
                half = len(p)//2
                left = np.maximum(left, np.interp(sample, p[:half, 0], p[:half, 1]))
                right = np.minimum(right, np.interp(sample, p[half:, 0][::-1], p[half:, 1][::-1]))
            else:
                left = np.maximum(left, lo)
                right = np.minimum(right, hi)
            bottom, top = level-.08, level+height
        lo, hi = float(left.max()), float(right.min())
        if hi-lo < 1:
            raise ValueError(f'{name}: insufficient supported width')
        wings = node.get('bridge_wing_bounds')
        if wings is not None:
            # Preserve the supported core and its chamfer; extend only
            # the lateral outline of the reviewed rectangular bridge.
            if role != 'bridge' or parent == 'hull' or tapered or 'poly' in parts[parent]:
                raise ValueError(f'{name}: wings require a rectangular supported bridge')
            low, high = map(float, wings)
            beam = hull['beam'] * SCALE
            wing_lo, wing_hi = beam * low, beam * high
            if not (0 <= low < .5 < high <= 1 and abs(low+high-1) < 1e-9
                    and wing_lo <= lo + 1e-7 and wing_hi >= hi - 1e-7):
                raise ValueError(f'{name}: invalid bridge wing bounds')
        if role == 'funnel':
            radius = width / 2
            if b-a < width or lo > y-radius+1e-6 or hi < y+radius-1e-6:
                raise ValueError(f'{name}: funnel does not fit its support')
            x = (a+b)/2
            part = dict(name=part_name(node), cylinder=[x,y,bottom,radius,height],
                        segments=24, fixed=False, smooth=True, window=False)
            funnels.append(x)
        else:
            part = dict(name=part_name(node),
                        box=[a,b,lo,hi,bottom,top], ch=0 if tapered else min(.45,(b-a)/4,(hi-lo)/4), window=False,
                        house_decals=node.get('decals', {}))
            if tapered:
                part['box'][2:4] = [float(left.min()), float(right.max())]
                part['poly'] = [tuple(v) for v in station_plan(sample,left,right).tolist()]
            if wings is not None:
                part['box'][2:4] = [wing_lo, wing_hi]
            if role == 'bridge':
                bridges.append((a,parent))
        parts[name] = part
    if len(bridges) != 1:
        raise ValueError('A single-direction house graph needs exactly one bridge')
    bow, parent = bridges[0]
    if parent != 'hull' and bow-parts[parent]['box'][0] > 2:
        raise ValueError('Bridge must anchor the front of its support')
    if any(x < bow for x in funnels) and graph.get('archetype') != 'funnel-forward-puffer':
        raise ValueError('Forward funnel requires the funnel-forward puffer archetype')
    return list(parts.values())
