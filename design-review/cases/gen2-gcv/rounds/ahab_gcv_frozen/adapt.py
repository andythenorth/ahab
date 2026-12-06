from seeded import *
import hashlib
OUT=Path(__file__).parent
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else OUT/'source'
def adapt(s,h,old):
 r=copy.deepcopy(old);n=s['length_px'];z=s['deck_z']*SCALE
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];zs=rings[:,0,2]
 def span_deck(a,b):return np.r_[np.interp(a,xs,zs),zs[(xs>a)&(xs<b)],np.interp(b,xs,zs)]
 parts=[p for p in r['preview_parts'] if p['name'] not in ('forecastle','poop')];by={p['name']:p for p in parts};oldtop=top(next(p for p in r['preview_parts'] if p['name']=='poop'))
 base=by['accommodation'];a,b=base['box'][:2];ds=span_deck(a,b)
 target=max(top(base)+(float(ds.max())-oldtop)*.55,float(ds.max())+2.85)
 shift=target-top(base);base['box'][4]=float(ds.min())-.10;base['box'][5]=target
 for p in parts:
  if p['name'] in ('wheelhouse','service-room'):p['box'][4]+=shift;p['box'][5]+=shift
  elif p['name']=='funnel-1':p['cylinder'][2]+=shift
  elif p['name']=='aft-casing':
   d=span_deck(*p['box'][:2]);height=max(1.45,top(p)-oldtop);p['box'][4]=float(d.min())-.1;p['box'][5]=float(d.max())+height
 low=np.where(abs(zs-z)<.015)[0];fore=float(xs[low[0]]);aft=float(xs[low[-1]])
 e=r['study_equipment'];oa,ob=e['spans'][0];lo=max(oa,fore+.45);hi=min(ob,a-.8,aft-.25)
 oldholds=e['holds'];oldlengths=[v-u for u,v in oldholds];weights=np.asarray(oldlengths)/sum(oldlengths);left=oldholds[0][0]-oa;right=ob-oldholds[-1][1];gaps=[oldholds[i+1][0]-oldholds[i][1] for i in range(len(oldholds)-1)];avail=hi-lo-left-right-sum(gaps)
 if avail*min(weights)<3.4:
  left=max(.5,left-.7);right=max(.5,right-.7);gaps=[max(1.8,g-.5) for g in gaps];avail=hi-lo-left-right-sum(gaps)
 if avail*min(weights)<3.4:weights=np.ones(len(weights))/len(weights)
 assert avail*min(weights)>3.0,(n,r['seed'],lo,hi,avail,weights)
 new=[];pos=lo+left
 for j,w in enumerate(weights):
  new.append([pos,pos+avail*w]);pos=new[-1][1]+(gaps[j] if j<len(gaps) else 0)
 xold=[oa]+[v for hold in oldholds for v in hold]+[ob];xnew=[lo]+[v for hold in new for v in hold]+[hi]
 for m in e['masts']:
  m['x']=float(np.interp(m['x'],xold,xnew));m['booms']=[[float(np.interp(x,xold,xnew)),hh] for x,hh in m['booms']]
  assert all(not u<m['x']<v for u,v in new)
  assert all(abs(m['x']-v)>.5 for pair in new for v in pair),(n,r['seed'],m,new)
 e.update(spans=[[lo,hi]],holds=new)
 l=r['house_graph']['layout'];edges=[['hull' if pa=='poop' else pa,ch] for pa,ch in l['support'] if ch not in ('forecastle','poop')]
 l.update(support=edges,cargo_reserve=[lo,hi],bridge_floor=bottom(by['wheelhouse'])-z,bridge_roof=top(by['wheelhouse'])-z,forecastle_break=fore,poop_break=aft,base_deck_range=[float(ds.min()),float(ds.max())],frozen_hull=True)
 r.update(hull_id=h['id'],preview_parts=parts,deck_colour='warm');r['house_graph']=graph_from_parts(r,parts,l);build_resolved_parts(r['house_graph'])
 for parent,ch in edges:
  if parent!='hull':assert footprint(by[parent]).buffer(.04).covers(footprint(by[ch])) and abs(top(by[parent])-bottom(by[ch]))<.16
 return r

def run(n):
 h=next(h for h in HULLS if h['id']==f'coastal-g2-{n}-v1');s,idx=hull_input(h);p=OUT/str(n);p.mkdir(exist_ok=True)
 old=json.loads((SRC/str(n)/'recipes.json').read_text());rs=[adapt(s,h,r) for r in old]
 for name,v in [('spec',{k:v for k,v in s.items() if not k.startswith('_')}),('headings',idx),('recipes',rs)]: (p/(name+'.json')).write_text(json.dumps(v,indent=2))
 frozen=Path(s['_hull_dir']);data={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(frozen.iterdir()) if f.is_file()};m=np.load(s['_mesh']);(p/'hull-identity.json').write_text(json.dumps(dict(hull_id=h['id'],triangles=len(m['vertices']),sha256=data),indent=2))
 deck_gear.make=eq;render_variants.paint_faces=hybrid_paint;task((s,idx,rs,['SW','S'],p/'native'));print(n,'complete',flush=True)
def sheets2():
 for heading in ('SW','S'):
  cw=151;rh=70;lw=60;im=Image.new('RGB',(lw+6*cw,28+6*rh),(211,219,222));d=ImageDraw.Draw(im)
  for j,label in enumerate(['Previous seed 42','Frozen seed 11','Frozen seed 23','Frozen seed 42','Frozen seed 67','42 / no holds']):d.text((lw+j*cw+5,5),label,fill='black')
  for i,n in enumerate(SIZES):
   d.text((5,28+i*rh+21),f'{n}px',fill='black')
   for j,k in enumerate(['42','11','23','42','67','42-no-hatch']):
    path=(SRC if j==0 else OUT)/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'gcv-seed-{k}-{n}-{heading}.png'
    if not path.exists():continue
    a=Image.open(path).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,28+i*rh+(rh-a.height)//2),a)
  im.save(OUT/f'frozen-{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'frozen-{heading}-2x.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,SIZES))
 sheets2()
