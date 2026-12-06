from refine import *
PHI=(1+5**.5)/2
SELECT={44:'I',64:'I',80:'J',96:'K',112:'J',128:'K'}
def candidate(s,old,n,k,style):
 r=copy.deepcopy(next(v for v in old if v['id']=='gcv-'+dict(I='F',J='H',K='G')[k]));r['id']=f'gcv-{k}-{style}';ps=r['preview_parts'];p={v['name']:v for v in ps};fore,poop,base,wh,stack=[p[x] for x in ('forecastle','poop','accommodation','wheelhouse','funnel-1')];z=s['deck_z']*SCALE;B=s['beam']*SCALE;cy=B/2
 rise=dict(I=.55,J=1.25,K=.65)[k]+(.3 if n>=96 else 0);base['box'][5]+=rise;wh['box'][4]+=rise;wh['box'][5]+=rise+.45;stack['cylinder'][2]+=rise
 for factor in (1.14,1.08,1.):
  q=copy.deepcopy(wh);poly=np.array(q['poly']);poly[:,1]=cy+(poly[:,1]-cy)*factor;q['poly']=poly.tolist();q['box'][2:4]=[float(poly[:,1].min()),float(poly[:,1].max())]
  if footprint(base).buffer(.025).covers(footprint(q)):wh.update(q);break
 wh['house_decals']=dict(facade='wheelhouse',roof='steam-roof',lights=False)
 target=top(wh)+dict(I=3.0,J=4.2,K=3.3)[k]+(n-44)/84;stack['cylinder'][4]=target-bottom(stack);stack['cylinder'][3]*=.96
 f=({44:.20,64:.18,80:.16,96:.17,112:.145,128:.15}[n]+dict(I=.015,J=-.005,K=.025)[k])*n
 rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];hw=(rings[:,-1,1]-rings[:,0,1])/2;xx=np.unique(np.r_[.025,xs[(xs>.025)&(xs<f)],f]);ww=np.maximum(np.interp(xx,xs,hw)-.025,.015)
 fore.update(shell('forecastle',xx,ww,cy,z-.13,top(fore)+dict(I=.15,J=.65,K=.3)[k]));fore['gcv_paint']['outline']=np.c_[xx,cy-ww,cy+ww].tolist()
 for v in ps:v['finish']=style
 a=f+1.;b=poop['box'][0]-1.;mode='single' if n<=64 else 'centre' if k=='J' or (k=='I' and n in (80,112)) else 'ends';split=1/PHI if k=='J' else 1-1/PHI if k=='K' else .5;mh=min(23.8,max(11.,(target-z)*dict(I=1.27,J=1.40,K=1.31)[k]));r['study_equipment']=dict(spans=[[a,b]],pipes=[],layout=mode,split=split,mast_height=mh,finish=style)
 l=r['house_graph']['layout'];l.update(cargo_reserve=[a,b],bridge_floor=bottom(wh)-z,bridge_roof=top(wh)-z,branch=k,finish=style,hold_split=split,mast_height=mh,funnel_above_bridge=target-top(wh),cargo_length=b-a);r['house_graph']=graph_from_parts(r,ps,l);build_resolved_parts(r['house_graph']);hullfp=Polygon(np.vstack([np.c_[xs,cy-hw],np.c_[xs[::-1],cy+hw[::-1]]])).buffer(0)
 for v in ps:assert footprint(v).is_valid and hullfp.buffer(.08).covers(footprint(v)),(n,k,v['name'])
 for pa,ch in l['support']:
  if pa!='hull':assert footprint(p[pa]).buffer(.04).covers(footprint(p[ch])) and abs(bottom(p[ch])-top(p[pa]))<.16,(n,k,ch)
 assert b-a>8
 return r

def gear(s,r,parts):
 e=r.get('study_equipment',{});
 if 'layout' not in e:return neutral(s,r,parts)
 a,b=e['spans'][0];n=s['length_px'];z=s['deck_z']*SCALE;B=s['beam']*SCALE;cy=B/2;h=e['mast_height'];span=b-a;mode=e['layout'];rings=np.asarray(hull_rings(s))*SCALE;xs=rings[:,0,0];ww=rings[:,-1,1]-rings[:,0,1];hs=[];ls=[];sol=[]
 def cover(l,u):
  w=min(B*.75,float(np.min(np.interp(np.linspace(l,u,24),xs,ww)))-.9);assert u-l>3 and w>3;hs.append(deck_gear.rect('cover',l,u,cy-w/2,cy+w/2,z-.08,z+1.3,.30))
 def mast(x,hh,ends):
  ls.append(([x,cy,z],[x,cy,z+hh],1 if n<=64 else 2,65));sol.append(deck_gear.rect('mast-step',x-.65,x+.65,cy-.6,cy+.6,z-.08,z+.65,.15))
  for end in ends:ls.append(([x,cy,z+hh*.28],[end,cy,z+hh*.76],1,66))
 if mode=='single':cover(a+2.6,b-.4);mast(a+.7,h,[a+span*.59])
 else:
  m=a+span*e['split'];gap=2.8 if mode=='centre' else 1.9
  if mode=='centre':cover(a+.4,m-gap/2);cover(m+gap/2,b-.4);mast(m,h,[a+span*.15,b-span*.14])
  else:cover(a+2.4,m-gap/2);cover(m+gap/2,b-2.4);mast(a+.65,h,[a+span*.32]);mast(b-.65,h*.85,[b-span*.29])
 hr,cr={'Ivory':([6,8,9,10],[5,6,8,9]),'Ochre':([106,108,109,110],[71,72,73,74]),'Slate':([5,7,8,9],[5,6,7,8])}[e['finish']];return dict(hatches=hs,gear_solids=sol,gear_lines=ls,mast_lines=[],styles=[mode],hatch_ramp=hr,coaming_ramp=cr)

