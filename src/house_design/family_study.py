"""Previously optional family rules, now part of ordinary generation."""

from ..composer import HULLS
from . import freight
from .operations import rng


def apply_family_grammar(recipe):
    if recipe.get('steam_working'):return
    family=recipe['family']
    g=recipe['generation']
    n=recipe['length_px']
    if family not in ('deck-cargo','packet','mail','pax') or (family=='packet' and g!=3):
        return
    if family=='packet':
        hull=next(h for h in HULLS if h['id']==recipe['hull_id'])
        replacement=freight.compose(hull,family,recipe['seed'],recipe['ordinal'],
                                    recipe['strength'],recipe['hull_selection'],study=True)
        replacement['id']=recipe['id']
        recipe.update(replacement)
    elif family=='deck-cargo':
        _deck_cargo(recipe)
    elif family=='mail':
        recipe['gear_style_override']='derrick' if g==2 else 'crane'
    recipe['family_grammar']=True
    if family in ('pax','mail'):
        recipe['decal_style']='grouped-bays'
        if recipe.get('house_graph'):recipe['house_graph']['decal_style']='grouped-bays'

# Compatibility for older external study scripts.
apply_family_study=apply_family_grammar


def _deck_cargo(recipe):
    mode=rng(f"{recipe['seed']}:{recipe['ordinal']}",'deck-cargo',recipe['length_px'],'massing')
    lower,upper,bridge=mode.choice(((.93,.91,.97),(1.,.85,1.05),(.96,.98,.91)))
    a,b,w,h=recipe['house']
    recipe['house']=[a,b,w,h*lower]
    p,q,pw,ph=recipe['helm']
    recipe['helm']=[p,q,pw*upper,ph*bridge]
    if recipe['upper']:
        x0,x1,uw,uh=recipe['upper']
        recipe['upper']=[x0,x1,max(pw*upper,uw*.96),uh*(1.05 if recipe['L']>=96 else .92)]
    recipe['window_style']='divided' if recipe['L']<96 else 'wide'
    recipe['study_service_marks']=True
