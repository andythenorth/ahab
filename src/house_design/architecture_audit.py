"""Inspect declared architectural support edges against actual native parts.

Diagnostic only: no invented universal coverage threshold, no inferred graph
for families without one, and no replacement of family-specific assertions.
"""
from collections import Counter
from .graph import part_name
from .support_geometry import end_surface, plan_contact, coplanar_contact
from .support_graph import support_parents
from ..component_geometry import sweep_bounds
import numpy as np


def inspect_support(graph, parts, *, hull_decks=(), hull_envelope=None):
    if not graph or graph.get('kind') not in ('resolved-house', 'parametric-house') or graph.get('version') != 1:
        return {'status': 'unchecked', 'reason': 'No supported version 1 house graph', 'edges': []}
    parametric = graph['kind'] == 'parametric-house'
    # Index by graph identity so declared parents and union members remain valid.
    names = {n['id']: part_name(n) if parametric else n['id'] for n in graph['nodes']}
    owners = Counter(names.values())
    counts = Counter(p['name'] for p in parts)
    rendered = {p['name']: p for p in parts if counts[p['name']] == 1}
    by = {node: rendered[key] for node, key in names.items()
          if key in rendered and owners[key] == 1}
    # Extra rendered parts can still be physical contact candidates.
    by.update({k:v for k,v in rendered.items() if k not in owners and k not in names})
    declared = {tuple(e) for e in graph.get('layout', {}).get('support', [])}
    roofs = {name: end_surface(part, roof=True) for name, part in by.items()}
    rows = []
    for node in graph['nodes']:
        name, parent = node['id'], node['on']
        row = dict(component=name, parent=parent,
                   edge_in_layout=(parent, name) in declared)
        if parametric:
            row['rendered_name'] = names[name]
        child = by.get(name)
        if child is None:
            row.update(status='unchecked', reason='Missing or ambiguous rendered child')
        elif parent == 'hull':
            base = end_surface(child, roof=False)
            evidence = []
            if base is not None:
                for plane in hull_decks:
                    c = plan_contact(plane.plan, plane.level, base.plan, base.level)
                    if c.coverage > 1e-10:
                        evidence.append(dict(level=plane.level, coverage=c.coverage, vertical_offset=c.offset, provenance=plane.provenance))
            row.update(status='unchecked', reason='Complete hull support not established')
            row['deck_evidence'] = ('unsupported-base' if base is None else
                                    'no-labelled-plane' if not hull_decks else
                                    'no-overlap' if not evidence else
                                    'multiple-levels' if len(evidence) > 1 else
                                    'full-footprint' if evidence[0]['coverage'] >= 1-1e-9 else
                                    'partial-footprint')
            for hit in evidence:
                dz = hit['vertical_offset']
                hit['relation'] = 'above' if dz > 1e-7 else 'below' if dz < -1e-7 else 'flush'
            if evidence:
                row['explicit_deck_planes'] = evidence
                flush = [hit for hit in evidence if hit['relation']=='flush']
                row['plan_contact_evidence'] = (
                    'multiple-elevations' if len(evidence)>1 else
                    'full-flush-footprint' if flush and flush[0]['coverage']>=1-1e-9 else
                    'partial-flush-footprint' if flush else
                    'base-above-plane' if evidence[0]['relation']=='above' else
                    'base-below-plane')
                # No inference of intended penetration or overhang from a
                # signed offset or incomplete footprint alone.
            else:
                row['plan_contact_evidence'] = 'unchecked'
            if hull_envelope is not None and base is not None:
                row['hull_surface_samples']=hull_envelope.measure(base)
        elif parent not in by:
            row.update(status='unchecked', reason='Missing or ambiguous rendered parent')
        elif (graph.get('family') == 'barge' and name == 'cargo-boom'
              and parent == 'foremast' and 'sweep' in child):
            # A root vertex strictly inside the plain mast proves intersection.
            # Absence of such a vertex cannot prove separation.
            mast = by[parent]
            row.update(status='unchecked', reason='Lateral intersection unconfirmed')
            if ('box' in mast and not mast.get('ch') and 'poly' not in mast
                    and 'sweep' not in mast and 'cylinder' not in mast):
                limits = np.asarray(mast['box']).reshape(3, 2)
                root = np.asarray(child['sweep'][0])
                inside = ((root > limits[:, 0]) & (root < limits[:, 1])).all(axis=1)
                row['root_vertices_inside'] = int(inside.sum())
                if inside.any():
                    row.pop('reason')
                    row.update(status='measured', relation='lateral-intersection')
        else:
            roof, base = roofs[parent], end_surface(child, roof=False)
            if roof is None or base is None:
                row.update(status='unchecked', reason='No supported horizontal end-face pair')
            else:
                c = plan_contact(roof.plan, roof.level, base.plan, base.level)
                row.update(status='measured', coverage=float(c.coverage), vertical_offset=float(c.offset))
                if c.coverage < 1-1e-9:
                    candidates, union = coplanar_contact({k:v for k,v in roofs.items() if k != name}, base, level=roof.level)
                    if union.coverage > c.coverage+1e-9:
                        row.update(coplanar_candidates=list(candidates), coplanar_union_coverage=union.coverage)
        parents = support_parents(node)
        if len(parents) > 1:
            # Declared union is distinct from inferred candidate evidence.
            base = end_surface(child, roof=False) if child is not None else None
            primary = roofs.get(parent)
            group = {p: roofs.get(p) for p in parents}
            report = dict(parents=list(parents), status='unchecked')
            if base is None or primary is None or any(v is None for v in group.values()):
                report['reason'] = 'Missing horizontal support surface'
            elif any(abs(v.level-primary.level) > 1e-7 for v in group.values()):
                report['reason'] = 'Declared supports are not coplanar'
            else:
                matching, union = coplanar_contact(group, base, level=primary.level)
                report.update(status='measured', coverage=union.coverage,
                              vertical_offset=union.offset, contacting_parents=list(matching),
                              individual_coverage={p:plan_contact(v.plan,v.level,base.plan,base.level).coverage for p,v in group.items()})
            row['declared_support_union'] = report
        rows.append(row)
    envelopes = []
    for name, part in by.items():
        if 'box' not in part or 'sweep' not in part:
            continue
        delta = np.asarray(sweep_bounds(part['sweep']))-np.asarray(part['box'])
        envelopes.append(dict(component=name, bounds_offset=delta.tolist(),
                              exact_within_numeric_tolerance=bool(np.max(abs(delta)) <= 1e-7)))
    return {'sweep_envelopes': envelopes, 'status': 'measured' if any(r['status']=='measured' for r in rows) else 'unchecked',
            'unmapped_parts': sorted(set(counts)-{names[k] for k in names if k in by}),
            'edges': rows}


