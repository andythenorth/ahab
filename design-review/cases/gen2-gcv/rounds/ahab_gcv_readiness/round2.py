from study import *
from PIL import ImageFont

def reserve(r,n,seed):
 e=r['study_equipment'];lo,hi=e['spans'][0];holds=e['holds'];cnt=len(holds);rg=rng(seed,'gcv',n,'deck-allocation');weights=np.array([b-a for a,b in holds]);weights/=weights.sum()
 # Size-dependent reserved working spaces, independent of gear rerolls.
 if n==96: margin=[2.8,2.8];gaps=[2.6]*(cnt-1)
 elif n==112: margin=([2.8,1.1] if cnt==3 else [2.8,2.8]);gaps=[2.8]*(cnt-1)
 else: margin=[2.8,2.8];gaps=[3.0]*(cnt-1)
 avail=hi-lo-sum(margin)-sum(gaps)
 if min(weights)*avail<3.5:weights=np.ones(cnt)/cnt
 assert min(weights)*avail>3.0
 pos=lo+margin[0];new=[]
 for i,w in enumerate(weights):
  new.append([pos,pos+w*avail]);pos=new[-1][1]+(gaps[i] if i<cnt-1 else 0)
 e['holds']=new;e['working_gaps']=dict(margins=margin,between=gaps);return r

def run(n):
 h,s,idx,_,_=inputs(n);root=ROOT/'reserve'/str(n);root.mkdir(parents=True,exist_ok=True);rs=[];checks=[]
 for seed in (0,3,42):
  r,mode=make(n,seed);r=reserve(r,n,seed);r=styled(r,n,seed)
  hold=copy.deepcopy(r['study_equipment']['holds']);house=copy.deepcopy(r['preview_parts']);results=[]
  for gearseed in (0,1,2,3,4,5,6,7):
   q=gear_reroll(copy.deepcopy(r),n,gearseed);check(n,q);assert q['study_equipment']['holds']==hold and q['preview_parts']==house;results.append(q)
  # Display two deterministic rerolls, favor different station patterns where possible.
  q0=results[0];q1=next((q for q in results[1:] if q['study_equipment']['layout']!=q0['study_equipment']['layout']),results[1]);
  for i,q in enumerate((q0,q1)):
   q['id']=f'reserve-{seed}-{i}';q['house_graph']['candidate']=q['id'];rs.append(q)
  checks.append(dict(size=n,seed=seed,hold_count=len(hold),rerolls=8,distinct_layouts=sorted(set(q['study_equipment']['layout'] for q in results))))
 (root/'recipes.json').write_text(json.dumps(rs,indent=2));(root/'checks.json').write_text(json.dumps(checks,indent=2));deck_gear.make=eq2;render_variants.paint_faces=paint_faces;task((s,idx,rs,['SW','S','NE'],root/'native'));print(n,'reserve complete',flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=3) as ex:list(ex.map(run,(96,112,128)))
