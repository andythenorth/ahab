"""Controlled native comparison of the two merchant wing configurations."""
import argparse,json,hashlib
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from ui.__main__ import overlay_options
from src.composition.bridge_wings import OPTIONS
from tools.check_design import audit
from src.design_quality import report


def detail_atlas(rows, output):
    """Same crop across variants, based on native changed-pixel evidence."""
    scale=6
    crops={}
    headings=('E','SW','N')
    for n in (80,96,112,128):
        group=[row for row in rows if row['length']==n]
        for hd in headings:
            arrays=[np.asarray(Image.open(row['files'][hd])) for row in group]
            changed=np.logical_or.reduce([a!=arrays[0] for a in arrays[1:]])
            yy,xx=np.where(changed)
            if not len(xx):raise ValueError('Expected actual changed pixels')
            crops[n,hd]=(max(0,int(xx.min())-4),max(0,int(yy.min())-5),min(arrays[0].shape[1],int(xx.max())+5),min(arrays[0].shape[0],int(yy.max())+5))
    cw=max(210, max((c[2]-c[0])*scale for c in crops.values())+16)
    rh=max((c[3]-c[1])*scale for c in crops.values())+48
    sheet=Image.new('RGB',(3*cw,len(rows)*rh),(228,230,231));d=ImageDraw.Draw(sheet)
    for i,row in enumerate(rows):
        d.text((8,i*rh+5),f"{row['length']}px / {row['mode']}",fill='black')
        for j,hd in enumerate(headings):
            d.text((j*cw+8,i*rh+20),hd,fill='black')
            with Image.open(row['files'][hd]) as im:
                rgba=im.convert('RGBA').crop(crops[row['length'],hd])
                # All crops retain the same native integer magnification.
                rgba=rgba.resize((rgba.width*scale,rgba.height*scale),Image.Resampling.NEAREST)
                if rgba.width>cw or rgba.height>rh-35:raise ValueError('Unexpected change outside bridge detail')
                sheet.paste(rgba,(j*cw+(cw-rgba.width)//2,i*rh+35+(rh-35-rgba.height)//2),rgba)
    sheet.save(output/'detail-atlas.png')


def run(output, *, rendered_audit=False):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    rows=[]; panels=[]
    for n in (80,96,112,128):
        h=next(h for h in HULLS if h['length_px']==n and h.get('collier_layout_variant'))
        ordinal=0
        spec,idx=hull_input(h)
        for enabled in OPTIONS:
            mode='on' if enabled else 'off'
            r=generate(2,'bulker',n,h['id'],42,ordinal,1,wing_policy=enabled)
            r=overlay_options(r,{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm','pixel_hints':'semantic'})
            folder=output/f'{n}-{mode}';folder.mkdir(exist_ok=True)
            results=task((spec,idx,[r],DIRS,folder))
            files={rec['heading']:str(folder/rec['pixel_hint_applied']) for rec in results['records']}
            panels.append((f'{n}px / {mode}',files))
            findings=report(audit(r,rendered_audit),validation='warn')
            evidence={}
            for heading,path in files.items():
                with Image.open(path) as im:
                    pixels=np.asarray(im)
                    evidence[heading]=dict(pixels=hashlib.sha256(im.tobytes()).hexdigest(),
                        palette=hashlib.sha256(bytes(im.getpalette())).hexdigest(),
                        port=int((pixels==183).sum()),starboard=int((pixels==94).sum()))
            rows.append(dict(length=n,mode=mode,recipe=r,files=files,findings=findings,evidence=evidence))
    scale=3; cw=390; rh=172
    sheet=Image.new('RGB',(3*cw,len(panels)*rh),(228,230,231));d=ImageDraw.Draw(sheet)
    for i,(label,files) in enumerate(panels):
        d.text((8,i*rh+5),label,fill='black')
        for j,heading in enumerate(('E','SW','NE')):
            with Image.open(files[heading]) as im:
                rgba=im.convert('RGBA').resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
                sheet.paste(rgba,(j*cw+(cw-rgba.width)//2,i*rh+24+(rh-24-rgba.height)//2),rgba)
            d.text((j*cw+8,i*rh+20),heading,fill='black')
    sheet.save(output/'atlas.png');detail_atlas(rows,output);(output/'study.json').write_text(json.dumps(rows,indent=2,default=str)+'\n')
    print('Rendered',sum(len(p[1]) for p in panels),'native views',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--audit-render',action='store_true');args=p.parse_args();run(args.output,rendered_audit=args.audit_render)
