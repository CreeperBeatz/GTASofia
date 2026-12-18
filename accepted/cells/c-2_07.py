"""Streets and courtyards of c-2_07 — the villa estate of southern Ovcha kupel.

What you see here:
  * a narrow paved front path from every house wall to the street it faces
    (Dragoman, Boycho Ognyanov, Manyovo brdo, Rozhdestvo) — the lawns between
    house and pavement stay empty otherwise;
  * a paved band and a path for the school (w397708513) and the polyclinic
    (w397708505) at the end of the service road;
  * gravel aprons in front of the two garage sheds on Dragoman;
  * clotheslines (two posts + a sagging wire) in a few back yards;
  * a small TP transformer kiosk by the service road.
Benches, a bike rack and a picnic table near the school and on Manyovo brdo
are placed with place().  Everything follows ground(x, y); nothing is put in
a traffic lane or inside a building.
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
APRON_W = 2.4          # gravel apron in front of garages / industrial gates
BAND_W = 2.6           # paved band along school / clinic walls
MAX_ROAD_DIST = 30.0   # no path from a wall further than this from its street
                       # (villa gardens here are 10-25 m deep: a path crosses them)
MIN_ROAD_DIST = 3.0    # wall closer than this: no room for a path
CLOTH_H = 1.72         # clothesline wire height
CLOTH_HALF = 1.9       # half distance between the two posts
KIOSK = (-2157.0, -54.0)   # TP transformer kiosk, by the service road


# ---- helpers (duplicated in c-1_07.py on purpose: the two cell modules must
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


def _clothesline(m, b, e, ok, lod):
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
    sf = surfaces(cell)
    _blds_cache = _buildings_near(cell)
    _lane_cache = _lane_union(cell)
    ok = _make_ok(cell, _lane_cache, _blds_cache, bx)
    streets = _street_lines(cell)
    here = [b for b in D.in_cell("buildings", cell)]

    # 1) front paths of the houses and small blocks ---------------------------
    for b in here:
        if b["kind"] in ("shed", "garage", "garages", "roof", "carport"):
            continue
        free = [e for e in b["edges"] if e.get("road") and e.get("road_dist") is not None
                and e["party"] < .5 and MIN_ROAD_DIST <= e["road_dist"] <= MAX_ROAD_DIST]
        if not free:
            continue
        free.sort(key=lambda e: e["road_dist"])          # nearest street first
        wide = b["kind"] in ("school", "apartments") or b["area"] > 400
        for e in free:                                   # first wall whose path fits
            if _front_path(m, b, b.poly(), e, streets, lod, wide=wide):
                break

    # 2) school and polyclinic: paved band along the street-side walls --------
    for b in here:
        if b["kind"] not in ("school", "hospital"):
            continue
        for e in b["edges"]:
            if e["party"] >= .5 or e["len"] < 6:
                continue
            mid, n, d = _edge_frame(b, e)
            poly = _band_poly(mid, n, d, .25, BAND_W)
            if _in_box(poly) and not poly.intersects(_lane_cache):
                m.drape("paving_slab", poly, dz=.10, step=2 if lod == 0 else 4)

    # 3) gravel aprons in front of the garage sheds ---------------------------
    for b in here:
        if b["kind"] not in ("garage", "garages", "shed", "industrial", "commercial"):
            continue
        for e in b["edges"]:
            dist = e.get("road_dist")
            if e["party"] >= .5 or dist is None or not (2.0 <= dist <= 20) or e["len"] < 3:
                continue
            mid, n, d = _edge_frame(b, e)
            poly = _band_poly(mid, n, d, .2, APRON_W)
            if _in_box(poly) and not poly.intersects(_lane_cache):
                m.drape("gravel", poly, dz=.10, step=2 if lod == 0 else 4)
            break

    # 4) clotheslines in the villa back yards ---------------------------------
    if lod == 0:
        n_lines = 0
        for b in here:
            if n_lines >= 5:
                break
            if b["kind"] not in ("house", "yes") or b["area"] > 300 or b["levels"] > 2:
                continue
            free = [e for e in b["edges"] if e.get("road") and e.get("road_dist") is not None
                    and e["party"] < .5 and MIN_ROAD_DIST <= e["road_dist"] <= MAX_ROAD_DIST]
            if not free:
                continue
            if rng(b["id"], "cloth").random() > .55:
                continue
            _clothesline(m, b, min(free, key=lambda e: e["road_dist"]), ok, lod)
            n_lines += 1

    # 5) TP transformer kiosk by the service road -----------------------------
    if ok(*KIOSK, gap=.5):
        _kiosk(m, *KIOSK)


def place(cell):
    """Benches and a bike rack for the school yard, one bench on Manyovo brdo."""
    out = []
    for x, y, rot in ((-2097.0, -45.0, 270.0), (-2101.0, -50.0, 180.0), (-2148.0, -103.0, 320.0)):
        out.append(("furniture/bench_iron", x, y, ground(x, y) + .05, rot, 1.0))
    out.append(("furniture/bike_rack", -2095.0, -43.0, ground(-2095, -43) + .05, 0.0, 1.0))
    out.append(("furniture/picnic_table", -2094.0, -41.0, ground(-2094, -41) + .05, 25.0, 1.0))
    return out