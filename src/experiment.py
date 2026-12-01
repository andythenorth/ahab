import math
from types import SimpleNamespace

import numpy as np
from PIL import Image

from .hull import H, HEADING_DEGREES, SCALE, W, hull_rings, sheer_px, ship_faces
from .mesh import MATERIAL_IDS, compile_faces, trace
from .palette import load_palette, ramp

def render_candidates(spec: dict, direction="E", length_scale=1.0):
    if not 1 <= int(spec.get("length_px", 0)) <= 128:
        raise ValueError("Ship length_px must be from 1 to 128")
    if direction not in HEADING_DEGREES:
        raise ValueError(f"Unknown vehicle direction: {direction}")
    if not 0.5 <= float(length_scale) <= 1.5:
        raise ValueError("length_scale must be from 0.5 to 1.5")
    faces = ship_faces(spec)
    mesh = compile_faces(faces)
    deck_vertices = {tuple(ring[i]) for ring in hull_rings(spec) for i in (0, -1)}
    components = np.array([{"bulwark-outer":3,"bulwark-inner":4,"bulwark-cap":5}.get(f.part, 2 if all(tuple(v) in deck_vertices for v in f.xyz) else 1) for f in faces], dtype=np.uint16)
    # OpenTTD's 2:1 dimetric camera: two horizontal world axes project with
    # opposite ±1:2 slopes. Rotate the vessel, not the camera, for each heading.
    angle = math.radians(HEADING_DEGREES[direction])
    cosine, sine = math.cos(angle), math.sin(angle)
    rotation = np.array([[cosine, -sine, 0.],
                         [sine, cosine, 0.],
                         [0., 0., 1.]])
    centre = np.array((float(spec["length_px"])/(2*SCALE),
                       float(spec.get("beam", .34))/2, 0.))
    # The horizontal side-view mesh is canonical. Other views use a temporary
    # longitudinally scaled copy before rasterization; no pixels are warped.
    local_vertices = mesh.vertices.copy()
    local_vertices[:, :, 0] = centre[0] + (local_vertices[:, :, 0] - centre[0]) * length_scale
    vertices = (local_vertices-centre) @ rotation.T + centre
    # Normals are stored per triangle corner. Apply the inverse-transpose of the
    # longitudinal scale, normalize each corner, then rotate with the hull.
    local_normals = mesh.normals.copy()
    local_normals[:, :, 0] /= length_scale
    normal_lengths = np.linalg.norm(local_normals, axis=2, keepdims=True)
    local_normals = np.divide(local_normals, normal_lengths,
                              out=np.zeros_like(local_normals),
                              where=normal_lengths > 0)
    normals = local_normals @ rotation.T
    rotated_mesh = SimpleNamespace(vertices=vertices, normals=normals,
                                   materials=mesh.materials,
                                   component_ids=components)
    # Camera looks from the SE diagonal, 26.565° above the horizontal plane.
    elevation = math.asin(.5)
    cam = np.array((math.cos(elevation)/math.sqrt(2),
                    -math.cos(elevation)/math.sqrt(2), math.sin(elevation)))
    right = np.array((1/math.sqrt(2), 1/math.sqrt(2), 0.))
    up = np.cross(cam, right)
    screen_x = (np.arange(W)+.5-W/2)/SCALE
    screen_y = (H/2-np.arange(H)-.5)/SCALE
    sx, sy = np.meshgrid(screen_x, screen_y)
    target = np.array((centre[0], centre[1], .43))
    origins = (target + sx[..., None]*right + sy[..., None]*up + cam*3.0)
    depth, normal, material, components = trace(rotated_mesh, origins, -cam, affine_grid=True)
    silhouette = np.isfinite(depth)
    palette = load_palette()
    # Ahab has one surface material, so use a small hull-only normal shader.
    light = np.asarray((0.55, 0.30, 1.15), dtype=np.float64)
    light /= np.linalg.norm(light)
    unit_normals = normal.astype(np.float64)
    normal_length = np.linalg.norm(unit_normals, axis=-1, keepdims=True)
    unit_normals = np.divide(unit_normals, normal_length, out=np.zeros_like(unit_normals),
                             where=normal_length > 1e-10)
    brightness = np.clip(0.30 + 0.70 * (unit_normals @ light), 0.0, 1.0)
    hull_bands = np.minimum(7, (brightness * 8).astype(np.uint8))
    hull_bands[~silhouette] = 0
    pixels = np.zeros((H, W), dtype=np.uint8)
    hull_pixels = material == MATERIAL_IDS["metal"]
    # Separate the dark topsides, red lower hull, and deck by the actual hit
    # height. This is still one hull mesh; the waterline is a paint boundary.
    hull_colors = {
        "side": [[12,20,31],[15,27,42],[19,35,52],[24,44,63],
                 [29,54,75],[35,65,87],[43,78,99],[52,91,111]],
        "bottom": [[74,18,24],[91,22,29],[108,27,34],[126,33,39],
                   [144,40,45],[162,48,52],[181,58,60],[199,69,69]],
        "deck": [[43,45,45],[52,54,53],[61,63,61],[71,72,69],
                 [82,83,79],[94,95,90],[108,109,103],[123,124,117]],
    }
    hull_colors.update(spec.get("hull_colors", {}))
    hull_ramps = {key:ramp(colors, palette) for key,colors in hull_colors.items()}
    point_z = origins[..., 2] - np.where(silhouette, depth, 0.) * cam[2]
    waterline = float(spec.get("draft", .14))
    top_surface = normal[..., 2] > .72
    lower_hull = point_z < waterline
    for mask, key in ((hull_pixels & top_surface, "deck"),
                      (hull_pixels & ~top_surface & lower_hull, "bottom"),
                      (hull_pixels & ~top_surface & ~lower_hull, "side")):
        pixels[mask] = hull_ramps[key][hull_bands[mask]]
    result = {}
    def save(name, pixels):
        image = Image.fromarray(pixels, mode='P')
        image.putpalette(palette)
        image.info['transparency'] = 0
        result[name] = image
    save('A-baseline', pixels)
    side_normal = unit_normals.copy()
    side_normal[..., 2] = 0
    norm = np.linalg.norm(side_normal, axis=-1, keepdims=True)
    side_normal = np.divide(side_normal, norm, out=np.zeros_like(side_normal), where=norm>1e-8)
    main_deck = float(spec.get('deck_z', waterline*1.45))
    height = np.clip((point_z-waterline)/max(main_deck-waterline, 1e-6), 0, 1.6)
    # Constant-height shading, independent of sheer; retain horizontal curvature.
    axis_brightness = np.clip(.36 + .70*(side_normal @ light) + .24*height, 0, 1)
    deck = components == 2
    side = hull_pixels & ~deck & ~lower_hull
    bottom = hull_pixels & ~deck & lower_hull
    yy, xx = np.indices((H,W))
    threshold = (np.array([[0,2],[3,1]])[yy%2,xx%2]+.5)/4
    def quantise(value, dither):
        if not dither:
            return np.clip(np.floor(value*8),0,7).astype(np.uint8)
        level = np.clip(value*8-.5,0,7)
        return (np.floor(level)+(level%1>threshold)).astype(np.uint8)
    for name,axis,dither,edge in [('B-dither',False,True,False),('C-axis',True,False,False),('D-axis-dither',True,True,False),('E-axis-dither-edge',True,True,True),('F-local-dither',True,True,False),('G-local-dither-rim',True,True,False),('H-bulwark-lip',True,True,False),('I-bulwark-recess',True,True,False)]:
        use_deck = deck if axis else hull_pixels & top_surface
        use_side = side if axis else hull_pixels & ~top_surface & ~lower_hull
        use_bottom = bottom if axis else hull_pixels & ~top_surface & lower_hull
        value=brightness.copy()
        if axis: value[use_side]=axis_brightness[use_side]
        bands=quantise(value,dither)
        if name.startswith(('F-', 'G-', 'H-', 'I-')):
            # Dither only in changing tones within the same structural surface.
            # Keep uninterrupted flat regions solid.
            active=np.zeros_like(deck)
            for mask in (use_deck,use_side,use_bottom):
                dy=(np.abs(value[1:]-value[:-1])>.018)&mask[1:]&mask[:-1]
                dx=(np.abs(value[:,1:]-value[:,:-1])>.018)&mask[:,1:]&mask[:,:-1]
                active[1:] |= dy; active[:-1] |= dy
                active[:,1:] |= dx; active[:,:-1] |= dx
            bands=np.where(active,bands,quantise(value,False))
        if name.startswith('G-'):
            # One pixel deck-side boundary. Darker inside deck, not outside silhouette.
            adjacent_other=np.zeros_like(deck)
            adjacent_other[1:] |= ~deck[:-1]; adjacent_other[:-1] |= ~deck[1:]
            adjacent_other[:,1:] |= ~deck[:,:-1]; adjacent_other[:,:-1] |= ~deck[:,1:]
            rim=use_deck & adjacent_other
            bands[rim]=np.maximum(0,bands[rim].astype(int)-2)
        if edge:
            adjacent=np.zeros_like(deck)
            adjacent[1:] |= deck[:-1]; adjacent[:-1] |= deck[1:]
            adjacent[:,1:] |= deck[:,:-1]; adjacent[:,:-1] |= deck[:,1:]
            seam=use_side & adjacent
            bands[seam]=np.minimum(7,bands[seam]+1)
        out=np.zeros((H,W),np.uint8)
        for mask,key in ((use_deck,'deck'),(use_side,'side'),(use_bottom,'bottom')):
            out[mask]=hull_ramps[key][bands[mask]]
        if name.startswith(('H-', 'I-')):
            # Screen-space topology of structural deck boundary; no silhouette expansion.
            def neighbours(mask):
                padded=np.pad(mask,1)
                return (padded[:-2,1:-1] | padded[2:,1:-1] |
                        padded[1:-1,:-2] | padded[1:-1,2:])
            near=use_side & neighbours(use_deck)
            perimeter=use_deck & neighbours(~use_deck)
            far=perimeter & neighbours(~silhouette) & ~neighbours(use_side)
            inner=use_deck & ~perimeter & neighbours(perimeter)
            lit=(side_normal @ light)>.0
            out[near]=np.where(lit[near],19,18)
            out[far]=18
            out[perimeter & ~far]=18 if name.startswith('I-') else 17
            if name.startswith('I-'):
                out[inner]=ramp([[48,48,46]],palette)[0]
                under=use_side & ~near & neighbours(near)
                out[under]=np.where(lit[under],3,2)
        if name.startswith('H-') and spec.get('rubbing_band'):
            hit=origins-np.where(silhouette,depth,0)[...,None]*cam
            local=(hit-centre)@rotation
            local[...,0]/=length_scale
            local=(local+centre)*SCALE
            deckheight=main_deck*SCALE+sheer_px(spec,local[...,0])
            # Painted rubbing strake, anchored to hull coordinates rather than an image row.
            gap=deckheight-point_z*SCALE
            rb=use_side & ~near & (gap>=1.4)&(gap<2.7)
            out[rb]=np.where(lit[rb],18,17)
        if name.startswith("H-") and spec.get("fore_bulwark"):
            out[components==4]=np.where(lit[components==4],17,16)
            out[components==5]=19
        save(name,out)
    return result
