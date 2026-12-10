"""Ahab-only triangle mesh kernel; no building or industry modules."""
from __future__ import annotations
from dataclasses import dataclass
from types import SimpleNamespace
import numpy as np

MATERIAL_IDS = {"metal": 1}


def _cross3(a, b):
    """Cross product for two known 3-vectors, without NumPy axis dispatch."""
    ax, ay, az = a
    bx, by, bz = b
    return np.array([ay*bz-az*by, az*bx-ax*bz, ax*by-ay*bx], dtype=np.float64)

@dataclass(frozen=True)
class Face:
    xyz: np.ndarray           # (3,3) world-space vertices
    normals: np.ndarray       # (3,3) world-space vertex normals
    material: str
    part: str

def _face(a, b, c, material, part, outward=None, normals=None):
    v = np.array([a, b, c], dtype=np.float64)
    n = _cross3(v[1] - v[0], v[2] - v[0])
    length = np.linalg.norm(n)
    if length < 1e-12:
        return None
    n = n / length
    if outward is not None and np.dot(n, outward) < 0:
        v = v[[0, 2, 1]]
        n = -n
        if normals is not None:
            normals = np.asarray(normals)[[0, 2, 1]]
    ns = np.broadcast_to(n, (3, 3)).copy() if normals is None else np.array(normals, dtype=np.float64)
    v.setflags(write=False)
    ns.setflags(write=False)
    return Face(v, ns, material, part)

def _sections(path, profiles):
    """Swept closed polygon sections; each ring is explicit world-space xyz.

    The compiler accepts mathematically supplied cross-sections. This is a
    general mesh boundary, not a separate special-case ray intersection.
    """
    if len(path) != len(profiles) or len(path)<2:
        raise ValueError('Need matching cross-sections at two or more stations')
    rings = [np.asarray(r,dtype=float) for r in profiles]
    width=len(rings[0])
    if width<3 or any(r.shape!=(width,3) for r in rings):
        raise ValueError('All sweep sections need identical vertex counts >=3')
    if not all(np.isfinite(r).all() for r in rings):
        raise ValueError('Non-finite sweep')
    return rings

def _cap_triangles(ring):
    """Triangulate a simple planar 3D contour, including concave outlines.

    Ear clipping operates in the contour's own plane. Unlike a triangle fan,
    it never fills recesses outside the polygon. It is independent of rendering.
    """
    # Newell's normal tolerates a concave contour and arbitrary plane orientation.
    next_ring=np.roll(ring,-1,axis=0)
    normal=np.sum(np.cross(ring,next_ring),axis=0)
    magnitude=np.linalg.norm(normal)
    if magnitude<1e-12:
        raise ValueError('Degenerate sweep cap')
    normal/=magnitude
    span=np.ptp(ring,axis=0)
    scale=max(float(np.max(span)),1.)
    if np.max(np.abs((ring-ring[0]) @ normal)) > 1e-7*scale:
        raise ValueError('Sweep end cap must be planar')
    # Drop the axis closest to the face normal; preserves area and is robust
    # for vertical and slanted caps alike.
    coordinates=np.delete(ring,int(np.argmax(np.abs(normal))),axis=1)
    x,y=coordinates[:,0],coordinates[:,1]
    signed_area=float(np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y))
    if abs(signed_area)<1e-12*scale*scale:
        raise ValueError('Degenerate sweep cap area')
    winding=1. if signed_area>0 else -1.
    eps=1e-12*scale*scale

    # Convert once, avoiding a tiny NumPy gather on every orientation test.
    points=coordinates.tolist()
    def orient(a,b,c):
        px,py=points[a];qx,qy=points[b];rx,ry=points[c]
        return (qx-px)*(ry-py)-(qy-py)*(rx-px)

    # Reject self-intersecting contours explicitly instead of silently
    # emitting a plausible-looking but invalid surface.
    n=len(ring)
    for i in range(n):
        j=(i+1)%n
        for k in range(i+1,n):
            l=(k+1)%n
            if len({i,j,k,l})<4:continue
            o1=orient(i,j,k);o2=orient(i,j,l)
            o3=orient(k,l,i);o4=orient(k,l,j)
            if o1*o2 < -eps*eps and o3*o4 < -eps*eps:
                raise ValueError('Self-intersecting sweep cap')

    pending=list(range(n))
    triangles=[]
    while len(pending)>3:
        ear_found=False
        for pos,b in enumerate(pending):
            a=pending[pos-1];c=pending[(pos+1)%len(pending)]
            if winding*orient(a,b,c)<=eps:continue
            # No other remaining vertex can lie inside this ear, including
            # on its boundary (important at concave and collinear corners).
            if any(winding*orient(a,b,v)>=-eps and
                   winding*orient(b,c,v)>=-eps and
                   winding*orient(c,a,v)>=-eps
                   for v in pending if v not in (a,b,c)):
                continue
            triangles.append((a,b,c))
            pending.pop(pos)
            ear_found=True
            break
        if not ear_found:
            raise ValueError('Sweep cap is not a simple triangulable polygon')
    triangles.append(tuple(pending))
    return triangles,normal

