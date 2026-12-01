"""Canonical port/starboard symmetry regression; shading is not tested for symmetry."""
from collections import Counter
import copy
import numpy as np
import composer as c
import hovercraft as hc
import fishing as fi
import render_variants as rv
import deck_gear

def rounded(v):return tuple(round(float(x),7) for x in v)
def vertex_mirror(v,cy):
    v=np.asarray(v).reshape(-1,3); w=v.copy();w[:,1]=2*cy-w[:,1]
    a=set(map(tuple,np.round(v,7)));b=set(map(tuple,np.round(w,7)))
    return all(np.min(np.max(np.abs(v-np.asarray(x)),axis=1))<1e-6 for x in b-a) and all(np.min(np.max(np.abs(w-np.asarray(x)),axis=1))<1e-6 for x in a-b)
def parts_key(p,cy,reflect=False):
    name=p['name'].replace('starboard','side').replace('port','side')
    if 'box' in p:
        a,b,y0,y1,z0,z1=p['box'];ys=(2*cy-y1,2*cy-y0) if reflect else (y0,y1)
        poly=tuple(sorted(rounded((x,2*cy-y if reflect else y)) for x,y in p.get('poly',[])))
        return (name,'box',rounded((a,b,*ys,z0,z1,p.get('ch',0))),poly)
    x,y,z,d,h=p['cylinder'];return (name,'cylinder',rounded((x,2*cy-y if reflect else y,z,d,h)))
def check_parts(parts,cy):
    assert Counter(parts_key(p,cy) for p in parts)==Counter(parts_key(p,cy,True) for p in parts),parts
def check_lines(lines,cy):
    def key(line,mirror=False):
        a,b,w,col=line
        def point(p):return rounded((p[0],2*cy-p[1] if mirror else p[1],p[2]))
        return (tuple(sorted((point(a),point(b)))),w,col)
    assert Counter(key(l) for l in lines)==Counter(key(l,True) for l in lines),lines
def reject(r):
    try:hc.validate_symmetry(r)
    except ValueError:return
    raise AssertionError('Asymmetric recipe accepted')
def main():
    counts=Counter();layouts=set();exemplar=None
    original_rings=rv.hull_rings
    for h in c.HULLS:
        print('Checking',h['id'],flush=True)
        s,_=c.hull_input(h);counts['asset hashes']+=len(h['sha256'])
        with np.load(s['_mesh'],allow_pickle=False) as m:
            assert vertex_mirror(m['vertices'],0 if h.get('hover') or h.get('fishing') else s['beam']/2),('hull',h['id'])
        counts['hull meshes']+=1
        g,n=h['generation'],h['length_px']
        if h.get('fishing'):
            for i in (0,1):
                r=c.generate(g,'trawler',n,h['id'],1024,i);r['overlays']={'hatches':True,'gear':True,'masts':True}
                for fs in fi.build_parts(r):
                    if fs:assert vertex_mirror(fi.fg.compile_faces(fs).vertices,0)
                counts['fishing assemblies']+=1
            continue
        if not h.get('hover'):
            rings=original_rings(s)
            rv.hull_rings=deck_gear.hull_rings=lambda spec: rings
        for f in h['families']:
            if h.get('hover'):
                for seed in (0,42,1024,659076513):
                    for index in range(8):
                        r=c.generate(g,f,n,h['id'],seed,index);hc.validate_symmetry(r);assert r==c.generate(g,f,n,h['id'],seed,index)
                        counts['hover recipes']+=1;layouts.add((f,r['architecture']))
                        if seed==1024 and index==0:
                            r['overlays']={'hatches':True};body,fans,cargo=hc.build_parts(r)
                            for fs in (body,fans,cargo):
                                if fs:assert vertex_mirror(hc.hb.compile_faces(fs).vertices,0),('hover geometry',r['label'])
                            counts['hover geometry assemblies']+=1
                        if r['architecture']=='side machinery platform':exemplar=r
            else:
                for seed,index in ((42,0),(1024,1),(659076513,2)):
                    r=c.generate(g,f,n,h['id'],seed,index);r['overlays']={'hatches':True,'gear':True,'masts':True};parts=rv.design(s,r);cy=s['beam']*rv.SCALE/2
                    check_parts(parts,cy);gear=deck_gear.make(s,r,parts);check_parts(gear['hatches'],cy);check_parts(gear['gear_solids'],cy);check_lines(gear['gear_lines'],cy);check_lines(gear['mast_lines'],cy);counts['ship assemblies']+=1
    assert exemplar
    r=copy.deepcopy(exemplar);r['assembly'][0][3]=.2;reject(r)
    r=copy.deepcopy(exemplar);r['assembly'][-1][6]+=.4;reject(r)
    r=copy.deepcopy(exemplar);r['fan_positions']=r['fan_positions'][:-1];reject(r)
    r=copy.deepcopy(exemplar);r['cargo_zone'][2]=.2;reject(r)
    counts['forced asymmetry negative tests']=4
    rv.hull_rings=deck_gear.hull_rings=original_rings
    print(dict(counts));print('Architectures:',sorted(layouts));print('PASS',flush=True)
if __name__=='__main__':main()
