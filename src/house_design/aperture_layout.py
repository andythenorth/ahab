"""Shared face-local repeat layout; dimensions are world units, not raster guarantees."""
import numpy as np

def row(x,a,b,pitch,width,margin):
 start=a+margin;end=b-margin
 if end-start<width:return np.zeros(x.shape,bool)
 count=max(1,int((end-start-width)/pitch)+1)
 start=(start+end)/2-(count-1)*pitch/2
 return (x>=start-width/2)&(x<=start+(count-1)*pitch+width/2)&(abs((x-start+pitch/2)%pitch-pitch/2)<width/2)



def native_group(usable, u, stations, width, height, *, tolerance, cost):
    """Greedy native-pixel rectangle fit on one caller-owned face.

    Caller chooses physical margins, stations, cost, permitted dimensions,
    scoring and palette; this helper owns containment, tie order and one-pixel
    spacing. Return (row, col, width, height, cost) in station order. Existing
    1–2 pixel rectangle profiles only; larger cutouts require a separate study.
    Does not mutate the input mask. No cross-heading fit is implied.
    """
    from ..pixel_hints import _shift
    if width not in (1, 2) or height not in (1, 2):
        raise ValueError('Native group supports 1–2 pixel rectangle dimensions')
    free=usable.copy();placed=[]
    for station in stations:
        valid=free.copy()
        for dy in range(height):
            for dx in range(width):
                valid &= _shift(free,dy,dx)
        distance=cost(station)
        valid &= abs(u-station)<tolerance
        if not valid.any():continue
        row,col=np.unravel_index(np.where(valid,distance,np.inf).argmin(),distance.shape)
        if not free[row:row+height,col:col+width].all():continue
        placed.append((row,col,width,height,distance[row,col]))
        free[max(0,row-1):row+height+1,max(0,col-1):col+width+1]=False
    return placed


def interior4(mask):
    """One-pixel four-connected erosion; not a physical roof edge test."""
    p = np.pad(mask, 1)
    return mask & p[:-2,1:-1] & p[2:,1:-1] & p[1:-1,:-2] & p[1:-1,2:]


def panes(face, u, z, lo, hi, z0, z1, helm, occ, refined=False):
    safe = interior4(face) & ~occ
    best = []
    score0 = -1
    desired = (z0 + z1) / 2
    for count in range(1, min(4 if helm else 5, max(1, int((hi - lo) / 2.8))) + 1):
        for width, height in ([(2, 2), (2, 1), (1, 2), (1, 1)] if refined else [(2, 2), (2, 1), (1, 1)]) if helm else [(2, 1), (1, 1)]:
            targets = np.linspace(lo + (hi - lo) / (2 * count), hi - (hi - lo) / (2 * count), count)
            placed = native_group(safe, u, targets, width, height,
                                  tolerance=max(1.6, (hi - lo) / count * 0.48),
                                  cost=lambda target: (u - target) ** 2 + (z - desired - 0.35 * (height - 1)) ** 2)
            placed = [(y, x, w, h, float(d)) for y, x, w, h, d in placed]
            score = sum(((0.6 + 2.4 * w * h + 0.8 * (w * h >= 2) if refined else 3 + w * h + 0.6 * (h == 2)) - 0.08 * d for y, x, w, h, d in placed))
            if score > score0:
                best = placed
                score0 = score
    return best



def clearance4(mask):
    """Occupied pixels and their four edge-sharing neighbours (no wrap)."""
    p=np.pad(mask,1)
    return mask|p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]


def clearance8(mask):
    """Occupied pixels and all eight neighbouring pixels (no wrap)."""
    p = np.pad(mask, 1)
    h, w = mask.shape
    result = mask.copy()
    for dy in range(3):
        for dx in range(3):
            result |= p[dy:dy+h, dx:dx+w]
    return result
