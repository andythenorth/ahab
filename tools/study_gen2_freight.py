"""Render current reference-profile arrangement sheets with the ordinary rasteriser."""
import sys,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw,ImageChops
from src.freight_layout.arrangements import layout,STATIONS
from src.render_variants import task

def job(args):
    n,out,headings,slots=args
    recipes=[]
    for slot in slots:
        for kind in ('liner','reefer'):
            for mode in ('flat','enclosed'):
                s,idx,r=layout(n,slot,kind,mode);recipes.append(r)
    dest=out/'render'/str(n);dest.mkdir(parents=True,exist_ok=True)
    (out/f'recipes-{n}.json').write_text(json.dumps(recipes,indent=2))
    for h in headings:
        missing=[r for r in recipes if not (dest/'sprites/g2/P-adaptive/pixel-hints'/f'{r["id"]}-{n}-{h}.png').exists()]
        if missing:task((s,idx,missing,[h],dest))

def sheets(out,heads,slots):
    for kind in ('liner','reefer'):
        for h in heads:
            crops=[]
            for n in (80,96,112,128):
                for slot in slots:
                    ids=[f'R124-{n}-{kind}-{slot}-{mode}-0' for mode in ('flat','enclosed')]
                    paths=[out/'render'/str(n)/'sprites/g2/P-adaptive/pixel-hints'/f'{i}-{n}-{h}.png' for i in ids]
                    if not all(p.exists() for p in paths):continue
                    ims=[Image.open(p).convert('RGBA') for p in paths];bbox=ImageChops.lighter(ims[0].getchannel('A'),ims[1].getchannel('A')).getbbox();crops.append((n,slot,[im.crop(bbox) for im in ims]))
            if not crops:continue
            cw=max(im.width for _,_,ims in crops for im in ims)+12; ch=max(im.height for _,_,ims in crops for im in ims)+5; rh=2*ch+18
            sheet=Image.new('RGB',(cw*4+12,rh*len(slots)+35),(191,200,204));d=ImageDraw.Draw(sheet);d.text((6,4),f'R124 {kind.upper()} | {h} | flat / enclosed per cell',fill=(20,28,30))
            for n,slot,ims in crops:
                x=6+(80,96,112,128).index(n)*cw;y=28+slots.index(slot)*rh
                d.text((x,y),f'{n}px / {STATIONS[n][slot]:.1%}',fill=(20,28,30));
                for k,im in enumerate(ims):sheet.paste(im,(x+(cw-im.width)//2,y+15+k*ch),im)
            for scale in (1,2):sheet.resize((sheet.width*scale,sheet.height*scale),Image.Resampling.NEAREST).save(out/f'{kind}-{h}-{scale}x.png')
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True);heads=sys.argv[2:] or ['SW','E'];slots=[0,1,2,3]
    with ProcessPoolExecutor(max_workers=4) as p:list(p.map(job,[(n,out,heads,slots) for n in (80,96,112,128)]))
    sheets(out,heads,slots)
