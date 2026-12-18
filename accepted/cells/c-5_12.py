"""Cell c-5_12 (ж.к. Овча купел 1: бл. 411 and 501 along 767-ма / Монтевидео,
the shops of Монтевидео 37-98, Фантастико, the garage rows, the playground by бл. 407А).

Hand-made details:
  - worn dirt front paths from every staircase of the two 8-storey blocks towards
    the service road / parking, the way residents actually walk;
  - two transformer huts (КБТ) in the courtyard grass, clear of the lanes;
  - a worn path from the 764-та pavement to the playground, benches and a bin
    at its edge;
  - benches, bins, a bike rack by the shops and the Фантастико entrance;
  - a few cafe tables for the "Винарната" restaurant on Братя Бартел.
Sizes in metres, everything follows the terrain; nothing in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-5_12"
BOX = cell_box(CELL)

PATH_W = 1.6             # worn dirt path width
PATH_DZ = 0.04           # a little above the grass (0.06 base of terrain classes is for grass itself)
PATH_COL = "#b3a68d"
MAX_RAY = 12.0
HUT_W, HUT_D, HUT_H = 1.5, 1.2, 1.9     # КБТ transformer hut
HUT_COL = "#8e968c"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def _strip(m, a, b, w=PATH_W, dz=PATH_DZ, col=PATH_COL, mat="soil"):
    """A worn strip of ground from a to b (2-tuples), flat."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = np.hypot(*d)
    if L < 0.5: return
    u = np.array([-d[1], d[0]]) / L * (w / 2.0)
    ring = [tuple(a + u), tuple(b + u), tuple(b - u), tuple(a - u)]
    s = sum(ring[i][0] * ring[(i + 1) % 4][1] - ring[(i + 1) % 4][0] * ring[i][1] for i in range(4))
    if s < 0: ring.reverse()
    m.drape(mat, Polygon(ring), dz, 2, col)


# ---------------------------------------------------------------- staircase front paths
def _pts(g):
    """All coordinate points inside any geometry result (shapely 1.x safe)."""
    if g is None or g.is_empty: return []
    t = g.geom_type
    if t == "Point": return [g]
    if t.startswith("Multi") or t == "GeometryCollection":
        return [p for q in g.geoms for p in _pts(q)]
    if t in ("LineString", "LinearRing"): return [Point(c) for c in g.coords]
    if t == "Polygon": return [Point(c) for c in g.exterior.coords]
    return []


def _stair_paths(cell, m, lod):
    """For every staircase of the panel blocks: a worn path from the door outwards,
    stopped at the first lane, building or the cell edge."""
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)] + \
           [Polygon(b["ring"]) for b in D.buildings if b["cell"] != cell and shapely.distance(Point(b["centre"]), Point(-2700, 900)) < 200]
    for b in D.in_cell("buildings", cell):
        if b["levels"] < 6: continue
        for en in (b.get("entrances") or []):
            if en.get("kind") != "staircase": continue
            e = b["edges"][en["edge"]]
            p, q = np.array(b["ring"][en["edge"]]), np.array(b["ring"][(en["edge"] + 1) % len(b["ring"])])
            d = q - p; d = d / np.linalg.norm(d)
            s = p + d * en["at"]
            n = np.array(e["normal"], float); n = n / np.linalg.norm(n)
            cen = np.array(Polygon(b["ring"]).centroid.coords[0])
            if float(np.dot(n, s - cen)) < 0: n = -n
            end = s + n * MAX_RAY
            ray = LineString([tuple(s), tuple(end)])
            t = ray.intersection(BOX).length
            stop = t
            for poly in blds:
                hit = ray.intersection(poly.buffer(0.3))
                if not hit.is_empty:
                    ts = [ray.project(c) for c in _pts(hit)]
                    if ts: stop = min(stop, min(ts))
            if stop < 2.0: continue
            e2 = s + n * stop
            r = rng(b["id"], en["at"], "stair")
            _strip(m, tuple(s + n * 0.4), tuple(e2), w=PATH_W, dz=PATH_DZ,
                   col="#b1a48b" if r.random() < .5 else "#b8ab92")
# ---------------------------------------------------------------- transformer huts
def _hut(m, x, y, rot, r):
    z = ground(x, y)
    zc = math.cos(math.radians(rot)); zs = math.sin(math.radians(rot))
    def pt(u, v): return (x + u * zc - v * zs, y + u * zs + v * zc)
    # plinth
    m.box("concrete", (x, y, z + 0.08), (HUT_W + .2, HUT_D + .2, 0.16), rot, "#a5a29a", bottom=False)
    m.box("metal", (x, y, z + .16 + HUT_H / 2), (HUT_W, HUT_D, HUT_H), rot, HUT_COL, bottom=False)
    # louver slots on both long sides
    for sy in (-1, 1):
        a = pt(-.5, sy * (HUT_D / 2 + .012)); b = pt(.5, sy * (HUT_D / 2 + .012))
        for i in range(5):
            zz = z + .35 + i * .28
            m.quad("metal_dark", (a[0], a[1], zz), (b[0], b[1], zz), (b[0], b[1], zz + .1), (a[0], a[1], zz + .1), color="#5c635e")
    # slight roof overhang + a small white warning plate on the door side
    rx, ry = pt(0, 0)
    m.box("metal", (rx, ry, z + .16 + HUT_H + .03), (HUT_W + .16, HUT_D + .16, .06), rot, "#7c847c", bottom=False)
    s0 = pt(HUT_W / 2 + .013, -.18); s1 = pt(HUT_W / 2 + .013, .18)
    m.quad("flat", (s0[0], s0[1], z + 1.25), (s1[0], s1[1], z + 1.25), (s1[0], s1[1], z + 1.5), (s0[0], s0[1], z + 1.5), color="#d8d5c8")


