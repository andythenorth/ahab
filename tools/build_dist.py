"""Build a Studio-only ZIP from a development checkout."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def runtime_files(root):
    files = {
        root/'README.md', root/'requirements.txt', root/'data/ttd-dos.act',
        root/'vocabulary/hulls/catalog.json',
        *(root/'vocabulary'/name for name in (
            'primitives.json', 'grammars.json', 'fishing.json', 'hovercraft.json', 'deck-cargo.json',
        )),
        *root.joinpath('src').rglob('*.py'),
        *root.joinpath('vocabulary/gcv-g2').rglob('*.json'),
        *root.joinpath('ui').glob('*.py'),
        *root.joinpath('ui').glob('*.html'),
        *root.joinpath('equipment-previews').glob('*.png'),
        *root.joinpath('primitive-previews').glob('*.png'),
        *root.joinpath('review/v03/hulls').glob('*.png'),
        root/'review/v054/fishing-1x.png',
        root/'review/v057/gen3-1x.png',
        root/'review/v057/gen4-1x.png',
        *(root/'review/v05'/name for name in (
            'hover-pax-1x.png', 'hover-utility-1x.png', 'quad-1x.png',
            'hover-utility-quad-1x.png', 'hover-freight-quad-1x.png',
            'side-wheelhouses-1x.png', 'elevated-aft-bridge-1x.png',
        )),
    }
    hulls = root / 'vocabulary/hulls'
    for hull in json.loads((hulls/'catalog.json').read_text()):
        files.update(hulls/hull['id']/name for name in hull['sha256'])
    return sorted(files)


def build(destination, *, development=False):
    files = runtime_files(ROOT)
    if development:
        files.append(ROOT/'Makefile')
        files.extend(path for path in (ROOT/'design-review').rglob('*') if path.is_file())
        files.extend((ROOT/'tools').glob('*.py'))
        files.extend((ROOT/'tests').glob('*.py'))
        files.extend(path for path in (ROOT/'tests/fixtures').iterdir() if path.is_file())
    with ZipFile(destination, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
        archive.write(ROOT, 'ahab-ui')
        for path in sorted(files):
            archive.write(path, Path('ahab-ui')/path.relative_to(ROOT))
    return len(files)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--development', action='store_true')
    args = parser.parse_args()
    print(f'Packaged {build(args.destination, development=args.development)} files')
