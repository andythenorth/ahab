"""Run a parameter sweep using actual Ahab hull and house rasterisation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import platform
import re
import numpy as np
from PIL import Image, ImageDraw
from src import hull_study as hs, sprites
from src.experiment import render_candidates
from src.hull_profile import render_profile_hull
from src.mesh import Mesh, mesh_save
from src.render_variants import mesh as house_mesh, task
from src.vessels import deck_cargo_geometry as dc

HEADS=('S','SW','W','NW','N','NE','E','SE')
DEFAULT=[dict(id=preset+'-'+suffix,preset=preset,parameters=params) for preset,variants in {
 'collier': [('reference',{}),('forward-step',{'transition_delta':-4}),('aft-step',{'transition_delta':4})],
 'barge': [('reference',{}),('narrow-low',{'beam_scale':.90,'freeboard_delta':-.5}),('wide-high',{'beam_scale':1.10,'freeboard_delta':.75})],
 'trawler': [('reference',{}),('upright',{'beam_scale':1.05,'bow_rake_ratio':0.,'stern_overhang_ratio':.02}),('raked',{'beam_scale':.90,'bow_rake_ratio':.06,'stern_overhang_ratio':.045,'freeboard_delta':.5})],
 'deck-cargo': [('reference',{}),('low',{'fore_end_delta':-4,'fore_h_delta':-1,'rail_delta':-1,'beam_delta':-2}),('high',{'fore_end_delta':4,'fore_h_delta':1,'rail_delta':.5,'beam_delta':2})],
 }.items() for suffix,params in variants]
DEFAULT += [
    dict(id='trawler-short-bow-long-stern',preset='trawler',parameters={'bow_run_scale':.8,'stern_run_scale':1.2}),
    dict(id='barge-aft-rectangle',preset='barge',parameters={},placement=dict(a=70,b=77,width=12,min_width=4,height=3.5,assembly='house-only')),
    dict(id='barge-aft-tapered',preset='barge',parameters={},placement=dict(a=70,b=77,width=12,min_width=4,height=3.5,assembly='house-only',style='tapered')),
    dict(id='raised-ends-poop',preset='raised-ends',parameters={}),
    dict(id='raised-ends-both-high',preset='raised-ends',parameters={'bow_lift':1,'poop_lift':2}),
    dict(id='raised-ends-bow-house',preset='raised-ends',parameters={'bow_lift':1,'poop_lift':1},placement=dict(a=5,b=10,width=8,min_width=4,height=3.5,assembly='house-only',style='tapered')),
]

def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def study(job):
    row,out=job; name=row['id']; folder=out/name;folder.mkdir(parents=True,exist_ok=False)
    write(folder/'request.json',row)
    try:
        c=hs.build(row['preset'],row.get('parameters')); parts,contact=hs.probe(c,row.get('placement'));deck=c.deck()
    except ValueError as exc:
        report=dict(id=name,preset=row['preset'],status='rejected',reason=str(exc))
        write(folder/'report.json',report);return report
    write(folder/'spec.json',c.spec);mesh_save(c.mesh,folder/'mesh.npz');np.save(folder/'surface_ids.npy',c.deck_ids)
    if c.profile:write(folder/'profile.json',c.profile)
    write(folder/'headings.json',c.headings)
    write(folder/'parts-centred.json',parts);mesh_save(house_mesh(parts,1),folder/'house-mesh-centred.npz')
    write(folder/'landings.json',[dict(level=s.level,area=s.plan.area,wkt=s.plan.wkt) for s in deck.surfaces])
    images=folder/'images';images.mkdir()
    if row['preset']=='deck-cargo':
        r=c.spec['deck_cargo_base'];hm=house_mesh(parts,1)
        combined=Mesh(np.concatenate([c.mesh.vertices,hm.vertices]),np.concatenate([c.mesh.normals,hm.normals]),np.concatenate([c.mesh.materials,hm.materials]),np.concatenate([c.mesh.component_ids,hm.component_ids+len(c.mesh.component_names)]),tuple(c.mesh.component_names)+tuple({'accommodation':'house','wheelhouse':'helm','funnel-study':'stack'}[p['name']] for p in parts))
        for hd in HEADS:
            pix,win=dc.paint(r,c.mesh,hd);sprites.save(np.where(win!=0,win,pix),images/f'hull-{hd}.png')
            pix,win=dc.paint(r,combined,hd);sprites.save(np.where(win!=0,win,pix),images/f'house-{hd}.png')
    else:
        ps=hs.renderer_parts(c,parts)
        for rec in c.headings['sprites']:
            hd=rec['heading'];scale=rec['scale']
            im=render_profile_hull(c.spec,c.mesh,c.deck_ids,hd,scale,c.profile['breaks']) if c.profile else render_candidates(c.spec,hd,scale)['H-bulwark-lip']
            im.save(folder/f'{hd}.png',transparency=0);im.save(images/f'hull-{hd}.png',transparency=0)
        spec=dict(c.spec,_mesh=str(folder/'mesh.npz'),_hull_dir=str(folder));spec.pop('new_hull',None)
        recipe=dict(id=name,family='hull-study',generation=spec['generation'],preview_parts=ps,grammar_version=2,window_pitch=4.5)
        result=task((spec,c.headings,[recipe],HEADS,folder/'render'))
        for rec in result['records']:
            with Image.open(folder/'render'/rec['file']) as im:im.save(images/f"house-{rec['heading']}.png",transparency=0)
    report=dict(id=name,preset=row['preset'],status='rendered',parameters=c.parameters,contact=contact,triangles=len(c.mesh.vertices),renderer=('native-deck-cargo' if row['preset']=='deck-cargo' else 'conventional-study'),y_origin=c.y_origin,deck_levels=[s.level for s in deck.surfaces],centre_width=deck.usable_width(sum(parts[0]['box'][:2])/2,contact['level'],contact['margin']),images={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(images.glob('*.png'))})
    if len(report['images'])!=16:raise ValueError('Incomplete eight-heading output')
    write(folder/'report.json',report);return report

def sheet(out,rows,headings,filename,zoom=2):
    # Measure the actual pair bounds before laying out cells (no clipping).
    bounds=[]
    for row in rows:
        for hd in headings:
            pair=[]
            for kind in ('hull','house'):
                with Image.open(out/row['id']/'images'/f'{kind}-{hd}.png') as im:pair.append(im.convert('RGBA').getbbox())
            bounds.append((max(b[2] for b in pair)-min(b[0] for b in pair),max(b[3] for b in pair)-min(b[1] for b in pair)))
    w=max(60, max(b[0] for b in bounds)+8)*zoom;h=max(30,max(b[1] for b in bounds)+8)*zoom;label=205
    canvas=Image.new('RGB',(label+len(headings)*2*w,34+len(rows)*h),(231,231,231));d=ImageDraw.Draw(canvas)
    for i,hd in enumerate(headings):
        for j,kind in enumerate(('hull','house')):d.text((label+(i*2+j)*w+6,10),f'{hd} / {kind}',fill='black')
    for i,r in enumerate(rows):
        y=34+i*h;d.text((6,y+8),r['id'],fill='black');d.text((6,y+25),f"deck {r['contact']['level']:.2f} | width {r['contact']['actual_width']:.2f}",fill='black')
        for k,hd in enumerate(headings):
            ims=[Image.open(out/r['id']/'images'/f'{kind}-{hd}.png').convert('RGBA') for kind in ('hull','house')]
            boxes=[im.getbbox() for im in ims];b=tuple(f(q[j] for q in boxes) for j,f in enumerate((min,min,max,max)))
            for j,im in enumerate(ims):
                im=im.crop(b).resize(((b[2]-b[0])*zoom,(b[3]-b[1])*zoom),Image.Resampling.NEAREST)
                if im.width>w or im.height>h:raise ValueError('Sheet crop too small')
                canvas.paste(im,(label+(k*2+j)*w+(w-im.width)//2,y+(h-im.height)//2),im)
        d.line((0,y+h-1,canvas.width,y+h-1),fill=(183,183,183))
    canvas.save(out/filename)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path,nargs='?');p.add_argument('--plan',type=Path);p.add_argument('--jobs',type=int,default=1);p.add_argument('--presets',action='store_true');a=p.parse_args()
    if a.presets:
        print(json.dumps(hs.PRESETS,indent=2));return
    if a.output is None or a.jobs<1:p.error('Specify output and a positive job count, or --presets')
    rows=json.loads(a.plan.read_text()) if a.plan else DEFAULT
    if not rows or len({r['id'] for r in rows})!=len(rows) or any(not re.fullmatch(r'[a-z0-9][a-z0-9-]*',r['id']) for r in rows):raise ValueError('Require unique safe case IDs')
    if any(r.get('preset') not in hs.PRESETS for r in rows):raise ValueError('Unknown preset; use --presets')
    out=a.output.resolve();root=Path(__file__).resolve().parents[1]
    if out.is_relative_to(root/'vocabulary') or out.is_relative_to(root/'design-review'):raise ValueError('Study outputs must not modify retained assets')
    out.mkdir(parents=True,exist_ok=False);write(out/'plan.json',rows)
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:reports=list(pool.map(study,[(r,out) for r in rows]))
    write(out/'manifest.json',dict(environment=platform.platform(),numpy=np.__version__,rows=reports))
    rejected=[r for r in reports if r['status']=='rejected'];reports=[r for r in reports if r['status']=='rendered']
    print(f'{len(rejected)} rejected parameter/placement requests (see manifest)')
    if not reports:return
    sheet(out,reports,['S','SW'],'comparison-S-SW.png')
    for hd in HEADS:sheet(out,reports,[hd],f'comparison-{hd}.png')
    for preset in dict.fromkeys(r['preset'] for r in reports):
        sheet(out,[r for r in reports if r['preset']==preset],['S','SW'],f'comparison-{preset}.png',zoom=3)
    print(f'{len(reports)} hulls, {16*len(reports)} native images')

if __name__=='__main__':main()
