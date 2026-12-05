from pathlib import Path
import base64, csv, io, json
import numpy as np
from PIL import Image,ImageDraw
from src import render_variants as rv
from src.composer import HULLS,hull_input
from src.hull import hull_rings,SCALE

OUT=Path('../../house-atlas-revised').resolve()
OUT.mkdir(parents=True,exist_ok=True)
CAPTURE={}
source=Path(rv.__file__).read_text().replace('    pixels=base_pixels.copy();', '''
    if recipe['id'] in CAPTURE:
     pass
    CAPTURE[recipe['id']]=(np.where(visible,ids,0).copy(),(bn@rot).copy())
    pixels=base_pixels.copy();''')
ns={'__package__':'src','__name__':'src.atlas_study','__file__':rv.__file__,'CAPTURE':CAPTURE}
exec(compile(source,rv.__file__,'exec'),ns)

def recipe(s,style):
    n=s['length_px']; rings=np.asarray(hull_rings(s))*SCALE
    xs=rings[:,0,0];zo=rings[:,0,2];ynear=rings[:,0,1]; beam=s['beam']*SCALE;yc=beam/2
    if style == 'Forward':
        span = max(10, round(n * .22))
        a = round(n * .14)
    elif style == 'Aft':
        span = max(9, round(n * .18))
        a = round(n * .88) - span
    else:
        raise ValueError(f'Unsupported house arrangement: {style}')
    b = a + span
    floor=float(np.interp((a,b),xs,zo).min())-.2
    parts=[]
    def add(name,x0,x1,fraction,z0,z1,centre=yc):
        sample=np.r_[x0,xs[(xs>x0)&(xs<x1)],x1]
        half=min(beam*fraction/2, max(1.,yc-np.interp(sample,xs,ynear).max()-.2))
        parts.append(dict(name=name,box=[x0,x1,centre-half,centre+half,z0,z1],window=False,ch=.6))
    h0=4.3 if n<80 else 5
    add('main-saloon',a,b,.8 if n<80 else .94,floor,floor+h0)
    high=floor+h0-.1
    if n>=80:
        end=b-(b-a)*.28
        add('upper-saloon',a+.7,end,.68,high,high+3.6)
        high+=3.5
    else:
        end=b
    front = a + .65
    tip = min(end, front + max(4., min(11., (b-a)*.42)))
    add('wheelhouse',front,tip,.64,high,high+(3.2 if n<80 else 3.7))
    if n>=112 and end-tip>=4:
        add('service-room',tip-.12,min(tip+5.,end),.33,high-.1,high+2.2)
    key=f'{n}-{style.lower().replace(" ","-")}'
    return dict(id=key,architecture=style,hull_id=s['name'],generation=3,family='packet',
                preview_parts=parts,deck_colour='warm',grammar_version=2)

def runs(row, usable, width, gap):
    xs=np.flatnonzero(usable)
    groups=np.split(xs,np.flatnonzero(np.diff(xs)!=1)+1)
    for group in groups:
        count=(len(group)+gap)//(width+gap)
        if not count:continue
        start=(len(group)-count*width-(count-1)*gap)//2
        for i in range(count):
            l=start+i*(width+gap)
            row[group[l:l+width]]=3

