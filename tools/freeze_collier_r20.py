"""Import approved R20 deck profiles from the R20 study directory.
Usage: python -m tools.freeze_collier_r20 /path/to/collier-r20
Preserves R19 plan sweeps and reviewed architecture variants.
"""
import copy, hashlib, json, sys, shutil, re, html, math
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.paths import APP_ROOT as ROOT
from src.hull import HEADING_DEGREES,W,H
from src.mesh import trace
from src.pixel_hints import paint
from src.palette import load_palette
from src.house_design import collier_g2 as C
from src.house_design.passenger import graph_from_parts
from src.house_design.resolved import build_resolved_parts
from src.house_design.operations import top
from src.house_design.collier_donors import donor_arrangements

PLANS={80:('E','B'),96:('E','A'),112:('A','E'),128:('A',)}
LABELS={'A':'A-short-3','B':'B-short-2','E':'E-plant-2'}
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def freeze_arrangement(recipe):
    """Store the reviewed funnel once, without duplicating the graph as a preview."""
    stored = copy.deepcopy(recipe)
    parts = build_resolved_parts(stored['house_graph'])
    if parts != stored.pop('preview_parts'):
        raise ValueError('Graph and collier preview disagree')
    stack = next(node['part'] for node in stored['house_graph']['nodes']
                 if node['id'] == 'funnel-stack')
    if stack.get('funnel_finish') == 'r21-h':
        raise ValueError('Funnel dimensions already frozen')
    cx, cy, z, radius, _ = stack['cylinder']
    roof = max(top(p) for p in parts if p['name'] in ('wheelhouse', 'crown-bridge'))
    stack.update(cylinder=[cx, cy, z, radius * 1.45, roof + 2 - z], funnel_finish='r21-h')
    return stored


def render(s,m,ids,head,scale,breaks):
    n=s['length_px'];centre=np.array([n/128,s['beam']/2,0.]);cam=np.array([np.sqrt(.75)/np.sqrt(2),-np.sqrt(.75)/np.sqrt(2),.5]);right=np.array([1,1,0])/np.sqrt(2);up=np.cross(cam,right)
    sx,sy=np.meshgrid((np.arange(W)+.5-W/2)/64,(H/2-np.arange(H)-.5)/64);origins=np.array([centre[0],centre[1],.43])+sx[...,None]*right+sy[...,None]*up+cam*3
    a=math.radians(HEADING_DEGREES[head]);co,si=math.cos(a),math.sin(a);rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
    vv=m.vertices.copy();vv[:,:,0]=centre[0]+(vv[:,:,0]-centre[0])*scale;nn=m.normals.copy();nn[:,:,0]/=scale;nn/=np.linalg.norm(nn,axis=2,keepdims=True)
    rm=SimpleNamespace(vertices=(vv-centre)@rot.T+centre,normals=nn@rot.T,materials=m.materials,component_ids=ids)
    d,normal,_,hit=trace(rm,origins,-cam,affine_grid=True);loc=(origins-np.where(hit!=0,d,0)[...,None]*cam-centre)@rot;loc[...,0]/=scale;loc=(loc+centre)*64
    pix=paint(hit,normal,loc,s['draft']*64,s['deck_z']*64,generation=2,heading=head,breaks=breaks)
    im=Image.fromarray(pix,'P');im.putpalette(load_palette());im.info['transparency']=0;return im

