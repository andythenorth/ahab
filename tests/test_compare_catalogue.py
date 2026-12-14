import json
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from tools.compare_catalogue_audits import compare
from src.render_variants import DIRS

class CatalogueCompare(unittest.TestCase):
    def test_exact_and_changed_and_missing(self):
        name='2-gcv-80-19-0-warm.json'; expected={name}
        data=dict(status='ok',case=name.removesuffix('.json'),recipe={'id':'sample'},headings={h:{'sha256':'1'*64,'red':4} for h in DIRS})
        with TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b';a.mkdir();b.mkdir()
            (a/name).write_text(json.dumps(data));(b/name).write_text(json.dumps(data))
            self.assertTrue(compare(a,b,expected)['exact'])
            data['headings']['SW']['sha256']='2'*64;(b/name).write_text(json.dumps(data))
            r=compare(a,b,expected);self.assertFalse(r['exact']);self.assertEqual(r['counts']['identical_rasters'],7)
            (b/name).unlink();self.assertFalse(compare(a,b,expected)['exact'])

    def test_audit_change_with_exact_raster(self):
        name='x.json';data=dict(status='ok',case='x',recipe={},headings={h:{'sha256':'1'*64,'red':4} for h in DIRS})
        with TemporaryDirectory() as d:
            a,b=Path(d)/'a',Path(d)/'b';a.mkdir();b.mkdir();(a/name).write_text(json.dumps(data))
            data['headings']['SW']['red']=5;(b/name).write_text(json.dumps(data))
            r=compare(a,b,{name});self.assertFalse(r['exact']);self.assertEqual(r['counts']['identical_rasters'],8)
