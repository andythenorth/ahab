"""Offline freeze of 0.5.7 size extensions; never overwrite existing hulls."""
import json,hashlib
from pathlib import Path
import deck_cargo as dc
import deck_cargo_geometry as dg
import fishing_geometry as fg
from hovercraft import mesh_save
from ui.sheets import write_sheet
ROOT=dc.ROOT;catalog_path=ROOT/'vocabulary/hulls/catalog.json';catalog=json.loads(catalog_path.read_text());rows=[]
for r in dg.RECIPES[len(dg.STUDY_RECIPES):]:
    hid='deck-cargo-'+r['id'];p=ROOT/'vocabulary/hulls'/hid;p.mkdir();m=dg.compile_faces(dg.hull(r));dg.mirror(m);mesh_save(m,p/'mesh.npz')
    for d in dg.HEAD:
        a,w=dg.paint(r,m,d);fg.save(a,p/(d+'.png'))
    (p/'spec.json').write_text(json.dumps(dict(deck_cargo_base=r,generation=r['gen'],length_px=r['L'],beam_px=r['B'],geometry='frozen deck cargo 0.5.7 size extension'),indent=2))
    (p/'headings.json').write_text(json.dumps({d:1 if d in ('NE','SW','NW','SE') else .7675 for d in dg.HEAD},indent=2))
    catalog.append(dict(id=hid,generation=r['gen'],length_px=r['L'],beam_px=r['B'],families=['deck-cargo'],archetype='deck-cargo-'+r['profile'],deck_cargo=True,status='trial — 0.5.7 size anchor',description=dc.LABELS[r['id']],sha256={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in p.iterdir() if q.is_file()}))
    write_sheet({d:p/(d+'.png') for d in dg.HEAD},ROOT/'review/v03/hulls'/f'{hid}.png')
    rows.append(f'<tr><td>{hid}<br>{dc.LABELS[r["id"]]}<br>0.5.7 size anchor</td><td><img src="/hull-previews/{hid}.png" width="900" height="109" alt="{hid}"></td></tr>')
html=ROOT/'ui/hulls.html';html.write_text(html.read_text().replace('</table>',''.join(rows)+'</table>'));catalog_path.write_text(json.dumps(catalog,indent=2));(ROOT/'vocabulary/deck-cargo.json').write_text(json.dumps(dict(anchors=dg.RECIPES,labels=dc.LABELS,window_styles=dc.WINDOWS,material_ramps=dg.RAMPS,alternate='narrower and shorter helm, contrasting house form',gear_options={r['id']:dc.gear_options(r) for r in dg.RECIPES}),indent=2))
