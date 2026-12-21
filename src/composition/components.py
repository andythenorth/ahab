"""Production vocabulary: discrete extracted geometry and executable finishes.

Specimens are deliberately not imported here. Native units; origin is the
forward end, transverse centre and lower mounting plane (wheelhouses), or the
mast centre and deck mounting plane (masts). Vessel callers own support fit.
"""
from dataclasses import dataclass
from functools import lru_cache
import copy
import json
import numpy as np
from ..paths import APP_ROOT
from . import materials, decals

from . import mesh_geometry
from .mesh_geometry import MAST_HEIGHTS

@lru_cache(maxsize=1)
def _frozen():
    return json.loads((APP_ROOT/'vocabulary/production-components.json').read_text())

@dataclass(frozen=True)
class Component:
    id: str
    name: str
    description: str
    tags: tuple
    operation: str
    material_ids: tuple
    decal_ids: tuple
    applications: tuple
    source: str
    placement: str
    geometry: str
    palette: tuple
    status: str = 'extracted'

    @property
    def parameters(self):
        if self.operation == 'mast':
            return {'height': sorted({h for hs in MAST_HEIGHTS.values() for h in hs}),
                    'default_height': 6.7, 'foot': True, 'prefix': 'roof-mast',
                    'origin': 'mast centre at deck/roof; native units'}
        return {'origin': 'forward lower centre; native units', 'name': 'wheelhouse',
                'geometry': 'fixed specimen-sized production variant; no rescaling',
                'style': ['C1','C2'] if self.operation == 'mail' else 'fixed'}

    @property
    def dimensions(self):
        if self.operation == 'mast':
            return {'length': 1.7, 'beam': 3.6, 'height': 6.97, 'note':'default height 6.7; foot penetrates 0.035'}
        a,b,l,r,z0,z1 = _frozen()[self.id]['part']['box']
        return {'length': b-a, 'beam': r-l, 'height': z1-z0}

    def instantiate(self, origin=(0,0,0), *, name='wheelhouse', style=None):
        """Return a new production part; no implicit scaling or grammar selection."""
        if self.operation == 'mast':
            raise TypeError('Use equipment() for a mast assembly')
        p=copy.deepcopy(_frozen()[self.id]['part']);x,y,z=map(float,origin)
        p['name']=name
        p['box']=[v+d for v,d in zip(p['box'],(x,x,y,y,z,z))]
        if 'poly' in p:p['poly']=[[a+x,b+y] for a,b in p['poly']]
        if style is not None:
            if self.operation!='mail' or style not in ('C1','C2'):raise ValueError('Unsupported component style')
            p['house_decals']['steam_glazing']=style
        # This marker is used by the generic face painter for explicit new compositions.
        p['production_component']=self.id
        return p

    def apply(self, pixels, *, part, visible, normals, world, windows=None, heading=None):
        """Finish an owned part, or adopt the same finish on caller-owned geometry.

        Mail expects the original conventional illumination on entry. The
        GCV finish clears existing window bits only on the owned component.
        """
        if self.operation == 'mast':raise TypeError('Use equipment() and deck_gear.draw()')
        if self.operation == 'mail':
            from ..house_design import steam_mail, steam_glazing
            steam_mail.finish(pixels,visible,normals,world,part)
            return steam_glazing.paint(pixels,part=part,visible=visible,normals=normals,world=world,heading=heading)
        if windows is None:windows=np.zeros_like(visible)
        windows[visible]=False
        wall=visible&(abs(normals[...,2])<.2)
        materials.get('house.white').apply(pixels,wall,normals=normals)
        materials.get("roof.wheelhouse-tonal").apply(pixels,visible&(normals[...,2]>.9),world=world,bounds=part["box"])
        from ..house_design.gcv_g2_decals import paint_gcv_fitted
        windows |= paint_gcv_fitted(pixels,visible,normals,world,part,heading=heading)
        return windows

    def equipment(self, origin=(0,0,0), *, height=6.7, foot=True, prefix='roof-mast'):
        """Return native equipment layers for the reviewed solid T mast.

        All options are existing R23 production heights. Placement/support and
        layer toggles are owned by the vessel grammar.
        """
        if self.operation!='mast':raise TypeError('Not an equipment component')
        if height not in {h for hs in MAST_HEIGHTS.values() for h in hs}:raise ValueError('Unreviewed mast height')
        return mesh_geometry.get('mast.solid-t').instantiate(origin,height=height,foot=foot,prefix=prefix)

    def metadata(self):
        return dict(id=self.id,name=self.name,description=self.description,tags=self.tags,
                    palette=self.palette,source=self.source,applications=self.applications,status=self.status,
                    parameters=self.parameters,operation=self.operation,geometry=self.geometry,dimensions=self.dimensions,
                    placement=self.placement,material_ids=self.material_ids,decal_ids=self.decal_ids,
                    definition=_frozen()[self.id] if self.operation!='mast' else {'size_presets':MAST_HEIGHTS})

