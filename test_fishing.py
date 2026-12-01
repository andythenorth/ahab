"""Verify frozen hulls, seeded fishing arrangements and native rendered layers."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from PIL import Image,ImageDraw
import composer as c, fishing as fi, fishing_geometry as fg
from test_symmetry import vertex_mirror
OUT=Path(__file__).parent/'review/v054'
def render(r):
    return r,fi.render(r,list(fg.HEAD),OUT/r['id'])
def main():
    counts=Counter();examples=[]
    for h in c.HULLS:
        if not h.get('fishing'):continue
        spec,_=c.hull_input(h);base=fi.mesh_load(spec['_mesh']);assert vertex_mirror(base.vertices,0);counts['frozen hulls']+=1
        g,n=h['generation'],h['length_px']
        for seed in range(16):
            for i in range(4):
                r=c.generate(g,'trawler',n,h['id'],seed,i);assert r==c.generate(g,'trawler',n,h['id'],seed,i);counts['recipes']+=1
                assert r['house'][0]<r['house'][1] and r['work'][1]>r['work'][0]
                if seed==0 and i<2:
                    r.update(id=h['id']+f'-{i}',overlays={'hatches':True,'gear':True,'masts':True});parts=fi.build_parts(r)
                    for fs in parts:
                        if fs:assert vertex_mirror(fg.compile_faces(fs).vertices,0),(r['id'],'asymmetry')
                    counts['assemblies']+=1;examples.append(r)
    for g in (2,3):
        for n in (44,64,80,96):
            for seed in range(8):assert c.generate(g,'trawler',n,'auto',seed,0)['fishing']
    OUT.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as pool:results=list(pool.map(render,examples))
    results.sort(key=lambda x:(x[0]['gen'],x[0]['L'],x[0]['anchor'],x[0]['id']))
    for name,rs in [('fishing',results),('gen2',[x for x in results if x[0]['gen']==2]),('gen3',[x for x in results if x[0]['gen']==3])]:
        sheet=Image.new('RGB',(1110,114*len(rs)),'white');draw=ImageDraw.Draw(sheet)
        for i,(r,v) in enumerate(rs):
            y=i*114;draw.text((5,y+12),f"Gen {r['gen']} / {r['L']} px / {r['B']} beam",fill='black');draw.text((5,y+28),r['architecture'],fill='black');draw.text((5,y+44),r['primitive_ids']['helm']+' / '+r['window_style'],fill='black');sheet.paste(Image.open(v['rows']['composite']).convert('RGB'),(210,y))
        sheet.save(OUT/(name+'-1x.png'))
    counts['heading renders']=sum(len(v['records']) for r,v in results)
    (OUT/'verification.json').write_text(json.dumps(dict(counts=counts,candidates=[dict(recipe=r,records=v['records']) for r,v in results]),indent=2));print(dict(counts),flush=True)
if __name__=='__main__':main()
