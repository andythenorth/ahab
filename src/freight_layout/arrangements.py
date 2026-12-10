"""Discrete longitudinal arrangement grammar for Gen 2 packet and reefer.
Native units. The R99 hull assets are immutable. Allocate cargo bays before
building hatches and gear: no longitudinal scaling of fittings.
"""
import copy
import random
import numpy as np
from ..hull import hull_rings, SCALE
from ..deck_gear import rect
from ..frozen_freight import load
from .geometry import parts, proportions, station, wing_variant
from .joins import modify
from .stern import stern

# Deliberately different preferred stations; the outer choices retain broad variation.
STATIONS={80:(.46,.40,.505,.49),96:(.38,.36,.41,.44),112:(.51,.46,.49,.535),128:(.35,.39,.37,.42)}
PROFILES=("reference","broad-low","stepped-high")
MIN_COVER={80:6.,96:7.,112:7.,128:8.}

def layout(size, slot, kind, mode='flat', profile=0):
    s, idx, r=load(size,'A',kind)
    r=proportions(modify(r)); r['study_target']=STATIONS[size][slot]
    r=station(r,s)
    architecture(r,profile)
    r=wing_variant(r,'R118')
    r=stern(r,s,mode)
    cargo(s,r,slot,profile)
    r['freight_layout']={'slot':slot,'station':STATIONS[size][slot],'stern':mode,'round':'R124','profile':PROFILES[profile]}
    r['id']=f'R124-{size}-{kind}-{slot}-{mode}-{profile}'
    graph=r['house_graph']; prev={q['id']:q['on'] for q in graph['nodes']}; pp=parts(r)
    nodes=[]
    for p in r['preview_parts']:
        name=p['name']; parent=prev.get(name,'hull')
        if name.startswith('poop-vent-'):parent='enclosed-poop'
        if parent not in pp:parent='hull'
        nodes.append({'id':name,'on':parent,'part':copy.deepcopy(p)})
    graph['nodes']=nodes; graph['candidate']=r['id']; graph['layout'].update(house_span=pp['island']['box'][:2],station=sum(pp['island']['box'][:2])/2/size,support=[[q['on'],q['id']] for q in nodes])
    return s,idx,r

def architecture(r,profile):
    """Vary supported command and service structures, keeping their stations fixed."""
    if profile==0:return
    pp=parts(r);wh=pp["wheelhouse"]["box"];wing=pp["bridge-wing"]["box"];ac=pp["accommodation"]["box"];n=r["length_px"]
    cx=sum(wh[:2])/2;cy=sum(wh[2:4])/2
    dx=(wh[1]-wh[0])*(1.08 if profile==1 else .88)/2
    dy=(wh[3]-wh[2])*(1.08 if profile==1 else .90)/2
    wh[:2]=[max(ac[0]+.15,cx-dx),min(ac[1]-.2,cx+dx)]
    wh[2:4]=[max(wing[2]+.8,cy-dy),min(wing[3]-.8,cy+dy)]
    wing[:2]=[wh[0]-.18,wh[1]+.22]
    dz=(-.45 if profile==1 else .50) if n<=112 else (-.32 if profile==1 else .40)
    wh[5]+=dz
    if "crown-bridge" in pp and profile==1:
        # The low 128px profile is a genuine single command deck, not a shortened crown.
        wh[5]=wh[4]+4.05
        r["preview_parts"].remove(pp["crown-bridge"])
    elif "crown-bridge" in pp:
        c=pp["crown-bridge"]["box"];c[4]+=dz;c[5]+=dz
        c[:2]=[max(c[0],wh[0]+.15),min(c[1],wh[1]-.15)]
        c[2:4]=[max(c[2],wh[2]+.15),min(c[3],wh[3]-.15)]
    # The lower after store remains on the island; shift only its roof and supported vents.
    if "after-store" in pp:
        a=pp["after-store"]["box"];d=-.85 if profile==1 else .85;a[5]+=d
        for p in r["preview_parts"]:
            if p["name"].startswith("bell-vent-") and "box" in p and a[0]<=sum(p["box"][:2])/2<=a[1]:p["box"][4]+=d;p["box"][5]+=d
        g=r["frozen_freight_gear"]
        for foot in g['gear_solids']:
            if foot['name']!='island-mast-foot':continue
            mx=sum(foot['box'][:2])/2
            if a[0]<=mx<=a[1]:
                foot['box'][4]+=d;foot['box'][5]+=d
                for line in g['mast_lines']:
                    if abs(line[0][0]-mx)<.08 and abs(line[1][0]-mx)<.08:
                        for pt in line[:2]:pt[2]+=d
    f=pp["funnel-1"]["cylinder"];f[4]*=(.92 if profile==1 else 1.06)

