"""Native semantic contact treatment before house layer export."""
import numpy as np
from src import pixel_hints as P

def join(pixels,visible,ids,bd,hd,world,normals,parts,source,hids,hloc):
    for i,p in enumerate(parts,1):
        if not p.get('island_foundation'):continue
        mask=visible&(ids==i)
        if not mask.any():continue
        a,b=p['box'][:2]
        near=mask|P._near4(mask);near|=P._near4(near)
        lip=(~visible)&near&np.isin(hids,[1,3,5])&np.isin(source,[141,142])&(hloc[...,0]>=a)&(hloc[...,0]<=b)
        near_down=np.zeros_like(mask)
        for dy in (0,-1,-2):
            for dx in (-1,0,1):near_down|=np.pad(mask,2)[2+dy:2+dy+mask.shape[0],2+dx:2+dx+mask.shape[1]]
        lip &= near_down
        sample=(~visible)&~lip&np.isin(hids,[1,3])&(source>=136)&(source<=140)
        sy,sx=np.where(sample)
        if not len(sy):continue
        wall=mask&(normals[...,2]<.2)&~np.isin(pixels,[141,142])
        if p.get("white_top_rail"):wall&=pixels!=14
        for yy,xx in zip(*np.where(wall|lip)):
            candidates=(sx==xx)&(sy>yy)
            if candidates.any():
                k=np.flatnonzero(candidates)[np.argmin(sy[candidates]-yy)]
            else:
                cost=(sx-xx)**2*4+(sy-yy)**2+np.maximum(0,yy-sy)*20
                k=int(np.argmin(cost))
                if cost[k]>100:continue
            pixels[yy,xx]=source[sy[k],sx[k]]
            if lip[yy,xx]:
                visible[yy,xx]=True;ids[yy,xx]=i;bd[yy,xx]=hd[yy,xx]-1e-7
        caps=mask&np.isin(pixels,[141,142]);ly,lx=np.where(lip)
        if len(ly):
            for yy,xx in zip(*np.where(caps)):
                j=int(np.argmin((lx-xx)**2*4+(ly-yy)**2));pixels[yy,xx]=source[ly[j],lx[j]]
