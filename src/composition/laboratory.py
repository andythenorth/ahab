"""Agent-facing controlled comparisons, shared with the retained catalogue builder."""
from pathlib import Path
import platform
import PIL
import numpy as np
from PIL import Image
from src.composition import materials, decals, specimens, components, mesh_geometry
from src.house_design import aperture_layout
from src.palette import load_palette
from src.paths import APP_ROOT
from src.render_variants import mesh

PALETTE = load_palette()
HEADINGS = ('E','SW','N','NE')
DEST = APP_ROOT/'composition-previews'


def preview_environment():
    return dict(system=platform.system(), machine=platform.machine(),
                python=platform.python_version(), numpy=np.__version__, pillow=PIL.__version__)


def base(identifier, heading):
    parts,hits=specimens.scene_hits(identifier,heading)
    ids,norm,world,visible=hits.ids,hits.normals,hits.world,hits.visible
    wall=(ids==1)&(abs(norm[...,2])<.25);roof=(ids==1)&(norm[...,2]>.88)
    pixels=np.zeros(ids.shape,np.uint8)
    materials.get('house.white').apply(pixels,visible,normals=norm,heading=heading)
    materials.get('deck.neutral').apply(pixels,visible&(norm[...,2]>.88))
    return pixels,parts,hits,wall,roof


def render_material(specimen_id, material_id, heading, **params):
    definition=materials.get(material_id)
    pixels,parts,hits,wall,roof=base(specimen_id,heading)
    if definition.operation.startswith('funnel'):
        if 'cylinder' not in parts[0]:raise ValueError('Funnel material requires cylindrical specimen')
        definition.apply(pixels,hits.ids==1,normals=hits.normals,height=hits.world[...,2],heading=heading,cylinder=parts[0]['cylinder'],**params)
    elif definition.operation=='wheelhouse-roof':
        definition.apply(pixels,roof,world=hits.world,bounds=parts[0]['box'],**params)
    elif definition.operation=='hull-purple':
        definition.apply(pixels,wall,normals=hits.view_normals,world=hits.world,draft=1.,deck_height=parts[0]['box'][5])
    elif definition.operation=='wall':
        if 'box' not in parts[0]:raise ValueError('Wall material requires planar specimen')
        definition.apply(pixels,wall,normals=hits.normals,heading=heading,**params)
    else:
        if 'box' not in parts[0]:raise ValueError('Deck material requires planar specimen')
        definition.apply(pixels,roof,**params)
    return pixels


def render_decal(specimen_id, decal_id, heading, **params):
    from .decal_placement import nearest
    definition=decals.get(decal_id)
    if params:raise ValueError('A decal is a fixed stencil, not a style or dimension preset')
    pixels,parts,hits,wall,roof=base(specimen_id,heading)
    if 'box' not in parts[0]:raise ValueError('This decal requires a planar specimen')
    if definition.constraints.surface=='mast-crossbar':
        if specimen_id!='specimen.mast':raise ValueError('Single light requires a T-mast specimen')
        sign=-1 if definition.id.startswith('light.port') else 1
        face=hits.visible&(hits.ids==1)&(hits.world[...,1]*sign>0)
        rr,cc=np.where(face)
        if len(rr):
            k=np.argmax(hits.world[rr,cc,1]*sign);definition.apply(pixels,row=int(rr[k]),col=int(cc[k]),face=face)
        return pixels
    landing=(hits.ids==2)&(hits.normals[...,2]>.88)
    if definition.constraints.landing and not landing.any():
        raise ValueError('Use specimen.wheelhouse-landing for doors')
    for axis in (0,1):
        if 'light' in definition.tags and axis!=1:continue
        for sign in (-1,1):
            if 'light' in definition.tags and sign!=(-1 if definition.id.startswith('light.port') else 1):continue
            face=wall&(hits.normals[...,axis]*sign>.83)
            rows,cols=np.where(face)
            if not len(rows):continue
            target_row=rows.max() if definition.constraints.landing else rows.mean()
            target_col=cols.mean()
            pos=nearest(definition,face,target_row,target_col,landing=landing)
            if pos is not None:
                definition.apply(pixels,row=pos[0],col=pos[1],face=face,normals=hits.normals,heading=heading,landing=landing)
    return pixels


def render_component(component_id, heading, **params):
    definition=components.get(component_id)
    if definition.operation=='reference':
        from .reference_wheelhouse import render_isolated
        return render_isolated(definition.resolve(**params),heading)
    if definition.operation=='mast':
        from src import deck_gear
        eq=definition.equipment(**params)
        parts=eq['gear_solids']+eq['mast_solids']
        hits=specimens.trace_scene(parts,heading)
        pixels=np.zeros(hits.ids.shape,np.uint8)
        layers=deck_gear.draw(eq,pixels,np.full(hits.depth.shape,np.inf),hits.transform,hits.tracer,mesh,1,
                              hits.origins,hits.cam,hits.right,hits.up,hits.centre,hits.rot)
        for layer in layers:pixels[layer!=0]=layer[layer!=0]
        return pixels
    part=definition.instantiate(**params)
    hits=specimens.trace_scene([part],heading)
    from src.render_variants import HOUSE
    from src.house_design.structure_shader import legacy_or_view_tones
    pixels=np.zeros(hits.ids.shape,np.uint8)
    shade=np.where(hits.view_normals[...,2]>.9,3,legacy_or_view_tones(hits.view_normals)).astype(int)
    pixels[hits.visible]=HOUSE[shade[hits.visible]]
    from src.house_design.decals import paint_faces
    paint_faces(pixels,hits.ids,hits.normals,hits.world,[part],np.zeros_like(hits.visible),decal_heading=heading)
    return pixels


