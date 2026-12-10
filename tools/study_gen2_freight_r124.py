"""Render R124 candidates with the ordinary rasteriser, outside the repository."""
import sys,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
from src.freight_layout.arrangements import layout,PROFILES
from src.render_variants import task
SIZES=(80,96,112,128)
CHOICES=((0,'flat',0),(1,'flat',1),(2,'enclosed',2),(3,'flat',2))
def job(arg):
    n,out,heads=arg
    recipes=[layout(n,slot,k,mode,p)[2] for k in ('liner','reefer') for slot,mode,p in CHOICES]
    s,idx,_=layout(n,0,'liner');dest=out/'render'/str(n);dest.mkdir(parents=True,exist_ok=True)
    (out/f'recipes-{n}.json').write_text(json.dumps(recipes,indent=2))
    for h in heads:
        missing=[r for r in recipes if not (dest/'sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{h}.png').exists()]
        if missing:task((s,idx,missing,[h],dest))
def sheet(out,heads,control=None):
    for k in ('liner','reefer'):
        for h in heads:
            rows=[]
            if control:rows.append(('R123 reference',[(n,control/str(n)/'sprites/g2/P-adaptive/pixel-hints'/f'R123-{n}-{k}-0-flat-{n}-{h}.png') for n in SIZES]))
            for slot,mode,p in CHOICES:
                rows.append((f'R124 {PROFILES[p]} / slot {slot} / {mode}',[(n,out/'render'/str(n)/'sprites/g2/P-adaptive/pixel-hints'/f'R124-{n}-{k}-{slot}-{mode}-{p}-{n}-{h}.png') for n in SIZES]))
            cells=[(i,n,Image.open(path).convert('RGBA')) for i,(_,pairs) in enumerate(rows) for n,path in pairs if path.exists()]
            if not cells:continue
            cells=[(i,n,im.crop(im.getbbox())) for i,n,im in cells]
            cw=max(im.width for i,n,im in cells)+12;ch=max(im.height for i,n,im in cells)+27
            sh=Image.new('RGB',(4*cw+12,len(rows)*ch+24),(191,200,204));d=ImageDraw.Draw(sh)
            d.text((6,4),f'R124 {k.upper()} | {h} | 80 / 96 / 112 / 128 px',fill=(20,28,30))
            for i,(label,_) in enumerate(rows):d.text((6,20+i*ch),label,fill=(20,28,30))
            for i,n,im in cells:sh.paste(im,(6+SIZES.index(n)*cw+(cw-im.width)//2,20+i*ch+15),im)
            for sc in (1,2):sh.resize((sh.width*sc,sh.height*sc),Image.Resampling.NEAREST).save(out/f'{k}-{h}-{sc}x.png')
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);heads=sys.argv[2:] or ['SW','E']
    with ProcessPoolExecutor(max_workers=4) as ex:list(ex.map(job,[(n,out,heads) for n in SIZES]))
    sheet(out,heads)
