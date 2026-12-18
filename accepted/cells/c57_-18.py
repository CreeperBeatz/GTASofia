"""c57_-18 Gorublyane Centre: the hand-made details the shared modules do not know.

The cell is village fabric: one- and two-storey houses with yards, a row of garages on
the old service road, dirt tracks instead of paths between the gates. So the cell adds
worn dirt paths from the house gates to the kerb, gravel pads in front of the garages,
clothes lines, small vegetable beds and low post-and-rail fences in the verified yards.
Standalone: nothing is imported from other cell files."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# same heights the shared prop modules put things at
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06}
ROADY = ("residential", "service", "unclassified", "tertiary", "living_street")
WOOD = "#9a8a70"          # sun-bleached fence wood
CLOTH = ["#cfc9ba", "#aeb8bf", "#bda992", "#9ba394", "#c2c8cb", "#96503f"]


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p):
            return k
    return None


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


# ---------------------------------------------------------------------------- worn dirt paths
def _worn_paths(cell, m):
    """A dirt ribbon from one gate of each house towards the nearest road, stopping where
    the traffic lane, a neighbour or the pavement begins. The village walked here for years."""
    sf = surfaces(cell)
    bldg, carr, pav = sf.get("building"), sf.get("carriageway"), sf.get("pavement")
    rds = [(LineString(r["pts"]), r) for r in D.in_cell("roads", cell) if r["kind"] in ROADY]
    if not rds:
        return
    for b in sorted(D.in_cell("buildings", cell), key=lambda b: b["id"]):
        if b["kind"] not in ("yes", "house", "retail") or b["levels"] > 2:
            continue
        r = rng(b["id"], "worn")
        if r.random() > .62:
            continue                                   # not every gate got worn down
        bp = Polygon(b["ring"])
        best = None
        for i, e in enumerate(b["edges"]):
            if e.get("party", 0) > .5:
                continue
            p0, p1 = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            if math.dist(p0, p1) < 3.5:
                continue
            mid = np.array([(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2])
            nrm = np.array([p1[1] - p0[1], p0[0] - p1[1]], float)
            nrm /= np.linalg.norm(nrm)
            if bp.contains(Point(*(mid + nrm))):
                nrm = -nrm
            road = min(rds, key=lambda t: nearest_points(Point(mid), t[0])[1].distance(Point(mid)))
            q = nearest_points(Point(mid), road[0])[1]
            d = math.dist(mid, (q.x, q.y))
            if not 7.0 < d < 42.0:
                continue
            if best is None or d < best[0]:
                best = (d, mid, nrm, np.array([q.x, q.y]))
        if best is None:
            continue
        d, mid, nrm, q = best
        mid = mid + nrm * .6                           # start a hand's width off the wall
        v = q - mid
        v /= np.linalg.norm(v)
        v = .65 * v + .35 * nrm                        # mostly towards the road, a bit along the wall
        v /= np.linalg.norm(v)
        L = min(16.0, max(4.0, d - 4.5))
        pts = []
        for t in np.arange(0.0, L + .01, .8):
            p = mid + v * t
            if R.in_lane(p[0], p[1], .5):
                break
            if (bldg is not None and bldg.covers(Point(p))) or (carr is not None and carr.covers(Point(p))):
                break
            pts.append(p)
        if len(pts) < 3:
            continue
        g = LineString(pts).buffer(.62 + .30 * r.random(), resolution=4)
        for cut in (bldg, carr, pav):
            if cut is not None:
                g = g.difference(cut.buffer(.12))
        g = g.intersection(SBox(9600.0, -5200.0, 9800.0, -5000.0))   # never leave our own cell
        if g.is_empty or g.area < 2.0:
            continue
        m.drape("soil", g, .09, 3.0)                  # the soil texture has its own colour


# ---------------------------------------------------------------------------- garage gravel pads
def _pads(cell, m):
    """Gravel in front of the two garage blocks, where the doors and the cars live."""
    sf = surfaces(cell)
    cuts = [sf.get(k) for k in ("building", "carriageway", "pavement")]
    for x0, y0, x1, y1 in ((9691.5, -5053.5, 9699.6, -5045.5), (9703.0, -5027.5, 9710.9, -5018.5)):
        g = SBox(x0, y0, x1, y1)
        for k, c in enumerate(cuts):
            if c is not None:
                g = g.difference(c.buffer(.15 if k == 0 else .10))
        if g.is_empty or g.area < 6.0:
            continue
        m.drape("gravel", g, .09, 3.0)                # above the yard (0.06), under the pavement (0.13)


# ---------------------------------------------------------------------------- yard furniture geometry
def _clothesline(m, x, y, ang, L, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = float(ground(x, y))
    a = (x - ca * L / 2, y - sa * L / 2)
    b = (x + ca * L / 2, y + sa * L / 2)
    for p in (a, b):
        m.box("wood", (p[0], p[1], z + 1.15), (.09, .09, 2.3), rot=ang, color=WOOD)
    m.tube("metal_dark", [(a[0], a[1], z + 2.22), (b[0], b[1], z + 2.22)], .012, 4)
    for i in range(2 + int(r.random() * 3)):
        t = (i + .5) / 4.0 + r.uniform(-.06, .06)
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        w, h = .55 + .45 * r.random(), .65 + .45 * r.random()
        sw = .06 + .08 * r.random()                    # a breath of wind
        m.quad("fabric",
               (px - ca * w / 2, py - sa * w / 2, z + 2.20),
               (px + ca * w / 2, py + sa * w / 2, z + 2.20),
               (px + ca * w / 2 + sa * sw, py + sa * w / 2 - ca * sw, z + 2.20 - h),
               (px - ca * w / 2 + sa * sw, py - sa * w / 2 - ca * sw, z + 2.20 - h),
               color=r.choice(CLOTH))


def _vegbed(m, x, y, ang, r):
    L, W = 5.0 + 2.0 * r.random(), 1.2
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in
            ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.drape("soil", Polygon(ring), .10, 3.0)
    for off in (-.38, 0.0, .38):
        cx, cy = x - sa * off, y + ca * off
        m.box("grass", (cx, cy, float(ground(cx, cy)) + .21), (L - .7, .26, .22), rot=ang,
              color=r.choice(["#5d7a41", "#66854a", "#54703c"]))


def _fence(m, x0, y0, x1, y1, r):
    """Low post-and-rail fence, the kind that separates two yards in a village."""
    L = math.dist((x0, y0), (x1, y1))
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    n = max(2, round(L / 2.2))
    col = r.choice([WOOD, "#8d7c64", "#a39277"])
    for i in range(n + 1):
        t = i / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        m.box("wood", (px, py, float(ground(px, py)) + .55), (.08, .08, 1.1), rot=ang, color=col)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for h in (.45, .92):
        m.box("wood", (cx, cy, float(ground(cx, cy)) + h), (L, .05, .05), rot=ang, color=col)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    _worn_paths(cell, m)
    _pads(cell, m)
    _clothesline(m, 9760.0, -5086.0, 12.0, 7.0, rng(cell, "cl1"))
    _clothesline(m, 9632.0, -5086.5, -8.0, 6.5, rng(cell, "cl2"))
    _clothesline(m, 9639.5, -5087.0, 74.0, 6.5, rng(cell, "cl3"))
    _clothesline(m, 9730.0, -5114.0, 30.0, 7.0, rng(cell, "cl4"))
    _vegbed(m, 9763.0, -5086.0, 100.0, rng(cell, "veg1"))
    _vegbed(m, 9726.5, -5115.5, 62.0, rng(cell, "veg2"))
    _fence(m, 9764.0, -5082.6, 9764.0, -5079.4, rng(cell, "fn1"))
    _fence(m, 9758.0, -5082.0, 9761.5, -5082.6, rng(cell, "fn2"))
    _fence(m, 9700.5, -5046.0, 9704.0, -5045.2, rng(cell, "fn3"))


# ---------------------------------------------------------------------------- props
def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: _z(x, y, sf)
    # the Еконт door on the 1954 block: bench, bin, postbox on the pavement edge
    yield "furniture/bench_iron", 9733.2, -5126.5, z(9733.2, -5126.5), -70.0, 1.0
    yield "furniture/bench", 9731.5, -5126.0, z(9731.5, -5126.0), 180.0, 1.0
    yield "furniture/bin_steel", 9735.0, -5127.0, z(9735.0, -5127.0), 20.0, 1.0
    yield "furniture/postbox", 9734.3, -5127.2, z(9734.3, -5127.2), -70.0, 1.0
    # waste containers behind the block, aligned with its south wall
    yield "furniture/container", 9745.5, -5148.5, z(9745.5, -5148.5), 17.0, 1.0
    yield "furniture/container_green", 9747.0, -5150.0, z(9747.0, -5150.0), 17.0, 1.0
    yield "furniture/trashbag", 9746.8, -5147.2, z(9746.8, -5147.2), 40.0, 1.0
    yield "furniture/trashbag", 9744.6, -5149.6, z(9744.6, -5149.6), 130.0, 1.0
    # cars in the garage yards (standing on the gravel pads) and at one house gate
    yield "vehicles/vaz", 9698.0, -5050.0, z(9698.0, -5050.0) + .09, 105.0, 1.0
    yield "vehicles/vaz", 9696.5, -5048.0, z(9696.5, -5048.0) + .09, 100.0, 1.0
    yield "vehicles/punto", 9725.0, -5112.0, z(9725.0, -5112.0), 30.0, 1.0
    yield "vehicles/logan", 9706.0, -5021.0, z(9706.0, -5021.0) + .09, 16.0, 1.0