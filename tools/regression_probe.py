"""Capture actual native regression samples and compare with verified historical targets.

Run from the checkout root: python -m tools.regression_probe runs/regression-probe
The probe never changes fixtures or renderer settings outside historical test contexts.
"""
import argparse
from collections import Counter
from contextlib import nullcontext
from itertools import product
from math import isfinite
import hashlib
import io
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
import PIL
from PIL import Image
import shapely
from src import sprites
from src.composer import HULLS, generate, hull_input
from src.hull import SCALE
from src.mesh import compile_faces, combine, mesh_load
from src.palette import load_palette
from src.render_variants import DIRS, task
from src.sheets import write_sheet
from src.vessels import gen4_cargo, hover_utility, hovercraft, deck_cargo_geometry, fishing_geometry, deck_cargo, fishing
from src.freight_layout.arrangements import layout
from src.house_design.resolved import recipe_graph_parts
from src.deck_gear import make
from ui.__main__ import overlay_options
from src.house_design.material_profiles import historical_funnel_livery
from src.house_design.support_geometry import reconstructed_native_deck_surfaces
from tests.test_0636_barge import EXPECTED as BARGE_HASHES
from tests.test_0692_navigation import recipe, render, FIXTURES as NAV_FIXTURES
from tools.verify_funnel_livery import go

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures'
REFERENCE = FIX / 'regression-0708-reference.zip'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def env():
    return dict(platform=platform.platform(), machine=platform.machine(), python=sys.version,
                numpy=np.__version__, pillow=PIL.__version__, shapely=shapely.__version__,
                geos=shapely.geos_version_string)


