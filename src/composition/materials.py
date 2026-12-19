"""Canonical material selection; existing indexed profiles remain authoritative."""
from dataclasses import dataclass
import numpy as np
from ..house_design import material_profiles as profiles
from ..house_design import structure_shader as shader


@dataclass(frozen=True)
class Material:
    id: str
    name: str
    description: str
    tags: tuple
    palette: tuple
    operation: str
    source: str
    applications: tuple
    status: str = 'shared'
    profile: object = None

    @property
    def parameters(self):
        if self.operation == 'hull-purple':
            return {'normals': 'view-space surface normals', 'world': 'native ray hits', 'draft': 'native draft', 'deck_height': 'native reference deck height'}
        if self.operation == 'wall':
            return {'normals': 'surface normals; heading converts vessel-local normals to view lighting'}
        if self.operation == 'wheelhouse-roof':
            return {'world': 'native ray hits', 'bounds': 'owned roof box', 'note': 'Fixed tonal finish; no colour parameter'}
        if self.operation == 'deck':
            return {'phase': 'native canvas checkerboard; no reset or rim painting'}
        if self.operation == 'funnel-canonical':
            return {'heading': 'required', 'cylinder': 'required; x,y,base,radius,height',
                    'stripe': 'optional existing band ramp, not a body colour', 'stripe_limits': 'relative height interval',
                    'roles': 'optional native body/cap/band ownership map'}
        return {'heading': 'required', 'cylinder': 'required; x,y,base,radius,height',
                'profile': 'optional existing compatible FunnelMaterial; R124 supports stripes, rounded ignores them; roles optionally records funnel ownership'}

    def apply(self, pixels, mask, *, normals=None, heading=None, height=None, cylinder=None, profile=None, roles=None, parity=None, world=None, bounds=None, stripe=None, stripe_limits=(.54,.68), draft=None, deck_height=None):
        """Paint only owned visible hits. All coordinates/lighting match production."""
        if self.operation == 'hull-purple':
            if any(v is None for v in (normals, world, draft, deck_height)):
                raise ValueError('Hull material requires normals, world hits, draft and deck height')
            from .hull_shader import paint
            return paint(pixels, mask, normals, world[...,2], draft, deck_height)
        if self.operation == 'wheelhouse-roof':
            from .roof_shader import paint
            if world is None or bounds is None:raise ValueError('Roof requires world hits and bounds')
            return paint(pixels,mask,world,bounds)
        if self.operation == 'deck':
            pixels[mask] = np.asarray(self.palette)[profiles.checkerboard(pixels.shape)[mask] if parity is None else parity]
        elif self.operation == 'wall':
            if normals is None:
                raise ValueError('Wall material needs surface normals')
            tones = shader.legacy_or_view_tones(normals, heading)
            pixels[mask] = np.asarray(self.palette)[tones[mask]]
        else:
            if any(v is None for v in (normals, heading, height, cylinder)):
                raise ValueError('Funnel material needs local normals, heading, height and cylinder')
            if self.operation == 'funnel-canonical':
                if profile is not None:raise ValueError('Canonical funnel has no colour profile option')
                return shader.canonical_funnel(pixels, mask, normals, height, cylinder, heading, stripe=stripe, stripe_limits=stripe_limits, roles=roles)
            raise ValueError(self.operation)
        return mask

    def metadata(self):
        from dataclasses import asdict
        return dict(id=self.id, name=self.name, description=self.description, tags=self.tags,
                    palette=self.palette, operation=self.operation, source=self.source,
                    applications=self.applications, status=self.status, parameters=self.parameters,
                    profile=asdict(self.profile) if self.profile is not None else None)


def _wall(key, name, ramp, applications):
    return Material(key, name, 'Fixed three-tone wall shading from surface direction.',
                    ('house', 'wall', 'wheelhouse'), ramp, 'wall',
                    'src/house_design/material_profiles.py; structure_shader.py', applications)


def _deck(key, name, ramp, applications):
    return Material(key, name, 'Two-tone checkerboard on the native canvas. The caller owns the visible deck interior and any rail/rim.',
                    ('deck', 'roof', 'checkerboard'), ramp, 'deck',
                    'src/house_design/material_profiles.py: checkerboard', applications)


_DEFINITIONS = [
    Material('hull.purple', 'Purple hull', 'Existing height gradient and directional hull shading. Waterline, edge and contact finishing remain separate.', ('hull', 'purple'), profiles.HULL_PURPLE, 'hull-purple', 'src/composition/hull_shader.py; src/pixel_hints.py', ('Conventional merchant hulls',)),
    _wall('house.white', 'White painted steel', profiles.WHITE_HOUSE, ('GCV', 'Collier', 'RoPax', 'Freight')),
    _wall('house.timber', 'Timber', profiles.TIMBER_WHEELHOUSE, ('Reviewed collier',)),
    _deck('deck.brown', 'Timber deck', profiles.DECK_BROWN, ('GCV', 'Collier', 'Barge', 'RoPax')),
    _deck('deck.neutral', 'Neutral deck', profiles.DECK_NEUTRAL, ('Conventional houses', 'RoPax')),
    Material('roof.wheelhouse-tonal','Wheelhouse roof','Fixed directional tonal finish with dedicated recolour ramp.',('roof','wheelhouse','tonal'),profiles.WHEELHOUSE_ROOF,'wheelhouse-roof','src/composition/roof_shader.py: paint',('Reviewed collier',),'experimental'),
]
_DEFINITIONS.append(Material('funnel.painted-steel', 'Painted funnel steel',
    'One recolourable body material, using the reserved red ramp. Conventional cylinders use common R124 reflected-edge lighting; specialist shapes sample the same ordered ramp. Neutral cap and optional band are separate finishing operations.',
    ('funnel', 'cylinder', 'steam'), profiles.FUNNEL_LIVERY, 'funnel-canonical',
    'src/house_design/material_profiles.py: FUNNEL_LIVERY; structure_shader.py: canonical_funnel',
    ('GCV', 'Collier', 'Cargo liner', 'Reefer', 'RoPax'), 'shared'))

def definitions():
    return tuple(_DEFINITIONS)


def get(identifier):
    for item in _DEFINITIONS:
        if item.id == identifier:
            return item
    raise KeyError(identifier)


def find(*tags):
    return tuple(d for d in definitions() if set(tags).issubset(d.tags))


# Legacy recipe names, not additional material definitions. Both the generic
# roof painter and its coplanar rail restoration must use the same mapping.
ROOF_MATERIALS = {
    'steam-deck': 'deck.neutral', 'steam-roof': 'deck.neutral',
    'deck': 'deck.brown', 'warm': 'deck.brown',
    'cargo-grey': 'deck.neutral',
}
