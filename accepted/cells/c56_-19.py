"""Cell c56_-19: a villa quarter of the Gorublyane centre - 1-3 floor houses of the 1950s-1990s
on 12-ти април, Пионерска and 5-ти ноември, garage yards behind them, a green strip in the
south-west. The shared modules draw houses, garages, fences, trees and lamps; this file fills
what they leave empty: clothes lines in the backyards, small fenced flower gardens at the
house fronts, worn gravel paths through the garage yards, benches, bins and a picnic table
under the trees of the south-west green.
"""
import math
from shapely.geometry import Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c56_-19"

# clothes lines: (x, y, rotation deg) - in the gaps between houses and garages
LINES = [
    (9554.0, -5368.0, 15),
    (9530.5, -5372.5, 80),
    (9528.0, -5260.0, 90),
    (9415.0, -5270.0, 55),
    (9470.5, -5240.5, 65),
    (9585.0, -5250.5, 5),
]
# small front gardens: (x, y, rot deg, length) - strip between pavement and fence
BEDS = [
    (9547.5, -5243.0, 90, 5.0),
    (9547.0, -5228.0, 90, 4.0),
    (9476.0, -5247.0, 65, 4.5),
    (9428.0, -5262.0, 55, 4.0),
    (9588.0, -5262.0, 90, 4.5),
    (9577.0, -5318.0, 5, 4.0),
]
# worn paths people actually take: (from x,y, to x,y) inside yards / green
WORN = [
    (9520.0, -5258.0, 9524.0, -5282.0),
    (9524.0, -5282.0, 9518.0, -5286.0),
    (9553.0, -5368.0, 9560.0, -5377.0),
    (9551.0, -5374.0, 9545.0, -5380.0),
    (9440.0, -5392.0, 9450.0, -5362.0),
    (9450.0, -5362.0, 9458.0, -5356.0),
]
CLOTH = ["#c8c2b4", "#7d8a96", "#a8695c", "#6f7d6a", "#cfc8b8", "#8a8f8c", "#b0644a"]


def _z(x, y):
    return float(ground(x, y))


def _free(x, y):
    """True where a person or a bench may stand: not in a lane, not inside a building."""
    if R.in_lane(x, y):
        return False
    for k in ("building", "carriageway", "water", "cut"):
        g = _SF.get(k)
        if g is not None and g.contains(Point(x, y)):
            return False
    return True


_SF = {}


def _load_sf():
    if not _SF:
        _SF.update(surfaces(CELL))


