"""Exercise changed families in the packaged runtime."""
import io,re,unittest
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from src.composer import SIZES
from tests.compare_releases import Studio,HEADINGS
from tools.build_dist import build

class CargoStudio023(unittest.TestCase):
    def test_generation_and_export(self):
        with ExitStack() as stack:
            folder=Path(stack.enter_context(TemporaryDirectory(prefix='ahab-0623-')))
            archive=folder/'runtime.zip';build(archive)
            with ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                self.assertFalse(any('deck-lighter' in p for p in z.namelist()))
                z.extractall(folder)
            studio=Studio(folder/'ahab-ui');studio.start(stack)
            version=re.search(rb'^## ([^ ]+)',(folder/'ahab-ui'/'CHANGELOG.md').read_bytes(),re.M).group(1)
            self.assertIn(b'<p>'+version+b'</p>',studio.get('/'))
            self.assertNotIn(b'deck-lighter',studio.get('/api/catalog'))
            self.assertNotIn(b'Low deck lighter',studio.get('/deck-cargo-catalogue'))
            refs=[]
            for n in SIZES:
                run=studio.job('generate',dict(generation=3,family='tanker',size=n,count=2,seed=1024,hull='auto',overlays=dict(hatches=True,gear=True,mast=True)))
                self.assertEqual(len(run['items']),2)
                self.assertEqual({i['recipe']['tank_deck'] for i in run['items']},{'standard','parcel'})
                refs.append(studio.reference(run))
            run=studio.job('generate',dict(generation=3,family='deck-cargo',size=80,count=2,seed=19,hull='auto',overlays=dict(hatches=True,gear=True)))
            self.assertTrue(all(i['recipe']['architecture']=='North Sea supply vessel' for i in run['items']))
            refs.append(studio.reference(run))
            export=studio.job('export',{'items':[refs[4],refs[-1]]})
            with ZipFile(io.BytesIO(studio.get(export['download']))) as z:
                self.assertIsNone(z.testzip())
                for item in export['items']:
                    self.assertEqual(set(item['production_images']),HEADINGS)
