"""Funnel geometry vocabulary. Native units; x increases towards the stern.
Geometry is independent of the funnel material. Production fits preserve authored native dimensions, tessellation and support.
Presets are nominal sizes; fitting does not imply changing a ship silhouette.
"""
from dataclasses import dataclass
import math
import numpy as np


def _cylinder_part(name, origin, radius, height, *, segments=24, fixed=False, **extra):
    if not all(math.isfinite(v) for v in (*origin,radius,height)) or min(radius,height)<=0:
        raise ValueError('Invalid funnel dimensions')
    return dict(name=name,cylinder=[*origin,radius,height],segments=segments,fixed=fixed,smooth=True,**extra)


def cylinder_rings(part, scale):
    # Retain historical operation order for exact raster replay.
    from ..hull import SCALE
    x,y,z,r,h=part['cylinder'];th=np.arange(part['segments'])*2*np.pi/part['segments'];rx=r/(scale if part['fixed'] else 1)
    return [[((x+rx*np.cos(t))/SCALE,(y+r*np.sin(t))/SCALE,zz/SCALE) for t in th] for zz in (z,z+h)]


def _instance(key, name, origin, preset, fit):
    from .components import resolve
    return resolve(dict(id=name,kind='instance',component='funnel.'+key,
                        origin=list(origin),parameters=dict(preset=preset,fit=fit)))


def nearest_preset(key, length, beam, height):
    """Select nominal stock size; exact fitted dimensions are instance parameters."""
    return min(PRESETS[key],key=lambda k:sum(math.log(a/b)**2 for a,b in
        zip((length,beam,height),PRESETS[key][k][:3])))


def round_record(name, origin, radius, height, *, segments=24, fixed=False):
    return dict(id=name,kind='instance',component='funnel.round',origin=list(origin),
                parameters=dict(preset=nearest_preset('round',radius*2,radius*2,height),
                                fit=dict(radius=radius,height=height,segments=segments,fixed=fixed)))


def cylinder_part(name, origin, radius, height, *, segments=24, fixed=False, **extra):
    from .components import resolve
    part=resolve(round_record(name,origin,radius,height,segments=segments,fixed=fixed))
    part.update(extra)
    return part


def resolve_cylinder(part):
    """Resolve cylindrical legacy/frozen parts at the consumption boundary."""
    x,y,z,r,h=part['cylinder']
    fitted=cylinder_part(part['name'],(x,y,z),r,h,segments=part['segments'],fixed=part['fixed'])
    return {**part, 'cylinder':fitted['cylinder'], 'segments':fitted['segments'], 'fixed':fitted['fixed']}


def native_round_sections(origin,radius,height):
    part=_instance('round','funnel',origin,nearest_preset('round',radius*2,radius*2,height),
                   dict(radius=radius,height=height,representation='native'))
    return [np.asarray(r) for r in part['sweep']]


def native_chamfer_sections(a,b,w,z,h,y=0,front=1.1,rear=1.1):
    part=_instance('chamfered','funnel',((a+b)/2,y,z),nearest_preset('chamfered',b-a,w,h),
                   dict(span=[a,b],beam=w,height=h,front=front,rear=rear))
    return [np.asarray(r) for r in part['sweep']]


def steam_segment_sections(x, base, lo, hi, radius):
    part=_instance('round','funnel',(x,0,base),nearest_preset('round',radius*2,radius*2,hi-lo),
                   dict(radius=radius,levels=[lo,hi],representation='steam-segment'))
    return [np.asarray(r) for r in part['sweep']]


def ropax_stack(name, a, b, beam, y, z0, z1, form='original', *, length=None, limits=None):
    """A single swept stock family; shape options are the established RoPax forms."""
    key='oval' if form=='rounded' else 'swept'
    return _instance(key,name,((a+b)/2,y,z0),nearest_preset(key,b-a,beam,z1-z0),
                     dict(span=[a,b],beam=beam,top=z1,form=form,length=b-a if length is None else length,limits=[y-beam/2,y+beam/2] if limits is None else limits))


def _swept_part(name,rings):
    from ..component_geometry import sweep_bounds
    rings=np.asarray(rings)
    return dict(name=name,sweep=rings.tolist(),box=list(sweep_bounds(rings)),poly=rings[0,:,:2].tolist(),ch=0,window=False)


