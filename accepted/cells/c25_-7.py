"""c25_-7 (Vitosha NE): two construction sites behind sheet-steel site fencing
(posts left open where a drive crosses), a site container, and the Грийн вю
courtyard with a paved walk, benches and bins."""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Point, LineString, Polygon, MultiPolygon, box as sbox
from ks import D, ground, rng, surfaces, roads, cell_box

Z_PATH = 0.13                    # the paved walk stands at pavement level
FENCE_H = 2.2                    # site fence height
SHEET = ["#5f7482", "#8d9094", "#7a6a52", "#68767e", "#8f9294"]   # faded site sheets
BLOCK = ("building", "cut", "carriageway", "water", "tram_bed")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _ok(sf, x, y):
    return _cls(sf, x, y) not in BLOCK and not roads.in_lane(x, y)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _fence(m, sf, ring, box, lod, r):
    """Posts and sheet panels along one closed ring; a panel whose middle stands in
    a traffic lane, inside a building, or within 1.3 m of the cell border is left
    open (the site drive, wall corners, and the border the neighbour cell fences)."""
    b = sf.get("building")
    bx0, by0, bx1, by1 = box.bounds
    pts = list(ring)
    if pts and pts[0] != pts[-1]: pts = pts + [pts[0]]
    for i in range(len(pts) - 1):
        a = np.asarray(pts[i], float); b_ = np.asarray(pts[i + 1], float)
        L = float(np.linalg.norm(b_ - a))
        if L < 0.2: continue
        n = max(1, int(round(L / 2.5)))
        for k in range(n):
            p0 = a + (b_ - a) * (k / n); p1 = a + (b_ - a) * ((k + 1) / n)
            mid = (p0 + p1) / 2
            if any(roads.in_lane(q[0], q[1], 0.1) for q in (p0, p1, mid)): continue
            if min(mid[0] - bx0, bx1 - mid[0], mid[1] - by0, by1 - mid[1]) < 1.3: continue
            if b is not None and (shapely.covers(b, Point(mid[0], mid[1])) or shapely.covers(b, Point(p0[0], p0[1]))): continue
            z0 = float(ground(p0[0], p0[1])); z1 = float(ground(p1[0], p1[1]))
            if lod == 0:
                m.box("metal_dark", (p0[0], p0[1], z0 + FENCE_H / 2 - 0.05),
                      (0.09, 0.09, FENCE_H + 0.1), color="#4a4d50")
            col = SHEET[r.randrange(len(SHEET))]
            m.quad("metal", (p0[0], p0[1], z0 + 0.06), (p1[0], p1[1], z1 + 0.06),
                   (p1[0], p1[1], z1 + FENCE_H), (p0[0], p0[1], z0 + FENCE_H), color=col)
            m.quad("metal", (p1[0], p1[1], z0 + 0.06), (p0[0], p0[1], z1 + 0.06),
                   (p0[0], p0[1], z1 + FENCE_H), (p1[0], p1[1], z1 + FENCE_H), color=col)


def build(cell, m, lod):
    if cell != "c25_-7": return
    sf = surfaces(cell)
    r = rng(cell, "ground")
    box = cell_box(cell)

    # ---- site fencing around the two construction areas -------------------------
    for a in D.in_cell("areas", cell):
        if (a.get("kind") or "") != "landuse=construction": continue
        poly = Polygon(a["ring"]).buffer(3.0, join_style=1).intersection(box)
        if poly.is_empty: continue
        polys = poly.geoms if isinstance(poly, MultiPolygon) else [poly]
        for q in polys:
            if q.area < 40 or q.length < 25: continue
            _fence(m, sf, q.exterior.coords, box, lod, r)

    # ---- Грийн вю: a paved walk across the courtyard, one spur to the south -----
    gv = None
    for a in D.in_cell("areas", cell):
        if (a.get("tags") or {}).get("name") == "Грийн вю": gv = Polygon(a["ring"])
    if gv is not None:
        x0, y0, x1, y1 = gv.bounds
        wy = y0 + (y1 - y0) * 0.42                       # the walk runs east-west
        main = LineString([(x0 + 3, wy), (x1 - 3, wy)]).buffer(1.4, cap_style=2, join_style=2)
        spur = LineString([(x0 + (x1 - x0) * 0.35, y0 + 1.5), (x0 + (x1 - x0) * 0.36, wy)]).buffer(1.2, cap_style=2, join_style=2)
        walk = main.union(spur)
        for k in ("building", "carriageway"):
            g = sf.get(k)
            if g is not None: walk = walk.difference(g)
        if not walk.is_empty:
            m.drape("paving", walk, dz=Z_PATH, step=3)


def place(cell):
    if cell != "c25_-7": return
    sf = surfaces(cell)
    r = rng(cell, "props")
    box = cell_box(cell)

    # ---- site containers just inside the two fences ------------------------------
    for cands in ([(3376.0, -2956.0), (3372.0, -2958.0), (3343.0, -2925.0), (3377.0, -2930.0)],
                  [(3287.0, -2972.0), (3283.0, -2975.0), (3230.0, -2970.0), (3240.0, -2995.0)]):
        for x, y in cands:
            if box.contains(Point(x, y)) and _ok(sf, x, y):
                yield "furniture/container", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
                break

    # ---- spoil bags along the fence of the smaller site --------------------------
    for x, y in ((3341.0, -2959.0), (3344.5, -2960.5), (3372.0, -2925.5)):
        if box.contains(Point(x, y)) and _ok(sf, x, y):
            yield "furniture/trashbag", x, y, _z(sf, x, y), r.uniform(0, 360), r.uniform(0.85, 1.1)

    # ---- benches and bins on the Грийн вю walk -----------------------------------
    gv = None
    for a in D.in_cell("areas", cell):
        if (a.get("tags") or {}).get("name") == "Грийн вю": gv = Polygon(a["ring"])
    if gv is not None:
        x0, y0, x1, y1 = gv.bounds
        wy = y0 + (y1 - y0) * 0.42
        for fx in (0.25, 0.45, 0.55, 0.8):
            x = x0 + (x1 - x0) * fx
            for side in (1, -1):
                y = wy + side * 2.0
                if not _ok(sf, x, y): continue
                yield "furniture/bench", x, y, _z(sf, x, y), (270.0 if side > 0 else 90.0), 1.0
                break
        bx, by = x0 + (x1 - x0) * 0.37, wy + 1.8
        if _ok(sf, bx, by):
            yield "furniture/bin_steel", bx, by, _z(sf, bx, by), 0.0, 1.0