"""Reviewed R20 linked island and cargo allocation in native deck units."""
import hashlib
import json
import numpy as np
from .cargo_space import plan_linked_run, equal_bank_reservation, partition_hold_banks
from .support_graph import attached_forest
from .resolved import build_resolved_parts
from ..hull_profile import move_profile_transition
from ..paths import APP_ROOT

DEFAULTS = dict(fore=.65, aft=.85, machinery=1.25, internal=1.5, mast=3.0)
BY_LENGTH = {112: dict(mast=3.4), 128: dict(mast=3.4)}
BY_LAYOUT = {}


def clearance(requested, measured):
    """Retain native station representation of an equivalent clearance."""
    return measured if abs(requested-measured) <= 1e-10 else requested


def frozen_hull_record(h, filename):
    """Read a checksum-verified environmental record, not graph geometry."""
    data = (APP_ROOT/'vocabulary/hulls'/h['id']/filename).read_bytes()
    if hashlib.sha256(data).hexdigest() != h['sha256'][filename]:
        raise ValueError('Frozen hull record checksum mismatch: '+h['id']+'/'+filename)
    return json.loads(data)


def allocate(h, r, cargo_mast, *, meta=None):
    if meta is None:
        meta = frozen_hull_record(h, 'profile.json')
    graph = r['house_graph']
    parts = build_resolved_parts(graph)
    old = r['study_equal_holds']
    by = {p['name']: p for p in parts}
    a,b = by['bridge-island']['box'][:2]
    plant = by['aft-machinery']['box'][0]
    fore, rear = partition_hold_banks(old, a, b)
    counts = [len(fore), len(rear)]
    if counts not in ([1,1], [1,2]):
        raise ValueError('Unsupported R20 topology')
    n = r['length_px']
    dims = DEFAULTS | BY_LENGTH.get(n,{}) | BY_LAYOUT.get((n,r['collier_layout_variant']),{})
    internal, machinery = dims['internal'], dims['machinery']
    if cargo_mast:
        if counts[1] == 2:
            internal = max(internal, dims['mast'])
        else:
            machinery = max(machinery, dims['mast'])
    gaps = []
    for u,v in zip(rear,rear[1:]):
        # Express an enlarged working strip about the authored gap centre,
        # retaining the native floating point representation of its edges.
        half = max(0, (internal-(v[0]-u[1]))/2)
        gaps.append(clearance(internal, (v[0]+half)-(u[1]-half)))
    end0 = rear[-1][1]
    end = clearance(plant-machinery, end0-max(0,machinery-(plant-end0)))
    aft = clearance(dims['aft'], rear[0][0]-b)
    result = plan_linked_run(fore[0][0],end,counts,[[],gaps],[(dims['fore'],b-a,aft)])
    dx = result['structures'][0][0]-a
    holds = [[*span,*ref[2:]] for span,ref in zip((h for bank in result['banks'] for h in bank),old)]
    if abs(dx)<1e-10:
        dx = 0
        if np.allclose(holds,old,rtol=0,atol=1e-10):
            holds = old
    if abs(a-meta['profile_x'][3])>1e-7:
        raise ValueError('Island not at notch transition')
    profile = move_profile_transition(meta,3,dx) if dx else meta
    if dx:
        for node in attached_forest(graph['nodes'],['bridge-island']):
            p = node['part']
            if 'box' in p: p['box'][:2] = [v+dx for v in p['box'][:2]]
            elif 'cylinder' in p: p['cylinder'][0] += dx
            else: raise ValueError('Unsupported island shape')
            if 'poly' in p: p['poly'] = [[x+dx,y] for x,y in p['poly']]
            if 'sweep' in p:
                v = np.asarray(p['sweep']); v[...,0] += dx; p['sweep'] = v.tolist()
            if 'r13_stair' in p: p['r13_stair'][:2] = [x+dx for x in p['r13_stair'][:2]]
            for key in ('r11_stair','r12_stair'):
                if key in p: p[key][0] += dx
        r['collier_layout']['bridge_fraction'] += dx/n
        graph['layout']['bridge_fraction'] = r['collier_layout']['bridge_fraction']
    knots = np.c_[profile['profile_x'],profile['profile_z']].tolist()
    for node in graph['nodes']:
        if 'collier_profile' in node['part']: node['part']['collier_profile'] = knots
    graph['hull_profile'] = dict(kind='deck-transition',index=3,owner='bridge-island',edge=0)
    parts = build_resolved_parts(graph)
    reservation = equal_bank_reservation(parts, holds, island='bridge-island', machinery='aft-machinery')
    if cargo_mast:
        between = counts[1]==2
        mast = (holds[1][1]+holds[2][0])/2 if between else (holds[-1][1]+plant)/2
        reservation['cargo_mast'] = dict(reference_x=mast,between_holds=between,owner='aft-machinery')
        r['r23_cargo_x'] = mast
    graph['equal_hold_reservation'] = reservation
    r['study_equal_holds'] = holds
    r['preview_parts'] = parts
    if dx or holds != old:
        zones = [[bank['holds'][0][0],bank['holds'][-1][1],len(bank['holds'])] for bank in reservation['banks']]
        r['collier_layout']['zones'] = zones
        graph['layout']['zones'] = zones
