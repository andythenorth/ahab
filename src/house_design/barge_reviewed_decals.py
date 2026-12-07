"""Face-local shading for the reviewed motor barge structures."""
import numpy as np
from .. import pixel_hints as ph
from .navigation_lights import running_lights

def erode(m):
    p = np.pad(m, 1)
    return m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]

def distpoly(x, y, poly):
    d = np.full(x.shape, np.inf)
    for a, b in zip(poly, poly[1:] + poly[:1]):
        vx, vy = (b[0] - a[0], b[1] - a[1])
        t = np.clip(((x - a[0]) * vx + (y - a[1]) * vy) / max(vx * vx + vy * vy, 1e-09), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * vx, y - a[1] - t * vy))
    return d

def panes(face, u, z, lo, hi, z0, z1, helm, occ, refined=False):
    safe = erode(face) & ~occ
    best = []
    score0 = -1
    desired = (z0 + z1) / 2
    for count in range(1, min(4 if helm else 5, max(1, int((hi - lo) / 2.8))) + 1):
        for width, height in ([(2, 2), (2, 1), (1, 2), (1, 1)] if refined else [(2, 2), (2, 1), (1, 1)]) if helm else [(2, 1), (1, 1)]:
            free = safe.copy()
            placed = []
            for target in np.linspace(lo + (hi - lo) / (2 * count), hi - (hi - lo) / (2 * count), count):
                valid = free.copy()
                for dy in range(height):
                    for dx in range(width):
                        valid &= ph._shift(free, dy, dx)
                dist = (u - target) ** 2 + (z - desired - 0.35 * (height - 1)) ** 2
                valid &= abs(u - target) < max(1.6, (hi - lo) / count * 0.48)
                if not valid.any():
                    continue
                y, x = np.unravel_index(np.where(valid, dist, np.inf).argmin(), dist.shape)
                if not free[y:y + height, x:x + width].all():
                    continue
                placed.append((y, x, width, height, float(dist[y, x])))
                free[max(0, y - 1):y + height + 1, max(0, x - 1):x + width + 1] = False
            score = sum(((0.6 + 2.4 * w * h + 0.8 * (w * h >= 2) if refined else 3 + w * h + 0.6 * (h == 2)) - 0.08 * d for y, x, w, h, d in placed))
            if score > score0:
                best = placed
                score0 = score
    return best

