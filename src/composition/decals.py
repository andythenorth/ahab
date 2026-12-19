"""Fixed native-pixel decals. No vessel role or family fitting policy here.

0 denotes a transparent stencil pixel (leave the parent surface unchanged).
Glazing uses the conventional purple range, shaded on the receiving face.
Physical projections of older world-space bays share the same glazing shader,
but are not atlas entries. See decal_placement for native application.
"""
from dataclasses import dataclass
import numpy as np

GLAZING = (16, 17, 18, 19)


@dataclass(frozen=True)
class PlacementConstraints:
    # Bounding-box distance to the visible face, ordered top/right/bottom/left.
    edge_min: tuple = (1, 1, 1, 1)
    edge_max: tuple = (None, None, None, None)
    separation: int = 1
    landing: bool = False
    surface: str = 'vertical-wall'


@dataclass(frozen=True)
class Decal:
    id: str
    name: str
    description: str
    tags: tuple
    pattern: tuple
    constraints: PlacementConstraints
    shader: str
    applications: tuple = ()
    source: str = 'src/composition/decals.py'
    operation: str = 'stamp'
    status: str = 'shared'

    def __post_init__(self):
        if not self.pattern or not self.pattern[0] or any(len(row) != len(self.pattern[0]) for row in self.pattern):
            raise ValueError('Decal requires a nonempty rectangular stencil')
        if not any(any(row) for row in self.pattern):
            raise ValueError('Decal stencil paints no pixels')
        if any(type(p) is not int or not 0 <= p <= 255 for row in self.pattern for p in row):
            raise ValueError('Invalid stencil index')
        if self.shader not in ('glazing', 'indexed'):
            raise ValueError('Unknown decal shader')
        if self.shader == 'glazing' and any(p not in (0,16,17) for row in self.pattern for p in row):
            raise ValueError('Glazing stencil roles must be 16/17')

    @property
    def width(self):return len(self.pattern[0])

    @property
    def height(self):return len(self.pattern)

    @property
    def palette(self):
        return GLAZING if self.shader=='glazing' else tuple(sorted({p for r in self.pattern for p in r if p}))

    @property
    def parameters(self):
        return {'row':'native raster anchor','col':'native raster anchor',
                'face':'owned eligible surface mask','blocked':'optional exclusion mask',
                'landing':'supporting deck mask for grounded decals',
                'normals':'receiving surface normals','heading':'view heading for vessel-local normals'}

    def apply(self, pixels, *, row, col, face, normals=None, heading=None, blocked=None, landing=None):
        """Reject invalid placement without modifying the destination."""
        from .decal_placement import place
        return place(self,pixels,row,col,face=face,normals=normals,heading=heading,blocked=blocked,landing=landing)

    def metadata(self):
        from dataclasses import asdict
        return dict(id=self.id,name=self.name,description=self.description,tags=self.tags,
                    palette=self.palette,source=self.source,applications=self.applications,
                    operation=self.operation,status=self.status,parameters=self.parameters,
                    pattern=self.pattern,dimensions={'width':self.width,'height':self.height},
                    shader=self.shader,constraints=asdict(self.constraints))


def _window(w,h):
    return Decal(f'window.rectangle-{w}x{h}',f'Window {w}×{h}',
        'Fixed rectangular purple glazing; 1×1 is the compact native fallback.',
        ('window','glazing'), tuple(tuple(17 if y==0 else 16 for _ in range(w)) for y in range(h)),
        PlacementConstraints(),'glazing',('GCV','Reviewed collier','Cargo liner','Reefer','Conventional freight','Gen 2 passenger','Gen 2 mail packet','Inland barges'))


