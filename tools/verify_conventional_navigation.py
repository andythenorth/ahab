"""Compare independent native audits before/after the approved Gen 3 change.

Inputs are directories from tools.audit_native_roles, using the same cases,
seeds, ordinals and overlays on separate releases. No expected raster is
created from the implementation under test for the old controls.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image


def read_pixels(path):
    with Image.open(path) as im:
        return np.array(im), im.getpalette(), im.info.get('transparency')


def compare(old, new, replacements=None):
    rows=[]
    for source in sorted(old.glob('*/g*.json')):
        case=source.parent.name;target=new/case/source.name
        if replacements is not None and (replacements/case/source.name).exists():
            target=replacements/case/source.name
        a,b=(json.loads(p.read_text()) for p in (source,target))
        assert a['geometry']==b['geometry'],case
        assert a['deck_equipment']==b['deck_equipment'],case
        assert a['hull']==b['hull'],case
        row=dict(case=case,plan=b['records'][0]['design_navigation_plan'],headings={})
        for x,y in zip(a['records'],b['records'],strict=True):
            hd=x['heading'];assert hd==y['heading']
            u,up,ut=read_pixels(source.parent/x['pixel_hint_applied']);v,vp,vt=read_pixels(target.parent/y['pixel_hint_applied'])
            assert up==vp and ut==vt
            assert np.array_equal(u!=0,v!=0),(case,hd,'silhouette')
            old_win=read_pixels(source.parent/x['layer_dir']/'windows-mask.png')[0]!=0
            new_win=read_pixels(target.parent/y['layer_dir']/'windows-mask.png')[0]!=0
            assert not (new_win&~old_win).any(),(case,hd,'added glazing')
            removed=old_win&~new_win
            assert not removed.any() or ('-mail-' in case and row['plan'].get('reserved_bay')),(case,hd,'unexpected glazing change')
            allowed=old_win^new_win
            visible=[]
            for record in (x,y):
                for light in record.get('design_generic_navigation',[]):
                    rr,cc=light['light'];allowed[rr,cc]=True;allowed[rr,light['backing']]=True
                    if record is y and light['visible']:
                        assert not light['light_conflict'] and not light['backing_conflicts'] and light['backing'],(case,hd,light)
                        visible.append(light['palette'])
            assert len(visible)<=1,(case,hd,'more than one light')
            assert not ((u!=v)&~allowed).any(),(case,hd,'unrelated changes')
            row['headings'][hd]=dict(changed=int((u!=v).sum()),removed_glazing=int(removed.sum()),visible=visible,
                                    before=hashlib.sha256(u.tobytes()).hexdigest(),after=hashlib.sha256(v.tobytes()).hexdigest())
        seen={p for h in row['headings'].values() for p in h['visible']}
        assert seen in ({183,94},set()),(case,'asymmetric pair')
        rows.append(row)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('output',type=Path);p.add_argument('--replacements',type=Path);a=p.parse_args()
    rows=compare(a.old,a.new,a.replacements);a.output.write_text(json.dumps(rows,indent=1)+'\n');print(len(rows),'cases',sum(len(r['headings']) for r in rows),'headings')
