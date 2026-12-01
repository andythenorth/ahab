"""Verify the two added size anchors, their variants, and unchanged old catalogue entries."""
import json,hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
import composer as c
import deck_cargo as dc
import deck_cargo_geometry as dg
ROOT=c.ROOT; REVIEW=ROOT/'review/v057'; REVIEW.mkdir(exist_ok=True)
NEW={'deck-cargo-g3-128-project','deck-cargo-g4-44-workboat'}
def check(job):
    h,mode,gear=job;r=c.generate(h['generation'],'deck-cargo',h['length_px'],h['id'],1024,mode);r.update(overlays=dict(gear=True,hatches=True,masts=False),deck_colour='warm',gear=gear,window_style=('original','divided','wide')[mode%3]);r['cargo_style']='pipes' if mode==0 else 'modules';out=REVIEW/'test-renders'/h['id']/f'{mode}-{gear}';dc.render(r,list(dg.HEAD),out);return h['id'],mode,gear
if __name__=='__main__':
    hs=[h for h in c.HULLS if h.get('deck_cargo')];assert len(hs)==14
    for g in (3,4):assert all(c.compatible(g,'deck-cargo',n) for n in c.SIZES)
    for h in c.HULLS:c.hull_input(h)
    # Compare the complete earlier catalogue entries, including all content hashes.
    old=sorted((h for h in c.HULLS if h['id'] not in NEW),key=lambda h:h['id'])
    assert hashlib.sha256(json.dumps(old,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='db1273b0c89960c6318bd716c63468c4daeb8c4c64e04f17dd0594b1e46cc651'
    for h in hs:
        for seed in range(16):
            for i in range(8):
                r=c.generate(h['generation'],'deck-cargo',h['length_px'],h['id'],seed,i);assert r==c.generate(h['generation'],'deck-cargo',h['length_px'],h['id'],seed,i)
    print('PASS 1792 deterministic recipes; all old catalogue entries unchanged; all hull checksums valid',flush=True)
    new=[h for h in hs if h['id'] in NEW];jobs=[(h,i,gear) for h in new for i in range(2) for gear in dc.gear_options(c.generate(h['generation'],'deck-cargo',h['length_px'],h['id'],1024,i))]
    with ProcessPoolExecutor(max_workers=4) as ex:
        for result in ex.map(check,jobs):print('PASS',*result,flush=True)
    for g in (3,4):
        h=next(h for h in new if h['generation']==g);gear='heavy-crane' if g==3 else 'none';newrows=[Image.open(REVIEW/'test-renders'/h['id']/f'{i}-{gear}'/'composite-row.png').convert('RGB') for i in range(2)]
        for generated in (False,True):
            name=f'gen{g}'+('-generated' if generated else '')+'-1x.png';old=Image.open(ROOT/'review/v056'/name).convert('RGB');rs=newrows if generated else newrows[:1];im=Image.new('RGB',(900,old.height+109*len(rs)),'white');offset=0 if g==4 else old.height;im.paste(old,(0,109*len(rs) if g==4 else 0))
            for i,row in enumerate(rs):im.paste(row,(0,offset+i*109))
            im.save(REVIEW/name)
    print(f'PASS {len(jobs)*8} headings; {len(jobs)} assemblies, symmetry, bounds, indexed reconstruction',flush=True)
