"""Production route for the reviewed Gen 3 RoPax semantic hull assets.

Uses the common Ahab mesh compiler, ray tracer, camera and indexed layer
contract. The B/B3 render-clipped mesh is the authoritative hull; unlike a
station hull, its tunnel surfaces must not be reconstructed from stations.
"""
import json
import hashlib
from pathlib import Path

from src.house_design.material_profiles import WHITE_HOUSE, ROPAX_FUNNEL_RANGE, funnel_ramp
import numpy as np
from .house_design.structure_shader import legacy_house_tones
from PIL import Image

from . import hull_surface_cache, pixel_hints
from .mesh import mesh_load, mesh_save
from .palette import load_palette
from .render_variants import mesh
from .house_design import ropax as geometry, ropax_decals as paint, ropax_surfaces as rays
from .house_design.resolved import build_resolved_parts, recipe_graph_parts
from .house_design.navigation_lights import plan_pair, paint_pair


def read(path):
    return json.loads(path.read_text())


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2))


def save(path,pixels,palette):
    path.parent.mkdir(parents=True,exist_ok=True)
    image=Image.fromarray(pixels.astype(np.uint8),'P')
    image.putpalette(palette)
    image.save(path,transparency=0)


def bridge_windows(face,i,plan):
    mask=np.zeros_like(face[-1])
    for axis,sign,key in [(1,-1,'side'),(1,1,'side'),(0,-1,'front')]:
        for pane in paint.window_masks(face,i,axis,sign,plan[key]):
            mask |= pane
    return mask


from .house_design.material_profiles import recipe_funnel_policy

@recipe_funnel_policy
def house_layers(rec,house,face,plan,bp,heading,scale,deck,roof_mode,lights=None,audit=None):
    """Return base and semantic house paint, both on the same visible hits."""
    ids,norm,loc,vis=face
    apertures=np.zeros_like(vis) if audit is not None else None
    base,_=paint.paint(rec,house,face,plan,deck,False,'wide',roof_mode,apertures,heading=heading)
    hinted,_=paint.paint(rec,house,face,plan,deck,True,'wide',roof_mode,heading=heading)
    hinted,_,_,_=paint.shared_rails(hinted,base,ids,norm,vis,house,rec,'subpixel')
    i=list(house.component_names).index('wheelhouse')+1
    by={p['name']:p for p in rec['preview_parts']};bridge=by['wheelhouse']
    roof=vis&(ids==i)&(norm[...,2]>.88)
    walls=vis&(ids==i)&~roof
    sh=legacy_house_tones(norm)
    white=np.array(WHITE_HOUSE,np.uint8)[sh]
    win=bridge_windows(face,i,bp)
    if apertures is not None:
        apertures[walls]=False;apertures|=win
    for hp in (base,hinted):
        hp[walls]=white[walls]
        from .composition.decals import paint_glazing
        paint_glazing(hp,win,norm,heading=heading,highlight=loc[...,2]>bridge['box'][5]-1.65)
        placed=paint_pair(hp,face,lights,heading)
    if audit is not None:
        audit.update(apertures=apertures,locations=placed)
    paint.hint_roof(hinted,face,i,'tonal')
    # The no-hints base is a plain, face-shaded roof, not a textured deck.
    # Keep the unoutlined checkerboard used for shared-rail ownership above,
    # then restore the actual base independently.
    all_roofs=vis&(norm[...,2]>.88)
    from .composition.materials import get
    get("deck.neutral").apply(base,all_roofs)
    for hp in (base,hinted):
        get("roof.wheelhouse-tonal").apply(hp,roof,world=loc,bounds=bridge["box"])
    stack=np.zeros_like(vis)
    for j,name in enumerate(house.component_names,1):
        p=by[name]
        if p['house_decals']['role']!='stack':continue
        mask=vis&(ids==j);stack|=mask
        values,cap,_=paint.shader(p,norm,loc,heading,scale,'dark-rim')
        base[mask]=np.where(cap[mask],2,funnel_ramp(tuple(range(170,177)))[2])
        hinted[mask]=values[mask]
        assert np.all(np.isin(hinted[mask&~cap],funnel_ramp(ROPAX_FUNNEL_RANGE)))
        assert np.all(np.isin(hinted[mask&cap],range(1,5)))
    return base,hinted,win,stack


