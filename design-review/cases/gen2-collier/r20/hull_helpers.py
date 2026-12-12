# Run from Ahab 0.6.45: PYTHONPATH=. python study_hull.py
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import json,math
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from src.hull import hull_rings,ship_faces,SCALE,HEADING_DEGREES,W,H
from src.mesh import _face,compile_faces,mesh_save,trace
from src.pixel_hints import classify_hull_faces,paint,deck_breaks
from src.palette import load_palette
OUT=Path(__file__).resolve().parent
SIZES=(96,112,128); HEADS=('SW','E')
CASES=[(f'F{f}A{a}-B{b}I{i}',f,a,b,i) for f,a in ((2,1),(2,2),(3,2)) for b,i in ((21,36),(17,36),(21,43),(17,43),(17,49))]
def clip(poly,axis,cut,sign):
    result=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        da,db=(a[axis]-cut)*sign,(b[axis]-cut)*sign
        if da>=-1e-12: result.append(a)
        if da*db<0 and abs(da)>1e-12 and abs(db)>1e-12:
            p=a+(b-a)*da/(da-db);p[axis]=cut;result.append(p)
    return np.array(result)
def split(polys,axis,cut):
    result=[]
    for p in polys:
        if p[:,axis].min()<cut-1e-12 and p[:,axis].max()>cut+1e-12:result.extend([clip(p,axis,cut,1),clip(p,axis,cut,-1)])
        else:result.append(p)
    return result
def build(spec,base,ids,f,a,b,i,well_delta=0):
    n=spec['length_px'];well=spec["deck_z"]*64+well_delta;water=spec['draft']*64
    r=np.asarray(hull_rings(spec))*64;xs,zs=r[:,0,0],r[:,0,2]
    lo,hi=np.where(np.isclose(r[:,-1,1]-r[:,0,1],spec['beam']*64))[0][[0,-1]]
    bow=b;bridge=i;knots=[bow,bow+f,bridge-a,bridge]
    assert knots[1]<knots[2] and knots[-1]<=xs[hi]
    px=[0,*knots,n];pz=well+np.array([f,f,0,0,a,a])/math.sqrt(.75)
    def warp(v):
        v=v.copy();x=v[:,0];z=v[:,2];old=np.interp(x,xs,zs);new=np.interp(x,px,pz)
        above=z>water;v[above,2]=water+(z[above]-water)*(new[above]-water)/(old[above]-water)
        return v
    faces=[];surface=[];submerged=0
    for face,id in zip(base,ids):
        polys=[face.xyz*64]
        for cut in knots:polys=split(polys,0,cut)
        polys=split(polys,2,water)
        for poly in polys:
            lower=poly[:,2].max()<=water+1e-10
            v=poly if lower else warp(poly)
            for k in range(1,len(v)-1):
                tri=_face(v[0]/64,v[k]/64,v[k+1]/64,'metal','deck' if id==2 else 'hull',outward=face.normals[0])
                if tri is not None:faces.append(tri);surface.append(id);submerged+=int(lower)
    dv=np.concatenate([face.xyz*64 for face,id in zip(faces,surface) if id==2]);err=np.max(abs(dv[:,2]-np.interp(dv[:,0],px,pz)))
    assert err<1e-8,err
    return faces,np.array(surface,dtype=np.uint16),dict(profile_x=px,profile_z=pz.tolist(),projected_forecastle=f,projected_aft=a,forward_well_clear_px=knots[2]-knots[1],rectangular_deck_limits=[float(xs[lo]),float(xs[hi])],max_deck_profile_error=float(err),submerged_triangles=submerged,breaks=[knots[:2],knots[2:]])