def freeze(job):
    n,lab,study=job;oldid=f'collier-g2-{n}-r19';hid=f'collier-g2-{n}-r20-{lab.lower()}'
    old=ROOT/'vocabulary/hulls'/oldid;src=Path(study)/str(n)/LABELS[lab];p=ROOT/'vocabulary/hulls'/hid;p.mkdir(exist_ok=True)
    for name in ('mesh.npz','surface_ids.npy','spec.json','profile.json','headings.json'):shutil.copyfile(src/name,p/name)
    spec=json.loads((p/'spec.json').read_text());assert spec==json.loads((old/'spec.json').read_text()),hid
    m=json.loads((p/'profile.json').read_text());orig=json.loads((old/'profile.json').read_text());assert m['profile_z']==orig['profile_z']
    m.pop('submerged_triangles',None);m.pop('max_deck_profile_error',None);dump(p/'profile.json',m)
    idx=json.loads((p/'headings.json').read_text());mesh=SimpleNamespace(**dict(np.load(p/'mesh.npz',allow_pickle=False)));ids=np.load(p/'surface_ids.npy')
    for h in idx['sprites']:
        hd=h['heading'];im=render(spec,mesh,ids,hd,h['scale'],m['breaks']);im.save(p/(hd+'.png'),transparency=0)
        if (src/(hd+'.png')).exists():assert np.array_equal(np.array(im),np.array(Image.open(src/(hd+'.png')))),(hid,hd)
        bounds=im.convert('RGBA').getbbox();h.update(bounds=list(bounds),width=bounds[2]-bounds[0],height=bounds[3]-bounds[1],file=hid+'/'+hd+'.png')
    dump(p/'headings.json',idx)
    bases=donor_arrangements(n);ref=json.loads((src/'recipe.json').read_text());count=len(ref['study_equal_holds'])
    ref_by={q['name']:q for q in ref['preview_parts']};base_by={q['name']:q for q in bases[0]['preview_parts']}
    dx=ref_by['bridge-island']['box'][0]-base_by['bridge-island']['box'][0];old_aft=base_by['aft-machinery']['box'][0];extra=old_aft-ref_by['aft-machinery']['box'][0]
    rs=[];s=dict(spec,_mesh=str(p/'mesh.npz'),_hull_dir=str(p),_collier_reviewed_hull=True)
    for base in bases:
        r=copy.deepcopy(base)
        for q in r['preview_parts']:
            name=q['name']
            if name in ('bridge-island','wheelhouse') or name.startswith(('bridge-wing','deck-rail','intermediate','promenade','crown','gallery')):
                if 'box' in q:q['box'][0]+=dx;q['box'][1]+=dx
                if 'poly' in q:q['poly']=[[x+dx,y] for x,y in q['poly']]
                if 'r13_stair' in q:q['r13_stair'][0]+=dx;q['r13_stair'][1]+=dx
            if extra and name=='aft-machinery':
                q['box'][0]-=extra;q['poly']=[[x-extra if abs(x-old_aft)<1e-7 else x,y] for x,y in q['poly']]
            if extra and name.startswith('aft-rail-') and abs(q['box'][0]-old_aft)<.2:
                # Extend the actual forward rail return, not only its bounding box.
                fore=q['box'][0];q['poly']=[[x-extra if x<=fore+.80+1e-8 else x,y] for x,y in q['poly']]
                xx,yy=np.asarray(q['poly']).T;q['box'][:4]=[float(xx.min()),float(xx.max()),float(yy.min()),float(yy.max())]
            if 'collier_profile' in q:q['collier_profile']=np.c_[m['profile_x'],m['profile_z']].tolist()
        r['study_equal_holds']=copy.deepcopy(ref['study_equal_holds']);r['collier_layout']=copy.deepcopy(ref['collier_layout'])
        r.update(hull_id=hid,grammar_version=20,collier_layout_variant=lab,reviewed_arrangement=lab+' / '+r['reviewed_arrangement'])
        r['house_graph']=graph_from_parts(r,r['preview_parts'],dict(**r['collier_layout'],support=[[q['on'],q['id']] for q in base['house_graph']['nodes']]))
        assert C.check(s,r);assert build_resolved_parts(r['house_graph'])==r['preview_parts'];xs,z,w=C.profile(s)
        hs=r['study_equal_holds'];assert len(hs)==count;assert len({round(b-a,7) for a,b,_,_ in hs})==1
        for a,b,ww,_ in hs:assert ww<=np.min(np.interp(np.r_[a,xs[(xs>a)&(xs<b)],b],xs,w))-.25
        rs.append(r)
    dump(ROOT/'vocabulary/collier-g2'/f'{n}-r20-{lab.lower()}.json',[freeze_arrangement(r) for r in rs])
    sh=Image.new('RGB',(900,109),(205,211,214));dr=ImageDraw.Draw(sh);dr.text((4,2),hid,fill='black')
    for j,h in enumerate(idx['sprites']):
        im=Image.open(p/(h['heading']+'.png')).convert('RGBA');im=im.crop(im.getbbox());sh.paste(im,(j*112+(112-im.width)//2,21+(88-im.height)//2),im)
    sh.save(ROOT/'review/v03/hulls'/f'{hid}.png')
    print(hid,len(rs),'arrangements',flush=True)
    return dict(id=hid,generation=2,length_px=n,status='frozen — R20 '+lab,description='Short forecastle; original R19 hull sweep; '+str(count)+' equal holds',profile_version=2,deck_profile='continuous',auto_eligible=True,archetype='steam collier',families=['bulker'],collier_reviewed=True,collier_layout_variant=lab,paint_sweep_id=oldid,sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.iterdir()) if f.is_file()})

def main():
    study=sys.argv[1];file=ROOT/'vocabulary/hulls/catalog.json';catalog=json.loads(file.read_text());catalog=[h for h in catalog if not h.get('collier_layout_variant')]
    with ProcessPoolExecutor(max_workers=4) as pool:new=list(pool.map(freeze,[(n,lab,study) for n,plans in PLANS.items() for lab in plans]))
    for h in catalog:
        if h.get('collier_reviewed') and h['length_px'] in PLANS:h.update(auto_eligible=False,superseded_by=[q['id'] for q in new if q['length_px']==h['length_px']])
    dump(file,catalog+new)
    file=ROOT/'ui/hulls.html';text=re.sub(r'<tr><td>collier-g2-.*?</tr>','',file.read_text());rows=[]
    for h in catalog+new:
        if h.get('collier_reviewed'):
            id=h['id'];rows.append(f'<tr><td>{id}<br>{html.escape(h["status"])}<br>{html.escape(h["description"])}<br>{"Automatic" if h["auto_eligible"] else "Explicit selection"}</td><td><img src="/hull-previews/{id}.png" width="900" height="109" alt="{id}"></td></tr>')
    file.write_text(text.replace('</table>',''.join(rows)+'</table>'))
if __name__=='__main__':main()