@dataclass(frozen=True)
class ReferenceComponent:
    id: str = 'wheelhouse.r26-reference'
    name: str = 'R26 modular merchant wheelhouse'
    description: str = 'Experimental collier assembly using existing reviewed enclosure, wall, glazing, roof and fittings. Wings are a separate boolean composition option; lights and access supports are graph-owned. Only existing intrinsic combinations are selectable. See composition.md for terminology and API.'
    tags: tuple = ('wheelhouse','steam','collier','timber','white')
    operation: str = 'reference'
    material_ids: tuple = ('house.white','house.timber','roof.wheelhouse-tonal')
    decal_ids: tuple = tuple(d.id for d in decals.find('window'))+tuple(d.id for d in decals.find('door'))
    mesh_ids: tuple = tuple('enclosure.r26-'+k for k in mesh_geometry.R26_ENCLOSURES)+('mast.solid-t','fitting.roof-compass','fitting.roof-vent')
    applications: tuple = ('Reviewed collier',)
    source: str = 'src/composition/reference_wheelhouse.py; src/house_design/collier_reference_adapter.py'
    placement: str = 'Forward-port-lower corner; flat supported accommodation. Graph supplies support, optional wing perimeter, lights and stairs.'
    geometry: str = 'Six frozen enclosure dimensions; discrete existing roof mast heights'
    palette: tuple = (11,13,14,107,109,111,40,42,43,44,16,17,18,19,70)
    status: str = 'experimental'
    default_preset: str = '112-standard-white-mast-11.8'

    @property
    def parameters(self):
        from .reference_wheelhouse import presets
        return {'preset': list(presets()),'default':self.default_preset,'origin':'forward-port-lower corner; native units','note':'Closed historical combinations; roof colour is not an independent parameter.'}

    def resolve(self, preset=None):
        from .reference_wheelhouse import presets
        return presets()[preset or self.default_preset]

    def instantiate(self, origin=(0,0,0), *, preset=None):
        return self.resolve(preset).instantiate(origin)

    def apply(self, pixels, *, part, visible, normals, world, heading=None, windows=None):
        from .reference_wheelhouse import selected
        definition=selected(part)
        if windows is None:windows=np.zeros_like(visible)
        definition.paint_roof(pixels,visible&(normals[...,2]>.88),world,part)
        return definition.paint_walls(pixels,windows,part=part,visible=visible,normals=normals,world=world,heading=heading)

    def metadata(self):
        from dataclasses import asdict
        from .reference_wheelhouse import presets
        return dict(id=self.id,name=self.name,description=self.description,tags=self.tags,palette=self.palette,source=self.source,applications=self.applications,status=self.status,parameters=self.parameters,operation=self.operation,geometry=self.geometry,placement=self.placement,material_ids=self.material_ids,decal_ids=self.decal_ids,mesh_ids=self.mesh_ids,definition={k:asdict(v) for k,v in presets().items()})


