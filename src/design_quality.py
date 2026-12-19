"""Opt-in independent design checks, not a recipe or rendering modifier.

Evidence is scoped to a specific check, not entire precept compliance. A
missing adapter/occluded feature is never a pass. No exception is inferred
from a failed test. Existing mesh and frozen-asset integrity checks remain.
"""
from dataclasses import dataclass, asdict
import numpy as np
from .house_design.aperture_layout import clearance4


@dataclass(frozen=True)
class Finding:
    precept: str
    check: str
    status: str
    detail: str
    component: str = ''
    heading: str = ''
    reason: str = ''
    reference: str = ''


# Only checks implemented in this release are suppressible. Require approval
# or a reviewed exception reference; the caller is responsible for its truth.
CHECKS = {'P007.axis': 'P007', 'P008.bridge_fit': 'P008',
          'P017.window_clearance': 'P017', 'P017.backing': 'P017', 'P017.backing_clearance': 'P017',
          'P007.contact_surface': 'P007', 'P007.contact_darkening': 'P007',
          'P026.chromatic_isolation': 'P026', 'P026.neutral_isolation': 'P026'}
POLICIES = {'P007.axis': ('owner-approval',),
            'P008.bridge_fit': ('owner-approval', 'reviewed-exception'),
            'P017.window_clearance': ('owner-approval',),
            'P017.backing': ('owner-approval',),
            'P017.backing_clearance': ('owner-approval',),
            'P007.contact_surface': ('owner-approval',),
            'P007.contact_darkening': ('owner-approval',),
            'P026.chromatic_isolation': ('owner-approval',),
            'P026.neutral_isolation': ('owner-approval',)}


def _finding(check, status, detail, component='', heading=''):
    return Finding(CHECKS[check], check, status, detail, component, heading)


def _steam_axis_from_faces(faces):
    """Actual steam-working stack geometry: two circular horizontal rings.

    Faces use physical mesh units; centre is derived from unique vertices,
    independent of triangle tessellation. Not used for taper/asymmetric stacks.
    """
    selected = [f.xyz for f in faces if f.part == 'stack']
    if not selected:
        return None
    p = np.unique(np.concatenate(selected), axis=0)
    zs = np.unique(p[:, 2])
    if len(zs) != 2:
        return None
    rings = [p[p[:, 2] == z, :2] for z in zs]
    if min(map(len, rings)) < 3:
        return None
    return float(np.linalg.norm(rings[0].mean(axis=0)-rings[1].mean(axis=0)))


def geometry_findings(recipe, parts=None, steam_faces=None):
    out = []
    if steam_faces is not None:
        delta = _steam_axis_from_faces(steam_faces)
        out.append(_finding('P007.axis', 'unchecked' if delta is None else 'fail' if delta > 1e-7 else 'pass',
                            'No two-ring stack evidence' if delta is None else f'Stack centre displacement {delta:.9g} mesh units', 'stack'))
    elif parts is not None:
        for p in parts:
            name = p.get('name', '')
            if not (name.startswith('funnel') or p.get('house_decals', {}).get('role') == 'stack'):
                continue
            # render_variants.mesh explicitly extrudes cylinders vertically;
            # sweep takes precedence over cylinder if both are present.
            if 'cylinder' in p and 'sweep' not in p and 'box' not in p:
                out.append(_finding('P007.axis', 'pass', 'Vertical cylinder extrusion', name))
            else:
                out.append(_finding('P007.axis', 'unchecked', 'Arbitrary sweep/box: axis needs explicit design evidence', name))
    if not out:
        out.append(_finding('P007.axis', 'unchecked', 'No supported stack representation'))
    return out


def bridge_fit_findings(plan):
    """RoPax fitter reports native dimensions in canonical face-on views.

    A nonzero fit defect is diagnostic, not yet a hard geometry constraint:
    counts can include occlusion. No inference from oblique projections.
    """
    if not plan:
        return [_finding('P008.bridge_fit','unchecked','No supported aperture plan')]
    out=[]
    for face in ('side','front'):
        p=plan.get(face)
        if not p or 'defect' not in p or not p.get('count'):
            out.append(_finding('P008.bridge_fit','unchecked',f'{face}: no fitted group','wheelhouse'))
        else:
            defect=p['defect']
            out.append(_finding('P008.bridge_fit','warn' if defect else 'pass',f'{face}: reported fit defect {defect}','wheelhouse'))
    return out