def sweep_rings(rings, material='metal', part='sweep', *, closed=False):
    """Connect matching planar contour rings into a closed polygon shell.

    End caps use general simple-polygon triangulation. Side normals are based
    on contour edges rather than the centroid (which may lie in a recess).
    """
    rings=_sections(rings,rings)
    if closed:
        if len(rings)<3:
            raise ValueError('Closed sweep requires at least three rings')
        _, first_normal = _cap_triangles(rings[0])
        first_step = rings[1].mean(axis=0)-rings[0].mean(axis=0)
        direction = np.dot(first_normal,first_step)
        if abs(direction)<1e-9:
            raise ValueError('Closed sweep must advance through the first ring')
        winding = 1. if direction>0 else -1.
    else:
        cap_first,normal_first=_cap_triangles(rings[0])
        cap_last,normal_last=_cap_triangles(rings[-1])
        step=np.mean(rings[-1],axis=0)-np.mean(rings[0],axis=0)
        if np.linalg.norm(step)<1e-9:
            raise ValueError('Sweep rings must advance along a path')
        sign_first=np.dot(normal_first,step)
        sign_last=np.dot(normal_last,step)
        if abs(sign_first)<1e-9 or abs(sign_last)<1e-9 or sign_first*sign_last<0:
            raise ValueError('Sweep rings must have consistent orientation along path')
        winding=1. if sign_first>0 else -1.
    output=[]
    following = rings[1:]+rings[:1] if closed else rings[1:]
    for a,b in zip(rings,following):
        advance=np.mean(b,axis=0)-np.mean(a,axis=0)
        if np.linalg.norm(advance)<1e-9:
            raise ValueError('Adjacent sweep rings must be distinct')
        for j in range(len(a)):
            k=(j+1)%len(a)
            edge=((a[k]-a[j])+(b[k]-b[j]))*.5
            outward=_cross3(edge,advance)*winding
            for v in ((a[j],a[k],b[k]),(a[j],b[k],b[j])):
                f=_face(*v,material,part,outward=outward)
                if f is not None:output.append(f)
    if closed:
        return output
    # Only two caps; intermediate rings are structural stations, not walls.
    for ring,triangles,outward in ((rings[0],cap_first,-step),
                                   (rings[-1],cap_last,step)):
        for indices in triangles:
            f=_face(*(ring[i] for i in indices),material,part,outward=outward)
            if f is not None:output.append(f)
    return output

@dataclass(frozen=True)
class Mesh:
    vertices: np.ndarray    # (n,3,3), world coordinates
    normals: np.ndarray     # (n,3,3), world coordinates
    materials: np.ndarray   # (n,)
    component_ids: np.ndarray  # (n,) 1-based IDs
    component_names: tuple[str,...]

    def __post_init__(self):
        if self.vertices.shape != self.normals.shape or self.vertices.ndim != 3 or self.vertices.shape[1:]!=(3,3):
            raise ValueError('Expected triangle and normal arrays (n,3,3)')
        n = len(self.vertices)
        if self.materials.shape != (n,) or self.component_ids.shape != (n,):
            raise ValueError('Material and component buffers must match triangles')
        if not np.all(np.isfinite(self.vertices)) or not np.all(np.isfinite(self.normals)):
            raise ValueError('Non-finite mesh coordinates/normals')
        for array in (self.vertices,self.normals,self.materials,self.component_ids):
            array.setflags(write=False)

def compile_faces(parts):
    """Compile Ahab hull triangle faces into render buffers."""
    if not parts:
        raise ValueError('Geometry has no triangles')
    names=tuple(dict.fromkeys(f.part for f in parts))
    ids={name:i+1 for i,name in enumerate(names)}
    return Mesh(np.stack([f.xyz for f in parts]),
                np.stack([f.normals for f in parts]),
                np.array([MATERIAL_IDS[f.material] for f in parts],np.uint8),
                np.array([ids[f.part] for f in parts],np.uint16),names)

