"""Offline generic-roof joins: use the reviewed RoPax removal rule as a trial.

Run from the checkout: python -m tools.study_generic_rail_joins OUT
No production switch, no change to geometry. Historical replay disables the
production rule only inside this offline comparison.
"""
import argparse,json
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import patch
from collections import Counter
import numpy as np
from PIL import Image,ImageDraw
from src.composer import HULLS,generate,hull_input
from src import render_variants as rv
from src.house_design.support_geometry import end_surface
from src.house_design import rail_ownership
from src.house_design.rail_ownership import roof_contacts, removal_mask, MODES
from src.house_design.decals import ROOF
from ui.__main__ import overlay_options

EXCLUDE=('hover','fishing','deck_cargo','steam_working','ropax','barge_reviewed','frozen_freight','tanker_g2','collier_reviewed','collier_g2','gcv_g2')


def roofs_for(parts):
    roofs={}
    for j,p in enumerate(parts,1):
        if p.get('house_decals',{}).get('roof') not in ROOF:continue
        roof=end_surface(p,roof=True)
        if roof is not None:roofs[j]=(p['name'],roof.level,roof.plan)
    return roofs


def scan(seed=19,count=4):
    rows=[];errors=[]
    for g,f,n in sorted({(h['generation'],f,h['length_px']) for h in HULLS for f in h['families']}):
        for i in range(count):
            r=generate(g,f,n,'auto',seed,i)
            if any(r.get(k) for k in EXCLUDE):continue
            try:
                h=next(h for h in HULLS if h['id']==r['hull_id']);s,_=hull_input(h);ps=rv.design(s,r)
                roofs=roofs_for(ps);_,contacts=roof_contacts(roofs,*MODES['subpixel']);_,exact=roof_contacts(roofs,*MODES['coplanar'])
                rows.append(dict(case=[g,f,n,i],hull=r['hull_id'],architecture=r.get('architecture'),eligible=len(roofs),contacts=contacts,exact=exact))
            except Exception as e:errors.append((g,f,n,i,str(e)))
    return dict(rows=rows,errors=errors)


def trial_painter(original,mode):
    def paint(pixels,hits,normals,world,parts,landing,**kw):
        windows=original(pixels,hits,normals,world,parts,landing,**kw)
        roofs=roofs_for(parts);pairs,_=roof_contacts(roofs,*MODES[mode])
        if not pairs:return windows
        rid=np.where((normals[...,2]>.9)&np.isin(hits,list(roofs)),hits,0)
        rail=(rid!=0)&(pixels==13)&~windows
        removed=removal_mask(rid,rail,pairs)
        for j in roofs:
            rr,cc=np.where(removed&(rid==j));pixels[rr,cc]=np.asarray(ROOF[parts[j-1]['house_decals']['roof']])[(rr+cc)%2]
        return windows
    return paint


def render(r,folder,mode):
    s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']));original=rv.paint_faces
    try:
        if mode not in ('baseline','production'):rv.paint_faces=trial_painter(original,mode)
        # Isolate the historical comparison from the now-approved production
        # rule. This is test-only replay, not a runtime rendering switch.
        disable=patch.object(rail_ownership,'paint_coplanar_joins',lambda *args,**kw: None) if mode!='production' and hasattr(rail_ownership,'paint_coplanar_joins') else nullcontext()
        with disable:result=rv.task((s,idx,[r],rv.DIRS,folder))
    finally:rv.paint_faces=original
    return {q['heading']:folder/q['file'] for q in result['records']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);p.add_argument('--seed',type=int,default=19);p.add_argument('--count',type=int,default=4);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    scan_result=scan(a.seed,a.count);(a.out/'scan.json').write_text(json.dumps(scan_result,indent=2));assert not scan_result['errors'];cases=[q for q in scan_result['rows'] if q['contacts']]
    rows=[];panels=[]
    for j,row in enumerate(cases):
        g,f,n,i=row['case'];r=overlay_options(generate(g,f,n,'auto',a.seed,i),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
        modes=('baseline','coplanar','subpixel');paths={mode:render(r,a.out/f'{j:02d}'/mode,mode) for mode in modes}
        for hd in rv.DIRS:
            with Image.open(paths['baseline'][hd]) as im:base=np.array(im);pal=im.getpalette()
            for mode in modes[1:]:
                with Image.open(paths[mode][hd]) as im:after=np.array(im);assert im.getpalette()==pal
                assert np.array_equal(base!=0,after!=0)
                diff=base!=after
                if diff.any():
                    assert np.all(base[diff]==13),f'Unexpected source colours {np.unique(base[diff])}'
                    rows.append(dict(case=row['case'],heading=hd,mode=mode,pixels=int(diff.sum())))
            if any(q['case']==row['case'] and q['heading']==hd for q in rows):panels.append((row,hd,paths))
    summary=dict(scanned=len(scan_result['rows']),cases=len(cases),headings=len(cases)*8,changed=rows)
    (a.out/'results.json').write_text(json.dumps(summary,indent=2));print(summary)
    if panels:
        sheet=Image.new('RGB',(1260,48+145*len(panels)),'#e4e7e9');d=ImageDraw.Draw(sheet);d.text((12,12),'Gen 2 mail physical roof joins | baseline / coplanar / subpixel | native 3x',fill='#202020')
        for i,(row,hd,paths) in enumerate(panels):
            y=42+i*145;d.text((12,y),f"{row['case'][2]}px · ordinal {row['case'][3]} · {hd}",fill='#202020')
            for j,mode in enumerate(('baseline','coplanar','subpixel')):
                with Image.open(paths[mode][hd]) as im:
                    im=im.convert('RGBA');im=im.crop(im.getbbox());im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST);sheet.paste(im,(12+j*416,y+21),im)
        sheet.save(a.out/'review.png')

if __name__=='__main__':main()
