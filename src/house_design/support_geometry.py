"""Native support-surface evidence, independent of vessel family and renderer.

A contact measurement is not a universal acceptance threshold. In particular,
bridge-wing overhangs and roofs spanning multiple walls are intentional.
"""
from dataclasses import dataclass
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from ..mesh import sweep_rings
from ..component_geometry import box_plan


@dataclass(frozen=True)
class PlanarSurface:
    plan: Polygon  # may be a MultiPolygon for separated coplanar roof facets
    level: float
    provenance: str = "labelled-component"


@dataclass(frozen=True)
class Contact:
    coverage: float
    offset: float


def plan_contact(parent, level, child, base):
    """Fraction of child base supported, and signed native-unit vertical offset."""
    return Contact(parent.intersection(child).area / child.area, base - level)


def extremal_sweep_surface(rings, *, roof):
    """Recover horizontal extremal facets of a longitudinal sweep.

    Use the same triangulation as the renderer. Never project non-horizontal
    faces onto a fictitious flat plane. A returned plan describes only the
    coplanar facets at the extremum, not every possible support elevation.
    """
    try:
        xyz = np.asarray(rings, dtype=float)
        if xyz.ndim != 3 or xyz.shape[-1] != 3 or not np.isfinite(xyz).all():
            return None
        level = float(xyz[..., 2].max() if roof else xyz[..., 2].min())
        faces = sweep_rings(xyz, 'metal', 'support-audit')
        plans = [Polygon(f.xyz[:, :2]) for f in faces
                 if np.max(np.abs(f.xyz[:, 2]-level)) <= 1e-7
                 and (1 if roof else -1)*f.normals[:, 2].mean() > .99]
        plans = [p for p in plans if p.is_valid and p.area > 1e-10]
        if not plans:
            return None
        plan = unary_union(plans)
        return PlanarSurface(plan, level) if plan.is_valid and plan.area > 0 else None
    except (ValueError, IndexError, TypeError):
        return None


def end_surface(part, *, roof):
    """Return an actual horizontal end face or None for unsupported geometry.

    Sweeps take precedence over box/cylinder metadata, as in the renderer.
    Longitudinal sweeps may expose horizontal extremal facets even
    when their end rings are vertical. Sloped faces are never flattened. Cylinder sampling matches mesh(..., scale=1), not a bounding box.
    """
    if 'sweep' in part:
        ring = np.asarray(part['sweep'][-1 if roof else 0], dtype=float)
        if ring.ndim != 2 or ring.shape[1] != 3 or len(ring) < 3 or not np.isfinite(ring).all():
            return None
        if np.ptp(ring[:, 2]) > 1e-7:
            return extremal_sweep_surface(part['sweep'], roof=roof)
        plan, level = ring[:, :2], ring[0, 2]
    elif 'box' in part:
        plan, level = box_plan(part), part['box'][5 if roof else 4]
    elif 'cylinder' in part:
        x, y, z, radius, height = part['cylinder']
        th = np.arange(part['segments']) * 2 * np.pi / part['segments']
        plan = np.c_[x + radius * np.cos(th), y + radius * np.sin(th)]
        level = z + height if roof else z
    else:
        return None
    if not np.isfinite(level) or not np.isfinite(plan).all():
        return None
    poly = Polygon(plan)
    if not poly.is_valid or poly.area <= 0:
        return None
    return PlanarSurface(poly, float(level))


def part_contact(parent, child):
    """Measure real planar support, not the stored bounding-box footprint."""
    p, c = end_surface(parent, roof=True), end_surface(child, roof=False)
    return None if p is None or c is None else plan_contact(p.plan, p.level, c.plan, c.level)


def coplanar_contact(surfaces, child, *, level):
    """Measure a union of named supports at a specified physical plane.

    Names are supplied by the caller, not inferred as structural declarations.
    Different elevations cannot be combined into a fictitious support plane.
    """
    matching = [(name, surface.plan) for name, surface in surfaces.items()
                if surface is not None and abs(surface.level-level) <= 1e-7
                and surface.plan.intersection(child.plan).area > 1e-10]
    if not matching:
        return (), Contact(0., child.level-level)
    names, plans = zip(*matching)
    return names, plan_contact(unary_union(plans), level, child.plan, child.level)


