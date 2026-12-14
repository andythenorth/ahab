from tests.raster_reference import assert_raster, assert_headings
from tests.vent_history import historical_vent_geometry
import unittest
import hashlib
from unittest.mock import patch
from src.house_design.material_profiles import (FUNNEL_LIVERY, funnel_ramp,
    funnel_band_ramp, historical_funnel_livery)
from src.palette import load_palette

class FunnelLivery(unittest.TestCase):
    def test_reserved_red_ramp(self):
        self.assertEqual(FUNNEL_LIVERY,(180,181,182,184))
        self.assertEqual(funnel_ramp((40,42,43,44)),FUNNEL_LIVERY)
        self.assertEqual(funnel_ramp((44,40,42,43)),(184,180,181,182))
        for i in FUNNEL_LIVERY:
            r,g,b=load_palette()[3*i:3*i+3]
            self.assertGreater(r,max(g,b))
        self.assertTrue(set(FUNNEL_LIVERY).isdisjoint((178,179,183)))
    def test_neutral_bands_and_historical_replay(self):
        self.assertEqual(funnel_band_ramp((10,12,13)),(10,12,13))
        self.assertTrue(set(funnel_band_ramp((40,41,43))).issubset(FUNNEL_LIVERY))
        with historical_funnel_livery():
            self.assertEqual(funnel_ramp((40,42,43,44)),(40,42,43,44))
        self.assertEqual(funnel_ramp((40,42,43,44)),FUNNEL_LIVERY)

    @historical_vent_geometry()
    @patch('src.house_design.freight.plan_motor_helm', side_effect=lambda n, seed, index, start, stop, base_start, bridge_start, bridge_end, stack_width, tiered: (base_start, start, bridge_start, bridge_end))
    def test_production_rasters(self, _historical_helm):
        import json
        from pathlib import Path
        from tools.verify_funnel_livery import case, generate, go
        def historical_generate(*args, **kwargs):
            r=generate(*args, **kwargs)
            if r['generation']==3 and r['family'] in ('gcv','bulker','packet','tanker'):
                r.pop('structure_shader', None)
            return r
        rows=json.loads((Path(__file__).with_name('fixtures')/'funnel-0666-approved.json').read_text())
        for ref in rows:
            g,f,n,seed,ordinal,deck=ref['case'].split('-') if 'deck-cargo' not in ref['case'] else ref['case'].replace('deck-cargo','deck_cargo').split('-')
            args=(int(g),f.replace('_','-'),int(n),int(seed),int(ordinal),deck,True)
            with self.subTest(case=ref['case']):
                images=[]
                def capture_go(*a, **kw):
                    result=go(*a,**kw)
                    images.append(result)
                    return result
                with patch('tools.verify_funnel_livery.generate', side_effect=historical_generate), patch('tools.verify_funnel_livery.go',side_effect=capture_go):
                    row=case(args)
                self.assertEqual(row['status'],'ok',row.get('traceback'))
                self.assertEqual(set(row['headings']),set(ref['headings']))
                for hd,expected in ref['headings'].items():
                    actual=row['headings'][hd]
                    # These semantic invariants are never bypassed, even in capture mode.
                    self.assertEqual(actual['other_chromatic'],[])
                    for k in ('reserved_outside','base_reserved_outside','changed_outside','base_changed_outside','silhouette','base_silhouette','ownership_changed'):
                        self.assertEqual(actual[k],0,(hd,k))
                    counts={k:actual[k] for k in expected if k not in ('sha256','old_sha256')}
                    old_counts={k:expected[k] for k in counts}
                    for k,j in [('sha256',0),('old_sha256',1)]:
                        if k in expected:
                            self.assertEqual(actual[k],hashlib.sha256(images[j][hd][1].tobytes()).hexdigest())
                            kwargs=dict(measurements=counts,expected_measurements=old_counts) if j==0 else {}
                            assert_raster(self,images[j][hd][1],expected[k],[ref['case'],hd,k],**kwargs)