def render(s,m,ids,head,scale,breaks):
    n=s['length_px'];centre=np.array([n/128,s['beam']/2,0.]);cam=np.array([np.sqrt(.75)/np.sqrt(2),-np.sqrt(.75)/np.sqrt(2),.5]);right=np.array([1,1,0])/np.sqrt(2);up=np.cross(cam,right)
    sx,sy=np.meshgrid((np.arange(W)+.5-W/2)/64,(H/2-np.arange(H)-.5)/64);origins=np.array([centre[0],centre[1],.43])+sx[...,None]*right+sy[...,None]*up+cam*3
    a=math.radians(HEADING_DEGREES[head]);co,si=math.cos(a),math.sin(a);rot=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
    vv=m.vertices.copy();vv[:,:,0]=centre[0]+(vv[:,:,0]-centre[0])*scale;nn=m.normals.copy();nn[:,:,0]/=scale;nn/=np.linalg.norm(nn,axis=2,keepdims=True)
    rm=SimpleNamespace(vertices=(vv-centre)@rot.T+centre,normals=nn@rot.T,materials=m.materials,component_ids=ids)
    d,normal,_,hit=trace(rm,origins,-cam,affine_grid=True);loc=(origins-np.where(hit!=0,d,0)[...,None]*cam-centre)@rot;loc[...,0]/=scale;loc=(loc+centre)*64
    pix=paint(hit,normal,loc,s['draft']*64,s['deck_z']*64,generation=2,heading=head,breaks=breaks)
    im=Image.fromarray(pix,'P');im.putpalette(load_palette());im.info['transparency']=0;return im
def run(n):
    source=Path(f'vocabulary/hulls/coastal-g2-{n}-v1');s=json.loads((source/'spec.json').read_text());idx=json.loads((source/'headings.json').read_text());scales={h['heading']:h['scale'] for h in idx['sprites']};base=ship_faces(s);ids=classify_hull_faces(s,base,hull_rings)
    for label,f,a,b,i in CASES:
        p=OUT/str(n)/label;p.mkdir(parents=True,exist_ok=True)
        if f is None:fs,ss,meta=base,ids,{'breaks':deck_breaks(s)}
        else:fs,ss,meta=build(s,base,ids,f,a,b,i)
        m=compile_faces(fs);mesh_save(m,p/'mesh.npz');np.save(p/'surface_ids.npy',ss)
        incidence=Counter(tuple(sorted((tuple(x),tuple(y)))) for face in fs for x,y in zip(np.round(face.xyz,10),np.roll(np.round(face.xyz,10),-1,axis=0)))
        bad=sum(v!=2 for v in incidence.values());meta.update(triangles=len(fs),nonmanifold_edges=bad,source=str(source),scales=scales)
        (p/'profile.json').write_text(json.dumps(meta,indent=2));(p/'source-spec.json').write_text(json.dumps(s,indent=2))
        for h in HEADS:render(s,m,ss,h,scales[h],meta['breaks']).save(p/f'{h}.png',transparency=0)
        print(n,label,len(fs),'edge issues',bad,flush=True)
def sheets():
    for head in HEADS:
        cw,ch=140,62 if head=='E' else 35;left=125
        im=Image.new('RGB',(left+3*cw,26+len(CASES)*ch),(211,219,223));dr=ImageDraw.Draw(im)
        for j,n in enumerate(SIZES):dr.text((left+j*cw+10,7),f'{n}px LOA',fill='black')
        for i,(label,f,a,b,k) in enumerate(CASES):
            y=26+i*ch;dr.text((6,y+ch//2-5),f'F{f}A{a}  B{b} I{k}',fill='black')
            for j,n in enumerate(SIZES):
                aimg=Image.open(OUT/str(n)/label/f'{head}.png').convert('RGBA');aimg=aimg.crop(aimg.getbbox());im.paste(aimg,(left+j*cw+(cw-aimg.width)//2,y+ch-5-aimg.height),aimg)
            if i%5==4:dr.line((0,y+ch-1,im.width,y+ch-1),fill=(128,140,145))
        im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST).save(OUT/f'{head}-3x.png');im.save(OUT/f'{head}-1x.png')
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:list(pool.map(run,SIZES))
    sheets()