def horizontal_deck_surfaces(mesh, scale, *, surface_ids=None, provenance="labelled-component"):
    """Read explicitly labelled horizontal deck facets from compiled hull data.

    No reconstruction of unlabelled hull shells, no flattening of sloped ramps,
    and no claim of completeness for meshes with other deck components.
    Return one surface per physical elevation, unioned to avoid double counting.
    """
    names = tuple(getattr(mesh, 'component_names', ()))
    ids = [i for i, name in enumerate(names, 1) if name in ('deck','loft-deck','ramp-deck')]
    if surface_ids is not None:
        surface_ids = np.asarray(surface_ids)
        if surface_ids.shape != (len(mesh.vertices),) or not np.issubdtype(surface_ids.dtype, np.integer) or not np.isin(surface_ids, [1,2,3,4,5,6]).all():
            raise ValueError('Unaligned or invalid semantic surface IDs')
        ids = [2,6]
        components = surface_ids
    elif ids:
        components = mesh.component_ids
    else:
        return []
    from collections import defaultdict
    levels = defaultdict(list)
    vertices = np.asarray(mesh.vertices)*scale
    mask = np.isin(components, ids) & (np.ptp(vertices[..., 2], axis=1) <= 1e-7)
    mask &= np.asarray(mesh.normals)[..., 2].mean(axis=1) > .99
    for tri in vertices[mask]:
        plan = Polygon(tri[:, :2])
        if plan.is_valid and plan.area > 1e-10:
            levels[round(float(tri[0, 2]), 7)].append(plan)
    return [PlanarSurface(unary_union(plans), level, provenance) for level, plans in sorted(levels.items())]


def reconstructed_deck_surfaces(spec, mesh, scale):
    """Classify only a demonstrably identical reconstructed triangle buffer.

    Exact ordered vertices, normals and materials are required. A similar
    silhouette or a partially matching mesh does not establish provenance.
    """
    from ..hull import ship_faces, hull_rings
    from ..mesh import compile_faces
    from ..pixel_hints import classify_hull_faces
    faces = ship_faces(spec)
    compiled = compile_faces(faces)
    if not all(np.array_equal(getattr(compiled,k), getattr(mesh,k))
               for k in ('vertices','normals','materials')):
        return []
    ids = classify_hull_faces(spec, faces, hull_rings)
    return horizontal_deck_surfaces(mesh, scale, surface_ids=ids,
                                    provenance='exact-reconstruction')


def reconstructed_native_deck_surfaces(spec, mesh, scale):
    """Recover explicitly authored deck caps on modern working-craft hulls.

    Require ordered triangle positions within 1e-12 mesh units, and exact
    materials and component IDs/names. Cross-platform reconstruction can
    differ by machine roundoff in positions and unit normals. This does
    not permit a changed triangle layout or changed surface ownership.
    Steam donor hulls have a different source and are not covered here.
    """
    from ..mesh import compile_faces
    from ..vessels import deck_cargo_geometry, fishing_geometry
    if spec.get('hull_serial'):
        return []
    caps = []
    if 'deck_cargo_base' in spec:
        faces = deck_cargo_geometry.hull(spec['deck_cargo_base'], deck_caps=caps)
    elif 'fishing_base' in spec:
        faces = fishing_geometry.build(spec['fishing_base'], base_only=True, deck_caps=caps)
    else:
        return []
    compiled = compile_faces(faces)
    if not all(np.array_equal(getattr(compiled,k),getattr(mesh,k))
               for k in ('materials','component_ids','component_names')):
        return []
    if compiled.vertices.shape != mesh.vertices.shape or not np.allclose(compiled.vertices,mesh.vertices,rtol=0,atol=1e-12):
        return []
    if compiled.normals.shape != mesh.normals.shape or not np.allclose(compiled.normals,mesh.normals,rtol=0,atol=4*np.finfo(float).eps):
        return []
    ids = np.ones(len(mesh.vertices), dtype=np.uint8)
    ids[caps] = 2
    return horizontal_deck_surfaces(mesh,scale,surface_ids=ids,
                                    provenance='reconstructed-native-deck-caps')
