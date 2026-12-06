from final_round import *
from src.house_design.operations import rng
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data/ahab_gcv_ideal')
OUT=Path(__file__).parent
SEEDS=(11,23,42,67)

def seeded(s,old,n,seed):
 r=copy.deepcopy(old);r.update(id=f'gcv-seed-{seed}',seed=seed,overlays=dict(hatches=True,gear=True,masts=True));l=r['house_graph']['layout'];p={v['name']:v for v in r['preview_parts']};poop=p['poop'];cy=s['beam']*SCALE/2;z=s['deck_z']*SCALE;B=2*cy
 hr,br,er,gr,sr=[rng(seed,'gcv',n,role) for role in ('lower-house','bridge','holds','gear','service')];rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];hw=(rings[:,-1,1]-rings[:,0,1])/2
 oldbase=p['accommodation'];oldwh=p['wheelhouse'];f=p['funnel-1'];rad=f['cylinder'][3];a=oldbase['box'][0]+hr.uniform(0,.9);end=max(v['box'][1] for v in p.values() if v['name'] in ('accommodation','aft-casing'))-hr.uniform(0,.65);span=end-a;wl=(oldwh['box'][1]-oldwh['box'][0])*br.uniform(.84,1.0);whend=a+.35+wl;service=sr.random()<.65 and n>=80
 minlen=wl+2*rad+2.0+(2.9 if service else 0);split=hr.random()<.65 and span-minlen>3.4;be=min(end-3.4,a+max(span*hr.uniform(.65,.82),minlen)) if split else end
 def loft(name,a,b,z0,z1,w,kind):
  xx=np.unique(np.r_[a,xs[(xs>a)&(xs<b)],b]);ww=np.maximum(np.interp(xx,xs,hw)*w-.15,.02);q=shell(name,xx,ww,cy,z0,z1);q.update(finish='Ivory',house_decals={'roof':'steam-deck'},gcv_paint=dict(kind=kind,outline=np.c_[xx,cy-ww,cy+ww].tolist(),inset=.65,style='W'));return q
 base=loft('accommodation',a,be,top(poop)-.07,top(oldbase)+hr.uniform(-.2,.3),hr.uniform(.74,.92),'base');ww=B*br.uniform(.43,.61);h=top(oldwh)-bottom(oldwh)
 while ww>2.5:
  c=.45;wh=shell('wheelhouse',[a+.35,a+.35+c,whend-c,whend],[ww/2-.2,ww/2,ww/2,ww/2-.2],cy,top(base)-.07,top(base)+h-.07);wh.update(finish='Ivory',house_decals=dict(facade='wheelhouse',roof='steam-roof',lights=False))
  if footprint(base).buffer(.025).covers(footprint(wh)):break
  ww-=.15
 else:raise ValueError('bridge fit')
 for want in ([True,False] if service else [False]):
  for rr in (rad,rad*.9,rad*.8):
   slots=[float(x) for x in np.arange(whend+rr+.3+(2.9 if want else 0),be-rr-.1,.12) if footprint(base).buffer(.025).covers(Point(x,cy).buffer(rr,quad_segs=12))]
   if slots:break
  if slots:break
 else:raise ValueError(('stack fit',n,seed))
 fx=slots[0];f['cylinder']=[fx,cy,top(base)-.07,rr,h+gr.uniform(4.5,6.3)];parts=[p['forecastle'],poop,base,wh];edges=[['hull','forecastle'],['hull','poop'],['poop','accommodation'],['accommodation','wheelhouse']]
 if split:parts.append(loft('aft-casing',be+.12,end,top(poop)-.07,top(poop)+hr.uniform(1.6,2.7),hr.uniform(.58,.78),'casing'));edges.append(['poop','aft-casing'])
 if want:
  sw=ww*.67;svc=deck_gear.rect('service-room',whend+.2,fx-rr-.2,cy-sw/2,cy+sw/2,top(base)-.07,top(base)+h*.57,.15);svc.update(finish='Ivory',house_decals={'roof':'steam-deck'})
  if footprint(base).buffer(.025).covers(footprint(svc)):parts.append(svc);edges.append(['accommodation','service-room'])
 parts.append(f);edges.append(['accommodation','funnel-1']);by={q['name']:q for q in parts}
 for pa,ch in edges:
  if pa!='hull':assert footprint(by[pa]).buffer(.04).covers(footprint(by[ch])) and abs(top(by[pa])-bottom(by[ch]))<.16,(n,seed,ch)
 assert span<=l['gen3_house_length']+3.1
 a,b=r['study_equipment']['spans'][0];cnt=er.choice({44:[1],64:[1,1,2],80:[2,2,2,2,1],96:[2],112:[2,2,3],128:[2,3,3]}[n]);mode=gr.choice({1:['F','A','F'],2:['C','FA','FC'],3:['CC','FC','CA']}[cnt]);mode='F' if n==44 else mode
 if n==96:mode=gr.choice(['FA','FA','C'])
 weights=[1.] if cnt==1 else er.choice([[.5,.5],[.382,.618],[.618,.382]]) if cnt==2 else er.choice([[.3,.4,.3],[.27,.38,.35],[.33,.33,.34]])
 left=3.2 if 'F' in mode else .5;right=3.2 if 'A' in mode else .5;gap=3.2 if 'C' in mode else 1.8;avail=b-a-left-right-(cnt-1)*gap
 if avail*min(weights)<4:weights=[1/cnt]*cnt
 assert avail*min(weights)>3,(n,seed,cnt,avail);holds=[];pos=a+left
 for w in weights:holds.append([pos,pos+avail*w]);pos+=avail*w+gap
 slots=[]
 if 'F' in mode:slots.append((a+1.1,[0]))
 if 'C' in mode:
  for j in (range(cnt-1) if mode=='CC' else [gr.randrange(cnt-1)]):slots.append(((holds[j][1]+holds[j+1][0])/2,[j,j+1]))
 if 'A' in mode:slots.append((b-1.1,[cnt-1]))
 masts=[];height=max(top(f)-z+1,r['study_equipment']['mast_height'])
 for i,(x,targets) in enumerate(slots):
  mh=height*gr.uniform(.91,1.10)*(1 if i==0 else gr.uniform(.8,.97));targets=targets if len(targets)==1 or gr.random()<.8 else [gr.choice(targets)];booms=[]
  for j in targets:
   if gr.random()<.1:continue
   L,R=holds[j];booms.append([x+((L+R)/2-x)*gr.uniform(.78,1.08),mh*gr.uniform(.56,.82)])
  masts.append(dict(x=x,height=mh,booms=booms))
 r['preview_parts']=parts;r['study_equipment'].update(holds=holds,masts=masts,count=cnt,layout=mode,width=er.uniform(.68,.78),coaming=er.uniform(1.1,1.5));l.update(support=edges,enclosed_house_length=span,house_length=span,bridge_length=wl,bridge_floor=bottom(wh)-z,bridge_roof=top(wh)-z,funnel_above_bridge=top(f)-top(wh),first_storey_count=1+int(split),bridge_width=ww,service_room='service-room' in by,hold_count=cnt,mast_layout=mode);r['house_graph']=graph_from_parts(r,parts,l);build_resolved_parts(r['house_graph']);return r