def _ropax_sections(a,b,beam,y,z0,z1,form,length,limits):
    from ..component_geometry import chamfered_plan
    from shapely.geometry import Polygon
    def outline(a,b,hw,ch):
        return np.array(chamfered_plan(a,b,y-hw,y+hw,min(ch,(b-a)*.2,hw*.35)))
    # Preserve the original arithmetic and vertex order.
    fl=length
    base=np.array(chamfered_plan(a,b,*limits,min(.55,(b-a)*.2,beam/2*.35)))
    roof=outline(a+fl*.16,b-fl*.06,beam*.40,.45)
    if form=='original':
        return tapered_sections(base,roof,z0,z1)
    c=(base.min(0)+base.max(0))/2;span=np.ptp(base,axis=0);height=z1-z0;bound=Polygon(base)
    if form=='rounded':
        th=np.arange(12)*2*np.pi/12;xy=c+np.c_[np.cos(th),np.sin(th)]*span*.46
        while not bound.buffer(1e-7).covers(Polygon(xy)):xy=c+(xy-c)*.95
        base=xy;roof=c+(xy-c)*[.78,.85]+[span[0]*.045,0];z1=z0+height*1.04
    elif form=='raked':
        roof=c+(base-c)*[.64,.78]+[span[0]*.13,0];z1=z0+height*1.06
    elif form=='squat':
        roof=c+(base-c)*[.94,.92]+[span[0]*.015,0];z1=z0+height*.82
    else:raise ValueError('Unknown RoPax funnel form')
    assert bound.buffer(1e-7).covers(Polygon(base)) and bound.buffer(1e-7).covers(Polygon(roof))
    return tapered_sections(base,roof,z0,z1)



def tapered_sections(base, crown, z0, z1):
    return [np.c_[base,np.full(len(base),z0)],np.c_[crown,np.full(len(crown),z1)]]