# Fixed identifiers in reviewed Gen 2 composers. These are audit projections,
# not declarations on editable graphs or claims about occupied storey counts.
_STEAM_ROLES = {
    'steam_pax': {'lower-house': 'base', 'upper-saloon': 'saloon', 'aft-saloon': 'saloon'},
    'mail_packet': {'lower-house': 'base', 'aft-lower-house': 'base', 'upper-saloon': 'saloon'},
    'gcv_g2': {'accommodation': 'accommodation'},
    'packet_study': {'accommodation': 'accommodation'},
    'collier_reviewed': {'bridge-island': 'island', 'aft-machinery': 'machinery',
                         'boiler-casing': 'casing'},
    'tanker_g2': {'bridge-island': 'island', 'aft-machinery': 'machinery'},
}


def inspect_roles(recipe):
    """Preserve authored precedence and distinguish candidates from occupied volumes."""
    from .semantics import semantic_report
    report = semantic_report(recipe.get('house_graph'))
    for row in report['components']:
        if recipe.get('generation') == 2 and row['role'] is None:
            for key, mapping in _STEAM_ROLES.items():
                if recipe.get(key) and row['component'] in mapping:
                    row.update(role=mapping[row['component']], source='reviewed-id/' + key)
                    break
        if row['storey_status'] == 'authored':
            review = 'authored'
        elif row['role'] in ('saloon', 'wheelhouse', 'accommodation'):
            review = 'review-occupied-volume'
        elif row['role'] in ('mast', 'vent', 'funnel', 'derrick', 'exhaust', 'lifeboat', 'skylight', 'machinery', 'casing', 'store', 'steering'):
            review = 'equipment'
        elif row['role'] in ('rail', 'bulwark', 'weather-deck', 'foundation', 'saloon-wall', 'structural-post', 'bridge-wing'):
            review = 'non-occupied-structure'
        else:
            review = 'undetermined'
        row['storey_review'] = review
    return report
