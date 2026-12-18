"""Hand-made details for c37_12 (Geo Milev north, the sloped block between
Trudolyubie and Edison): worn dirt footpaths through the courtyards between
the brick rows and under the old tree lines on the slope, a gravel apron in
front of the garage rows, and a few benches / a bike rack where people
actually stand. Nothing here maps to an OSM record - that is the point:
the generic modules leave these yards bare.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL = "#b7a98e"
GRAVEL_TINT = "#c9c6bd"
PATH_W = 2.0


def _cellpoly(cell):
    return cell_box(cell)


def _buildings(cell):
    out = []
    for b in D.buildings:
        if b.get("cell") == cell:
            try: out.append(Polygon(b["ring"]))
            except Exception: pass
    return unary_union(out) if out else shapely.GeometryCollection()


def _free(poly, bld, cb):
    p = poly.intersection(cb)
    if p.is_empty or p.area < 2: return None
    if not bld.is_empty:
        p = p.difference(bld.buffer(.25))
        if p.is_empty or p.area < 2: return None
    c = p.representative_point()
    if R.in_lane(c.x, c.y, margin=.3): return None
    return p


def _path(pts, w, bld, cb, rr):
    line = LineString(pts)
    n = max(2, int(line.length / 6))
    pts2 = []
    for i in range(n + 1):
        x, y = line.interpolate(i / n, normalized=True).coords[0]
        if 0 < i < n: x += rr.uniform(-.6, .6); y += rr.uniform(-.6, .6)
        pts2.append((x, y))
    return _free(LineString(pts2).buffer(w / 2, cap_style=2, join_style=2), bld, cb)


def build(cell, m, lod):
    cb = _cellpoly(cell)
    bld = _buildings(cell)
    rr = rng(cell, "cell")
    b = D.by_id

    # ---- worn path under the old tree line on the slope (Hristo Masimov side) --
    # trees at (5669..5719, 840..848): people walk where the shade is
    g = _path([(5669.3, 841.7), (5686.4, 841.8), (5694.2, 840.8), (5712.9, 833.3), (5718.4, 840.7)],
              PATH_W, bld, cb, rr)
    if g is not None: m.drape("soil", g, .02, 4, SOIL)

    # ---- courtyard path between bl. 1 (panel) and the ХM 13 row to the south --
    try:
        p1 = Polygon(b["w166204822"]["ring"])
        lo = p1.bounds[0] + 4
        hi = p1.bounds[2] - 4
        gy = p1.bounds[1] - 5.5
        g = _path([(lo, gy), ((lo + hi) / 2, gy + 1.0), (hi, gy - .5)], PATH_W, bld, cb, rr)
        if g is not None: m.drape("soil", g, .02, 4, SOIL)
    except Exception:
        pass

    # ---- path from the bus stop up along the Geo Milev shops ------------------
    g = _path([(5656.0, 817.0), (5648.0, 820.0), (5638.0, 824.0), (5630.0, 828.0)], 1.8, bld, cb, rr)
    if g is not None: m.drape("soil", g, .02, 4, SOIL)

    # ---- gravel apron in front of the garage rows (5762..5782, 884..898) ------
    gar = []
    for gid in ("w945234432", "w945234433", "w306179036"):
        try: gar.append(Polygon(b[gid]["ring"]))
        except Exception: pass
    if gar:
        apron = unary_union(gar).buffer(3.5, quad_segs=6).difference(unary_union(gar))
        # keep only the southern half (doors face the yard, not the hill)
        gx0 = min(p.bounds[0] for p in gar); gx1 = max(p.bounds[2] for p in gar)
        gy0 = min(p.bounds[1] for p in gar)
        south = sbox(gx0 - 6, gy0 - 8, gx1 + 6, gy0 + 1)
        g = _free(apron.intersection(south), bld, cb)
        if g is not None: m.drape("gravel", g, .02, 4, GRAVEL_TINT)


def place(cell):
    """Benches under the slope trees, one by the bus stop, a bike rack at the post office."""
    cb = _cellpoly(cell)
    bld = _buildings(cell)
    sf = surfaces(cell)
    pav = unary_union([p for p in (sf.get("pavement"), sf.get("path_paved")) if p is not None and not p.is_empty]) \
        if any(sf.get(k) is not None for k in ("pavement", "path_paved")) else None

    def ok(x, y):
        if not (cb.bounds[0] + 1 <= x <= cb.bounds[2] - 1 and cb.bounds[1] + 1 <= y <= cb.bounds[3] - 1): return False
        if not bld.is_empty and bld.buffer(.3).contains(Point(x, y)): return False
        if R.in_lane(x, y, margin=.4): return False
        return True

    def zof(x, y):
        z = ground(x, y)
        if pav is not None and not pav.is_empty and pav.buffer(.2).contains(Point(x, y)): z += .13
        return z

    out = []
    # benches under the tree line, looking down the slope
    for (bx, by, rot) in ((5692.0, 843.6, 200), (5708.5, 836.5, 210), (5716.0, 843.5, 260),
                          (5699.0, 984.0, 350), (5723.0, 983.0, 10)):
        if not ok(bx, by): continue
        out.append(("furniture/bench_iron", bx, by, zof(bx, by), rot, 1.0))
    # bike rack on the pavement by the post office (Geo Milev 18)
    rx, ry = 5636.5, 806.5
    if ok(rx, ry) and pav is not None and not pav.is_empty and pav.buffer(.5).contains(Point(rx, ry)):
        out.append(("furniture/bike_rack", rx, ry, zof(rx, ry), 90, 1.0))
    # a flat bench near the bus stop shelter, facing the street
    sx, sy = 5658.5, 812.0
    if ok(sx, sy): out.append(("furniture/bench_flat", sx, sy, zof(sx, sy), 250, 1.0))
    return out