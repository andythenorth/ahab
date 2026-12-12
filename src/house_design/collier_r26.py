"""Reviewed face-owned wheelhouse decal grammar."""
import itertools, os, json
from src.house_design.material_profiles import HOUSE_FINISHES
import numpy as np
from .structure_shader import legacy_or_view_tones

FROZEN_MODES = {80: 'D', 96: 'D', 112: 'C', 128: 'C'}

def prepare(recipe, size):
    mode = FROZEN_MODES[size]
    cab = next(p for p in recipe['preview_parts'] if p['name'] == 'wheelhouse')
    cab['r26_mode'] = mode
    cab['r26_label'] = recipe['reviewed_arrangement']
    node = next(p for p in recipe['house_graph']['nodes'] if p['id'] == 'wheelhouse')
    node['part'].update(r26_mode=mode, r26_label=cab['r26_label'])
    recipe['r26_mode'] = mode
    return recipe

def patterns(span):
    for count in range(1,(span+1)//2+1):
        for widths in itertools.product((1,2),repeat=count):
            if sum(widths)+count-1==span:yield widths

def layout(face,coord,z,side,mode):
    rows,cols=np.where(face)
    if not len(cols):return []
    lo,hi=int(cols.min())+1,int(cols.max())-1
    if hi<lo:return []
    top={c:int(np.where(face[:,c])[0].min()) for c in range(lo,hi+1) if face[:,c].any()}
    reverse=side and coord[rows[cols==cols.min()],cols.min()].mean()>coord[rows[cols==cols.max()],cols.max()].mean()
    def pane(c,width,door):
        if any(j not in top for j in range(c,c+width)):return None
        first=max(top[j] for j in range(c,c+width))+1
        if first+2>face.shape[0] or not face[first-1:first+2,c:c+width].all():return None
        ht=3 if door and first+3<=face.shape[0] and face[first:first+3,c:c+width].all() else 2
        return (first,c,width,ht,door)
    best=None
    for trim in range(3):
        for left in range(trim+1):
            start=lo+left;span=hi-lo+1-trim
            if span<=0:continue
            for widths in patterns(span):
                if side and widths[0 if reverse else -1]!=1:continue
                ws=widths[1:] if side and reverse else widths[:-1] if side else widths
                if not ws or (mode=='A' and len(set(ws))>1):continue
                c=start;ps=[]
                for i,w in enumerate(widths):
                    d=side and i==(0 if reverse else len(widths)-1);p=pane(c,w,d)
                    if p is None:break
                    ps.append(p);c+=w+1
                if len(ps)!=len(widths):continue
                tops=[float(z[p[0],p[1]:p[1]+p[2]].mean()) for p in ps]
                score=100-20*trim+4*len(ws)+sum(ws)*1.2-5*(max(ws)-min(ws))-3*(max(tops)-min(tops))-abs(left-(trim-left))
                if mode in ("C","D"):
                    score=100-20*trim+3*len(ws)+4*sum(ws)-7*(max(ws)-min(ws))-5*(max(tops)-min(tops))-2*abs(left-(trim-left))
                if not side:score-=2*sum(a!=b for a,b in zip(ws,ws[::-1]))
                if best is None or score>best[0]:best=(score,ps)
        if best is not None:break
    if best is not None:return best[1]
    # The side can project to only 3–4 columns. Keep a doorway rather than
    # painting a window/door group which cannot fit with a mullion.
    if mode=="D" and side:
        for c in (range(lo,hi+1) if reverse else range(hi,lo-1,-1)):
            p=pane(c,1,True)
            if p is not None:return [p]
    return []

def paint(pix,hits,norm,world,parts,windows,heading=None):
    cab=next((p for p in parts if p['name']=='wheelhouse' and p.get('r26_mode')),None)
    if cab is None:return
    x,y,z=world.transpose(2,0,1);own=hits==parts.index(cab)+1;wall=own&(abs(norm[...,2])<.25)
    tone=legacy_or_view_tones(norm,heading);ramp=np.asarray(HOUSE_FINISHES[cab['r15_finish']]);pix[wall]=ramp[tone[wall]];windows[wall]=False
    for axis in (0,1):
        for sign in (-1,1):
            face=wall&(norm[...,axis]*sign>.85)
            ps=layout(face,y if axis==0 else x,z,axis==1,cab['r26_mode'])
            if face.any() and os.environ.get("R26_AUDIT"):
                rr,cc=np.where(face); record=dict(label=cab.get("r26_label"),axis=axis,sign=sign,face_width=int(np.ptp(cc)+1),face_height=int(np.ptp(rr)+1),panes=[list(p) for p in ps],left=int(cc.min()),right=int(cc.max()),top_z=[float(z[r,c:c+w].mean()) for r,c,w,h,d in ps]);
                with open(os.environ["R26_AUDIT"]+str(os.getpid())+".jsonl","a") as f:f.write(json.dumps(record)+"\n")
            for row,col,width,height,door in ps:
                assert face[row:row+height,col:col+width].all()
                assert face[row-1,col:col+width].all()
                pix[row:row+height,col:col+width]=70 if door else 16
                if not door:pix[row,col:col+width]=17
                windows[row:row+height,col:col+width]=True