def navigation_findings(lights=None, windows=None, heading=''):
    """Requires explicit navigation and window masks on the same render layer.

    Tests clipping/edge-adjacency to known windows only. Does not assert
    door clearance, full-vessel pair count, or missing-light eligibility.
    """
    if lights is None or windows is None:
        return [_finding('P017.window_clearance','unchecked','No explicit light/window mask',heading=heading)]
    a,b=np.asarray(lights,dtype=bool),np.asarray(windows,dtype=bool)
    if a.ndim != 2 or a.shape != b.shape:
        raise ValueError('Navigation and window masks must share a 2D canvas')
    if not a.any():
        return [_finding('P017.window_clearance','unchecked','No visible lights on this layer',heading=heading)]
    adjacent=clearance4(b)
    count=int((a&adjacent).sum())
    return [_finding('P017.window_clearance','fail' if count else 'pass',f'{count} light pixels overlap or edge-abut known windows',heading=heading)]



def navigation_evidence(pixels, unoccluded, apertures, locations, *, mount="wall"):
    """Actual painted light/backing positions, not a global colour search.

    locations: (row, col, palette index, list of backing columns). The caller
    supplies same-face ownership through its paint plan; equipment occlusion
    must be removed from unoccluded. Inspect the final indexed sprite.
    """
    forbidden=clearance4(apertures)
    evidence=[]
    for row,col,index,backs in locations:
        visible=bool(unoccluded[row,col] and pixels[row,col]==index)
        actual=[int(c) for c in backs if abs(c-col)==1 and unoccluded[row,c] and pixels[row,c]==1]
        evidence.append(dict(light=[int(row),int(col)],palette=int(index),visible=visible,
                             backing=actual,mount=mount,light_conflict=bool(forbidden[row,col]),
                             backing_conflicts=sum(bool(forbidden[row,c]) for c in actual)))
    return evidence


def navigation_detail_findings(evidence=None, heading=''):
    """Wall/wing lights need both black neighbours; T-mast lights need neither.

    Unknown or occluded evidence stays unchecked. Mount evidence is explicit.
    """
    keys=('P017.window_clearance','P017.backing','P017.backing_clearance')
    visible=[p for p in evidence or [] if p['visible']]
    if not visible:
        return [_finding(key,'unchecked','No visible light with explicit evidence',heading=heading) for key in keys]
    conflicts=sum(p['light_conflict'] for p in visible)
    missing=sum(len(p['backing'])!=2 if p.get('mount','wall')!='mast' else bool(p['backing']) for p in visible)
    double=sum(len(p['backing'])==2 for p in visible)
    backing_conflicts=sum(p['backing_conflicts'] for p in visible)
    return [_finding(keys[0],'fail' if conflicts else 'pass',f'{conflicts} visible lights overlap or edge-abut known apertures',heading=heading),
            _finding(keys[1],'fail' if missing else 'pass',f'{missing} incorrect mount footprints; {double}/{len(visible)} have two dark neighbours',heading=heading),
            _finding(keys[2],'fail' if backing_conflicts else 'unchecked' if all(p.get('mount')=='mast' for p in visible) or missing==len(visible) else 'pass',f'{backing_conflicts} visible backing pixels overlap or edge-abut known apertures',heading=heading)]

def contact_evidence(before, after, hits, normals, protected, palette):
    """Measure actual final contact-pass edits; no inference from palette IDs."""
    change=before!=after
    invalid=change&((hits<=0)|(normals[...,2]<=.9)|protected)
    rgb=np.asarray(palette,dtype=float).reshape(256,3)/255
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    lum=linear@np.array([.2126,.7152,.0722])
    delta=lum[after[change]]-lum[before[change]]
    return dict(changed=int(change.sum()),invalid_surface=int(invalid.sum()),
                lightened=int((delta>1e-8).sum()),darkened=int((delta< -1e-8).sum()))


