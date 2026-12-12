"""Compare production rasters across Ahab releases; thresholds are provisional."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw
from tests.compare_releases import Studio, normalized

HEADINGS = ('N','NE','E','SE','S','SW','W','NW')
LEVEL = {'exact':0,'minor':1,'review':2,'regression':3}


def palette_lab(palette):
    rgb=np.array(list(palette),dtype=float).reshape(256,3)/255
    rgb=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    t=(rgb@np.array([[.4124564,.2126729,.0193339],[.3575761,.7151522,.1191920],[.1804375,.0721750,.9503041]]))/[.95047,1,1.08883]
    d=6/29
    f=np.where(t>d**3,np.cbrt(t),t/(3*d*d)+4/29)
    return np.column_stack((116*f[:,1]-16,500*(f[:,0]-f[:,1]),200*(f[:,1]-f[:,2])))


def cluster(mask):
    remaining=set(zip(*np.nonzero(mask))); largest=0
    while remaining:
        todo=[remaining.pop()]; n=0
        while todo:
            y,x=todo.pop(); n+=1
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    p=(y+dy,x+dx)
                    if p in remaining:
                        remaining.remove(p); todo.append(p)
        largest=max(largest,n)
    return largest


def measure(a,b,palette,ramps=()):
    if a.shape!=b.shape: raise ValueError(f'canvas changed: {a.shape} -> {b.shape}')
    change=a!=b; sil=(a!=0)^(b!=0); interior=change&~sil
    n,k,s=map(int,(((a!=0)|(b!=0)).sum(),change.sum(),sil.sum()))
    lab=palette_lab(palette); de=np.linalg.norm(lab[a[interior]]-lab[b[interior]],axis=1)
    allowed={(x,y) for ramp in ramps for x in ramp for y in ramp}
    same_ramp=all((int(x),int(y)) in allowed for x,y in zip(a[interior],b[interior]))
    c=cluster(change); high=int((de>=15).sum())
    if not k: status='exact'
    elif k>max(8,.05*n) or s>max(2,.01*n) or c>8 or high>max(2,.01*n): status='regression'
    elif not s and k<=min(4,max(1,int(.005*n))) and c<=2 and same_ramp and np.all(de<=5): status='minor'
    else: status='review'
    transitions=Counter(zip(map(int,a[interior]),map(int,b[interior])))
    return dict(transitions=[dict(before=x,after=y,pixels=v) for (x,y),v in sorted(transitions.items())],status=status,occupied=n,changed=k,changed_pct=round(100*k/max(n,1),3),silhouette=s,largest_cluster=c,high_contrast=high,delta_e76_max=round(float(de.max()),2) if len(de) else 0,same_approved_ramp=same_ramp)



def systematic_findings(rows):
    """Repeated directed palette transitions are review signals, not semantic proof."""
    seen=defaultdict(set)
    for row in rows:
        for t in row.get('transitions', []):
            seen[(t['before'],t['after'])].add(row['heading'])
    return [dict(before=a,after=b,headings=sorted(h)) for (a,b),h in sorted(seen.items()) if len(h)>=2]


def contact_difference(a,b,old,new,palette):
    """Actual renderer contact overlays, not inferred from nearby palette colours.

    Only compare baseline contact locations. An absent overlay is lack of
    evidence, not a zero mask. Changed coverage alone is a review signal.
    """
    if old is None or new is None:
        return dict(status='unchecked',reason='Missing contact overlay evidence')
    if a.shape!=b.shape or a.shape!=old.shape or a.shape!=new.shape:
        raise ValueError('Contact evidence canvas mismatch')
    mask=old!=0
    if not mask.any():return dict(status='unchecked',reason='No baseline contact pixels')
    # The overlay contains only pixels changed by the final contact pass.
    if not np.array_equal(a[mask],old[mask]) or not np.array_equal(b[new!=0],new[new!=0]):
        return dict(status='unchecked',reason='Contact overlay not present in production raster')
    lab=palette_lab(palette)
    brighter=mask&(lab[b,0]>lab[a,0]+1e-6)&(b!=0)
    lost=mask&(new==0)
    changed=mask&(a!=b)
    return dict(status='review' if changed.any() or lost.any() else 'exact',
                baseline_pixels=int(mask.sum()), changed=int(changed.sum()),
                lightened=int(brighter.sum()), lost_overlay=int(lost.sum()))


def summarize_systematic(cases):
    """Report recurrence across comparable family/generation cases and headings."""
    groups=defaultdict(list)
    for c in cases:
        if 'error' in c or not c.get('headings'):continue
        r=c['request'];groups[(r['generation'],r['family'])].append(c)
    results=[]
    for (g,f),group in sorted(groups.items()):
        seen=defaultdict(set); contact=[]
        for c in group:
            for h in c['headings']:
                for t in h.get('transitions',[]):seen[(t['before'],t['after'])].add(c['case'])
            if any(h.get('contact',{}).get('lightened',0) for h in c['headings']):contact.append(c['case'])
        repeated=[dict(before=a,after=b,cases=sorted(names)) for (a,b),names in sorted(seen.items()) if len(names)>=2]
        if repeated or contact:results.append(dict(generation=g,family=f,repeated_transitions=repeated,lightened_contact_cases=contact))
    return results


def classify_case(entry):
    status=max((h['status'] for h in entry['headings']),key=LEVEL.get)
    entry['systematic_transitions']=systematic_findings(entry['headings'])
    contact=[h['heading'] for h in entry['headings'] if h.get('contact',{}).get('status')=='review']
    entry['contact_review_headings']=contact
    if (entry['systematic_transitions'] or contact or entry.get('recipe_changed_keys')) and LEVEL[status]<LEVEL['review']:
        status='review'
    return status


def contact_overlay(studio,item,heading,palette):
    hints=item.get('pixel_hints',{})
    path=hints.get('details',{}).get('funnel-contact',{}).get('files',{}).get(heading)
    return decode(studio.get(path),palette) if path and hints.get('included') else None


def decode(data,palette):
    with Image.open(io.BytesIO(data)) as im:
        if im.mode!='P' or im.info.get('transparency')!=0 or im.getpalette()[:768]!=list(palette):
            raise ValueError(f'format {im.mode} {im.size} alpha={im.info.get("transparency")} palette={im.getpalette()[:768]==list(palette) if im.mode=="P" else False}')
        return np.array(im)


def sheet(pairs,palette,path,scale=3,labels=('Baseline','Candidate')):
    rgb=np.array(list(palette),dtype=np.uint8).reshape(256,3)
    height,width=pairs[0][1].shape
    if any(a.shape!=(height,width) or b.shape!=(height,width) for _,a,b,_ in pairs):
        height=max(a.shape[0] for _,a,b,_ in pairs); width=max(a.shape[1] for _,a,b,_ in pairs)
    w,h=width*scale,height*scale; col=max(w+10,180); row=h+24
    out=Image.new('RGB',(3*col+12,len(pairs)*row+26),'#eeeeee'); draw=ImageDraw.Draw(out)
    for j,label in enumerate((*labels,'Diff (yellow/red/cyan)')): draw.text((6+j*col,6),label,fill='black')
    for i,(d,a,b,m) in enumerate(pairs):
        y=26+i*row; draw.text((6,y),f'{d}: {m["status"]}, {m["changed"]}px, silhouette {m["silhouette"]}px',fill='black')
        aa=rgb[a].copy(); aa[a==0]=210
        bb=rgb[b].copy(); bb[b==0]=210
        diff=(aa*.32+150).clip(0,255).astype(np.uint8)
        diff[(a!=b)&(a!=0)&(b!=0)]=[255,210,0]; diff[(a!=0)&(b==0)]=[240,30,40]; diff[(a==0)&(b!=0)]=[0,190,220]
        for j,p in enumerate((aa,bb,diff)):
            out.paste(Image.fromarray(p).resize((p.shape[1]*scale,p.shape[0]*scale),Image.Resampling.NEAREST),(6+j*col,y+18))
    out.save(path)


def hull_hashes(studio,catalog,ident):
    h=next(h for h in catalog['hulls'] if h['id']==ident)
    p=studio.root/'vocabulary'/'hulls'/ident
    actual={name:hashlib.sha256((p/name).read_bytes()).hexdigest() for name in h['sha256']}
    if actual!=h['sha256']: raise ValueError('frozen hull checksum mismatch')
    return actual


def matrix(catalog):
    return {(h['generation'],f,h['length_px']) for h in catalog['hulls'] for f in h['families']}


def run(args):
    args.output.mkdir(parents=True,exist_ok=True)
    if (args.output/'report.json').exists(): raise ValueError('use a fresh output folder')
    ramps=json.loads(args.ramps.read_text()) if args.ramps else []
    if not isinstance(ramps,list) or any(not isinstance(r,list) or any(type(i)!=int or not 1<=i<=255 for i in r) for r in ramps): raise ValueError('ramps must be lists of nonzero palette indices')
    report={'policy':'provisional v2; repeated transitions and funnel-contact overlay evidence','ramps':ramps,'cases':[], 'inputs':{role:hashlib.sha256(p.read_bytes()).hexdigest() for role,p in [('baseline',args.baseline),('candidate',args.candidate)]}}
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        studios=[]
        for role,path in [('baseline',args.baseline),('candidate',args.candidate)]:
            root=Path(tmp)/role
            with ZipFile(path) as archive: archive.extractall(root)
            studio=Studio(root/'ahab-ui'); studio.start(stack); studios.append(studio)
        a,b=studios; catalogs=[json.loads(s.get('/api/catalog')) for s in studios]
        palettes=[(s.root/'data/ttd-dos.act').read_bytes() for s in studios]
        if len(palettes[0])!=768 or palettes[0]!=palettes[1]: raise ValueError('palette changed')
        palette=palettes[0]
        old,new=map(matrix,catalogs); report['removed_cases']=sorted(old-new); report['added_cases']=sorted(new-old)
        cases=[(int(g),f,int(n)) for g,f,n in (c.split(':') for c in args.case)] if args.case else sorted(old)
        pool=stack.enter_context(ThreadPoolExecutor(max_workers=2))
        for g,f,n in cases:
            for seed in args.seeds:
                request=dict(generation=g,family=f,size=n,count=args.count,seed=seed,hull=args.hull,strength=args.strength,all_headings=True,deck_colour=args.deck_colour,overlays=dict(hatches=True,gear=True,masts=True))
                prefix=f'g{g}-{f}-{n}-seed{seed}'
                try:
                    jobs=[pool.submit(st.job,'generate',request) for st in studios]
                    batches=[{i['recipe']['ordinal']:i for i in j.result()['items']} for j in jobs]
                    if any(set(batch)!=set(range(args.count)) for batch in batches):raise ValueError('Missing or unexpected recipe ordinals')
                except Exception as exc:
                    report['cases'].append(dict(case=prefix,request=request,status='regression',error=str(exc),headings=[]))
                    print(prefix,'regression',str(exc),flush=True)
                    (args.output/'report.json').write_text(json.dumps(report,indent=2));continue
                for ordinal in range(args.count):
                    name=prefix if args.count==1 else f'{prefix}-ordinal{ordinal}'
                    entry=dict(case=name,request=request,ordinal=ordinal,headings=[]); report['cases'].append(entry)
                    try:
                        items=[batch[ordinal] for batch in batches]
                        recipes=[normalized(i['recipe']) for i in items]
                        entry['recipe_changed_keys']=sorted(k for k in recipes[0].keys()|recipes[1].keys() if recipes[0].get(k)!=recipes[1].get(k) or (k in recipes[0])!=(k in recipes[1]))
                        ids=[r['hull_id'] for r in recipes]
                        if ids[0]!=ids[1] or hull_hashes(a,catalogs[0],ids[0])!=hull_hashes(b,catalogs[1],ids[1]): raise ValueError('selected frozen hull changed')
                        entry['hull']=ids[0]; pairs=[]
                        for d in HEADINGS:
                            aa,bb=[decode(st.get(i['production_images'][d]),palette) for st,i in zip(studios,items)]
                            m=measure(aa,bb,palette,ramps)
                            if m['changed']:
                                old_contact,new_contact=[contact_overlay(st,i,d,palette) for st,i in zip(studios,items)]
                                m['contact']=contact_difference(aa,bb,old_contact,new_contact,palette)
                            entry['headings'].append(dict(heading=d,**m)); pairs.append((d,aa,bb,m))
                        entry['status']=classify_case(entry)
                        if args.all_sheets or entry['status']!='exact': sheet(pairs,palette,args.output/(name+'.png'),args.scale)
                    except Exception as exc: entry.update(status='regression',error=str(exc))
                    print(name,entry['status'],entry.get('error',''),flush=True)
                    (args.output/'report.json').write_text(json.dumps(report,indent=2))
    report['systematic_across_cases']=summarize_systematic(report['cases'])
    recurring={name for group in report['systematic_across_cases'] for t in group['repeated_transitions'] for name in t['cases']}
    for c in report['cases']:
        if c['case'] in recurring and c['status']=='minor':c['status']='review'
    statuses=[c['status'] for c in report['cases']]; report['summary']={k:statuses.count(k) for k in LEVEL}
    (args.output/'report.json').write_text(json.dumps(report,indent=2)); print(report['summary'])
    return 2 if 'regression' in statuses or report['removed_cases'] else 1 if ('review' in statuses or 'minor' in statuses or report['added_cases']) else 0


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path); p.add_argument('candidate',type=Path); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--case',action='append',default=[],help='generation:family:length (repeat; default all baseline combinations)')
    p.add_argument('--seeds',type=int,nargs='+',default=[19,23,123]); p.add_argument('--ramps',type=Path)
    p.add_argument('--count',type=int,choices=range(1,25),default=1,help='ordinals per seed')
    p.add_argument('--hull',default='auto');p.add_argument('--strength',type=float,default=1);p.add_argument('--deck-colour',choices=['warm','grey'],default='warm')
    p.add_argument('--all-sheets',action='store_true'); p.add_argument('--scale',type=int,choices=[1,2,3,4,5,6,8],default=3)
    raise SystemExit(run(p.parse_args()))
