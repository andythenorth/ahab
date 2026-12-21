"""Advisory membership/definition change check; invalid libraries remain errors."""
import argparse
import hashlib
import json
import re
from . import materials, decals, components, specimens, mesh_geometry
from ..paths import APP_ROOT
from ..palette import load_palette

BASELINE = APP_ROOT/'vocabulary'/'composition-baseline.json'
LIBRARIES = {'materials': materials, 'decals': decals, 'components': components}


def snapshot(libraries=LIBRARIES):
    result={}
    palette=load_palette()
    for kind, module in libraries.items():
        entries={}
        for item in module.definitions():
            if not re.fullmatch(r'[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*)+',item.id):
                raise ValueError(f'Invalid identifier: {item.id}')
            if item.id in entries:
                raise ValueError(f'Duplicate {kind} identifier: {item.id}')
            if module.get(item.id) is not item:
                raise ValueError(f'Broken lookup: {item.id}')
            if (kind!='meshes' and not item.palette) or any(type(i) is not int or not 0<i<len(palette)//3 for i in item.palette):
                raise ValueError(f'Invalid palette reference: {item.id}')
            if not callable(item.apply):
                raise ValueError(f'Missing executable definition: {item.id}')
            if kind=='meshes':
                item.instantiate()
            if kind=='components':
                if item.id in {s.id for s in specimens.definitions()}:
                    raise ValueError(f'Demonstration specimen in production vocabulary: {item.id}')
                for ref in item.material_ids:materials.get(ref)
                for ref in item.decal_ids:decals.get(ref)
                for ref in getattr(item,'mesh_ids',()):mesh_geometry.get(ref)
                if item.operation=='mast':
                    if not callable(item.equipment):raise ValueError(f'Missing equipment factory: {item.id}')
                    for height in item.parameters['height']:item.equipment(height=height)
                else:
                    if not callable(item.instantiate):raise ValueError(f'Missing part factory: {item.id}')
                    item.instantiate()
                    if item.operation=='reference':
                        for preset in item.parameters['preset']:item.instantiate(preset=preset)
            # Exclude ID so identical remove/add can be identified as a possible rename.
            meta=item.metadata();meta.pop('id')
            raw=json.dumps(meta,sort_keys=True,separators=(',',':'))
            entries[item.id]=hashlib.sha256(raw.encode()).hexdigest()
        result[kind]=entries
    return result


def differences(current, baseline):
    lines=[]
    for kind in sorted(current.keys()|baseline.keys()):
        now=current.get(kind,{});old=baseline.get(kind,{})
        added=set(now)-set(old);removed=set(old)-set(now)
        singular='mesh' if kind=='meshes' else kind[:-1]
        lines.append(f'{kind.capitalize():12} {len(now):3} ({len(now)-len(old):+d})')
        for ident in sorted(added):
            lines.append(f'WARNING  New {singular}  {ident}')
        for ident in sorted(removed):
            lines.append(f'WARNING  Removed {singular}  {ident}')
        for ident in sorted(now.keys()&old.keys()):
            if now[ident]!=old[ident]:lines.append(f'WARNING  Changed {singular}  {ident}')
        for ident in sorted(removed):
            matches=[new for new in sorted(added) if now[new]==old[ident]]
            if len(matches)==1:lines.append(f'WARNING  Possible rename  {ident} -> {matches[0]}')
    if any(line.startswith('WARNING') for line in lines):
        lines.append('Human approval required for library expansion; review removals and definition changes.')
    return lines


def check(baseline_path=BASELINE, *, output=print):
    current=snapshot()
    snapshot({'meshes':mesh_geometry})  # internal geometry integrity, not public membership
    if not baseline_path.is_file():
        raise ValueError(f'Missing composition baseline: {baseline_path}')
    baseline=json.loads(baseline_path.read_text())['libraries']
    lines=differences(current,baseline)
    for line in lines:output(line)
    return lines


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=type(BASELINE),default=BASELINE)
    args=parser.parse_args()
    try:check(args.baseline)
    except (ValueError, KeyError, OSError) as exc:parser.exit(1,f'Composition library integrity error: {exc}\n')


if __name__=='__main__':main()
