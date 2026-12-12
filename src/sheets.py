"""Native indexed review rows, matching Sam's eight sprite boxes."""
from pathlib import Path
from PIL import Image
from .palette import load_palette
ROW=(('NW',20,28,89),('N',60,113,66),('NE',190,128,48),('E',330,113,66),('SE',460,28,89),('S',500,113,66),('SW',630,128,48),('W',770,113,66))
ORDER=tuple(r[0] for r in ROW)
PAIR=('SW','S')
Y_ORIGIN={d:{89:33,66:41,48:46}[h] for d,x,w,h in ROW}

def review_layout(paths, *additional):
    """Sam cells are minimum sizes, not clipping limits. Share one layout
    between a candidate's base, hinted and editable layer rows."""
    if set(paths)==set(ORDER): slots=ROW; size=(900,109)
    elif set(paths)==set(PAIR): slots=(('SW',10,128,48),('S',150,113,66)); size=(273,86)
    else: raise ValueError('Review sheet requires both preview headings or all eight')
    if any(set(p)!=set(paths) for p in additional): raise ValueError('Review heading mismatch')
    offset=extra_height=0; layout=[]
    for d,x,w,h in slots:
        boxes=[]
        for files in (paths,*additional):
            with Image.open(files[d]) as im:
                if im.size!=(128,128): raise ValueError('Unexpected sprite dimensions')
                box=im.getbbox()
                if box: boxes.append(box)
        l,t,r,b=(min(q[0] for q in boxes),min(q[1] for q in boxes),max(q[2] for q in boxes),max(q[3] for q in boxes)) if boxes else (0,0,0,0)
        nw,nh=max(w,r-l),max(h,b-t)
        cx=max(r-nw,min(l,(128-nw)//2));cy=max(b-nh,min(t,Y_ORIGIN[d]))
        # Expanded crops must remain within the native sprite canvas.
        if nw>w: cx=max(0,min(cx,128-nw))
        if nh>h: cy=max(0,min(cy,128-nh))
        layout.append((d,x+offset,(cx,cy,cx+nw,cy+nh)))
        offset+=nw-w;extra_height=max(extra_height,nh-h)
    return (size[0]+offset,size[1]+extra_height),layout


def write_sheet(paths,dest,*,aligned_to=None,layout=None):
    size,slots=layout if layout is not None else review_layout(aligned_to or paths, *([paths] if aligned_to else []))
    palette=load_palette(); canvas=Image.new('P',size,0 if aligned_to else 255); canvas.putpalette(palette)
    for d,x,crop in slots:
        with Image.open(paths[d]) as src:
            if src.mode!='P' or src.size!=(128,128) or src.getpalette()[:768]!=palette: raise ValueError('Unexpected sprite format')
            canvas.paste(src.crop(crop),(x,10))
    dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True);canvas.save(dest,**({"transparency":0} if aligned_to else {}))
    return canvas.size

def write_layer_sheets(records,root,destination,*,layout=None):
    """Shared crop calculated from composite, used verbatim for every layer.
    Base/composite are opaque Sam-style blue cells; overlay rows transparent.
    """
    import numpy as np
    from pathlib import Path
    ds={r['heading']:r for r in records};size,slots=layout if layout is not None else review_layout({d:Path(root)/r['file'] for d,r in ds.items()})
    names=('base','base-no-funnel','funnel','hatches','gear','masts','composite');
    if all((Path(root)/r['layer_dir']/'house-decals.png').is_file() for r in records):names+=('mesh-only','house-decals')
    pal=load_palette();canvases={k:Image.new('P',size,255 if k in ('base','base-no-funnel','composite','mesh-only') else 0) for k in names}
    for im in canvases.values():im.putpalette(pal)
    for d,x,crop in slots:
        r=ds[d];base=Path(root);comp=Image.open(base/r['file'])
        for k in names:
            src=comp if k=='composite' else Image.open(base/r['layer_dir']/(k+'.png'))
            canvases[k].paste(src.crop(crop),(x,10))
            if k!='composite':src.close()
        comp.close()
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    out={}
    for k,im in canvases.items():
        p=destination/(k+'.png');im.save(p,**({'transparency':0} if k not in ('base','base-no-funnel','composite','mesh-only') else {}));out[k]=p
    a={k:np.asarray(v) for k,v in canvases.items()};res=a['base'].copy()
    assert np.array_equal(np.where(a['funnel']!=0,a['funnel'],a['base-no-funnel']),res), 'Funnel layer row mismatch'
    for k in ('hatches','gear','masts'):res=np.where(a[k]!=0,a[k],res)
    assert np.array_equal(res,a['composite']), 'Layer row mismatch'
    if 'mesh-only' in a:assert np.array_equal(np.where(a['house-decals']!=0,a['house-decals'],a['mesh-only']),a['base']), 'Face decal row mismatch'
    return out
