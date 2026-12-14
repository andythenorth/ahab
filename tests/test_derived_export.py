"""Exercise the Studio export endpoint against the reviewed indexed fixtures."""
from tests.raster_reference import assert_raster, assert_headings
import hashlib
import io
import json
import threading
import time
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import urlopen

import numpy as np
from PIL import Image
from ui import __main__ as studio


class DerivedExport(unittest.TestCase):
    def test_mixed_profile_export(self):
        fixture = Path(__file__).parent / 'fixtures/collier-linked-run-0684.json'
        rows = json.loads(fixture.read_text())
        run = '0123456789abcdef'
        recipes = []
        for i, row in enumerate(rows):
            r = row['recipe']
            r['id'] = f'case-{i}'
            r['house_graph']['candidate'] = r['id']
            recipes.append(r)
        with TemporaryDirectory() as tmp, patch.object(studio, 'RUNS', Path(tmp)), \
                patch.object(studio, 'JOBS', {}), patch.object(studio, 'POOL', None):
            folder = Path(tmp) / run
            folder.mkdir()
            studio.write_json(folder / 'recipes.json', recipes)
            items = [dict(run=run, id=r['id'], pixel_hints=True) for r in recipes]
            with studio.ThreadingHTTPServer(('127.0.0.1', 0), studio.Handler) as server:
                url = f'http://127.0.0.1:{server.server_port}'
                threading.Thread(target=server.serve_forever, daemon=True).start()
                try:
                    with urlopen(url+'/api/export', json.dumps(dict(items=items)).encode(), timeout=30) as response:
                        job = json.load(response)['job']
                    deadline = time.monotonic()+300
                    state = studio.JOBS[job]
                    while state['status']=='running' and time.monotonic()<deadline:
                        time.sleep(.1)
                    self.assertEqual(state['status'], 'complete', state['error'])
                    with urlopen(url+state['download'], timeout=30) as response:
                        data = response.read()
                finally:
                    server.shutdown()
                    if studio.POOL is not None:
                        studio.POOL.shutdown()
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertIsNone(z.testzip())
                manifest = json.loads(z.read('manifest.json'))
                self.assertEqual(len(manifest['items']), len(rows))
                for i, row in enumerate(rows):
                    hid = row['hull']
                    self.assertIn(f'frozen-hulls/{hid}/mesh.npz', z.namelist())
                    derived = [p for p in z.namelist() if p.startswith(hid+'/')
                               and '/derived-hulls/' in p and p.endswith('/profile.json')]
                    self.assertEqual(len(derived), 1)
                    prefix = derived[0].removesuffix('profile.json')
                    for file in ['mesh.npz','surface_ids.npy','headings.json','spec.json']:
                        self.assertIn(prefix+file, z.namelist())
                    for heading, expected in row['hashes'].items():
                        self.assertIn(prefix+heading+'.png', z.namelist())
                        path = f'production/case-{i}-export{i:02d}/{heading}.png'
                        with Image.open(io.BytesIO(z.read(path))) as image:
                            assert_raster(self, image, expected, [i,hid,heading])

    def test_generated_mixed_profile_export(self):
        """Generate through HTTP, select a base and derived recipe, then export."""
        from src.composer import HULLS, hull_input
        from src.render_variants import task, DIRS
        from src.hull_profile import resolve_profile_attachment
        with TemporaryDirectory() as tmp, patch.object(studio, 'RUNS', Path(tmp)), \
                patch.object(studio, 'JOBS', {}), patch.object(studio, 'POOL', None):
            with studio.ThreadingHTTPServer(('127.0.0.1', 0), studio.Handler) as server:
                url = f'http://127.0.0.1:{server.server_port}'
                threading.Thread(target=server.serve_forever, daemon=True).start()
                def post(path, payload):
                    with urlopen(url+path, json.dumps(payload).encode(), timeout=30) as response:
                        job=json.load(response)['job']
                    state=studio.JOBS[job];deadline=time.monotonic()+300
                    while state['status']=='running' and time.monotonic()<deadline:
                        time.sleep(.1)
                    self.assertEqual(state['status'],'complete',state['error'])
                    return job,state
                try:
                    for count in (4,8):
                        started=time.monotonic()
                        run,state=post('/api/generate',dict(generation=2,family='bulker',size=96,
                            count=count,seed=19,hull='collier-g2-96-r20-a',strength=1,
                            overlays=dict(hatches=True,gear=True,masts=True),pixel_hints='semantic',deck_colour='warm'))
                        self.assertEqual(len(state['items']),count)
                        print(f'HTTP 96 A count={count}: {time.monotonic()-started:.2f}s',flush=True)
                        unchanged=next(i for i in state['items'] if i['hull_asset']['profile'] is None)
                        derived=next(i for i in state['items'] if i['hull_asset']['profile'] is not None)
                    selected=[unchanged,derived]
                    job,export=post('/api/export',dict(items=[dict(run=run,id=i['recipe']['id'],pixel_hints=True) for i in selected]))
                    with urlopen(url+export['download'],timeout=30) as response:data=response.read()
                finally:
                    server.shutdown()
                    if studio.POOL is not None:studio.POOL.shutdown()
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertIsNone(z.testzip())
                manifest=json.loads(z.read('manifest.json'));self.assertEqual(len(manifest['items']),2)
                for item in manifest['items']:
                    r=item['recipe'];a=item['hull_asset'];hid=r['hull_id']
                    self.assertEqual(a['frozen_id'],hid)
                    self.assertIn(f'frozen-hulls/{hid}/mesh.npz',z.namelist())
                    h=next(h for h in HULLS if h['id']==hid);s,idx=hull_input(h)
                    base=json.loads((Path(s['_hull_dir'])/'profile.json').read_text())
                    profile,_=resolve_profile_attachment(s,r,base)
                    self.assertEqual(profile,a['profile'])
                    if profile is not None:
                        prefix=a['derived_asset_dir']+'/'
                        self.assertEqual(json.loads(z.read(prefix+'profile.json')),profile)
                        for name in ('mesh.npz','surface_ids.npy','spec.json','headings.json',*(d+'.png' for d in DIRS)):
                            self.assertIn(prefix+name,z.namelist())
                    else:self.assertIsNone(a['derived_asset_dir'])
                    # Replay from the exported recipe and compare every indexed sprite.
                    with TemporaryDirectory() as replay:
                        result=task((s,idx,[r],DIRS,Path(replay)))
                        self.assertEqual(len(result['records']),8)
                        for rec in result['records']:
                            hd=rec['heading'];path=f'production/{r["id"]}/{hd}.png'
                            with Image.open(io.BytesIO(z.read(path))) as expected, Image.open(Path(replay)/rec['pixel_hint_applied']) as actual:
                                self.assertEqual(expected.mode,'P');self.assertEqual(expected.size,actual.size)
                                self.assertEqual(expected.getpalette(),actual.getpalette());self.assertEqual(expected.info.get('transparency'),actual.info.get('transparency'))
                                self.assertEqual(expected.tobytes(),actual.tobytes())
