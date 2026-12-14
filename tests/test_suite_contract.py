"""Tests of suite assignment, including positive and negative controls."""
import unittest
from pathlib import Path
from tests.suite_selection import memberships, verify_inventory
from tests.suite_manifest import MEMBERSHIP
from tools.capture_raster_references import TARGETS

ROOT = Path(__file__).resolve().parents[1]


def flatten(suite):
    for entry in suite:
        if isinstance(entry, unittest.TestSuite):
            yield from flatten(entry)
        else:
            yield entry


class SuiteContract(unittest.TestCase):
    def test_inventory_is_complete(self):
        loader = unittest.TestLoader()
        suite = loader.discover(str(ROOT/'tests'), top_level_dir=str(ROOT))
        self.assertFalse(loader.errors, loader.errors)
        nodeids = []
        for test in flatten(suite):
            module, cls, name = test.id().rsplit('.', 2)
            nodeids.append(module.replace('.', '/') + '.py::' + cls + '::' + name)
        self.assertEqual(len(nodeids), len(set(nodeids)))
        verify_inventory(nodeids)
        # All explicit historical capture targets must remain outside the routine suite.
        for module, cases in TARGETS.items():
            for case in cases:
                self.assertEqual(memberships(f'tests/{module}.py::{case}'), ('machinery',))

    def test_positive_and_negative_routing(self):
        contact = 'tests/test_0668_vents.py::ApprovedVentGeometry::test_contacts_and_graph'
        raster = 'tests/test_0668_vents.py::ApprovedVentGeometry::test_approved_rasters'
        comparator = 'tests/test_raster_reference.py::RasterReferenceContract::test_strict_by_default_and_capture_is_explicit'
        self.assertEqual(memberships(contact), ('design',))
        self.assertEqual(memberships(raster), ('machinery',))
        self.assertEqual(memberships(comparator), ('checks',))
        self.assertTrue(all(tags for tags in MEMBERSHIP.values()))
        with self.assertRaisesRegex(ValueError, 'Unclassified test'):
            memberships('tests/test_new.py::New::test_unassigned')
        with self.assertRaisesRegex(ValueError, 'stale='):
            verify_inventory([], {'retired': ('design',)})
        with self.assertRaisesRegex(ValueError, 'unclassified='):
            verify_inventory(['new'], {})

    def test_rejects_invalid_membership(self):
        for tags in ((), ('bogus',), ('design', 'design'), 'design'):
            with self.subTest(tags=tags), self.assertRaisesRegex(ValueError, 'Invalid suite membership'):
                memberships('case', {'case': tags})
