"""Shared staged native mesh compositor for procedurally built vessels.

Family grammars supply ordered Face groups and a projection/finish callback.
The compositor owns cumulative geometry, layer diffs, indexed export and replay
checks. No family-specific hull dimensions, gear or glazing policy lives here.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from . import sprites
from .mesh import combine, mesh_save
from .sheets import ROW


def composite(base, overlays):
    """Apply indexed transparent layers in order, without changing inputs."""
    result=base.copy()
    for layer in overlays:
        result=np.where(layer!=0,layer,result)
    return result


def render_layers(*, recipe, root, dest, headings, base, groups, geometry,
                  paint, lut, context, hint, audit=False, check_mesh=None,
                  empty_after=None, allow_full_length=False):
    """Render ordered native mesh stages, with optional family finish callbacks.

    ``groups`` contains (public layer name, faces). Paint receives the mesh,
    heading, whether final surface evidence is needed, and per-heading context.
    The family controls projection and material/aperture masks; the compositor
    neither infers these from palette indices nor changes component ordering.
    An empty variant, if requested, records one earlier stage with its glazing.
    """
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    names=[name for name,_ in groups]
    if len(set(names))!=len(names) or not names or set(names)&{'base','windows','no-windows','composite','empty'}:
        raise ValueError('Invalid native layer groups')
    if empty_after is not None and empty_after not in names:
        raise ValueError('Unknown empty stage')
    meshes=[base]
    for _,faces in groups:meshes.append(combine(meshes[-1],faces))
    if check_mesh:
        for m in meshes:check_mesh(m)
    order=['base',*names,'windows','no-windows','composite']+(['empty'] if empty_after is not None else [])
    layers={name:{} for name in order};records=[]
    for d in headings:
        with Image.open(root/(d+'.png')) as im:a=lut[np.asarray(im)]
        ctx=context(d,a);prior=a;diffs=[];empty=None
        for name,m in zip(names,meshes[1:]):
            rendered=paint(m,d,(hint is not None or audit) and m is meshes[-1],ctx)
            p,w=rendered[:2];diffs.append(np.where(p!=prior,p,0).astype(np.uint8));prior=p
            if name==empty_after:empty=np.where(w!=0,w,p).astype(np.uint8)
        v=np.where(w!=0,w,p).astype(np.uint8)
        assert np.array_equal(composite(a,[*diffs,w]),v),'Native layer replay mismatch'
        images=[a,*diffs,w,p,v]+([empty] if empty_after is not None else [])
        for name,q in zip(order,images,strict=True):
            layers[name][d]=q;sprites.save(q,dest/f'{d}-{name}.png')
        final=v
        if hint is not None:
            overlay,details=hint(d,ctx,rendered[2],v,w)
            from . import pixel_hints
            final=pixel_hints.apply_overlay(v,overlay)
            sprites.save(overlay,dest/f'{d}-pixel-hints.png');sprites.save(final,dest/f'{d}-pixel-hinted.png')
            for role,layer in details.items():sprites.save(layer,dest/f'{d}-hint-{role}.png')
        diagnostic={}
        if audit:
            from .house_design.specialist_evidence import observe
            ids,normals,_,owners=rendered[2]
            windows=(w!=0) if not recipe.get('study_service_marks') else None
            diagnostic=observe(final,ids,owners,normals=normals,windows=windows,funnel=True)
        bb=sprites.bounds(v)
        assert bb[1]>0 and bb[3]<128 and (allow_full_length or (bb[0]>0 and bb[2]<128))
        records.append(dict(heading=d,bounds=bb,window_pixels=int(np.count_nonzero(w)),**diagnostic))
    full=len(headings)==8;slots=ROW if full else (('SW',10,128,48),('S',150,113,66));size=(900,109) if full else (273,86)
    opaque=('base','no-windows','composite','empty');rows={k:Image.new('P',size,255 if k in opaque else 0) for k in order}
    for im in rows.values():im.putpalette(sprites.PAL)
    for d,x,w,h in slots:
        l,t,rr,b=sprites.bounds(layers['composite'][d]);assert rr-l<=w and b-t<=h,(recipe['id'],d,rr-l,b-t,w,h)
        cx=max(rr-w,min(l,(128-w)//2));cy=max(b-h,min(t,{89:33,66:41,48:46}[h]))
        for k,im in rows.items():im.paste(sprites.img(layers[k][d]).crop((cx,cy,cx+w,cy+h)),(x,10))
    assert np.array_equal(composite(np.asarray(rows['base']),[np.asarray(rows[k]) for k in (*names,'windows')]),np.asarray(rows['composite'])),'Native layer row mismatch'
    out={}
    for k,im in rows.items():
        p=dest/(k+'-row.png');im.save(p,**({'transparency':0} if k not in opaque else {}));out[k]=str(p)
    mesh_save(meshes[-1],dest/'mesh.npz')
    if empty_after is not None:mesh_save(meshes[names.index(empty_after)+1],dest/'empty-mesh.npz')
    (dest/'recipe.json').write_text(json.dumps(recipe,indent=2));(dest/'verification.json').write_text(json.dumps(records,indent=2))
    return dict(rows=out,size=size,records=records,geometry=geometry)
