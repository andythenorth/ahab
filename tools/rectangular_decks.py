"""Regenerate the frozen hulls with transverse deck breaks."""
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from src.experiment import render_candidates
from src.hull import _sprite_bounds, ship_faces
from src.mesh import compile_faces, mesh_save
from src.vessels import deck_cargo_geometry
from src import sprites

ROOT = Path(__file__).resolve().parents[1] / 'vocabulary/hulls'


def rectangular_stations(spec, continuous):
    original = spec['stations']
    xs = [row[0] for row in original]
    ramp = 3 / spec['length_px']
    fore, aft = .21, .76
    cuts = (fore, fore + ramp, aft - ramp, aft)
    mid = min(row[5] for row in original)
    rows = []
    for x in sorted(set(xs + [.16, .82] + ([] if continuous else list(cuts)))):
        i = min(len(xs) - 2, max(0, bisect_right(xs, x) - 1))
        a, b = original[i:i + 2]
        u = (x - a[0]) / (b[0] - a[0])
        row = [x] + [v + (w - v) * u for v, w in zip(a[1:], b[1:])]
        if .16 <= x <= .82:
            row[4] = 1.0
        if not continuous:
            bow = min(1., max(0., (fore + ramp - x) / ramp))
            stern = min(1., max(0., (x - aft + ramp) / ramp))
            row[5] = mid + (original[0][5] - mid) * bow + (original[-1][5] - mid) * stern
        rows.append(row)
    return rows


def update(entry):
    path = ROOT / entry['id']
    sp = path / 'spec.json'
    spec = json.loads(sp.read_text())
    hs = path / 'headings.json'
    if spec.get('rectangular_deck') or spec.get('deck_cargo_base', {}).get('rectangular_deck'):
        entry['sha256'] = {name: sha256((path/name).read_bytes()).hexdigest() for name in entry['sha256']}
        kind = 'deck cargo transverse wall' if 'deck_cargo_base' in spec else 'continuous rectangle' if 'continuous' in entry['id'] else 'transverse ramps'
        return entry, kind
    cargo = spec.get('deck_cargo_base')
    continuous = entry.get('deck_profile') == 'continuous' or 'continuous' in entry['id']
    if 'stations' in spec and 'horizontal_contours' not in spec:
        stepped = max(spec['stations'][0][5], spec['stations'][-1][5]) > min(r[5] for r in spec['stations'])
        if continuous:
            return entry, 'continuous profile retained'
        if not stepped:
            return entry, 'flat station deck'
        spec['stations'] = rectangular_stations(spec, continuous)
        spec['rectangular_deck'] = True
        mesh = compile_faces(ship_faces(spec))
        kind = 'continuous rectangle' if continuous else 'transverse ramps'
    elif cargo and cargo['fore_end']:
        cargo['rectangular_deck'] = True
        mesh = compile_faces(deck_cargo_geometry.hull(cargo))
        deck_cargo_geometry.mirror(mesh)
        kind = 'deck cargo transverse wall'
    else:
        return entry, 'no transverse deck break on this construction path'
    index = json.loads(hs.read_text())
    records = index['sprites'] if not cargo else [{'heading': d} for d in index]
    for record in records:
        heading = record['heading']
        target = path / f'{heading}.png'
        if cargo:
            pixels, _ = deck_cargo_geometry.paint(cargo, mesh, heading)
            sprites.save(pixels, target)
            from PIL import Image
            with Image.open(target) as image:
                bounds = _sprite_bounds(image)
        else:
            image = render_candidates(spec, heading, record['scale'])['H-bulwark-lip']
            image.save(target)
            bounds = _sprite_bounds(image)
        record.update(bounds=bounds, width=bounds[2]-bounds[0], height=bounds[3]-bounds[1])
    mesh_save(mesh, path / 'mesh.npz')
    sp.write_text(json.dumps(spec, indent=2) + '\n')
    if not cargo:
        hs.write_text(json.dumps(index, indent=2) + '\n')
    entry['sha256'] = {name: sha256((path/name).read_bytes()).hexdigest() for name in entry['sha256']}
    return entry, kind


def main():
    catalog = ROOT / 'catalog.json'
    entries = json.loads(catalog.read_text())
    with ProcessPoolExecutor(max_workers=6) as pool:
        result = list(pool.map(update, entries))
    catalog.write_text(json.dumps([entry for entry, _ in result], indent=2) + '\n')
    for entry, kind in result:
        print(entry['id'], kind, sep='\t')


if __name__ == '__main__':
    main()
