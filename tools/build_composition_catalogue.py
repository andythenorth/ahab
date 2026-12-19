"""Regenerate retained reference PNGs through genuine Ahab operations."""
import argparse
import json
import numpy as np
from PIL import Image
from src.composition import materials, decals, components, specimens, mesh_geometry
from src.composition.laboratory import material_examples, decal_examples, component_examples, specimen_examples, mesh_examples, save, DEST, preview_environment
from src.paths import APP_ROOT
from src.render_variants import task

def production_examples(dest):
    from src.composer import generate, HULLS, hull_input
    from ui.__main__ import overlay_options
    root=APP_ROOT/'runs'/'composition-catalogue';root.mkdir(parents=True,exist_ok=True)
    examples={}
    for family, length, hull, seed, ordinal in [('gcv',112,'auto',19,0),('bulker',64,'auto',42,0),
            ('pax',80,'auto',42,0),('mail',80,'auto',42,0),('packet',112,'auto',42,0),('reefer',112,'auto',42,0),('barge',96,'auto',42,0),('bulker',96,'auto',42,4)]:
        key='collier-r23' if family=='bulker' and length==96 else family
        r=overlay_options(generate(2,family,length,hull,seed,ordinal,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
        spec,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        folder=root/key;folder.mkdir(exist_ok=True)
        result=task((spec,idx,[r],['E','SW'],str(folder)))
        examples[key]={'label':f'Gen 2 {family}, {length}px, seed {seed}, ordinal {ordinal}, {r["hull_id"]}' + (f' · {r["r23_mode"]}' if key=='collier-r23' else ''), 'images':[]}
        for record in result['records']:
            p=folder/record.get('pixel_hint_applied',record['file'])
            with Image.open(p) as im:
                image=np.asarray(im).copy()
            examples[key]['images'].append(dict(file=save(image,'application-'+key+'-'+record['heading'],dest=dest),label=record['heading']))
    return examples


def build(dest=DEST, *, applications=True):
    dest.mkdir(parents=True,exist_ok=True)
    previews={}
    for definition in materials.definitions():
        previews[definition.id]=list(material_examples(definition,dest))
    for definition in decals.definitions():
        previews[definition.id]=list(decal_examples(definition,dest))
    for module,fn in ((components,component_examples),(specimens,specimen_examples),(mesh_geometry,mesh_examples)):
        for definition in module.definitions():previews[definition.id]=list(fn(definition,dest))
    manifest=dest/'manifest.json'
    examples=production_examples(dest) if applications else json.loads(manifest.read_text()).get('applications',{}) if manifest.exists() else {}
    (dest/'manifest.json').write_text(json.dumps({'previews':previews,'applications':examples,'environment':preview_environment()},indent=2)+'\n')
    return previews,examples


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--specimens-only',action='store_true');args=parser.parse_args()
    p,a=build(applications=not args.specimens_only)
    print(f'{len(p)} definitions, {sum(map(len,p.values()))} reference PNGs, {len(a)} vessel examples')
