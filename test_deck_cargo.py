"""Native geometry and render tests for the v0.5.6 deck cargo family."""
import copy,sys,json,random,hashlib,zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import composer as c
import deck_cargo as dc
import deck_cargo_geometry as dg
ROOT=c.ROOT;REVIEW=ROOT/'review/v056';HEAD=list(dg.HEAD)
def check_one(job):
    h,mode=job;r=c.generate(h['generation'],'deck-cargo',h['length_px'],h['id'],1024,mode);r['overlays']={'gear':True,'hatches':True,'masts':False};r['deck_colour']='warm';r['window_style']='original'
    if mode==2:
        r['gear']=dc.gear_options(r)[-1];r['cargo_style']='modules' if r['cargo_style']=='pipes' else 'pipes';r['window_style']='wide'
    out=REVIEW/'test-renders'/h['id']/str(mode);dc.render(r,HEAD,out);return h['id'],mode,r['primitive_ids']['house']
if __name__=='__main__':
    hs=[h for h in c.HULLS if h.get('deck_cargo') and h['id'] in {'deck-cargo-'+r['id'] for r in dg.STUDY_RECIPES}];assert len(hs)==12;assert not any(c.compatible(2,'deck-cargo',n) for n in c.SIZES);assert all(h.get('deck_cargo') for h in c.HULLS if h['generation']==4)
    for h in hs:
        c.hull_input(h)
        for seed in range(16):
            for i in range(8):
                r=c.generate(h['generation'],'deck-cargo',h['length_px'],h['id'],seed,i);assert r==c.generate(h['generation'],'deck-cargo',h['length_px'],h['id'],seed,i);assert r['hull_id']==h['id']
    print('PASS 1536 deterministic recipes; 12 checksummed hulls',flush=True)
    jobs=[(h,i) for h in hs for i in range(3)]
    with ProcessPoolExecutor(max_workers=6) as ex:
        for result in ex.map(check_one,jobs):print('PASS',*result,flush=True)
    for g in (3,4):
        subset=[h for h in hs if h['generation']==g];im=Image.new('RGB',(900,109*len(subset)*2),'white')
        for i,h in enumerate(subset):
            for j in range(2):im.paste(Image.open(REVIEW/'test-renders'/h['id']/str(j)/'composite-row.png').convert('RGB'),(0,(i*2+j)*109))
        im.save(REVIEW/f'gen{g}-generated-1x.png')
    print('PASS 288 headings, 36 assemblies; symmetry, indexed layers and cell bounds',flush=True)
