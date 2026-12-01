"""Fast reproducibility, eligibility, bounds and frozen-vocabulary regression."""
from composer import *
from collections import Counter
import math

def main():
 count=0;used=set();sources=Counter();arch=set()
 for h in HULLS:hull_input(h)
 for g in (2,3):
  for f in FAMILIES:
   for n in SIZES:
    options=compatible(g,f,n)
    if not options:continue
    choices=['auto']+(['continuous'] if any(h.get('profile_version')==2 for h in options) else [])
    for choice in choices:
     for seed in (1024,1030,93281):
      for i in range(12):
       r=generate(g,f,n,choice,seed,i);assert r==generate(g,f,n,choice,seed,i);assert r['hull_id'] in [h['id'] for h in options];assert r['family']==f
       a,b,w,h=r['main'];assert 0<=a<b<=1 and 0<w<=1 and h>0
       if r['upper']:
        c,d,*_=r['upper'];assert a-1e-9<=c<d<=b+1e-9
       if f=='mail':assert r['architecture_family'] in ('packet','pax');sources[g,r['architecture_family']]+=1
       if f=='barge':assert b>=.90 and a>.48 and max(st[3] for st in r['stacks'])<=4
       if r.get('coaming'):assert r['coaming'][1]<a
       if f=='bidi':
        assert abs(a+b-1)<1e-9
        for br in r['bridges']:assert any(abs(br[0]+other[1]-1)<1e-9 and abs(br[1]+other[0]-1)<1e-9 for other in r['bridges'])
        for st in r['stacks']:assert any(abs(st[0]+other[0]-1)<1e-9 and st[1:]==other[1:] for other in r['stacks'])
        if r.get('vehicle_top'):assert abs(sum(r['vehicle_top'][:2])-1)<1e-9
       for v in r['primitive_ids'].values():used.update(v if isinstance(v,list) else [v])
       arch.add((g,f,n,r['architecture']));count+=1
 assert not compatible(3,'trawler',112) and not compatible(2,'roro',44) and not compatible(2,'bidi',44)
 print('deterministic recipes:',count,'distinct family/size/layout:',len(arch),'selected primitives:',len(used),'frozen hulls:',len(HULLS));print('mail sources:',dict(sources))
 print('unused components:', sorted({p['id'] for p in PRIMITIVES}-used))
if __name__=='__main__':main()
