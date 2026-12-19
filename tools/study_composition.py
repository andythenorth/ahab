"""Render controlled material/decal studies on a standard specimen.

All output is a native indexed raster on a fixed canvas, with a JSON recipe.
No production vocabulary is created or modified by this tool.
"""
import argparse
import json
from pathlib import Path
from src.composition import specimens, materials, decals
from src.composition.laboratory import base, render_material, render_decal, save
from src.paths import APP_ROOT
from src.hull import DIRECTIONS


def study(specimen, headings, cases, dest):
    specimens.get(specimen)
    dest=Path(dest).resolve()
    if not dest.is_relative_to((APP_ROOT/'runs').resolve()):
        raise ValueError('Study output must be under runs/')
    dest.mkdir(parents=True,exist_ok=True)
    rows=[]
    # The same full native canvas is retained, even if a treatment alters the
    # silhouette or leaves no marks at a particular heading.
    for index,case in enumerate([{'kind':'untreated'}]+list(cases)):
        kind=case['kind'];identifier=case.get('id');params=case.get('params',{})
        if not isinstance(params,dict):raise ValueError('params must be an object')
        if kind not in ('untreated','material','decal'):raise ValueError(kind)
        if kind=='material':materials.get(identifier)
        if kind=='decal':decals.get(identifier)
        for heading in headings:
            if kind=='untreated':pixels=base(specimen,heading)[0]
            elif kind=='material':pixels=render_material(specimen,identifier,heading,**params)
            else:pixels=render_decal(specimen,identifier,heading,**params)
            file=save(pixels,f'{index:03d}-{heading}',dest=dest,crop=False)
            rows.append(dict(case=case,heading=heading,file=file))
    manifest=dict(specimen=specimen,headings=list(headings),scale=1,records=rows)
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recipe',type=Path,help='Replay a JSON specimen/headings/cases recipe');p.add_argument('--list',action='store_true');p.add_argument('--specimen');p.add_argument('--heading',action='append',choices=DIRECTIONS)
    p.add_argument('--case',action='append',type=json.loads,default=[],help='JSON object: kind, id, params')
    p.add_argument('--output',type=Path,default=APP_ROOT/'runs/composition-study')
    a=p.parse_args()
    if a.list:
        for item in specimens.definitions():print(item.id,'—',item.name,', '.join(item.headings))
        return
    if a.recipe:
        if a.specimen or a.heading or a.case:p.error('--recipe cannot be mixed with specimen, heading or case arguments')
        q=json.loads(a.recipe.read_text());a.specimen=q['specimen'];a.heading=q['headings'];a.case=q['cases']
    if not a.specimen:p.error('--specimen is required')
    headings=a.heading or list(specimens.get(a.specimen).headings)
    m=study(a.specimen,headings,a.case,a.output);print(f'{len(m["records"])} native PNGs in {a.output}')

if __name__=='__main__':main()
