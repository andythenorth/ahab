"""Ferry role policies for subdividing upperworks, helms and exhausts."""
import copy
from shapely.geometry import Point, box as clip_box
from shapely.affinity import scale as poly_scale
from ..render_variants import rect
from ..component_geometry import translate_vertical
from .operations import rng, footprint, top, bottom, from_polygon
from .semantics import component_role
def split(nodes,name,n,f,seed):
    old=next(x for x in nodes if x['id']==name);p=old['part'];a,b,l,r,z0,z1=p['box'];poly=footprint(p)
    kids=[q for q in nodes if q['on']==name]; bridges=[q for q in kids if component_role(q).value=='wheelhouse']; stacks=[q for q in kids if component_role(q).value=='funnel']
    # Cut only in gaps between supported masses; never cut a bridge or exhaust footprint.
    gen=rng(seed,f,n,'saloon');drop=gen.choice([.9,1.25,1.6]) if n>=80 else gen.choice([.75,1.0]);drop=min(drop,z1-z0-2.45)
    inset=gen.choice([.84,.91,.95]); ratio=gen.choice([.33,.5,.66]); span=b-a
    if drop<.45:return nodes,'unsplit: storey too shallow'
    if f=='bidi':
        if len(bridges)==2:
            left=bridges[0]['part']['box'][1]+.8;right=bridges[-1]['part']['box'][0]-.8
            cut=min(a+span*.33,left+(right-left)*.18);cut=max(left,cut);cut=min(cut,a+span*.39)
            # Full-height end pavilions; lower central saloon supports the exhaust.
            segments=[(a,cut,0,'fore-pavilion'),(cut,a+b-cut,drop,'central-return'),(a+b-cut,b,0,'aft-pavilion')]
        else:
            br=bridges[0]['part']['box'];left=max(a+span*.22, max(q['part']['cylinder'][0]+q['part']['cylinder'][3]+.5 for q in stacks if q['part']['cylinder'][0]<(a+b)/2));right=br[0]-.7
            if right-left<.6:return nodes,'unsplit: side helm/stack clearance'
            cut=left+(right-left)*ratio
            segments=[(a,cut,drop,'fore-return'),(cut,a+b-cut,0,'central-saloon'),(a+b-cut,b,drop,'aft-return')]
    else:
        left=max(q['part']['box'][1] for q in bridges)+.7;right=min(q['part']['cylinder'][0]-q['part']['cylinder'][3]-.55 for q in stacks)
        if right-left<.9:return nodes,'unsplit: bridge/stack clearance'
        cut=left+(right-left)*ratio
        segments=[(a,cut,0,'forward-saloon'),(cut,b,drop,'aft-return')]
    if min(y-x for x,y,_,_ in segments)<3.5:return nodes,'unsplit: short return'
    # Keep both ends of the lane-side saloon at their original transverse centre.
    # Narrowing the return cannot reduce the clear vehicle lane.
    replacements=[]
    for x,y,d,tag in segments:
        shape=poly.intersection(clip_box(x,l-1,y,r+1))
        if shape.geom_type!='Polygon' or shape.area<5:return nodes,'unsplit: plan too small'
        if d:
            shape=poly_scale(shape,xfact=1,yfact=inset,origin=(0,(l+r)/2))
        nm=name+'-'+tag;part=from_polygon(p,shape,z0,z1-d,nm)
        if d and n>=80:part['ferry_decal']['roof']='grey' if gen.random()<.5 else 'warm'
        replacements.append(dict(id=nm,on=old['on'],part=part,semantic_role=component_role(old).value))
    # Re-anchor dependants to the new roof. Existing bridge overhang is intentional.
    changed=copy.deepcopy(kids)
    for child in changed:
        q=child['part'];fp=footprint(q);px=fp.centroid.x
        parent=max(replacements,key=lambda v:footprint(v['part']).intersection(fp).area)
        pp=parent['part'];overlap=footprint(pp).intersection(fp).area/fp.area
        if overlap < (.52 if 'box' in q else .91):return nodes,'unsplit: inadequate support'
        if 'box' in q:
            if q['box'][0]<pp['box'][0]-.45 or q['box'][1]>pp['box'][1]+.45:return nodes,'unsplit: bridge straddles joint'
        translate_vertical(q,top(pp)-z1)
        child['on']=parent['id']
    byid={x['id']:x for x in changed};out=[]
    for q in nodes:
        if q['id']==name:out.extend(replacements)
        else:out.append(byid.get(q['id'],q))
    return out,' / '.join(tag for _,_,_,tag in segments)