def paint_accommodation(pix, ids, norm, loc, parts, *, large=False):
    win = np.zeros_like(ids, dtype=bool)
    x, y, z = loc.transpose(2, 0, 1)
    yy, xx = np.indices(ids.shape)
    sh = np.clip(np.floor((norm[..., 0] * 0.65 + norm[..., 1] * 0.35 + 1) * 1.45), 0, 2).astype(int)
    for i, p in enumerate(parts, 1):
        v = ids == i
        roof = v & (norm[..., 2] > 0.9)
        wall = v & ~roof
        name = p['name']
        if 'cylinder' in p:
            _, _, z0, _, h = p['cylinder']
            body = wall & (z < z0 + h - 0.6)
            pix[body] = np.array([5, 7, 9])[sh[body]]
            continue
        a, b, l, r, z0, z1 = p['box']
        poly = p.get('poly', [[a, l], [b, l], [b, r], [a, r]])
        d = distpoly(x, y, poly)
        if name == 'wheelhouse-roof':
            pix[wall] = np.array([40, 41, 42])[sh[wall]]
            pix[roof] = np.where(d[roof] < 0.85, 41, 43)
            inner = roof & (d > 0.85)
            pix[inner] = np.array([42, 43, 44, 43])[(xx[inner] + yy[inner] * 2) % 4]
            edge = roof & (d < 0.85)
            pix[edge] = np.where(y[edge] < (l + r) / 2, 40, 42)
            q = roof & (d > 1) & (abs(x - a - 2) < 1) & (abs(y - (l + r) / 2) < 2)
            if q.any():
                pix.flat[np.where(q, (x - a - 2) ** 2 + (y - (l + r) / 2) ** 2, np.inf).argmin()] = 13
            continue
        pix[roof] = np.array([71, 72])[(xx[roof] + yy[roof]) % 2]
        pix[roof & (d < 0.85)] = 12
        helm = name == 'wheelhouse'
        occ = np.zeros_like(v)
        pix[wall] = np.array([10, 11, 13])[sh[wall]]
        for axis in (0, 1):
            if not helm and axis == 0:
                continue
            for sign in (-1, 1):
                face = wall & (norm[..., axis] * sign > 0.94) & (abs(norm[..., 2]) < 0.2)
                u = y if axis == 0 else x
                lo, hi = (l, r) if axis == 0 else (a, b)
                if not helm and name == 'aft-living-cabin':
                    if large:
                        safe = face & (x > a + 0.5) & (x < a + 7) & (z < z1 - 0.2)
                        valid = np.zeros_like(safe)
                        valid[:-2, :-1] = safe[:-2, :-1] & safe[1:-1, :-1] & safe[2:, :-1] & safe[:-2, 1:] & safe[1:-1, 1:] & safe[2:, 1:]
                        if valid.any():
                            q = (x - a - 3.0) ** 2 + (z - (z0 + 2.7)) ** 2
                            iy, ix = np.unravel_index(np.where(valid, q, np.inf).argmin(), q.shape)
                            pix[iy:iy + 3, ix:ix + 2] = 53
                            occ[max(0, iy - 1):iy + 4, max(0, ix - 1):ix + 3] = True
                    else:
                        safe = face & (x > a + 1) & (x < a + 6) & (z < z1 - 0.75)
                        valid = safe & ph._shift(safe, 1, 0)
                        if valid.any():
                            q = (x - a - 3.5) ** 2 + (z - z0 - 2) ** 2
                            iy, ix = np.unravel_index(np.where(valid, q, np.inf).argmin(), q.shape)
                            pix[iy:iy + 2, ix] = 53
                            occ[max(0, iy - 1):iy + 3, max(0, ix - 1):ix + 2] = True
                for iy, ix, ww, hh, _ in panes(face, u, z, lo, hi, z0, z1, helm, occ, True):
                    for dy in range(hh):
                        pix[iy + dy, ix:ix + ww] = np.array([131 + dy, 132 + dy][:ww], dtype=np.uint8)
                    win[iy:iy + hh, ix:ix + ww] = True
                    occ[max(0, iy - 1):iy + hh + 1, max(0, ix - 1):ix + ww + 1] = True
        if name == 'aft-living-cabin' and (not (win & v).any()):
            for sign in (-1, 1):
                face = wall & (norm[..., 1] * sign > 0.94) & (abs(norm[..., 2]) < 0.2)
                safe = face & ph._shift(face, -1, 0) & ph._shift(face, 0, -1) & ph._shift(face, 0, 1) & ~occ
                safe &= (x > a + 5.5) & (x < b - 1.5)
                for target in np.arange(a + 7.5, b - 1.5, 3.3):
                    valid = safe & ph._shift(safe, 0, 1) & (abs(x - target) < 1.8)
                    if not valid.any():
                        continue
                    q = (x - target) ** 2 + (z - (z0 + 1.3)) ** 2
                    iy, ix = np.unravel_index(np.where(valid, q, np.inf).argmin(), q.shape)
                    pix[iy, ix:ix + 2] = [131, 132]
                    win[iy, ix:ix + 2] = True
                    safe[iy, max(0, ix - 1):ix + 3] = False
        if helm:
            running_lights(p, i, (ids, norm, loc, v), pix, win, strict=True)
        px = a + (b - a) * (0.76 if name == 'aft-living-cabin' else 0.5)
        dist = (x - px) ** 2 + (y - (l + r) / 2) ** 2
        valid = roof & (d > 1.2) & (dist < 6)
        if valid.any():
            pix.flat[np.where(valid, dist, np.inf).argmin()] = 75
    return win

def paint_compact(pixels, ids, normals, local, parts):
    house_ids = np.where(ids <= 4, ids, 0)
    windows = paint_accommodation(pixels, house_ids, normals, local, parts[:4])
    x, y, z = local.transpose(2, 0, 1)
    bridge = parts[1]
    a, b, l, r, z0, z1 = bridge['box']
    faces = (ids == 2) & (abs(normals[..., 2]) < 0.2)
    shade = np.clip(np.floor((normals[..., 0] * 0.65 + normals[..., 1] * 0.35 + 1) * 1.45), 0, 2).astype(int)
    pixels[faces] = np.array([10, 11, 13])[shade[faces]]
    windows[faces] = False
    glazing_center = (z0 + z1) / 2
    half_glazing_height = 1 / np.sqrt(0.75)
    for axis, u, lo, hi in ((0, y, l, r), (1, x, a, b)):
        count = max(2, round((hi - lo + 1) / 3))
        pane = (hi - lo - (count - 1)) / count
        band = faces & (abs(normals[..., axis]) > 0.9) & (abs(z - glazing_center) < half_glazing_height)
        frame = band & (np.mod(u - lo, pane + 1) >= pane)
        glass = band & ~frame
        pixels[frame] = 1
        pixels[glass] = np.where(z[glass] > (z0 + z1) / 2, 131, 132)
        windows[glass] = True
    return windows

