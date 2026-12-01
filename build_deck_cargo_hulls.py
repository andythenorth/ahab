"""Offline import of exact study v2 hull meshes and indexed base sprites."""
import sys,json,hashlib,shutil
from pathlib import Path
import deck_cargo as dc
import deck_cargo_geometry as dg
ROOT=dc.ROOT;source=Path(sys.argv[1]);catalog_path=ROOT/'vocabulary/hulls/catalog.json';catalog=json.loads(catalog_path.read_text());assert not any(h.get('deck_cargo') for h in catalog)
html=ROOT/'ui/hulls.html';rows=[]
for r in dg.STUDY_RECIPES:
    hid='deck-cargo-'+r['id'];p=ROOT/'vocabulary/hulls'/hid;p.mkdir();src=source/r['id'];assert json.loads((src/'recipe.json').read_text())==json.loads(json.dumps(r))
    shutil.copyfile(src/'base-mesh.npz',p/'mesh.npz')
    for d in dg.HEAD:shutil.copyfile(src/(d+'-base.png'),p/(d+'.png'))
    (p/'spec.json').write_text(json.dumps(dict(deck_cargo_base=r,generation=r['gen'],length_px=r['L'],beam_px=r['B'],geometry='frozen deck cargo study v2'),indent=2));(p/'headings.json').write_text(json.dumps({d:1 if d in ('NE','SW','NW','SE') else .7675 for d in dg.HEAD},indent=2))
    catalog.append(dict(id=hid,generation=r['gen'],length_px=r['L'],beam_px=r['B'],families=['deck-cargo'],archetype='deck-cargo-'+r['profile'],deck_cargo=True,status='trial — study v2 anchor',description=dc.LABELS[r['id']],sha256={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in p.iterdir() if q.is_file()}))
    shutil.copyfile(src/'base-row.png',ROOT/'review/v03/hulls'/f'{hid}.png');rows.append(f'<tr><td>{hid}<br>{dc.LABELS[r["id"]]}<br>Study v2 anchor</td><td><img src="/hull-previews/{hid}.png" width="900" height="109" alt="{hid}"></td></tr>')
html.write_text(html.read_text().replace('</table>',''.join(rows)+'</table>'));catalog_path.write_text(json.dumps(catalog,indent=2));(ROOT/'vocabulary/deck-cargo.json').write_text(json.dumps(dict(anchors=dg.STUDY_RECIPES,labels={r['id']:dc.LABELS[r['id']] for r in dg.STUDY_RECIPES},window_styles=dc.WINDOWS,material_ramps=dg.RAMPS,alternate='narrower and shorter helm, contrasting house form',gear_options={r['id']:dc.gear_options(r) for r in dg.STUDY_RECIPES}),indent=2))
