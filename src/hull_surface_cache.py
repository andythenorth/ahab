"""Content-addressed, process-safe cache of invariant frozen-hull ray hits.

No candidate geometry, colours, or paint operations are cached. Cache files
are disposable and never part of the distribution or a vessel export.
"""
import hashlib
import json
import os
import tempfile
from zipfile import BadZipFile
from functools import lru_cache
from pathlib import Path

import numpy as np
from .paths import APP_ROOT


@lru_cache(maxsize=1)
def renderer_revision():
    # Changes to the projection, face classification, or ray kernel must
    # invalidate cached maps, including in an in-place source upgrade.
    digest = hashlib.sha256(np.__version__.encode())
    for name in ('mesh.py', 'hull.py', 'sprites.py', 'render_variants.py', 'pixel_hints.py',
                 'hull_surface_cache.py', 'vessels/fishing_geometry.py',
                 'vessels/deck_cargo_geometry.py', 'house_design/ropax_surfaces.py'):
        digest.update((APP_ROOT / 'src' / name).read_bytes())
    return digest.hexdigest()


def frozen_key(folder, mode, parameters):
    folder = Path(folder)
    digest = hashlib.sha256(renderer_revision().encode())
    digest.update(json.dumps([mode, parameters], sort_keys=True).encode())
    for name in ('spec.json', 'mesh.npz', 'headings.json'):
        digest.update((folder / name).read_bytes())
    return digest.hexdigest()


def maps(key, heading, compute):
    """Return the exact numeric arrays from compute; atomically publish misses.

    A read-only installation, corrupt cache or simultaneous writer cannot
    prevent rendering. Each worker can safely use the same directory.
    """
    if key is None:
        return compute()
    folder = APP_ROOT / '.ahab-cache' / 'hull-surfaces' / key
    path = folder / (heading + '.npz')
    try:
        with np.load(path, allow_pickle=False) as data:
            return tuple(data[f'arr_{i}'] for i in range(len(data.files)))
    except (OSError, ValueError, EOFError, KeyError, BadZipFile):
        pass
    result = compute()
    tmp = None
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, suffix='.npz', delete=False) as f:
            tmp = Path(f.name)
            np.savez_compressed(f, *result)
        os.replace(tmp, path)
    except OSError:
        pass
    finally:
        if tmp is not None:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
    return result
