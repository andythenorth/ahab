"""Offline only: freeze revised study hulls; never invoked by composer."""
import json,hashlib,copy
import fishing as fi
import fishing_geometry as fg
from ui.sheets import write_sheet
ROOT=fi.ROOT;path=ROOT/'vocabulary/hulls/catalog.json';catalog=json.loads(path.read_text());assert not any(h.get('fishing') for h in catalog)
for h in catalog:
    if 'trawler' in h['families']:h['auto_eligible']=False
for r0 in fg.RECIPES:
    r=copy.deepcopy(r0);r['free']-=.9 if r['L']<=64 else .7
    hid=f"fishing-g{r['gen']}-{r['id'].lower()}";p=ROOT/'vocabulary/hulls'/hid;p.mkdir(exist_ok=False)
    spec={'fishing_base':r,'generation':r['gen'],'length_px':r['L'],'beam_px':r['B'],'geometry':'frozen revised fishing hull; level raised bulwark'}
    (p/'spec.json').write_text(json.dumps(spec,indent=2));(p/'headings.json').write_text(json.dumps({d:1 if d in ('NE','SW','NW','SE') else .7675 for d in fg.HEAD},indent=2))
    m=fg.compile_faces(fg.build(r,base_only=True));fi.mesh_save(m,p/'mesh.npz')
    for d in fg.HEAD:
        a,_=fg.paint(r,m,d);fg.save(a,p/(d+'.png'))
    catalog.append(dict(id=hid,generation=r['gen'],length_px=r['L'],status='trial — refined study anchor',description=fi.LABELS[r['id']]+f" / {r['B']} px beam",families=['trawler'],archetype='fishing-'+r['profile'],fishing=True,beam_px=r['B'],sha256={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in p.iterdir() if q.is_file()}))
    write_sheet({d:p/(d+'.png') for d in fg.HEAD},ROOT/'review/v03/hulls'/f'{hid}.png');print(hid,flush=True)
path.write_text(json.dumps(catalog,indent=2));(ROOT/'vocabulary/fishing.json').write_text(json.dumps({'anchors':fg.RECIPES,'alternate_house_plans':fi.ALT,'labels':fi.LABELS,'window_styles':fi.WINDOWS,'material_ramps':fg.RAMPS},indent=2))
