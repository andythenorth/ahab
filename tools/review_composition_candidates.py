"""Render current production references for the next vocabulary approval gate.

No candidate is registered or instantiated by this review tool.  Geometry,
finish, attachments and overlays all come from ordinary vessel recipes.
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from src.composer import HULLS, generate, hull_input
from src.deck_gear import make
from src.render_variants import task
from src.house_design.resolved import recipe_graph_parts
from ui.__main__ import overlay_options

CASES = ((2,'bulker',80,42,0,'R26 white / D / rich roof'),
         (2,'bulker',96,42,0,'R26 timber / D / grey roof'),
         (2,'bulker',112,42,0,'R26 timber / C / rich roof'),
         (2,'bulker',128,42,0,'R26 white / C / rich roof'),
         (2,'barge',64,631,0,'Period barge / separate roof'),
         (2,'barge',80,631,0,'Period barge / separate roof'),
         (2,'mail',80,42,0,'Plain roof signal mast'),
         (2,'packet',112,42,0,'Geared T mast'),
         (2,'reefer',112,42,0,'Paired posts and crosshead'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('runs/composition-candidates'))
    args=p.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
    rows=[];images=[]
    for g,f,n,seed,ordinal,label in CASES:
        r=overlay_options(generate(g,f,n,'auto',seed,ordinal,1),
            {'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
        spec,index=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        folder=out/f'{g}-{f}-{n}';folder.mkdir(exist_ok=True)
        result=task((spec,index,[r],['E','SW'],folder))
        parts=recipe_graph_parts(r);eq=make(spec,r,parts)
        refs={}
        for record in result['records']:
            path=folder/record.get('pixel_hint_applied',record['file'])
            with Image.open(path) as im:
                # Crop only transparent perimeter; scale by nearest neighbour.
                rgba=im.convert('RGBA');rgba.putalpha(im.point(lambda i:255 if i else 0,'L'))
                refs[record['heading']]=rgba.crop(rgba.getbbox())
        rows.append(dict(generation=g,family=f,length=n,seed=seed,ordinal=ordinal,
            hull=r['hull_id'],label=label,recipe=r,
            wheelhouse=[q for q in parts if q['name'] in ('wheelhouse','wheelhouse-roof','crown-bridge')],
            equipment=eq))
        images.append((label,g,f,n,refs))
        print(f'{g}:{f}:{n} rendered',flush=True)
    (out/'references.json').write_text(json.dumps(rows,indent=2,default=lambda x:x.item())+'\n')
    assemble(images,out/'references.png')


def assemble(images,path):
    """At 3x, compare complete vessels; allocate rows from actual sprite heights."""
    try:
        font=ImageFont.truetype('DejaVuSans.ttf',14)
        bold=ImageFont.truetype('DejaVuSans-Bold.ttf',16)
    except OSError:
        font=bold=ImageFont.load_default()
    heights=[max(im.height for im in refs.values())*3+39 for _,_,_,_,refs in images]
    column=max(im.width for _,_,_,_,refs in images for im in refs.values())*3+60
    width=2*column+28
    sheet=Image.new('RGB',(width,64+sum(heights)),(234,237,239));d=ImageDraw.Draw(sheet)
    d.text((14,9),'Production references — proposed extraction candidates',fill=(25,35,45),font=bold)
    d.text((14,32),'Native Ahab sprites, 3x nearest neighbour • E and SW • not standalone components',fill=(50,60,70),font=font)
    y=60
    for (label,g,f,n,refs),row_h in zip(images,heights):
        d.line((14,y,width-14,y),fill=(192,200,206));d.text((14,y+6),f'G{g} {f} {n}px — {label}',fill=(25,35,45),font=font)
        for x,hd in ((14,'E'),(14+column,'SW')):
            im=refs[hd];im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST)
            sheet.paste(im,(x+30,y+25),im);d.text((x,y+25),hd,fill=(65,75,85),font=font)
        y+=row_h
    sheet.save(path)

if __name__=='__main__':main()
