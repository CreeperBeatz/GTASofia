"""c43_24 - Vasil Levski west: a villa neighbourhood of 1-3 floor houses with gardens,
rows of garages, two shops and a couple of small four floor blocks on Бесарабия / 544-та /
Летоструй. The map data names no fences, paths or benches here, so this file draws what
people leave behind: worn front paths across the gardens from the kerb to the door,
concrete aprons in front of the garage and shop doors, low hedges and wire fences at the
garden edge beside the pavement, a worn path across the communal grass in the north west,
transformer huts at the yard edges, container groups, bins at the two bus stops and
benches under the trees.

Sizes in metres: front path 1.15 wide, garage apron 3.2 deep, shop apron 2.4 deep,
hedge 1.1 high and 0.72 thick, wire fence 1.0 with posts every 2.5, hut 2.0 x 1.4 x 2.1.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, kit, roads

CELL = "c43_24"
PATH_W = 1.15                 # worn front path across the garden
APRON_D = 3.2                 # concrete in front of a garage door
SHOP_D = 2.4                  # paving in front of a shop
HEDGE_H = 1.1
FENCE_H = 1.0
POST_STEP = 2.5


def _pav():
    g = surfaces(CELL).get("pavement")
    if g is None:
        return None
    shapely.prepare(g)
    return g


def _garden_edge(pav, n, mid, w, rd):
    """Metres from the front wall out to the inner edge of the pavement: the garden boundary. None if the house sits on the kerb."""
    if pav is None:
        return rd - w / 2 - 2.2
    for t in np.arange(.5, max(.6, rd - .2), .25):
        if pav.contains(Point(*(mid + n * t))):
            return t - .45
    return rd - w / 2 - 2.2


def _kerb(pav, n, mid, w, rd):
    """Metres from the front wall out to the kerb line."""
    if pav is None:
        return rd - w / 2 - .05
    for t in np.arange(rd - .2, 0, -.25):
        if pav.contains(Point(*(mid + n * t))):
            return t + .1
    return rd - w / 2 - .05


def _front(b, max_dist=20.0):
    """(edge, outward normal, midpoint, road width, road distance) of the edge facing the nearest street, or None."""
    best = None
    for e in b.get("edges") or []:
        rd, road = e.get("road_dist"), e.get("road")
        if not road or rd is None or rd > max_dist:
            continue
        if best is None or rd < best[0]:
            best = (rd, e)
    if best is None:
        return None
    rd, e = best
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    name = e["road"]
    w = 6.0
    for r in D.in_cell("roads", CELL):
        if (r.get("tags") or {}).get("name") == name:
            w = r.get("width") or 6.0
            break
    mid = (np.asarray(p, float) + np.asarray(q, float)) / 2
    return e, np.asarray(e["normal"], float), mid, w, rd


def _house_like(b):
    if b["kind"] in ("garage", "garages", "retail", "transportation"):
        return False
    return (b.get("levels") or 1) <= 3 and (b.get("area") or 0) >= 22


def _clear(a, b, nogo, box):
    """A run of garden boundary stays inside the cell and off the pavement and the neighbours."""
    for t in np.linspace(0, 1, 7):
        p = np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t
        if not box.contains(Point(*p)) or nogo.contains(Point(*p)):
            return False
    return True


def build(cell, m, lod):
    sf = surfaces(cell)
    blds = [b for b in D.buildings if b["cell"] == cell]
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lanes = shapely.union_all([roads.line(r).buffer(r["width"] / 2 + .15, cap_style=2)
                               for r in roads.drivable() if not r["tunnel"] and not r["bridge"]
                               and roads.line(r).intersects(near)])
    foots = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(lanes)
    shapely.prepare(foots)
    nogo = shapely.union_all([lanes, foots])
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(1.5)
    pav = _pav()

    paths = []
    for b in blds:
        r = rng(b["id"], "c43_24")
        if _house_like(b):
            fr = _front(b)
            if fr:
                e, n, mid, w, rd = fr
                run = _kerb(pav, n, mid, w, rd)
                if run > 1.2:
                    p0, p1 = mid + n * .05, mid + n * run
                    g = LineString([tuple(p0), tuple(p1)]).buffer(PATH_W / 2, cap_style=2, quad_segs=3)
                    g = g.difference(nogo).intersection(box)
                    if g.area > 1.0:
                        paths.append((g, "paving" if r.random() < .55 else "gravel"))
                # garden boundary: ground.barriers already fences the yard edge along the
                # pavement, so nothing is drawn a second time here
        elif b["kind"] in ("garage", "garages", "retail"):
            fr = _front(b, 30.0)
            if fr:
                e, n, mid, w, rd = fr
                depth = APRON_D if b["kind"] in ("garage", "garages") else SHOP_D
                p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
                rect = shapely.Polygon([np.asarray(p) + n * .05, np.asarray(q) + n * .05,
                                        np.asarray(q) + n * depth, np.asarray(p) + n * depth])
                rect = rect.difference(nogo).intersection(box)
                if rect.area > 2.0:
                    paths.append((rect, "concrete" if b["kind"] in ("garage", "garages") else "paving"))

    # worn path across the big communal grass in the north-west of the cell
    lawn = sf.get("grass")
    if lawn is not None:
        for q in getattr(lawn, "geoms", [lawn]):
            if q.area > 1500 and q.bounds[0] < 6840:
                x0, y0, x1, y1 = q.bounds
                a = LineString([(x0 + (x1 - x0) * .45, y0 + 2), (x0 + (x1 - x0) * .52, (y0 + y1) / 2),
                                (x0 + (x1 - x0) * .48, y1 - 2)])
                g = a.buffer(.9, cap_style=2, quad_segs=3).difference(foots).intersection(box)
                if g.area > 4:
                    paths.append((g, "soil"))
                break

    zfun = lambda xs, ys: ground(xs, ys) + .07
    for g, mat in paths:
        m.shape(mat, g, z=zfun)
    if lod == 0:
        _huts(m, sf, nogo)


def _wire_fence(m, s0, s1):
    """Low wire fence: square posts every POST_STEP, two thin rails."""
    a, b = np.asarray(s0, float), np.asarray(s1, float)
    L = math.dist(a, b)
    n = max(2, int(round(L / POST_STEP)) + 1)
    za, zb = ground(*a), ground(*b)
    for k in range(n):
        t = k / (n - 1)
        x, y = a + (b - a) * t
        z = za + (zb - za) * t
        m.prism("metal", [(x - .03, y - .03), (x + .03, y - .03), (x + .03, y + .03), (x - .03, y + .03)],
                z - .05, z + FENCE_H, color="#7d8286")
    for h in (.55, .95):
        m.tube("metal_dark", [[a[0], a[1], za + h], [b[0], b[1], zb + h]], .012, 3)


def _huts(m, sf, nogo):
    """Two transformer huts at the yard edges, where the data has none."""
    yard = sf.get("yard")
    spots = []
    for q in getattr(yard, "geoms", [yard]):
        if q.area > 300 and 6800 < q.bounds[0] < 6900 and 3240 < q.bounds[1] < 3300:
            spots.append(q.representative_point())
        if len(spots) >= 2:
            break
    for i, pt in enumerate(spots[:2]):
        x, y = pt.x, pt.y
        if roads.in_lane(x, y, .6) or nogo.contains(Point(x, y)):
            continue
        q = roads.push_out(x, y, .8)
        if q:
            x, y = q
        z = ground(x, y)
        r = rng("hut", i)
        rot = r.uniform(0, 180)
        m.box("concrete", (x, y, z + 1.05), (2.0, 1.4, 2.1), rot, "#a8a49a")
        m.box("metal_dark", (x, y, z + 2.16), (2.1, 1.5, .12), rot, "#6f7a70")
        u = np.array([math.cos(math.radians(rot)), math.sin(math.radians(rot))])
        v = np.array([-u[1], u[0]])
        c0 = np.array([x, y]) - v * .71
        a, bb = c0 - u * .5, c0 + u * .5
        m.quad("metal_dark", (a[0], a[1], z + .2), (bb[0], bb[1], z + .2), (bb[0], bb[1], z + 1.7), (a[0], a[1], z + 1.7), color="#5d666c")


def place(cell):
    """Benches, bins, containers and garden shrubs the map data does not name."""
    sf = surfaces(cell)
    lanes = shapely.union_all([roads.line(r).buffer(r["width"] / 2 + .15, cap_style=2)
                               for r in roads.drivable() if not r["tunnel"] and not r["bridge"]])
    foots = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                               if b.poly().intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(12))])
    shapely.prepare(lanes)
    shapely.prepare(foots)
    pav = _pav()
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(1.5)
    out = []

    def ok(x, y):
        p = Point(x, y)
        return box.contains(p) and not lanes.contains(p) and not foots.contains(p)

    # bins at the two bus stops (tag bin=yes, no shelter in the data)
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        q = roads.push_out(p["x"], p["y"], .6)
        if q and ok(*q):
            out.append(("furniture/bin_steel", q[0], q[1], ground(*q) + .13, rng(p["x"], "bin").uniform(0, 360), 1.0))

    # container groups at the yard edges, near the houses they serve
    yard = sf.get("yard")
    k = 0
    for q in getattr(yard, "geoms", [yard]):
        if k >= 3 or q.area < 120:
            continue
        pt = q.representative_point()
        x, y = pt.x, pt.y
        if roads.in_lane(x, y, 1.6) or not ok(x, y):
            q2 = roads.push_out(x, y, 1.8)
            if q2 is None or not ok(*q2):
                continue
            x, y = q2
        ang = rng(x, y, "cont").uniform(0, 180)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(2):
            xx, yy = x + (i - .5) * 1.3 * ca, y + (i - .5) * 1.3 * sa
            if not ok(xx, yy):
                continue
            out.append(("furniture/container_green" if (i + k) % 3 == 2 else "furniture/container",
                        xx, yy, ground(xx, yy) + .06, ang, 1.0))
        k += 1

    # benches under the trees on the communal grass and by the stops
    for (x, y, rot) in ((6812, 3362, 20), (6826, 3371, 200), (6930, 3372, 90), (6966, 3266, 270)):
        if ok(x, y):
            out.append(("furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0))

    # small garden shrubs behind the hedge line
    for b in [b for b in D.buildings if b["cell"] == cell and _house_like(b)]:
        r = rng(b["id"], "shrub")
        fr = _front(b)
        if not fr:
            continue
        e, n, mid, w, rd = fr
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        L = math.dist(p, q)
        off = _garden_edge(pav, n, mid, w, rd)
        if L < 7 or off is None or r.random() < .45:
            continue
        a0, a1 = np.asarray(p) + n * (off - .7), np.asarray(q) + n * (off - .7)
        for t in (.15, .35, .65, .85):
            if r.random() < .4:
                continue
            x, y = a0 + (a1 - a0) * t + np.array([r.uniform(-.4, .4), r.uniform(-.4, .4)])
            if not ok(x, y):
                continue
            out.append(("trees/shrub", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.7, 1.2)))
        if len(out) > 380:
            break
    return out