"""Independent, face-local wheelhouse glazing layouts for inland assemblies.

Coordinates are native sprite units (longitudinal coordinates already compressed
by the heading). Decals are restricted to visible, near-axis-aligned walls.
No geometry, palette or cabin decals are modified.
"""
import random
import numpy as np

STYLES = {'small-panes': 'Small individual windows',
          'divided-band': 'Divided window band',
          'narrow-glazing': 'Narrow glazing',
          'broad-glazing': 'Broad glazing'}

def eligible(archetype, length):
    weights = {'small-panes': 5, 'divided-band': 4, 'narrow-glazing': 3}
    if archetype == 'rhine':
        weights = {'small-panes': 3, 'divided-band': 6, 'narrow-glazing': 3}
        if length >= 96:
            weights['broad-glazing'] = 1
    return weights

def choose(archetype, length, seed, ordinal):
    # Sample a weighted permutation of the three modest styles per group of
    # three slots, independent of the house assembly and the hull selection.
    rng = random.Random(f'{seed}:{archetype}:{length}:windows:{ordinal//3}')
    weights = eligible(archetype, length)
    styles = [s for s in weights if s != 'broad-glazing']
    ordered = []
    while styles:
        s = rng.choices(styles, weights=[weights[x] for x in styles])[0]
        ordered.append(s); styles.remove(s)
    if 'broad-glazing' in weights and rng.random() < 3/13:
        ordered[rng.randrange(3)] = 'broad-glazing'
    return ordered[ordinal % 3]

def reroll(archetype, length, seed, old):
    weights = eligible(archetype, length)
    styles = [s for s in weights if s != old]
    rng = random.Random(f'{seed}:{archetype}:{length}:window-reroll:{old}')
    return rng.choices(styles, weights=[weights[s] for s in styles])[0]

def layout_mask(style, u, span, z, z0, z1):
    # Centre windows on each wall, not from an arbitrary corner. The band is
    # deliberately only one or two native pixels tall on small wheelhouses.
    height = z1-z0
    if style == 'broad-glazing':
        return (z >= z1-min(3.0,height*.58)) & (z <= z1-.65) & (u > .8) & (u < span-.8)
    if style == 'narrow-glazing':
        return (z >= z1-min(2.35,height*.48)) & (z <= z1-.75) & (abs(u-span/2) < np.maximum(.65,np.minimum(span*.30,span/2-.7)))
    small = style == 'small-panes'
    margin = 1.05 if small else .8
    available = np.maximum(0, span-2*margin)
    pitch = 3.4 if small else 3.6
    count = np.clip(np.floor((available+1)/pitch),1,4).astype(int)
    cell = available / count
    # Visible solid mullions between panes; avoid very thin divisions.
    pane = np.minimum(1.8,cell*.70) if small else np.maximum(.8,cell-1.05)
    t = np.mod(u-margin,np.maximum(cell,.01))
    horizontal = (u>margin)&(u<span-margin)&(abs(t-cell/2)<pane/2)
    band = (z>=z1-min(2.35 if small else 2.65,height*.48))&(z<=z1-(.85 if small else .65))
    return horizontal & band
