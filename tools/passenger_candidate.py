"""Export a candidate batch, or render one edited Ahab house graph."""

import argparse
import json
from pathlib import Path

from src.composer import HULLS, SIZES, generate, hull_input
from src.house_design.passenger import candidate_graphs
from src.house_design.resolved import build_resolved_parts
from src.mesh import mesh_save
from src.render_variants import DIRS, mesh, task
from src.vessels import hovercraft

FAMILIES = ('mail', 'pax', 'roro', 'bidi', 'hover-pax')


def _write(path, contents):
    path.write_text(json.dumps(contents, indent=2) + '\n')


def _inputs(parser, args):
    if args.graph:
        graph = json.loads(args.graph.read_text())
        hull = next((h for h in HULLS if h['id'] == graph['hull_id']), None)
        if not hull or graph['family'] not in hull['families']:
            parser.error('Graph hull and family are incompatible')
        return hull, graph['family'], [graph]

    selection = args.hull or ('continuous' if args.family in ('mail', 'pax') else 'auto')
    try:
        recipe = generate(args.generation, args.family, args.length, selection, args.seed, 0)
    except ValueError as error:
        parser.error(str(error))
    hull = next(h for h in HULLS if h['id'] == recipe['hull_id'])
    if args.family == 'hover-pax':
        variants = []
        for index, key in enumerate('ABCD'):
            native = generate(args.generation, args.family, args.length, hull['id'], args.seed, index)
            native['id'] = key
            variants.append(dict(version=1, kind='native-hover', hull_id=hull['id'],
                                 family=args.family, candidate=key, recipe=native))
        return hull, args.family, variants
    spec, _ = hull_input(hull)
    return hull, args.family, candidate_graphs(spec, recipe, matrix=args.matrix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--family', choices=FAMILIES, default='pax')
    parser.add_argument('--generation', type=int, choices=(2, 3), default=2)
    parser.add_argument('--length', type=int, choices=SIZES, default=112)
    parser.add_argument('--hull')
    parser.add_argument('--seed', type=int, default=1289708077)
    parser.add_argument('--graph', type=Path)
    parser.add_argument('--matrix', action='store_true', help='Cross lower and upper layouts for mail or passenger ships')
    parser.add_argument('--headings', nargs='+', choices=DIRS, default=DIRS)
    args = parser.parse_args()
    if args.matrix and (args.graph or args.family not in ('mail', 'pax')):
        parser.error('--matrix requires generation of a mail or passenger batch')
    hull, family, graphs = _inputs(parser, args)
    args.output.mkdir(parents=True, exist_ok=True)
    if family == 'hover-pax':
        if any(g['kind'] != 'native-hover' or g['version'] != 1 for g in graphs):
            parser.error('Expected a version 1 native-hover graph')
        if args.headings != DIRS and args.headings != ['SW', 'S']:
            parser.error('Native hover export supports all headings or SW S')
        for graph in graphs:
            recipe = dict(graph['recipe'], id='candidate', hull_id=hull['id'], family=family)
            dest = args.output / (graph['candidate'] if not args.graph else 'edited')
            hovercraft.render(recipe, args.headings, dest)
            _write(dest / 'graph.json', graph)
        return
    spec, index = hull_input(hull)
    recipes = []
    for graph in graphs:
        candidate = graph['candidate'] if not args.graph else 'edited'
        parts = build_resolved_parts(graph)
        recipe = dict(id=candidate, family=family, hull_id=hull['id'], generation=spec['generation'],
                      length_px=spec['length_px'], preview_parts=parts, deck_colour='warm', pixel_hints='semantic')
        if graph.get('decal_style') == 'grouped-bays' and family in ('mail', 'pax'):
            recipe['decal_style'] = graph['decal_style']
        recipes.append(recipe)
        _write(args.output / f'{candidate}-graph.json', graph)
        mesh_save(mesh(parts, 1), args.output / f'{candidate}-house.npz')
    _write(args.output / 'recipes.json', recipes)
    task((spec, index, recipes, args.headings, args.output))


if __name__ == '__main__':
    main()
