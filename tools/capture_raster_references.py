"""Collect exact indexed raster evidence from affected regression tests.

Run at repository root: python -m tools.capture_raster_references OUT --jobs 8
NOT a regression pass: explicit raster digest checks are recorded rather than
 enforced. Other assertions still fail normally.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from tests.raster_reference import environment

TARGETS = {
    'test_0636_barge': ('ReviewedBarges::test_default_hinted_sheets_match_review',),
    'test_0662_gcv_contact': ('ApprovedGCVContact::test_approved_rasters',),
    'test_0663_funnel_rails': ('FunnelRailRegression::test_approved_rail_study','FunnelRailRegression::test_extended_rail_samples'),
    'test_0664_contact': ('ApprovedFreightContact::test_approved_rasters',),
    'test_0668_vents': ('ApprovedVentGeometry::test_approved_rasters',),
    'test_0673_helm': ('MotorHelm::test_approved_rasters',),
    'test_0674_motor_finish': ('MotorFinish::test_approved_native_rasters',),
    'test_0680_helm': ('Gen4Helm::test_approved_rasters',),
    'test_0681_weatherdecks': ('Gen4Weatherdecks::test_approved_native_rasters',),
    'test_0682_funnel_setback': ('FunnelSetback::test_approved_rasters',),
    'test_0683_large_funnel': ('LargeFunnel::test_approved_rasters',),
    'test_0692_navigation': ('ConventionalNavigation::test_native_fixtures','ConventionalNavigation::test_partial_preview_matches_full_and_audit_is_nonmutating'),
    'test_0693_specialist_evidence': ('SpecialistEvidence::test_native_controls',),
    'test_0694_approved_rules': ('ApprovedRules::test_helm_study','ApprovedRules::test_navigation_native'),
    'test_0695_working_layers': ('WorkingLayers::test_native_layers',),
    'test_collier_linked_production': ('LinkedProduction::test_native_targets',),
    'test_collier_r19': ('ReviewedColliers::test_reference_pixels',),
    'test_collier_r20': ('CollierR20::test_reference_pixels',),
    'test_derived_export': ('DerivedExport::test_mixed_profile_export',),
    'test_funnel_livery': ('FunnelLivery::test_production_rasters',),
    'test_gen4_cargo': ('CargoLanguage::test_reviewed_native_pixels_and_cargo_toggle',),
    'test_house_integration': ('HouseGeneration::test_reviewed_ferry_pixels',),
    'test_hover_reviewed': ('ReviewedHover::test_reviewed_recipe_pixels',),
    'test_hover_utility': ('ReviewedUtility::test_reviewed_pixels',),
    'test_linked_cargo_run': ('LinkedCargoRun::test_mixed_native_replay',),
}


def source_identity():
    root = Path(__file__).resolve().parents[1]
    paths = [p for prefix in ('src', 'vocabulary', 'ui', 'data', 'tests', 'tools') for p in (root/prefix).rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo') and p.name != '.DS_Store']
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.relative_to(root).as_posix().encode()+b'\0'+hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--match', default='', help='Optional diagnostic subset; not suitable for complete baseline approval')
    args = p.parse_args()
    if args.jobs < 1: p.error('--jobs must be positive')
    root = args.output.resolve()
    if root.exists(): p.error('Output must not already exist; use a new directory')
    root.mkdir(parents=True)
    (root/'capture-authorized').write_text('Diagnostic raster evidence only\n')
    (root/'logs').mkdir()
    env = dict(os.environ, AHAB_RASTER_CAPTURE=str(root))
    selected = [f'tests/{mod}.py::{target}' for mod,targets in TARGETS.items() for target in targets
                if args.match in f'{mod}::{target}']
    if not selected: p.error('No matching tests')
    identity = source_identity()
    def run(target):
        name = target.replace('/', '_').replace('::', '__')
        with (root/'logs'/f'{name}.log').open('w') as log:
            rc = subprocess.run([sys.executable,'-m','pytest',target,'-q','--tb=short'],env=env,stdout=log,stderr=subprocess.STDOUT).returncode
        print(f'{target}: capture exit {rc}',flush=True)
        return target,rc
    print(f'CAPTURE ONLY: {len(selected)} targeted methods; other assertions remain active',flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = dict(pool.map(run,selected))
    rows = [json.loads(q.read_text()) for q in (root/'records').glob('*/record.json')]
    manifest = dict(environment=environment(), source_sha256=identity, methods=results,
                    complete_selection=not bool(args.match), raster_count=len(rows),
                    mismatch_count=sum(r['actual']!=r['expected'] for r in rows))
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (root/'capture-authorized').unlink()
    archive = root/'evidence.zip'
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for q in sorted(root.rglob('*')):
            if q.is_file() and q!=archive:z.write(q,q.relative_to(root))
    print(json.dumps(manifest,indent=2),flush=True)
    print(archive,flush=True)
    return int(any(results.values()))

if __name__=='__main__':
    sys.exit(main())
