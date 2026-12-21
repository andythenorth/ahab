"""Existing R23 roof attachments, independently consumable in a component.
All three fitting geometries come from the independent mesh library.
Retain the existing roof clearance and attachment locations.
"""
from shapely.geometry import box
from ..house_design.operations import footprint
from .mesh_geometry import solid_t_equipment
from .components import get


def roof_equipment(roof, *, height, gear=True, masts=True, reviewed_mesh=False):
    a,b,l,u,_,z=roof['box'];x=a+(b-a)*.55;y=(l+u)/2;poly=footprint(roof)
    spec=dict(gear_solids=[],mast_solids=[],hatches=[],gear_lines=[],mast_lines=[])
    if masts:
        assert poly.buffer(-.18).covers(box(x-.85,y-.85,x+.85,y+.85))
        eq=(get('mast.collier-t-solid').equipment((x,y,z),height=height,foot=gear,prefix='r23-bridge-mast') if reviewed_mesh else solid_t_equipment((x,y,z),height,gear,'r23-bridge-mast'))
        for layer in ('gear_solids','mast_solids'):spec[layer].extend(eq[layer])
    if gear:
        for name,xx,yy in [('compass',a+(b-a)*.23,y),('vent-port',a+(b-a)*.79,y-(u-l)*.23),('vent-starboard',a+(b-a)*.79,y+(u-l)*.23)]:
            definition=get('fitting.roof-compass' if name=='compass' else 'fitting.roof-vent')
            p=definition.instantiate((xx,yy,z),name='r23-'+name)
            x0,x1,y0,y1,_,_=p['box']
            if poly.buffer(-.2).covers(box(x0,y0,x1,y1)):
                spec['gear_solids'].append(p)
    return spec
