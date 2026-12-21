"""Enumerate legacy composer choices for the supported frozen hull catalogue.

Run from the repository root with python -m tools.audit_primitive_reachability.
Scope: public ship generation, not calls to internal compose() with invented
layouts or unsupported hulls. Retain even choices on failed fit attempts,
because candidate counts and RNG consumption must remain stable.
"""
import json
import hashlib
from collections import Counter
from src import composer


class Branch(Exception):
    pass


class Choices:
    def __init__(self, path, seen):
        self.path, self.seen, self.i = path, seen, 0

    def choice(self, options):
        if not options:
            raise IndexError("Empty choice")
        if self.i == len(self.path):
            raise Branch(len(options))
        ix = self.path[self.i]
        self.i += 1
        value = options[ix]
        def visit(v):
            if isinstance(v, dict) and 'id' in v:
                self.seen.add(v['id'])
            elif isinstance(v, (tuple, list)):
                for item in v:
                    visit(item)
        visit(value)
        return value

    def randrange(self, stop):
        return self.choice(range(stop))


def audit():
    # Explicit hull selection visits all physical hull/family pairs.
    # The automatic/archetype modes only select among these same hulls.
    calls = set()
    original = composer.compose

    def trace(g, f, n, rng, layout, *args):
        calls.add((g, f, n, json.dumps(layout, sort_keys=True)))
        return original(g, f, n, rng, layout, *args)

    composer.compose = trace
    try:
        for h in composer.HULLS:
            for f in h['families']:
                composer._generate(h['generation'], f, h['length_px'], h['id'], 1, 0)
    finally:
        composer.compose = original

    # For each routed family/size, visit ALL eligible grammar layouts,
    # including initial attempts that would fail and trigger a retry.
    routes = {(g, f, n) for g, f, n, _ in calls}
    layouts = set()
    for g, f, n in routes:
        for layout in composer.GRAMMARS[f'{g}-{f}']['44-64' if n <= 64 else '80-128']:
            if layout.get('min_size', 44) <= n <= layout.get('max_size', 128):
                # Including continuous-only layouts is conservative.
                layouts.add((g, f, n, json.dumps(layout, sort_keys=True)))
    assert calls <= layouts, 'Unexpected inherited layout; review route coverage'

    seen = set()
    outcomes = Counter()
    digest = hashlib.sha256()
    for g, f, n, encoded in sorted(layouts):
        layout = json.loads(encoded)
        todo = [()]
        while todo:
            path = todo.pop()
            rng = Choices(path, seen)
            try:
                recipe = original(g, f, n, rng, layout, 0, 1)
                outcomes['success'] += 1
                digest.update(json.dumps((g, f, n, encoded, path, recipe), sort_keys=True).encode())
            except Branch as e:
                todo.extend(path+(i,) for i in range(e.args[0]))
            except (ValueError, IndexError) as e:
                outcomes['failed fit'] += 1
                digest.update(json.dumps((g, f, n, encoded, path, type(e).__name__, str(e))).encode())
    unused = [p['id'] for p in composer.PRIMITIVES if p['id'] not in seen]
    return dict(routes=sorted(routes), layouts=len(layouts), outcomes=dict(outcomes),
                retained=sorted(seen), unused=unused, branch_sha256=digest.hexdigest())


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
