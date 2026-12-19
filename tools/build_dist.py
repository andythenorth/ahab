"""Build runtime or curated development ZIPs."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def runtime_files(root):
    files = {
        root/'README.md', root/'CHANGELOG.md', root/'requirements.txt', root/'data/ttd-dos.act',
        root/'vocabulary/hulls/catalog.json',
        *(root/'vocabulary'/name for name in (
            'primitives.json', 'grammars.json', 'fishing.json', 'hovercraft.json', 'deck-cargo.json', 'steam-working.json',
            'composition-baseline.json', 'production-components.json',
        )),
        *root.joinpath('src').rglob('*.py'),
        *root.joinpath('vocabulary/gcv-g2').rglob('*.json'),
        *root.joinpath('vocabulary/collier-g2').rglob('*.json'),
        *(p for p in root.joinpath('vocabulary/gen2-cargo-liner').rglob('*') if p.is_file()),
        *root.joinpath('ui').glob('*.py'),
        *root.joinpath('ui').glob('*.html'),
        *root.joinpath('equipment-previews').glob('*.png'),
        *root.joinpath('composition-previews').glob('*.png'),
        root/'composition-previews/manifest.json', root/'composition.md',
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
        files.extend(ROOT / name for name in ('Makefile', 'AGENTS.md', '.gitignore'))
        manifest = ROOT / 'design-review/retained-files.txt'
        files.append(manifest)
        for line in manifest.read_text().splitlines():
            name = line.strip()
            if not name or name.startswith('#'):
                continue
            path = (ROOT / name).resolve()
            if not path.is_relative_to((ROOT / 'design-review').resolve()) or not path.is_file():
                raise ValueError(f'Invalid curated design-review path: {name}')
            files.append(path)
        files.extend((ROOT/'tools').glob('*.py'))
        files.extend((ROOT/'tests').glob('*.py'))
        files.extend(path for path in (ROOT/'tests/fixtures').iterdir() if path.is_file())
    with ZipFile(destination, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
        archive.write(ROOT, 'ahab-ui')
        for path in sorted(set(files)):
            archive.write(path, Path('ahab-ui')/path.relative_to(ROOT))
    return len(set(files))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--development', action='store_true')
    args = parser.parse_args()
    print(f'Packaged {build(args.destination, development=args.development)} files')
