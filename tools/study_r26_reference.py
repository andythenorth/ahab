"""Reproduce the experimental R26 extraction against an untouched 0.8.05 tree.

python -m tools.study_r26_reference --stock /path/to/stock/ahab --output runs/r26-reference
All pictures are native Ahab meshes, owned-surface finishing and equipment layers.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

# One sample for every hull layout and enclosure/material class. These are
# existing recipe selections, not new production presets.
CASES = [
    ('80-r20-e',0),('80-r20-e',2),('80-r20-b',0),
    ('96-r20-e',0),('96-r20-e',2),('96-r20-a',0),
    ('112-r20-a',0),('112-r20-a',1),('112-r20-a',2),('112-r20-e',0),
    ('128-r20-a',0),('128-r20-a',1),('128-r20-a',3),
]


def recipe(case):
    from src.composer import generate,HULLS
    suffix,ordinal=case
    hull=next(h for h in HULLS if h['id']=='collier-g2-'+suffix)
    return hull,generate(2,'bulker',hull['length_px'],hull['id'],42,ordinal,1)


def render_ship(args):
    from PIL import Image
    from src.composer import hull_input
    from src.render_variants import task
    from src.hull import HEADING_DEGREES
    i,case,phase,output=args
    h,r=recipe(case)
    if phase=='candidate':
        from src.house_design.resolved import recipe_graph_parts
        # The normal generation path must select the experimental component.
        assert any('reference_wheelhouse' in p for p in recipe_graph_parts(r))
    s,idx=hull_input(h)
    d=Path(output)/phase/str(i);d.mkdir(parents=True,exist_ok=True)
    result=task((s,idx,[r],list(HEADING_DEGREES),d));records={}
    for v in result['records']:
        f=d/v['pixel_hint_applied']
        with Image.open(f) as im:
            records[v['heading']]=dict(pixels=hashlib.sha256(im.tobytes()).hexdigest(),palette=hashlib.sha256(bytes(im.getpalette())).hexdigest(),size=list(im.size),file=str(f.relative_to(output)))
    return dict(case=i,hull=h['id'],ordinal=case[1],label=r['reviewed_arrangement'],results=records)


def phase(phase,output,jobs):
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        data=list(pool.map(render_ship,[(i,c,phase,str(output)) for i,c in enumerate(CASES)]))
    (output/(phase+'.json')).write_text(json.dumps(data,indent=2))


def isolated(output):
    import numpy as np
    from dataclasses import asdict
    from PIL import Image,ImageDraw
    from src import deck_gear
    from src.composition import specimens
    from src.house_design import collier_reference_adapter as adapter
    from src.composition.laboratory import save
    from src.render_variants import mesh
    from src.hull import HEADING_DEGREES
    # Six enclosure shapes, plus two timber/steel contrasts. Duplicate
    # supporting arrangements are represented in integrated comparisons only.
    selected_indices=(0,1,3,4,6,7,10,11)
    rows=[];d=output/'isolated';d.mkdir(parents=True,exist_ok=True)
    for i in selected_indices:
        _,r=recipe(CASES[i]);definition=adapter.from_recipe(r);p=definition.instantiate((0,0,0));eq=definition.equipment(p)
        rows.append(dict(case=i,definition=asdict(definition),part=p,equipment=eq))
        for heading in HEADING_DEGREES:
            hit=specimens.trace_scene([p],heading,centre=specimens.bounds([p]+eq['gear_solids']+eq['mast_solids']).reshape(3,2).mean(axis=1))
            a=np.zeros(hit.ids.shape,np.uint8);w=np.zeros_like(hit.visible)
            definition.paint_roof(a,hit.visible&(hit.normals[...,2]>.88),hit.world,p)
            definition.paint_walls(a,w,part=p,visible=hit.visible,normals=hit.normals,world=hit.world,heading=heading)
            assert np.all(a[hit.visible]!=0) and not a[~hit.visible].any()
            layers=deck_gear.draw(eq,a,hit.depth,hit.transform,hit.tracer,mesh,1,hit.origins,hit.cam,hit.right,hit.up,hit.centre,hit.rot)
            final=a.copy()
            for layer in layers:final[layer!=0]=layer[layer!=0]
            save(final,f'{i}-{heading}',dest=d,crop=False)
            np.savez_compressed(d/f'{i}-{heading}-evidence.npz',ids=hit.ids,normals=hit.normals,world=hit.world,windows=w,house=a,gear=layers[1],mast=layers[2])
    (output/'resolved-components.json').write_text(json.dumps(rows,indent=2))
    # Compact atlas at native integer magnification. No artwork generated here.
    atlas=Image.new('RGB',(800,180*4+40),(234,233,229));draw=ImageDraw.Draw(atlas)
    draw.text((12,12),'R26 reference enclosures and roof fittings | native Ahab rasters, 5x',fill=(28,28,28))
    for j,row in enumerate(rows):
        x=(j%2)*400;y=40+(j//2)*180;definition=row['definition']
        draw.text((x+12,y+5),definition['geometry']+' / '+definition['material'].split('.')[-1],fill=(28,28,28))
        for k,heading in enumerate(('SW','E')):
            with Image.open(d/f"{row['case']}-{heading}.png") as im:
                im=im.convert('RGBA');im=im.crop(im.getbbox());im=im.resize((im.width*5,im.height*5),Image.Resampling.NEAREST)
                atlas.paste(im,(x+15+k*190+(180-im.width)//2,y+28),im)
            draw.text((x+85+k*190,y+160),heading,fill=(28,28,28))
    atlas.save(output/'isolated-atlas.png')


def compare(output):
    a=json.loads((output/'stock.json').read_text());b=json.loads((output/'candidate.json').read_text());rows=[]
    for before,after in zip(a,b,strict=True):
        for hd,p in before['results'].items():
            q=after['results'][hd]
            rows.append(dict(case=before['case'],heading=hd,identical=all(p[k]==q[k] for k in ('pixels','palette','size')),stock=p,candidate=q))
    (output/'comparison.json').write_text(json.dumps(rows,indent=2))
    print(f"{sum(r['identical'] for r in rows)}/{len(rows)} indexed rasters and palettes identical")
    if not all(r['identical'] for r in rows):raise SystemExit(1)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stock',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--jobs',type=int,default=4);p.add_argument('--phase',choices=('stock','candidate','isolated'));a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    if a.phase=='isolated':isolated(out);return
    if a.phase:phase(a.phase,out,a.jobs);return
    if a.stock is None:p.error('--stock is required for the before/after proof')
    stock=a.stock.resolve();source=Path(__file__).resolve();root=source.parent.parent
    for label,repo in (('stock',stock),('candidate',root)):
        env=dict(os.environ,PYTHONPATH=str(repo),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
        subprocess.run([sys.executable,str(source),'--phase',label,'--output',str(out),'--jobs',str(a.jobs)],cwd=repo,env=env,check=True)
    compare(out);isolated(out)

if __name__=='__main__':main()
