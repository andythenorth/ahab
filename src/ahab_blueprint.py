"""Orthographic hull lines generated directly from Ahab's section geometry."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .ahab import hull_rings

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1600, 1020
BACKGROUND = (7, 28, 48)
PANEL = (9, 37, 60)
GRID = (20, 69, 91)
LINE = (139, 218, 222)
HIGHLIGHT = (244, 206, 113)
MUTED = (78, 146, 165)
TEXT = (205, 232, 231)


def _font(size):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _line(draw, points, color=LINE, width=2):
    draw.line([(round(x), round(y)) for x, y in points], fill=color, width=width)


def _section_sides(ring):
    half = len(ring) // 2
    return ring[:half], ring[half:]


def _at_fraction(side, fraction):
    """Return a section's y at a normalized keel-to-sheer height."""
    points = np.asarray(side)
    z = points[:, 2]
    low, high = float(z.min()), float(z.max())
    target = low + (high - low) * fraction
    order = np.argsort(z)
    z, y = z[order], points[order, 1]
    return float(np.interp(target, z, y))


def _render_view_grid(draw, box):
    x0, y0, x1, y1 = box
    for i in range(1, 10):
        x = x0 + (x1 - x0) * i / 10
        _line(draw, [(x, y0), (x, y1)], GRID, 1)
    for i in range(1, 5):
        y = y0 + (y1 - y0) * i / 5
        _line(draw, [(x0, y), (x1, y)], GRID, 1)