def eq(s,r,parts):
 e=r['study_equipment'];n=s['length_px'];z=s['deck_z']*SCALE;B=s['beam']*SCALE;cy=B/2;o=r['overlays'];rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];ww=rings[:,-1,1]-rings[:,0,1];hs=[];sol=[];lines=[];masts=[];R=deck_gear.rect
 for j,(a,b) in enumerate(e['holds']):
  w=min(B*e['width'],min(np.interp(np.linspace(a,b,24),xs,ww))-.9);c=cy-w/2;d=cy+w/2;t=z+e['coaming'];rim=.65;assert w>3
  if o['hatches']:hs.extend([R(f'cover-{j}',a+rim,b-rim,c+rim,d-rim,z-.08,t-.12,.12),R(f'coaming-{j}-p',a,b,c,c+rim,z-.08,t+.04),R(f'coaming-{j}-s',a,b,d-rim,d,z-.08,t+.04),R(f'coaming-{j}-f',a,a+rim,c+rim,d-rim,z-.08,t+.04),R(f'coaming-{j}-a',b-rim,b,c+rim,d-rim,z-.08,t+.04)])
 for i,m in enumerate(e['masts']):
  x=m['x'];h=m['height']
  if o['masts']:masts.append(([x,cy,z],[x,cy,z+h],1 if n<=64 else 2,65))
  if o['gear']:
   sol.append(R(f'mast-step-{i}',x-.65,x+.65,cy-.6,cy+.6,z-.08,z+.65,.15))
   for reach,hh in m['booms']:lines.append(([x,cy,z+h*.25],[reach,cy,z+hh],1,66))
 return dict(hatches=hs,gear_solids=sol,gear_lines=lines,mast_lines=masts,styles=[e['layout']],hatch_ramp=[105,107,108,109],coaming_ramp=[5,6,8,10])

def run(n):
 root=OUT/str(n);root.mkdir(exist_ok=True);src=SRC/str(n);s=json.loads((src/'spec.json').read_text());idx=json.loads((src/'headings.json').read_text());old=json.loads((src/'final-recipe.json').read_text());rs=[seeded(s,old,n,k) for k in SEEDS];no=copy.deepcopy(rs[2]);no['id']+='-no-hatch';no['overlays']['hatches']=False;no['house_graph']['candidate']=no['id'];rs.append(no)
 for name,v in [('spec',s),('headings',idx),('source-recipe',old),('recipes',rs)]: (root/(name+'.json')).write_text(json.dumps(v,indent=2))
 deck_gear.make=eq;render_variants.paint_faces=hybrid_paint;task((s,idx,rs,['SW','S'],root/'native'));print(n,'done',flush=True)

def sheets():
 for heading in ('SW','S'):
  cw=151;rh=70;lw=60;im=Image.new('RGB',(lw+5*cw,28+6*rh),(211,219,222));d=ImageDraw.Draw(im)
  for j,label in enumerate(['Seed 11','Seed 23','Seed 42','Seed 67','42 / no holds']):d.text((lw+j*cw+5,5),label,fill='black')
  for i,n in enumerate(SIZES):
   d.text((5,28+i*rh+21),f'{n}px',fill='black')
   for j,k in enumerate([str(k) for k in SEEDS]+['42-no-hatch']):
    path=OUT/str(n)/'native/sprites/g2/P-adaptive/pixel-hints'/f'gcv-seed-{k}-{n}-{heading}.png';a=Image.open(path).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,28+i*rh+(rh-a.height)//2),a)
  im.save(OUT/f'seed-{heading}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(OUT/f'seed-{heading}-2x.png')
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(run,SIZES))
 sheets()
