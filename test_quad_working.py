"""0.5.3 working-quad recipe clearance, canonical symmetry, and native sprite review."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import copy,json
import numpy as np
from PIL import Image,ImageDraw
import composer as c
import hovercraft as hc
from test_symmetry import vertex_mirror
OUT=Path(__file__).resolve().parent/'review/v055-quad-regression'

def check_geometry(r):
    body,fans,cargo=hc.build_parts(r)
    meshes=[hc.hb.compile_faces(fs) for fs in (body,fans,cargo) if fs]
    for m in meshes:assert vertex_mirror(m.vertices,0)
    fan=meshes[1]; boxes=[]
    for i in range(4):
        ids=[j+1 for j,n in enumerate(fan.component_names) if n.startswith(f'fan{i}-')]
        v=fan.vertices[np.isin(fan.component_ids,ids)].reshape(-1,3)*hc.hb.S
        boxes.append((v.min(0),v.max(0)))
    for m in [meshes[0]]+meshes[2:]:
        for i,n in enumerate(m.component_names,1):
            v=m.vertices[m.component_ids==i].reshape(-1,3)*hc.hb.S
            a,b=v.min(0),v.max(0)
            for lo,hi in boxes:assert np.any(b[:2]<=lo[:2]) or np.any(a[:2]>=hi[:2]),(r['label'],n,a,b,lo,hi)

def render(r):
    r['overlays']={'hatches':True,'gear':False,'masts':False}
    check_geometry(r)
    return r,hc.render(r,list(hc.hb.HEAD),OUT/r['id'])

def main():
    counts=Counter();examples={}
    for h in c.HULLS:
        if not h.get('hover'):continue
        for f in h['families']:
            for seed in range(32):
                for i in range(6):
                    r=c.generate(3,f,h['length_px'],h['id'],seed,i)
                    hc.validate_symmetry(r);hc.validate_working_quad(r)
                    assert r==c.generate(3,f,h['length_px'],h['id'],seed,i)
                    counts['recipes']+=1
                    if r['fans']!=4 or f=='hover-pax':continue
                    counts['working quad recipes']+=1
                    k=f,r['L'],r['architecture']
                    if k not in examples or r['B']>examples[k]['B']:examples[k]=r
    assert len(examples)==21, sorted(examples)
    for i,r in enumerate(examples.values()):
        r['id']=f"g3-{r['family']}-{r['L']}-quad-{i:02d}"
    r=copy.deepcopy(next(iter(examples.values())))
    r['assembly'][0][1]=.35;r['assembly'][0][2]=.5;r['assembly'][0][4]=.95
    try:hc.validate_working_quad(r)
    except ValueError:counts['negative clearance tests']+=1
    else:raise AssertionError('Intersecting cabin accepted')
    OUT.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(render,[examples[k] for k in sorted(examples)]))
    for f in ('hover-utility','hover-freight'):
        rows=[(r,Image.open(v['rows']['composite']).convert('RGB')) for r,v in results if r['family']==f]
        im=Image.new('RGB',(max(x.width for _,x in rows)+190,len(rows)*114),'white');d=ImageDraw.Draw(im)
        for j,(r,x) in enumerate(rows):
            d.text((5,j*114+18),f"{r['L']} px / {r['B']} beam",fill='black');d.text((5,j*114+34),r['architecture'],fill='black');d.text((5,j*114+50),r['primitive_ids']['propulsion'],fill='black');im.paste(x,(190,j*114))
        im.save(OUT/(f+'-quad-1x.png'))
    counts['compiled assemblies']=len(results);counts['heading renders']=sum(len(v['records']) for _,v in results)
    (OUT/'verification.json').write_text(json.dumps({'counts':dict(counts),'candidates':[{'recipe':r,'records':v['records']} for r,v in results]},indent=2))
    print(dict(counts),flush=True)
if __name__=='__main__':main()