def _huts(cell, m, lod):
    """КБТ huts in the courtyard grass: 4 m out from two staircases, checked against lanes and buildings."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    spots = []
    for b in D.in_cell("buildings", cell):
        if b["levels"] < 6: continue
        for en in (b.get("entrances") or []):
            if en.get("kind") != "staircase": continue
            e = b["edges"][en["edge"]]
            p, q = np.array(b["ring"][en["edge"]]), np.array(b["ring"][(en["edge"] + 1) % len(b["ring"])])
            d = q - p; d = d / np.linalg.norm(d)
            s = p + d * en["at"]
            n = np.array(e["normal"], float); n = n / np.linalg.norm(n)
            cen = np.array(Polygon(b["ring"]).centroid.coords[0])
            if float(np.dot(n, s - cen)) < 0: n = -n
            for dist in (4.2, 5.4, 6.6):
                x, y = s + n * dist
                if not BOX.buffer(-1).contains(Point(x, y)): continue
                if R.in_lane(x, y, .6): continue
                if any(p.contains(Point(x, y)) for p in blds): continue
                if _cls(sf, x, y) not in ("grass", "yard", "bare", None): continue
                if any(math.dist((x, y), o) < 8 for o in spots): continue
                spots.append((x, y))
                rot = math.degrees(math.atan2(n[1], n[0])) + 90
                _hut(m, x, y, rot, rng(b["id"], en["at"], "hut"))
                break
            if len(spots) >= 2: return


# ---------------------------------------------------------------- playground edge
def _playground(cell, m, lod):
    """A worn path from the 764-та pavement into the playground and a mown edge."""
    pg = surfaces(cell).get("playground")
    if pg is None or pg.is_empty: return
    a = (-2776.5, 843.0)                        # the pavement side
    b = (-2766.0, 852.0)                        # into the playground
    line = LineString([a, b])
    g = line.buffer(PATH_W / 2).intersection(pg.buffer(1.5)).union(line.buffer(PATH_W / 2).intersection(surfaces(cell).get("pavement") or SBox(*BOX.bounds)))
    if not g.is_empty: m.drape("soil", g, PATH_DZ, 2, "#b5a88f")


def build(cell, m, lod):
    if lod: return
    _stair_paths(cell, m, lod)
    _huts(cell, m, lod)
    _playground(cell, m, lod)


# ---------------------------------------------------------------- props
def place(cell):
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]

    def ok(x, y, allow, lane=.25):
        if not BOX.contains(Point(x, y)): return False
        if R.in_lane(x, y, lane): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _cls(sf, x, y) in allow

    def zof(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + (0.13 if c in ("pavement", "path_paved", "steps") else 0.0)

    out = []
    items = [
        # (name, x, y, rot, allowed surfaces)
        ("furniture/bench",       -2737.5, 884.0,   0, ("grass", "yard")),        # бл. 411 staircases
        ("furniture/bench_iron",  -2741.0, 900.0,  20, ("grass", "yard")),
        ("furniture/bin_steel",   -2736.0, 899.0,   0, ("grass", "yard")),
        ("furniture/bench",       -2613.0, 906.0,   0, ("grass", "yard")),        # бл. 501
        ("furniture/bin_steel",   -2616.5, 925.5,   0, ("grass", "yard")),
        ("furniture/bench",       -2764.5, 855.5, 200, ("playground", "grass")),  # playground edge
        ("furniture/bin_steel",   -2762.5, 856.5,   0, ("playground", "grass")),
        ("furniture/bench",       -2731.5, 983.0, 180, ("yard", "pavement", "grass")),   # Винарната
        ("furniture/picnic_table", -2728.5, 983.5,  15, ("yard", "grass")),
        ("furniture/picnic_table", -2733.5, 982.0, -30, ("yard", "grass")),
        ("furniture/bike_rack",   -2687.5, 951.0,  90, ("pavement", "parking", "yard")),  # Фантастико
        ("furniture/bin_steel",   -2688.5, 957.0,   0, ("pavement", "yard")),
        ("furniture/bin_steel",   -2688.0, 963.0,   0, ("pavement", "yard")),
        ("furniture/bench",       -2704.5, 877.5, 270, ("pavement",)),            # shops row
        ("furniture/bin_steel",   -2706.0, 876.0,   0, ("pavement",)),
    ]
    for name, x, y, rot, allow in items:
        if not ok(x, y, allow): continue
        out.append((name, x, y, zof(x, y), rot, 1.0))
    return out