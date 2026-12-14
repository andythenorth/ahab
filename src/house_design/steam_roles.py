"""Author functional declarations for the reviewed Gen 2 steam architectures.

Only the family constructors call these adapters. Frozen template IDs are
part of their design vocabulary, not global identifier heuristics. Occupied
intervals describe the reviewed single-level envelope (including seating
allowance); where a known floor profile exists it remains the face painter's
authority. They do not certify usable interior volume or visual articulation.
"""
from .semantics import declare_role


def collier(graph, *, reviewed):
    for node in graph['nodes']:
        name, p = node['id'], node['part']
        if name == 'bridge-island':
            # R19/R20 studies specify a lower house and a separate wheelhouse.
            # The stair record owns the exposed lower-house floor datum, not
            # the submerged/notched portion of the island's box.
            interval = None
            if reviewed:
                if 'r13_stair' in p:
                    interval = p['r13_stair'][4:6]
                elif 'r12_stair' in p:
                    interval = p['r12_stair'][1:3]
            declare_role(node, 'island', occupied=interval)
        elif name == 'wheelhouse':
            declare_role(node, 'wheelhouse', occupied=p['box'][4:6])
        elif name == 'aft-service-cabin':
            declare_role(node, 'service', occupied=p['box'][4:6])
        elif name == 'aft-machinery':
            declare_role(node, 'machinery')
        elif name == 'boiler-casing':
            declare_role(node, 'casing')
        elif name == 'island-foundation':
            declare_role(node, 'foundation')
        elif name.startswith('bridge-wing-'):
            declare_role(node, 'bridge-wing')
        elif name.startswith(('deck-rail-', 'aft-rail-')):
            declare_role(node, 'rail')
        elif name == 'funnel-stack':
            declare_role(node, 'funnel')
        elif name.startswith(('aft-vent-', 'r25-deck-vent-')):
            declare_role(node, 'vent')
        elif name in ('aft-locker','r25-aft-locker'):
            declare_role(node, 'store')
        elif name == 'r25-deck-skylight':
            declare_role(node, 'skylight')


def passenger(graph):
    for node in graph['nodes']:
        name,p = node['id'],node['part']
        facade=p.get('house_decals',{}).get('facade')
        if facade in ('lower-pax','saloon','wheelhouse'):
            role = {'lower-pax':'saloon','saloon':'saloon','wheelhouse':'wheelhouse'}[facade]
            declare_role(node,role,occupied=p['box'][4:6])
        elif facade == 'full-storey-bulwark':
            # A glazing-bearing side skin is not another occupied volume.
            declare_role(node,'saloon-wall')
        elif name.startswith('bulwark-'):
            declare_role(node,'bulwark')
        elif name.startswith('weather-deck-'):
            declare_role(node,'weather-deck')
        elif name.startswith('funnel-') and 'cylinder' in p:
            declare_role(node,'funnel')


def mail(graph):
    for node in graph['nodes']:
        name,p = node['id'],node['part']
        facade=p.get('house_decals',{}).get('facade')
        # The builder explicitly assigns facade intent to the corresponding
        # cabin/body. Do not equate roof slabs, posts or bulwarks with storeys.
        roles={'lower-mail':'accommodation','aft-passenger':'saloon',
               'saloon':'saloon','wheelhouse':'wheelhouse','companionway':'access'}
        if facade in roles:
            role=roles[facade]
            declare_role(node,role,occupied=p['box'][4:6] if role!='access' else None)
        elif name in ('forecastle-house','enclosed-poop'):
            # End enclosure function is not specific enough to infer occupancy.
            declare_role(node,'service')
        elif name == 'stern-steering-house':
            declare_role(node,'steering')
        elif name == 'bridge-wing':
            declare_role(node,'bridge-wing')
        elif name.startswith('bulwark-'):
            declare_role(node,'bulwark')
        elif '-rail-' in name:
            declare_role(node,'rail')
        elif name.endswith('-weather-deck') or name == 'promenade-roof':
            declare_role(node,'weather-deck')
        elif '-post-' in name:
            declare_role(node,'structural-post')
        elif name.startswith('funnel-') and 'cylinder' in p:
            declare_role(node,'funnel')
        elif name.startswith('lifeboat-'):
            declare_role(node,'lifeboat')
        elif name.startswith('poop-vent-'):
            declare_role(node,'vent')
