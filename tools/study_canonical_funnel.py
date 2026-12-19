"""Compare actual native Ahab funnel treatments; python -m tools.study_canonical_funnel OUT."""
import argparse,json,hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace
import numpy as np
from PIL import Image,ImageDraw
from src.composer import generate
from src.composition import materials,specimens
from src.house_design import structure_shader as shader
from src.house_design.material_profiles import FUNNEL_LIVERY
from src.hull import DIRECTIONS
from src.palette import load_palette
from tools.verify_funnel_livery import go
from ui.__main__ import overlay_options

CASES=((2,'bulker',80,42,0),(2,'bulker',128,42,1),(2,'gcv',112,19,0),(2,'packet',112,42,0),(2,'reefer',112,42,0),(2,'tanker',96,42,0),(2,'mail',80,42,0),(2,'pax',80,42,0),(3,'gcv',112,42,0),(3,'roro',96,42,0),(3,'ropax',96,42,0),(4,'gcv',112,42,0),(2,'trawler',96,19,0),(2,'deck-cargo',64,19,0),(3,'trawler',80,19,0),(4,'deck-cargo',128,19,0))
PAL=load_palette()
def sha(p):return hashlib.sha256(p.tobytes()).hexdigest()
def save(p,path):
    path.parent.mkdir(parents=True,exist_ok=True);im=Image.fromarray(p,'P');im.putpalette(PAL);im.save(path,transparency=0)
def compare(args):
    case,dest=args;g,f,n,seed,i=case;key=f'g{g}-{f}-{n}-{seed}-{i}'
    r=overlay_options(generate(g,f,n,'auto',seed,i,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
    with TemporaryDirectory() as tmp:
        old=go(r,Path(tmp)/'reviewed',False);new=go(dict(r,funnel_material='funnel.painted-steel'),Path(tmp)/'canonical',False)
    rows={}
    for hd in old:
        b,a,m=old[hd];nb,na,nm=new[hd];changed=a!=na
        rows[hd]=dict(reviewed=sha(a),canonical=sha(na),changed=int(changed.sum()),changed_outside=int((changed&~m).sum()),base_changed_outside=int(((b!=nb)&~m).sum()),silhouette=int(((a!=0)!=(na!=0)).sum()),owner_delta=int((m!=nm).sum()),reserved_outside=int((np.isin(na,FUNNEL_LIVERY)&~nm).sum()))
        if hd in ('E','SW'):
            save(a,dest/key/f'{hd}-reviewed.png');save(na,dest/key/f'{hd}-canonical.png')
    return dict(id=key,case=case,rows=rows,shader=r.get('structure_shader'))
def atlas(root,labels,variants,path,scale=4,w=160,h=108):
    left=160;im=Image.new('RGB',(left+len(variants)*2*w,36+len(labels)*h),(235,235,235));d=ImageDraw.Draw(im);d.text((8,7),f'Ahab native indexed rasters | {scale}x',fill='black')
    for j,variant in enumerate(variants):
        for k,hd in enumerate(('E','SW')):d.text((left+(j*2+k)*w+6,23),variant+' / '+hd,fill='black')
    for i,label in enumerate(labels):
        y=36+i*h;d.line((0,y,im.width,y),fill='#aaaaaa');d.text((8,y+8),label,fill='black')
        for j,variant in enumerate(variants):
            for k,hd in enumerate(('E','SW')):
                with Image.open(root/label/f'{hd}-{variant}.png') as p:
                    p=p.convert('RGBA');p=p.crop(p.getbbox());p=p.resize((p.width*scale,p.height*scale),Image.Resampling.NEAREST);im.paste(p,(left+(j*2+k)*w+(w-p.width)//2,y+(h-p.height)//2),p)
    im.save(path)
def specimen_study(dest):
    rows=[];labels=[]
    for radius,height in ((1.5,5.),(2.5,10.),(3.5,13.)):
        part=specimens.get('specimen.funnel').scene()[0];x,y,z,_,_=part['cylinder'];part=dict(part,cylinder=[x,y,z,radius,height])
        for banded in (False,True):
            label=f'{2*radius:g}x{height:g} '+('banded' if banded else 'plain');labels.append(label)
            for hd in DIRECTIONS:
                hits=specimens.trace_scene([part],hd);profile=shader.MATERIALS['generic']
                if banded:profile=replace(profile,stripe=(7,8,10,9))
                args=(hits.visible,hits.normals,hits.world[...,2],part['cylinder'],hd);variants={}
                for ident,fn in [('r124',shader.funnel),('r21',shader.rounded_funnel),('canonical',None)]:
                    p=np.zeros(hits.ids.shape,np.uint8);roles=p.copy()
                    if fn:fn(p,*args,profile,roles=roles)
                    else:materials.get('funnel.painted-steel').apply(p,hits.visible,normals=hits.normals,height=hits.world[...,2],cylinder=part['cylinder'],heading=hd,stripe=profile.stripe,roles=roles)
                    assert not np.any(np.isin(p,FUNNEL_LIVERY)&~(roles==1)&~(roles==3));assert np.array_equal(p!=0,hits.visible)
                    variants[ident]=dict(hash=sha(p),body=int((roles==1).sum()),cap=int((roles==2).sum()),band=int((roles==3).sum()))
                    if hd in ('E','SW'):save(p,dest/'specimens'/label/f'{hd}-{ident}.png')
                rows.append(dict(label=label,heading=hd,variants=variants))
    atlas(dest/'specimens',labels,('r124','r21','canonical'),dest/'specimen-atlas.png',scale=6);return rows
def main():
    p=argparse.ArgumentParser();p.add_argument('dest',type=Path);p.add_argument('--workers',type=int,default=3);p.add_argument('--specimens-only',action='store_true');a=p.parse_args();a.dest.mkdir(parents=True,exist_ok=True)
    (a.dest/'specimen-evidence.json').write_text(json.dumps(specimen_study(a.dest),indent=2)+'\n')
    if a.specimens_only:return
    rows=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for row in pool.map(compare,[(c,a.dest) for c in CASES]):
            rows.append(row);print(row['id'],sum(h['changed'] for h in row['rows'].values()),flush=True);(a.dest/'vessel-evidence.json').write_text(json.dumps(rows,indent=2)+'\n')
    atlas(a.dest,[r['id'] for r in rows],('reviewed','canonical'),a.dest/'vessel-atlas.png',scale=3,w=410,h=170)
    failures=[(r['id'],hd,e) for r in rows for hd,e in r['rows'].items() if any(e[k] for k in ('changed_outside','base_changed_outside','silhouette','owner_delta','reserved_outside'))];print('Ownership/silhouette failures:',failures,flush=True)
    if failures:raise SystemExit(1)
if __name__=='__main__':main()
