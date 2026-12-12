"""Measure genuine Ahab shader alternatives; does not approve thresholds.

Uses reviewed structure shader options with fixed hull, recipe, and geometry.
The variants are controlled examples, not owner-approved improvements.
"""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,json
import numpy as np
from PIL import Image
from src.composer import HULLS,generate,hull_input
from src.render_variants import task,DIRS
from src.palette import load_palette
from tests.compare_visual import measure,sheet,classify_case,contact_difference,summarize_systematic


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    palette=load_palette();results=[]
    for n in (80,128):
        r=generate(2,'gcv',n,'auto',19,0)
        r.update(pixel_hints='semantic',overlays=dict(hatches=True,gear=True,masts=True),deck_colour='warm')
        from src.house_design.structure_shader import default_structure_shader
        r['structure_shader']=default_structure_shader(r)
        assert r['structure_shader']['funnel_contact']=='deep'
        h=next(h for h in HULLS if h['id']==r['hull_id']);s,idx=hull_input(h)
        recipes=[]
        for mode in ('deep','dark','shadow'):
            q=deepcopy(r);q['id']+='-'+mode;q['structure_shader']['funnel_contact']=mode;recipes.append(q)
        with TemporaryDirectory() as d:
            result=task((s,idx,recipes,DIRS,d));records={(x['cls'],x['heading']):x for x in result['records']}
            def pixels(q,hd):
                with Image.open(Path(d)/records[q['id'],hd]['pixel_hint_applied']) as im:return np.array(im)
            def contact(q,hd):
                path=records[q['id'],hd].get('pixel_hint_details',{}).get('funnel-contact')
                if path:
                    with Image.open(Path(d)/path) as im:return np.array(im)
                return None
            for q in recipes[1:]:
                pairs=[];rows=[]
                for hd in DIRS:
                    a,b=pixels(recipes[0],hd),pixels(q,hd);m=measure(a,b,palette);m['contact']=contact_difference(a,b,contact(recipes[0],hd),contact(q,hd),palette);pairs.append((hd,a,b,m));rows.append(dict(heading=hd,**m))
                mode=q['structure_shader']['funnel_contact'];name=f'g2-gcv-{n}-deep-v-{mode}';sheet(pairs,palette,args.output/(name+'.png'),labels=('Reference: deep','Experiment: '+mode))
                entry=dict(case=name,hull=r['hull_id'],request=dict(generation=2,family='gcv',size=n),headings=rows);entry['status']=classify_case(entry);results.append(entry)
    (args.output/'report.json').write_text(json.dumps({'approved':False,'cases':results,'systematic_across_cases':summarize_systematic(results)},indent=2)+'\n')
if __name__=='__main__':main()