@dataclass(frozen=True)
class FunnelComponent:
    id: str
    name: str
    key: str
    description: str
    operation: str='funnel'
    status: str='experimental'
    material_ids: tuple=('funnel.painted-steel',)
    decal_ids: tuple=()

    @property
    def palette(self):
        from .materials import get
        return get(self.material_ids[0]).palette
    tags: tuple=('funnel',)
    source: str='src/composition/funnel_meshes.py'
    applications: tuple=()

    @property
    def dimensions(self):
        length,beam,height,rake=PRESETS[self.key]["standard"]
        return dict(length=length,beam=beam,height=height,crown_drop=rake)

    @property
    def parameters(self):
        return dict(preset={k:dict(zip(('length','beam','height','crown_drop'),v)) for k,v in PRESETS[self.key].items()},origin='centre at base',fit={'round':'radius, height, segments, fixed; native and steam-segment representations','chamfered':'span, beam, height, front/rear chamfer','oval':'span, beam, top, nominal length, limits, rounded RoPax form','swept':'span, beam, top, nominal length, limits, original/raked/squat RoPax form','rounded-rectangle':'nominal presets only'}[self.key])

    def instantiate(self,origin=(0,0,0),*,preset='standard',name='funnel',fit=None):
        length,beam,height,rake=PRESETS[self.key][preset]
        x,y,z=map(float,origin)
        if not all(map(math.isfinite,(x,y,z))):raise ValueError('Invalid mounting origin')
        if fit is not None:
            return self._fit(name,origin,fit)
        if self.key=='round':return _cylinder_part(name,(x,y,z),beam/2,height)
        from ..component_geometry import sweep_bounds
        if self.key=='oval':
            th=np.arange(24)*2*np.pi/24
            xy=np.c_[x+length/2*np.cos(th),y+beam/2*np.sin(th)]
            rings=tapered_sections(xy,xy,z,z+height)
            rings[1][:,2]-=rake*(xy[:,0]-x+length/2)/length
        elif self.key=='rounded-rectangle':
            corner=min(length,beam)*.22
            xy=np.vstack([np.c_[cx+corner*np.cos(th),cy+corner*np.sin(th)] for cx,cy,th in (
                (x+length/2-corner,y+beam/2-corner,np.linspace(0,np.pi/2,5)),
                (x-length/2+corner,y+beam/2-corner,np.linspace(np.pi/2,np.pi,5)),
                (x-length/2+corner,y-beam/2+corner,np.linspace(np.pi,1.5*np.pi,5)),
                (x+length/2-corner,y-beam/2+corner,np.linspace(1.5*np.pi,2*np.pi,5)))])
            rings=tapered_sections(xy,xy,z,z+height)
            rings[1][:,2]-=rake*(xy[:,0]-x+length/2)/length
        elif self.key=='chamfered':
            rings=native_chamfer_sections(x-length/2,x+length/2,beam,z,height,y,front=.55,rear=.55)
        else:
            from ..component_geometry import chamfered_plan
            base=chamfered_plan(x-length/2,x+length/2,y-beam/2,y+beam/2,.55)
            crown=chamfered_plan(x-length/2+length*.16,x+length/2-length*.06,y-beam*.4,y+beam*.4,.45)
            rings=tapered_sections(base,crown,z,z+height)
        return dict(name=name,sweep=np.asarray(rings).tolist(),box=list(sweep_bounds(rings)),poly=np.asarray(rings[0])[:,:2].tolist(),ch=0,window=False)

    def _fit(self,name,origin,fit):
        """Only named shape-specific physical parameters, never vertex overrides."""
        x,y,z=origin
        def positive(*values):
            if not all(math.isfinite(v) and v>0 for v in values):raise ValueError('Invalid funnel fit')
        keys=set(fit)
        if self.key=='round':
            if 'radius' not in fit:raise ValueError('Missing radius')
            radius=fit['radius'];positive(radius)
            mode=fit.get('representation','cylinder')
            if mode=='cylinder' and keys=={'radius','height','segments','fixed'}:
                positive(fit['height'])
                if fit['segments'] not in (12,16,24,32) or not isinstance(fit['fixed'],bool):raise ValueError('Invalid cylinder representation')
                return _cylinder_part(name,origin,radius,fit['height'],segments=fit['segments'],fixed=fit['fixed'])
            if mode=='native' and keys=={'radius','height','representation'}:
                from ..primitives import cylinder_sections
                positive(fit['height'])
                return _swept_part(name,cylinder_sections(origin,radius,fit['height']))
            if mode=='steam-segment' and keys=={'radius','levels','representation'}:
                lo,hi=fit['levels'];positive(hi-lo)
                if not math.isfinite(lo):raise ValueError('Invalid segment level')
                th=np.arange(16)*2*np.pi/16
                return _swept_part(name,[np.c_[x+0.*t+radius*np.cos(th),radius*np.sin(th),np.full(16,z+t)] for t in (lo,hi)])
        elif self.key=='chamfered' and keys=={'span','beam','height','front','rear'}:
            from ..primitives import box_sections
            a,b=fit['span'];positive(b-a,fit['beam'],fit['height'],fit['front'],fit['rear'])
            return _swept_part(name,box_sections(a,b,fit['beam'],z,fit['height'],y,front=fit['front'],rear=fit['rear']))
        elif self.key in ('oval','swept') and keys=={'span','beam','top','form','length','limits'}:
            a,b=fit['span'];l,r=fit['limits'];positive(b-a,fit['beam'],fit['top']-z,fit['length'],r-l)
            if not all(map(math.isfinite,(a,b,l,r))) or not math.isclose(r-l,fit['beam'],abs_tol=1e-8):raise ValueError('Invalid stack limits')
            if (fit['form']=='rounded')!=(self.key=='oval'):raise ValueError('Wrong funnel family for form')
            return _swept_part(name,_ropax_sections(a,b,fit['beam'],y,z,fit['top'],fit['form'],fit['length'],fit['limits']))
        raise ValueError('Unsupported funnel fit parameters')

    def apply(self,pixels,*,part,visible,normals,world,heading,**kwargs):
        from .materials import get
        cylinder=part.get('cylinder')
        if cylinder is None:
            a,b,l,r,z,t=part['box'];cylinder=[(a+b)/2,(l+r)/2,z,(r-l)/2,t-z]
        return get(self.material_ids[0]).apply(pixels,visible,normals=normals,
            height=world[...,2],cylinder=cylinder,heading=heading,**kwargs)

    def metadata(self):
        return dict(id=self.id,name=self.name,description=self.description,operation=self.operation,status=self.status,palette=self.palette,tags=self.tags,source=self.source,applications=self.applications,dimensions=self.dimensions,parameters=self.parameters,geometry='Preset shape factory',material_ids=self.material_ids,decal_ids=self.decal_ids,placement='Supported base; vessel owns clearance and attachment')

PRESETS={
 'round':{'compact':(2.5,2.5,3.5,0),'standard':(4,4,6,0),'tall':(5,5,9,0)},
 'oval':{'compact':(4,2.5,3.5,0),'standard':(6,4,6,0),'large':(8,5,8,0),'sloping':(6,4,6,1.2)},
 'rounded-rectangle':{'standard':(6,4,6,0),'sloping':(6,4,6,1.2),'large':(8,5,8,1.6)},
 'chamfered':{'compact':(3.3,3,4,0),'standard':(4.4,4,6,0),'large':(6.6,6,9,0)},
 'swept':{'standard':(6,4,6,0),'large':(8,5,8,0)},
}
DEFINITIONS=tuple(FunnelComponent('funnel.'+key,name,key,desc) for key,name,desc in (
 ('round','Circular funnel','Conventional vertical cylinder.'),
 ('oval','Oval funnel','Vertical elliptical section, with flat or aft-sloping crown presets.'),
 ('rounded-rectangle','Rounded rectangular funnel','Straight sides and curved corners; includes an aft-sloping crown preset.'),
 ('chamfered','Chamfered rectangular funnel','Existing working-craft section construction.'),
 ('swept','Tapered funnel','Existing RoPax-style tapered section construction.'),
))