@dataclass(frozen=True)
class GeometryComponent:
    """Expose existing attached geometry once, with its established finish."""
    geometry_definition: object
    material_ids: tuple
    palette: tuple
    decal_ids: tuple = ()

    def __getattr__(self,key):return getattr(self.geometry_definition,key)
    def instantiate(self,*args,**kwargs):return self.geometry_definition.instantiate(*args,**kwargs)
    def apply(self,pixels,*,part,visible,normals,world,heading=None):
        if self.operation=='wing':
            from ..house_design.structure_shader import legacy_or_view_tones
            tones=legacy_or_view_tones(normals,heading)
            pixels[visible]=np.asarray([11,14,14])[tones[visible]]
            return visible
        raise TypeError('Roof fittings use the existing deck_gear equipment finish')
    def metadata(self):
        return {**self.geometry_definition.metadata(),'palette':self.palette,
                'material_ids':self.material_ids,'decal_ids':self.decal_ids,
                'placement':'Graph-mounted; retain support and clearance rules'}


_DEFINITIONS=(
    ReferenceComponent(),
    Component('wheelhouse.gcv-white-112','White coaster wheelhouse',
              'Extracted Gen 2 GCV chamfered bridge with white wall tones, red roof and native fitted panes. No wing or mast is bundled.',
              ('wheelhouse','steam','white','gcv'),'gcv',('house.white','roof.wheelhouse-tonal'),('window.rectangle-1x1','window.rectangle-1x2'),('GCV',),
              'src/house_design/gcv_g2.py; gcv_g2_decals.py; vocabulary/production-components.json',
              'Flat accommodation roof; support entire footprint. Add wings and navigation equipment separately.', 'frozen exemplar / parameterised production finish',(11,13,14,40,42,43,44,17,19)),
    Component('wheelhouse.mail-timber-80','Timber mail-packet wheelhouse',
              'Extracted M14 wheelhouse; timber finish with the actual D4/C1/C2 wheelhouse treatment. Glazing uses forward and lateral faces; canonical timber wall and wheelhouse roof shaders. No lights or mast bundled.',
              ('wheelhouse','steam','timber','mail'),'mail',('house.timber','roof.wheelhouse-tonal'),tuple(d.id for d in decals.find('window')),('Gen 2 mail packet',),
              'src/house_design/steam_mail.py; mail_packet.py; vocabulary/production-components.json',
              'Flat supported roof; preserve initial conventional illumination and face ownership. C1 and C2 are visually equivalent for this role.', 'frozen exemplar / parameterised production finish',(16,17,18,107,109,111,40,42,43,44)),
    Component('mast.collier-t-solid','Collier solid T roof mast',
              'Reviewed R23 shaft, transverse crossbar, head and optional foot; fully meshed, no projected lines. Separate ship light and derrick policies.',
              ('mast','t-shaped','steam','roof','collier'),'mast',(),(),('Reviewed collier',),
              'src/house_design/collier_r23.py; src/deck_gear.py: draw',
              'Flat roof; foot clearance of 1.7 × 1.7 plus existing 0.18 inset; check overhead and adjacent equipment. Foot follows gear layer.', 'generated / discrete existing height presets',(2,3,4,5,7,9,10,64,65,66,67)),
)

# Enclosures are intrinsic wheelhouse geometry, not stand-alone ship parts.
# The existing mast component already owns its T-mast mesh.
_ATTACHMENTS=(
    GeometryComponent(mesh_geometry.get('wing.merchant-panelled'),('house.white',),(11,14)),
    GeometryComponent(mesh_geometry.get('fitting.roof-compass'),(),(3,4,5,7)),
    GeometryComponent(mesh_geometry.get('fitting.roof-vent'),(),(7,9,11,12)),
)
from .funnel_meshes import DEFINITIONS as FUNNELS

def definitions():return _DEFINITIONS+_ATTACHMENTS+FUNNELS

def get(identifier):
    for d in definitions():
        if d.id==identifier:return d
    raise KeyError(identifier)

def find(*tags):return tuple(d for d in definitions() if set(tags).issubset(d.tags))


def resolve(record):
    """Resolve a single-solid authored component; legacy records remain readable."""
    from .mesh_instances import resolve as resolve_instance
    return resolve_instance(record)
