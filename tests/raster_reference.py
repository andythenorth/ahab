"""Explicit indexed-raster reference assertions and opt-in evidence capture.

Capture is diagnostic only; never run ordinary verification in capture mode.
Historical hashes remain the default contract. Any accepted alternate must be
bound to a named case, historical digest and explicit environment signature.
"""
from functools import lru_cache
import hashlib
import json
import os
import platform
from pathlib import Path

import numpy as np
import PIL
from PIL import Image
from src.palette import load_palette


def environment():
    return dict(system=platform.system(), machine=platform.machine(),
                python=platform.python_version(), numpy=np.__version__, pillow=PIL.__version__)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def image_of(value):
    if isinstance(value, Image.Image):
        return value
    if not isinstance(value, np.ndarray) or value.ndim != 2 or value.dtype != np.uint8:
        raise AssertionError('Expected an indexed uint8 raster array')
    image = Image.fromarray(value, 'P')
    image.putpalette(load_palette())
    image.info['transparency'] = 0
    return image


def digest(image, mode):
    data = image.tobytes()
    if mode == 'indexed':
        data += bytes(image.getpalette()) + str(image.info.get('transparency')).encode()
    elif mode != 'pixels':
        raise ValueError(mode)
    return hashlib.sha256(data).hexdigest()


@lru_cache(maxsize=1)
def baselines():
    """Reference data is static, never written by a verification run."""
    path = Path(__file__).with_name('fixtures') / 'raster-baselines-0713.json'
    payload = json.loads(path.read_text())
    if payload['schema'] != 1:
        raise ValueError('Unknown raster baseline schema')
    def index(rows):
        result = {canonical(r['key']): r for r in rows}
        if len(result) != len(rows):
            raise ValueError('Duplicate raster baseline key')
        return result
    historical = index(payload['historical'])
    profiles = {canonical(p['environment']): index(p['cases']) for p in payload['profiles']}
    if len(profiles) != len(payload['profiles']):
        raise ValueError('Duplicate raster baseline environment')
    return historical, profiles


def selected_reference(key, expected):
    """Only a named case with the retained historical digest can be superseded."""
    historical, profiles = baselines()
    name = canonical(key)
    row = profiles.get(canonical(environment()), {}).get(name, historical.get(name))
    if row is not None and row['expected'] != expected:
        raise AssertionError('Retained historical digest changed: ' + name)
    return row


def assert_raster(test, value, expected, case, mode='pixels', *,
                  measurements=None, expected_measurements=None):
    image = image_of(value)
    actual = digest(image, mode)
    key = [test.id().removeprefix('tests.'), case, mode]
    if (measurements is None) != (expected_measurements is None):
        raise ValueError('Both actual and historical measurements are required')
    if measurements is not None:
        test.assertEqual(set(measurements), set(expected_measurements))
    capture = os.environ.get('AHAB_RASTER_CAPTURE')
    if capture:
        root = Path(capture)
        if not (root / 'capture-authorized').is_file():
            raise AssertionError('Use tools.capture_raster_references to collect evidence')
        ident = hashlib.sha256(canonical(key).encode()).hexdigest()
        dest = root / 'records' / ident
        dest.mkdir(parents=True, exist_ok=False)  # duplicate case IDs are errors
        image.save(dest / 'raster.png')
        with Image.open(dest / 'raster.png') as saved:
            if (saved.mode, saved.size, saved.tobytes(), saved.getpalette(), saved.info.get('transparency')) != (image.mode, image.size, image.tobytes(), image.getpalette(), image.info.get('transparency')):
                raise AssertionError('Evidence PNG did not round-trip exactly')
        row = dict(key=key, expected=expected, actual=actual,
                   size=list(image.size), image_mode=image.mode, environment=environment())
        if measurements is not None:
            row.update(measurements=measurements, expected_measurements=expected_measurements)
        (dest / 'record.json').write_text(canonical(row))
        return
    reference = selected_reference(key, expected)
    if reference is None:
        test.assertEqual(actual, expected, canonical(key))
    else:
        test.assertEqual(actual, reference['actual'], canonical(key))
        test.assertEqual(list(image.size), reference['size'], canonical(key))
        test.assertEqual(image.mode, reference['image_mode'], canonical(key))
        test.assertEqual(digest(image, 'indexed'), reference['indexed_sha256'], canonical(key))
    if measurements is not None:
        target = expected_measurements
        if reference is not None and 'measurements' in reference:
            test.assertEqual(reference['expected_measurements'], expected_measurements)
            target = reference['measurements']
        test.assertEqual(measurements, target, canonical(key))


def assert_headings(test, result, expected, case):
    test.assertEqual(set(result), set(expected))
    for heading, reference in expected.items():
        assert_raster(test, result[heading][1], reference, [case, heading])