def finish_paint(pixels,hits,normals,world,parts,landing,**kw):
 windows=native_paint(pixels,hits,normals,world,parts,landing,**kw);yy,xx=np.indices(hits.shape);x,y,z=world.transpose(2,0,1);shade=np.clip(np.floor((normals[...,0]*.65+normals[...,1]*.35+1)*1.45),0,2).astype(int)
 for i,p in enumerate(parts,1):
  style=p.get('finish');v=hits==i;roof=v&(normals[...,2]>.9);wall=v&~roof;d=p.get('gcv_paint',{});name=p['name']
  if not style or 'box' not in p:continue
  a,b,l,r,z0,z1=p['box'];side=v&(abs(normals[...,1])>.84)&(abs(normals[...,2])<.2)
  if name=='wheelhouse':
   pixels[wall&~windows]=np.asarray([11,13,14] if style!='Ochre' else [105,108,110])[shade[wall&~windows]];pixels[windows&v]=2;pixels[roof]=8 if style=='Slate' else 40 if style=='Ochre' else 10;pixels[wall&~windows&(z>z1-.35)]=8
  elif d:
   outline=np.asarray(d['outline']);edge=np.minimum(y-np.interp(x,outline[:,0],outline[:,1]),np.interp(x,outline[:,0],outline[:,2])-y);inner=roof&(edge>=d['inset']);deck=[109,110] if d['kind']=='hull' else [8,9] if style!='Ochre' else [109,110];pixels[roof]=141 if d['kind']=='hull' else 13;pixels[inner]=np.asarray(deck)[(xx[inner]+yy[inner])%2]
   if d['kind']!='hull':
    colors=[7,9,11] if style=='Ivory' else [105,107,109] if style=='Ochre' else [5,7,9];pixels[wall]=np.asarray(colors)[shade[wall]];pixels[wall&(z>z1-.62)]=13 if style!='Slate' else 11
    door=side&(abs(x-(a+min(2.,(b-a)*.26)))<.65)&(z>z0+.2)&(z<z0+min(2.65,(z1-z0)*.82));pixels[door]=40 if style=='Ochre' else 5;panes=side&~door&sg.row(x,a+2.,b,6.2,1.1,1.15)&(abs(z-(z0+z1)*.5)<.62);pixels[panes]=17 if style!='Slate' else 16;windows|=panes
 return windows

def job(n,out,source,roundnum):
 root=Path(out)/str(n);root.mkdir(parents=True,exist_ok=True);src=Path(source)/str(n);s=json.loads((src/'spec.json').read_text());idx=json.loads((src/'headings.json').read_text());old=json.loads((src/'recipes.json').read_text());rs=[candidate(s,old,n,k,'Ivory') for k in 'IJK'] if roundnum==1 else [candidate(s,old,n,SELECT[n],f) for f in ('Ivory','Ochre','Slate')];heads=['SW','S'] if roundnum==1 else ['SW','S','NE','N']
 for name,obj in [('spec',s),('headings',idx),(f'round{roundnum}-recipes',rs),('source-recipes',old)]: (root/(name+'.json')).write_text(json.dumps(obj,indent=2))
 deck_gear.make=gear;render_variants.paint_faces=finish_paint;task((s,idx,rs,heads,root/f'round{roundnum}'));print(n,roundnum,'done',flush=True)

def sheets(out,source,roundnum):
 out=Path(out);cw=151;rh=68;lw=60
 for h in ['SW','S'] if roundnum==1 else ['SW','S','NE','N']:
  im=Image.new('RGB',(lw+4*cw,24+6*rh),(211,219,222));d=ImageDraw.Draw(im);labels=['Gen 3 control','I / classic','J / central derrick','K / end derricks'] if roundnum==1 else ['Gen 3 control','Ivory / neutral','Ochre / timber','Slate / dark casing']
  for j,lab in enumerate(labels):d.text((lw+j*cw+3,5),lab,fill='black')
  for i,n in enumerate(SIZES):
   d.text((5,24+i*rh+18),str(n)+' px',fill='black');ids=['gcv-'+m+'-Ivory' for m in 'IJK'] if roundnum==1 else ['gcv-'+SELECT[n]+'-'+f for f in ('Ivory','Ochre','Slate')];paths=[Path(source)/str(n)/'control/sprites/g3/P-adaptive/pixel-hints'/f'gcv-gen3-{n}-{h}.png']+[out/str(n)/f'round{roundnum}/sprites/g2/P-adaptive/pixel-hints'/f'{m}-{n}-{h}.png' for m in ids]
   for j,p in enumerate(paths):
    a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox());im.paste(a,(lw+j*cw+(cw-a.width)//2,24+i*rh+(rh-a.height)//2),a)
  im.save(out/f'round{roundnum}-{h}-1x.png');im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/f'round{roundnum}-{h}-2x.png')
if __name__=='__main__':
 out,source,roundnum=sys.argv[1:4];roundnum=int(roundnum)
 with ProcessPoolExecutor(max_workers=6) as ex:list(ex.map(job,SIZES,[out]*6,[source]*6,[roundnum]*6))
 sheets(out,source,roundnum)