def contact_findings(evidence=None, heading=''):
    """Absolute checks on visible changes, not proof that shadows exist.

    No visible edits or unsupported rendering route are unchecked. Radius,
    support ownership and shadow completeness still require further evidence.
    """
    if evidence is None or not evidence['changed']:
        reason='No visible contact edits' if evidence is not None else 'No supported contact-pass evidence'
        return [_finding(key,'unchecked',reason,heading=heading)
                for key in ('P007.contact_surface','P007.contact_darkening')]
    invalid=evidence['invalid_surface'];lighter=evidence['lightened'];darker=evidence['darkened']
    return [_finding('P007.contact_surface','fail' if invalid else 'pass',
                     f'{invalid} changed pixels outside unprotected visible horizontal structure faces',heading=heading),
            _finding('P007.contact_darkening','warn' if lighter or not darker else 'pass',
                     f'{darker} darkened, {lighter} lightened of {evidence["changed"]} changed contact pixels',heading=heading)]


def funnel_palette_findings(summary=None, roles=None):
    """Cross-heading isolation with optional explicitly painted material regions."""
    chromatic='P026.chromatic_isolation';neutral='P026.neutral_isolation'
    if not summary or not summary['funnel']:
        return [_finding(k,'unchecked','No visible supported funnel ownership evidence') for k in (chromatic,neutral)]
    shared=summary['shared_chromatic'];grey=summary['shared_neutral']
    if roles is not None:
        bad=roles['body_shared'] or roles['body_outside_reserved'] or roles['reserved_outside_funnel']
        detail=(f"Body outside reserved ramp: {roles['body_outside_reserved']}; shared body: {roles['body_shared']}; "
                f"reserved outside funnel: {roles['reserved_outside_funnel']}; cap/band overlaps: {roles['cap_shared']}/{roles['band_shared']}")
        body_finding=_finding(neutral,'fail' if bad else 'pass' if roles['complete'] else 'unchecked',detail)
    else:
        body_finding=_finding(neutral,'unchecked',f'Observed shared neutral indices: {grey}; cap/body/band roles not separately identified')
    return [_finding(chromatic,'fail' if shared else 'pass' if summary['chromatic'] else 'unchecked',
                     f'Shared chromatic funnel indices across sampled headings: {shared}' if summary['chromatic'] else 'No chromatic funnel pixels'),body_finding]


def report(findings, *, validation='warn', suppress=()):
    """Explicit scoped suppression: [{'check', 'reason', 'reference', 'authorization'}].

    No global persistent allowlist. Suppression is only for failing/warning
    implemented checks, and the unsuppressed status is retained in output.
    """
    if validation not in ('strict','warn','off'):
        raise ValueError('validation must be strict, warn or off')
    exceptions={}
    for item in suppress:
        check=item.get('check')
        if (check not in CHECKS or check in exceptions
                or item.get('authorization') not in POLICIES.get(check, ())
                or not all(isinstance(item.get(k),str) and item[k].strip() for k in ('reason','reference'))):
            raise ValueError('Suppression requires unique implemented check, reason, allowed authorization and reference')
        exceptions[check]=item
    if validation=='off' and exceptions:
        raise ValueError('Do not combine off and check suppressions')
    rows=[]
    if validation!='off':
        for f in findings:
            row=asdict(f)
            if f.status in ('fail','warn') and f.check in exceptions:
                exc=exceptions[f.check];row.update(status='suppressed',original_status=f.status,reason=exc['reason'],reference=exc['reference'],authorization=exc['authorization'])
            rows.append(row)
    return dict(validation=validation,findings=rows,implemented_checks=CHECKS,suppression_policy=POLICIES,
                unchecked_precepts=[f'P{i:03d}' for i in range(1,36) if f'P{i:03d}' not in CHECKS.values()],
                partial_precepts=sorted(set(CHECKS.values())),suppressions=list(exceptions.values()),
                blocked=validation=='strict' and any(r['status']=='fail' for r in rows))