_DEFINITIONS=(
    *(_window(w,h) for w,h in ((1,1),(2,1),(1,2),(2,2))),
    Decal('porthole.single','Porthole 1×1','Single recessed glazing pixel.',('porthole','glazing'),((16,),),
          PlacementConstraints(),'glazing',('Gen 2 passenger','Gen 2 mail packet')),
    Decal('door.solid-1x2','Solid access door 1×2','Compact solid access opening.',('door','access'),((70,),(70,)),
          PlacementConstraints((1,1,0,1),landing=True),'indexed',('Reviewed collier',)),
    Decal('door.solid-1x3','Solid access door 1×3','Full-height solid access opening.',('door','access'),((70,),(70,),(70,)),
          PlacementConstraints((1,1,0,1),landing=True),'indexed',('Reviewed collier',)),
    Decal('door.solid-2x2','Solid access door 2×2','Wide compact access opening with contrasting columns.',('door','access'),((71,70),(71,70)),
          PlacementConstraints((1,1,0,1),landing=True),'indexed',('Accommodation','Wheelhouses')),
    Decal('door.solid-2x3','Solid access door 2×3','Wide full-height access opening with contrasting columns.',('door','access'),((71,70),(71,70),(71,70)),
          PlacementConstraints((1,1,0,1),landing=True),'indexed',('Accommodation','Wheelhouses')),
    Decal('door.panelled-1x3','Panelled access door 1×3','Two upper pixels and a darker threshold.',('door','access'),((71,),(71,),(70,)),
          PlacementConstraints((1,1,0,1),landing=True),'indexed',('Conventional freight',)),
    Decal('vent.recess-1x1','Vent 1×1','Single dark recess.',('vent',),((4,),),PlacementConstraints(),'indexed',('Vehicle ferry',)),
    Decal('vent.recess-2x1','Vent 2×1','Two-pixel horizontal ventilation recess.',('vent',),((4,4),),PlacementConstraints(),'indexed',('Vehicle ferry',)),
    Decal('light.port','Port navigation light','Single port light index 183 on an existing mast (normally T-crossbar).',('light','navigation'),((183,),),
          PlacementConstraints((0,0,0,0),surface='mast-crossbar'),'indexed',('Existing T-mast',)),
    Decal('light.starboard','Starboard navigation light','Single starboard light index 94 on an existing mast (normally T-crossbar).',('light','navigation'),((94,),),
          PlacementConstraints((0,0,0,0),surface='mast-crossbar'),'indexed',('Existing T-mast',)),
    Decal('light.port-housed','Housed port navigation light','Two black pixels flank port light 183; bridge wing or house mount.',('light','navigation'),((1,183,1),),
          PlacementConstraints((0,0,0,0),surface='lateral-mount'),'indexed',('Bridge wing','House','Wheelhouse')),
    Decal('light.starboard-housed','Housed starboard navigation light','Two black pixels flank starboard light 94; bridge wing or house mount.',('light','navigation'),((1,94,1),),
          PlacementConstraints((0,0,0,0),surface='lateral-mount'),'indexed',('Bridge wing','House','Wheelhouse')),
)


def definitions():return _DEFINITIONS

def get(identifier):
    for item in definitions():
        if item.id==identifier:return item
    raise KeyError(identifier)

def find(*tags):return tuple(d for d in definitions() if set(tags).issubset(d.tags))

def window(w,h):
    return get(f'window.rectangle-{w}x{h}')


def _shade_glazing(pixels, mask, normals, *, heading=None, highlight=None):
    """Shared glazing shader for native stencils and projected aperture masks.

    Highlight is a geometric/pixel role, not a palette or style parameter.
    The same shadow and highlight ramps apply to every window and porthole.
    """
    from ..house_design.structure_shader import legacy_or_view_tones
    mask=np.asarray(mask,dtype=bool)
    if pixels.shape!=mask.shape or normals.shape!=mask.shape+(3,):
        raise ValueError('Glazing needs matching owned mask and receiving normals')
    # Only shade owned glass hits; avoid a full-canvas lighting pass per pane.
    shade=16+legacy_or_view_tones(normals[mask],heading)
    if highlight is not None:
        high=np.asarray(highlight,dtype=bool)
        if high.ndim and high.shape!=mask.shape:raise ValueError('Invalid highlight mask')
        shade=shade+(high[mask] if high.ndim else high)
    pixels[mask]=shade
    return mask


