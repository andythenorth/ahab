from round2 import *
from itertools import combinations

def covered_gear(r,n,seed):
 e=r['study_equipment'];holds=e['holds'];lo,hi=e['spans'][0];cnt=len(holds);slots=[]
 for x0,x1,targets,role in [(lo,holds[0][0],[0],'F')]+[(holds[i][1],holds[i+1][0],[i,i+1],'C') for i in range(cnt-1)]+[(holds[-1][1],hi,[cnt-1],'A')]:
  if x1-x0>=2.0:slots.append(((x0+x1)/2,targets,role))
 gr=rng(seed,'gcv',n,'covered-gear');options=[];weights=[]
 for k in range(1,min(2,len(slots))+1):
  for choice in combinations(slots,k):
   if set().union(*(set(t[1]) for t in choice))!=set(range(cnt)):continue
   if n>=128 and len(slots)>=2 and k<2:continue
   # 96 favors end-masts, 112 favors central pairs, 128 favors spaced equipment.
   pat=''.join(t[2] for t in choice);w=({'FA':5,'C':3,'FC':2,'CA':1} if n==96 else {'CC':6,'FC':4,'CA':3,'C':4,'FA':1} if n==112 else {'CC':4,'FC':4,'CA':4,'FA':2}).get(pat,1)
   options.append(choice);weights.append(w)
 assert options,(n,cnt,slots)
 chosen=gr.choices(options,weights)[0];height0=max(m['height'] for m in e['masts']);height0=max(height0,r['house_graph']['layout']['bridge_roof']+3);ms=[];covered=set()
 for i,(x,targets,role) in enumerate(chosen):
  h=height0*gr.uniform(.93,1.09)*(1 if i==0 else gr.uniform(.86,1.0));booms=[]
  # One boom per adjacent hold. If two masts share a hold, either may serve it,
  # but always retain at least one boom on each selected mast.
  for j in targets:
   if j in covered and len(targets)>1 and gr.random()<.65:continue
   a,b=holds[j];reach=x+((a+b)/2-x)*gr.uniform(.75,1.05);booms.append([reach,h*gr.uniform(.57,.82)]);covered.add(j)
  if not booms:
   j=targets[0];a,b=holds[j];booms.append([(a+b)/2,h*.68]);covered.add(j)
  ms.append(dict(x=x,height=h,booms=booms,thickness=gr.choices([1,2],[1,5])[0],role=role))
 assert covered==set(range(cnt));e['masts']=ms;e['layout']=''.join(m['role'] for m in ms);r['house_graph']['layout']['mast_layout']=e['layout'];return r

def run3(n):
 h,s,idx,_,_=inputs(n);root=ROOT/'coverage'/str(n);root.mkdir(parents=True,exist_ok=True);rs=[];checks=[]
 for seed in (0,3,42):
  r,mode=make(n,seed);r=styled(reserve(r,n,seed),n,seed);hold=copy.deepcopy(r['study_equipment']['holds']);house=copy.deepcopy(r['preview_parts']);results=[]
  for gearseed in range(8):
   q=covered_gear(copy.deepcopy(r),n,gearseed);check(n,q);assert q['study_equipment']['holds']==hold and q['preview_parts']==house;results.append(q)
  q0=results[0];q1=next((q for q in results[1:] if q['study_equipment']['layout']!=q0['study_equipment']['layout']),results[1]);
  for i,q in enumerate((q0,q1)):
   q['id']=f'coverage-{seed}-{i}';q['house_graph']['candidate']=q['id'];rs.append(q)
  checks.append(dict(size=n,seed=seed,hold_count=len(hold),rerolls=8,distinct_layouts=sorted(set(q['study_equipment']['layout'] for q in results))))
 (root/'recipes.json').write_text(json.dumps(rs,indent=2));(root/'checks.json').write_text(json.dumps(checks,indent=2));deck_gear.make=eq2;render_variants.paint_faces=paint_faces;task((s,idx,rs,['SW','S','NE'],root/'native'));print(n,'coverage complete',flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as ex:list(ex.map(run3,(96,112,128)))
