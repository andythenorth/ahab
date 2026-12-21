"""Executable vocabulary, advisory expansion checks, and real raster examples."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image
from src.composition import materials, decals, components, specimens, mesh_geometry
from src.composition.catalogue import catalogue
from src.composition.check import snapshot, differences, BASELINE
from src.house_design import material_profiles, aperture_layout, structure_shader
from src.palette import load_palette
from src.paths import APP_ROOT


class Composition(unittest.TestCase):
    def test_inventory_and_catalogue(self):
        current=snapshot()
        baseline=json.loads(BASELINE.read_text())['libraries']
        self.assertTrue(current['materials']);self.assertTrue(current['decals'])
        self.assertNotIn('meshes',current)
        self.assertEqual(len(components.find('funnel')),5)
        self.assertEqual(len(components.find('mast')),1)
        self.assertNotIn('enclosure.r26-80-compact', current['components'])
        self.assertIs(components.get('funnel.round'),mesh_geometry.get('funnel.round'))
        with self.assertRaises(KeyError):catalogue('meshes')
        for kind,lib in [('materials',materials),('decals',decals),('components',components),('specimens',specimens)]:
            data=catalogue(kind)
            self.assertEqual({d.id for d in lib.definitions()},{d['id'] for d in data['definitions']})
            for row in data['definitions']:
                self.assertEqual(row['source'],lib.get(row['id']).metadata()['source'])
                if kind in ('specimens','components','decals') or row['id'] in baseline.get(kind, {}):
                    self.assertTrue(row['previews'])
                self.assertIn(lib.get(row['id']),lib.find(*row['tags']))
                for image in row['previews']:
                    with Image.open(APP_ROOT/'composition-previews'/image['file']) as p:
                        self.assertEqual(p.mode,'P')
                        self.assertEqual(p.getpalette(),load_palette())
                        self.assertTrue(np.any(np.asarray(p)))
            with self.assertRaises(KeyError):lib.get('not.a.definition')

    def test_funnel_mesh_presets_and_ownership(self):
        from src.composition import mesh_instances
        from src.render_variants import mesh
        from src.component_geometry import sweep_bounds
        for d in components.find('funnel'):
            for preset in d.parameters['preset']:
                record=dict(id='stack',kind='instance',component=d.id,origin=[12,0,4],parameters=dict(preset=preset))
                part=mesh_instances.resolve(record)
                legacy={k:v for k,v in record.items() if k!='component'};legacy['mesh']=d.id
                self.assertEqual(part,mesh_instances.resolve(legacy))
                self.assertEqual(part,d.instantiate([12,0,4],preset=preset,name='stack'))
                self.assertTrue(len(mesh([part],1).vertices))
                if 'sweep' in part:
                    np.testing.assert_allclose(sweep_bounds(part['sweep']),part['box'])
                owned=dict(id='stack',kind='singleton',derived_from=d.id,part=part)
                resolved=mesh_instances.resolve(owned)
                self.assertEqual(resolved,part)
                self.assertIsNot(resolved,part)
        d=components.get('funnel.oval')
        p=d.instantiate(preset='sloping')
        rings=np.asarray(p['sweep'])
        np.testing.assert_array_equal(rings[0,:,:2],rings[1,:,:2])
        self.assertGreater(rings[1,np.argmin(rings[1,:,0]),2],rings[1,np.argmax(rings[1,:,0]),2])
        with self.assertRaises((KeyError,ValueError)):
            mesh_instances.resolve(dict(id='stack',kind='instance',component=d.id,origin=[0,0,0],parameters=dict(preset='unknown')))

    def test_production_funnel_library_consumption(self):
        from unittest.mock import patch
        from src.composer import generate, HULLS, hull_input
        from src.render_variants import design, mesh
        from src.composition import mesh_instances, funnel_meshes
        from src.primitives import cylinder_sections, box_sections
        record=funnel_meshes.round_record('funnel-test',[10,3,7],1.53,7.91,segments=16,fixed=True)
        self.assertEqual(record['component'],'funnel.round')
        self.assertEqual(mesh_instances.resolve(record)['cylinder'],[10,3,7,1.53,7.91])
        with self.assertRaises(ValueError):
            mesh_instances.resolve({**record,'parameters':{'preset':'standard','fit':{'vertices':[]}}})
        np.testing.assert_array_equal(funnel_meshes.native_round_sections((10,0,4),1.4,5.3),cylinder_sections((10,0,4),1.4,5.3))
        np.testing.assert_array_equal(funnel_meshes.native_chamfer_sections(8,12,3,4,5,front=.55,rear=.5),box_sections(8,12,3,4,5,front=.55,rear=.5))
        for g,f,want in [(2,'gcv','funnel.round'),(2,'barge','funnel.round'),
                         (2,'trawler','funnel.round'),(3,'ropax','funnel.swept'),
                         (4,'deck-cargo','funnel.chamfered')]:
            with patch.object(mesh_instances,'resolve',wraps=mesh_instances.resolve) as resolver:
                r=generate(g,f,80,'auto',19,0,0)
                spec,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
                mesh(design(spec,r),1)
                self.assertIn(want,{c.args[0]['component'] for c in resolver.call_args_list})

    def test_deck_and_wall_equivalence(self):
        # Historical recipe aliases, including rail-join restoration, must
        # resolve to the same exact material ramp as the legacy compatibility map.
        from src.house_design.decals import ROOF
        self.assertEqual(ROOF, {key: materials.get(ident).palette
                                for key, ident in materials.ROOF_MATERIALS.items()})
        rng=np.random.default_rng(2);mask=rng.random((31,23))>.5
        normal=rng.uniform(-1,1,(31,23,3));tones=structure_shader.legacy_or_view_tones(normal)
        for key,profile in [('deck.brown',material_profiles.DECK_BROWN),('deck.neutral',material_profiles.DECK_NEUTRAL)]:
            a=np.full(mask.shape,99,np.uint8);b=a.copy();y,x=np.indices(mask.shape)
            a[mask]=np.asarray(profile)[(x[mask]+y[mask])%2]
            materials.get(key).apply(b,mask)
            np.testing.assert_array_equal(a,b)
        a=np.full(mask.shape,99,np.uint8);b=a.copy();a[mask]=np.array(material_profiles.WHITE_HOUSE)[tones[mask]]
        materials.get('house.white').apply(b,mask,normals=normal)
        np.testing.assert_array_equal(a,b)

    def test_native_windows_parameterised(self):
        # Stable test identity; dimensions are now fixed definitions rather
        # than arbitrary arguments to a family/pattern decal.
        from src.composition.decal_placement import repeat, fits
        y,x=np.indices((8,25));face=np.ones_like(x,bool)
        norm=np.zeros(face.shape+(3,));norm[...,0]=-1
        self.assertEqual({(d.width,d.height) for d in decals.find('window')},{(1,1),(2,1),(1,2),(2,2)})
        for old_id in ('window.native-rectangle','window.gcv-fitted','window.fitted-wheelhouse-access','window.steam-mail','window.steam-passenger','window.inland-wheelhouse','window.conventional-row'):
            with self.assertRaises(KeyError):decals.get(old_id)
        for d in decals.find('window'):
            for stations in ([3,7,11],[3,7,11,15,19]):
                a=np.full(x.shape,11,np.uint8);b=a.copy();occupied=np.zeros_like(face)
                targets=[(3,station) for station in stations]
                placements=repeat(d,face,targets)
                self.assertEqual(len(placements),len(stations))
                self.assertEqual(placements,repeat(d,face,targets))
                for row,col in placements:
                    self.assertTrue(fits(d,face,row,col,blocked=occupied))
                    mask=d.apply(b,row=row,col=col,face=face,normals=norm,heading='SW',blocked=occupied)
                    self.assertTrue(np.all(aperture_layout.interior4(face)[mask]))
                    self.assertEqual(mask.sum(),d.width*d.height)
                    occupied|=mask
                np.testing.assert_array_equal(b[~occupied],a[~occupied])
                self.assertEqual(occupied.sum(),len(stations)*d.width*d.height)
                self.assertTrue(set(b[occupied]).issubset(decals.GLAZING))
        with self.assertRaises(KeyError):decals.window(3,1)

    def test_decal_intrinsic_constraints_and_gaps(self):
        from src.composition.decal_placement import fits, nearest
        face=np.ones((8,9),bool);norm=np.zeros(face.shape+(3,));norm[...,0]=1
        a=np.full(face.shape,11,np.uint8);before=a.copy();d=decals.window(2,2)
        for row,col in ((0,0),(-1,3),(7,7)):
            with self.assertRaises(ValueError):d.apply(a,row=row,col=col,face=face,normals=norm,heading='SW')
        hole=face.copy();hole[3,3]=False
        with self.assertRaises(ValueError):d.apply(a,row=2,col=2,face=hole,normals=norm)
        blocked=np.zeros_like(face);blocked[2,4]=True
        with self.assertRaises(ValueError):d.apply(a,row=2,col=2,face=face,normals=norm,blocked=blocked)
        np.testing.assert_array_equal(a,before)
        self.assertIsNone(nearest(d,np.zeros_like(face),3,3))
        door=decals.get('door.panelled-1x3');landing=np.zeros_like(face);landing[7,3]=True
        self.assertFalse(fits(door,face,4,3))
        self.assertTrue(fits(door,face,4,3,landing=landing))
        mask=door.apply(a,row=4,col=3,face=face,landing=landing);self.assertEqual(a[4:7,3].tolist(),[71,71,70])
        # A gapped stencil is supported without treating its transparent
        # centre as paint or occupancy. This test definition is not vocabulary.
        gapped=replace(d,pattern=((17,0,17),))
        a[:]=11
        mask=gapped.apply(a,row=2,col=2,face=face,normals=norm,heading='SW')
        self.assertFalse(mask[2,3]);self.assertEqual(a[2,3],11)
        self.assertEqual(mask.sum(),2)
        b=before.copy();gapped.apply(b,row=2,col=2,face=face,normals=norm,heading='NE')
        self.assertNotEqual(int(a[2,2]),int(b[2,2]))

    def test_door_and_lamp_atlas_footprints(self):
        from src.composition.decal_placement import fits
        from src.house_design.navigation_lights import housed_centres,paint_lamp
        face=np.ones((7,9),bool);p=np.full(face.shape,13,np.uint8)
        for w in (1,2):
            for h in (2,3):
                d=decals.get(f'door.solid-{w}x{h}')
                self.assertEqual((d.width,d.height),(w,h))
                mask=d.apply(p,row=2,col=3,face=face,landing=np.ones_like(face))
                self.assertEqual(int(mask.sum()),w*h)
        for colour,name in ((183,'port'),(94,'starboard')):
            d=decals.get('light.'+name+'-housed')
            self.assertEqual(d.pattern,((1,colour,1),))
            self.assertEqual(decals.get('light.'+name).pattern,((colour,),))
            blocked=np.zeros_like(face);blocked[2,4]=True
            self.assertFalse(fits(d,face,2,3,blocked=blocked))
            self.assertFalse(housed_centres(face&~blocked)[2,3])
            before=p.copy()
            with self.assertRaises(ValueError):paint_lamp(p,2,3,colour,face&~blocked)
            np.testing.assert_array_equal(p,before)
            paint_lamp(p,2,3,colour,face)
            self.assertEqual(p[2,2:5].tolist(),[1,colour,1])
            self.assertFalse(housed_centres(face)[2,0])

    def test_projected_apertures_only_promote_exact_stencils(self):
        from unittest.mock import patch
        face=np.zeros((8,12),bool)
        face[2:4,2:4]=True;face[2:4,6:9]=True;face[5,6]=True;face[6,6:8]=True
        p=np.zeros_like(face,dtype=np.uint8);n=np.zeros(face.shape+(3,));n[...,1]=-1
        with patch.object(decals,"paint_fitted",wraps=decals.paint_fitted) as spy:
            decals.paint_glazing(p,face,n,heading="SW")
            self.assertEqual([c.args[0].id for c in spy.call_args_list],["window.rectangle-2x2"])
        np.testing.assert_array_equal(p!=0,face)
        self.assertTrue(set(p[face])<=set(decals.GLAZING))
        p[:]=0
        with patch.object(decals,"paint_fitted",wraps=decals.paint_fitted) as spy:
            decals.paint_access(p,face)
            self.assertEqual([c.args[0].id for c in spy.call_args_list],["door.solid-2x2"])
        np.testing.assert_array_equal(p!=0,face)

    def test_expansion_warnings_nonblocking_and_integrity(self):
        current=snapshot();baseline=copy.deepcopy(current)
        self.assertFalse(any('WARNING' in x for x in differences(current,baseline)))
        gone=next(iter(baseline['materials']));h=baseline['materials'].pop(gone);baseline['materials']['old.example']=h
        baseline['decals'][next(iter(baseline['decals']))]='changed'
        lines='\n'.join(differences(current,baseline));self.assertIn('Possible rename',lines);self.assertIn('Changed decal',lines)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'baseline.json';p.write_text(json.dumps({'libraries':baseline}));before=p.read_bytes()
            proc=subprocess.run([sys.executable,'-m','src.composition.check','--baseline',str(p)],cwd=APP_ROOT,capture_output=True,text=True)
            self.assertEqual(proc.returncode,0);self.assertIn('New material',proc.stdout);self.assertEqual(p.read_bytes(),before)
        d=materials.definitions()[0]
        for entries in ((d,d),(replace(d,palette=(0,)),),(replace(d,palette=(256,)),)):
            mod=SimpleNamespace(definitions=lambda:entries,get=lambda k:entries[0])
            with self.assertRaises(ValueError):snapshot({'materials':mod})
        broken=SimpleNamespace(definitions=lambda:(d,),get=lambda k:None)
        with self.assertRaises(ValueError):snapshot({'materials':broken})

    def test_executable_specimens_match_catalogue(self):
        from tools.build_composition_catalogue import material_examples,decal_examples
        from src.composition.laboratory import preview_environment
        with tempfile.TemporaryDirectory() as tmp:
            for lib,fn in ((materials,material_examples),(decals,decal_examples)):
                payload=json.loads((APP_ROOT/'composition-previews/manifest.json').read_text())
                manifest=payload['previews']
                for definition in lib.definitions():
                    if definition.id not in manifest:continue
                    for entry in fn(definition,Path(tmp)):
                        with Image.open(Path(tmp)/entry['file']) as a, Image.open(APP_ROOT/'composition-previews'/entry['file']) as b:
                            self.assertEqual(a.mode, b.mode)
                            self.assertTrue(np.any(np.asarray(a)))
                            if payload.get('environment') == preview_environment():
                                self.assertEqual(a.size,b.size,entry['file'])
                                self.assertEqual(a.tobytes(),b.tobytes(),entry['file'])
                            self.assertEqual(a.getpalette(),b.getpalette())
                            self.assertTrue(set(definition.palette)&set(np.asarray(a).ravel()),entry['file'])

    def test_components_extracted_from_authoritative_graph(self):
        from src.composer import generate
        from src.house_design.resolved import recipe_graph_parts
        for definition in components.definitions():
            if definition.operation == 'mast':
                for h in definition.parameters['height']:
                    eq = definition.equipment(height=h)
                    self.assertEqual(len(eq['mast_solids']),3)
                    self.assertEqual(len(eq['gear_solids']),1)
                with self.assertRaises(ValueError): definition.equipment(height=3.14)
                continue
            if definition.operation=='reference':
                from src.composition.reference_wheelhouse import selected
                for preset in definition.parameters['preset']:
                    part=definition.instantiate(preset=preset)
                    self.assertEqual(selected(part),definition.resolve(preset))
                for mesh_id in definition.mesh_ids:mesh_geometry.get(mesh_id)
                with self.assertRaises(KeyError):definition.resolve('not-a-preset')
                continue
            if definition.operation in ('funnel','wing','fitting'):
                self.assertTrue(definition.instantiate())
                if definition.operation=='funnel':self.assertEqual(definition.material_ids,('funnel.painted-steel',))
                continue
            ref=definition.metadata()['definition']['reference']
            r=generate(2,ref['family'],ref['length'],'auto',ref['seed'],ref['ordinal'],ref['strength'])
            self.assertEqual(r['hull_id'],ref['hull'])
            part=definition.instantiate(origin=ref['origin'])
            actual=next(p for p in recipe_graph_parts(r) if p['name']=='wheelhouse')
            np.testing.assert_allclose(part['box'],actual['box'],atol=1e-12)
            if 'poly' in actual:np.testing.assert_allclose(part['poly'],actual['poly'],atol=1e-12)
            self.assertEqual(part['house_decals'],actual['house_decals'])
        for specimen in specimens.definitions():
            with self.assertRaises(KeyError):components.get(specimen.id)

    def test_component_finishing_and_laboratory(self):
        from src.composition.laboratory import render_component,render_decal,base
        from src.house_design.decals import paint_faces
        for d in components.definitions():
            a=render_component(d.id,'SW');b=render_component(d.id,'SW')
            np.testing.assert_array_equal(a,b)
            self.assertTrue(np.any(a))
        untreated=base('specimen.wheelhouse','SW')[0]
        a=render_decal('specimen.wheelhouse','window.rectangle-1x1','SW')
        b=render_decal('specimen.wheelhouse','window.rectangle-2x2','SW')
        np.testing.assert_array_equal(a!=0,untreated!=0)
        np.testing.assert_array_equal(b!=0,untreated!=0)
        self.assertFalse(np.array_equal(a,b))

    def test_current_funnel_role_and_livery(self):
        from src.composition import specimens
        _,hit=specimens.scene_hits('specimen.funnel','SW')
        p=np.zeros(hit.ids.shape,np.uint8);roles=p.copy()
        d=materials.get('funnel.painted-steel');part=specimens.get('specimen.funnel').scene()[0]
        d.apply(p,hit.visible,normals=hit.normals,height=hit.world[...,2],heading='SW',cylinder=part['cylinder'],roles=roles)
        self.assertTrue(np.any(roles==1));self.assertTrue(np.any(roles==2))
        self.assertTrue(set(p[roles==1]).issubset(material_profiles.FUNNEL_LIVERY))
        self.assertFalse(set(p[roles==2]) & set(material_profiles.FUNNEL_LIVERY))

    def test_single_production_funnel_and_replay(self):
        from src.composer import generate
        from src.house_design.material_profiles import (FUNNEL_LIVERY, funnel_ramp,
            funnel_render_policy, historical_funnel_livery)
        d=materials.get('funnel.painted-steel')
        self.assertEqual(materials.find('funnel'),(d,))
        self.assertEqual(d.palette,FUNNEL_LIVERY)
        self.assertEqual(len(materials.definitions()),7)
        self.assertEqual(materials.get('hull.purple').palette,tuple(range(136,143)))
        self.assertEqual(material_profiles.HOUSE_ROOF_RESERVED,tuple(range(40,48)))
        self.assertEqual(material_profiles.FUNNEL_RESERVED,tuple(range(162,170)))
        self.assertFalse(set(material_profiles.HOUSE_ROOF_RESERVED)&set(material_profiles.FUNNEL_RESERVED))
        self.assertNotIn(183,material_profiles.HOUSE_ROOF_RESERVED+material_profiles.FUNNEL_RESERVED)
        # Compare the extracted hull material with the pre-extraction formula.
        normals=np.array([[[.6,.8,0.],[-.8,.6,0.]],[[0.,0.,1.],[1.,0.,0.]]])
        world=np.zeros((2,2,3));world[...,2]=[[1.,2.],[3.,4.]]
        out=np.full((2,2),99,np.uint8);mask=np.array([[True,False],[True,True]])
        materials.get('hull.purple').apply(out,mask,normals=normals,world=world,draft=1.,deck_height=4.)
        horizontal=normals.copy();horizontal[...,2]=0
        horizontal/=np.maximum(np.linalg.norm(horizontal,axis=-1,keepdims=True),1e-8)
        light=horizontal@np.array([.72,-.33,0.])
        height=np.clip((world[...,2]-.64)/3.36,0,1.3)
        expected=136+np.clip(np.floor(.75+2.65*height+1.65*light+.15),0,6).astype(np.uint8)
        np.testing.assert_array_equal(out[mask],expected[mask])
        self.assertEqual(out[~mask].tolist(),[99])
        for old in ('funnel.red','house.ochre','deck.tan','deck.brown-contrast','roof.steam','roof.wheelhouse-legacy-grey'):
            with self.assertRaises(KeyError):materials.get(old)
        current=generate(2,'bulker',80,'auto',42,0)
        self.assertEqual(current['funnel_material'],d.id)
        recipe=dict(current)
        with funnel_render_policy(recipe):
            self.assertEqual(funnel_ramp((60,63,65,62)),FUNNEL_LIVERY)
            with historical_funnel_livery():
                self.assertEqual(funnel_ramp((60,63,65,62)),(60,63,65,62))
            with funnel_render_policy(current):
                self.assertEqual(funnel_ramp((60,63,65,62)),FUNNEL_LIVERY)
        self.assertEqual(funnel_ramp((60,63,65,62)),FUNNEL_LIVERY)
        with self.assertRaises(ValueError):
            with funnel_render_policy({'funnel_material':'funnel.red'}):pass

    def test_canonical_funnel_cap_band_and_ownership(self):
        d=materials.get('funnel.painted-steel');parts,h=specimens.scene_hits('specimen.funnel','SW')
        # Keep sentinel pixels outside owned geometry unchanged.
        p=np.full(h.ids.shape,99,np.uint8);roles=np.zeros_like(p)
        args=dict(normals=h.normals,height=h.world[...,2],heading='SW',cylinder=parts[0]['cylinder'])
        d.apply(p,h.visible,stripe=(7,8,10,9),roles=roles,**args)
        self.assertTrue(np.any(roles==3));self.assertTrue(np.any(roles==2))
        self.assertTrue(np.all(p[~h.visible]==99))
        self.assertTrue(np.all(np.isin(p[roles==1],d.palette)))
        self.assertFalse(np.any(np.isin(p[roles==2],d.palette)))
        with self.assertRaises(ValueError):d.apply(p,h.visible,profile=structure_shader.R124_FUNNEL,**args)
