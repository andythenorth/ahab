"""Independent mesh geometry operations and experimental R26 extraction.
The six local cab presets reproduce existing frozen geometry and are exposed
as experimental library entries pending review. No arbitrary scaling.
"""
from dataclasses import dataclass
import math
from .bridge_wings import WingMeshDefinition

# Existing R23 mast heights, shared by the mesh and component interfaces.
MAST_HEIGHTS = {80: (5.4,), 96: (6.7, 9.5), 112: (11.8,), 128: (13.0,)}


@dataclass(frozen=True)
class Enclosure:
    length: float
    beam: float
    height: float
    def instantiate(self, origin, name='wheelhouse'):
        x,y,z=map(float,origin)
        if not all(math.isfinite(v) for v in (x,y,z)):raise ValueError('Nonfinite mounting origin')
        return dict(name=name,box=[x,x+self.length,y,y+self.beam,z,z+self.height],ch=0,window=False)


# Existing frozen R20/R26 rectangular enclosures; native units.
# Origin is the forward-port-lower corner, not the transverse centre.
R26_ENCLOSURES = {
    '80-compact': Enclosure(7.34,10.05114,4.2),
    '96-standard': Enclosure(8.34,10.8834,4.2),
    '96-broad': Enclosure(8.34,12.3675,4.55),
    '112-standard': Enclosure(9.14,12.1638,5.6),
    '112-broad': Enclosure(9.14,13.8225,5.95),
    '128-standard': Enclosure(10.19,12.804,5.6),
}


def match_r26(part):
    if part.get('ch')!=0 or 'poly' in part or 'sweep' in part or 'cylinder' in part:
        raise ValueError('Not a reviewed rectangular R26 enclosure')
    a,b,l,r,z,t=part['box']
    matches=[key for key,d in R26_ENCLOSURES.items() if all(math.isclose(v,w,rel_tol=0,abs_tol=1e-8) for v,w in zip((b-a,r-l,t-z),(d.length,d.beam,d.height)))]
    if len(matches)!=1:raise ValueError('Unknown R26 enclosure dimensions')
    return matches[0]


def solid_t_equipment(origin,height,foot,prefix):
    """Original geometry operation; legacy study callers may use other heights."""
    from ..deck_gear import rect
    x,y,z=origin;h=height
    def solid(suffix,z,dx,dy,h,role):
        p=rect(prefix+suffix,x-dx/2,x+dx/2,y-dy/2,y+dy/2,z-.035,z+h);p['r23_role']=role;return p
    return dict(gear_solids=[solid('-foot',z,1.7,1.7,.58,'foot')] if foot else [],
                mast_solids=[solid('-shaft',z+.54,1.26,1.26,h-.54,'solid-shaft'),
                             solid('-crossbar',z+h-1.65,1.32,3.6,1.02,'crossbar'),
                             solid('-head',z+h-.48,1.34,1.34,.75,'head')],
                hatches=[],gear_lines=[],mast_lines=[])



@dataclass(frozen=True)
class MeshDefinition:
    id: str
    name: str
    operation: str
    key: str
    dimensions: dict
    tags: tuple
    description: str
    status: str = 'experimental'
    palette: tuple = ()  # Geometry owns no material or palette.
    source: str = 'src/composition/mesh_geometry.py'
    applications: tuple = ('Reviewed collier',)

    @property
    def parameters(self):
        if self.operation=='mast':return {'height': sorted({v for hs in MAST_HEIGHTS.values() for v in hs}), 'foot': True, 'origin': 'centre at roof'}
        return {'origin': 'forward-port-lower corner' if self.operation=='enclosure' else 'centre at roof', 'geometry': 'fixed; no scaling'}

    def instantiate(self, origin=(0,0,0), *, height=6.7, foot=True, prefix='roof-mast', name=None):
        if self.operation=='enclosure':return R26_ENCLOSURES[self.key].instantiate(origin,name or 'wheelhouse')
        if self.operation=='mast':
            if height not in self.parameters['height']:raise ValueError('Unreviewed mast height')
            return solid_t_equipment(origin,height,foot,prefix)
        from ..deck_gear import rect
        x,y,z=origin;dx,dy,h,role=FITTINGS[self.key]
        p=rect(name or self.key,x-dx/2,x+dx/2,y-dy/2,y+dy/2,z-.035,z+h);p['r23_role']=role
        return p

    def apply(self, *args, **kwargs):return self.instantiate(*args,**kwargs)

    def metadata(self):
        return dict(id=self.id,name=self.name,description=self.description,tags=self.tags,palette=self.palette,source=self.source,applications=self.applications,operation=self.operation,status=self.status,parameters=self.parameters,dimensions=self.dimensions,geometry='Frozen dimensions / executable mesh factory')

FITTINGS={'compass':(1.25,1.25,1.45,'head'),'vent':(1.3,1.3,1.0,'vent')}
_DEFINITIONS=tuple(MeshDefinition('enclosure.r26-'+key,'Merchant enclosure '+key,'enclosure',key,dict(length=d.length,beam=d.beam,height=d.height),('wheelhouse','enclosure'),'Exact rectangular enclosure extracted from reviewed R26 geometry.') for key,d in R26_ENCLOSURES.items())+(
    MeshDefinition('mast.solid-t','Solid T roof mast','mast','t',dict(length=1.7,beam=3.6,height=6.97),('mast','roof'),'Reviewed T mast and optional foot, with discrete existing heights.'),
    MeshDefinition('fitting.roof-compass','Roof compass','fitting','compass',dict(zip(('length','beam','height'),FITTINGS['compass'][:3])),('fitting','roof'),'Existing roof compass geometry.'),
    WingMeshDefinition(),
    MeshDefinition('fitting.roof-vent','Roof vent','fitting','vent',dict(zip(('length','beam','height'),FITTINGS['vent'][:3])),('fitting','roof'),'Existing roof vent geometry.'),
)

from .funnel_meshes import DEFINITIONS as FUNNEL_DEFINITIONS

def definitions():return _DEFINITIONS + FUNNEL_DEFINITIONS

def get(identifier):
    for d in definitions():
        if d.id==identifier:return d
    raise KeyError(identifier)

def find(*tags):return tuple(d for d in definitions() if set(tags).issubset(d.tags))
