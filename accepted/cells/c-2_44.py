"""Cell c-2_44 — Obelya South. The little park between 13-та, 17-та and the service
road gets the street furniture the map data does not carry (no bench / bin / lamp
points in OSM here): benches and a couple of park lamps along the footway, bins at
the three entrances, flowerbeds at the entrance corners, and clotheslines stretched
between three houses and their sheds, as in every Sofia yard.

Everything is placed from the map geometry (path_paved ring, park polygon, tree
points, building outlines); nothing is invented that a Sofia park would not have.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks.data import D, ground, rng, surfaces
from ks import roads as R

# ---- the park and its footway (from surfaces: path_paved) -----------------------
PARK = Polygon([(-2032.03, 7216.62), (-2010.92, 7258.8), (-2066.6, 7286.4), (-2087.7, 7244.3)])
ENTRANCES = [(-2047.4, 7223.8), (-2017.3, 7242.5), (-2069.4, 7279.3)]   # south, east, north-west
TREES = [(-2075.3, 7257.2), (-2075.6, 7268.0), (-2079.6, 7242.0), (-2022.2, 7250.9), (-2044.8, 7250.9),
         (-2061.2, 7257.5), (-2051.3, 7256.0), (-2049.5, 7241.9), (-2031.8, 7225.8), (-2071.8, 7275.7)]

# ---- flowerbeds at the entrance corners (centre, length, width, angle deg) ------
BEDS = [(-2044.9, 7226.2, 3.6, 1.5, 63), (-2018.8, 7245.0, 3.6, 1.5, -29), (-2067.4, 7276.6, 3.6, 1.5, 149)]
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
SOIL_DZ, KERB_H = .05, .18

BINS = [(-2045.5, 7224.5), (-2019.0, 7240.8), (-2067.5, 7281.2)]
LAMPS = [(-2050.0, 7266.2), (-2057.9, 7245.2)]

# ---- clotheslines: (house, shed) pairs whose yards face each other --------------
LINES = [("w544887527", "w544887552"), ("w544887535", "w544887472"), ("w544887562", "w544887473")]
CLOTH = ["#b9b4a6", "#8fa0a8", "#c2b09a", "#a89a8c"]
POLE_H = 2.25
BENCH_STEP, BENCH_OFF, BENCH_N = 10.0, 1.7, 7      # every 10 m of footway, 1.7 m off it


def _rect(cx, cy, L, Wd, ang):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    pts = []
    for u, v in ((-L / 2, -Wd / 2), (L / 2, -Wd / 2), (L / 2, Wd / 2), (-L / 2, Wd / 2)):
        pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    return Polygon(pts)


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: one coloured flower clump (as in ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        for s in (1, -1):
            m.quad("plastic", (x - s * dx, y - s * dy, z), (x + s * dx, y + s * dy, z),
                   (x + s * dx, y + s * dy, z + h), (x - s * dx, y - s * dy, z + h), color)


def _flowerbed(m, g, r):
    m.drape("soil", g, SOIL_DZ, 3)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], list(g.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.22)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(8, int(g.area / .8))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)):
                break
        else:
            continue
        _clump(m, cx, cy, ground(cx, cy) + SOIL_DZ, r.uniform(.5, .9), r.uniform(.22, .42), r.choice(FLOWERS))


def _anchors(hid, sid):
    """A point just outside each yard wall, facing the other building."""
    hp, sp = D.by_id[hid].poly(), D.by_id[sid].poly()
    hc, sc = hp.centroid, sp.centroid
    out = []
    for poly, c, other in ((hp, hc, sc), (sp, sc, hc)):
        q = poly.exterior.interpolate(poly.exterior.project(other))
        u = (q.x - c.x, q.y - c.y); n = math.hypot(*u) or 1.0
        out.append(Point(q.x + u[0] / n * .8, q.y + u[1] / n * .8))
    return out


_HS = None
def _in_building(pts):
    """True if any of the (x, y, z) points falls inside a building outline."""
    global _HS
    if _HS is None:
        _HS = [b.poly().buffer(-.3) for b in D.buildings]
    return any(g.contains(Point(x, y)) for x, y, _ in pts for g in _HS)


def _clothesline(m, hid, sid, r):
    """Two wooden poles, a sagging wire and a sheet or two: a backyard, not a lawn."""
    a, b = _anchors(hid, sid)
    mid = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
    if R.in_lane(a.x, a.y) or R.in_lane(b.x, b.y) or R.in_lane(mid.x, mid.y):
        return
    z0, z1 = ground(a.x, a.y), ground(b.x, b.y)
    L = a.distance(b); ux, uy = (b.x - a.x) / L, (b.y - a.y) / L
    pts = [(a.x + ux * L * k / 4, a.y + uy * L * k / 4,
            z0 + (z1 - z0) * k / 4 + POLE_H - .06 - .16 * math.sin(math.pi * k / 4)) for k in range(5)]
    if _in_building(pts):
        return
    for p, z in ((a, z0), (b, z1)):
        m.tube("wood", [(p.x, p.y, z - .15), (p.x, p.y, z + POLE_H)], .05, 5, "#7b6b52")
    m.tube("metal_dark", pts, .012, 4, "#3f4245")
    for t, col in ((.32, r.choice(CLOTH)), (.66, r.choice(CLOTH))):
        cx, cy = a.x + ux * L * t, a.y + uy * L * t
        cz = z0 + (z1 - z0) * t + POLE_H - .10 - .16 * math.sin(math.pi * t)
        hw = .42
        p0 = (cx - ux * hw, cy - uy * hw, cz); p1 = (cx + ux * hw, cy + uy * hw, cz)
        for s in (1, -1):
            m.quad("fabric", p0, p1, (p1[0], p1[1], cz - 1.05), (p0[0], p0[1], cz - 1.05), col)


def build(cell, m, lod):
    r = rng("c-2_44", "cell")
    for cx, cy, L, Wd, ang in BEDS:
        g = _rect(cx, cy, L, Wd, ang)
        if lod:
            m.drape("soil", g, SOIL_DZ, 4)      # far away: just the dark bed in the grass
        else:
            _flowerbed(m, g, r)
    if lod:
        return
    for hid, sid in LINES:
        _clothesline(m, hid, sid, r)


def place(cell):
    """Benches walk the footway ring and stand on the grass, facing it."""
    path = surfaces(cell).get("path_paved")
    if path is None:
        return
    ring = list(path.exterior.coords)
    r = rng("c-2_44", "benches")
    placed = []
    for i in range(len(ring) - 1):
        x0, y0 = ring[i]; x1, y1 = ring[i + 1]
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < .01:
            continue
        # sample once per BENCH_STEP metres along this segment
        n = int(seg / BENCH_STEP)
        for j in range(n + 1):
            t = min(1.0, (j * BENCH_STEP) / seg)
            q = Point(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            if any(q.distance(Point(e)) < 5.0 for e in ENTRANCES):
                continue
            if any(q.distance(p[0]) < BENCH_STEP for p in placed):
                continue
            dx, dy = (x1 - x0) / seg, (y1 - y0) / seg
            for sgn in (1, -1):
                nx, ny = sgn * dy, -sgn * dx
                p = Point(q.x + nx * BENCH_OFF, q.y + ny * BENCH_OFF)
                if not (PARK.contains(p) and not path.contains(p)):
                    continue
                if any(p.distance(Point(t2)) < 2.6 for t2 in TREES):
                    continue
                placed.append((p, q))
                break
    for p, q in placed[:BENCH_N]:
        rot = math.degrees(math.atan2(q.y - p.y, q.x - p.x)) + r.uniform(-5, 5)
        yield "furniture/bench", p.x, p.y, ground(p.x, p.y) + .06, rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + .06, 0.0, 1.0
    for x, y in LAMPS:
        yield "lights/lamp_park", x, y, ground(x, y) + .06, 0.0, 1.0