"""Experimental R26 reference assembly used by reviewed collier generation.

The component composes independent mesh, wall, roof, aperture and roof-fitting
operations. Selection for the study is restricted to existing collier recipes;
it introduces no new random axes or size interpolation. Legacy graph/painter
metadata remains in the collier adapter, not in the component itself.
"""
from dataclasses import dataclass, asdict
from functools import lru_cache
from types import MappingProxyType
from . import materials, decals, mesh_geometry, roof_fittings
from .mesh_geometry import R26_ENCLOSURES, match_r26
from ..house_design.structure_shader import legacy_or_view_tones


# Enumerated existing combinations from all frozen R20 arrangement slots and
# reviewed R23 modes. Do not form the Cartesian product of these fields.
_EXISTING_CHOICES = {
    '80-compact': (('timber',False,5.4),('white',False,5.4)),
    '96-standard': (('timber',False,6.7),('timber',False,9.5),('timber',True,9.5)),
    '96-broad': (('timber',True,6.7),('timber',True,9.5)),
    '112-standard': (('timber',False,11.8),('timber',True,11.8),('white',False,11.8),('white',True,11.8)),
    '112-broad': (('timber',True,11.8),),
    '128-standard': (('ochre',False,13.0),('ochre',True,13.0),('timber',False,13.0),('timber',True,13.0),('white',False,13.0),('white',True,13.0)),
}


@dataclass(frozen=True)
class ReferenceWheelhouse:
    geometry: str
    material: str
    aperture_mode: str
    mast_height: float

    def __post_init__(self):
        if self.geometry not in R26_ENCLOSURES:raise ValueError('Unknown enclosure')
        n=int(self.geometry.split('-')[0])
        if (self.material.removeprefix('house.'),self.mast_height) not in {('timber' if f=='ochre' else f,h) for f,_,h in _EXISTING_CHOICES[self.geometry]} or not self.material.startswith('house.'):
            raise ValueError('Not an existing reviewed finish/equipment combination')
        if self.aperture_mode!=('D' if n<=96 else 'C'):raise ValueError('Unreviewed glazing mode for size')

    def instantiate(self, origin):
        part=mesh_geometry.get('enclosure.r26-'+self.geometry).instantiate(origin)
        part['reference_wheelhouse']=asdict(self)
        return part

    def paint_roof(self,pixels,roof,world,part):
        return materials.get('roof.wheelhouse-tonal').apply(pixels,roof,world=world,bounds=part['box'])

    def paint_walls(self,pixels,windows,*,part,visible,normals,world,heading=None,audit=None):
        wall=visible&(abs(normals[...,2])<.25)
        materials.get(self.material).apply(pixels,wall,normals=normals,heading=heading)
        windows[wall]=False
        from .face_apertures import paint
        return paint(pixels,windows=windows,visible=visible,normals=normals,world=world,mode=self.aperture_mode,audit=audit,heading=heading)

    def equipment(self,part,*,gear=True,masts=True):
        return roof_fittings.roof_equipment(part,height=self.mast_height,gear=gear,masts=masts,reviewed_mesh=True)


def selected(part):
    data=dict(part['reference_wheelhouse']);data.pop('grey_roof',None)
    if data['material']=='house.ochre':data['material']='house.timber'
    definition=ReferenceWheelhouse(**data)
    if match_r26(part)!=definition.geometry:raise ValueError('Component geometry mismatch')
    return definition



@lru_cache(maxsize=1)
def presets():
    result={}
    for geometry, choices in _EXISTING_CHOICES.items():
        for finish,grey,height in choices:
            finish='timber' if finish=='ochre' else finish
            key=f'{geometry}-{finish}-mast-{height:g}'
            result[key]=ReferenceWheelhouse(geometry,'house.'+finish,'D' if int(geometry.split('-')[0])<=96 else 'C',height)
    return MappingProxyType(result)


def render_isolated(definition, heading):
    """Complete intrinsic enclosure and roof equipment, not collier-owned wings."""
    import numpy as np
    from . import specimens
    from .. import deck_gear
    from ..render_variants import mesh
    p=definition.instantiate((0,0,0));eq=definition.equipment(p)
    centre=specimens.bounds([p]+eq['gear_solids']+eq['mast_solids']).reshape(3,2).mean(axis=1)
    hit=specimens.trace_scene([p],heading,centre=centre)
    a=np.zeros(hit.ids.shape,np.uint8);w=np.zeros_like(hit.visible)
    definition.paint_roof(a,hit.visible&(hit.normals[...,2]>.88),hit.world,p)
    definition.paint_walls(a,w,part=p,visible=hit.visible,normals=hit.normals,world=hit.world,heading=heading)
    layers=deck_gear.draw(eq,a,hit.depth,hit.transform,hit.tracer,mesh,1,hit.origins,hit.cam,hit.right,hit.up,hit.centre,hit.rot)
    for layer in layers:a[layer!=0]=layer[layer!=0]
    return a
