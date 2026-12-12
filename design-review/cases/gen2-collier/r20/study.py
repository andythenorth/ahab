import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import copy,json,shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from src.composer import generate,HULLS,hull_input
from src.house_design import collier_g2 as C
from src.house_design.passenger import graph_from_parts
from src.house_design.resolved import build_resolved_parts
from src.hull import hull_rings,ship_faces
from src.mesh import _face,compile_faces,mesh_save
from src.pixel_hints import classify_hull_faces
from src.render_variants import task
from hull_helpers import split,render
OUT=Path(__file__).resolve().parent
SIZES=(80,96,112,128); HEADS=('SW','E','SE','NW')
CASES={'R19':(0,False,3),'A-short-3':(.045,False,3),'B-short-2':(.045,False,2),'C-tight-3':(.045,True,3),'D-tight-2':(.045,True,2),'P-plan-only':(0,True,3),'E-plant-2':(.045,False,2),'F-tight-plant-2':(.045,True,2)}
def dump(p,x):p.write_text(json.dumps(x,indent=2))
def newmesh(spec,m):
    base=ship_faces(spec);ids=classify_hull_faces(spec,base,hull_rings);px=m['profile_x'];pz=m['profile_z']
    rings=np.asarray(hull_rings(spec))*64;xs,zs=rings[:,0,0],rings[:,0,2];water=spec['draft']*64;faces=[];surface=[]
    for face,i in zip(base,ids):
        polys=[face.xyz*64]
        for cut in px[1:-1]:polys=split(polys,0,cut)
        polys=split(polys,2,water)
        for poly in polys:
            v=poly.copy();x,z=v[:,0],v[:,2];above=z>water;old=np.interp(x,xs,zs);new=np.interp(x,px,pz);v[above,2]=water+(z[above]-water)*(new[above]-water)/(old[above]-water)
            for k in range(1,len(v)-1):
                tri=_face(v[0]/64,v[k]/64,v[k+1]/64,'metal','deck' if i==2 else 'hull',outward=face.normals[0]);
                if tri is not None:faces.append(tri);surface.append(i)
    dv=np.concatenate([f.xyz*64 for f,i in zip(faces,surface) if i==2]);assert np.max(abs(dv[:,2]-np.interp(dv[:,0],px,pz)))<1e-7
    return compile_faces(faces),np.asarray(surface,dtype=np.uint16)
