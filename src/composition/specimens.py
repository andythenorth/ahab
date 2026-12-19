"""Demonstration-only geometry and native ray-hit laboratory. Never production vocabulary."""
from dataclasses import dataclass
from types import SimpleNamespace
import numpy as np
from ..hull import HEADING_DEGREES, SCALE, W, H
from ..mesh import trace

@dataclass(frozen=True)
class Specimen:
    id: str
    name: str
    description: str
    tags: tuple
    operation: str
    headings: tuple

    def scene(self):
        from ..render_variants import rect
        if self.operation=='funnel':
            return [dict(name='funnel-specimen',cylinder=[11,0,0,3.2,13],segments=24,fixed=True,smooth=True)]
        if self.operation=='deckhouse':return [rect('specimen',0,22,-6,6,0,7)]
        if self.operation=='deck':return [rect('deck-specimen',0,22,-6,6,0,2)]
        if self.operation=='landing':return [rect('wheelhouse',0,28,-8,8,0,7),rect('deck-landing',-3,31,-11,11,-1,0)]
        if self.operation=='mast':return [rect('mast-crossbar',10,11,-7,7,8,9),rect('mast-upright',10,11,-.5,.5,0,8)]
        if self.operation=='wheelhouse':return [rect('wheelhouse',0,28,-8,8,0,7)]
        raise ValueError(self.operation)

    def metadata(self):
        return dict(id=self.id,name=self.name,description=self.description,tags=self.tags,operation=self.operation,
                    headings=self.headings,status='demonstration',parameters={'heading':self.headings},palette=(),
                    source='src/composition/specimens.py',applications=(),geometry='demonstration only',parts=self.scene())

_DEFINITIONS=(
    Specimen('specimen.mast','T-mast crossbar','Demonstration of a single pixel on a real solid crossbar.',('mast','light'),'mast',('NE','SW')),
    Specimen('specimen.deckhouse','Plain deckhouse','Controlled rectangular wall faces and neutral roof.',('wall','house'),'deckhouse',('E','SW','N','NE')),
    Specimen('specimen.deck','Horizontal deck','Shallow neutral deck with an uninterrupted top for checkerboards.',('deck','roof'),'deck',('E','SW','N','NE')),
    Specimen('specimen.wheelhouse','Plain wheelhouse','Unadorned large wheelhouse box; identical geometry for glazing and ventilation comparisons.',('window','glazing','house'),'wheelhouse',('E','SW','NE','NW')),
    Specimen('specimen.wheelhouse-landing','Wheelhouse and landing','Same wheelhouse on a real supporting deck, for doors.',('door','deck','house'),'landing',('E','SW','NE','SE','NW')),
    Specimen('specimen.funnel','Cylindrical funnel','Single 24-sided funnel for barrel, cap and livery comparisons.',('funnel','cylinder'),'funnel',('E','SW','N','NE')),
)

def definitions():return _DEFINITIONS

def get(identifier):
    for d in definitions():
        if d.id==identifier:return d
    raise KeyError(identifier)

def find(*tags):return tuple(d for d in definitions() if set(tags).issubset(d.tags))


def bounds(parts):
    boxes=[]
    for part in parts:
        if 'box' in part:boxes.append(part['box'])
        elif 'cylinder' in part:
            x,y,z,r,h=part['cylinder'];boxes.append([x-r,x+r,y-r,y+r,z,z+h])
        else:raise ValueError('Laboratory supports box and cylinder scene bounds')
    b=np.asarray(boxes)
    return np.array([b[:,0].min(),b[:,1].max(),b[:,2].min(),b[:,3].max(),b[:,4].min(),b[:,5].max()])


def trace_scene(parts, heading, *, centre=None):
    """Actual Ahab mesh and dimetric projection at native scale 1."""
    from ..render_variants import mesh
    if heading not in HEADING_DEGREES:raise ValueError('Unknown heading: '+heading)
    if centre is None:centre=bounds(parts).reshape(3,2).mean(axis=1)/SCALE
    else:centre=np.asarray(centre,dtype=float)/SCALE
    a=np.deg2rad(HEADING_DEGREES[heading]);c,s=np.cos(a),np.sin(a)
    rot=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    def transform(compiled):
        return SimpleNamespace(vertices=(compiled.vertices-centre)@rot.T+centre,
            normals=compiled.normals@rot.T,materials=compiled.materials,component_ids=compiled.component_ids)
    cam=np.array([np.sqrt(.75)/np.sqrt(2),-np.sqrt(.75)/np.sqrt(2),.5])
    right=np.array([1,1,0])/np.sqrt(2);up=np.cross(cam,right)
    sx,sy=np.meshgrid((np.arange(W)+.5-W/2)/SCALE,(H/2-np.arange(H)-.5)/SCALE)
    origins=centre+sx[...,None]*right+sy[...,None]*up+cam*3
    def tracer(compiled):return trace(compiled,origins,-cam,affine_grid=True)
    depth,norm,_,ids=tracer(transform(mesh(parts,1)))
    visible=ids!=0
    world=((origins-np.where(visible,depth,0)[...,None]*cam-centre)@rot+centre)*SCALE
    return SimpleNamespace(ids=ids,normals=norm@rot,view_normals=norm,world=world,visible=visible,depth=depth,
                           transform=transform,tracer=tracer,origins=origins,cam=cam,right=right,up=up,centre=centre,rot=rot)


def scene_hits(identifier,heading):
    spec=get(identifier);parts=spec.scene()
    centre=bounds(parts[:1]).reshape(3,2).mean(axis=1)
    return parts,trace_scene(parts,heading,centre=centre)
