"""Render hull-only ship sprites in OpenTTD's 2:1 dimetric view."""
from __future__ import annotations

import argparse
import json
import math
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

from .mesh import MATERIAL_IDS, compile_faces, sweep_rings, trace, _face
from .palette import load_palette, ramp

from .paths import APP_ROOT as ROOT
W, H, SCALE = 128, 128, 64
DIRECTIONS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
# The authored hull's bow is at x=0, so forward is -X. Map that axis to each
# OpenTTD heading; +X is the transom/stern end.
HEADING_DEGREES = {"N":-90, "NE":-135, "E":180, "SE":135,
                   "S":90, "SW":45, "W":0, "NW":-45}


def _pchip_samples(points, subdivisions=4):
    """Sample a shape-preserving cubic Hermite spline through (x, values)."""
    data=np.asarray(points,dtype=float)
    if data.ndim!=2 or data.shape[1]<2 or len(data)<2 or subdivisions<1:
        raise ValueError("Spline needs at least two (x, value...) points")
    if not np.isfinite(data).all() or np.any(np.diff(data[:,0])<=0):
        raise ValueError("Spline x values must be finite and strictly increasing")
    x,y=data[:,0],data[:,1:]
    h=np.diff(x)
    secants=np.diff(y,axis=0)/h[:,None]
    slopes=np.zeros_like(y)
    if len(data)==2:
        slopes[0]=slopes[1]=secants[0]
    else:
        for j in range(1,len(data)-1):
            left,right=secants[j-1],secants[j]
            same=left*right>0
            w1=2*h[j]+h[j-1]
            w2=h[j]+2*h[j-1]
            denom=np.divide(w1,left,out=np.zeros_like(left),where=left!=0)+np.divide(w2,right,out=np.zeros_like(right),where=right!=0)
            slopes[j]=np.where(same,(w1+w2)/np.where(denom==0,1,denom),0.)
        for endpoint, d0, d1, h0, h1 in (
            (0,secants[0],secants[1],h[0],h[1]),
            (-1,secants[-1],secants[-2],h[-1],h[-2]),
        ):
            estimate=((2*h0+h1)*d0-h0*d1)/(h0+h1)
            wrong=estimate*d0<=0
            steep=(d0*d1<0)&(np.abs(estimate)>3*np.abs(d0))
            slopes[endpoint]=np.where(wrong,0.,np.where(steep,3*d0,estimate))
    result=[]
    for i in range(len(x)-1):
        step=h[i]
        for sample in range(subdivisions):
            t=sample/subdivisions
            h00=2*t**3-3*t**2+1
            h10=t**3-2*t**2+t
            h01=-2*t**3+3*t**2
            h11=t**3-t**2
            values=(h00*y[i]+h10*step*slopes[i]+
                    h01*y[i+1]+h11*step*slopes[i+1])
            result.append(np.concatenate(([x[i]+step*t],values)))
    result.append(data[-1].copy())
    return np.asarray(result)


def sheer_px(spec, x):
    profile=spec.get("deck_sheer", [[0,0],[1,0]])
    return np.interp(np.asarray(x)/spec["length_px"], np.asarray(profile)[:,0], np.asarray(profile)[:,1])

@lru_cache(maxsize=64)
def _cached_hull_rings(key):
    return tuple(tuple(ring) for ring in _build_hull_rings(json.loads(key)))


def hull_rings(spec: dict):
    """Build hull sections; reuse immutable results for identical geometry.

    The public return remains a fresh list of lists. Private path and metadata
    fields do not affect the geometry and cannot invalidate this cache.
    """
    keys=('horizontal_contours','length_px','beam','draft','deck_z','stations',
          'section_profile','bow_rake_ratio','stern_overhang_ratio','deck_sheer')
    try:
        key=json.dumps({k:spec[k] for k in keys if k in spec},sort_keys=True,allow_nan=False)
    except (TypeError,ValueError):
        return _build_hull_rings(spec)
    return [list(ring) for ring in _cached_hull_rings(key)]


def native_deck_profile(spec):
    """Longitudinal station, deck height and signed beam in native pixel units.

    Extract from the same authored hull rings as conventional geometry. Does not
    apply family-specific frozen-profile corrections, interpolation or clipping.
    """
    rings = np.asarray(hull_rings(spec)) * SCALE
    return rings[:,0,0], rings[:,0,2], rings[:,-1,1]-rings[:,0,1]


