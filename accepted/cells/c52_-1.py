"""Courtyards of the Druzhba panel slabs (c52_-1): worn desire-lines meandering
along the facades through the tree meadows, benches and a picnic table where
the flats' owners actually sit. Heights from ground(); nothing in lanes or walls."""
import math
import shapely
from shapely.geometry import LineString, Point, box as shbox
from ks import D, ground, rng, surfaces
from ks import roads as R

OFF = 7.0           # walk-off distance from the facade, m
BENCH_OFF = 2.0     # bench stands this far behind the worn line, m
DZ = 0.035
STEP = 6.0          # sampling of the meandering line, m


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _facades(b, min_len):
    """Long outer walls as (p, q, outward normal, length)."""
    ring = _ccw(b.ring)
    out = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < min_len:
            continue
        out.append((p, q, ((q[1] - p[1]) / L, -(q[0] - p[0]) / L), L))
    return out


def _mask(cell):
    """What a worn path may cross (green courtyards) and what it must avoid."""
    sf = surfaces(cell)
    open_ = shapely.union_all([sf[k] for k in ("grass", "yard", "path_unpaved") if k in sf])
    near = shbox(*D.cells[cell]["bounds"]).buffer(30)
    blocked = shapely.union_all(
        [R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in R.drivable() if not r["tunnel"] and not r["bridge"]]
        + [b.poly().buffer(.25) for b in D.buildings if b.poly().intersects(near)])
    if "water" in sf:
        blocked = shapely.union_all([blocked, sf["water"].buffer(.5)])
    return open_, blocked, shbox(*D.cells[cell]["bounds"]).buffer(2)


def _strips(cell):
    """Meandering worn paths hugging the courtyard facades, clipped to green space."""
    open_, blocked, box = _mask(cell)
    strips = []
    for b in D.buildings:
        if b.cell != cell or b.kind != "apartments":
            continue
        rb = rng(b.id, "path")
        for p, q, n, L in _facades(b, 16):
            hw = rb.uniform(0.9, 1.4)
            pts, t = [], 0.0
            while t <= 1.001:
                off = OFF + rb.uniform(-0.7, 0.7)
                pts.append((p[0] + (q[0] - p[0]) * t + n[0] * off,
                            p[1] + (q[1] - p[1]) * t + n[1] * off))
                t += STEP / L
            line = LineString(pts)
            strip = line.buffer(hw, cap_style=1).intersection(box)
            strip = strip.difference(blocked).intersection(open_.buffer(1.0))
            if strip.area > 4:
                strips.append((strip, line, n))
    return strips


def build(cell, m, lod):
    if lod > 0:
        return                                   # lod 1: the meadow reads fine without the lines
    for strip, *_ in _strips(cell):
        m.drape("soil", strip, DZ, step=3.0)


def place(cell):
    open_, blocked, box = _mask(cell)
    r = rng(cell, "yard")
    # benches behind the worn line, looking back at the path and the entrances
    for strip, line, n in _strips(cell):
        L = line.length
        for t in (0.3, 0.7):
            pt = line.interpolate(t * L); x, y = pt.x, pt.y
            x += n[0] * BENCH_OFF
            y += n[1] * BENCH_OFF
            pt = Point(x, y)
            if not open_.contains(pt) or blocked.contains(pt) or R.in_lane(x, y, .3):
                continue
            rot = math.degrees(math.atan2(-n[1], -n[0]))
            yield "furniture/" + r.choice(["bench", "bench_iron"]), x, y, ground(x, y) + .06, rot + r.uniform(-6, 6), 1.0
    # one picnic table in the biggest tree meadow, under the crowns
    sf = surfaces(cell)
    g0 = sf.get("grass")
    meadows = sorted([g for g in (g0.geoms if hasattr(g0, "geoms") else [g0] if g0 else []) if g.area > 700], key=lambda g: -g.area)
    for g in meadows[:2]:
        c = g.centroid
        x, y = c.x + r.uniform(-4, 4), c.y + r.uniform(-4, 4)
        pt = Point(x, y)
        if not g.contains(pt) or blocked.contains(pt) or R.in_lane(x, y, .3):
            continue
        yield "furniture/picnic_table", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0