def samples():
    """Yield (name, actual indexed array, independently retained expected hash)."""
    helm = json.loads((FIX/'helm-0680-approved.json').read_text())['gcv-44']['reference']
    with TemporaryDirectory() as tmp:
        with patch.object(gen4_cargo,'helm_mode',return_value='reference'), \
             patch.object(gen4_cargo,'weatherdeck_finish',return_value={}), \
             patch.object(gen4_cargo,'FUNNEL_AFT_CLEARANCE',None):
            r = generate(4,'gcv',44,'auto',19,0,1)
        r = overlay_options(r,{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
        for hd, (_, a, _) in go(r,Path(tmp),False).items():
            yield f'gen4-gcv-44-{hd}', a, helm[hd]
    with TemporaryDirectory() as tmp:
        row = next(q for q in NAV_FIXTURES if q['case']=='3-gcv-44-0')
        out, _ = render(dict(recipe('gcv',44,0),_audit_design=True),DIRS,tmp)
        for rec in out['records']:
            hd=rec['heading']
            with Image.open(Path(tmp)/rec['pixel_hint_applied']) as im:
                yield f'gen3-gcv-44-{hd}',np.array(im),row['headings'][hd]['after']
    q = json.loads((FIX/'hover-utility-hashes.json').read_text())['U-survey-64b-utility-20']
    r = hover_utility.recipe(q['hull_id'].removeprefix('hover-g3-'),q['architecture'],q['seed'])
    r.update(reviewed_hover=True,overlays={'hatches':False})
    body,fans,_=hovercraft.build_parts(r)
    m=combine(mesh_load(hover_utility.ROOT/'vocabulary/hulls'/r['hull_id']/'mesh.npz'),body+fans)
    for hd in sprites.HEAD:
        yield f'hover-utility-64-{hd}',hover_utility.paint(r,m,hd)[4],q['hashes'][hd]
    with TemporaryDirectory() as tmp, historical_funnel_livery():
        r=generate(3,'barge',44,'auto',631,0)
        s,headings=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        folder=Path(tmp);out=task((s,headings,[r],DIRS,folder))
        write_sheet({rec['heading']:folder/rec['pixel_hint_applied'] for rec in out['records']},folder/'sheet.png')
        with Image.open(folder/'sheet.png') as im:
            yield 'gen3-barge-44-sheet',np.array(im),BARGE_HASHES[44]


def geometry_samples():
    """Raw payloads behind existing historical JSON hashes, with original serialization."""
    refs=json.loads((FIX/'r124-0702-cargo.json').read_text())
    for n,slot,kind,mode,profile in product((80,96,112,128),range(4),('liner','reefer'),('flat','enclosed'),range(3)):
        s,_,r=layout(n,slot,kind,mode,profile);r['geometry_source']='house_graph';r['overlays']=dict(hatches=True,gear=True,masts=True)
        ps=recipe_graph_parts(r);g=make(s,r,ps)
        yield r['id'],json.dumps([ps,g],sort_keys=True),refs[r['id']]


def json_diff(a,b):
    """Separate numeric deltas from structural and discrete changes; no tolerance verdict."""
    stats=dict(float_differences=0,max_abs_float_delta=0.,max_float_path=None,discrete_differences=0,examples=[])
    def discrete(path):
        stats['discrete_differences']+=1
        if len(stats['examples'])<10:stats['examples'].append(path)
    def visit(x,y,path):
        if type(x) is not type(y):discrete(path);return
        if isinstance(x,dict):
            for k in sorted(x.keys()^y.keys()):discrete(f'{path}/{k}')
            for k in sorted(x.keys()&y.keys()):visit(x[k],y[k],f'{path}/{k}')
        elif isinstance(x,list):
            if len(x)!=len(y):discrete(path)
            for i,(v,w) in enumerate(zip(x,y)):visit(v,w,f'{path}/{i}')
        elif isinstance(x,float):
            if not (isfinite(x) and isfinite(y)):discrete(path)
            elif x!=y:
                stats['float_differences']+=1;d=abs(x-y)
                if d>stats['max_abs_float_delta']:stats['max_abs_float_delta']=d;stats['max_float_path']=path
        elif x!=y:discrete(path)
    visit(a,b,'');return stats


def working_mesh_sample():
    row=next(q for q in json.loads((FIX/'working-layers-0695.json').read_text()) if q['case']==[2,'deck-cargo',44,'auto',19,0,True])
    r=overlay_options(generate(2,'deck-cargo',44,'auto',19,0,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'});r['_audit_design']=True
    with TemporaryDirectory() as tmp:
        (deck_cargo.render if r.get('deck_cargo') else fishing.render)(r,DIRS,tmp)
        with np.load(Path(tmp)/'mesh.npz',allow_pickle=False) as z:
            for k in z.files:yield k,z[k].copy(),row['meshes']['mesh.npz'][k]


def deck_measurements():
    result={}
    for h in HULLS:
        if not (h.get('fishing') or h.get('deck_cargo')):continue
        s,_=hull_input(h)
        if s.get('hull_serial'):continue
        m=mesh_load(s['_mesh']);caps=[]
        faces=(deck_cargo_geometry.hull(s['deck_cargo_base'],deck_caps=caps) if 'deck_cargo_base' in s
               else fishing_geometry.build(s['fishing_base'],base_only=True,deck_caps=caps))
        c=compile_faces(faces);row={}
        for k in ('vertices','normals','materials','component_ids','component_names'):
            a,b=np.asarray(getattr(c,k)),np.asarray(getattr(m,k))
            entry=dict(actual_shape=list(a.shape),frozen_shape=list(b.shape),exact=bool(np.array_equal(a,b)))
            if a.shape==b.shape and k in ('vertices','normals'):
                entry['max_abs_delta']=float(np.max(np.abs(a-b)))
                entry['different_values']=int(np.count_nonzero(a!=b))
            row[k]=entry
        row['authored_caps']=len(caps)
        row['verified_levels']=[p.level for p in reconstructed_native_deck_surfaces(s,m,SCALE)]
        result[h['id']]=row
    return result


def raster_diff(a,b):
    if a.shape!=b.shape or a.dtype!=b.dtype:
        return dict(actual_shape=list(a.shape),reference_shape=list(b.shape),actual_dtype=str(a.dtype),reference_dtype=str(b.dtype))
    changed=a!=b; points=np.argwhere(changed)
    # Sheet can be RGB(A); count changed pixels, not channels.
    if a.ndim==3:
        pixels=np.any(changed,axis=-1);coords=np.argwhere(pixels)
        return dict(changed_pixels=int(pixels.sum()),bounds=[coords.min(0).tolist(),coords.max(0).tolist()] if len(coords) else None)
    transitions=Counter(zip(b[changed].tolist(),a[changed].tolist()))
    return dict(changed_pixels=int(changed.sum()), silhouette_changes=int(np.count_nonzero((a==0)!=(b==0))),
                occupied_pixels=int(np.count_nonzero(b)),bounds=[points.min(0).tolist(),points.max(0).tolist()] if len(points) else None,
                palette_transitions={f'{old}->{new}':n for (old,new),n in sorted(transitions.items())})


def capture(out, reference=REFERENCE, *, record_reference=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    report={'environment':env(),'rasters':{},'geometry':{},'working_mesh':{},'deck_reconstruction':deck_measurements()}
    arrays={};payloads={};images=[]
    with ZipFile(reference) if not record_reference else nullcontext() as ref:
        for name,a,expected in samples():
            digest=sha(a.tobytes());row=dict(actual_sha256=digest,approved_sha256=expected,exact=digest==expected)
            if record_reference:
                if not row['exact']:raise ValueError(f'Cannot record unverified historical target: {name}')
            else:
                b=np.load(io.BytesIO(ref.read(name+'.npy')),allow_pickle=False)
                if sha(b.tobytes())!=expected:raise ValueError(f'Reference does not match historical hash: {name}')
                row.update(raster_diff(a,b))
                if a.shape==b.shape and a.ndim==2 and not row['exact']:
                    # Diagnostic mask; source and reference are genuine native pixels.
                    mask=Image.fromarray((a!=b).astype(np.uint8)*255)
                    p=out/(name+'-diff.png');mask.save(p);images.append(p)
                    for suffix,px in [('actual',a),('reference',b)]:
                        im=Image.fromarray(px,'P');im.putpalette(load_palette());p=out/f'{name}-{suffix}.png';im.save(p,**({} if name.endswith('sheet') else {'transparency':0}));images.append(p)
            report['rasters'][name]=row
            buf=io.BytesIO();np.save(buf,a,allow_pickle=False);arrays[name+'.npy']=buf.getvalue()
        for name,payload,expected in geometry_samples():
            digest=sha(payload.encode());row=dict(actual_sha256=digest,approved_sha256=expected,exact=digest==expected)
            if record_reference:
                if not row['exact']:raise ValueError(f'Cannot record unverified geometry target: {name}')
            else:
                baseline=ref.read('geometry/'+name+'.json')
                if sha(baseline)!=expected:raise ValueError(f'Geometry reference hash mismatch: {name}')
                row.update(json_diff(json.loads(payload),json.loads(baseline)))
            report['geometry'][name]=row;payloads['geometry/'+name+'.json']=payload
        for k,a,expected in working_mesh_sample():
            name='working-mesh/'+k+'.npy';digest=sha(a.tobytes());row=dict(actual_sha256=digest,approved_sha256=expected,exact=digest==expected)
            if record_reference:
                if not row['exact']:raise ValueError(f'Cannot record unverified mesh target: {k}')
            else:
                b=np.load(io.BytesIO(ref.read(name)),allow_pickle=False)
                if sha(b.tobytes())!=expected:raise ValueError(f'Mesh reference hash mismatch: {k}')
                row.update(actual_shape=list(a.shape),reference_shape=list(b.shape),actual_dtype=str(a.dtype),reference_dtype=str(b.dtype))
                if a.shape==b.shape and a.dtype.kind in 'fc' and b.dtype.kind in 'fc':
                    row['max_abs_delta']=float(np.max(np.abs(a-b))) if a.size else 0.
                    row['different_values']=int(np.count_nonzero(a!=b))
            report['working_mesh'][k]=row
            buf=io.BytesIO();np.save(buf,a,allow_pickle=False);arrays[name]=buf.getvalue()
    if record_reference:
        with ZipFile(reference,'w',ZIP_DEFLATED) as z:
            for name,data in {**arrays,**payloads}.items():z.writestr(name,data)
            z.writestr('reference-report.json',json.dumps(report,indent=2))
        return report
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    with ZipFile(out/'evidence.zip','w',ZIP_DEFLATED) as z:
        for name,data in {**arrays,**payloads}.items():z.writestr(name,data)
        z.write(out/'report.json','report.json')
        for p in images:z.write(p,p.name)
    print(f"{sum(row['exact'] for row in report['rasters'].values())}/{len(report['rasters'])} native targets exact; report: {out/'evidence.zip'}")
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    capture(args.output)
