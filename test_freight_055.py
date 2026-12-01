"""0.5.5 freight arrangement regression and native review."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import copy,json
import numpy as np
from PIL import Image,ImageDraw
import composer as c
import hovercraft as hc
from test_symmetry import vertex_mirror
OUT=Path(__file__).resolve().parent/'review/v055'
def render(r):
    r['overlays']={'hatches':True,'gear':False,'masts':False}
    meshes=[hc.hb.compile_faces(fs) for fs in hc.build_parts(r) if fs]
    for m in meshes:assert vertex_mirror(m.vertices,0)
    fm=meshes[1];boxes=[]
    for i in range(r['fans']):
        ids=[j+1 for j,n in enumerate(fm.component_names) if n.startswith(f'fan{i}-')]
        v=fm.vertices[np.isin(fm.component_ids,ids)].reshape(-1,3)*hc.hb.S
        boxes.append((v.min(0),v.max(0)))
    for m in [meshes[0]]+meshes[2:]:
        for i,n in enumerate(m.component_names,1):
            v=m.vertices[m.component_ids==i].reshape(-1,3)*hc.hb.S
            a,b=v.min(0),v.max(0)
            for lo,hi in boxes:assert np.any(b[:2]<=lo[:2]) or np.any(a[:2]>=hi[:2]),(r['label'],n,a,b,lo,hi)
    v=hc.render(r,list(hc.hb.HEAD),OUT/r['id'])
    for path in v['rows'].values():
        with Image.open(path) as im:assert im.mode=='P' and im.getpalette()==hc.hb.PAL
    print('PASS render',r['id'],flush=True)
    return r,v

def main():
    counts=Counter();examples={}
    for h in c.HULLS:
        if not h.get('hover'):continue
        for f in h['families']:
            for seed in range(32):
                for i in range(6):
                    r=c.generate(3,f,h['length_px'],h['id'],seed,i)
                    assert r==c.generate(3,f,h['length_px'],h['id'],seed,i)
                    counts['deterministic recipes']+=1
                    if r['architecture'] not in ('side wheelhouses','elevated aft bridge'):continue
                    counts[r['architecture']]+=1
                    k=(r['architecture'],r['L'],bool(r['primitive_ids'].get('side_machinery')))
                    if k not in examples or r['B']>examples[k]['B']:examples[k]=r
    assert len(examples)==10, sorted(examples)
    for k,r in examples.items():r['id']=f"g3-freight-{r['L']}-{r['architecture'].replace(' ','-')}"+('-rooms' if k[2] else '')
    pair=next(r for r in examples.values() if r['architecture']=='side wheelhouses');aft=next(r for r in examples.values() if r['architecture']=='elevated aft bridge')
    bad=copy.deepcopy(pair)
    for p in bad['assembly']:
        if p[0].startswith('pilot'):p[1]+=.35;p[2]+=.35
    bad2=copy.deepcopy(aft);bad2['fans']=4
    bad3=copy.deepcopy(aft);next(p for p in bad3['assembly'] if p[0]=='pilot')[5]+=2
    for r in (bad,bad2,bad3):
        try:hc.validate_freight_revision(r)
        except ValueError:counts['negative tests']+=1
        else:raise AssertionError('Invalid architecture accepted')
    print(dict(counts),flush=True);OUT.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:results=list(pool.map(render,[examples[k] for k in sorted(examples)]))
    for arch in ('side wheelhouses','elevated aft bridge'):
        rows=[(r,Image.open(v['rows']['composite']).convert('RGB')) for r,v in results if r['architecture']==arch]
        im=Image.new('RGB',(max(x.width for _,x in rows)+208,len(rows)*114),'white');d=ImageDraw.Draw(im)
        for j,(r,x) in enumerate(rows):
            y=j*114;d.text((5,y+18),f"{r['L']} px / {r['B']} beam",fill='black');d.text((5,y+34),r['architecture'],fill='black');d.text((5,y+50),r['primitive_ids']['propulsion'],fill='black');d.text((5,y+66),r['primitive_ids'].get('side_machinery',r['primitive_ids'].get('machinery_deck','no side rooms')),fill='black');im.paste(x,(208,y))
        im.save(OUT/(arch.replace(' ','-')+'-1x.png'))
    counts['compiled assemblies']=len(results);counts['heading renders']=sum(len(v['records']) for _,v in results)
    (OUT/'verification.json').write_text(json.dumps({'counts':dict(counts),'candidates':[{'recipe':r,'records':v['records']} for r,v in results]},indent=2));print(dict(counts),flush=True)
if __name__=='__main__':main()