def _pixel_bounds(vertices, origins, ray):
    """Conservative triangle bounds on the affine parallel-ray grid."""
    origin = origins[0, 0]
    basis = np.column_stack((origins[0, 1]-origin, origins[1, 0]-origin, ray))
    try:
        projection = np.linalg.inv(basis)[:2]
    except np.linalg.LinAlgError:
        return None
    projected = (vertices-origin) @ projection.T
    lower = projected.min(axis=1)
    upper = projected.max(axis=1)
    # Include the intersection test's barycentric tolerance at the edges.
    padding = 1 + 4e-9*(upper-lower)
    limits = origins.shape[1::-1]
    start = np.clip(np.floor(lower-padding), 0, limits).astype(int)
    stop = np.clip(np.ceil(upper+padding)+1, 0, limits).astype(int)
    return np.column_stack((start,stop))

def trace(mesh, origins, direction, *, affine_grid=False):
    """Intersect parallel rays. The camera can supply an affine pixel grid."""
    origins=np.asarray(origins,dtype=np.float64)
    ray=np.asarray(direction,dtype=np.float64)
    if origins.ndim!=3 or origins.shape[2]!=3 or ray.shape!=(3,):
        raise ValueError('Expected (H,W,3) origins and (3,) ray')
    shape=origins.shape[:2]
    depth=np.full(shape,np.inf,np.float64)
    normals=np.zeros((*shape,3),np.float64)
    materials=np.zeros(shape,np.uint8)
    components=np.zeros(shape,np.uint16)
    bounds = _pixel_bounds(mesh.vertices, origins, ray) if affine_grid and min(shape)>1 else None
    # Compute invariant edge vectors and cross products for all triangles at once.
    edges1=mesh.vertices[:,1]-mesh.vertices[:,0]
    edges2=mesh.vertices[:,2]-mesh.vertices[:,0]
    cross=np.cross(ray,edges2)
    for k,tri in enumerate(mesh.vertices):
        if bounds is None:
            region = np.s_[:, :]
        else:
            x0,y0,x1,y1 = bounds[k]
            if x0 >= x1 or y0 >= y1:
                continue
            region = np.s_[y0:y1, x0:x1]
        local_depth = depth[region]
        a,b,c=tri
        e1=edges1[k]; e2=edges2[k]
        p=cross[k]
        det=np.dot(e1,p)
        if abs(det)<1e-12:
            continue
        inverse=1/det
        v0=origins[region]-a
        u=(v0@p)*inverse
        possible=(u>=-1e-9)&(u<=1+1e-9)
        if not np.any(possible):
            continue
        q=np.empty_like(v0)
        q[...,0]=v0[...,1]*e1[2]-v0[...,2]*e1[1]
        q[...,1]=v0[...,2]*e1[0]-v0[...,0]*e1[2]
        q[...,2]=v0[...,0]*e1[1]-v0[...,1]*e1[0]
        v=(q@ray)*inverse
        possible &= (v>=-1e-9)&(u+v<=1+1e-9)
        if not np.any(possible):
            continue
        t=(q@e2)*inverse
        hit=possible&(t>1e-8)&(t<local_depth)
        if not np.any(hit):
            continue
        w=1-u-v
        normal=(w[...,None]*mesh.normals[k,0]+
                u[...,None]*mesh.normals[k,1]+
                v[...,None]*mesh.normals[k,2])
        length=np.linalg.norm(normal,axis=-1)
        hit &= length>1e-12
        if not np.any(hit):
            continue
        local_depth[hit]=t[hit]
        normals[region][hit]=normal[hit]/length[hit,None]
        materials[region][hit]=mesh.materials[k]
        components[region][hit]=mesh.component_ids[k]
    return depth,normals,materials,components


def mesh_load(path):
    with np.load(path, allow_pickle=False) as stored:
        return SimpleNamespace(
            vertices=stored['vertices'],
            normals=stored['normals'],
            materials=stored['materials'],
            component_ids=stored['component_ids'],
            component_names=tuple(str(name) for name in stored['component_names']),
        )


def mesh_save(mesh, path):
    np.savez_compressed(
        path,
        vertices=mesh.vertices,
        normals=mesh.normals,
        materials=mesh.materials,
        component_ids=mesh.component_ids,
        component_names=np.array(mesh.component_names),
    )


def combine(mesh, faces):
    if not faces:
        return mesh
    addition = compile_faces(faces)
    return SimpleNamespace(
        vertices=np.concatenate((mesh.vertices, addition.vertices)),
        normals=np.concatenate((mesh.normals, addition.normals)),
        materials=np.concatenate((mesh.materials, addition.materials)),
        component_ids=np.concatenate((
            mesh.component_ids, addition.component_ids + len(mesh.component_names),
        )),
        component_names=mesh.component_names + addition.component_names,
    )
