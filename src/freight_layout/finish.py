"""R107 bridge finish, R114 roof ownership, and enclosed stern finish."""
import numpy as np
from .materials import stages, refined
from .corrections import corrections
from .roof_rails import rails
from .stern import poop_finish
from .detail import finish as detail_finish

def finish(m, r, parts, heading, base):
    rounds, audit = stages(m, r, parts, heading, base)
    rounds, audit = refined(m, r, parts, heading, base, rounds, audit)
    rounds, audit = corrections(m, r, parts, heading, base, rounds, audit)
    out, _ = rails(m, r, parts, rounds['R107'])
    if 'study_poop' in r:
        out, _ = poop_finish(m, r, parts, heading, out)
    if r['freight_layout'].get('round')=='R124':
        out=detail_finish(m,r,parts,heading,out)
    assert np.array_equal(out != 0, base != 0)
    assert np.array_equal(out[m['equipment']], base[m['equipment']])
    return out