def _build_hull_rings(spec: dict):
    """Uncached section builder."""
    if "horizontal_contours" in spec:
        contour=spec["horizontal_contours"][-1]
        return [[(x/SCALE,(spec["beam"]*SCALE/2-w)/SCALE,(contour["z"]+sheer_px(spec,x))/SCALE),(x/SCALE,(spec["beam"]*SCALE/2+w)/SCALE,(contour["z"]+sheer_px(spec,x))/SCALE)] for x,w in contour["half_outline"]]
    length = float(spec["length_px"]) / SCALE
    beam = float(spec.get("beam", 0.34))
    draft = float(spec.get("draft", 0.14))
    # Draft is the submerged depth; deck_z is the main deck above baseline.
    deck_z = float(spec.get("deck_z", draft*1.45))
    # x, half-breadth fractions at keel/bilge/upper-side/deck, sheer rise, and
    # forefoot rise (the last two in draft fractions). The forecastle and poop
    # are low, level plateaus over the hold with short deck breaks. The stern
    # is raised higher than the foredeck, with its own level landing.
    stations = spec.get("stations", [
        [0.00, .015, .025, .06, .10, .50, .16],
        [.015, .035, .08, .19, .30, .50, .12],
        [.04, .10, .25, .43, .58, .50, .06],
        [.08, .20, .44, .70, .84, .50, .025],
        [.12, .32, .61, .88, .96, .50, 0],
        [.14, .36, .66, .91, .97, .50, 0],
        [.16, .40, .70, .94, .98, .40, 0],
        [.18, .44, .73, .96, .99, .20, 0],
        [.21, .48, .77, .98, 1.00, .05, 0],
        [.24, .50, .79, .99, 1.00, 0, 0],
        [.72, .50, .79, .99, 1.00, 0, 0],
        [.78, .49, .78, .98, .99, 0, 0],
        [.82, .46, .76, .97, .98, .20, .01],
        [.86, .40, .72, .94, .97, .62, .025],
        [.90, .35, .68, .92, .96, .62, .05],
        [.94, .30, .63, .90, .94, .62, .10],
        [.97, .26, .58, .88, .92, .62, .17],
        [.99, .23, .54, .86, .90, .62, .23],
        [1.00, .20, .50, .82, .86, .62, .28],
    ])
    station_array=np.asarray(stations,dtype=float)
    hull_stations=_pchip_samples(station_array, subdivisions=4)
    # A faired transverse section: broad flat keel, round bilge, upper side,
    # and sheer. The longitudinal half-breadths at four heights shape each
    # individual section instead of merely scaling one generic section.
    breadth_levels=np.array([0., .12, .52, 1.])
    rings = []
    section_profile=np.asarray(spec.get("section_profile", [
        [0.,0.], [.24,.07], [.55,.24], [.83,.56], [.97,.86], [1.,1.]
    ]),dtype=float)
    side=_pchip_samples(section_profile,subdivisions=3)
    for row in hull_stations:
        position = row[0]
        keel_breadth, bilge_breadth, upper_breadth, deck_breadth = row[1:5]
        sheer_fraction, keel_fraction = row[5:7]
        x = length * position
        sheer_z = deck_z + draft * sheer_fraction
        keel_z = draft * keel_fraction
        depth=sheer_z-keel_z
        breadth_profile=_pchip_samples(
            np.column_stack((breadth_levels,
                             [keel_breadth,bilge_breadth,
                              upper_breadth,deck_breadth])),subdivisions=4)
        breadth=np.interp(side[:,1],breadth_profile[:,0],breadth_profile[:,1])
        bow_rake = length*float(spec.get("bow_rake_ratio", .040))*max(0.,1-position/.13)**2
        stern_overhang = length*float(spec.get("stern_overhang_ratio", .025))*max(0.,(position-.82)/.18)**2
        def longitudinal_x(z):
            return x + bow_rake*(1-z) - stern_overhang*(1-z)
        near=[(longitudinal_x(z),beam/2-beam/2*b,keel_z+depth*z)
              for b,z in zip(breadth[::-1],side[::-1,1])]
        far=[(longitudinal_x(z),beam/2+beam/2*b,keel_z+depth*z)
             for b,z in zip(breadth,side[:,1])]
        section=near+far
        rings.append(section)
    return rings


