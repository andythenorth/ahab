"""Read an editable native-unit graph into the Ahab renderer's part format."""

from copy import deepcopy

import numpy as np


def build_resolved_parts(graph):
    """Validate graph structure and return an ordered list of raw mesh parts."""
    if graph.get('version') != 1 or graph.get('kind') != 'resolved-house':
        raise ValueError('Expected a version 1 resolved-house graph')
    nodes = graph['nodes']
    parents = {}
    parts = []
    for node in nodes:
        name, parent, part = (node[key] for key in ('id', 'on', 'part'))
        if not name or name == 'hull' or name in parents or part.get('name') != name:
            raise ValueError(f'Invalid or duplicate part ID: {name}')
        parents[name] = parent
        if 'box' in part:
            a, b, l, r, z0, z1 = part['box']
            if not np.isfinite(part['box']).all() or not (a < b and l < r and z0 < z1):
                raise ValueError(f'Invalid box: {name}')
            if 'poly' in part:
                polygon = np.asarray(part['poly'])
                if polygon.ndim != 2 or polygon.shape[1] != 2 or len(polygon) < 3 or not np.isfinite(polygon).all():
                    raise ValueError(f'Invalid plan: {name}')
        elif 'cylinder' in part:
            _, _, _, radius, height = part['cylinder']
            if not np.isfinite(part['cylinder']).all() or min(radius, height) <= 0 or part['segments'] < 3:
                raise ValueError(f'Invalid cylinder: {name}')
        else:
            raise ValueError(f'Missing mesh geometry: {name}')
        parts.append(deepcopy(part))
    for name in parents:
        visited = set()
        node = name
        while node != 'hull':
            if node in visited or node not in parents:
                raise ValueError(f'Missing or cyclic support for {name}')
            visited.add(node)
            node = parents[node]
    if not parts:
        raise ValueError('Graph has no geometry')
    return parts


def graph_from_parts(recipe, parts, layout):
    """Write resolved meshes and their support edges as an editable graph."""
    edges = {child: parent for parent, child in layout.get('support', [])}
    nodes = []
    for part in parts:
        name = part['name']
        parent = edges.get(name)
        if parent is None:
            parent = _vehicle_support(part, parts)
        nodes.append(dict(id=name, on=parent, part=deepcopy(part)))
    return dict(version=1, kind='resolved-house', hull_id=recipe['hull_id'],
                family=recipe['family'], candidate=recipe['id'],
                layout=layout, nodes=nodes)


def _vehicle_support(part, parts):
    name = part['name']
    if name.startswith('vehicle-deck-'):
        return 'hull'
    if 'box' in part:
        a, b, _, _, z, _ = part['box']
        x = (a+b)/2
    else:
        x, _, z, _, _ = part['cylinder']
    roofs = [
        p for p in parts
        if p is not part and 'box' in p and not p['name'].startswith(('wheelhouse', 'vehicle-deck-port', 'vehicle-deck-starboard', 'vehicle-deck-bulkhead'))
        and p['box'][0] <= x <= p['box'][1] and abs(p['box'][5]-z) <= .24
    ]
    if roofs:
        return min(roofs, key=lambda p: abs(p['box'][5]-z))['name']
    bridges = [
        p for p in parts if p['name'].startswith('wheelhouse') and p is not part
        and p['box'][0] <= x <= p['box'][1] and abs(p['box'][5]-z) <= .24
    ]
    return bridges[0]['name'] if bridges else 'hull'
