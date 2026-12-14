"""Independent native before/after trawler migration comparison.

Run in either checkout with PYTHONPATH=. and the same script, output folder
separate. Each case renders all canonical headings and exports native layers.
"""
import argparse, hashlib, json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from src.composer import HULLS, generate
from src.render_variants import DIRS
from src.vessels import fishing
from ui.__main__ import overlay_options


def cases():
    # Cover every distinct massing/gear/finish donor outcome, on every eligible
    # frozen hull (including the explicit notch). Include a strength-zero case.
    jobs=[]
    for hull in HULLS:
        if hull['generation']!=2 or 'trawler' not in hull['families'] or hull.get('study_family')!='T136-frozen':continue
        n=hull['length_px'];hid=hull['id'];seen=set()
        jobs.append((n,hid,19,0,0,True))
        for seed in (19,23,91,1024,1,2,3,4):
            for i in range(8):
                r=generate(2,'trawler',n,hid,seed,i,1)
                k=tuple(r[k] for k in ('study_serial','study_massing','study_gear','study_finish'))
                if k not in seen:
                    seen.add(k);jobs.append((n,hid,seed,i,1,True))
        jobs.append((n,hid,23,1,1,False))
    return jobs


def run(job):
    folder,i,case=job;n,hid,seed,ordinal,strength,on=case
    r=overlay_options(generate(2,'trawler',n,hid,seed,ordinal,strength),{'overlays':dict(hatches=on,gear=on,masts=on),'deck_colour':'warm' if on else 'grey'})
    root=Path(folder)/f'{i:03d}';root.mkdir(parents=True,exist_ok=True)
    r['_audit_design']=True
    result=fishing.render(r,DIRS,root)
    hashes={};meshes={}
    for p in sorted(root.glob('*.png')):
        with Image.open(p) as im:hashes[p.name]=hashlib.sha256(im.tobytes()+bytes(im.getpalette())+str(im.info.get('transparency')).encode()).hexdigest()
    for p in sorted(root.glob('*.npz')):
        with np.load(p,allow_pickle=False) as z:meshes[p.name]={k:hashlib.sha256(z[k].tobytes()).hexdigest() for k in z.files}
    return dict(case=case,serial=r['study_serial'],massing=r['study_massing'],gear=r['study_gear'],finish=r['study_finish'],hashes=hashes,meshes=meshes,geometry=result['geometry'])


def compare(a,b,out):
    ra=json.loads((a/'results.json').read_text());rb=json.loads((b/'results.json').read_text());assert len(ra)==len(rb)
    changes=[];images=meshes=0
    for i,(x,y) in enumerate(zip(ra,rb)):
        assert x['case']==y['case'];assert x['hashes'].keys()==y['hashes'].keys();assert x['meshes'].keys()==y['meshes'].keys()
        images+=len(x['hashes']);meshes+=sum(len(v) for v in x['meshes'].values())
        for k,v in x['hashes'].items():
            if v!=y['hashes'][k]:
                with Image.open(a/f'{i:03d}'/k) as p,Image.open(b/f'{i:03d}'/k) as q:diff=int(np.count_nonzero(np.asarray(p)!=np.asarray(q)))
                changes.append(dict(case=i,file=k,pixels=diff))
    mesh_changes=[(i,k,v) for i,(x,y) in enumerate(zip(ra,rb)) for k in x['meshes'] for v in x['meshes'][k] if x['meshes'][k][v]!=y['meshes'][k][v]]
    report=dict(cases=len(ra),headings=len(ra)*8,images=images,mesh_buffers=meshes,changed_images=changes,changed_mesh_buffers=mesh_changes)
    out.mkdir(parents=True,exist_ok=True);(out/'comparison.json').write_text(json.dumps(report,indent=2));print(json.dumps({**report,'changed_images':len(changes),'changed_mesh_buffers':len(mesh_changes)}))
    # One reviewed loaded example per length plus all differing cases.
    chosen=sorted({next(i for i,r in enumerate(rb) if r['case'][0]==n and r['case'][-1]) for n in (44,64,80,96)}|{r['case'] for r in changes})
    sheet=Image.new('RGB',(1460,52+len(chosen)*170),'#e4e7e9');d=ImageDraw.Draw(sheet);d.text((12,10),'Gen 2 trawler | 0.6.97 (left) / graph authority (right) | native SW and S at 3x',fill='#202020')
    for row,i in enumerate(chosen):
        y=44+row*170;r=rb[i];d.text((12,y),f"{r['case'][0]}px  {r['serial']}  {r['massing']}  {r['gear']}  seed {r['case'][2]}:{r['case'][3]}",fill='#202020')
        for j,(folder,heading) in enumerate(((a,'SW'),(a,'S'),(b,'SW'),(b,'S'))):
            with Image.open(folder/f'{i:03d}'/f'{heading}-composite.png') as im:
                im=im.convert('RGBA');im=im.crop(im.getbbox());im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST);sheet.paste(im,(12+j*362,y+24),im)
    sheet.save(out/'review.png')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--compare',nargs=2,type=Path);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    if a.compare:compare(*a.compare,a.out)
    else:
        a.out.mkdir(parents=True,exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(run,[(a.out,i,c) for i,c in enumerate(cases())]))
        (a.out/'results.json').write_text(json.dumps(rows,indent=1));print('cases',len(rows))
