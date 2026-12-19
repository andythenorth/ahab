"""Existing native purple topside treatment, extracted without arithmetic changes."""
import numpy as np
from ..house_design.material_profiles import HULL_PURPLE

def light_levels(normals, z, draft, deck_height):
    horizontal = normals.copy()
    horizontal[..., 2] = 0
    horizontal /= np.maximum(np.linalg.norm(horizontal, axis=-1, keepdims=True), 1e-8)
    light = horizontal @ np.array([.72, -.33, 0.])
    height = np.clip((z - draft * .64) / max(deck_height - draft * .64, .1), 0, 1.3)
    levels = np.clip(np.floor(.75 + 2.65 * height + 1.65 * light + .15), 0, 6).astype(np.uint8)
    return light, levels

def paint(pixels, mask, normals, z, draft, deck_height):
    _, levels = light_levels(normals, z, draft, deck_height)
    pixels[mask] = np.asarray(HULL_PURPLE, np.uint8)[levels[mask]]
    return mask


def migrate_frozen_paint(pixels, normals):
    """Adapt retired red indices in the hull-only source layer.

    Frozen hull assets are not rewritten. A red hull pixel is not a house
    roof or a funnel; retain a dark boot stripe or a timber deck tone.
    """
    from ..house_design.material_profiles import HOUSE_ROOF_RESERVED, FUNNEL_RESERVED
    out = pixels.copy()
    retired = np.isin(pixels, HOUSE_ROOF_RESERVED + FUNNEL_RESERVED)
    deck = retired & (normals[...,2] > .72)
    shell = retired & ~deck
    light = np.where(pixels < 162, pixels >= 42, pixels >= 164)
    out[deck] = np.where(light[deck], 72, 71)
    out[shell] = np.where(light[shell], 179, 178)
    return out
