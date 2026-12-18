"""c41_18: the village of Suhata reka - small houses of 1927-1990 along Железни врата and Батуня,
a dormitory of 1960, garages, the concrete plant to the south and a playground in the middle.
Worn paths from the facades to the kerb, clothes lines in the gardens, benches at the playground."""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

DRIVABLE = ("residential", "tertiary", "service", "track", "unclassified")


def _wear(m, pts, width=1.1, dz=0.10, color=None):
    """Worn dirt path draped on the terrain, a little above the grass/yard drape."""
    if len(pts) < 2: return
    m.ribbon("soil", pts, width, z=lambda xs, ys: ground(xs, ys) + dz, color=color)


def _free(x, y, pad=0.3):
    return not R.in_lane(x, y, pad)


def _inside_building(x, y):
    for b in D.in_cell("buildings", "c41_18"):
        if b.poly().covers(Point(x, y)): return True
    return False


def _roads_near(x, y, d=30):
    out = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"): continue
        if R.kind(r) not in DRIVABLE: continue
        l = R.line(r)
        if l.distance(Point(x, y)) < d: out.append((l.distance(Point(x, y)), r, l))
    out.sort(key=lambda t: t[0])
    return out


def _door_path(m, b):
    """Worn path from the facade to the kerb of the nearest street."""
    for L, p, q in _edges(b)[:3]:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        near = _roads_near(mx, my, 26)
        if not near: continue
        _, r, l = near[0]
        t = l.project(Point(mx, my)); c = l.interpolate(t)
        dx, dy = mx - c.x, my - c.y
        d = math.hypot(dx, dy) or 1
        dx, dy = dx / d, dy / d
        half = r["width"] / 2
        if d < half + 1.0 or d > half + 24: continue
        a = (mx + dx * 0.25, my + dy * 0.25)
        e = (c.x + dx * (half - 0.8), c.y + dy * (half - 0.8))
        n = max(2, int(d / 1.0))
        pts = [(a[0] + (e[0] - a[0]) * i / n, a[1] + (e[1] - a[1]) * i / n) for i in range(n + 1)]
        if any(_inside_building(x, y) for x, y in pts): continue
        _wear(m, pts, 1.0)


def _edges(b):
    ring = [tuple(p) for p in b.ring]
    n = len(ring)
    es = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        if L > 1e-6: es.append((L, p, q))
    es.sort(key=lambda e: -e[0])
    return es


def _clothes(m, x, y, ang, length=6.0, h=1.9, r=None):
    c, s = math.cos(ang), math.sin(ang)
    z = ground(x, y)
    for u in (-length / 2, length / 2):
        px, py = x + u * c, y + u * s
        if not _free(px, py): return
        m.box("wood", (px, py, z + h / 2 - 0.1), (0.09, 0.09, h), math.degrees(ang), "#8b765e", bottom=False)
    m.tube("metal_dark", [(x - length / 2 * c, y - length / 2 * s, z + h - 0.05),
                          (x, y, z + h - 0.20),
                          (x + length / 2 * c, y + length / 2 * s, z + h - 0.05)], 0.012, 4, "#5a5f63")


def build(cell, m, lod):
    if lod: return
    houses = [b for b in D.in_cell("buildings", cell)
              if (b.get("levels") or 1) <= 3 and b.get("kind") in ("house", "residential", "dormitory", "apartments", "yes")]
    for b in houses:
        _door_path(m, b)
        r = rng(b.id, "yard")
        if r.random() < 0.5: continue
        L, p, q = _edges(b)[0]
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        x, y = mx + nx * 4.0, my + ny * 4.0
        if all(_free(x + u * dx * 3, y + u * dy * 3) and not _inside_building(x + u * dx * 3, y + u * dy * 3) for u in (-1, 0, 1)):
            _clothes(m, x, y, math.atan2(dy, dx), 6.0, 1.9, r)
    # spur from the playground to the nearest street
    near = _roads_near(6485, 2190, 80)
    if near:
        _, r, l = near[0]
        c = l.interpolate(l.project(Point(6485, 2190)))
        pts = [(6485 + (c.x - 6485) * i / 12, 2193 + (c.y - 2193) * i / 12) for i in range(13)]
        if not any(_inside_building(x, y) for x, y in pts):
            _wear(m, pts, 1.2)


def place(cell):
    for x, y, rot in ((6481, 2190, 0), (6489, 2191, 180), (6484, 2196, 90), (6487, 2184, -90)):
        if not _free(x, y, 0.5): continue
        yield "furniture/bench", x, y, ground(x, y) + 0.06, float(rot), 1.0
    if _free(6480, 2188, 0.5):
        yield "furniture/picnic_table", 6480, 2188, ground(6480, 2188) + 0.06, 20.0, 1.0
    for x, y in ((6466, 2176), (6503, 2166)):
        if not _free(x, y, 0.5): continue
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, 0.0, 1.0
    # bench and bin by the dormitory entrance, south of the cell
    for x, y, rot, what in ((6524, 2050, 0, "furniture/bench"), (6527, 2050.5, 0, "furniture/bin_steel")):
        if not _free(x, y, 0.5) or _inside_building(x, y): continue
        yield what, x, y, ground(x, y) + 0.06, float(rot), 1.0