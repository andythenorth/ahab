"""Common semantic projection of authored architectural roles and storeys."""
from dataclasses import dataclass
from math import isfinite

ROLE_MAP = {'bridge':'wheelhouse', 'wheelhouse':'wheelhouse', 'stack':'funnel',
            'funnel':'funnel', 'saloon':'saloon', 'service':'service',
            'accommodation':'accommodation', 'base':'base', 'upper':'upper',
            'shoulder':'shoulder', 'visor':'bridge-visor', 'vehicle':'vehicle-wall',
            'deck':'vehicle-roof', 'store':'store', 'access':'access', 'vent':'vent',
            'crane-plinth':'crane-plinth', 'cold-store':'cold-store', 'island':'island',
            'bridge-wing':'bridge-wing', 'vehicle-wall':'vehicle-wall',
            'vehicle-roof':'vehicle-roof', 'bridge-visor':'bridge-visor',
            'rail':'rail', 'vehicle-bulkhead':'vehicle-bulkhead',
            'wheelhouse-roof':'wheelhouse-roof', 'exhaust':'exhaust',
            'mast':'mast', 'derrick':'derrick', 'hold':'hold',
            **{k:k for k in ('machinery','casing','foundation','weather-deck','bulwark',
                             'saloon-wall','structural-post','lifeboat','skylight','steering')}}

@dataclass(frozen=True)
class Role:
    value: str | None
    source: str


def component_role(node):
    """Read authored labels; unknown roles remain unchecked."""
    p = node.get('part', {})
    candidates = [('semantic_role', node.get('semantic_role')), ('role', node.get('role'))]
    candidates += [(k+'.role', p.get(k, {}).get('role')) for k in ('house_decals','ferry_decal')]
    candidates += [(k,p.get(k)) for k in ('new_role','freight_role','loft_role')]
    for source,value in candidates:
        if isinstance(value,str) and value in ROLE_MAP:
            return Role(ROLE_MAP[value],source)
    if node['id'] in ('wheelhouse','wheelhouse-fore','wheelhouse-aft','crown-bridge'):
        return Role('wheelhouse','legacy-id')
    if node['id'] in ('bridge-wing','bridge-wing-port','bridge-wing-starboard'):
        return Role('bridge-wing','legacy-id')
    if node['id'] == 'vehicle-roof':
        return Role('vehicle-roof','legacy-id')
    if 'cylinder' in p and node['id'].startswith('funnel'):
        return Role('funnel','legacy-cylinder-id')
    return Role(None,'unchecked')


def declare_role(node, role, *, occupied=None):
    """Author a role and, when justified, a single occupied envelope."""
    node['semantic_role'] = role
    if occupied is not None:
        node['storeys'] = [dict(id='occupied-level', z=list(occupied))]
    validate_semantics(node)


def validate_semantics(node):
    if 'semantic_role' in node and (not isinstance(node['semantic_role'],str) or node['semantic_role'] not in ROLE_MAP.values()):
        raise ValueError(f"{node['id']}: unknown canonical semantic role")
    if 'storeys' not in node:
        return
    storeys=node['storeys']; p=node.get('part',{})
    if 'box' not in p or not isinstance(storeys,list) or not storeys:
        raise ValueError(f"{node['id']}: storeys require resolved box and nonempty list")
    lo,hi=p['box'][4:6]; previous=lo; ids=set()
    for s in storeys:
        if not isinstance(s,dict) or not isinstance(s.get('z'),(list,tuple)) or len(s['z'])!=2:
            raise ValueError(f"{node['id']}: malformed authored storey")
        ident=s.get('id'); a,b=s['z']
        if (not isinstance(ident,str) or not ident or ident in ids or
            not all(isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) for v in (a,b)) or not lo<=a<b<=hi or a<previous):
            raise ValueError(f"{node['id']}: invalid or overlapping authored storey")
        previous=b;ids.add(ident)


def semantic_report(graph):
    if not graph:
        return {'status':'unchecked','reason':'No house graph','components':[]}
    rows=[]
    for node in graph.get('nodes',[]):
        role=component_role(node)
        rows.append(dict(component=node['id'],role=role.value,source=role.source,
                         storeys=node.get('storeys'),storey_status='authored' if 'storeys' in node else 'unchecked'))
    return dict(status='measured' if rows else 'unchecked',components=rows,
                wheelhouses=[r['component'] for r in rows if r['role']=='wheelhouse'])