def style_rounds(image,ids,normals,parts,n,style):
    base=np.asarray(image).copy(); decorated=base.copy(); access=None
    for idx,part in enumerate(parts,1):
        name=part['name'];visible=ids==idx; wall=visible&(abs(normals[...,1])>.8); roof=visible&(normals[...,2]>.9)
        yy=np.flatnonzero(wall.any(axis=1))
        if not len(yy):continue
        y=int(yy[len(yy)//2]);span=np.flatnonzero(wall[y])
        if len(span)<4:continue
        allowed=wall[y].copy()
        allowed[span[0]:span[0]+1]=False;allowed[span[-1]]=False
        if name=='wheelhouse':
            runs(decorated[y],allowed,2 if len(span)>=6 else 1,1)
            if y+1 in yy:
                repeat=(decorated[y]==3)&wall[y+1]
                decorated[y+1,repeat]=4
        elif name in ('main-saloon','upper-saloon'):
            if name==('upper-saloon' if len(parts)>=3 else 'main-saloon') and len(span)>=7:
                x=int(span[1]);decorated[y,x:x+2]=[42,1];allowed[x:x+3]=False
            # Reserve a door on the working-deck side where there is room.
            if name=='main-saloon' and len(span)>=9 and n>=64:
                x=int(span[2] if style=='Aft' else span[-3])
                allowed[x-1:x+2]=False
                decorated[y:yy[-1]+1,x][wall[y:yy[-1]+1,x]]=4
                access=(wall,int(yy[0]),int(yy[-1]),x)
            runs(decorated[y],allowed,1,1 if len(span)<14 else 2)
        # Keep a pale boundary around an exposed roof. Leave tiny ledges pale.
        interior=roof.copy()
        for delta,axis in ((1,0),(-1,0),(1,1),(-1,1)):
            interior &= np.roll(roof,delta,axis)
        if name=='service-room':decorated[interior]=41
        if name=='main-saloon':decorated[interior]=71
    refined=decorated.copy()
    if access:
        wall,top,bottom,x=access
        # Paint the door inside a shaded entrance bay. Leave a pale return
        # at the outer edge, and keep the sill clear for the landing.
        for y in range(max(top,bottom-2),bottom+1):
            for dx in (-1,1):
                if 0<=x+dx<128 and wall[y,x+dx]:
                    refined[y,x+dx]=6 if dx==-1 else 10
        refined[bottom,x]=8
    note = ('Door and landing on the working-deck end'
            if access else 'Window treatment only at this size')
    return base, decorated, refined, note

def png(a,palette):
    im=Image.fromarray(a);im.putpalette(palette)
    im.info['transparency']=0
    return im

def thumb(im,box):
    a=im.convert('RGBA').crop(box);b=Image.new('RGB',a.size,'blue')
    b.paste(a,mask=a.getchannel('A'));return b

rows=[]
for n in (44,64,80,96,112,128):
    key=f'coastal-g3-{n}-continuous-v2';s,hs=hull_input(next(h for h in HULLS if h['id']==key))
    styles=['Forward','Aft']
    recipes=[recipe(s,t) for t in styles]
    d=OUT/f'{n}';d.mkdir(exist_ok=True)
    out=ns['task']((s,hs,recipes,['SW'],str(d)))
    for rec,r in zip(out['records'],recipes):
        im=Image.open(d/rec['file']);ids,normals=CAPTURE[r['id']]
        *states,note=style_rounds(im,ids,normals,r['preview_parts'],n,r['architecture'])
        row=dict(size=n,style=r['architecture'],id=r['id'],access=note,images=[],recipe=r)
        for k,a in enumerate(states):
            p=d/f'{r["id"]}-round-{k+1}.png'
            png(a,im.getpalette()).save(p,transparency=0)
            row['images'].append(p.relative_to(OUT).as_posix())
        rows.append(row)
(OUT/'atlas-recipes.json').write_text(json.dumps(rows,indent=2))
doc=['''<!doctype html><meta charset=utf-8><title>Ahab SW house atlas</title>
<style>body{font:14px system-ui;padding:12px}td,th{text-align:left;padding:5px 10px;border-bottom:1px solid #ccc}img{display:block;width:128px;height:auto;image-rendering:pixelated}body.zoom img{width:384px}</style>
<h1>SW house atlas</h1><p>Forward and aft coastal house studies on a continuous hull. The layouts use the Sam survey as a reference. Stairs are omitted because these meshes do not provide two visible landings.</p>
<label><input type=checkbox onchange="document.body.classList.toggle('zoom',this.checked)">3×</label>
<input placeholder="Filter size or style" oninput="document.querySelectorAll('[data-key]').forEach(r=>r.hidden=!r.dataset.key.includes(this.value.toLowerCase()))">
<table><tr><th>Arrangement</th><th>1 · Massing</th><th>2 · Face and access decals</th><th>3 · Entrance and landing</th><th>Access note</th></tr>''']
for row in rows:
    doc.append(f'<tr data-key="{row["size"]} {row["style"].lower()}"><th>{row["size"]} px · {row["style"]}</th>')
    for f in row['images']:
        im=Image.open(OUT/f);b=thumb(im,(0,53,128,101));ioo=io.BytesIO(); b.save(ioo,format='PNG')
        doc.append('<td><img alt="'+row['style']+'" src="data:image/png;base64,'+base64.b64encode(ioo.getvalue()).decode()+'">')
    doc.append(f'<td>{row["access"]}</td></tr>')
doc.append('</table>');(OUT/'ahab-house-atlas.html').write_text(''.join(doc))
print(len(rows), 'coastal arrangements')