def cargo(s,r,slot,profile=0):
    n=r['length_px']; reefer=r['r89_kind']=='reefer'; pp=parts(r); old=r['frozen_freight_gear'];
    # Rebuild working cargo deck only; retain all end and island navigation masts.
    keep=[q for q in old['gear_solids'] if q['name'].endswith('-mast-foot')]
    kx=[sum(q['box'][:2])/2 for q in keep]
    masts=[q for q in old['mast_lines'] if any(abs(q[0][0]-x)<.08 and abs(q[1][0]-x)<.08 for x in kx)]
    r['preview_parts']=[q for q in r['preview_parts'] if q['name'] not in ('fore-crane-plinth','aft-crane-plinth','fore-cold-store','fore-cold-store-crane-house')]
    g=dict(old,hatches=[],gear_solids=keep,mast_lines=masts,gear_lines=[]);r['frozen_freight_gear']=g
    rings=np.asarray(hull_rings(s))*SCALE; xs=rings[:,0,0]; zs=rings[:,0,2]; widths=rings[:,-1,1]-rings[:,0,1];cy=s['beam']*SCALE/2
    deck=lambda x:float(np.interp(x,xs,zs))
    def half(a,b):return float(min(np.interp(np.r_[a,xs[(xs>a)&(xs<b)],b],xs,widths))*.5)
    island=pp['island']['box']; sternpart=pp.get('enclosed-poop',pp.get('aft-promenade-house')); end=sternpart['box'][0]
    banks=[(max(s['raised_end_cuts']['bow']+1.0,pp['bow-service-locker']['box'][1]+.7),island[0]-.8),(island[1]+.8,end-1.0)]
    holds=[]; cranes=[]; pads=[]
    # Fixed gear footprint, minimum hatch opening, no fractional count or compression.
    pad=3.0 if n<=96 else 3.5; gap=.45; co=.65
    minspan=MIN_COVER[n]+2*co
    for side,(a,b) in enumerate(banks):
        span=b-a; maxcount=3 if n>=112 else 2
        # One station between each pair; for a single hatch put it at one end.
        possible=[c for c in range(1,maxcount+1) if span>=c*minspan+max(1,c-1)*(pad+2*gap)]
        if not possible:raise ValueError(f'No viable cargo bay: {n}/{slot}/{side}/{span:.2f}')
        count=max(possible)
        # The middle station choice favours fewer larger hatches in the longer bank.
        if (slot==3 or profile==1) and count==3:count=2
        stations=max(1,count-1); length=(span-stations*(pad+2*gap))/count
        if count==1:
            pattern=['G','H'] if (side+slot)%2==0 else ['H','G']
        else:pattern=['H' if j%2==0 else 'G' for j in range(count*2-1)]
        bank_h=[]; bank_g=[]; pos=a
        for tag in pattern:
            if tag=='H':
                lo,hi=pos,pos+length;bank_h.append((lo,hi));pos=hi
            else:
                lo,hi=pos+gap,pos+gap+pad;bank_g.append((lo,hi));pos=hi+gap
        for lo,hi in bank_h:
            j=len(holds); h=half(lo,hi)-.75;z=min(deck(lo),deck(hi))-.12
            if h<2:raise ValueError('Hatch too narrow')
            l,rr=cy-h,cy+h; g['hatches'] += [rect(f'cover-{j}',lo+co,hi-co,l+co,rr-co,z,z+.85,.08),rect(f'coaming-{j}-p',lo,hi,l,l+co,z,z+1,.06),rect(f'coaming-{j}-s',lo,hi,rr-co,rr,z,z+1,.06),rect(f'coaming-{j}-f',lo,lo+co,l+co,rr-co,z,z+1,.06),rect(f'coaming-{j}-a',hi-co,hi,l+co,rr-co,z,z+1,.06)]
            # Two or three native panel joints, modelled at hatch height.
            for k,t in enumerate(np.linspace(lo+co,hi-co,4 if hi-lo>=12 else 3)[1:-1]):
                g['hatches'].append(rect(f'hold-seam-cover-{j}-{k}',t-.30,t+.30,l+co,rr-co,z+.85,z+.96))
            holds.append([lo,hi]);
        for lo,hi in bank_g:
            j=len(cranes); x=(lo+hi)/2; h=half(lo,hi)-.6;z=min(deck(lo),deck(hi))-.16
            # Vary low plinth / raised machinery house, but never gear footprint.
            high=(j+slot+profile)%3==1 and n>=96; top=max(deck(lo),deck(hi))+((2.7+.45*((j+profile)%2)) if reefer else (1.65 if high else .85))
            name=('fore' if side==0 else 'aft')+'-crane-plinth'+(f'-{j}' if j else '')
            # Unique names retain the existing plinth paint role.
            pl=rect(name,lo,hi,cy-h,cy+h,z,top,.08);pl.update(recovery_finish='green',r67_plinth=True,r67_mast_x=x,freight_role='cold-store' if reefer else 'crane-plinth');r['preview_parts'].append(pl)
            height={80:11.,96:12.,112:13.,128:14.}[n]+(.8 if (slot+j+profile)%2 else 0.)
            if profile==1:height-=.8
            if reefer:height-=1.2
            tip=.64 if profile==2 else .54
            targets=[(u+v)/2 for u,v in bank_h if abs((u+v)/2-x)<=length/2+pad/2+gap+.01]
            if not targets:raise ValueError('Crane without served hold')
            if reefer:
                off=min(h-1.1,(s['beam']*SCALE)*.25)
                for sign in (-1,1):
                    y=cy+sign*off
                    g['gear_solids'] += [rect(f'paired-foot-{j}-{sign}',x-.78,x+.78,y-.7,y+.7,top-.12,top+1,.10),rect(f'paired-post-{j}-{sign}',x-.48,x+.48,y-.48,y+.48,top,top+height,.07)]
                    for t in targets:g['gear_lines'].append([[x,y,top+height*.25],[t,cy+sign*off*.4,top+height*tip],1,65])
                g['gear_solids'] += [rect(f'crosshead-{j}',x-.45,x+.45,cy-off-.35,cy+off+.35,top+height-.95,top+height,.07),rect(f'winch-centre-{j}',x-.65,x+.65,cy-1.25,cy+1.25,top-.1,top+1.1,.12)]
            else:
                g['gear_solids'] += [rect(f'mast-step-{j}',x-.65,x+.65,cy-.6,cy+.6,top-.12,top+.7,.12),rect(f'winch-{j}',x-.8,x+.8,cy-1.7,cy+1.7,top-.1,top+1.1,.12)]
                g['mast_lines'] += [[[x,cy,top],[x,cy,top+height],2,65],[[x,cy-1.15,top+height*.8],[x,cy+1.15,top+height*.8],1,65]]
                for t in targets:g['gear_lines'].append([[x,cy,top+height*.25],[t,cy,top+height*tip],1,65])
            cranes.append({'x':x,'height':height,'targets':targets});pads.append([lo,hi])
    g['role_ramps']=True
    g['hold_ramp']=[3,4,5,5] if reefer else [39,40,40,40]
    r['study_equipment']={'holds':holds,'masts':[],'spans':banks,'pads':pads,'cranes':cranes,'min_cover':MIN_COVER[n]}

def select(size,kind,seed,index=0,*,mixed=True):
    # One arrangement is the size-specific reference. Mixed batches cycle all 24 choices.
    if not mixed:return layout(size,0,kind,"flat")
    rng=random.Random(f'R124:{size}:{seed}')
    offset=rng.choice((0,0,0,1,2,3)); stern_offset=rng.randrange(4)
    slot=(offset+index)%4; mode='enclosed' if ((index//4)%2) != (stern_offset==3) else 'flat'
    return layout(size,slot,kind,mode,((index//8)+rng.randrange(3))%3)