def vary_bridge(nodes,n,f,seed):
    gen=rng(seed,f,n,'bridge');form=gen.choice(['low-wide','tall-compact','visor']);by={q['id']:q for q in nodes};new=[]
    for node in nodes:
        p=node['part'];new.append(node)
        if component_role(node).value!='wheelhouse':continue
        parent=by[node['on']]['part'];a,b,l,r,z0,z1=p['box'];cx=(a+b)/2;cy=(l+r)/2
        # End-mounted and central helms remain at their authored anchors.
        if form=='tall-compact':
            if f=='bidi' and 'fore' not in node['id'] and 'aft' not in node['id']:a+=.35;b-=.35
            elif 'aft' in node['id']:a+=.65
            else:b-=.65
            l+=.30;r-=.30;z1+=.65
        elif form=='low-wide':
            # Do not widen the bridge into the lane on the open side-house ferry.
            z1-=.35
            if f!='bidi' or n>80:
                l-=.18;r+=.18
            if 'aft' in node['id']:a=max(parent['box'][0]+.3,a-.55)
            elif f=='bidi' and node['id']=='wheelhouse':a-=.28;b+=.28
            else:b=min(parent['box'][1]-.4,b+.55)
        else:
            z1+=.15
        p['box']=[a,b,l,r,z0,z1];p['ch']=min(.65,(b-a)*.15,(r-l)*.15)
        if footprint(p).intersection(footprint(parent)).area/footprint(p).area<.50:
            p['box']=[cx-(b-a)/2,cx+(b-a)/2,l+.4,r-.4,z0,z1]
        if form=='visor':
            ext=.22 if n<=64 else .38
            q=rect(node['id']+'-visor',a-ext,b+ext,l-ext,r+ext,z1-.08,z1+(.45 if n<=64 else .62),.45)
            q.update(ferry_decal=dict(role='visor',roof='grey'),house_decals=dict(study=True,roof='study'))
            new.append(dict(id=q['name'],on=node['id'],part=q,semantic_role='bridge-visor'))
    return new,form

def vary_exhaust(nodes,n,f,seed):
    gen=rng(seed,f,n,'exhaust');form=gen.choice(['slender','stout','casing']);new=[];by={q['id']:q for q in nodes}
    for node in nodes:
        p=node['part']
        if 'cylinder' not in p:new.append(node);continue
        parent=by[node['on']]['part'];x,y,z,r,h=p['cylinder'];fp=footprint(parent);clear=fp.boundary.distance(Point(x,y)) if fp.covers(Point(x,y)) else 0
        if form=='slender':r*=.86;h+=.75
        elif form=='stout':r*=1.20;h=max(2.5,h-.28)
        else:
            rr=min(r+.4,clear-.10);ll=min(r+1.0,x-parent['box'][0]-.12,parent['box'][1]-x-.12)
            if rr>r+.12 and ll>r+.12 and n>=64:
                q=rect(node['id']+'-casing',x-ll,x+ll,y-rr,y+rr,top(parent)-.08,top(parent)+.9,.25)
                if fp.intersection(footprint(q)).area/footprint(q).area>.95:
                    q.update(ferry_decal=dict(role='service',roof='grey'),house_decals=dict(study=True,roof='study'))
                    new.append(dict(id=q['name'],on=node['on'],part=q,semantic_role='service'));node['on']=q['name'];z+=.9;h=max(2.5,h-.45)
        r=max(.65,min(r,clear-.06));p['cylinder']=[x,y,z,r,h];new.append(node)
    return new,form
