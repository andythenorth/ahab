"""Reusable merchant bridge-wing geometry; the storey owns its deck.

Wing presence is boolean; the supporting deck determines the span.
All coordinates are native units.
"""
from math import isfinite
from dataclasses import dataclass

EDGE = .06
RAIL_WIDTH = .75
SEAT = .08
LOW = 1.18
HIGH = 1.73
# Open bridge-deck rails are a subpixel visual proxy, not solid wing walls.
# Heights are measured above the supporting deck, not the seated mesh bottom.
OPEN_RAIL_HEIGHT = .45
OPEN_RAIL_WIDTH = .45
MIN_PASSAGE = .80
OPTIONS = (True, False)


def compatible(cab, deck):
    """Wing presence is eligible only with sufficient lateral passage."""
    return min(cab['box'][2]-deck[2], deck[3]-cab['box'][3]) >= EDGE+RAIL_WIDTH+MIN_PASSAGE


def _perimeter(cab, deck, enabled, *, reviewed=False):
    """Return physical panel/rail boxes; do not shade or create a deck slab.

    Reviewed replay alone retains the historical thick aft rails.
    All other ordinary rails use the same low section, regardless of wings.
    """
    if type(enabled) is not bool:
        raise ValueError('Wing presence must be boolean')
    a,b,l,u,z,_ = cab['box']; da,db,dl,du,_,dt = deck
    if not all(isfinite(v) for v in (*cab['box'],*deck)) or not (
        da <= a < b <= db+1e-10 and dl+EDGE+RAIL_WIDTH < l < u < du-EDGE-RAIL_WIDTH
        and abs(dt-z-SEAT)<1e-8):
        raise ValueError('Invalid wheelhouse/deck/rail interface')
    if enabled and not compatible(cab,deck):
        raise ValueError('Wing deck lacks lateral access clearance')
    left,right=dl+EDGE,du-EDGE
    split=a+min(2.6,(db-da)*.34)
    end=db-EDGE
    if not a+RAIL_WIDTH <= split < end:
        raise ValueError('Insufficient deck length for wing/rail geometry')
    # Close the two clear passages at the aft edge of the supporting deck.
    # The forward cross rails/panels already terminate at the cabin sides.
    rear = {} if reviewed else {
        'deck-rail-aft-port':[end-OPEN_RAIL_WIDTH,end,left+OPEN_RAIL_WIDTH,l,z,dt+OPEN_RAIL_HEIGHT],
        'deck-rail-aft-starboard':[end-OPEN_RAIL_WIDTH,end,u,right-OPEN_RAIL_WIDTH,z,dt+OPEN_RAIL_HEIGHT],
    }
    if not enabled:
        width=OPEN_RAIL_WIDTH; top=dt+OPEN_RAIL_HEIGHT
        return {
            'deck-rail-port':[a,end,left,left+width,z,top],
            'deck-rail-starboard':[a,end,right-width,right,z,top],
            'deck-rail-fore-port':[a,a+width,left+width,l,z,top],
            'deck-rail-fore-starboard':[a,a+width,u,right-width,z,top],
            **rear,
        }
    width=RAIL_WIDTH if reviewed else OPEN_RAIL_WIDTH
    top=z+LOW if reviewed else dt+OPEN_RAIL_HEIGHT
    return {
        'bridge-wing-port':[a,split,left,left+RAIL_WIDTH,z,z+HIGH],
        'deck-rail-port':[split,end,left,left+width,z,top],
        'bridge-wing-starboard':[a,split,right-RAIL_WIDTH,right,z,z+HIGH],
        'deck-rail-starboard':[split,end,right-width,right,z,top],
        'deck-rail-fore-port':[a,a+RAIL_WIDTH,left+RAIL_WIDTH,l,z,z+HIGH],
        'deck-rail-fore-starboard':[a,a+RAIL_WIDTH,u,right-RAIL_WIDTH,z,z+HIGH],
        **rear,
    }


def perimeter(cab, deck, enabled=True):
    """Current experimental perimeter; solid wing walls never become rails."""
    return _perimeter(cab, deck, enabled)


def reviewed_perimeter(cab, deck):
    """Historical R20/R26 endpoint evidence, not a selectable preset."""
    return _perimeter(cab, deck, True, reviewed=True)


@dataclass(frozen=True)
class WingMeshDefinition:
    id: str = 'wing.merchant-panelled'
    name: str = 'Merchant bridge-wing panels and perimeter'
    operation: str = 'wing'
    tags: tuple = ('wheelhouse','wing','rail','steam')
    status: str = 'experimental'
    palette: tuple = ()
    source: str = 'src/composition/bridge_wings.py'
    applications: tuple = ('Reviewed collier',)

    @property
    def parameters(self):
        return dict(enabled=list(OPTIONS),default=True, minimum_passage=MIN_PASSAGE,
                    mounting='wheelhouse and supporting deck boxes; fixed deck envelope')

    def instantiate(self, origin=(0,0,0), *, enabled=True, cab=None, deck=None):
        # Canonical mounting specimen for the mesh catalogue/integrity check.
        if (cab is None)!=(deck is None):
            raise ValueError('Supply both wheelhouse and supporting deck')
        if cab is None:
            x,y,z=origin
            cab={'box':[x+.06,x+9.2,y+3.5,y+15.5,z,z+5.6]}
            deck=[x,x+9.2,y,y+19,z-5.6,z+SEAT]
        return [dict(name=name,box=box,ch=0,window=False,rail_colour='white')
                for name,box in perimeter(cab,deck,enabled).items()]

    def apply(self,*args,**kwargs):return self.instantiate(*args,**kwargs)

    def metadata(self):
        return dict(id=self.id,name=self.name,operation=self.operation,tags=self.tags,status=self.status,
                    palette=self.palette,source=self.source,applications=self.applications,parameters=self.parameters,
                    dimensions=dict(panel_thickness=RAIL_WIDTH,wing_height=HIGH,rail_height=OPEN_RAIL_HEIGHT,
                                    open_rail_thickness=OPEN_RAIL_WIDTH,open_rail_height=OPEN_RAIL_HEIGHT),
                    description='Boolean wing presence. Solid front/outboard walls reach the existing supporting-storey edges; ordinary deck rails use a thin subpixel section both with and without wings, including transverse aft returns to the cabin sides. Deck and lights are not mesh-owned.',
                    geometry='Interface-fitted perimeter')
