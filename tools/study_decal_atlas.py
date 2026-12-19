"""Native decal atlas and migration study; no synthetic vessel imagery.

Run --samples OUTPUT in both releases with this same script and environment
(e.g. copy script outside the repo and set PYTHONPATH to the relevant tree).
Then use --compare BEFORE AFTER OUTPUT in the new release.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

CASES=((2,'gcv',80,19,0),(2,'gcv',112,19,0),(2,'bulker',80,42,0),
       (2,'bulker',96,42,4),(2,'pax',80,42,0),(2,'mail',80,42,0),
       (2,'packet',112,42,0),(2,'reefer',112,42,0),(2,'barge',96,42,0),
       (3,'barge',96,42,0),(3,'ropax',80,42,0),(3,'roro',80,42,0),
       (2,'tanker',80,42,0))

def samples(out, *, all_families=False):
    from src.composer import generate,HULLS,hull_input,compatible,FAMILIES
    from src.render_variants import task
    from ui.__main__ import overlay_options
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    report=[]
    cases=tuple((g,f,80,42,0) for g in (2,3,4) for f in FAMILIES if compatible(g,f,80)) if all_families else CASES
    for g,f,n,seed,ordinal in cases:
        key=f'g{g}-{f}-{n}-{ordinal}';folder=out/key;folder.mkdir(exist_ok=True)
        recipe=overlay_options(generate(g,f,n,'auto',seed,ordinal,1),
                                {'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
        spec,idx=hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
        if recipe.get('hover') or recipe.get('fishing') or recipe.get('deck_cargo'):
            from src.vessels import deck_cargo,fishing,hovercraft
            from src.sprites import HEAD
            module=deck_cargo if recipe.get('deck_cargo') else fishing if recipe.get('fishing') else hovercraft
            module.render(recipe,list(HEAD),folder/recipe['id'])
            for hd in ('E','SW'):
                path=folder/recipe['id']/(hd+'-pixel-hinted.png')
                if not path.exists():path=folder/recipe['id']/(hd+'-composite.png')
                with Image.open(path) as im:im.save(out/f'{key}-{hd}.png')
            records=2
        else:
            result=task((spec,idx,[recipe],['E','SW'],str(folder)))
            for rec in result['records']:
                with Image.open(folder/rec.get('pixel_hint_applied',rec['file'])) as im:
                    im.save(out/f'{key}-{rec["heading"]}.png')
            records=len(result['records'])
        report.append(dict(case=key,hull=recipe['hull_id'],records=records))
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')

def compare(before,after,dest):
    before,after,dest=map(Path,(before,after,dest));dest.mkdir(exist_ok=True,parents=True)
    rows=[]
    for p in sorted(before.glob('*.png')):
        q=after/p.name
        if not q.exists():raise ValueError(f'Missing candidate {q}')
        with Image.open(p) as aa,Image.open(q) as bb:
            a,b=np.array(aa),np.array(bb)
        if a.shape!=b.shape:raise ValueError(f'Raster shape differs: {p.name}')
        changed=a!=b
        pairs={f'{i}->{j}':int((changed&(a==i)&(b==j)).sum()) for i,j in sorted(set(zip(a[changed].tolist(),b[changed].tolist())))}
        rows.append(dict(name=p.stem,changed=int(changed.sum()),alpha_changed=int(((a!=0)!=(b!=0)).sum()),pairs=pairs))
    (dest/'comparison.json').write_text(json.dumps(rows,indent=2)+'\n')
    cases=sorted({r['name'].rsplit('-',1)[0] for r in rows})
    # Uniform integer 3x, sizing cells from the actual native bounds.
    bounds=[]
    for p in before.glob('*.png'):
        with Image.open(p) as im:
            x0,y0,x1,y1=im.convert('RGBA').getbbox();bounds.append((3*(x1-x0),3*(y1-y0)))
    cw=max(w for w,h in bounds)+18;rh=max(h for w,h in bounds)+40;panel=2*cw+20
    sheet=Image.new('RGB',(145+2*panel,76+len(cases)*rh),'#d6d6d6');d=ImageDraw.Draw(sheet)
    d.text((16,12),'AHAB | Decal atlas migration | Existing / candidate | Native renderer, 3x',fill='black')
    for j,hd in enumerate(('E','SW')):
        d.text((145+j*panel,37),hd+'   baseline',fill='black')
        d.text((145+j*panel+cw,37),hd+'   candidate',fill='black')
    for i,key in enumerate(cases):
        y=76+i*rh;d.text((12,y+3),key,fill='black')
        for j,hd in enumerate(('E','SW')):
            a,b=before/f'{key}-{hd}.png',after/f'{key}-{hd}.png'
            if not a.exists() or not b.exists():continue
            with Image.open(a) as im:im1=im.convert('RGBA')
            with Image.open(b) as im:im2=im.convert('RGBA')
            bbox=im1.getbbox()
            for k,im in enumerate((im1,im2)):
                im=im.crop(bbox);im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST)
                sheet.paste(im,(145+j*panel+k*cw,y+18),im)
            row=next(r for r in rows if r['name']==f'{key}-{hd}')
            d.text((145+j*panel,y+3),f"{row['changed']} indexed pixels changed",fill='#555')
        d.line((0,y+rh-5,sheet.width,y+rh-5),fill='#b0b0b0')
    sheet.save(dest/'vessel-comparison.png')
    return rows

def atlas(output):
    from src.composition import decals
    from src.composition.laboratory import base,render_decal
    from src.palette import load_palette
    palette=load_palette()
    defs=decals.definitions();sheet=Image.new('RGB',(1160,54+((len(defs)+3)//4)*245),'#d6d6d6');d=ImageDraw.Draw(sheet)
    d.text((16,12),'AHAB | Fixed decal atlas | Actual native ray-hit specimens',fill='black')
    d.text((16,30),'Single fitted stencil on an owned surface; 1x specimen and 12x close-up. Purple glazing is face-lit.',fill='#444')
    for i,definition in enumerate(defs):
        x=12+(i%4)*290;y=54+(i//4)*245
        specimen='specimen.mast' if definition.constraints.surface=='mast-crossbar' else 'specimen.wheelhouse-landing' if definition.constraints.landing else 'specimen.wheelhouse'
        hd='NE' if definition.id.startswith('light.starboard') else 'SW'
        a=base(specimen,hd)[0];b=render_decal(specimen,definition.id,hd);changed=a!=b
        yy,xx=np.where(changed)
        if not len(yy):raise ValueError(f'No native fit: {definition.id}')
        im=Image.fromarray(b,'P');im.putpalette(palette);im.info['transparency']=0;im=im.convert('RGBA')
        whole=im.crop(im.getbbox());d.rectangle((x+10,y+31,x+90,y+56),fill='#a5a9ad');sheet.paste(whole,(x+12,y+33),whole)
        # Include the actual surrounding wall and supporting deck.
        region=im.crop((max(0,xx.min()-4),max(0,yy.min()-4),xx.max()+5,yy.max()+5))
        region=region.resize((region.width*12,region.height*12),Image.Resampling.NEAREST)
        d.rectangle((x+9,y+62,x+9+region.width+6,y+62+region.height+6),fill='#a5a9ad');sheet.paste(region,(x+12,y+65),region)
        d.text((x+12,y+5),definition.name.replace('×','x'),fill='black')
        d.text((x+12,y+20),definition.id,fill='#555')
        d.text((x+12,y+210),f"{definition.width}x{definition.height}   {hd}   indices "+','.join(map(str,definition.palette)),fill='#333')
        d.line((x,y+235,x+277,y+235),fill='#aaa')
    sheet.save(output)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--samples',type=Path);p.add_argument('--all-families',action='store_true');p.add_argument('--compare',nargs=3,type=Path);p.add_argument('--atlas',type=Path);a=p.parse_args()
    if a.samples:samples(a.samples,all_families=a.all_families)
    if a.compare:compare(*a.compare)
    if a.atlas:atlas(a.atlas)
