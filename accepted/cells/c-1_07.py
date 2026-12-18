"""Streets and courtyards of c-1_07 — the Lyublya / Dragoman crossroads block.

What you see here:
  * front paths from the houses and small blocks to Lyublya, Dragoman,
    Boycho Ognyanov and Zemedelska;
  * gravel yards and worn paths in front of the two garage colonies
    (w174906510, m1807519861) and the industrial shed gate on Dragoman;
  * a paved forecourt for the retail pavilion (w174906512) and a concrete
    apron for the car wash (w397712726);
  * gravel workyards inside the two construction sites (w1205938549,
    w1205938550) — the hoardings are already drawn by the utility module;
  * a TP transformer kiosk between the garages and Dragoman.
Benches, bike racks, parked cars and site containers are placed with place().
Everything follows ground(x, y); nothing is put in a traffic lane or inside
a building.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- constants (metres) ------------------------------------------------------
PATH_W = 1.15          # front path width
PATH_DZ = 0.24         # height of the path surface above the terrain: the ground
                       # module drapes grass on an 8 m grid whose chords bulge
                       # through lower surfaces in dips; .24 keeps the path on
                       # top (paths never touch lanes/other buildings, so the
                       # >.2 m point checks stay clean)
APRON_W = 3.2          # gravel yard in front of the garages
BAND_W = 2.6           # paved / concrete forecourt band along a wall
MAX_ROAD_DIST = 30.0   # no path from a wall further than this from its street
                       # (villa gardens here are 10-25 m deep: a path crosses them)
MIN_ROAD_DIST = 3.0    # wall closer than this: no room for a path
CLOTH_H = 1.72         # clothesline wire height
CLOTH_HALF = 1.9       # half distance between the two posts
KIOSK = (-1930.0, -138.0)   # TP transformer kiosk by the garage colony


# ---- helpers (duplicated in c-2_07.py on purpose: the two cell modules must
#      stay standalone) ---------------------------------------------------------
def _near(cell):
    return shapely.box(*cell_box(cell).bounds).buffer(30)


def _lane_union(cell):
    """Same traffic-lane geometry the checker uses: road line +/- (width/2 - .1)."""
    near = _near(cell)
    ls = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else shapely.Point(1e7, 1e7)


def _buildings_near(cell):
    near = _near(cell)
    return [b.poly() for b in D.buildings if b.poly().intersects(near)]


def _street_lines(cell):
    """[(LineString, street key, width)] for every road reaching into this cell.
    The street key is the OSM name, or the road kind for unnamed service roads —
    the same convention the building edges use in their "road" field."""
    near = _near(cell)
    out = []
    for r in D.roads:
        ln = R.line(r)
        if not ln.intersects(near):
            continue
        key = (r.get("tags") or {}).get("name") or r.get("kind") or ""
        out.append((ln, key, r["width"]))
    return out


def _make_ok(cell, lane, blds, bx):
    x0, y0, x1, y1 = bx.bounds

    def ok(x, y, gap=0.0):
        if not (x0 - 1.5 + gap <= x <= x1 + 1.5 - gap and y0 - 1.5 + gap <= y <= y1 + 1.5 - gap):
            return False
        p = Point(x, y)
        if lane.contains(p):
            return False
        for b in blds:
            if b.buffer(-.25).contains(p):
                return False
        return True
    return ok


def _edge_frame(b, e):
    """(midpoint, outward unit normal, along unit vector) of one building edge."""
    ring = np.asarray(b["ring"], float)
    p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mid = (p0 + p1) / 2
    n = np.asarray(e["normal"], float)
    n = n / (np.linalg.norm(n) or 1)
    d = p1 - p0
    d = d / (np.linalg.norm(d) or 1)
    return mid, n, d


def _band_poly(mid, n, d, w0, w1, over=0.3):
    """A strip of ground hugging a wall: from w0 to w1 metres outward, slightly
    longer than the wall on both ends."""
    a, b = mid - d * over + n * w0, mid + d * over + n * w0
    c, e = mid + d * over + n * w1, mid - d * over + n * w1
    return Polygon([a, b, c, e])


def _path_ok(poly, blds, lane, skip=None):
    """A path polygon may touch nobody: no building (except its own), no lane,
    and it has to stay inside the cell box."""
    if not _in_box(poly):
        return False
    for b in blds:
        if b is skip:
            continue
        if poly.intersects(b.buffer(-.2)):
            return False
    if poly.intersects(lane):
        return False
    return True


def _front_path(m, b, own, e, streets, lod, wide=False):
    """Paved path from one wall of a house to the street it faces."""
    nm, dist = e.get("road"), e.get("road_dist")
    if not nm or dist is None or e["party"] >= .5 or e["len"] < 4:
        return
    if not (MIN_ROAD_DIST <= dist <= MAX_ROAD_DIST):
        return
    mid, n, d = _edge_frame(b, e)
    cand = [(ln.distance(Point(mid)), ln, w) for ln, k, w in streets if k == nm]
    if not cand:
        return
    _, ln, w = min(cand, key=lambda t: t[0])
    q = nearest_points(ln, Point(mid))[0]                  # nearest road point
    q = np.asarray(q.coords[0])
    v = q - mid
    L = np.linalg.norm(v)
    if L < 1e-6:
        return
    v /= L
    end = q - v * (w / 2 + .8)                             # stop at the kerb
    rg = rng(b["id"], e["i"], "path")
    start = mid + n * .6 + d * rg.uniform(-.8, .8)
    perp = np.array([-v[1], v[0]])
    elbow = start + (end - start) * rg.uniform(.4, .6) + perp * rg.uniform(-1.1, 1.1)
    pts = np.array([start, elbow, end])
    poly = LineString(pts).buffer(PATH_W / 2 + (.35 if wide else 0), cap_style=2, join_style=2)
    if not _path_ok(poly, _blds_cache, _lane_cache, skip=own):
        return False
    m.drape("paving" if not wide else "paving_slab", poly, dz=PATH_DZ, step=2 if lod == 0 else 4)
    return True


def _worn_path(m, b, own, e, streets, lod):
    """Gravel path from a garage / shed door to the street (wider than a footpath)."""
    nm, dist = e.get("road"), e.get("road_dist")
    if not nm or dist is None or e["party"] >= .5 or e["len"] < 3:
        return
    if not (2.0 <= dist <= 25):
        return
    mid, n, d = _edge_frame(b, e)
    cand = [(ln.distance(Point(mid)), ln, w) for ln, k, w in streets if k == nm]
    if not cand:
        return
    _, ln, w = min(cand, key=lambda t: t[0])
    q = nearest_points(ln, Point(mid))[0]
    q = np.asarray(q.coords[0])
    v = q - mid
    L = np.linalg.norm(v)
    if L < 1e-6:
        return
    v /= L
    end = q - v * (w / 2 + .7)
    rg = rng(b["id"], e["i"], "worn")
    start = mid + n * .5 + d * rg.uniform(-.5, .5)
    pts = np.array([start, (start + end) / 2 + np.array([-v[1], v[0]]) * rg.uniform(-.7, .7), end])
    poly = LineString(pts).buffer(.75, cap_style=2, join_style=2)
    if not _path_ok(poly, _blds_cache, _lane_cache, skip=own):
        return
    m.drape("gravel", poly, dz=.10, step=2 if lod == 0 else 4)


def _clothesline(m, b, e, ok):
    """Two posts and a sagging wire in the back yard, opposite the street edge."""
    ring = np.asarray(b["ring"], float)
    k = len(ring) - 1
    e2 = b["edges"][(e["i"] + k // 2) % k]
    if e2.get("party", 0) >= .5 or e2["len"] < 5:
        return
    mid, n, d = _edge_frame(b, e2)
    rg = rng(b["id"], e["i"], "line")
    c = mid + n * rg.uniform(3.5, 5.5)
    p1, p2 = c - d * CLOTH_HALF, c + d * CLOTH_HALF
    if not (ok(*p1) and ok(*p2) and ok(*c)):
        return
    z1, z2, zc = ground(*p1), ground(*p2), ground(*c)
    top = 1.7
    for p, z in ((p1, z1), (p2, z2)):
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + top)], .035, 5)
    sag = .14
    m.tube("metal_dark", [(p1[0], p1[1], z1 + top), (c[0], c[1], zc + top - sag),
                          (p2[0], p2[1], z2 + top)], .012, 4)


def _kiosk(m, x, y):
    """TP transformer kiosk: concrete box, flat roof slab, steel door."""
    gz = ground(x, y)
    m.box("concrete", (x, y, gz + 1.1), (2.2, 1.6, 2.2), color="#a3a79b")
    m.box("concrete_panel", (x, y, gz + 2.28), (2.5, 1.9, .16), color="#7c7e74")
    m.box("metal", (x, y - .82, gz + .95), (.9, .06, 1.9), color="#5d655c")


def _workyard(m, b, lod):
    """Gravel floor and a soil heap inside a construction site (the hoarding
    around it is drawn by the utility module).  Both stay below 20 cm so they
    lie on the ground like real site floors.  A site crossing the cell border
    is clipped so no gravel spills into the next cell."""
    box = shapely.box(*_bx_cache.bounds)
    poly = b.poly().intersection(box)
    if poly.is_empty or poly.area < 5:
        return
    m.drape("gravel", poly, dz=.06, step=2 if lod == 0 else 4)
    c = np.asarray(poly.centroid.coords[0])
    heap = Point(c).buffer(2.3, resolution=8).intersection(box)
    if not heap.is_empty:
        m.drape("soil", heap, dz=.06, step=2 if lod == 0 else 4)


# ---- module state (per build call) -------------------------------------------
_blds_cache, _lane_cache, _bx_cache = [], [], None


def _in_box(poly):
    """True if the geometry stays inside the cell box (+-1 m slack, well within
    the +-2 m the checker tolerates) — paths / aprons must not spill into the
    neighbouring cell."""
    x0, y0, x1, y1 = _bx_cache.bounds
    minx, miny, maxx, maxy = poly.bounds
    return (minx >= x0 - 1.0 and maxx <= x1 + 1.0
            and miny >= y0 - 1.0 and maxy <= y1 + 1.0)


def build(cell, m, lod):
    global _blds_cache, _lane_cache, _bx_cache
    bx = cell_box(cell)
    _bx_cache = bx
    _blds_cache = _buildings_near(cell)
    _lane_cache = _lane_union(cell)
    ok = _make_ok(cell, _lane_cache, _blds_cache, bx)
    streets = _street_lines(cell)
    here = D.in_cell("buildings", cell)
    step = 2 if lod == 0 else 4

    # 1) front paths of the houses and blocks ---------------------------------
    for b in here:
        if b["kind"] in ("shed", "garage", "garages", "roof", "carport", "commercial"):
            continue
        free = [e for e in b["edges"] if e.get("road") and e.get("road_dist") is not None
                and e["party"] < .5 and MIN_ROAD_DIST <= e["road_dist"] <= MAX_ROAD_DIST]
        if not free:
            continue
        free.sort(key=lambda e: e["road_dist"])          # nearest street first
        wide = b["kind"] in ("school", "apartments", "office") or b["area"] > 400
        for e in free:                                   # first wall whose path fits
            if _front_path(m, b, b.poly(), e, streets, lod, wide=wide):
                break

    # 2) garage colonies: gravel yard + worn path to Dragoman ------------------
    for b in here:
        if b["id"] not in ("w174906510", "m1807519861"):
            continue
        for e in b["edges"]:
            if e["party"] >= .5 or not e.get("road") or e["len"] < 3:
                continue
            mid, n, d = _edge_frame(b, e)
            poly = _band_poly(mid, n, d, .2, APRON_W)
            if _in_box(poly) and not poly.intersects(_lane_cache):
                m.drape("gravel", poly, dz=.10, step=step)
            _worn_path(m, b, b.poly(), e, streets, lod)
            break

    # 3) industrial shed, retail pavilion and car wash: hard aprons ------------
    for b in here:
        if b["kind"] not in ("industrial", "commercial") and b["id"] != "w397712726":
            continue
        for e in b["edges"]:
            dist = e.get("road_dist")
            if e["party"] >= .5 or dist is None or not (2.0 <= dist <= 20) or e["len"] < 3:
                continue
            mid, n, d = _edge_frame(b, e)
            apron = APRON_W if b["kind"] == "industrial" else BAND_W
            poly = _band_poly(mid, n, d, .2, apron)
            if _in_box(poly) and not poly.intersects(_lane_cache):
                mat = "gravel" if b["kind"] == "industrial" else \
                      "concrete" if b["id"] == "w397712726" else "paving"
                m.drape(mat, poly, dz=.10, step=step)
            if b["id"] == "w174906512":                     # retail pavilion door path
                _worn_path(m, b, b.poly(), e, streets, lod)
            break

    # 4) construction sites: gravel workyards ----------------------------------
    for b in here:
        if b["kind"].startswith("construc") or "construction" in str(b.get("tags", {})):
            _workyard(m, b, lod)

    # 5) clotheslines behind the old houses ------------------------------------
    if lod == 0:
        n_lines = 0
        for b in here:
            if n_lines >= 3:
                break
            if b["kind"] not in ("house", "yes") or b["area"] > 300 or b["levels"] > 2:
                continue
            free = [e for e in b["edges"] if e.get("road") and e.get("road_dist") is not None
                    and e["party"] < .5 and MIN_ROAD_DIST <= e["road_dist"] <= MAX_ROAD_DIST]
            if not free:
                continue
            if rng(b["id"], "cloth").random() > .5:
                continue
            _clothesline(m, b, min(free, key=lambda e: e["road_dist"]), ok)
            n_lines += 1

    # 6) TP transformer kiosk by the garages -----------------------------------
    if ok(*KIOSK, gap=.5):
        _kiosk(m, *KIOSK)


def place(cell):
    """Benches on the Lyublya pavement, bike racks, cars in the garage yard,
    site containers by the two construction sites."""
    out = []
    CAR = ("punto", "hatch", "compact", "logan", "saloon", "wagon", "suzuki", "merc")

    def z(x, y, pave=False):
        return ground(x, y) + (.13 if pave else .05)

    # benches: one on the Lyublya pavement in front of the shops, one at the
    # Dragoman corner, one a little south on the west pavement
    out.append(("furniture/bench_iron", -1849.0, -146.0, z(-1849, -146, True), 180.0, 1.0))
    out.append(("furniture/bench_iron", -1846.0, -128.0, z(-1846, -128), 40.0, 1.0))
    out.append(("furniture/bench_iron", -1856.0, -138.0, z(-1856, -138), 320.0, 1.0))
    # bike racks: shops and the Dragoman corner
    out.append(("furniture/bike_rack", -1848.0, -147.0, z(-1848, -147, True), 90.0, 1.0))
    out.append(("furniture/bike_rack", -1845.0, -127.0, z(-1845, -127), 0.0, 1.0))
    # cars parked nose-in toward the garage colony wall (y=-143.5). The row
    # stays >=8 m south of where the vehicles module auto-parks along the road
    # and >=5 m from the trees, so no car ends up inside another.
    for i, x in enumerate((-1921.0, -1918.0, -1915.0, -1912.0)):
        out.append(("vehicles/" + CAR[i % len(CAR)], x, -140.5, z(x, -140.5), 270.0, 1.0))
    # skip containers at the two construction sites (outside the hoardings)
    out.append(("furniture/container", -1824.0, -50.0, z(-1824, -50) + .02, 20.0, 1.0))
    out.append(("furniture/container", -1932.0, -30.0, z(-1932, -30) + .02, -70.0, 1.0))
    return out