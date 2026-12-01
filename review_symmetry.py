"""Additional 0.5.1 review: quad fans and centred barge exhausts."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
import composer as c, hovercraft as hc
from render_variants import task,DIRS
from ui.sheets import write_layer_sheets
OUT=c.ROOT/'review/v05'
def quad(n):
    d=OUT/f'quad-{n}';r=json.loads((d/'recipe.json').read_text());r['grammar_version']=4
    # Previously authored symmetric quad layouts, now with symmetric blade phase.
    hc.validate_symmetry(r);assert r['fans']==4
    hc.render(r,list(hc.hb.HEAD),d);return d/'composite-row.png'
def barge(h):
    s,i=c.hull_input(h);r=c.generate(h['generation'],'barge',h['length_px'],h['id'],1024,0);r.update(overlays=dict(hatches=True,gear=False,masts=False),deck_colour='warm');d=OUT/'barge-centred'/h['id'];d.mkdir(parents=True,exist_ok=True);res=task((s,i,[r],DIRS,str(d)));return str(write_layer_sheets(res['records'],d,d/'sheet')['composite'])
def sheet(rows,path):
    imgs=[Image.open(p).convert('RGB') for _,p in rows];w=max(x.width for x in imgs);height=sum(x.height+4 for x in imgs);im=Image.new('RGB',(w+200,height),'white');draw=ImageDraw.Draw(im);y=0
    for (label,_),img in zip(rows,imgs):draw.text((5,y+22),label,fill='black');im.paste(img,(200,y));y+=img.height+4
    im.save(path)
if __name__=='__main__':
    hs=[h for h in c.HULLS if h.get('house_library') and h['length_px'] in (64,112)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        qs=list(pool.map(quad,(112,128)));bs=list(pool.map(barge,hs))
    sheet([(f'Quad {n} px',p) for n,p in zip((112,128),qs)],OUT/'quad-1x.png')
    sheet([(h['id'],p) for h,p in zip(hs,bs)],OUT/'barge-centred-1x.png')
    rows=json.loads((OUT/'verification.json').read_text());selected=[]
    for f in hc.FAMILIES:
        for n in (44,96,128):
            r=next(x['recipe'] for x in rows if x['recipe']['family']==f and x['recipe']['L']==n and x['recipe']['ordinal']==0)
            selected.append((f'{f} {n}px',OUT/r['id']/'composite-row.png'))
    sheet(selected,OUT/'selected-1x.png');print('PASS 16 quad and 48 barge heading renders',flush=True)
