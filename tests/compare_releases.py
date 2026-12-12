"""Compare equivalent Studio outputs from two distribution ZIPs."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile
import io
import json
import os
import signal
import re
import socket
import subprocess
import sys
import time

RUN = re.compile(r'/runs/[0-9a-f]{16}/')
HEADINGS = {'NW', 'N', 'NE', 'E', 'SE', 'S', 'SW', 'W'}


def stop_studio_process(proc, *, isolated_group):
    """Clean up the Studio and its multiprocessing workers, not just its parent.

    Only use group termination for a process started in its own session by
    this harness. On non-POSIX systems retain the previous parent cleanup.
    """
    if isolated_group:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    elif proc.poll() is None:
        proc.terminate()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        if isolated_group:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            proc.kill()
        proc.wait(timeout=15)


class Studio:
    def __init__(self, root):
        with socket.socket() as address:
            address.bind(("127.0.0.1", 0))
            port = address.getsockname()[1]
        self.root = root
        self.url = f'http://127.0.0.1:{port}'
        self.port = port

    def start(self, stack):
        output = stack.enter_context((self.root.parent / 'studio.log').open('w+'))
        binary = sys.executable
        isolated_group = os.name == 'posix'
        proc = subprocess.Popen([binary, '-m', 'ui', '--no-browser', '--port',
                                 str(self.port), '--workers', '2'],
                                cwd=self.root, stdout=output, stderr=output,
                                start_new_session=isolated_group)
        stack.callback(stop_studio_process, proc, isolated_group=isolated_group)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                output.seek(0)
                raise RuntimeError(f'Studio on {self.port} exited during startup: {output.read()}')
            try:
                self.get('/api/catalog')
                return
            except URLError:
                time.sleep(.15)
        raise TimeoutError(f'Studio startup on {self.port}')

    def get(self, path, data=None):
        arguments = dict(data=json.dumps(data).encode(),
                         headers={'Content-Type': 'application/json'}) if data is not None else {}
        with urlopen(Request(self.url + path, **arguments), timeout=20) as response:
            return response.read()

    def job(self, endpoint, data):
        ident = json.loads(self.get('/api/' + endpoint, data))['job']
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            result = json.loads(self.get('/api/job/' + ident))
            if result['status'] == 'complete':
                return result
            if result['status'] == 'error':
                raise RuntimeError(f'{endpoint} {self.port}: {result["error"]}')
            time.sleep(.2)
        raise TimeoutError(f'{endpoint} {self.port} {ident}')

    def reference(self, result):
        return {'run': result['id'], 'id': result['items'][0]['recipe']['id']}


def normalized(value):
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalized(v) for v in value]
    if isinstance(value, str):
        return RUN.sub('/runs/<id>/', value)
    return value


def compare_data(old, new, name):
    if name.endswith('.json'):
        assert normalized(json.loads(old)) == normalized(json.loads(new)), name
    else:
        assert old == new, name


def compare_run(a, b, old, new):
    old_fields = normalized({k: v for k, v in old.items() if k not in ('id', 'items')})
    new_fields = normalized({k: v for k, v in new.items() if k not in ('id', 'items')})
    assert old_fields == new_fields
    def ordered(result):
        return sorted(result['items'], key=lambda item: item['recipe']['id'])
    assert normalized(ordered(old)) == normalized(ordered(new))
    old_root, new_root = (studio.root / 'runs' / state['id']
                          for studio, state in ((a, old), (b, new)))
    def names(root):
        return {p.relative_to(root).as_posix() for p in root.rglob('*')
                if p.is_file() and p.name not in ('manifest.json', 'export.zip')}
    expected, actual = names(old_root), names(new_root)
    assert expected == actual, (expected - actual, actual - expected)
    for name in expected:
        compare_data((old_root/name).read_bytes(), (new_root/name).read_bytes(), name)
    return Counter(Path(name).suffix for name in expected)


class LinkedAssets(HTMLParser):
    prefixes = ('/hull-previews/', '/primitive-previews/', '/equipment-previews/',
                '/hover-review/', '/deck-cargo-review/', '/fishing-review')
    catalogues = {'/fishing-catalogue', '/hover-catalogue', '/deck-cargo-catalogue'}

    def __init__(self):
        super().__init__()
        self.paths = set()

    def handle_starttag(self, tag, attrs):
        for kind, path in attrs:
            if path and kind in ('src', 'href') and (
                path.startswith(self.prefixes) or path in self.catalogues
            ):
                self.paths.add(path)


def check_catalogues(a, b):
    old = a.get('/api/catalog')
    assert old == b.get('/api/catalog')
    catalog = json.loads(old)
    parser = LinkedAssets()
    pages = ['/', '/hulls', '/primitives', '/equipment', '/fishing', '/deck-cargo', '/hovercraft']
    for path in pages:
        first, second = a.get(path), b.get(path)
        if path == '/':
            pattern = rb'[0-9]+\.[0-9]+\.[0-9]+ \xc2\xb7 Gen'
            first = re.sub(pattern, b'<version> Gen', first, count=1)
            second = re.sub(pattern, b'<version> Gen', second, count=1)
        assert first == second, path
        parser.feed(second.decode())
    for path in sorted(parser.paths):
        assert a.get(path) == b.get(path), path
    print(f'{len(catalog["families"])} families, {len(catalog["hulls"])} catalogue hulls, '
          f'{len(parser.paths)} identical linked assets', flush=True)


CASES = {
    'coastal-128': (3, 'gcv', 128, 'coastal-g3-128-v1'),
    'coastal-44': (2, 'gcv', 44),
    'bulker': (3, 'bulker', 64),
    'packet': (3, 'packet', 96),
    'mail': (3, 'mail', 64),
    'passenger': (3, 'pax', 64),
    'ro-ro': (3, 'roro', 64),
    'bi-di': (3, 'bidi', 64),
    'tanker': (3, 'tanker', 96),
    'rhine-warm': (3, 'barge', 96, 'barge-rhine-g3-96-v3'),
    'rhine-grey': (3, 'barge', 96, 'barge-rhine-g3-96-v3', 'grey'),
    'dutch': (2, 'barge', 128, 'barge-dutch-g2-128-v3'),
    'peniche': (3, 'barge', 80, 'barge-peniche-g3-80-v3'),
    'fishing-44': (3, 'trawler', 44),
    'fishing-96': (2, 'trawler', 96),
    'deck-80': (3, 'deck-cargo', 80, 'deck-cargo-g3-80-northsea'),
    'project-112': (3, 'deck-cargo', 112),
    'project-128': (3, 'deck-cargo', 128),
    'project-legacy': (3, 'deck-cargo', 128, 'deck-cargo-g3-128-project'),
    'deck-gen4': (4, 'deck-cargo', 64),
    'hover-pax': (3, 'hover-pax', 128),
    'hover-utility': (3, 'hover-utility', 64),
    'hover-freight': (3, 'hover-freight', 96),
}


def compare(baseline, candidate):
    with TemporaryDirectory(prefix='ahab-compare-') as directory, ExitStack() as stack:
        studios = []
        for role, file in (('baseline', baseline), ('candidate', candidate)):
            dest = Path(directory) / role
            with ZipFile(file) as archive:
                assert archive.testzip() is None
                archive.extractall(dest)
            assert sorted(p.name for p in dest.iterdir()) == ['ahab-ui']
            studio = Studio(dest/'ahab-ui')
            studio.start(stack)
            studios.append(studio)
        a, b = studios
        check_catalogues(a, b)
        pool = stack.enter_context(ThreadPoolExecutor(max_workers=2))
        metrics = Counter()

        def paired(endpoint, left, right):
            first = pool.submit(a.job, endpoint, left)
            second = pool.submit(b.job, endpoint, right)
            pair = first.result(), second.result()
            metrics.update(compare_run(a, b, *pair))
            metrics['jobs'] += 1
            return pair

        refs = {}
        for name, (g, family, size, *extra) in CASES.items():
            request = dict(generation=g, family=family, size=size, count=1,
                           hull=extra[0] if extra else 'auto', seed=19,
                           deck_colour=extra[1] if len(extra) == 2 else 'warm',
                           all_headings=True, overlays=dict(hatches=True, gear=True, masts=True))
            first, second = paired('generate', request, request)
            assert set(second['items'][0]['images']) == HEADINGS
            refs[name] = (a.reference(first), b.reference(second))
            if not family.startswith('hover-'):
                _, hinted = paired('pixel-hints', *refs[name])
                assert set(hinted['items'][0]['pixel_hints']['overlay_files']) == HEADINGS
            print(name, 'matched', flush=True)

        for name, layer in (('rhine-warm', 'windows'), ('fishing-96', 'windows'),
                            ('coastal-128', 'hatches'), ('project-128', 'gear'),
                            ('project-128', 'hatches'), ('deck-gen4', 'windows'),
                            ('hover-freight', 'windows')):
            paired('reroll-overlay', *(dict(ref, layer=layer, seed=23, all_headings=True)
                                       for ref in refs[name]))
        paired('reroll', *(dict(ref, seed=123, keep_hull=True, all_headings=True)
                           for ref in refs['project-128']))

        # The ordinary preview uses two headings. Inspect promotes the saved
        # recipe to eight and keeps its generated layers registered.
        request = dict(generation=3, family='barge', size=96, count=1, seed=19,
                       hull='barge-rhine-g3-96-v3')
        first, second = paired('generate', request, request)
        assert set(second['items'][0]['images']) == {'SW', 'S'}
        _, inspected = paired('inspect', a.reference(first), b.reference(second))
        assert set(inspected['items'][0]['images']) == HEADINGS

        picks = [('coastal-128', True), ('rhine-grey', False), ('project-128', True),
                 ('fishing-44', True), ('hover-pax', False)]
        def request(side):
            return {'items': [dict(refs[name][side], pixel_hints=hint) for name, hint in picks]}
        first, second = paired('export', request(0), request(1))
        assert sum('pixel_hints' in item for item in second['items']) == 3
        with ZipFile(io.BytesIO(a.get(first['download']))) as old_zip, \
             ZipFile(io.BytesIO(b.get(second['download']))) as new_zip:
            assert old_zip.testzip() is None and new_zip.testzip() is None
            names = set(old_zip.namelist())
            assert names == set(new_zip.namelist())
            for path in names:
                compare_data(old_zip.read(path), new_zip.read(path), path)
            metrics['export entries'] = len(names)
        print(json.dumps(dict(metrics), sort_keys=True), flush=True)
        return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    compare(args.baseline, args.candidate)