def render_blueprint(spec: dict, output: Path) -> Path:
    rings = [np.asarray(r, dtype=float) for r in hull_rings(spec)]
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    title_font, header_font, small_font = _font(30), _font(18), _font(13)

    draw.text((58, 28), f"{spec['name']} · HULL LINES", fill=TEXT, font=title_font)
    draw.text((60, 68), "ORTHOGRAPHIC PROJECTIONS FROM SECTION-SWEPT MESH   ·   BOW LEFT / STERN RIGHT",
              fill=MUTED, font=small_font)

    profile = (90, 125, 1510, 420)
    plan = (90, 500, 1065, 910)
    body = (1135, 500, 1510, 910)
    for x0, y0, x1, y1 in (profile, plan, body):
        draw.rectangle((x0, y0, x1, y1), outline=GRID, width=2, fill=PANEL)
        _render_view_grid(draw, (x0 + 24, y0 + 36, x1 - 24, y1 - 34))

    draw.text((112, 137), "SHEER PLAN / PROFILE  ·  X–Z", fill=TEXT, font=header_font)
    draw.text((112, 510), "HALF-BREADTH PLAN  ·  X–Y", fill=TEXT, font=header_font)
    draw.text((1157, 510), "BODY PLAN  ·  Y–Z", fill=TEXT, font=header_font)

    # Common longitudinal screen scale for profile and plan.
    x_min = min(float(r[:, 0].min()) for r in rings)
    x_max = max(float(r[:, 0].max()) for r in rings)
    length = x_max - x_min

    def x_profile(x):
        return 132 + (x - x_min) / length * 1336

    # Profile bounds include the raised foredeck sheer and keel / forefoot line.
    profile_top = np.array([r[0] for r in rings])
    near, far = zip(*[_section_sides(r) for r in rings])
    keel_points = np.array([((n[-1, 0] + f[0, 0]) * .5,
                             (n[-1, 2] + f[0, 2]) * .5)
                            for n, f in zip(near, far)])
    z_min = float(keel_points[:, 1].min())
    z_max = float(profile_top[:, 2].max())

    def z_profile(z):
        return 385 - (z - z_min) / max(z_max - z_min, 1e-9) * 206

    baseline = z_profile(z_min)
    _line(draw, [(132, baseline), (1468, baseline)], MUTED, 1)
    _line(draw, [(132, z_profile(z_min + (z_max-z_min)*.43)),
                 (1468, z_profile(z_min + (z_max-z_min)*.43))], GRID, 1)
    sheer_xy = [(x_profile(p[0]), z_profile(p[2])) for p in profile_top]
    keel_xy = [(x_profile(p[0]), z_profile(p[1])) for p in keel_points]
    _line(draw, sheer_xy, HIGHLIGHT, 4)
    _line(draw, keel_xy, LINE, 3)
    _line(draw, [*sheer_xy, *reversed(keel_xy), sheer_xy[0]], LINE, 2)

    # Project transverse sections as station lines; the first two make the
    # stem rake and raised bow entry visible without decorative fittings.
    station_positions = (0, .025, .055, .10, .16, .22, .35, .50,
                         .65, .76, .84, .90, .96, .985, 1.0)
    for position in station_positions:
        idx = int(round(position * (len(rings) - 1)))
        r = rings[idx]
        n, f = _section_sides(r)
        top = r[0]
        bottom = ((n[-1] + f[0]) * .5)
        _line(draw, [(x_profile(top[0]), z_profile(top[2])),
                     (x_profile(bottom[0]), z_profile(bottom[2]))], MUTED, 1)
        draw.ellipse((x_profile(top[0])-2, z_profile(top[2])-2,
                      x_profile(top[0])+2, z_profile(top[2])+2), fill=HIGHLIGHT)
    draw.text((132, 391), "FOREFOOT / BASELINE", fill=MUTED, font=small_font)
    draw.text((1318, 391), f"L = {spec['length_px']} px", fill=TEXT, font=small_font)

    # Plan outline at the sheer and three fair waterline-like contours taken
    # from the same transverse rings.
    plan_x0, plan_x1 = 132, 1023
    half_beam = float(spec.get("beam", .34)) / 2
    y_mid = 720
    y_scale = 155 / max(half_beam, 1e-9)

    def x_plan(x):
        return plan_x0 + (x - x_min) / length * (plan_x1 - plan_x0)

    def y_plan(y):
        return y_mid - (y - float(spec.get("beam", .34))/2) * y_scale

    for fraction, color, width in ((1., HIGHLIGHT, 3), (.70, LINE, 2),
                                   (.42, MUTED, 1), (.18, MUTED, 1)):
        port_line, starboard_line = [], []
        for ring in rings:
            n, f = _section_sides(ring)
            port_y = _at_fraction(n, fraction)
            starboard_y = _at_fraction(f, fraction)
            port_x = float(np.interp(port_y, n[:, 1], n[:, 0]))
            starboard_x = float(np.interp(starboard_y, f[:, 1], f[:, 0]))
            port_line.append((x_plan(port_x), y_plan(port_y)))
            starboard_line.append((x_plan(starboard_x), y_plan(starboard_y)))
        _line(draw, port_line, color, width)
        _line(draw, starboard_line, color, width)
    draw.text((132, 870), "Sheer / chine / lower-bilge contours", fill=MUTED, font=small_font)

    # Superimposed transverse cuts at labeled longitudinal stations.
    body_center_x = (body[0] + body[2]) // 2
    body_bottom, body_top = 856, 570
    body_z0 = min(float(r[:, 2].min()) for r in rings)
    body_z1 = max(float(r[:, 2].max()) for r in rings)
    body_scale = (body_bottom - body_top) / max(body_z1 - body_z0, 1e-9)
    body_half = 150
    station_colours = ((.10, HIGHLIGHT), (.22, LINE), (.50, MUTED),
                       (.76, LINE), (.90, HIGHLIGHT))
    for position, color in station_colours:
        ring = rings[int(round(position * (len(rings)-1)))]
        n, f = _section_sides(ring)
        pts = np.vstack((n, f))
        xy = [(body_center_x + (p[1] - float(spec.get("beam", .34))/2)
               * body_half / max(half_beam, 1e-9),
               body_bottom - (p[2] - body_z0) * body_scale) for p in pts]
        _line(draw, [*xy, xy[0]], color, 2)
    _line(draw, [(body_center_x, 550), (body_center_x, 875)], GRID, 1)
    legend_x = body[0] + 18
    for position, color in station_colours:
        draw.text((legend_x, 878), f"{position:.2f}L", fill=color, font=small_font)
        legend_x += 66

    dimensions = (f"LENGTH {spec['length_px']} px   ·   BEAM {float(spec.get('beam', .34))*64:.1f} px   "
                  f"·   DESIGN DRAFT {float(spec.get('draft', .14))*64:.1f} px")
    draw.text((92, 958), dimensions, fill=TEXT, font=small_font)
    draw.text((1010, 958), "DRAWN FROM MESH GEOMETRY · NOT A PHOTOGRAPHIC TRACE",
              fill=MUTED, font=small_font)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description="Draw orthographic lines from Ahab hull geometry")
    parser.add_argument("--ships", type=Path, default=ROOT / "data/ships/freighters.json")
    parser.add_argument("--ship", default="coaster-800grt-class")
    parser.add_argument("--out", type=Path, default=ROOT / "output/ships")
    args = parser.parse_args(argv)
    specs = json.loads(args.ships.read_text())
    spec = next((s for s in specs if s["name"] == args.ship), None)
    if spec is None:
        raise SystemExit(f"Ship not found: {args.ship}")
    path = render_blueprint(spec, args.out / f"{args.ship}-hull-blueprint.png")
    print(path)


if __name__ == "__main__":
    main()
