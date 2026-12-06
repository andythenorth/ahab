"""Disposable native Ahab GCV stern placement study. Run from baseline checkout."""
from seeded import *
import hashlib
OUT=Path(__file__).parent
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else OUT/'source'
LENGTHS=(96,112,128)
MODES=('shift','truncate','short-terrace')

def candidate(s,old,mode):
 r=copy.deepcopy(old);n=s['length_px'];seed=r['seed'];rng_a=rng(seed,'gcv',n,'aft-placement');jitter=rng_a.uniform(-.35,.35)
 p={q['name']:q for q in r['preview_parts']};base=p['accommodation'];a=base['box'][0];e=max(q['box'][1] for q in p.values() if q['name'] in ('accommodation','aft-casing'))
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2];hw=(rings[:,-1,1]-rings[:,0,1])/2;cy=s['beam']*SCALE/2;z=s['deck_z']*SCALE
 if mode=='shift':
  dx=min(2.7+(n-96)*.072+jitter,n-3.8-e);ne=e+dx;na=a+dx
 elif mode=='truncate':
  dx=5.0+(n-96)*.10+jitter;na=a+dx;ne=min(e+1.4+jitter,n-4.3)
 else:
  ne=n-(2.7+jitter);dx=ne-e;na=a+dx
 assert dx>1.5 and ne>na
 # Keep upper parts and their spacing unchanged. Shorten the trailing casing/house only.
 upper=[q for q in r['preview_parts'] if q['name'] not in ('accommodation','aft-casing')]
 for q in upper:
  if 'box' in q:
   q['box'][0]+=dx;q['box'][1]+=dx
   if 'poly' in q:q['poly']=[[x+dx,y] for x,y in q['poly']]
  else:q['cylinder'][0]+=dx
 def aft_extent(q):return q['box'][1] if 'box' in q else q['cylinder'][0]+q['cylinder'][3]
 min_end=max(map(aft_extent,upper))+.65
 orig_end=base['box'][1]
 if 'aft-casing' in p:
  be=max(min_end,na+(orig_end-a)/(e-a)*(ne-na));be=min(be,ne)
  if ne-be<2.6:be=ne
 else:be=ne
 assert be>=min_end,(n,seed,mode,be,min_end)
 def fit(oldpart,start,end,isbase):
  oa,ob,_,_,oz,ot=oldpart['box'];outline=np.array(oldpart['gcv_paint']['outline']);xx=np.unique(np.r_[start,xs[(xs>start+1e-7)&(xs<end-1e-7)],end]);query=oa+(xx-start)/(end-start)*(ob-oa);ww=np.minimum(np.interp(query,outline[:,0],(outline[:,2]-outline[:,1])/2),np.interp(xx,xs,hw)-.50)
  ds=np.interp(xx,xs,zs);target=max(ot,float(ds.max())+(2.85 if isbase else 1.45));q=shell(oldpart['name'],xx,ww,cy,float(ds.min())-.10,target);q.update({k:copy.deepcopy(v) for k,v in oldpart.items() if k not in ('box','poly','ch','window','name')});q['gcv_paint']['outline']=np.c_[xx,cy-ww,cy+ww].tolist();return q
 nb=fit(base,na,be,True);shift=top(nb)-top(base)
 for q in upper:
  if 'box' in q:q['box'][4]+=shift;q['box'][5]+=shift
  else:q['cylinder'][2]+=shift
 parts=[nb]+upper
 if 'aft-casing' in p and be<ne:parts.insert(2,fit(p['aft-casing'],be+.12,ne,False))
 by={q['name']:q for q in parts};edges=[edge for edge in r['house_graph']['layout']['support'] if edge[1] in by]
 for pa,ch in edges:
  if pa!='hull':assert footprint(by[pa]).buffer(.04).covers(footprint(by[ch])) and abs(top(by[pa])-bottom(by[ch]))<.16,(n,seed,mode,ch)
 for q in parts:
  if 'box' not in q:continue
  for x,y in list(footprint(q).exterior.coords):assert abs(y-cy)<=np.interp(x,xs,hw)+.03,(n,seed,mode,q['name'],x,y)
 # Preserve hold count, relative division and equipment clearance; expand into recovered level deck.
 eqp=r['study_equipment'];lo,hi=eqp['spans'][0];newhi=min(na-.8,r['house_graph']['layout']['poop_break']-.25);assert newhi>=hi
 holds=eqp['holds'];lengths=np.array([b-a for a,b in holds]);weights=lengths/lengths.sum();gaps=[holds[i+1][0]-holds[i][1] for i in range(len(holds)-1)];left=holds[0][0]-lo;right=hi-holds[-1][1];avail=newhi-lo-left-right-sum(gaps);nh=[];pos=lo+left
 for i,w in enumerate(weights):nh.append([pos,pos+avail*w]);pos=nh[-1][1]+(gaps[i] if i<len(gaps) else 0)
 ox=[lo]+[v for h in holds for v in h]+[hi];nx=[lo]+[v for h in nh for v in h]+[newhi]
 for m in eqp['masts']:
  m['x']=float(np.interp(m['x'],ox,nx));m['booms']=[[float(np.interp(x,ox,nx)),height] for x,height in m['booms']];assert all(not u<m['x']<v for u,v in nh);assert all(abs(m['x']-v)>.5 for pair in nh for v in pair)
 eqp.update(spans=[[lo,newhi]],holds=nh)
 l=r['house_graph']['layout'];l.update(support=edges,cargo_reserve=[lo,newhi],cargo_length=newhi-lo,house_length=ne-na,enclosed_house_length=ne-na,bridge_floor=bottom(by['wheelhouse'])-z,bridge_roof=top(by['wheelhouse'])-z,first_storey_count=1+int('aft-casing' in by),aft_mode=mode,house_start=na,house_end=ne,stern_terrace=n-ne,house_shift=dx,base_deck_range=[float(np.interp(na,xs,zs)),float(np.interp(be,xs,zs))]);r.update(id=f'gcv-aft-{seed}-{mode}',preview_parts=parts);r['house_graph']=graph_from_parts(r,parts,l);build_resolved_parts(r['house_graph']);return r

