"""Test purpose classification. No inferred/default suite memberships."""
from .suite_manifest import MEMBERSHIP

SUITES = {
    'design': 'Geometry, composition and application of procedural finish rules',
    'machinery': 'Implementation and native pipeline, including historical goldens',
    'checks': 'Validation and comparison machinery: positive and negative controls',
}


def memberships(nodeid, manifest=MEMBERSHIP):
    try:
        tags = manifest[nodeid]
    except KeyError:
        raise ValueError(f'Unclassified test: {nodeid}; update tests/suite_manifest.py') from None
    if (not isinstance(tags, tuple) or not tags or len(set(tags)) != len(tags)
            or not set(tags) <= SUITES.keys()):
        raise ValueError(f'Invalid suite membership: {nodeid}: {tags!r}')
    return tags


def verify_inventory(nodeids, manifest=MEMBERSHIP):
    actual = set(nodeids)
    missing = actual - manifest.keys()
    stale = manifest.keys() - actual
    if missing or stale:
        raise ValueError(f'Suite inventory mismatch: unclassified={sorted(missing)} stale={sorted(stale)}')
    for nodeid in actual:
        memberships(nodeid, manifest)
