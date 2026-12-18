"""The tower group of Druzhba 1 (c51_-1): worn paths around the slip-form
blocks, benches and bike racks at the entrances, between the towers and the
boulevard footways."""
import math
import shapely
from shapely.geometry import LineString, Point, box as shbox
from ks import D, ground, rng, surfaces
from ks import roads as R

OFF = 6.0           # walk-off distance from the facade, m
BENCH_OFF = 2.2
DZ = 0.035
STEP = 5.0


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _facades(b, min_len):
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
    sf = surfaces(cell)
    open_ = shapely.union_all([sf[k] for k in ("grass", "yard", "path_unpaved") if k in sf])
    near = shbox(*D.cells[cell]["bounds"]).buffer(30)
    blocked = shapely.union_all(
        [R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in R.drivable() if not r["tunnel"] and not r["bridge"]]
        + [b.poly().buffer(.25) for b in D.buildings if b.poly().intersects(near)])
    return open_, blocked, shbox(*D.cells[cell]["bounds"]).buffer(2)


def _strips(cell):
    open_, blocked, box = _mask(cell)
    strips = []
    for b in D.buildings:
        if b.cell != cell or b.kind != "apartments":
            continue
        rb = rng(b.id, "path")
        for p, q, n, L in _facades(b, 8):
            hw = rb.uniform(0.9, 1.3)
            pts, t = [], 0.0
            while t <= 1.001:
                off = OFF + rb.uniform(-0.6, 0.6)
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
        return
    for strip, *_ in _strips(cell):
        m.drape("soil", strip, DZ, step=3.0)


def place(cell):
    open_, blocked, box = _mask(cell)
    r = rng(cell, "towers")
    for strip, line, n in _strips(cell):
        L = line.length
        for t in (0.35, 0.65):
            pt = line.interpolate(t * L); x, y = pt.x, pt.y
            x += n[0] * BENCH_OFF
            y += n[1] * BENCH_OFF
            pt = Point(x, y)
            if not open_.contains(pt) or blocked.contains(pt) or R.in_lane(x, y, .3):
                continue
            rot = math.degrees(math.atan2(-n[1], -n[0]))
            yield "furniture/" + r.choice(["bench", "bench_iron"]), x, y, ground(x, y) + .06, rot + r.uniform(-6, 6), 1.0
    # bike racks where the tower stairs meet the street
    for b in D.buildings:
        if b.cell != cell or b.kind != "apartments":
            continue
        fac = _facades(b, 12)
        if not fac:
            continue
        p, q, n, L = max(fac, key=lambda f: f[3])
        x = (p[0] + q[0]) / 2 + n[0] * 3.0
        y = (p[1] + q[1]) / 2 + n[1] * 3.0
        pt = Point(x, y)
        if not open_.contains(pt) or blocked.contains(pt) or R.in_lane(x, y, .4):
            continue
        yield "furniture/bike_rack", x, y, ground(x, y) + .06, math.degrees(math.atan2(n[1], n[0])), 1.0