def fore_bulwark_faces(spec):
    """Constant-height U-shaped wall, open towards the working deck.
    Plan contours are in native-pixel coordinates. Wall follows the bow
    perimeter, not a ramp or a raised solid deck cap.
    """
    cfg=spec['fore_bulwark']; outline=np.asarray(spec['horizontal_contours'][-1]['half_outline']);
    xs,ws=outline.T; stop=cfg['end_x']; yc=spec['beam']*SCALE/2
    x=np.unique(np.r_[xs[xs<stop],stop]); w=np.interp(x,xs,ws)
    path=np.concatenate((np.column_stack((x[::-1],yc-w[::-1])),np.column_stack((x,yc+w))))
    tang=np.diff(path,axis=0); tang/=np.linalg.norm(tang,axis=1,keepdims=True)
    inward=np.column_stack((tang[:,1],-tang[:,0]))
    miters=[inward[0]]
    for a,b in zip(inward,inward[1:]):
        m=(a+b)/max(1e-9,1+a@b); miters.append(m)
    miters.append(inward[-1]); miters=np.asarray(miters)
    inset = cfg.get('outer_inset', .12)
    outer = path + miters * inset
    inner = path + miters * (cfg['thickness'] + inset)
    z0=spec['horizontal_contours'][-1]['z']-.04; z1=z0+cfg['height']+.04
    faces=[]
    def quad(a,b,c,d,part,normal):
        for t in ((a,b,c),(a,c,d)):
            f=_face(*(np.array(t)/SCALE), 'metal',part,outward=np.asarray(normal))
            if f is not None: faces.append(f)
    def v(p,z):return [*p,z]
    for i,n in enumerate(inward):
        a,b=outer[i:i+2];c,d=inner[i:i+2]
        quad(v(a,z0),v(b,z0),v(b,z1),v(a,z1),'bulwark-outer',[-n[0],-n[1],0])
        quad(v(c,z0),v(d,z0),v(d,z1),v(c,z1),'bulwark-inner',[*n,0])
        quad(v(a,z1),v(b,z1),v(d,z1),v(c,z1),'bulwark-cap',[0,0,1])
    for i,n in ((0,-tang[0]),(-1,tang[-1])):
        quad(v(outer[i],z0),v(inner[i],z0),v(inner[i],z1),v(outer[i],z1),'bulwark-outer',[*n,0])
    return faces


def base_ship_faces(spec: dict):
    """Make one flared hull shell from longitudinal station contours."""
    if "horizontal_contours" in spec:
        yc=spec["beam"]*SCALE/2
        rings=[]
        for layer in spec["horizontal_contours"]:
            h=layer["half_outline"];z=layer["z"]
            poly=[(x,yc-w,z) for x,w in h]+[(x,yc+w,z) for x,w in reversed(h)]
            rings.append([(x/SCALE,y/SCALE,z/SCALE) for x,y,z in poly])
        faces=sweep_rings(rings,"metal","hull")
        if "deck_sheer" not in spec:return faces
        top=spec["horizontal_contours"][-1]["z"]
        water=spec["draft"]*SCALE
        def warp(v):
            a=np.array(v,copy=True); x=a[...,0]*SCALE; z=a[...,2]*SCALE
            a[...,2]+=sheer_px(spec,x)*np.clip((z-water)/(top-water),0,1)/SCALE
            return a
        # Replace planar cap with transverse strips; no arbitrary triangulation of a curved deck.
        result=[]
        for f in faces:
            if np.allclose(f.xyz[:,2],top/SCALE):continue
            q=_face(*warp(f.xyz),f.material,f.part,outward=f.normals.mean(axis=0))
            if q is not None:result.append(q)
        deck=np.asarray(hull_rings(spec))
        for a,b in zip(deck,deck[1:]):
            for tri in ((a[0],a[1],b[1]),(a[0],b[1],b[0])):
                q=_face(*tri,"metal","hull",outward=np.array([0,0,1]))
                if q is not None:result.append(q)
        if spec.get("fore_bulwark"):
            result.extend(fore_bulwark_faces(spec))
        return result
    return sweep_rings(hull_rings(spec), "metal", "hull")


def ship_faces(spec: dict):
    """Base hull plus optional, family-independent raised-end geometry."""
    faces=base_ship_faces(spec)
    if spec.get('raised_ends'):
        from .raised_ends import build
        extra,_=build(spec,faces,spec['raised_ends'])
        faces+=extra
    return faces


def render_ship(spec: dict, direction="E", length_scale=1.0):
    if not 1 <= int(spec.get("length_px", 0)) <= 128:
        raise ValueError("Ship length_px must be from 1 to 128")
    if direction not in HEADING_DEGREES:
        raise ValueError(f"Unknown vehicle direction: {direction}")
    if not 0.5 <= float(length_scale) <= 1.5:
        raise ValueError("length_scale must be from 0.5 to 1.5")
    mesh = compile_faces(ship_faces(spec))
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
                                   component_ids=mesh.component_ids)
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
    depth, normal, material, _ = trace(rotated_mesh, origins, -cam, affine_grid=True)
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
    image = Image.fromarray(pixels, mode="P")
    image.putpalette(palette)
    image.info["transparency"] = 0
    return image, mesh


