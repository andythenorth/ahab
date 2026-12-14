"""Reproduce R22 hold finishes using the native production renderer."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import sys,copy,json,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,generate,hull_input
from src.render_variants import task,DIRS
from src.house_design.collier_g2 import check
from src.house_design.collier_donors import donor_arrangements
from src.house_design.collier_reviewed import r20_arrangements
from src.house_design.resolved import build_resolved_parts
from src.house_design.operations import footprint,top,bottom
from src import deck_gear
OUT=Path(os.getenv('R22_OUTPUT','/mnt/data/collier-r22'))
PRIMARY={80:'B',96:'A',112:'A',128:'A'}
MODES=('legacy','r22-soft','r22')
def run(job):
    n,lab,phase,modes,heads=job
    h=next(h for h in HULLS if h['length_px']==n and h.get('collier_layout_variant')==lab);s,idx=hull_input(h)
    d=OUT/phase/f'{n}-{lab}';d.mkdir(parents=True,exist_ok=True)
    base=generate(2,'bulker',n,h['id'],0,0,0);rs=[]
    for mode in modes:
        r=copy.deepcopy(base);r.update(id=mode,hold_finish=mode);r['house_graph']['candidate']=mode;rs.append(r)
    result=task((s,idx,rs,heads,d));rows=[]
    for rec in result['records']:
        path=d/rec['pixel_hint_applied'];a=np.asarray(Image.open(path));row=dict(hull=h['id'],size=n,layout=lab,mode=rec['cls'],heading=rec['heading'],sha256=hashlib.sha256(a.tobytes()).hexdigest(),path=str(path.relative_to(OUT)))
        layer=d/'layers'/f'g2'/rec['variant']/Path(rec['file']).stem/'hatches.png';row['layer']=str(layer.relative_to(OUT));p=np.asarray(Image.open(layer));row['rim']=int((p==150).sum());row['rib']=int(np.isin(p,[144]).sum());row['grey']={str(i):int((p==i).sum()) for i in range(1,11)};rows.append(row)
    return rows

def sheet(rows,filename,detail=False):
    keys=list(dict.fromkeys((r['size'],r['layout'],r['mode']) for r in rows));heads=list(dict.fromkeys(r['heading'] for r in rows));cells={}
    for r in rows:
        im=Image.open(OUT/r['path']).convert('RGBA')
        if detail:
            p=np.asarray(Image.open(OUT/r['layer']));yy,xx=np.where(p!=0);box=(max(0,xx.min()-2),max(0,yy.min()-3),xx.max()+3,yy.max()+3);im=im.crop(box)
        else:im=im.crop(im.getbbox())
        cells[r['size'],r['layout'],r['mode'],r['heading']]=im
    cw=max(i.width for i in cells.values())+10;ch=max(i.height for i in cells.values())+9;left=115;im=Image.new('RGB',(left+cw*len(heads),20+ch*len(keys)),(205,211,214));d=ImageDraw.Draw(im)
    for j,h in enumerate(heads):d.text((left+j*cw+4,4),h,fill='black')
    for i,key in enumerate(keys):
        y=20+i*ch;d.text((4,y+3),' '.join(map(str,key)),fill='black')
        for j,h in enumerate(heads):
            a=cells.get((*key,h));
            if a:im.paste(a,(left+j*cw+(cw-a.width)//2,y+ch-a.height-2),a)
    sc=4 if detail else 3;im.resize((im.width*sc,im.height*sc),Image.Resampling.NEAREST).save(OUT/filename)

def geometry():
    rows=[]
    for h in HULLS:
        lab=h.get('collier_layout_variant');n=h['length_px']
        if not lab:continue
        s,_=hull_input(h);bases=r20_arrangements(n,lab)
        for i,base in enumerate(bases):
            # Compare frozen R21 stack geometry before later production overlays.
            r=copy.deepcopy(base)
            p=next(q for q in r['preview_parts'] if q['name']=='funnel-stack')
            original=next(q for q in donor_arrangements(n)[i]['preview_parts'] if q['name']=='funnel-stack')
            assert check(s,r)
            assert build_resolved_parts(r['house_graph'])==r['preview_parts']
            assert p['cylinder'][:3]==original['cylinder'][:3]
            assert np.isclose(p['cylinder'][3],original['cylinder'][3]*1.45)
            assert len(deck_gear.make(s,r,r['preview_parts'])['hatches'])==len(r['study_equal_holds'])*5
            for q in r['preview_parts']:
                if q is p or q['name']=='boiler-casing':continue
                if top(q)>bottom(p)+.1 and bottom(q)<top(p)-.1:assert footprint(q).intersection(footprint(p)).area<1e-6
            rows.append(dict(size=n,layout=lab,arrangement=r['reviewed_arrangement'],diameter=p['cylinder'][3]*2,top=top(p)))
    (OUT/'geometry.json').write_text(json.dumps(rows,indent=2));print('geometry',len(rows),flush=True)

def main():
    OUT.mkdir(exist_ok=True);phase=sys.argv[1]
    if phase in ('study','depth','unified'):
        geometry();jobs=[(n,l,phase,MODES if phase=='study' else ('legacy','r22-depth-soft','r22-depth') if phase=='depth' else ('legacy','r22-depth','r22-unified'),['SW','E']) for n,l in PRIMARY.items()]
    else:jobs=[(h['length_px'],h['collier_layout_variant'],phase,['r22-unified'],list(DIRS)) for h in HULLS if h.get('collier_layout_variant')]
    rows=[]
    with ProcessPoolExecutor(max_workers=4) as ex:
        for chunk in ex.map(run,jobs):rows.extend(chunk);print(phase,len(rows),flush=True)
    (OUT/f'{phase}.json').write_text(json.dumps(rows,indent=2))
    if phase in ('study','depth','unified'):
        prefix={'study':'R22','depth':'R22b','unified':'R22c'}[phase]
        sheet(rows,prefix+'-comparison-3x.png');sheet(rows,prefix+'-hold-details-4x.png',True)
        # H with unchanged holds is an exact match for R21 reference, not an approximation.
        ref=Path('/mnt/data/collier-r21/round2')
        if ref.exists():
            for r in rows:
                if r['mode']=='legacy':assert np.array_equal(np.asarray(Image.open(OUT/r['path'])),np.asarray(Image.open(ref/str(r['size'])/f"H-broad-round-{r['heading']}.png")))
            print('H references 8/8 identical',flush=True)
    else:sheet(rows,'R22-production-all-headings-3x.png')
if __name__=='__main__':main()
