"""Author the existing resolved-house graph from native primitive sections.

Each structural solid has a unique graph identity, a declared attachment and
an independent paint component (legacy shaders can group multiple solids).
The sections, not a stale compatibility box or preview, drive triangle emission.
"""
import numpy as np
from ..component_geometry import sweep_bounds
from .. import primitives
from .resolved import build_resolved_parts, recipe_graph_parts
from .semantics import declare_role
from .cargo_space import edge_reference, resolve_edge


class NativeHouse:
    def __init__(self, recipe, *, archetype, frame='centred-native'):
        self.graph=dict(version=1,kind='resolved-house',hull_id=recipe.get('hull_id'),
                        family=recipe.get('family'),candidate=recipe.get('id'),
                        archetype=archetype,coordinate_frame=frame,nodes=[],layout={'support':[]})

    def add(self, identity, paint, parent, role, sections, *, occupied=None):
        part=dict(name=identity,paint_component=paint,sweep=np.asarray(sections,dtype=float).tolist(),
                  box=list(sweep_bounds(sections)),ch=0,window=False)
        node=dict(id=identity,on=parent,part=part)
        declare_role(node,role,occupied=occupied)
        self.graph['nodes'].append(node);self.graph['layout']['support'].append([parent,identity])
        return part

    def box(self, identity, paint, parent, role, *args, **kwargs):
        from ..composition.funnel_meshes import native_chamfer_sections
        factory = native_chamfer_sections if role in ("funnel", "exhaust") else primitives.box_sections
        return self.add(identity,paint,parent,role,factory(*args,**kwargs))

    def cyl(self, identity, paint, parent, role, *args, **kwargs):
        from ..composition.funnel_meshes import native_round_sections
        factory = native_round_sections if role in ("funnel", "exhaust") else primitives.cylinder_sections
        return self.add(identity,paint,parent,role,factory(*args,**kwargs))


def checked_parts(graph):
    parts=build_resolved_parts(graph)
    for p in parts:
        if not isinstance(p.get('paint_component'),str) or not p['paint_component']:
            raise ValueError(f"{p['name']}: missing native paint component")
        if 'sweep' not in p or 'box' not in p or not np.allclose(sweep_bounds(p['sweep']),p['box'],rtol=0,atol=1e-7):
            raise ValueError(f"{p['name']}: inconsistent native swept geometry")
    return parts


def resolve(recipe, author):
    if recipe.get('geometry_source')=='house_graph':
        # Standard identity, dependency and geometry validation.
        recipe_graph_parts(recipe)
        graph=recipe['house_graph']
        if graph.get('coordinate_frame')!='centred-native':
            raise ValueError('Invalid working-craft graph coordinate frame')
    else:
        graph=author(recipe)  # old saved recipes retain their authored dimensions
    return graph,checked_parts(graph)


def faces(parts):
    result=[]
    for p in parts:primitives.sweep(result,p['paint_component'],p['sweep'])
    return result


def work_reservation(graph, part, start, end, *, direction):
    if direction not in ('fore','aft'):raise ValueError('Invalid working deck direction')
    graph['work_reservation']=dict(direction=direction,start=start,end=end,
        attached=edge_reference(part,0 if direction=='fore' else 1,end if direction=='fore' else start))


def resolve_work(graph, parts, length):
    decl=graph['work_reservation'];edge=resolve_edge(decl['attached'],parts)
    if decl['direction']=='fore':start,end=decl['start'],edge
    elif decl['direction']=='aft':start,end=edge,decl['end']
    else:raise ValueError('Invalid working deck direction')
    if not 0<=start<end<=length:raise ValueError('Infeasible working deck reservation')
    return start,end


def attach(recipe, author):
    graph=author(recipe);recipe['house_graph']=graph;recipe['geometry_source']='house_graph'
    recipe['preview_parts']=checked_parts(graph)
    return recipe


def geometry_report(recipe):
    """Authoritative native envelopes, separate from legacy recipe dimensions."""
    if recipe.get('geometry_source')!='house_graph':return {}
    graph=recipe['house_graph'];parts=checked_parts(graph)
    return dict(native_parts=[dict(name=p['name'],box=p['box']) for p in parts],
                working_span=list(resolve_work(graph,parts,recipe['L'])))
