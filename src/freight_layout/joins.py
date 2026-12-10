import copy
def modify(r):
 r=copy.deepcopy(r);parts={p['name']:p for p in r['preview_parts']};changes=[]
 for a,b in [('accommodation','after-store'),('after-store','after-store-low')]:
  if a not in parts or b not in parts:continue
  p,q=parts[a],parts[b];u,v=p['box'],q['box'];gap=v[0]-u[1]
  if not 1e-6<gap<=.30:continue
  assert 'poly' not in q and 'sweep' not in q and abs(v[4]-u[4])<1e-6 and v[2]>=u[2] and v[3]<=u[3]
  old=v[0];v[0]=u[1];lo,hi,l,rr,_,_=v;t=q['ch']
  q['poly']=[[lo,l],[hi-t,l],[hi,l+t],[hi,rr-t],[hi-t,rr],[lo,rr]] if t else [[lo,l],[hi,l],[hi,rr],[lo,rr]]
  changes.append({'from':a,'to':b,'old_start':old,'new_start':v[0],'gap_removed':gap})
 r['gap_changes']=changes;return r