def run(n):
    root=OUT/str(n);root.mkdir(exist_ok=True);base=generate(2,'bulker',n,f'collier-g2-{n}-r19',0,0,0);s,idx=hull_input(next(h for h in HULLS if h['id']==base['hull_id']));src=Path(s['_hull_dir']);meta=json.loads((src/'profile.json').read_text());a0,b0,c0,d0=meta['profile_x'][1:-1];by={p['name']:p for p in base['preview_parts']};island=by['bridge-island']['box'];end=by['aft-machinery']['box'][0]-1.25;house=island[1]-island[0];width=base['study_equal_holds'][0][2];height=base['study_equal_holds'][0][3];gap=1.5;audit=json.loads((root/'audit.json').read_text()) if (root/'audit.json').exists() else []
    for lab,(short,tight,count) in CASES.items():
        if os.getenv('R20_ROUND2') and lab not in ('E-plant-2','F-tight-plant-2'):continue
        p=root/lab;p.mkdir(exist_ok=True);r=copy.deepcopy(base);r['id']=lab;r['house_graph']['candidate']=lab;spec={k:v for k,v in s.items() if not k.startswith('_')};m=copy.deepcopy(meta)
        if lab=='R19':
            for f in src.iterdir():
                if f.is_file():shutil.copyfile(f,p/f.name)
        else:
            if tight:
                for st in spec['stations']:st[0]=float(np.interp(st[0],[0,.16,.28,1],[0,.12,.28,1]))
            if short:
                b=b0-short*n;rings=np.asarray(hull_rings(spec))*64;wx=rings[:,0,0];ww=rings[:,-1,1]-rings[:,0,1];b=max(b,float(wx[(wx<n*.35)&(ww>=width+1.0)].min()));a=b-(b0-a0)
                extra=.06*n if lab in ('E-plant-2','F-tight-plant-2') else 0
                start=b+.04;length=(end-extra-start-house-.65-.85-(gap if count==3 else 0))/count;c=start+length+.65;d=c+(d0-c0);dx=c-c0
                px=[0,a,b,c,d,n];m.update(profile_x=px,breaks=[[a,b],[c,d]],forward_well_clear_px=c-b)
                for q in r['preview_parts']:
                    if q['name'] in ('bridge-island','wheelhouse') or q['name'].startswith(('bridge-wing','deck-rail','intermediate','promenade','crown','gallery')):
                        if 'box' in q:q['box'][0]+=dx;q['box'][1]+=dx
                        if 'poly' in q:q['poly']=[[x+dx,y] for x,y in q['poly']]
                        if 'r13_stair' in q:q['r13_stair'][0]+=dx;q['r13_stair'][1]+=dx
                    if extra and q['name']=='aft-machinery':
                        old=q['box'][0];q['box'][0]-=extra;q['poly']=[[x-extra if abs(x-old)<1e-7 else x,y] for x,y in q['poly']]
                    if extra and q['name'].startswith('aft-rail-') and abs(q['box'][0]-by['aft-machinery']['box'][0])<.2:q['box'][0]-=extra
                    if 'collier_profile' in q:q['collier_profile']=np.c_[px,m['profile_z']].tolist()
                rear=c+house+.85;hs=[[start,start+length,width,height]]+[[rear+j*(length+gap),rear+j*(length+gap)+length,width,height] for j in range(count-1)]
                r['study_equal_holds']=hs;r['collier_layout'].update(fore=a,aft=by['aft-machinery']['box'][0]-extra,bridge_fraction=(c+house/2)/n,zones=[[start,start+length,1],[rear,hs[-1][1],count-1]])
            mesh,ids=newmesh(spec,m);mesh_save(mesh,p/'mesh.npz');np.save(p/'surface_ids.npy',ids);dump(p/'spec.json',spec);dump(p/'profile.json',m);dump(p/'headings.json',idx)
            for h in idx['sprites']:
                if h['heading'] in HEADS:render(spec,mesh,ids,h['heading'],h['scale'],m['breaks']).save(p/(h['heading']+'.png'),transparency=0)
            r['house_graph']=graph_from_parts(r,r['preview_parts'],dict(**r['collier_layout'],support=[[q['on'],q['id']] for q in base['house_graph']['nodes']]))
        ss=dict(spec,_mesh=str(p/'mesh.npz'),_hull_dir=str(p),_collier_reviewed_hull=True)
        assert build_resolved_parts(r['house_graph'])==r['preview_parts'];C.check(ss,r);x,z,w=C.profile(ss);hs=r['study_equal_holds'];assert len(hs)==count;assert len({round(b-a,7) for a,b,_,_ in hs})==1
        for a,b,ww,_ in hs:assert ww<=np.min(np.interp(np.r_[a,x[(x>a)&(x<b)],b],x,w))-.25
        dump(p/'recipe.json',r);result=task((ss,idx,[r],HEADS,p/'native'));dump(p/'records.json',result['records'])
        for rec in result['records']:shutil.copyfile(p/'native'/rec['pixel_hint_applied'],p/(lab+'-'+rec['heading']+'.png'))
        audit=[q for q in audit if q['id']!=lab];audit.append(dict(id=lab,size=n,hold_count=count,hold_length=round(hs[0][1]-hs[0][0],3),forecastle=round(m['breaks'][0][0],3),bridge_centre_pct=round(r['collier_layout']['bridge_fraction']*100,1),plan_tight=tight));dump(root/'audit.json',audit);print(n,lab,audit[-1],flush=True)
def sheet(heads,labels,scale,path):
    cells={}
    for n in SIZES:
      for lab in labels:
       for h in heads:
        f=OUT/str(n)/lab/(lab+'-'+h+'.png')
        if not f.exists():continue
        im=Image.open(f).convert('RGBA');im=im.crop(im.getbbox());cells[n,lab,h]=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
    cw=max(i.width for i in cells.values())+16;ch=max(i.height for i in cells.values())+14;left=144;rows=[(n,lab) for n in SIZES for lab in labels if (n,lab,heads[0]) in cells];sh=Image.new('RGB',(left+cw*len(heads),42+ch*len(rows)),(205,211,214));d=ImageDraw.Draw(sh);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14);d.text((8,4),'R20 - Bow and cargo allocation',font=font,fill='black')
    for j,h in enumerate(heads):d.text((left+j*cw+8,22),h,font=font,fill='black')
    for i,(n,lab) in enumerate(rows):
      y=42+i*ch;d.text((8,y+ch//2-8),f'{n}px / {lab}',font=font,fill='black');d.line((0,y+ch-1,sh.width,y+ch-1),fill=(170,180,185))
      for j,h in enumerate(heads):
        if (n,lab,h) not in cells:continue
        im=cells[n,lab,h];sh.paste(im,(left+j*cw+(cw-im.width)//2,y+(ch-im.height)//2),im)
    sh.save(path)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as ex:list(ex.map(run,SIZES))
    sheet(('SW','E'),list(CASES),3,OUT/'R20-comparison-3x.png');sheet(('SE','NW'),list(CASES),3,OUT/'R20-end-on-3x.png')
