"""Read an editable native-unit graph into the Ahab renderer's part format."""

from copy import deepcopy

import numpy as np
from .support_graph import support_index
from .semantics import validate_semantics


def build_resolved_parts(graph):
    """Validate graph structure and return an ordered list of raw mesh parts."""
    if graph.get('version') != 1 or graph.get('kind') != 'resolved-house':
        raise ValueError('Expected a version 1 resolved-house graph')
    nodes = graph['nodes']
    support_index(nodes)
    parts = []
    for node in nodes:
        name, parent, part = (node[key] for key in ('id', 'on', 'part'))
        if part.get('name') != name:
            raise ValueError(f'Invalid or duplicate part ID: {name}')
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
        elif 'sweep' not in part:
            raise ValueError(f'Missing mesh geometry: {name}')
        if 'sweep' in part:
            rings = np.asarray(part['sweep'], dtype=float)
            if rings.ndim != 3 or rings.shape[0] < 2 or rings.shape[1] < 3 or rings.shape[2] != 3 or not np.isfinite(rings).all():
                raise ValueError(f'Invalid sweep: {name}')
        if 'overlay_group' in node and node['overlay_group'] not in ('hatches', 'gear', 'masts'):
            raise ValueError(f'Invalid overlay group: {name}')
        validate_semantics(node)
        parts.append(deepcopy(part))
    if not parts:
        raise ValueError('Graph has no geometry')
    return parts


def graph_from_parts(recipe, parts, layout):
    """Write resolved meshes and their support edges as an editable graph."""
    edges = {}
    for parent, child in layout.get('support', []):
        edges.setdefault(child, []).append(parent)
    nodes = []
    for part in parts:
        name = part['name']
        parents = edges.get(name) or [_vehicle_support(part, parts)]
        # Preserve the historical last-edge primary choice, but no longer
        # discard any additional declared supports.
        node = dict(id=name, on=parents[-1], part=deepcopy(part))
        if len(parents) > 1:
            node['also_on'] = parents[:-1]
        nodes.append(node)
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


def recipe_graph_parts(recipe):
    """Resolve authoritative geometry; never fall back to a stale preview.

    Opt-in recipes retain preview_parts as a compatibility projection only.
    Legacy recipes continue using their original geometry path.
    """
    graph = recipe.get('house_graph')
    if not graph or graph.get('hull_id') != recipe.get('hull_id') or graph.get('family') != recipe.get('family'):
        raise ValueError('Authoritative house graph is missing or belongs to another vessel')
    if graph.get('kind') == 'parametric-house':
        # Resolve against the same frozen base hull used by the composer,
        # not a caller's potentially adapted rendering surface.
        from ..composer import HULLS, hull_input
        from .graph import build_parts
        hull = next((h for h in HULLS if h['id'] == recipe['hull_id']), None)
        if hull is None:
            raise ValueError('Unknown parametric house graph hull')
        spec, _ = hull_input(hull)
        return build_parts(spec, deepcopy(graph))
    return build_resolved_parts(graph)


def authored_storey_intervals(recipe):
    """Renderer-facing occupied intervals, keyed by stable component identity.

    Only authoritative graphs may drive finishing. The geometry resolver has
    already checked these declarations before production painting.
    """
    if recipe.get('geometry_source') != 'house_graph':
        return None
    return {node['id']: tuple(tuple(level['z']) for level in node['storeys'])
            for node in recipe['house_graph']['nodes'] if 'storeys' in node}


def parts_for_role(recipe, parts, role):
    """Return geometry in renderer order, selected by authoritative graph role.

    Parametric node IDs need not be emitted mesh names; the graph compiler
    owns that mapping. No lookup in a stale preview snapshot.
    """
    if recipe.get('geometry_source') != 'house_graph':
        raise ValueError('Role selection requires an authoritative graph')
    from .semantics import component_role
    graph = recipe['house_graph']
    if graph.get('kind') == 'parametric-house':
        from .graph import part_name
    elif graph.get('kind') == 'resolved-house':
        def part_name(node):
            return node['part']['name']
    else:
        raise ValueError('Unknown authoritative house graph kind')
    names = {part_name(node) for node in graph['nodes'] if component_role(node).value == role}
    return [part for part in parts if part['name'] in names]


def edit_resolved_decoration(recipe, edit):
    """Edit decoration of authoritative resolved parts, preserving graph metadata.

    The callback receives a private list in render order. It may change
    decoration, not the number, identities or geometry of components.
    Validate before committing either the graph or its derived snapshot.
    """
    if recipe.get('geometry_source') != 'house_graph':
        raise ValueError('Decoration edit requires graph authority')
    original = recipe_graph_parts(recipe)
    graph = deepcopy(recipe['house_graph'])
    if graph.get('kind') != 'resolved-house':
        raise ValueError('Decoration edit requires resolved graph')
    parts = [node['part'] for node in graph['nodes']]
    edit(parts)
    geometry_keys = ('name', 'box', 'poly', 'sweep', 'cylinder', 'segments', 'fixed', 'smooth', 'ch')
    def geometry(part):
        return {k: part[k] for k in geometry_keys if k in part}
    if [geometry(p) for p in parts] != [geometry(p) for p in original]:
        raise ValueError('Decoration edit changed geometry')
    if len(parts) != len(graph['nodes']):
        raise ValueError('Decoration edit changed component count')
    for node, part in zip(graph['nodes'], parts):
        node['part'] = part
    projection = build_resolved_parts(graph)
    recipe['house_graph'] = graph
    recipe['preview_parts'] = projection
    return recipe