def build(cell, m, lod):
    if cell != CELL or lod > 0:
        return
    _load_sf()
    r = rng(CELL, "detail")

    # ---- clothes lines: two poles, a wire, a few hung cloths
    for (x, y, rot) in LINES:
        x, y = R.push_out(x, y)
        if not _free(x, y):
            continue
        a = math.radians(rot)
        dx, dy = math.cos(a), math.sin(a)
        half = 2.2
        p1 = (x - dx * half, y - dy * half)
        p2 = (x + dx * half, y + dy * half)
        z1, z2 = _z(*p1), _z(*p2)
        for (px, py, pz) in ((p1[0], p1[1], z1), (p2[0], p2[1], z2)):
            m.box("wood", (px, py, pz + 0.9), (0.08, 0.08, 2.2), rot, "#8a7a5e")
        zw = max(z1, z2) + 1.9
        m.tube("rail", [(p1[0], p1[1], zw - 0.05), (p2[0], p2[1], zw - 0.05)], 0.012, 4, "#5f5c55")
        for k in range(3):
            t = 0.25 + 0.25 * k + r.random() * 0.1
            cx, cy = p1[0] + dx * half * 2 * t, p1[1] + dy * half * 2 * t
            cw = 0.55 + r.random() * 0.3
            cl = 0.9 + r.random() * 0.5
            col = CLOTH[r.randrange(len(CLOTH))]
            # vertical quad hanging from the wire, facing across the line
            ax, ay = cx - dx * cw / 2, cy - dy * cw / 2
            bx, by = cx + dx * cw / 2, cy + dy * cw / 2
            m.quad("fabric", (ax, ay, zw - 0.02), (bx, by, zw - 0.02), (bx, by, zw - 0.02 - cl), (ax, ay, zw - 0.02 - cl), color=col)

    # ---- small front gardens: soil strip, low concrete edge, a few shrubs
    for (x, y, rot, ln) in BEDS:
        x, y = R.push_out(x, y, gap=0.3)
        if not _free(x, y):
            continue
        a = math.radians(rot)
        dx, dy = math.cos(a), math.sin(a)
        nx, ny = -dy, dx
        w = 0.6
        poly = [
            (x - dx * ln / 2 - nx * w, y - dy * ln / 2 - ny * w),
            (x + dx * ln / 2 - nx * w, y + dy * ln / 2 - ny * w),
            (x + dx * ln / 2 + nx * w, y + dy * ln / 2 + ny * w),
            (x - dx * ln / 2 + nx * w, y - dy * ln / 2 + ny * w),
        ]
        if not all(_free(*p) for p in poly):
            continue
        m.drape("soil", _poly(poly), 0.05, 2.0, "#6b5844")
        for s in (-1, 1):
            ex, ey = x + nx * s * (w + 0.06), y + ny * s * (w + 0.06)
            m.box("concrete", (ex, ey, _z(ex, ey) + 0.09), (ln, 0.12, 0.22), rot, "#b7b3ab")
        for k in range(4):
            t = (k + 0.5) / 4 - 0.5
            sx, sy = x + dx * ln * t, y + dy * ln * t
            sz = _z(sx, sy)
            hgt = 0.35 + r.random() * 0.35
            tint = "#5d6b3f" if k % 2 == 0 else "#6d7a4a"
            m.quad("leaf", (sx - 0.3, sy - 0.3, sz + 0.05), (sx + 0.3, sy - 0.3, sz + 0.05), (sx + 0.3, sy - 0.3, sz + hgt), (sx - 0.3, sy - 0.3, sz + hgt), uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color=tint)
            m.quad("leaf", (sx - 0.3, sy + 0.3, sz + 0.05), (sx - 0.3, sy - 0.3, sz + 0.05), (sx - 0.3, sy - 0.3, sz + hgt), (sx - 0.3, sy + 0.3, sz + hgt), uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color=tint)

    # ---- worn gravel paths in the yards and across the green
    for (x0, y0, x1, y1) in WORN:
        ln = math.hypot(x1 - x0, y1 - y0)
        n = max(2, int(ln / 2.0))
        pts = [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]
        w = 0.9
        strips = []
        for k in range(n):
            ax, ay = pts[k]
            bx, by = pts[k + 1]
            d = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / d * w, (bx - ax) / d * w
            strips.append(_poly([(ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny), (ax + nx, ay + ny)]))
        from shapely.ops import unary_union
        m.drape("gravel", unary_union(strips), 0.035, 2.0, "#a99e8c")


def _poly(pts):
    from shapely.geometry import Polygon
    return Polygon(pts)


def place(cell):
    """Benches and bins under the trees, containers at the garage yards, postbox at the corner."""
    if cell != CELL:
        return
    _load_sf()

    def z(x, y):
        g = _z(x, y)
        for k in ("pavement", "path_paved", "steps"):
            s = _SF.get(k)
            if s is not None and s.contains(Point(x, y)):
                g += 0.13
                break
        return g

    def spot(x, y):
        x, y = R.push_out(x, y, gap=0.4)
        return x, y

    items = [
        # benches under the big trees of the south-west green
        ("furniture/bench", 9457.5, -5358.5, 115, 1.0),
        ("furniture/bench", 9443.5, -5342.0, 210, 1.0),
        ("furniture/bench", 9435.0, -5366.5, 20, 1.0),
        ("furniture/picnic_table", 9461.0, -5352.0, 45, 1.0),
        ("furniture/picnic_table", 9448.0, -5385.0, 130, 1.0),
        # bins at the garage yards and at the green
        ("furniture/bin_steel", 9521.5, -5258.5, 90, 1.0),
        ("furniture/bin_steel", 9558.0, -5372.0, 0, 1.0),
        ("furniture/bin_steel", 9446.0, -5387.5, 90, 1.0),
        ("furniture/bin_steel", 9549.5, -5246.5, 90, 1.0),
        ("furniture/container_green", 9525.0, -5283.0, 90, 1.0),
        ("furniture/container_green", 9561.0, -5379.0, 20, 1.0),
        ("furniture/postbox", 9550.5, -5245.5, 90, 1.0),
        ("furniture/trashbag", 9522.6, -5259.6, 40, 1.0),
        ("furniture/trashbag", 9447.0, -5388.6, 120, 1.0),
    ]
    for name, x, y, rot, sc in items:
        x, y = spot(x, y)
        if not _free(x, y):
            continue
        yield name, x, y, z(x, y), rot, sc