def _sprite_bounds(image):
    alpha = np.asarray(image) != 0
    ys, xs = np.where(alpha)
    if not len(xs):
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()+1), int(ys.max()+1)]


def _fit_heading_scales(spec, ratio):
    """Fit angled views to a fraction of the measured horizontal side view."""
    rendered = {d: render_ship(spec, d, length_scale=1.0) for d in DIRECTIONS}
    bounds = {d: _sprite_bounds(image) for d, (image, _) in rendered.items()}
    reference = sum(bounds[d][2]-bounds[d][0] for d in ("NE", "SW")) / 2
    target = reference * float(ratio)
    scales = {}
    for d in ("N", "E", "S", "W"):
        b = bounds[d]
        scales[d] = target / (b[2]-b[0])
    for d in ("SE", "NW"):
        b = bounds[d]
        scales[d] = target / (b[3]-b[1])
    for d, scale in scales.items():
        if not 0.5 <= scale <= 1.5:
            raise ValueError(f"{spec['name']} {d}: required sprite scale {scale:.3f} is outside 0.5..1.5")
    return rendered, scales, reference, target


def render_catalogue(specs, out: Path, sprite_length_ratio=None):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    index = []
    for spec in specs:
        name = spec["name"]
        baseline = None
        reference = target = None
        if sprite_length_ratio is not None:
            baseline, heading_scales, reference, target = _fit_heading_scales(
                spec, sprite_length_ratio)
        else:
            heading_scales = {}
        sprites = []
        row = Image.new("RGB", (W*len(DIRECTIONS), H+18), (238, 239, 240))
        draw = ImageDraw.Draw(row)
        for i, direction in enumerate(DIRECTIONS):
            length_scale = heading_scales.get(direction, 1.0)
            if baseline is not None and length_scale == 1.0:
                image, mesh = baseline[direction]
            else:
                image, mesh = render_ship(spec, direction, length_scale=length_scale)
            image.save(out/f"{name}-{direction}.png", transparency=0)
            rgba = image.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (20, 28, 236, 255))
            bg.alpha_composite(rgba)
            row.paste(bg.convert("RGB"), (i*W, 18))
            draw.text((i*W+4, 2), direction, fill=(20,20,20))
            bounds = _sprite_bounds(image)
            sprites.append({"direction":direction, "file":f"{name}-{direction}.png",
                            "length_scale":float(length_scale),
                            "canvas":[W,H], "bounds_xyxy":bounds,
                            "width":0 if bounds is None else bounds[2]-bounds[0],
                            "height":0 if bounds is None else bounds[3]-bounds[1],
                            "offset_x":0 if bounds is None else bounds[0]-W//2,
                            "offset_y":0 if bounds is None else bounds[1]-H//2})
        row.save(out/f"{name}-spriterow.png")
        rows.append(row)
        index.append({"name":name, "length_px":int(spec["length_px"]),
                      "sprite_length_ratio":sprite_length_ratio,
                      "reference_side_extent_px":reference,
                      "target_non_side_extent_px":target,
                      "gt_class":spec.get("gt_class"),
                      "heading_order":list(DIRECTIONS), "sprites":sprites})
        print(f"{name}: 8 directions; nominal length {int(spec['length_px'])} px; {len(mesh.vertices)} triangles/view")
    (out/"sprite-index.json").write_text(json.dumps(index, indent=2)+"\n")
    # Full catalogue review sheet: one labeled eight-direction row per ship.
    sheet = Image.new("RGB", (W*len(DIRECTIONS), (H+18)*len(rows)), (238,239,240))
    for i, row in enumerate(rows):
        sheet.paste(row, (0, i*(H+18)))
    sheet.save(out/"contact-sheet.png")
    return out/"contact-sheet.png"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ahab", description="Render hull-only ship sprites")
    parser.add_argument("render", nargs="?", default="render", choices=["render"])
    parser.add_argument("--ships", type=Path, default=ROOT/"data"/"ships"/"freighters.json")
    parser.add_argument("--out", type=Path, default=ROOT/"output"/"ships")
    parser.add_argument("--sprite-length-ratio", type=float,
                        help="fit angled views to this fraction of each ship's visible horizontal side-view length")
    args = parser.parse_args(argv)
    specs = json.loads(args.ships.read_text())
    render_catalogue(specs, args.out, sprite_length_ratio=args.sprite_length_ratio)


if __name__ == "__main__":
    main()