def save(pixels, name, *, dest=DEST, crop=True):
    y,x=np.where(pixels!=0)
    if not len(x):raise ValueError(f'Empty preview: {name}')
    array=pixels[max(0,y.min()-1):y.max()+2,max(0,x.min()-1):x.max()+2] if crop else pixels
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    image=Image.fromarray(array,mode='P');image.putpalette(PALETTE)
    path=dest/(name+'.png');image.save(path,transparency=0)
    return path.name


def material_examples(definition,dest):
    identifier='specimen.funnel' if definition.operation.startswith('funnel') else 'specimen.deckhouse' if definition.operation in ('wall','hull-purple') else 'specimen.deck'
    for heading in HEADINGS:
        pixels=render_material(identifier,definition.id,heading)
        yield dict(file=save(pixels,definition.id+'-'+heading,dest=dest),label=heading+(' · view lighting' if definition.operation=='wall' else ''),specimen=identifier,heading=heading)


def decal_examples(definition,dest):
    identifier='specimen.mast' if definition.constraints.surface=='mast-crossbar' else 'specimen.wheelhouse-landing' if definition.constraints.landing else 'specimen.wheelhouse'
    # Both light sides need genuine visible mount surfaces.
    headings=('NE','SW') if 'light' in definition.tags else ('E','SW','NE','NW') if definition.constraints.landing else ('E','SW')
    for heading in headings:
        pixels=render_decal(identifier,definition.id,heading)
        plain=base(identifier,heading)[0]
        if np.array_equal(pixels,plain):continue  # no owned fit in this heading
        yield dict(file=save(pixels,definition.id+'-'+heading,dest=dest),
                   label=f'{definition.width}×{definition.height} · {heading}',specimen=identifier,heading=heading)


def specimen_examples(definition,dest):
    for heading in definition.headings:
        pixels=base(definition.id,heading)[0]
        yield dict(file=save(pixels,definition.id+'-'+heading,dest=dest),label='Untreated · '+heading,specimen=definition.id,heading=heading)


def component_examples(definition,dest):
    if definition.operation=='reference':
        # Two headings per geometry plus a timber/white contrast; all choices remain executable.
        from .reference_wheelhouse import presets
        choices=presets();keys=list(dict.fromkeys(d.geometry for d in choices.values()))
        selected=[next(k for k,d in choices.items() if d.geometry==g) for g in keys]
        selected.append(definition.default_preset)
        for key in dict.fromkeys(selected):
            for heading in ('SW','E'):
                pixels=render_component(definition.id,heading,preset=key)
                yield dict(file=save(pixels,definition.id+'-'+key+'-'+heading,dest=dest),label=key+' · '+heading,heading=heading,parameters={'preset':key})
        return
    variants=[('',{})] if definition.operation!='mast' else [(str(h),{'height':h}) for h in definition.parameters['height']]
    for label,params in variants:
        for heading in (('NW','E','SW') if definition.operation=='mast' else ('SW','SE','E') if definition.operation=='mail' else ('SW','NW','E')):
            pixels=render_component(definition.id,heading,**params)
            yield dict(file=save(pixels,definition.id+('-'+label if label else '')+'-'+heading,dest=dest),label=(label+' · ' if label else '')+heading,heading=heading,parameters=params)


def mesh_examples(definition,dest):
    variants=[('on',{'enabled':True}),('off',{'enabled':False})] if definition.operation=='wing' else [('',{})]
    if definition.operation=='funnel':variants=[(p,{'preset':p}) for p in definition.parameters['preset']]
    for label,params in variants:
        for heading in ('SW','E'):
            geometry=definition.instantiate(**params)
            parts=geometry['gear_solids']+geometry['mast_solids'] if definition.operation=='mast' else geometry if definition.operation=='wing' else [geometry]
            hits=specimens.trace_scene(parts,heading)
            a=np.zeros(hits.ids.shape,np.uint8)
            materials.get('house.white').apply(a,hits.visible,normals=hits.normals,heading=heading)
            materials.get('deck.neutral').apply(a,hits.visible&(hits.normals[...,2]>.88))
            yield dict(file=save(a,definition.id+'-mesh-'+(label+'-' if label else '')+heading,dest=dest),label='Neutral geometry · '+(label+' · ' if label else '')+heading,heading=heading,parameters=params)
