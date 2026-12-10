"""Render reviewed production packet forms and validate native export rows.
Usage: python -m tools.validate_gen2_mail OUTPUT [--sample]
"""
import sys,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw
from src.composer import generate,SIZES,HULLS,hull_input
from src.render_variants import task,DIRS
from src.sheets import write_sheet,write_layer_sheets
from src.house_design.mail_packet import arrangements

CHOICE='archetype:Geared mail packet'
def job(arg):
 n,out,sample=arg;h=next(h for h in HULLS if h.get('mail_packet') and h['length_px']==n);s,idx=hull_input(h)
 rs=[generate(2,'mail',n,CHOICE,1024,i) for i in range(len(arrangements(h)))];dest=out/str(n);dest.mkdir(parents=True,exist_ok=True)
 if sample:rs=[next(r for r in rs if r['mail_form']==f) for f in ('M12','M15','M20')]
 (dest/'recipes.json').write_text(json.dumps(rs,indent=2));result=task((s,idx,rs,DIRS,dest));rows=[]
 for r in rs:
  records=[v for v in result['records'] if v['cls']==r['id']];assert len(records)==8
  row=dest/'sheets'/r['id'];row.mkdir(parents=True,exist_ok=True)
  paths={v['heading']:dest/v['pixel_hint_applied'] for v in records};write_sheet(paths,row/'production.png');write_layer_sheets(records,dest,row/'layers')
  rows.append(dict(form=r['mail_form'],id=r['id'],paint=r['mail_bulwark_colour'],paths={k:str(v.relative_to(out)) for k,v in paths.items()}))
 (dest/'summary.json').write_text(json.dumps(rows,indent=2));print(n,len(rs),'eight-heading export rows passed',flush=True)
 return rows

def sheets(out,results):
 for head in ('SW','E'):
  forms=sorted({r['form'] for rows in results for r in rows});cells=[]
  for j,rows in enumerate(results):
   for r in rows:
    im=Image.open(out/r['paths'][head]).convert('RGBA');cells.append((forms.index(r['form']),j,im.crop(im.getbbox())))
  cw=max(im.width for _,_,im in cells)+12;ch=max(im.height for _,_,im in cells)+12;lw=50
  sh=Image.new('RGB',(lw+cw*6+6,25+len(forms)*ch),(191,200,204));d=ImageDraw.Draw(sh);d.text((6,3),'0.6.42 production mail packets / '+head,fill=(20,28,30))
  for j,n in enumerate(SIZES):d.text((lw+j*cw+cw//2-9,13),str(n),fill=(20,28,30))
  for i,f in enumerate(forms):d.text((6,25+i*ch+ch//2),f,fill=(20,28,30))
  for i,j,im in cells:sh.paste(im,(lw+j*cw+(cw-im.width)//2,25+i*ch+(ch-im.height)//2),im)
  for sc in (1,2):sh.resize((sh.width*sc,sh.height*sc),Image.Resampling.NEAREST).save(out/f'production-{head}-{sc}x.png')
if __name__=='__main__':
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
 with ProcessPoolExecutor(max_workers=4) as ex:results=list(ex.map(job,[(n,out,'--sample' in sys.argv) for n in SIZES]))
 sheets(out,results)
