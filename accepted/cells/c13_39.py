"""c13_39 - the old centre of Nadezhda 4: two rows of 4-storey blocks (427-437, 1961-64,
Толстой prefab and brick co-ops) with a paved courtyard walk between them, the 9-storey
block 436 (1984) at the north end by Leda, small shops on Dneper / Dzhinot and a sport
pitch with a small playground between 435 and 436. What is missing: worn paths from the
block doors to the walk and the streets, benches, container groups, playground equipment.
All sizes in metres. Deterministic: rng() only.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, Mesh
from ks import roads as R

PATH_W = 1.5
PATH_DZ = 0.12           # above the ground module's dry-grass patches (up to .115)
BOX = sbox(800, 6200, 1000, 6400)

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


def _wear_path(m, a, b, w=PATH_W, r=None):
    r = r or rng(a[0], a[1], "wear")
    mid = ((a[0] + b[0]) / 2 + r.uniform(-2.5, 2.5), (a[1] + b[1]) / 2 + r.uniform(-2.5, 2.5))
    line = LineString([a, mid, b]).simplify(1.0)
    g = line.buffer(w / 2 * r.uniform(.85, 1.15), cap_style=2).intersection(BOX)
    if g.is_empty or g.area < 2:
        return
    m.drape("soil", g, PATH_DZ, step=2)


def _bed_pos(sf):
    """A spot for the courtyard flower bed: open grass beside the paved walk, or None."""
    open_g = shapely.union_all([sf[k] for k in ("grass", "yard") if sf.get(k) is not None and not sf[k].is_empty])
    shapely.prepare(open_g)
    walk = sf.get("path_paved")
    c = (walk.centroid.x + 5, walk.centroid.y - 3) if walk is not None and not walk.is_empty else (878, 6337)
    if shapely.covers(open_g, Point(*c)) and not R.in_lane(c[0], c[1], 2.5):
        return c
    return None


def _facade_toward(b, line, grow=0.4):
    poly = Polygon(b.ring)
    rp = poly.representative_point()
    lp = line.interpolate(line.project(rp))
    q = poly.exterior.interpolate(poly.exterior.project(lp))
    n = shapely.normalize(q - rp)
    return (q.x + n.x * grow, q.y + n.y * grow)


def _road_target(b, road, back=2.0):
    line = LineString(road["pts"])
    s = line.project(Point(_facade_toward(b, line)[:2]))
    c = line.interpolate(s)
    poly = Polygon(b.ring)
    v = np.array(poly.representative_point().coords[0]) - np.array(c.coords[0])
    v = v / (np.linalg.norm(v) or 1)
    d = road["width"] / 2 + back
    p = (c.x + v[0] * d, c.y + v[1] * d)
    q = R.push_out(*p, gap=.5)
    return q or p


# ===============================================================================
def build(cell, m, lod):
    if lod > 1:
        return
    sf = surfaces(cell)
    by = {b.id: b for b in D.in_cell("buildings", cell)}
    roads = [r for r in D.in_cell("roads", cell) if r["kind"] not in ("footway", "rail_tram")]
    dnepr = next((r for r in roads if r.get("tags", {}).get("name") == "Днепър"), None)
    ivan = next((r for r in roads if r.get("tags", {}).get("name") == "Иван Момчилов"), None)
    leda = next((r for r in roads if r.get("tags", {}).get("name") == "Леда"), None)
    serv = next((r for r in roads if r["kind"] == "service" and r.get("tags", {}).get("name") is None), None)

    # ---- worn paths: block doors to the streets -----------------------------------
    for bid, road in (("w69973626", dnepr), ("w69973623", dnepr), ("w69973627", dnepr),
                      ("w69973625", dnepr), ("w69973624", dnepr), ("w69973287", dnepr),
                      ("w69971063", serv), ("w69971064", leda), ("w69971055", leda),
                      ("w69971065", ivan)):
        b, rd = by.get(bid), road
        if not b or not rd:
            continue
        _wear_path(m, _facade_toward(b, LineString(rd["pts"]), .5), _road_target(b, rd), r=rng(bid, "p"))
    # long row 433: doors to the service walk on the north and to Dneper on the south
    b = by.get("w69971062")
    if b and serv:
        _wear_path(m, _facade_toward(b, LineString(serv["pts"]), .5), _road_target(b, serv, 1.4), r=rng("433n", "p"))

    # ---- courtyard: worn shortcut from the paved walk towards 435 and the pitch ----
    walk = sf.get("path_paved")
    if walk is not None and not walk.is_empty:
        c = walk.centroid
        b = by.get("w69971064")
        if b:
            a = _facade_toward(b, LineString([c.coords[0], (c.x, c.y + 30)]), .5)
            _wear_path(m, a, (c.x, c.y), w=1.3, r=rng("435w", "p"))
        # to the playground (the mapped strip west of the small house is built over,
        # so the equipment stands on the open yard east of it, by the pitch)
        _wear_path(m, (c.x, c.y), (877.4, 6345.3), w=1.2, r=rng("pg", "p"))

    # ---- playground on the open yard east of the small house, by the pitch --------
    # (the mapped playground surface is covered by house m2086926345; 0.5 m2 open)
    if lod == 0:
        px, py = 880.5, 6346.0
        g = Point(px, py).buffer(4.2, resolution=12).intersection(BOX)
        g = g.difference(shapely.union_all([Polygon(b.ring) for b in by.values()]))
        if g.area > 4:
            m.drape("sand", g, .13, step=2)
            for i in range(10):
                a = i / 10 * 2 * math.pi
                x, y = px + 4.0 * math.cos(a), py + 4.0 * math.sin(a)
                if BOX.contains(Point(x, y)) and not R.in_lane(x, y):
                    m.revolve("kerb", [(0.3, 0), (.3, .24), (.23, .28), (.23, .02)], (x, y, ground(x, y) + .13), sides=8, color="#96917f", smooth=False)

    # ---- flower bed where the walk meets the courtyard (only on open grass) -------
    if lod == 0:
        c = _bed_pos(sf)
        if c:
            fx, fy = c
            g = Point(fx, fy).buffer(1.6, resolution=10)
            g = g.union(Point(fx + 4.2, fy + .6).buffer(1.2, resolution=10))
            g = g.difference(shapely.union_all([Polygon(b.ring) for b in by.values()]))
            m.drape("soil", g, .13, step=2)
            m.drape("kerb", g.buffer(.16, join_style=2).difference(g), .17, step=2, color="#96917f")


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

    # ---- playground on the yard east of the small house, by the pitch -------------
    px, py = 880.5, 6346.0
    for name, dx, dy, rot in (("swing", -1.9, -1.2, 200), ("slide", 2.1, -.2, 15), ("climbing_frame", -.3, 3.4, 90)):
        x, y = px + dx, py + dy
        if ok(x, y, .8):
            yield "furniture/" + name, x, y, _z(sf, x, y), rot, 1.0

    # ---- benches on the paved courtyard walk --------------------------------------
    for x, y, rot in ((864, 6338, 90), (876, 6343, 270), (884, 6336, 60), (852, 6349, 120)):
        if ok(x, y):
            yield "furniture/bench_iron", x, y, _z(sf, x, y), rot, .95 + rng(x, y, "bs").random() * .1

    # ---- waste container groups at the block corners ------------------------------
    # (spots verified against the real building polygons: the first guesses at
    # 905,6301 / 838,6357 fell inside blocks 433 / 435 and were dropped)
    for x, y, a in ((852, 6291, 250), (906, 6296.5, 250), (838.5, 6354, 340), (920, 6383, 200),
                    (968, 6391, 20), (940, 6229, 260)):
        if ok(x, y, .6):
            for i in range(2):
                xx, yy = x + 1.5 * math.cos(math.radians(a)) * i, y + 1.5 * math.sin(math.radians(a)) * i
                if ok(xx, yy, .5):
                    yield "furniture/container", xx, yy, _z(sf, xx, yy), a + rng(x, y, "cw").uniform(-6, 6), 1.0
            if rng(x, y, "bag").random() < .7:
                yield "furniture/trashbag", x + 1.3, y - .7, _z(sf, x + 1.3, y - .7), rng(x, y, "b2").uniform(0, 360), .9

    # ---- bins + picnic table near the shops on Dneper -----------------------------
    for x, y in ((950.5, 6245), (936, 6262)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, _z(sf, x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    x, y = 931, 6251
    if ok(x, y):
        yield "furniture/picnic_table", x, y, _z(sf, x, y), 80, 1.0

    # ---- shrubs in the flower beds ------------------------------------------------
    c = _bed_pos(sf)
    if c:
        for dx, dy in ((0, .3), (3.6, 1.0), (4.8, .2), (-.6, -.8)):
            x, y = c[0] + dx, c[1] + dy
            if ok(x, y):
                yield "trees/shrub_b", x, y, _z(sf, x, y), rng(x, y, "sh").uniform(0, 360), .8 + rng(x, y, "sh2").random() * .5