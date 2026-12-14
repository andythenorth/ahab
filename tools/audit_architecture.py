"""Offline support evidence from the actual conventional geometry path.

python -m tools.audit_architecture output.json [--seed 19 --count 2]
No aesthetic thresholds, rendering changes or suppression policies.
"""
import argparse
from collections import Counter
import json
from types import SimpleNamespace
import numpy as np
from src.mesh import compile_faces
from src.hull import SCALE, ship_faces
from src.house_design.support_geometry import horizontal_deck_surfaces, reconstructed_deck_surfaces, reconstructed_native_deck_surfaces
from pathlib import Path
from src.composer import HULLS, generate, hull_input
from src.raised_ends import with_raised_ends, normalize_ends
from src.render_variants import design
from src.house_design.architecture_audit import inspect_support, inspect_roles
from ui.__main__ import overlay_options


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path);p.add_argument('--seed',type=int,default=19);p.add_argument('--count',type=int,default=1)
    args=p.parse_args();rows=[]
    if not 1<=args.count<=24:p.error('count must be 1–24')
    for g,f,n in sorted({(h['generation'],f,h['length_px']) for h in HULLS for f in h['families']}):
        for i in range(args.count):
            row=dict(generation=g,family=f,length=n,seed=args.seed,ordinal=i)
            try:
                r=overlay_options(generate(g,f,n,'auto',args.seed,i,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
                row.update(hull=r['hull_id'],architecture=r.get('architecture'))
                if r.get('house_graph',{}).get('coordinate_frame')=='centred-native':
                    from src.mesh import mesh_load
                    from src.house_design.native_house import checked_parts
                    h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h)
                    graph=r['house_graph'];parts=checked_parts(graph)
                    mesh=mesh_load(s['_mesh']);decks=horizontal_deck_surfaces(mesh,SCALE)
                    if not decks:
                        decks=reconstructed_native_deck_surfaces(s,mesh,SCALE)
                    envelope=None
                    if s.get('hull_serial'):
                        # T136 frozen hulls are stored from y=0 to beam;
                        # native working-house graphs are centred on y=0.
                        from dataclasses import replace
                        from shapely.affinity import translate
                        decks=[replace(d,plan=translate(d.plan,yoff=-s['beam']*SCALE/2)) for d in decks]
                        if not decks:
                            from src.house_design.hull_envelope_evidence import HullEnvelope
                            envelope=HullEnvelope.from_mesh(mesh,SCALE,y_offset=-s['beam']*SCALE/2)
                    row['semantics']=inspect_roles(r)
                    row.update(inspect_support(graph,parts,hull_decks=decks,hull_envelope=envelope))
                elif any(r.get(k) for k in ('hover','fishing','deck_cargo','steam_working')):
                    row.update(status='unchecked',reason='Specialised geometry adapter not implemented',edges=[])
                else:
                    h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h)
                    if not s.get('_frozen_freight_hull') and 'raised_ends' in r:
                        s=with_raised_ends(s,normalize_ends(r.get('raised_ends',s.get('raised_ends',()))))
                    if s.get('raised_ends') and not (s.get('_frozen_freight_hull') or s.get('_mail_packet_hull')):
                        s=with_raised_ends(s,s['raised_ends'])
                    derived=None
                    if 'hull_profile' in r.get('house_graph',{}):
                        from src.hull_profile import resolve_profile_attachment, rebuild_deck_profile
                        base=json.loads((Path(s['_hull_dir'])/'profile.json').read_text())
                        derived,r=resolve_profile_attachment(s,r,base)
                    graph=r.get('house_graph')
                    row['semantics']=inspect_roles(r)
                    decks=[]
                    if graph and graph.get('kind') in ('resolved-house', 'parametric-house'):
                        if derived is not None:
                            mesh,surface_ids=rebuild_deck_profile({k:v for k,v in s.items() if not k.startswith('_')},derived)
                            decks=horizontal_deck_surfaces(mesh,SCALE,surface_ids=surface_ids,provenance='derived-profile')
                        elif '_mesh' in s:
                            with np.load(s['_mesh'],allow_pickle=False) as stored:
                                mesh=SimpleNamespace(**dict(stored))
                            if s.get('_collier_reviewed_hull') and 'surface_ids.npy' in h['sha256']:
                                surface_ids=np.load(Path(s['_hull_dir'])/'surface_ids.npy',allow_pickle=False)
                                decks=horizontal_deck_surfaces(mesh,SCALE,surface_ids=surface_ids,provenance='checksummed-frozen-surface-ids')
                            else:
                                decks=horizontal_deck_surfaces(mesh,SCALE)
                                if not decks:
                                    decks=reconstructed_deck_surfaces(s,mesh,SCALE)
                        else:
                            mesh=compile_faces(ship_faces(s))
                            decks=reconstructed_deck_surfaces(s,mesh,SCALE)
                    row.update(inspect_support(graph,design(s,r),hull_decks=decks))
            except Exception as e:
                row.update(status='error',reason=f'{type(e).__name__}: {e}',edges=[])
            rows.append(row)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(rows,indent=1)+'\n')
    print('Cases',dict(Counter(r['status'] for r in rows)),'edges',dict(Counter(e['status'] for r in rows for e in r['edges'])))
    return int(any(r['status']=='error' for r in rows))

if __name__=='__main__':raise SystemExit(main())
