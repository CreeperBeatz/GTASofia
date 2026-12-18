"""c34_13 cell details: the park green between the co-op blocks gets flowerbeds at the
footway bends, benches and bins under the trees. Nothing in the traffic lanes, nothing
inside a building; every spot is checked against lanes, footways, buildings and parking.
"""
import math
from shapely.geometry import LineString, Polygon, Point
from ks import rng, ground
from ks.data import D
from ks import roads as R


def _polys(cell):
    fw = [LineString(r["pts"]) for r in D.in_cell("roads", cell)
          if r.get("kind") in ("footway", "pedestrian") and len(r["pts"]) > 1]
    bd = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    pk = [Polygon(a["ring"]) for a in D.in_cell("areas", cell) if str(a.get("kind", "")).endswith("parking")]
    return fw, bd, pk


def _free(x, y, fw, bd, pk, clear_b, clear_f):
    """A free spot on the grass: no lane, no building, no parking, not on a footway."""
    if R.in_lane(x, y):
        return False
    p = Point(x, y)
    if any(b.buffer(clear_b).contains(p) for b in bd):
        return False
    if any(a.buffer(2.0).contains(p) for a in pk):
        return False
    if min((f.distance(p) for f in fw), default=99) < clear_f:
        return False
    return True


def _ellipse(x, y, a, b, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(x + u * a * c - v * b * s, y + u * a * s + v * b * c)
            for u, v in ((math.cos(t * math.pi / 6), math.sin(t * math.pi / 6)) for t in range(12))]


def _bed(m, x, y, a, b, rot):
    """Low brick-edged flowerbed with soil inside, standing on the grass."""
    zg = ground(x, y)
    outer = _ellipse(x, y, a, b, rot)
    inner = _ellipse(x, y, a - .3, b - .3, rot)
    m.prism("brick", outer, zg + .06, zg + .36, holes=[inner], color="#9a5a44")
    m.polygon("soil", inner, z=zg + .1)


def build(cell, m, lod):
    if lod >= 1:
        return
    r = rng(cell, "beds")
    fw, bd, pk = _polys(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cands = []
    for gx in range(int(x0) + 8, int(x1) - 4, 11):
        for gy in range(int(y0) + 8, int(y1) - 4, 11):
            px, py = gx + r.uniform(-3, 3), gy + r.uniform(-3, 3)
            d = min((f.distance(Point(px, py)) for f in fw), default=99)
            if 3.5 <= d <= 9.0 and _free(px, py, fw, bd, pk, 1.5, 3.2):
                cands.append((px, py))
    r.shuffle(cands)
    for px, py in cands[:4]:
        a = r.uniform(1.7, 2.5)
        b = a * r.uniform(.55, .75)
        rot = r.uniform(0, 180)
        if any(R.in_lane(x, y) for x, y in _ellipse(px, py, a, b, rot)):
            continue
        _bed(m, px, py, a, b, rot)


def place(cell):
    """Benches and bins along the park footways: on the grass where there is room,
    otherwise at the pavement edge. Nothing in a traffic lane, nothing in a building."""
    r = rng(cell, "furn")
    fw, bd, pk = _polys(cell)
    out = []

    def accept(x, y, zoff, cf):
        if R.in_lane(x, y):
            return False
        p = Point(x, y)
        if any(b.buffer(0.8 if zoff else 1.2).contains(p) for b in bd):
            return False
        if any(a.buffer(1.0).contains(p) for a in pk):
            return False
        if cf >= 0 and min((f.distance(p) for f in fw), default=99) < cf:
            return False
        return True

    for f in sorted(fw, key=lambda g: -g.length)[:8]:
        n = max(1, int(f.length // 40))
        for k in range(n):
            t = min(max((k + .5) * f.length / n + r.uniform(-4, 4), 0), f.length)
            p = f.interpolate(t)
            a0 = f.interpolate(max(t - 1, 0))
            a1 = f.interpolate(min(t + 1, f.length))
            ang = math.atan2(a1.y - a0.y, a1.x - a0.x)
            for s in (1, -1):
                for off, zoff, cf in ((2.2, 0.0, 1.0), (1.5, .13, -1)):
                    x = p.x + s * math.cos(ang) * off
                    y = p.y + s * math.sin(ang) * off
                    if not accept(x, y, zoff, cf):
                        continue
                    if R.prop_blocks_lane("furniture/bench", x, y, math.degrees(ang)):
                        continue
                    rot = math.degrees(ang) + (180 if s > 0 else 0)
                    out.append(("furniture/bench_iron", x, y, ground(x, y) + zoff, rot, 1.0))
                    bx = p.x + s * math.cos(ang) * (off - .8)
                    by = p.y + s * math.sin(ang) * (off - .8)
                    if accept(bx, by, zoff, cf - .4) and not R.prop_blocks_lane("furniture/bin_steel", bx, by, 0):
                        out.append(("furniture/bin_steel", bx, by, ground(bx, by) + zoff, r.uniform(0, 360), 1.0))
                    break
                else:
                    continue
                break
        if len(out) >= 14:
            break
    yield from out