def plan_navigation(rec,house,parts,bp_part,bp,bi,faces,ds,val,deck,opts):
    """Coordinate aperture layout and the shared physical navigation-light pair."""
    names=list(house.component_names);by={p['name']:p for p in parts}
    primary='forward-shoulder' if 'forward-shoulder' in names else 'forward-saloon'
    candidate_names=[name for name in ('forward-shoulder','wheelhouse','forward-saloon') if name in by]
    candidates=[(names.index(name)+1,by[name]) for name in candidate_names]
    # Approved 0.6.59 default. Vessel grammars may refine the anchor without
    # routine owner review; preserve P017, and seek review for material visual
    # changes or precept exceptions. See design-review/grammar/PRECEPTS.md.
    # Minimise aperture disruption after coverage and preferred backing.
    nav_options=rec.get('navigation_options',{})
    reference_x=bp_part['box'][0]+nav_options.get('anchor_offset',1.)
    reserves=nav_options.get('reserves',[0.,2.,3.,4.,5.,6.])
    original=paint.plan_all(rec,house,faces,opts['door'])
    def aperture_masks(pl):
        blocked={}
        for hd,face in faces.items():
            ids,norm,loc,vis=face
            ap=np.zeros_like(vis)
            paint.paint(rec,house,face,pl,deck,False,'wide',opts['roof'],ap,heading=hd)
            ap[ids==bi]=False;ap|=bridge_windows(face,bi,bp)
            for mod in (val['minor'],val['major']):
                for aperture in rays.module_mask(ds[hd],mod['start'],mod['width'],mod['gap'],mod['count'],mod['z0'],mod['z1']):
                    ap|=aperture&~vis
            blocked[hd]=ap
        return blocked
    baseline_masks=aperture_masks(original)
    # Only the primary module's side aperture layout varies between trials.
    # Freeze all other paint/bridge/hull evidence. Recompute the affected
    # apertures with the same mask function as the production painter.
    primary_faces={}
    if primary in original:
        pi=names.index(primary)+1
        for hd,face in faces.items():
            ids,norm,loc,vis=face
            side=paint.lateral_module_face(ids,norm,vis,pi)
            x,_,z=loc.transpose(2,0,1)
            primary_faces[hd]=(baseline_masks[hd]&~side,side,norm,x,z)
    def trial_masks(pl):
        if primary not in pl:return baseline_masks
        blocked={}
        z0,zt=by[primary]['box'][4:]
        for hd,(fixed,side,norm,x,z) in primary_faces.items():
            ap=fixed.copy()
            for sign in (-1,1):
                w,f,_=paint.module_apertures(side&(norm[...,1]*sign>.85),x,z,pl[primary][sign],z0,zt)
                ap|=w
                if f is not None:ap|=f
            blocked[hd]=ap
        return blocked
    def assess(pl,mode,value):
        blocked=baseline_masks if pl is original else trial_masks(pl)
        if rec.get('_verify_navigation_masks') and pl is not original:
            full=aperture_masks(pl)
            assert all(np.array_equal(blocked[hd],full[hd]) for hd in blocked), (mode,value)
        nav=plan_pair(candidates,faces,blocked,reference_x)
        locations=nav['locations'] if nav else {}
        core=[q for hd,entries in locations.items() if hd in ('NE','N','E','SW','S','W') for q in entries
              if (hd in ('NE','N','E') and q[2]==94) or (hd in ('SW','S','W') and q[2]==183)]
        changed=sum(int((blocked[hd]!=baseline_masks[hd]).sum()) for hd in blocked)
        score=(-len(core),-sum(len(q[3])==2 for q in core),changed,value,mode)
        return score,pl,nav,dict(mode=mode,value=value,component=primary,aperture_mask_changed=changed)
    best=assess(original,'unchanged',0.)
    if best[0][:3]!=(-6,-6,0):
        # Try removing complete end panes while leaving the remaining
        # group's positions, size and pitch unchanged. Do not trim doors.
        from copy import deepcopy
        for trim in (1,2):
            pl=deepcopy(original)
            for side in pl.get(primary,{}).values():
                w=side['windows']
                if w:
                    k=min(trim,max(0,w['count']-1))
                    w['start']+=k*(w['width']+w['gap']);w['count']-=k
                    # Stored measurements and scores describe the old fit;
                    # do not falsely retain them for the trimmed group.
                    if k:
                        w['raster']={hd:rr[k:] for hd,rr in w['raster'].items()}
                        w['defect']=None
            trial=assess(pl,'trim',trim)
            if trial[0]<best[0]:best=trial
        for reserve in (r for r in reserves if r):
            # Only this module's independent face-local fit changes.
            # Reuse the other fits instead of recomputing the entire house.
            pl=dict(original)
            if primary in pl:
                pl[primary]=paint.module_plan(by[primary],names.index(primary)+1,faces,opts['door'],reserve)
            trial=assess(pl,'refit',reserve)
            if trial[0]<best[0]:best=trial
    _,plan,lights,nav_study=best
    return plan,lights,nav_study


