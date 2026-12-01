"""Basic reproducibility, composition and immutable hull regression checks."""
from composer import *
from render_variants import design
from collections import Counter
from pathlib import Path
import json

def main():
 count=0;ids=Counter();architectures=Counter();errors=[]
 for h in HULLS:
  s,_=hull_input(h);g=h['generation'];n=h['length_px']
  for f in h['families']:
   for seed in (1024,81,2026):
    for i in range(16):
     r=generate(g,f,n,h['id'],seed,i);assert r==generate(g,f,n,h['id'],seed,i)
     try:
      ps=design(s,r)
      for part in ps:
       if 'box' in part:
        a,b,c,d,e,z=part['box'];assert 0<=a<b<=n and c<d and e<z
       else:
        x,y,z,rad,height=part['cylinder'];assert 0<x-rad<x+rad<n and rad>0 and height>0
      count+=1;architectures[(g,f,n,r['architecture'])]+=1
      for role,v in r['primitive_ids'].items():ids.update(v if isinstance(v,list) else [v])
     except Exception as e:errors.append((r['id'],seed,str(e)))
 print('recipes checked',count,'errors',errors[:5],'used primitives',len(ids),'of',len(PRIMITIVES),'distinct layout/size combinations',len(architectures))
 assert not errors
if __name__=='__main__':main()
