"""Native fitted window-and-access decal operation, extracted from R26.

Independent of a vessel grammar or material. The caller provides an owned
vertical face and local ray-hit coordinates. C/D are reviewed fitting policies,
not new artistic variants. The callback can record placements without painting.
"""
import itertools
import numpy as np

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

def paint(pixels, windows, *, visible, normals, world, mode, audit=None, heading=None):
    from .decals import get, paint_fitted, paint_window
    if mode not in ("C","D"):raise ValueError("Unreviewed aperture mode")
    x,y,z=world.transpose(2,0,1)
    wall=visible&(abs(normals[...,2])<.25)
    for axis in (0,1):
        for sign in (-1,1):
            face=wall&(normals[...,axis]*sign>.85)
            ps=layout(face,y if axis==0 else x,z,axis==1,mode)
            if face.any() and audit is not None:
                audit(axis,sign,face,ps,z)
            for row,col,width,height,door in ps:
                assert face[row:row+height,col:col+width].all()
                assert face[row-1,col:col+width].all()
                if door:
                    windows |= paint_fitted(get(f"door.solid-1x{height}"),pixels,row,col,face=face)
                else:
                    windows |= paint_window(pixels,row,col,width,height,face=face,normals=normals,heading=heading)
    return windows