def task(pair):
    s,idx,recipes,headings,out=pair
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    n=s['length_px'];folder=Path(s['_hull_dir']);pal=load_palette()
    hm=mesh_load(s['_mesh']);val=read(folder/'decals.json');cfg=val['config'];sheer=read(folder/'sheer.json')
    # Fit windows in canonical face-on projections even for two-view previews.
    fit_heads=['SW','NE','SE','N','E','S','W','NW'];all_heads=list(dict.fromkeys([*fit_heads,*headings]))
    key=hull_surface_cache.frozen_key(folder,'ropax-semantic-v1',{'semantic':rays.SEM})
    ds={hd:rays.trace_heading(s,hm,idx,cfg,hd,key) for hd in all_heads}
    for hd in ('SW','NE'):
        for mod in (val['minor'],val['major']):
            groups=[rays.rect_info(q) for q in rays.module_mask(ds[hd],mod['start'],mod['width'],mod['gap'],mod['count'],mod['z0'],mod['z1'])]
            assert [q[:3] for q in groups]==[q[:3] for q in mod['raster'][hd]],(n,hd,groups)
            assert all(abs(a[4]-b[4])==mod['width']+mod['gap'] and a[3]==b[3] for a,b in zip(groups,groups[1:])),(n,hd,groups)
    records=[];defs={};equipment={};validation={};variant='P-adaptive'
    for rec in recipes:
        rid=rec['id']
        if rec.get('geometry_source')=='house_graph':
            parts=recipe_graph_parts(rec)
            # All legacy face painters and equipment planners see the same
            # resolved part list as the mesh. Never read a stale snapshot.
            rec=dict(rec,preview_parts=parts)
        else:
            parts=build_resolved_parts(rec['house_graph'])
            if parts!=rec['preview_parts']:raise ValueError('RoPax graph and recipe disagree')
        house=mesh(parts,1);opts=rec['ropax_options'];defs[rid+'/'+variant]=parts
        deck='neutral' if rec.get('deck_colour')=='grey' else opts['deck']
        overlay=rec.get('overlays',{'hatches':True,'gear':True,'masts':True})
        # Independent gear / mast reroll seeds do not alter house geometry.
        import random
        density=opts['gear'];mast_mode=opts['mast']
        if rec.get('gear_seed'):
            density=random.Random(f"ropax-gear:{rec['gear_seed']}").choice(['light','full','cowl'])
        if rec.get('mast_seed'):
            mast_mode=random.Random(f"ropax-mast:{rec['mast_seed']}").choice(['short','radar'])
        gear,meta,_=geometry.make_gear(n,s,cfg,hm,rec,density)
        if rec.get('hatch_seed'):
            hatch_rng=random.Random(f"ropax-hatch:{rec['hatch_seed']}")
            for part in gear:
                if part['detail_role']=='hatch':
                    # Keep the supported footprint and every other fitting fixed.
                    part['box'][5]=part['box'][4]+hatch_rng.choice([.45,.60,.85])
                    part['ch']=hatch_rng.choice([.12,.18,.24])
        gear=[p for p in gear if overlay.get('hatches',False) and p['detail_role']=='hatch' or overlay.get('gear',False) and p['detail_role']!='hatch']
        # Hatch and gear have separate editable overlay layers. Trace together
        # first so their depth ordering is preserved when splitting the layers.
        gm=mesh(gear,1) if gear else None
        bp_part=next(p for p in parts if p['name']=='wheelhouse')
        mp,mm=paint.make_mast(bp_part,n,mast_mode) if overlay.get('masts') else ([],None)
        equipment[rid+'/'+variant]=dict(hatches=[p for p in gear if p['detail_role']=='hatch'],gear=[p for p in gear if p['detail_role']!='hatch'],masts=mp)
        gf=out/'house-geometry'/rid;gf.mkdir(parents=True,exist_ok=True);mesh_save(house,gf/'house-mesh.npz');write(gf/'graph.json',rec['house_graph']);write(gf/'equipment.json',equipment[rid+'/'+variant]);
        if gm is not None:mesh_save(gm,gf/'gear-mesh.npz')
        if mm is not None:mesh_save(mm,gf/'mast-mesh.npz')
        faces={};depths={}
        for hd in all_heads:
            dep,ids,norm,loc=rays.trace_house(s,house,idx,hd)
            faces[hd]=(ids,norm,loc,(ids!=0)&(dep<ds[hd]['depth']));depths[hd]=dep
        bi=list(house.component_names).index('wheelhouse')+1
        bp=paint.bridge_plan(bp_part,bi,faces)
        plan,lights,nav_study=plan_navigation(rec,house,parts,bp_part,bp,bi,faces,ds,val,deck,opts)
        write(gf/'decal-plan.json',dict(bridge=bp,house=plan,navigation=lights,navigation_study=nav_study))
        # The underlying house is traced without the stack for editable layer
        # recovery; preserve IDs so the same face-local plan can be reused.
        no_stack_ids=[j for j,name in enumerate(house.component_names,1) if next(p for p in parts if p['name']==name)['house_decals']['role']=='stack']
        from types import SimpleNamespace
        keep=~np.isin(house.component_ids,no_stack_ids)
        bare_mesh=SimpleNamespace(vertices=house.vertices[keep],normals=house.normals[keep],materials=house.materials[keep],component_ids=house.component_ids[keep],component_names=house.component_names)
        stats={}
        for hd in headings:
            d=ds[hd];face=faces[hd];ids,norm,loc,vis=face;dep=depths[hd];scale=next(v['scale'] for v in idx['sprites'] if v['heading']==hd)
            bg=paint.paint_sheer(dict(d,band=d['band'].copy()),val,sheer,opts['ramp'],deck)
            # Keep hull-side paint and openings as face-native decals in the
            # base; the weather-deck texture, rails and hull hint shading are
            # a separate, editable semantic pass.
            raw_hull=d['raw'].copy()
            plain=raw_hull.copy()
            sides=d['ids']==1
            first_storey=sides&np.isin(bg,WHITE_HOUSE)
            plain[first_storey]=bg[first_storey]
            for mod in (val['minor'],val['major']):
                for aperture in rays.module_mask(d,mod['start'],mod['width'],mod['gap'],mod['count'],mod['z0'],mod['z1']):
                    plain[aperture]=bg[aperture]
            audit={} if rec.get('_audit_design') else None
            hp,hinted,win,stack=house_layers(rec,house,face,plan,bp,hd,scale,deck,opts['roof'],lights,audit)
            if audit is not None:
                for mod in (val['minor'],val['major']):
                    for aperture in rays.module_mask(d,mod['start'],mod['width'],mod['gap'],mod['count'],mod['z0'],mod['z1']):
                        audit['apertures'] |= aperture&~vis
            base=plain.copy();base[vis]=hp[vis]
            full=bg.copy();full[vis]=hinted[vis]
            # Raw structure paint is a mesh-only layer, separate from decals.
            raw=raw_hull.copy();sh=legacy_house_tones(norm);raw[vis]=np.array(WHITE_HOUSE,np.uint8)[sh[vis]];raw[vis&(norm[...,2]>.88)]=9;raw[stack]=hp[stack]
            bare=base.copy()
            if stack.any():
                dd,ii,nn,ll=rays.trace_house(s,bare_mesh,idx,hd);ff=(ii,nn,ll,(ii!=0)&(dd<d['depth']));barehp,*_=house_layers(rec,house,ff,plan,bp,hd,scale,deck,opts['roof'],lights);under=plain.copy();under[ff[-1]]=barehp[ff[-1]];bare[stack]=under[stack]
            hatch=np.zeros_like(base);gear_layer=np.zeros_like(base);mast_layer=np.zeros_like(base)
            gear_dep=np.full(dep.shape,np.inf)
            if gm is not None:
                gt=rays.trace_house(s,gm,idx,hd);gear_dep=gt[0];layer=np.zeros_like(base);paint.gearpaint(layer,gt,d,dep,gear,gm)
                hatch_ids=[j for j,name in enumerate(gm.component_names,1) if next(p for p in gear if p['name']==name)['detail_role']=='hatch']
                hatch=np.where(np.isin(gt[1],hatch_ids),layer,0).astype(np.uint8);gear_layer=np.where(np.isin(gt[1],hatch_ids),0,layer).astype(np.uint8)
            if mm is not None:
                mt=rays.trace_house(s,mm,idx,hd);paint.mastpaint(mast_layer,mt,mp,mm,d,dep,gear_dep)
            # Layers are depth-tested independently then composed using the
            # existing Studio export contract. Hints never overwrite equipment.
            base_comp=base.copy()
            for layer in (hatch,gear_layer,mast_layer):
                base_comp=np.where(layer!=0,layer,base_comp).astype(np.uint8)
                full=np.where(layer!=0,layer,full).astype(np.uint8)
            assert np.array_equal(base_comp!=0,full!=0)
            dest=out/'sprites'/'g3'/variant;name=f'{rid}-{n}-{hd}.png';file=dest/name
            layerdir=out/'layers'/'g3'/variant/name[:-4];save(file,base_comp,pal)
            layers={'hull':plain,'house':np.where(vis&~stack,hp,0),'funnel':np.where(stack,hp,0),'base':base,'base-no-funnel':bare,'hatches':hatch,'gear':gear_layer,'masts':mast_layer,'mesh-only':raw,'house-decals':np.where(base!=raw,base,0),'windows-mask':np.where(win,15,0),'structure-mask':np.where(vis,15,0)}
            for label,pixels in layers.items():save(layerdir/(label+'.png'),pixels,pal)
            Image.fromarray(np.where(vis,ids,0).astype(np.uint8),'L').save(layerdir/'components.png')
            assert np.array_equal(np.where(layers['funnel']!=0,layers['funnel'],bare),base)
            assert np.array_equal(np.where(layers['house-decals']!=0,layers['house-decals'],raw),base)
            record=dict(size=n,cls=rid,variant=variant,heading=hd,file=str(file.relative_to(out)),layer_dir=str(layerdir.relative_to(out)),window_pixels=int(win.sum()),funnel_pixels=int(stack.sum()),funnel_top_pixels=int((stack&(norm[...,2]>.88)).sum()),funnel_screen_width=int(np.ptp(np.where(stack)[1])+1) if stack.any() else 0,structure_pixels=int(vis.sum()),hatch_pixels=int((hatch!=0).sum()),gear_pixels=int((gear_layer!=0).sum()),mast_pixels=int((mast_layer!=0).sum()))
            if audit is not None:
                from .design_quality import navigation_evidence
                unoccluded=vis&(hatch==0)&(gear_layer==0)&(mast_layer==0)
                record['design_navigation']=navigation_evidence(full,unoccluded,audit['apertures'],audit['locations'])
            if pixel_hints.requested(rec):
                delta=np.where(base_comp!=full,full,0).astype(np.uint8);op=layerdir/'pixel-hints'/(hd+'.png');fp=dest/'pixel-hints'/name
                save(op,delta,pal);save(fp,full,pal);assert np.array_equal(pixel_hints.apply_overlay(base_comp,delta),full)
                details={}
                for role,mask in [('hull',~vis),('roof-marker',vis&(norm[...,2]>.88)&~stack),('funnel',stack),('fittings',np.zeros_like(vis))]:
                    p=layerdir/f'hint-{role}.png';save(p,np.where(mask,delta,0),pal);details[role]=str(p.relative_to(out))
                record.update(pixel_hint_overlay=str(op.relative_to(out)),pixel_hint_applied=str(fp.relative_to(out)),pixel_hint_details=details,pixel_hint_pixels=int((delta!=0).sum()),pixel_hints_included=rec.get('pixel_hints')=='semantic')
            records.append(record)
            stats[hd]=dict(pixels=int((full!=0).sum()),bridge_pixels=int(win.sum()),funnel_pixels=int(stack.sum()),sha256=hashlib.sha256(full.tobytes()).hexdigest())
        validation[rid]=dict(bridge=bp,headings=stats,navigation=lights,navigation_study=nav_study)
    result=dict(generation=3,length=n,hull={k:v for k,v in s.items() if not k.startswith('_')},geometry=defs,deck_equipment=equipment,records=records,validation=validation)
    write(out/f'g3-{n}.json',result)
    return result
