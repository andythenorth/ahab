"""Render an opt-in house graph using the normal Ahab renderer."""

import argparse
import json
from pathlib import Path

from src.composer import HULLS, hull_input
from src.house_design import build_parts
from src.render_variants import DIRS, task


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graph', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--headings', nargs='+', choices=DIRS, default=['SW', 'S'])
    parser.add_argument('--pixel-hints', action='store_true')
    args = parser.parse_args()
    graph = json.loads(args.graph.read_text())
    hull = next((h for h in HULLS if h['id'] == graph['hull_id']), None)
    if hull is None:
        parser.error(f"Unknown hull {graph['hull_id']}")
    spec, sprites = hull_input(hull)
    recipe = dict(
        id='house-study', hull_id=hull['id'], family=graph['family'],
        generation=spec['generation'], length_px=spec['length_px'],
        deck_colour='warm', preview_parts=build_parts(spec, graph),
    )
    if args.pixel_hints:
        recipe['pixel_hints'] = 'semantic'
    args.output.mkdir(parents=True, exist_ok=True)
    task((spec, sprites, [recipe], args.headings, args.output))
    (args.output / 'recipe.json').write_text(json.dumps(recipe, indent=2) + '\n')


if __name__ == '__main__':
    main()
