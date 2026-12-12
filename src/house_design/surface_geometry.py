"""Shared geometry queries for visible surface finishing."""
import numpy as np

def distpoly(x, y, poly):
    d = np.full(x.shape, np.inf)
    for a, b in zip(poly, poly[1:] + poly[:1]):
        vx, vy = (b[0] - a[0], b[1] - a[1])
        t = np.clip(((x - a[0]) * vx + (y - a[1]) * vy) / max(vx * vx + vy * vy, 1e-09), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * vx, y - a[1] - t * vy))
    return d