def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);p=OUT/str(n);p.mkdir(exist_ok=True);old=json.loads((SRC/str(n)/'recipes.json').read_text())[:4];rs=[candidate(s,r,m) for r in old for m in MODES];
 # Render two contrasting seeds per size, plus one hatch-disabled recipe.
 chosen=[r for r in rs if r['seed'] in (42,67)];no=copy.deepcopy(chosen[1]);no['id']+='-no-hatch';no['overlays']['hatches']=False;no['house_graph']['candidate']=no['id'];chosen.append(no)
 for name,v in [('recipes',rs),('rendered-recipes',chosen),('spec',{k:v for k,v in s.items() if not k.startswith('_')}),('headings',idx)]: (p/(name+'.json')).write_text(json.dumps(v,indent=2))
 frozen=Path(s['_hull_dir']);data={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(frozen.iterdir()) if f.is_file()};identity=dict(hull_id=h['id'],triangles=len(np.load(s['_mesh'])['vertices']),sha256=data);assert identity==json.loads((SRC/str(n)/'hull-identity.json').read_text());(p/'hull-identity.json').write_text(json.dumps(identity,indent=2));print(n,'validated',flush=True)
 deck_gear.make=eq;render_variants.paint_faces=hybrid_paint;task((s,idx,chosen,['SW','S','NE'],p/'native'));print(n,'rendered',flush=True)

def sheets():
 for heading in ('SW','S','NE'):
  cw=151;rh=70;lw=88;cols=['Previous','Shift aft','Truncated','Short terrace'];im=Image.new('RGB',(lw+4*cw,24+6*rh),(211,219,222));d=ImageDraw.Draw(im)
  for j,label in enumerate(cols):d.text((lw+j*cw+5,5),label,fill='black')
  for i,(n,seed) in enumerate((n,seed) for n in LENGTHS for seed in (42,67)):
   d.text((5,24+i*rh+18),f'{n}px / {seed}',fill='black')
   for j,mode in enumerate(['control']+list(MODES)):
    path=(SRC if j==0 else OUT)/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/((f'gcv-seed-{seed}' if j==0 else f'gcv-aft-{seed}-{mode}')+f'-{n}-{heading}.png')
    if not path.exists():continue
    a=Image.open(path).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,24+i*rh+(rh-a.height)//2),a)
  im.save(OUT/f'aft-{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'aft-{heading}-2x.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as ex:list(ex.map(run,LENGTHS))
 sheets()