def paint_fitted(definition,pixels,row,col,*,face,normals=None,heading=None):
    """Stamp an already validated native fit. Ownership is still checked.

    Internal adapter for existing fitters that own geometric margins and
    occupancy. New placements use Decal.apply / decal_placement instead.
    """
    from .decal_placement import stamp_mask
    if pixels.shape!=face.shape:raise ValueError("Ownership mask must match raster")
    mask,sl=stamp_mask(definition,face,row,col)
    if definition.shader=='glazing':
        if normals is None:raise ValueError('Receiving normals required for glazing')
        if normals.shape!=pixels.shape+(3,):raise ValueError('Invalid receiving normals')
        patch=pixels[sl];pattern=np.asarray(definition.pattern)
        _shade_glazing(patch,pattern!=0,normals[sl],heading=heading,highlight=pattern==17)
    else:
        patch=pixels[sl];pattern=np.asarray(definition.pattern);patch[pattern!=0]=pattern[pattern!=0]
    return mask


def paint_window(pixels,row,col,w,h,*,face,normals,heading=None):
    return paint_fitted(window(w,h),pixels,row,col,face=face,normals=normals,heading=heading)

def paint_projected_rectangle(pixels,row,col,w,h,*,face,normals,heading=None):
    """Compatibility adapter for a physically fitted pane wider than the atlas.

    Within the standard sizes use the fixed native stencil. Existing wide
    projections are not newly selectable native decal definitions.
    """
    if w in (1,2) and h in (1,2):
        return paint_window(pixels,row,col,w,h,face=face,normals=normals,heading=heading)
    if row<0 or col<0 or w<1 or h<1 or row+h>face.shape[0] or col+w>face.shape[1]:
        raise ValueError('Invalid projected pane bounds')
    sl=np.s_[row:row+h,col:col+w]
    if not face[sl].all():raise ValueError('Projected pane outside owned face')
    mask=np.ones((h,w),bool);highlight=np.zeros_like(mask);highlight[0]=True
    _shade_glazing(pixels[sl],mask,normals[sl],heading=heading,highlight=highlight)
    owned=np.zeros_like(face,bool);owned[sl]=True
    return owned


def projected_bounds(mask):
    """Yield connected projected aperture bounding boxes, with an exact-rectangle flag."""
    remaining=set(zip(*np.where(mask)))
    while remaining:
        start=min(remaining);remaining.remove(start)
        group=[start]
        for r,c in group:
            for q in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if q in remaining:
                    remaining.remove(q);group.append(q)
        r=min(q[0] for q in group);c=min(q[1] for q in group)
        h=max(q[0] for q in group)-r+1;w=max(q[1] for q in group)-c+1
        yield int(r),int(c),int(w),int(h),len(group)==w*h


def paint_glazing(pixels,mask,normals,*,heading=None,highlight=None):
    """Use fixed stencils for complete native panes; retain larger/irregular projections.

    Normal discontinuities or nonrectangular panes are physical projections,
    not arbitrary new library entries. Preserve their actual hit footprint.
    """
    mask=np.asarray(mask,dtype=bool)
    _shade_glazing(pixels,mask,normals,heading=heading,highlight=highlight)
    for r,c,w,h,rect in projected_bounds(mask):
        if rect and w in (1,2) and h in (1,2):
            n=normals[r:r+h,c:c+w]
            if np.allclose(n,n[0,0],atol=.02):
                paint_window(pixels,r,c,w,h,face=mask,normals=normals,heading=heading)
    return mask


def paint_access(pixels,mask,*,legacy_high=None,legacy_low=70,legacy_bright=71):
    """Exact projected door fits use the four standard door arrangements.
    
    Preserve physical masks of unsupported size/shape with their existing
    projected colour treatment; do not resize, tile or invent access.
    """
    mask=np.asarray(mask,dtype=bool)
    pixels[mask]=legacy_low
    if legacy_high is not None:
        pixels[mask&legacy_high]=legacy_bright
    for r,c,w,h,rect in projected_bounds(mask):
        if rect and w in (1,2) and h in (2,3):
            paint_fitted(get(f'door.solid-{w}x{h}'),pixels,r,c,face=mask)
    return mask


def paint_recess(pixels,mask,*,legacy_index=4):
    """Use standard recess stencils only when the whole projected vent fits."""
    pixels[mask]=legacy_index
    for r,c,w,h,rect in projected_bounds(mask):
        if rect and h==1 and w in (1,2):
            paint_fitted(get(f'vent.recess-{w}x1'),pixels,r,c,face=mask)
    return mask
