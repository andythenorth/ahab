"""Wheelhouse-first assembly of the existing reviewed R20/R26 bridge island.

The frozen hull provides the initial notch datum and available beam. The linked
cargo allocator subsequently resolves the final longitudinal station of the
whole island. Physical ``on`` edges, mesh ordering and existing painters are
unchanged. This is a family adapter, not a new global graph resolver.
"""
from math import isfinite
from .collier_reference_adapter import from_recipe
from .resolved import build_resolved_parts
from ..composition.mesh_geometry import R26_ENCLOSURES
from ..composition.components import get
from ..composition import bridge_wings
from .operations import rng
from ..hull import SCALE

# Existing reviewed R20 dimensions (native units), not new selectable presets.
STOREY_HEIGHT = {80: 4.6, 96: 5.0, 112: 5.7, 128: 5.7}
SEAT = bridge_wings.SEAT
EDGE = bridge_wings.EDGE
RAIL_WIDTH = bridge_wings.RAIL_WIDTH


def wheelhouse_origin(definition, spec, profile):
    """Place the chosen enclosure inside the hull's initial bridge envelope."""
    d = R26_ENCLOSURES[definition.geometry]
    beam = spec['beam'] * SCALE
    return (profile['profile_x'][3] + EDGE, (beam-d.beam)/2,
            profile['profile_z'][4] + STOREY_HEIGHT[spec['length_px']] - SEAT)


def support_box(cab, spec, profile):
    """Derive the lower storey from the mounted enclosure and hull constraints.

    The roof of this storey is the bridge weatherdeck. No deck or wing rail is
    included in the intrinsic wheelhouse. Hull beam controls its outer edges.
    """
    a,b,l,u,z,_ = cab['box']
    beam = spec['beam'] * SCALE
    margin = .015 * beam
    bounds = [a-EDGE,b,margin,beam-margin,profile['profile_z'][3]-.12,z+SEAT]
    if not (0 <= bounds[0] < b <= spec['length_px'] and
            margin+EDGE+RAIL_WIDTH < l < u < beam-margin-EDGE-RAIL_WIDTH and
            bounds[4] < z and abs(l+u-beam)<1e-8):
        raise ValueError('R26 wheelhouse does not fit the hull/support envelope')
    return bounds


def deck_edge_boxes(cab, deck):
    """Compatibility entry point for the exact reviewed enabled perimeter."""
    return bridge_wings.reviewed_perimeter(cab,deck)


def select_wings(recipe,cab,deck):
    policy=recipe.get('wing_policy','reviewed')
    fits=bridge_wings.compatible(cab,deck)
    if policy=='reviewed':
        if not fits:raise ValueError('Reviewed wings lack lateral clearance')
        return True
    if policy=='mixed':
        if not fits:return False
        if not recipe['strength']:return True
        # Independent seeded shuffled pairs; other choices retain their RNG.
        order=list(bridge_wings.OPTIONS)
        i=recipe['ordinal']
        rng(recipe['seed'],'merchant-wings',recipe['length_px'],i//len(order)).shuffle(order)
        return order[i%len(order)]
    if type(policy) is not bool or (policy and not fits):
        raise ValueError('Incompatible wing selection: '+str(policy))
    return policy


def _reviewed_endpoints(name, computed, reference):
    # Preserve historical float representations at coincident ray-hit edges.
    # This is a compatibility assertion, not an alternative geometry generator.
    if len(computed)!=len(reference) or any(not isfinite(a) or abs(a-b)>1e-12
                                           for a,b in zip(computed,reference)):
        raise ValueError(f'{name}: wheelhouse-first geometry differs from reviewed arrangement')
    return list(reference)


def compose_bridge(recipe, spec, profile):
    """Resolve cab -> wing option -> lower storey/perimeter -> cargo allocation.

    Validate the original enabled geometry against reviewed endpoint evidence
    before applying the boolean wing choice. The frozen arrangement
    still supplies the intrinsic cab, stern and decoration metadata.
    """
    graph = recipe['house_graph']; by = {n['id']: n for n in graph['nodes']}
    definition = from_recipe(recipe)
    cab_node = by['wheelhouse']; deck_node = by['bridge-island']
    if cab_node['on'] != deck_node['id'] or deck_node['on'] != 'hull':
        raise ValueError('Unexpected reviewed R26 support topology')
    old = cab_node['part']
    cab = definition.instantiate(wheelhouse_origin(definition,spec,profile))
    cab['box'] = _reviewed_endpoints('wheelhouse',cab['box'],old['box'])
    cab = {**old,**cab}
    deck = support_box(cab,spec,profile)
    deck = _reviewed_endpoints('bridge-island',deck,deck_node['part']['box'])
    edges = deck_edge_boxes(cab,deck)
    siblings = {n['id'] for n in graph['nodes'] if n['on']=='bridge-island'}
    if siblings != set(edges)|{'wheelhouse'}:
        raise ValueError('Unexpected reviewed R26 deck attachments')
    # Validate the complete assembly before committing. Keep node order, role
    # metadata and the legacy rail painters' ownership inputs exactly intact.
    edge_boxes = {name:_reviewed_endpoints(name,box,by[name]['part']['box'])
                  for name,box in edges.items()}
    enabled=select_wings(recipe,cab,deck)
    cab_node['part'] = cab
    if recipe.get('wing_policy','reviewed')!='reviewed':
        recipe['wing_configuration']=enabled
        recipe['wing_mesh']='wing.merchant-panelled'
        recipe['navigation_policy']='merchant-pair'
        recipe['label']+=' / wings: '+('on' if enabled else 'off')
    if recipe.get('wing_policy','reviewed')=='reviewed':
        # Preserve exact reviewed endpoints and all historical metadata.
        deck_node['part']['box']=deck
        for name,box in edge_boxes.items():by[name]['part']['box']=box
    else:
        deck_node['part']['box']=deck
        if not enabled:deck_node['part']['light_mount']='lower-house'
        deck_node['part']['open_bridge_deck']=True
        resolved=get('wing.merchant-panelled').instantiate(cab=cab,deck=deck,enabled=enabled)
        new={p['name']:p for p in resolved}
        removed=set(edge_boxes)-set(new)
        graph['nodes']=[node for node in graph['nodes'] if node['id'] not in removed]
        # The graph is authoritative, but retain consistent legacy support evidence.
        if 'support' in graph.get('layout',{}):
            graph['layout']['support']=[edge for edge in graph['layout']['support'] if not removed.intersection(edge)]
        for name,part in new.items():
            if name not in by:
                # New transverse rails belong to the existing supporting deck.
                node=dict(id=name,on='bridge-island',part=part,semantic_role='rail')
                graph['nodes'].append(node)
                graph['layout']['support'].append(['bridge-island',name])
                continue
            # Preserve exact authored endpoints for unchanged solid panels.
            if enabled:
                # Only the inboard thickness and height of aft rails change.
                box=list(edge_boxes[name])
                if name in ('deck-rail-port','deck-rail-starboard'):
                    inner=3 if name=='deck-rail-port' else 2
                    box[inner]=part['box'][inner]
                    box[5]=part['box'][5]
                part={**part,'box':box}
            by[name]['part'].update(part)
    recipe['preview_parts'] = build_resolved_parts(graph)
    return recipe
