"""Replay paired sidelight study against the pre-pair policy on identical geometry."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from src.house_design.merchant_navigation import CORE
from ui.__main__ import overlay_options


def run(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    rows=[];panels=[]
    for n in (80,96,112,128):
        h=next(h for h in HULLS if h['length_px']==n and h.get('collier_layout_variant'))
        spec,idx=hull_input(h)
        for enabled in (True,False):
            recipe=overlay_options(generate(2,'bulker',n,h['id'],42,0,1,wing_policy=enabled),
                 {'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm','pixel_hints':'semantic'})
            legacy=dict(recipe);legacy.pop('navigation_policy')
            folders=[output/f'{n}-{enabled}-{mode}' for mode in ('legacy','paired')]
            results=[]
            for r,folder in zip((legacy,recipe),folders):
                folder.mkdir(exist_ok=True);results.append(task((spec,idx,[r],DIRS,folder)))
            plan=results[1]['records'][0]['navigation_plan']
            assert plan['status']=='placed',plan
            row=dict(length=n,wings=enabled,recipe=recipe,plan=plan,headings={})
            for hd in DIRS:
                recs=[next(q for q in result['records'] if q['heading']==hd) for result in results]
                images=[Image.open(folder/rec['pixel_hint_applied']) for folder,rec in zip(folders,recs)]
                a,b=[np.asarray(im) for im in images]
                assert images[0].getpalette()==images[1].getpalette()
                assert (int((b==183).sum()),int((b==94).sum()))==(int(CORE.get(hd)==183),int(CORE.get(hd)==94)),(n,enabled,hd)
                for y,x,c,backs in plan['locations'].get(hd,[]):
                    assert b[y,x]==c and all(b[y,k]==1 for k in backs)
                    assert len(backs)==(0 if plan['mount']=='mast' else 2)
                assert recs[1]['navigation_visible'] and not recs[1].get('design_warnings')
                row['headings'][hd]=dict(changed_pixels=int((a!=b).sum()),port=int((b==183).sum()),starboard=int((b==94).sum()))
                if hd in ('NE','SW'):
                    yy,xx=np.where(np.isin(a,[94,183])|np.isin(b,[94,183]))
                    crop=(int(xx.min())-8,int(yy.min())-12,int(xx.max())+9,int(yy.max())+8)
                    panels.append((f'{n}px / wings {"on" if enabled else "off"} / {hd} / {plan["mount"]}',*[im.convert('RGBA').crop(crop) for im in images]))
                for im in images:im.close()
            rows.append(row)
    (output/'evidence.json').write_text(json.dumps(rows,indent=2)+'\n')
    atlas(panels,output/'atlas.png')


def atlas(panels,dest):
    scale=6;cw=180;rh=190;sheet=Image.new('RGB',(4*cw,(len(panels)//2)*rh),(235,235,235));d=ImageDraw.Draw(sheet)
    for i,(label,a,b) in enumerate(panels):
        col=(i%2)*2;row=i//2;d.text((col*cw+5,row*rh+3),label,fill='black')
        for k,im in enumerate((a,b)):
            im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
            sheet.paste(im,((col+k)*cw+(cw-im.width)//2,row*rh+28),im)
            d.text(((col+k)*cw+5,row*rh+15),'Legacy' if k==0 else 'Paired placement',fill='black')
    sheet.save(dest)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True);run(parser.parse_args().output)