def paint_large(pix, ids, norm, loc, parts):
    win = paint_accommodation(pix, ids, norm, loc, parts[:5], large=True)
    x, y, z = loc.transpose(2, 0, 1)
    yy, xx = np.indices(ids.shape)
    fore = parts[4]
    roof = (ids == 5) & (norm[..., 2] > 0.9)
    d = distpoly(x, y, fore['poly'])
    pix[roof & (d < 1.2)] = 12
    pix[roof & ~erode(roof) & (d < 1.55)] = 12
    for sign in [-1, 1]:
        wall = (ids == 5) & (norm[..., 1] * sign > 0.94) & (abs(norm[..., 2]) < 0.2) & (x >= 8.5) & (x <= 12.5)
        if wall.any() and (not (win & wall).any()):
            for target in (9.3, 11.6):
                q = wall & ~win & (abs(x - target) < 0.85)
                if q.any():
                    row, col = np.unravel_index(np.where(q, (x - target) ** 2, np.inf).argmin(), q.shape)
                    pix[row, col] = 132
                    win[row, col] = True
    bridge = parts[1]
    a, b, l, r, z0, z1 = bridge['box']
    v = ids == 2
    wall = v & (abs(norm[..., 2]) < 0.2)
    shades = np.clip(np.floor((norm[..., 0] * 0.65 + norm[..., 1] * 0.35 + 1) * 1.45), 0, 2).astype(int)
    pix[wall] = np.array([10, 11, 13])[shades[wall]]
    win[v] = False
    pitch, frame = (3.0, 1.0)
    for axis in (0, 1):
        u = y if axis == 0 else x
        lo, hi = (l, r) if axis == 0 else (a, b)
        n = max(1, round((hi - lo + frame) / pitch))
        pane = (hi - lo - (n - 1) * frame) / n
        phase = np.mod(u - lo, pane + frame)
        for sign in [-1, 1]:
            face = wall & (norm[..., axis] * sign > 0.88)
            bottom, top = (1.05, 1.0)
            band = face & (z > z0 + bottom) & (z < z1 - top)
            mullion = band & (phase >= pane)
            glass = band & ~mullion
            pix[mullion] = 1
            pix[glass] = np.where(z[glass] > (z0 + z1) / 2, 131, 132)
            win[glass] = True
    return win

def paint_large_mast(pixels, ids, normals, local, p, mask, shade):
    x, _, z = local.transpose(2,0,1)
    x0,x1,y0,y1,_,top = p['box']
    center = (x0+x1)/2
    pixels[mask] = np.array([63,65,66])[shade[mask]]
    pixels.flat[np.where(mask,(z-top)**2+(x-center)**2+(local[...,1]-(y0+y1)/2)**2,np.inf).argmin()] = 13
    for sign,colour in ((-1,183),(1,208)):
        band = mask & (z<top-1.15) & (z>9.4)
        face = band & (normals[...,1]*sign>.65)
        if not face.any() and ((ids==2)&(normals[...,1]*sign>.9)).any():
            face = band
        if face.any():
            pixels.flat[np.where(face,(z-12.8)**2+(x-center)**2,np.inf).argmin()] = colour

def paint(pixels, ids, normals, local, parts, *, fore_roof=None):
    large = len(parts)>4 and parts[4]['name']=='fore-crew-cabin'
    if large:
        windows = paint_large(pixels, ids, normals, local, parts)
        x,y,_ = local.transpose(2,0,1)
        yy,xx = np.indices(ids.shape)
        roof = (ids==5)&(normals[...,2]>.9)
        outline = roof if fore_roof is None else fore_roof
        distance = distpoly(x,y,parts[4]['poly'])
        edging = roof & ((distance<1.2) | (~erode(outline)&(distance<1.55)))
        interior = roof & ~edging
        pixels[interior] = np.array([42,43,44,43])[(xx[interior]+yy[interior]*2)%4]
        pixels[edging] = 12
    else:
        windows = paint_compact(pixels, ids, normals, local, parts)
    shade = np.clip(np.floor((normals[...,0]*.65 + normals[...,1]*.35+1)*1.45),0,2).astype(int)
    z = local[...,2]
    for component, p in enumerate(parts,1):
        mask = ids == component
        name = p['name']
        if name == 'hold-floor':
            pixels[mask] = 4
        elif name.startswith('hold-'):
            pixels[mask] = np.where(normals[...,1][mask]<0,7,6)
            pixels[mask & (normals[...,2]>.9)] = 10
        elif name == 'foremast' and mask.any():
            if large:
                paint_large_mast(pixels, ids, normals, local, p, mask, shade)
                continue
            pixels[mask] = np.array([63,65,66])[shade[mask]]
            ztop = p['box'][5]
            pixels.flat[np.where(mask,z,-np.inf).argmax()] = 13
            for side, colour in ((-1,183),(1,208)):
                face = mask & (normals[...,1]*side>.8) & (z<ztop-1.1)
                if face.any():
                    pixels.flat[np.where(face,(z-(ztop-2.7))**2,np.inf).argmin()] = colour
        elif name in ('aft-flagstaff','cargo-boom'):
            pixels[mask] = np.array([63,65,67])[shade[mask]]
            if name == 'aft-flagstaff' and mask.any():
                pixels.flat[np.where(mask,z,-np.inf).argmax()] = 67
    return windows