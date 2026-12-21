"""Local-only HTTP server. Run python -m ui from the project root."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import argparse, json, threading, uuid, zipfile, traceback, webbrowser, mimetypes, re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit
from src import inland_windows
from src.composer import HULLS,FAMILIES,SIZES,compatible,generate,hull_input
from src.paths import APP_ROOT as ROOT
from src.render_variants import task,DIRS
from src.sheets import write_sheet,write_layer_sheets,review_layout
from src.vessels import deck_cargo, fishing, hovercraft
PREVIEW_HEADINGS=['SW','S']
RUNS=ROOT/'runs';RUNS.mkdir(exist_ok=True)
JOBS={};LOCK=threading.Lock();WORKERS=4
POOL=None;POOL_LOCK=threading.Lock();BATCH_SIZE=2

def get_pool():
 global POOL
 with POOL_LOCK:
  if POOL is None:
   import multiprocessing as mp
   POOL=ProcessPoolExecutor(max_workers=WORKERS,mp_context=mp.get_context('spawn'))
  return POOL


def write_json(p,data):p.write_text(json.dumps(data,indent=2))
def add_hint_sheets(item, recipe, folder, hinted, overlays, details, *, layout=None):
 def url(path):return '/runs/'+path.relative_to(RUNS).as_posix()
 hinted_sheet=folder/'pixel-hinted-row.png'
 overlay_sheet=folder/'pixel-hints-row.png'
 dims=write_sheet(hinted,hinted_sheet,layout=layout)
 write_sheet(overlays,overlay_sheet,aligned_to=hinted,layout=layout)
 detail_sheets={}
 for role,files in details.items():
  sheet=folder/f'hint-{role}-row.png'
  write_sheet(files,sheet,aligned_to=hinted,layout=layout)
  detail_sheets[role]=dict(sheet=url(sheet),files={d:url(p) for d,p in files.items()})
 item['pixel_hints']=dict(mode='semantic',base_sheet=item['sheet'],
  hinted_sheet=url(hinted_sheet),overlay_sheet=url(overlay_sheet),
  overlay_files={d:url(p) for d,p in overlays.items()},
  hinted_files={d:url(p) for d,p in hinted.items()},sheet_size=dims,details=detail_sheets,
  included=recipe.get('pixel_hints')=='semantic')
 if item['pixel_hints']['included']:
  item['production_sheet']=item['pixel_hints']['hinted_sheet']
  item['production_images']=item['pixel_hints']['hinted_files']

def start_job(recipes,headings,export=False):
 # Authoritative graph recipes retain a derived snapshot for legacy UI/export clients.
 from src.house_design.resolved import recipe_graph_parts
 for r in recipes:
  if r.get('geometry_source')=='house_graph':r['preview_parts']=recipe_graph_parts(r)
 jid=uuid.uuid4().hex[:16]; folder=RUNS/jid;folder.mkdir();write_json(folder/'recipes.json',recipes)
 state={'id':jid,'status':'running','total':len(recipes),'done':0,'items':[],'headings':headings,'error':None};JOBS[jid]=state
 def run():
  try:
   groups={}
   for r in recipes:groups.setdefault(r['hull_id'],[]).append(r)
   jobs=[]
   for hid,rs in groups.items():
    h=next(x for x in HULLS if x['id']==hid);s,i=hull_input(h);dest=folder/hid;dest.mkdir()
    for offset in range(0,len(rs),BATCH_SIZE):
     part=dest if len(rs)<=BATCH_SIZE else dest/f'batch-{offset:03d}'
     part.mkdir(exist_ok=True);jobs.append((s,i,rs[offset:offset+BATCH_SIZE],headings,str(part)))
   pool=get_pool()
   fs={pool.submit(deck_cargo.task if j[2][0].get('deck_cargo') else fishing.task if j[2][0].get('fishing') else hovercraft.task,(j[2],j[3],j[4])) if j[2][0].get('hover') or j[2][0].get('fishing') or j[2][0].get('deck_cargo') else pool.submit(task,j):j for j in jobs}
   for future in as_completed(fs):
    j=fs[future];result=future.result();dest=Path(j[-1]);items=[]
    if j[2][0].get('hover') or j[2][0].get('fishing') or j[2][0].get('deck_cargo'):
     for r,rendered in result:
      rows={k:'/runs/'+Path(v).relative_to(RUNS).as_posix() for k,v in rendered['rows'].items()};paths={d:'/runs/'+(dest/r['id']/(d+'-composite.png')).relative_to(RUNS).as_posix() for d in j[3]}
      item=dict(recipe={k:v for k,v in r.items() if not k.startswith('_render_')},images=paths,sheet=rows['composite'],sheet_size=rendered['size'],geometry=rendered['geometry'],layer_sheets=rows)
      candidate=dest/r['id']
      if r.get('reviewed_hover') and (r.get('pixel_hints')=='semantic' or r.get('_render_pixel_hints')):
       hint_files={d:'/runs/'+(candidate/f'{d}-pixel-hinted.png').relative_to(RUNS).as_posix() for d in j[3]}
       overlay_files={d:'/runs/'+(candidate/f'{d}-pixel-hints.png').relative_to(RUNS).as_posix() for d in j[3]}
       included=r.get('pixel_hints')=='semantic'
       item['pixel_hints']=dict(mode='semantic',base_sheet=item['sheet'],hinted_sheet=rows['pixel-hinted'],overlay_sheet=rows['pixel-hints'],overlay_files=overlay_files,hinted_files=hint_files,sheet_size=rendered['size'],details={},included=included)
       if included:item.update(production_sheet=rows['pixel-hinted'],production_images=hint_files)
      elif not r.get('reviewed_hover') and all((candidate/f'{d}-pixel-hinted.png').is_file() for d in j[3]):
       add_hint_sheets(item,r,candidate,{d:candidate/f'{d}-pixel-hinted.png' for d in j[3]},
                       {d:candidate/f'{d}-pixel-hints.png' for d in j[3]},
                       {role:{d:candidate/f'{d}-hint-{role}.png' for d in j[3]}
                        for role in ('roof-marker','fittings')})
      item.setdefault('production_sheet',item['sheet']);item.setdefault('production_images',item['images']);items.append(item)
     with LOCK:state['items'].extend(items);state['done']+=len(items)
     continue
    for r in j[2]:
     candidate_records=[x for x in result['records'] if x['cls']==r['id']]
     paths={x['heading']:'/runs/'+(dest/x['file']).relative_to(RUNS).as_posix() for x in candidate_records}
     sheet=dest/'sheets'/(r['id']+'.png')
     base_paths={d:RUNS/p[6:] for d,p in paths.items()}
     hint_records=[x for x in candidate_records if 'pixel_hint_overlay' in x]
     layout=review_layout(base_paths,*([{x['heading']:dest/x['pixel_hint_applied'] for x in hint_records}] if hint_records else []))
     dims=write_sheet(base_paths,sheet,layout=layout)
     public_recipe={k:v for k,v in r.items() if not k.startswith('_render_')}
     item=dict(recipe=public_recipe,images=paths,sheet='/runs/'+sheet.relative_to(RUNS).as_posix(),sheet_size=dims,geometry=result['geometry'][r['id']+'/P-adaptive'])
     if candidate_records and 'navigation_plan' in candidate_records[0]:
      item['navigation_plan']=candidate_records[0]['navigation_plan']
      item['design_warnings']=sorted({w for rec in candidate_records for w in rec.get('design_warnings',[])})
     asset=result.get('hulls_by_recipe',{}).get(r['id'])
     if asset is not None and 'derived_asset_dir' in asset:
      relative=asset['derived_asset_dir']
      item['hull_asset']=dict(frozen_id=r['hull_id'],profile=asset['profile'],derived_asset_dir=(dest/relative).relative_to(folder).as_posix() if relative else None)
     if 'overlays' in r and not r.get('barge_reviewed'):
      rows=write_layer_sheets([x for x in result['records'] if x['cls']==r['id']],dest,dest/'overlay-rows'/r['id'],layout=layout);item['layer_sheets']={k:'/runs/'+v.relative_to(RUNS).as_posix() for k,v in rows.items()};item['equipment_geometry']=result['deck_equipment'][r['id']+'/P-adaptive'];item['sheet']=item['layer_sheets']['composite']
     if hint_records:
      add_hint_sheets(item,r,dest/'sheets'/r['id'],
                      {x['heading']:dest/x['pixel_hint_applied'] for x in hint_records},
                      {x['heading']:dest/x['pixel_hint_overlay'] for x in hint_records},
                      {role:{x['heading']:dest/x['pixel_hint_details'][role] for x in hint_records}
                       for role in hint_records[0]['pixel_hint_details']},layout=layout)
     item.setdefault('production_sheet',item['sheet']);item.setdefault('production_images',item['images']);items.append(item)
    with LOCK:state['items'].extend(items);state['done']+=len(items)
   if export:
    # A single unambiguous production output per candidate, alongside the
    # original base, overlays and diagnostic layers for editing.
    import shutil
    for item in state['items']:
     production=folder/'production'/item['recipe']['id'];production.mkdir(parents=True,exist_ok=True)
     shutil.copyfile(RUNS/item['production_sheet'][6:],production/'sheet.png')
     for d,url in item['production_images'].items():shutil.copyfile(RUNS/url[6:],production/(d+'.png'))
    out=folder/'export.zip'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
     for p in folder.rglob('*'):
      if p.is_file() and p!=out:z.write(p,p.relative_to(folder))
     for hid in groups:
      root=ROOT/'vocabulary/hulls'/hid
      for p in root.iterdir():
       if p.is_file():z.write(p,Path('frozen-hulls')/hid/p.name)
     z.write(ROOT/'vocabulary/primitives.json','vocabulary/primitives.json')
     z.write(ROOT/'vocabulary/grammars.json','vocabulary/grammars.json')
     if any(r.get('hover') for r in recipes):z.write(ROOT/'vocabulary/hovercraft.json','vocabulary/hovercraft.json')
     if any(r.get('steam_working') for r in recipes):z.write(ROOT/'vocabulary/steam-working.json','vocabulary/steam-working.json')
     if any(r.get('fishing') for r in recipes):z.write(ROOT/'vocabulary/fishing.json','vocabulary/fishing.json')
     if any(r.get('deck_cargo') for r in recipes):z.write(ROOT/'vocabulary/deck-cargo.json','vocabulary/deck-cargo.json')
     z.writestr('manifest.json',json.dumps(dict(state,status='complete',download=f'/runs/{jid}/export.zip'),indent=2))
     z.writestr('frozen-hulls/catalog.json',json.dumps([h for h in HULLS if h['id'] in groups],indent=2))
    state['download']=f'/runs/{jid}/export.zip'
   state['status']='complete'
  except Exception as e:
   traceback.print_exc();state['status']='error';state['error']=str(e)
  finally:write_json(folder/'manifest.json',state)
 threading.Thread(target=run,daemon=True).start();return jid

def overlay_options(r,q,old=None):
 source=old or {};cfg=q.get('overlays',source.get('overlays',r.get('overlays',{}) if r.get('ropax') or r.get('barge_reviewed') or r.get('frozen_freight') or r.get('mail_packet') or r.get('collier_reviewed') or r.get('steam_working') else {}))
 r['overlays']={k:bool(cfg.get(k,False)) for k in ('hatches','gear','masts')}
 if r.get('hover'):
  r['overlays']['gear']=False;r['overlays']['masts']=False
 if r.get('deck_cargo'):r['overlays']['masts']=False
 if r.get('steam_pax'):
  r['overlays']['hatches']=False;r['overlays']['gear']=False
 hint=q.get('pixel_hints',source.get('pixel_hints','semantic'))
 if hint not in (True,False,'semantic','off'):raise ValueError('Invalid pixel hint mode')
 r['pixel_hints']='semantic' if hint in (True,'semantic') and (not r.get('hover') or r.get('reviewed_hover')) else 'off'
 r['deck_colour']=q.get('deck_colour',source.get('deck_colour',r.get('deck_colour','warm')))
 if r.get('frozen_freight') and r['family']=='reefer':r['deck_colour']='grey'
 if r['deck_colour'] not in ('warm','grey'):raise ValueError('Invalid deck colour')
 style=q.get('decal_style',source.get('decal_style',r.get('decal_style','standard')))
 if r.get('steam_pax'):
  style='grouped-bays'
 if style not in ('standard','grouped-bays'):raise ValueError('Invalid decal style')
 if style=='grouped-bays' and r['family'] not in ('mail','pax'):
  raise ValueError('Grouped bays require a mail or passenger house')
 if style!='standard':r['decal_style']=style
 else:r.pop('decal_style',None)
 if r.get('house_graph') and style!='standard':
  r['house_graph']['decal_style']=style
 elif r.get('house_graph'):
  r['house_graph'].pop('decal_style',None)
 if q.get('working_massing',source.get('working_massing',False)) and not r.get('working_massing'):
  from src.house_design.working_boats import apply_massing
  h=next(h for h in HULLS if h['id']==r['hull_id'])
  if (r['family']=='barge' and h.get('house_library')) or (r.get('fishing') and not r.get('steam_working')):
   spec=json.loads((ROOT/'vocabulary/hulls'/h['id']/'spec.json').read_text())
   apply_massing(r,spec)
   r['working_massing']=True
 for k in ('hatch_seed','gear_seed','mast_seed'):r[k]=source.get(k,0)
 return r

def read_recipe(jid,rid):
 if not re.fullmatch('[a-f0-9]{16}',jid):raise ValueError('Invalid run')
 return next(r for r in json.loads((RUNS/jid/'recipes.json').read_text()) if r['id']==rid)
class Handler(BaseHTTPRequestHandler):
 def send_json(self,value,status=200):
  data=json.dumps(value).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def serve(self,p):
  if not p.is_file():self.send_error(404);return
  data=p.read_bytes()
  if p.parent==ROOT/'ui' and p.suffix=='.html':
   from .navigation import with_navigation
   data=with_navigation(data.decode('utf-8'),urlsplit(self.path).path).encode('utf-8')
  self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(str(p))[0] or 'application/octet-stream');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_GET(self):
  p=urlsplit(self.path).path
  if p=='/':return self.serve(ROOT/'ui/index.html')
  if p=='/primitives':return self.serve(ROOT/'ui/primitives.html')
  if p=='/equipment':return self.serve(ROOT/'ui/equipment.html')
  if p=='/meshes':
   self.send_response(302);self.send_header('Location','/components');self.end_headers();return
  if p in ('/materials','/decals','/components','/specimens'):return self.serve(ROOT/'ui/composition.html')
  if p in ('/api/composition/materials','/api/composition/decals','/api/composition/components','/api/composition/specimens'):
   from src.composition.catalogue import catalogue
   return self.send_json(catalogue(p.rsplit('/',1)[-1]))
  if p.startswith('/composition-previews/'):
   dest=(ROOT/'composition-previews'/p[len('/composition-previews/'):]).resolve()
   if dest.is_relative_to((ROOT/'composition-previews').resolve()):return self.serve(dest)
  if p.startswith('/equipment-previews/'):
   dest=(ROOT/'equipment-previews'/p[len('/equipment-previews/'):]).resolve()
   if dest.is_relative_to((ROOT/'equipment-previews').resolve()):return self.serve(dest)
  if p=='/deck-cargo':return self.serve(ROOT/'ui/deck-cargo.html')
  if p=='/deck-cargo-catalogue':return self.serve(ROOT/'vocabulary/deck-cargo.json')
  if p.startswith('/deck-cargo-review/'):
   dest=(ROOT/'review/v057'/p[len('/deck-cargo-review/'):]).resolve()
   if dest.is_relative_to((ROOT/'review/v057').resolve()):return self.serve(dest)
  if p=='/fishing':return self.serve(ROOT/'ui/fishing.html')
  if p=='/fishing-review':return self.serve(ROOT/'review/v054/fishing-1x.png')
  if p=='/fishing-catalogue':return self.serve(ROOT/'vocabulary/fishing.json')
  if p=='/hovercraft':return self.serve(ROOT/'ui/hovercraft.html')
  if p=='/hover-catalogue':return self.serve(ROOT/'vocabulary/hovercraft.json')
  if p.startswith('/hover-review/'):
   dest=(ROOT/'review/v05'/p[len('/hover-review/'):]).resolve()
   if dest.is_relative_to((ROOT/'review/v05').resolve()):return self.serve(dest)
  if p=='/hulls':return self.serve(ROOT/'ui/hulls.html')
  if p.startswith('/hull-previews/'):
   dest=(ROOT/'review/v03/hulls'/p[len('/hull-previews/'):]).resolve()
   if dest.is_relative_to((ROOT/'review/v03/hulls').resolve()):return self.serve(dest)
  if p.startswith('/primitive-previews/'):
   dest=(ROOT/'primitive-previews'/p[len('/primitive-previews/'):]).resolve()
   if dest.is_relative_to((ROOT/'primitive-previews').resolve()):return self.serve(dest)
  if p=='/api/catalog':return self.send_json(dict(families=FAMILIES,hulls=HULLS,sizes=SIZES,headings=DIRS,preview_headings=PREVIEW_HEADINGS))
  if p.startswith('/api/job/'):
   jid=p.rsplit('/',1)[-1]
   if not re.fullmatch('[a-f0-9]{16}',jid):return self.send_error(404)
   if jid in JOBS:return self.send_json(JOBS[jid])
   manifest=RUNS/jid/'manifest.json'
   if manifest.exists():return self.send_json(json.loads(manifest.read_text()))
   return self.send_error(404)
  if p.startswith('/runs/'):
   dest=(RUNS/p[6:]).resolve()
   if dest.is_relative_to(RUNS.resolve()):return self.serve(dest)
  return self.send_error(404)
 def do_POST(self):
  try:
   size=int(self.headers.get('Content-Length','0'))
   if size>100000:raise ValueError('Request too large')
   q=json.loads(self.rfile.read(size));p=urlsplit(self.path).path
   if p=='/api/generate':
    g=int(q['generation']);f=q['family'];n=q['size'];count=int(q['count']);seed=int(q['seed']);strength=float(q.get('strength',1));choice=q.get('hull','auto')
    if g not in (2,3,4) or f not in FAMILIES or not 1<=count<=24 or not 0<=strength<=2:raise ValueError('Invalid configuration')
    ns=tuple(v for v in SIZES if compatible(g,f,v)) if n=='all' else (int(n),)
    if not ns:raise ValueError('No compatible sizes')
    if len(ns)>1 and count>8:raise ValueError('Full range: max 8 per size')
    if any(v not in SIZES for v in ns):raise ValueError('Invalid size')
    rs=[overlay_options(generate(g,f,v,choice,seed,i,strength,wing_policy="mixed"),q) for v in ns for i in range(count)]
    headings=DIRS if q.get('all_headings') else PREVIEW_HEADINGS
    return self.send_json({'job':start_job(rs,headings)})
   if p=='/api/reroll':
    old=read_recipe(q['run'],q['id']);seed=int(q['seed']);choice=old['hull_id'] if q.get('keep_hull',True) else (old['hull_selection'] if old.get('hull_selection','').startswith('archetype:') or old.get('hull_selection')=='continuous' else 'auto');r=generate(old['generation'],old['family'],old['length_px'],choice,seed,old['ordinal'],float(q.get('strength',1)),wing_policy="mixed");r['id']=old['id'];overlay_options(r,q,old);return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
   if p=='/api/reroll-batch':
    refs=q['items'];seed=int(q['seed']);strength=float(q.get('strength',1))
    if not 1<=len(refs)<=48 or not 0<=strength<=2:raise ValueError('Invalid reroll batch')
    rs=[]
    for x in refs:
     old=read_recipe(x['run'],x['id']);choice=old['hull_id'] if q.get('keep_hull',True) else (old['hull_selection'] if old.get('hull_selection','').startswith('archetype:') or old.get('hull_selection')=='continuous' else 'auto')
     r=generate(old['generation'],old['family'],old['length_px'],choice,seed,old['ordinal'],strength,wing_policy="mixed");r['id']=old['id'];overlay_options(r,q,old);rs.append(r)
    return self.send_json({'job':start_job(rs,DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
   if p=='/api/reroll-overlay':
    r=read_recipe(q['run'],q['id']);layer=q['layer']
    if r.get('deck_cargo'):
     deck_cargo.reroll(r,layer,int(q['seed']));return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
    if layer=='windows' and (r.get('steam_mail') or r.get('mail_packet')):
     from src.house_design.steam_mail import reroll
     reroll(r,int(q['seed']));return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
    if layer=='windows' and r.get('steam_pax'):
     from src.house_design.steam_glazing import reroll
     reroll(r,int(q['seed']));return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
    if layer=='windows' and r.get('ferry_house'):
     from src.house_design.ferry import reroll_glazing
     reroll_glazing(r,int(q['seed']))
     return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
    if layer=='windows' and r.get('fishing'):
     import random
     r['window_style']=random.Random(int(q['seed'])).choice([v for v in fishing.WINDOWS if v!=r['window_style']]);return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
    if layer=='windows' and r.get('hover'):
     import random
     options=hovercraft.WINDOWS if r['family']=='hover-pax' else hovercraft.WINDOWS[:3];r['window_style']=random.Random(int(q['seed'])).choice([v for v in options if v!=r['window_style']])
     if r['family']=='hover-utility' and r.get('reviewed_hover'):r['utility_glazing']={'divided':'reviewed','small-panes':'small-panes','wraparound':'wraparound'}[r['window_style']]
     return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
    if r.get('steam_working'):
     raise ValueError('Steam working equipment is fixed to its arrangement; reroll the vessel')
    if r.get('hover'):
     raise ValueError('Hovercraft: only windows can be rerolled independently; cargo proxy follows working deck')
    if r.get('barge_reviewed'):
     raise ValueError('Reviewed barge fittings use fixed placements')
    if r.get('mail_packet'):
     raise ValueError('Mail packet equipment is fixed to the arrangement; reroll the vessel')
    if r.get('collier_reviewed'):
     raise ValueError('Reviewed collier holds and mast positions are fixed; reroll the whole vessel')
    if r.get('frozen_freight'):
     raise ValueError('Frozen freight equipment uses fixed placements; reroll the whole vessel')
    if layer=='windows':
     h=next(x for x in HULLS if x['id']==r['hull_id'])
     if r['family']!='barge' or not h.get('house_library'):raise ValueError('Window reroll requires a revised inland barge')
     r['helm_window_style']=inland_windows.reroll(h['archetype'],r['length_px'],int(q['seed']),r.get('helm_window_style','legacy'))
     r['helm_window_seed']=int(q['seed'])
     return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
    key={'hatches':'hatch_seed','gear':'gear_seed','masts':'mast_seed'}.get(layer)
    if not key:raise ValueError('Invalid overlay')
    overlay_options(r,q,dict(r));r[key]=int(q['seed']);r['overlays'][layer]=True
    return self.send_json({'job':start_job([r],DIRS if q.get('all_headings') else PREVIEW_HEADINGS)})
   if p=='/api/inspect':
    r=read_recipe(q['run'],q['id']);return self.send_json({'job':start_job([r],DIRS)})
   if p=='/api/pixel-hints':
    r=read_recipe(q['run'],q['id'])
    if r.get('hover') and not r.get('reviewed_hover'):raise ValueError('Pixel hints are unavailable for legacy hovercraft')
    r['_render_pixel_hints']='semantic'
    return self.send_json({'job':start_job([r],DIRS)})
   if p=='/api/preview-sheet':
    r=read_recipe(q['run'],q['id']);folder=RUNS/q['run'];manifest=json.loads((folder/'manifest.json').read_text());it=next(i for i in manifest['items'] if i['recipe']['id']==r['id']);paths=it['images']
    if r.get('hover') or r.get('fishing') or r.get('deck_cargo'):return self.send_json({'sheet':it['sheet'],'sheet_size':it['sheet_size']})
    dest=folder/r['hull_id']/'sheets'/(r['id']+'.png');dims=write_sheet({d:RUNS/v[6:] for d,v in paths.items()},dest);return self.send_json({'sheet':'/runs/'+dest.relative_to(RUNS).as_posix(),'sheet_size':dims})
   if p=='/api/export':
    refs=q['items'];
    if not 1<=len(refs)<=48:raise ValueError('Select 1–48 candidates')
    rs=[]
    for i,x in enumerate(refs):
     r=read_recipe(x['run'],x['id'])
     if x.get('pixel_hints',r.get('pixel_hints')=='semantic'):
      if r.get('hover') and not r.get('reviewed_hover'):raise ValueError('Pixel hints are unavailable for legacy hovercraft')
      r['pixel_hints']='semantic'
     else:r['pixel_hints']='off'
     r['id']=f'{r["id"]}-export{i:02d}'
     if r.get('house_graph',{}).get('kind')=='resolved-house':r['house_graph']['candidate']=r['id']
     rs.append(r)
    return self.send_json({'job':start_job(rs,DIRS,True)})
   self.send_error(404)
  except Exception as e:self.send_json({'error':str(e)},400)
def main():
 global WORKERS,BATCH_SIZE
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--workers',type=int,default=4);p.add_argument('--batch-size',type=int,default=2);p.add_argument('--no-browser',action='store_true');args=p.parse_args();WORKERS=max(1,args.workers);BATCH_SIZE=max(1,args.batch_size);url=f'http://127.0.0.1:{args.port}';server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler);print('Ahab:',url,flush=True)
 from src.composition.check import check
 check()
 if not args.no_browser:webbrowser.open(url)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:
  server.server_close()
  if POOL is not None:POOL.shutdown(cancel_futures=True)
if __name__=='__main__':main()
