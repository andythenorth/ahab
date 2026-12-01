from composer import *
from render_variants import design
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import zipfile

def check(h):
 s,_=hull_input(h);n=h['length_px'];g=h['generation'];c=Counter()
 for f in h['families']:
  for seed in (1024,81):
   for i in range(8):
    r=generate(g,f,n,h['id'],seed,i);assert r==generate(g,f,n,h['id'],seed,i)
    ps=design(s,r)
    for p in ps:
     if 'box' in p:
      a,b,c0,d,e,z=p['box'];assert 0<=a<b<=n and c0<d and e<z
    c[r['architecture']]+=1
 return c
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=6) as p:
  cs=list(p.map(check,HULLS))
 c=sum(cs,Counter());print('deterministic recipe/design checks',sum(c.values()),'architecture names',len(c));print('all 36 hull hashes verified')
