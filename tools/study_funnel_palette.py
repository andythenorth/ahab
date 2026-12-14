"""Offline P026 study, never a production palette override.

Replay the historical 0.6.65 funnel livery, then apply fixed experimental indexed livery
ramps to final, visible stack-owned pixels only. Keep neutral body/bands/caps
unchanged. Output the native controls, candidates and owner evidence.
"""
import argparse,json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from src.house_design.palette_ownership import rendered_ownership,evidence,combine,remap_owned
from src.palette import load_palette
from src.house_design.material_profiles import historical_funnel_livery
from src.hull import W,H
from ui.__main__ import overlay_options

# Candidate ramps, NOT reservations. No use of animated palette entries.
# The two red alternatives retain native tone order but differ in hue/saturation.
COMMON={**dict(zip(range(60,66),range(53,59))),107:112,109:114,111:116}
MAPPINGS={'muted':{**COMMON,**dict(zip(range(40,45),range(122,127)))},
          'red':{**COMMON,**dict(zip(range(40,45),range(178,183)))}}

def save_indexed(path,pixels,palette):
    # Conventional production sprites use the renderer canvas, not the
    # older 64x128 portrait helper in src.palette.
    assert pixels.shape==(H,W) and pixels.dtype==np.uint8
    im=Image.fromarray(pixels,'P');im.putpalette(palette);im.save(path,transparency=0)

def run(case,output):
    g,f,n,seed,ordinal=case.split(':');g,n,seed,ordinal=map(int,(g,n,seed,ordinal))
    r=overlay_options(generate(g,f,n,'auto',seed,ordinal,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
    s,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
    root=Path(output)/case.replace(':','-');root.mkdir(parents=True,exist_ok=True)
    pal=load_palette();rows={k:[] for k in ['baseline',*MAPPINGS]};counts={k:0 for k in MAPPINGS};details=[]
    with TemporaryDirectory() as d, historical_funnel_livery():
        data=task((s,idx,[r],DIRS,d))
        for rec in data['records']:
            owned=rendered_ownership(d,rec,data['geometry'][f"{rec['cls']}/{rec['variant']}"])
            if owned is None:raise ValueError(f'Unsupported ownership: {case}')
            pixels,mask=owned;heading=rec['heading']
            rows['baseline'].append(evidence(pixels,mask));save_indexed(root/f'{heading}-baseline.png',pixels,pal)
            rec_summary={'heading':heading,'visible_funnel':int(mask.sum())}
            for key,mapping in MAPPINGS.items():
                out=remap_owned(pixels,mask,mapping);changed=out!=pixels
                assert not np.any(changed&~mask) and np.array_equal(out!=0,pixels!=0)
                counts[key]+=int(changed.sum());rows[key].append(evidence(out,mask));save_indexed(root/f'{heading}-{key}.png',out,pal)
                rec_summary[key]=int(changed.sum())
            details.append(rec_summary)
    summary={k:combine(v,pal) for k,v in rows.items()}
    record=dict(case=case,recipe=r,headings=details,changes=counts,palette_evidence=summary,mappings=MAPPINGS)
    (root/'study.json').write_text(json.dumps(record,indent=2));print(case,[(k,summary[k]['shared_chromatic']) for k in rows],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('cases',nargs='+');args=p.parse_args()
    for case in args.cases:run(case,args.output)
