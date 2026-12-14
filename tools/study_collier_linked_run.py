"""Offline R20 comparison. Run python -m tools.study_collier_linked_run OUT."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,copy,shutil,traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from src.composer import HULLS,hull_input,generate
from src.render_variants import task,design,DIRS
from src.house_design.collier_reviewed import r20_arrangements,resolved_cargo
from src.house_design.cargo_space import plan_linked_run, equal_bank_reservation
from src.hull_profile import move_profile_transition,rebuild_deck_profile as newmesh,render_profile_hull as render
from src.house_design.resolved import build_resolved_parts
from src.house_design.collier_g2 import check,profile
from src.house_design.support_graph import attached_forest
from src.component_geometry import span_stations
from src import deck_gear
from src.mesh import mesh_save
from ui.__main__ import overlay_options

def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def reference(h,i):
    r=generate(2,'bulker',h['length_px'],h['id'],19,i,1)
    if 'hull_profile' in r.get('house_graph',{}):
        raise RuntimeError('Historical study requires the unmodified 0.6.86 baseline')
    return overlay_options(r,{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
# The historical allocation is the control only. The alternative derives
# clearances from the design, never from the amount trimmed by that control.
DEFAULTS = dict(fore=.65, aft=.85, machinery=1.25, internal=1.5, mast=3.0)
BY_LENGTH = {112: dict(mast=3.4), 128: dict(mast=3.4)}
BY_LAYOUT = {}  # e.g. (112, 'E') overrides only that layout


def plan(r, policy):
    graph = r['house_graph']
    banks = graph['equal_hold_reservation']['banks']
    parts = {node['id']: node['part'] for node in graph['nodes']}
    a, b = parts['bridge-island']['box'][:2]
    plant = parts['aft-machinery']['box'][0]
    counts = [len(bank['holds']) for bank in banks]
    old = [h for bank in banks for h in bank['holds']]
    start = banks[0]['start']
    if policy == 'reference':
        gaps = [[v[0]-u[1] for u,v in zip(bank['holds'],bank['holds'][1:])] for bank in banks]
        separator = (a-banks[0]['end']['position'], b-a, banks[1]['start']['position']-b)
        result = plan_linked_run(start, banks[1]['end']['position'], counts, gaps, [separator])
        assert np.allclose(result['structures'][0], [a,b], rtol=0, atol=1e-7)
        assert np.allclose([h for bank in result['banks'] for h in bank],
                           [h[:2] for h in old], rtol=0, atol=1e-7)
        return 0, None
    if policy != 'balanced' or counts not in ([1,1], [1,2]):
        raise ValueError('Unknown allocation or unsupported R20 topology')
    n = r['length_px']
    dims = DEFAULTS | BY_LENGTH.get(n,{}) | BY_LAYOUT.get((n,r['collier_layout_variant']),{})
    internal, machinery = dims['internal'], dims['machinery']
    if graph['equal_hold_reservation'].get('cargo_mast'):
        if counts[1] == 2:
            internal = max(internal, dims['mast'])
        else:
            machinery = max(machinery, dims['mast'])
    # Preserve the coordinate representation of matching physical gaps.
    # Subtracting two native stations can differ from a literal by a few ULPs,
    # enough to change a raster edge. Deliberate edits still take precedence.
    def clearance(requested, measured):
        return measured if abs(requested-measured) <= 1e-10 else requested

    rear = banks[1]
    spans = rear['holds']
    gaps = [[], [clearance(internal, v[0]-u[1]) for u,v in zip(spans,spans[1:])]]
    aft = clearance(dims['aft'], rear['start']['position']-b)
    end = clearance(plant-machinery, rear['end']['position'])
    result = plan_linked_run(start, end, counts, gaps, [(dims['fore'], b-a, aft)])
    dx = result['structures'][0][0]-a
    holds = [[*span,*ref[2:]] for span,ref in
             zip((h for bank in result['banks'] for h in bank),old)]
    if abs(dx)<1e-10:
        return 0, None if np.allclose(holds,old,rtol=0,atol=1e-10) else holds
    return dx, holds


def geometry(s,r,meta,policy,folder):
 dx,planned=plan(r,policy)
 q=copy.deepcopy(r);px=meta['profile_x'];a,b,c,d=px[1:-1];nodes=attached_forest(q['house_graph']['nodes'],['bridge-island']);island=next(n['part'] for n in nodes if n['id']=='bridge-island');x0,x1=island['box'][:2]
 if abs(x0-c)>1e-7:raise ValueError('Island not at notch transition')
 m=move_profile_transition(meta,3,dx);px=m['profile_x'];c,d=px[3:5];m['forward_well_clear_px']=c-b
 for node in nodes:
  p=node['part']
  if 'box' in p:p['box'][:2]=[v+dx for v in p['box'][:2]]
  elif 'cylinder' in p:p['cylinder'][0]+=dx
  else:raise ValueError('Unsupported island shape')
  if 'poly' in p:p['poly']=[[x+dx,y] for x,y in p['poly']]
  if 'sweep' in p:
   v=np.asarray(p['sweep']);v[...,0]+=dx;p['sweep']=v.tolist()
  if 'r13_stair' in p:p['r13_stair'][:2]=[x+dx for x in p['r13_stair'][:2]]
  for key in ('r11_stair','r12_stair'):
   if key in p:p[key][0]+=dx
 for node in q['house_graph']['nodes']:
  p=node['part']
  if 'collier_profile' in p:p['collier_profile']=np.c_[px,m['profile_z']].tolist()
 q['collier_layout']['bridge_fraction']+=dx/q['length_px'];q['house_graph']['layout']['bridge_fraction']=q['collier_layout']['bridge_fraction']
 dump(folder/'profile.json',m);ss=dict(s,_hull_dir=str(folder));p=design(ss,q);q['preview_parts']=p
 if planned is not None:
  decl=equal_bank_reservation(p,planned,island='bridge-island',machinery='aft-machinery')
  old=q['house_graph']['equal_hold_reservation'].get('cargo_mast')
  if old:
   plant=next(v['box'][0] for v in p if v['name']=='aft-machinery')
   mast=(planned[1][1]+planned[2][0])/2 if old['between_holds'] else (planned[-1][1]+plant)/2
   decl['cargo_mast']=dict(old,reference_x=mast);q['r23_cargo_x']=mast
  q['house_graph']['equal_hold_reservation']=decl;q['study_equal_holds']=planned
  zones=[[bank['holds'][0][0],bank['holds'][-1][1],len(bank['holds'])] for bank in decl['banks']]
  q['collier_layout']['zones']=zones;q['house_graph']['layout']['zones']=zones
 cargo=resolved_cargo(ss,q,p);hs=cargo['study_equal_holds'];check(ss,cargo);deck_gear.make(ss,q,p)
 if planned is not None:assert hs==planned
 assert {k:v for k,v in next(v for v in p if v['name']=='aft-machinery').items() if k!='collier_profile'}=={k:v for k,v in next(v for v in r['preview_parts'] if v['name']=='aft-machinery').items() if k!='collier_profile'}
 oldhs=r['study_equal_holds'];assert len(hs)==len(oldhs) and all(v[2:]==w[2:] for v,w in zip(hs,oldhs))
 assert sum(v[1]-v[0] for v in hs)>=sum(v[1]-v[0] for v in oldhs)-1e-7
 xs,zs,w=profile(ss);u=np.linspace(0,x1-x0,65);old=np.interp(x0+u,meta['profile_x'],meta['profile_z']);new=np.interp(x0+dx+u,px,m['profile_z'])
 if not np.allclose(old,new,atol=1e-8,rtol=0):raise ValueError('Island seating changed')
 if any(np.ptp(np.interp(span_stations(xs,a,b),xs,zs))>1e-7 for a,b,*_ in hs):raise ValueError('Hold crosses ramp')
 return q,m,dict(hold_length=hs[0][1]-hs[0][0],total_hold_length=sum(b-a for a,b,*_ in hs),holds=hs,well_length=c-b,bridge_x=x0+dx,delta=dx,hold_gain=sum(b-a for a,b,*_ in hs)-sum(b-a for a,b,*_ in oldhs),deck_contact_error=float(np.max(abs(old-new))))
def moments(v,water):
 low=v[v[:,:,2].max(1)<=water+1e-8];a=np.linalg.norm(np.cross(low[:,1]-low[:,0],low[:,2]-low[:,0]),axis=1)/2
 return np.r_[a.sum(),(a[:,None]*low.mean(1)).sum(0),low.min((0,1)),low.max((0,1))]
def worker(job):
 h,i,root=job;root=Path(root)/h['id'];root.mkdir(parents=True,exist_ok=True);s,idx=hull_input(h);meta=json.loads((Path(s['_hull_dir'])/'profile.json').read_text());r=reference(h,i);spec={k:v for k,v in s.items() if not k.startswith('_')};report={'hull':h['id'],'ordinal':i,'arrangement':r['reviewed_arrangement'],'cases':{}}
 for dx in ('reference','balanced'):
  folder=root/str(dx);folder.mkdir(exist_ok=True)
  try:
   q,m,a=geometry(s,r,meta,dx,folder);mesh,ids=newmesh(spec,m);mesh_save(mesh,folder/'mesh.npz');np.save(folder/'surface_ids.npy',ids);dump(folder/'spec.json',spec);dump(folder/'headings.json',idx);dump(folder/'recipe.json',q)
   with np.load(s['_mesh']) as orig:
    a['exact_original_mesh']=bool(np.array_equal(mesh.vertices,orig['vertices']) and np.array_equal(mesh.normals,orig['normals']) and np.array_equal(ids,np.load(Path(s['_hull_dir'])/'surface_ids.npy')))
    old=moments(orig['vertices']*64,s['draft']*64);new=moments(mesh.vertices*64,s['draft']*64);a['submerged_moment_error']=float(np.max(abs(old-new)));assert np.allclose(old,new,rtol=1e-9,atol=1e-7),'Submerged surface differs'
   for head in idx['sprites']:
    hd=head['heading'];render(spec,mesh,ids,hd,head['scale'],m['breaks']).save(folder/(hd+'.png'),transparency=0)
   ss=dict(s,_mesh=str(folder/'mesh.npz'),_hull_dir=str(folder));result=task((ss,idx,[q],DIRS,folder/'native'))
   for rec in result['records']:
    hd=rec['heading'];shutil.copyfile(folder/'native'/rec['pixel_hint_applied'],folder/(hd+'-ship.png'))
   a['headings']=len(result['records'])
   if dx=='reference':
    a['hull_pixels_equal']=all(np.array_equal(np.array(Image.open(folder/(hd+'.png'))),np.array(Image.open(Path(s['_hull_dir'])/(hd+'.png')))) for hd in DIRS)
    base=task((s,idx,[r],DIRS,folder/'baseline'));a['control_ship_equal']=all(np.array_equal(np.array(Image.open(folder/'baseline'/rec['pixel_hint_applied'])),np.array(Image.open(folder/(rec['heading']+'-ship.png')))) for rec in base['records'])
   report['cases'][str(dx)]=a
  except Exception as e:report['cases'][str(dx)]={'error':repr(e),'traceback':traceback.format_exc()}
  dump(root/'results.json',report);print(h['id'],dx,report['cases'][str(dx)].get('error','ok'),flush=True)
 return report
if __name__=='__main__':
 root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=True);jobs=[];rows=[]
 for h in HULLS:
  if not h.get('collier_layout_variant'):continue
  s,idx=hull_input(h);m=json.loads((Path(s['_hull_dir'])/'profile.json').read_text());good=[]
  with TemporaryDirectory() as tmp:
   for i in range(3*len(r20_arrangements(h['length_px'],h['collier_layout_variant']))):
    r=reference(h,i);row={'hull':h['id'],'ordinal':i,'cases':{}}
    for dx in ('reference','balanced'):
     try:_,_,a=geometry(s,r,m,dx,Path(tmp));row['cases'][str(dx)]=a
     except Exception as e:row['cases'][str(dx)]={'error':repr(e)}
    rows.append(row)
    if all('error' not in row['cases'][str(dx)] for dx in ('reference','balanced')):good.append(i)
  jobs.append((h,next((i for i in good if plan(reference(h,i),'balanced')[0]!=0),good[0] if good else 0),str(root)))
 dump(root/'geometry.json',rows);print('geometry',len(rows),{dx:sum('error' not in r['cases'][str(dx)] for r in rows) for dx in ('reference','balanced')},flush=True)
 with ProcessPoolExecutor(max_workers=4) as ex:results=list(ex.map(worker,jobs))
 dump(root/'results.json',results)
