"""c12_39 - the west end of Nadezhda 4: three 16-storey towers (462-464, 1988) on the east,
the old Dneper village houses (1943-58) along Kaliya / Marko Lerinski on the west, garages and
service sheds between. Open grass everywhere; what is missing: worn footpaths from the tower
entrances to the streets, a playground (mapped point, no equipment yet), benches, container
groups, and in the old village: clothes lines and low wire garden fences.
All sizes in metres. Deterministic: rng() only.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, Mesh
from ks import roads as R

# ---- constants -------------------------------------------------------------------
PATH_W = 1.5          # worn dirt path width
PATH_DZ = 0.12        # above the ground module's dry-grass patches (they drape up to .115!)
SAND_DZ = 0.13        # playground sand over grass and dry patches
FENCE_H = 1.05        # low wire garden fence
LINE_H = 2.3          # clothes line height at the poles
CLOTH = ["#c8c2b4", "#aebfbf", "#c9a86a", "#b56a5a", "#8a9aa8", "#e0d8c8", "#7d8a76", "#d8cfc0"]
BOX = sbox(600, 6200, 800, 6400)

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06,
       "parking": 0.0, "bare": 0.0}


def _z(sf, x, y):
    p = Point(x, y)
    for k, dz in _DZ.items():
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return ground(x, y) + dz
    return ground(x, y) + .06


def _roads():
    return [r for r in D.in_cell("roads", "c12_39") if r["kind"] not in ("footway", "rail_tram")]


def _wear_path(m, sf, a, b, w=PATH_W, r=None):
    """A worn dirt path from a to b (2D), draped on the terrain, clipped to the cell."""
    r = r or rng(a[0], a[1], "wear")
    mid = ((a[0] + b[0]) / 2 + r.uniform(-3, 3), (a[1] + b[1]) / 2 + r.uniform(-3, 3))
    line = LineString([a, mid, b]).simplify(1.0)
    g = line.buffer(w / 2 * r.uniform(.85, 1.15), cap_style=2).intersection(BOX)
    if g.is_empty or g.area < 2:
        return
    m.drape("soil", g, PATH_DZ, step=2)


def _facade_toward(b, line, grow=0.4):
    """Point on the building outline nearest to a road line, pushed a little out."""
    poly = Polygon(b.ring)
    rp = poly.representative_point()
    lp = line.interpolate(line.project(rp))
    q = poly.exterior.interpolate(poly.exterior.project(lp))
    n = shapely.normalize(q - rp)
    return (q.x + n.x * grow, q.y + n.y * grow)


def _road_edge_target(b, road, back=2.2):
    """A point just outside the carriageway of road, on the side of building b."""
    line = LineString(road["pts"][:2]) if len(road["pts"]) == 2 else LineString(road["pts"])
    s = line.project(Point(_facade_toward(b, line)[:2]))
    c = line.interpolate(s)
    poly = Polygon(b.ring)
    side = 1 if shapely.contains(line.buffer(road["width"] / 2 + 30), poly.representative_point()) else 1
    # step from the road centre towards the building until outside the carriageway
    v = np.array(poly.representative_point().coords[0]) - np.array(c.coords[0])
    v = v / (np.linalg.norm(v) or 1)
    d = road["width"] / 2 + back
    p = (c.x + v[0] * d, c.y + v[1] * d)
    q = R.push_out(*p, gap=.5)
    return q or p


# ---- clothes line -----------------------------------------------------------------
def _clothes_line(m, x0, y0, x1, y1, r):
    """Two wooden poles, a sagging wire and a few pieces of laundry between them."""
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z), (x, y, z + LINE_H)], .045, 5, "#7a6a52")
    n = 8
    sag = r.uniform(.15, .3)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                    z0 + (z1 - z0) * t + LINE_H - sag * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .008, 4, "#3c3e40")
    for t in [r.uniform(.12, .8) for _ in range(r.randint(2, 5))]:
        i = int(t * n)
        x, y, z = pts[min(i, n)]
        w = r.uniform(.55, .95); h = r.uniform(.7, 1.15)
        a = math.atan2(y1 - y0, x1 - x0)
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        col = r.choice(CLOTH)
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z - h), (x - dx, y - dy, z - h), color=col)


def _wire_fence(m, pts, r):
    """Low wire fence: wooden posts every ~2.6 m, three strands of wire."""
    line = LineString(pts)
    n = max(2, int(line.length / 2.6) + 1)
    tops = []
    for i in range(n):
        p = line.interpolate(i / (n - 1) * line.length)
        z = ground(p.x, p.y)
        m.tube("wood", [(p.x, p.y, z), (p.x, p.y, z + FENCE_H)], .05, 5, "#8a7a5e")
        tops.append((p.x, p.y, z + FENCE_H - .06))
    for h in (.35, .7, 1.0):
        m.tube("metal_dark", [(x, y, ground(x, y) + h) for x, y, _ in tops], .006, 4, "#4a4c4e")


# ===============================================================================
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng("c12_39", "cell")
    sf = surfaces(cell)
    roads = _roads()
    by = {b.id: b for b in D.in_cell("buildings", cell)}

    # ---- worn paths: tower entrances to the streets ------------------------------
    for bid, rn in (("w349914170", "Марко Лерински"), ("w349912605", "Днепър"), ("w69973621", None)):
        b = by.get(bid)
        if not b:
            continue
        cands = [x for x in roads if (rn is None or x.get("tags", {}).get("name") == rn) and x["kind"] != "service"]
        for road in cands[:2]:
            line = LineString(road["pts"])
            a = _facade_toward(b, line, .5)
            t = _road_edge_target(b, road)
            if math.dist(a, t) < 6:
                continue
            _wear_path(m, sf, a, t, r=rng(bid, rn or "x", "p"))
    # village: houses to the Kaliya pavement
    kal = next((x for x in roads if x.get("tags", {}).get("name") == "Калия"), None)
    if kal:
        kl = LineString(kal["pts"])
        for bid in ("w1051590793", "w1051590794", "w1051590795", "w1051590797", "w1051590792"):
            b = by.get(bid)
            if not b:
                continue
            a = _facade_toward(b, kl, .4)
            t = _road_edge_target(b, kal, back=1.6)
            _wear_path(m, sf, a, t, w=1.2, r=rng(bid, "k", "p"))

    # ---- playground under tower 464: sand mat ------------------------------------
    px, py = 791.0, 6229.0
    if not R.in_lane(px, py, 1.0):
        g = Point(px, py).buffer(6.5, resolution=12).intersection(BOX)
        g = g.difference(shapely.union_all([Polygon(b.ring) for b in by.values()]))
        m.drape("sand", g, SAND_DZ, step=2)
        # a few tyres / kerb stones around the edge
        for i in range(14):
            a = i / 14 * 2 * math.pi
            x, y = px + 6.2 * math.cos(a), py + 6.2 * math.sin(a)
            if BOX.contains(Point(x, y)) and not R.in_lane(x, y):
                m.revolve("kerb", [(0.34, 0), (.34, .26), (.26, .3), (.26, .02)], (x, y, ground(x, y) + SAND_DZ), sides=8, color="#96917f", smooth=False)

    # ---- old village: clothes lines and low garden fences ------------------------
    # (spots checked against the real footprints: house 792 at 631-644 x 6349-6361,
    #  Kaliya carriageway runs x 651-662 through this strip)
    if lod == 0:
        _clothes_line(m, 628, 6344.5, 636, 6344, rng("cl1", "c"))
        _clothes_line(m, 645.5, 6350, 650, 6355, rng("cl2", "c"))
        _wire_fence(m, [(624, 6362.5), (634, 6363)], rng("f1", "c"))
        _wire_fence(m, [(647, 6348), (647, 6360)], rng("f2", "c"))


# ===============================================================================
def place(cell):
    sf = surfaces(cell)

    def ok(x, y, margin=.3):
        if not BOX.buffer(-2).contains(Point(x, y)):
            return False
        g = sf.get("building")
        if g is not None and not g.is_empty and shapely.covers(g, Point(x, y)):
            return False
        return not R.in_lane(x, y, margin)

    # ---- playground equipment (mapped point, nothing placed yet) ------------------
    px, py = 791.0, 6229.0
    if ok(px, py, 1.0):
        for name, dx, dy, rot in (("slide", 2.5, -1.5, 200), ("swing", -3.0, 2.0, 20),
                                  ("climbing_frame", 1.0, 3.2, 90), ("seesaw", -2.5, -3.0, 160)):
            x, y = px + dx, py + dy
            if ok(x, y, .8):
                yield "furniture/" + name, x, y, _z(sf, x, y), rot, 1.0

    # ---- benches: under the trees by the tower paths, on Kaliya ------------------
    for x, y, rot in ((686, 6258, 170), (672, 6261, 130), (752, 6327, 90), (661, 6322, 0), (660, 6354.5, 10)):
        if ok(x, y):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot, .95 + rng(x, y, "bs").random() * .1

    # ---- waste container groups by the tower staircases ---------------------------
    for x, y, a in ((698, 6263, 200), (757, 6227, 160), (748, 6330, 90), (640, 6368, 350)):
        if ok(x, y, .6):
            z = _z(sf, x, y)
            for i in range(2):
                xx, yy = x + 1.5 * math.cos(math.radians(a)) * i, y + 1.5 * math.sin(math.radians(a)) * i
                if ok(xx, yy, .5):
                    yield "furniture/container", xx, yy, _z(sf, xx, yy), a + rng(x, y, "cw").uniform(-6, 6), 1.0
            if rng(x, y, "bag").random() < .6:
                yield "furniture/trashbag", x + 1.2, y - .8, _z(sf, x + 1.2, y - .8), rng(x, y, "b2").uniform(0, 360), .9

    # ---- picnic table in the village yard ----------------------------------------
    x, y = 624.5, 6356
    if ok(x, y):
        yield "furniture/picnic_table", x, y, _z(sf, x, y), 15, 1.0