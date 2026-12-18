"""c-1_06 - streets and courtyards of the villa quarter (Овча купел 4, south).

Small streets of 1950-80s houses, garage rows, two 1963/70 brick co-op blocks,
1998-2007 apartment blocks and two old industrial halls by Полски венец.
The generic modules lay roads, pavements, hedges and the buildings. This adds
what they leave empty:
  build()  - worn gravel paths from the street to the front doors of the
             apartment blocks, gravel aprons by the garage rows and the
             industrial halls (where the yard is bare dirt).
  place()  - a bench and a trash bag by each mapped bus stop on Любляна,
             containers and bags at the industrial yard, a bench under the
             trees by the Любляна 14 corner.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# apartment blocks whose front door deserves a worn path from the pavement
BLOCKS = ["w437363124", "w997190104", "w437363110", "w174775629", "w174775614",
          "w174775636", "w174775606", "w174775646", "w174775631", "w174775617",
          "w437363109", "w174775602", "w1307055876", "w174775632"]
# garage rows and industrial halls: wide gravel apron on the road side
APRONS = ["w437363077", "w437363116", "w167324299", "w167323950"]

BUS_STOPS = [(-1924.43, -242.48, 51.2), (-1979.88, -292.05, 51.7)]   # x, y, road_dir deg


def _free(sf, cb):
    """Ground that is neither building, road, pavement nor water: where a worn path may lie."""
    blocked = [sf.get(k) for k in ("building", "carriageway", "pavement", "path_paved", "water") if sf.get(k) is not None]
    if not blocked:
        return cb
    return cb.difference(shapely.union_all(blocked).buffer(.25))


def _front_edge(b):
    best = None
    for e in b.edges:
        rd = e.get("road_dist")
        if e.get("road") and rd is not None and (best is None or rd < best[1]):
            best = (e, rd)
    return best[0] if best else None


def _band(b, e, length, halfw, outward=True):
    """A strip from the middle of edge e towards the road, clipped later."""
    ring = b.ring
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    n = e["normal"]
    if outward:
        c = Polygon(ring).centroid
        if n[0] * (mx - c.x) + n[1] * (my - c.y) < 0:
            n = (-n[0], -n[1])
    return LineString([(mx + n[0] * .4, my + n[1] * .4), (mx + n[0] * length, my + n[1] * length)]).buffer(halfw, cap_style=2, quad_segs=1)


def _wear(m, free, g, dz, step=2.5):
    if g.is_empty:
        return
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    for p in parts:
        if p.area < 3:
            continue
        m.drape("gravel", p, dz, step)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "wear")
    cb = cell_box(cell)
    sf = surfaces(cell)
    free = _free(sf, cb)

    # worn paths from the pavement to the doors of the apartment blocks
    for i in BLOCKS:
        try:
            b = D.by_id[i]
        except KeyError:
            continue
        e = _front_edge(b)
        if e is None:
            continue
        band = _band(b, e, 9.0 + r.uniform(0, 5), .85)
        _wear(m, free, band.intersection(free), .035)

    # house driveways: every house close to a street gets a worn gate-to-road track
    for b in D.buildings:
        if b["cell"] != cell or b["id"] in BLOCKS:
            continue
        bb = D.by_id[b["id"]]
        if bb.levels > 3 or bb.area < 55:
            continue
        e = _front_edge(bb)
        if e is None or not (6 < e["road_dist"] < 17):
            continue
        band = _band(bb, e, e["road_dist"] + 4, .7)
        _wear(m, free, band.intersection(free), .03)

    # gravel aprons by the garage rows and the two industrial halls
    for i in APRONS:
        try:
            b = D.by_id[i]
        except KeyError:
            continue
        e = _front_edge(b)
        if e is None:
            continue
        band = _band(b, e, 14.0, 3.5)
        g = band.intersection(free)
        _wear(m, free, g, .025)
        if lod == 0 and r.random() < .7:                      # a couple of tyre ruts in the dust
            _wear(m, free, g.intersection(LineString([(b.centre[0] - 12, b.centre[1] - 6), (b.centre[0] + 12, b.centre[1] + 6)]).buffer(.5)), .03)


def place(cell):
    sf = surfaces(cell)
    pav = sf.get("pavement")

    def on_pav(x, y):
        return pav is not None and pav.covers(Point(x, y)) and not R.in_lane(x, y)

    # ---- bus stops on Любляна: bench for the elderly, one bin is already mapped
    for x, y, rd in BUS_STOPS:
        a = math.radians(rd + 90)
        for side in (1, -1):
            bx, by = x + math.cos(a) * 2.2 * side, y + math.sin(a) * 2.2 * side
            if on_pav(bx, by):
                yield "furniture/bench_iron", bx, by, float(ground(bx, by)) + .13, rd + 90 * side + 180, 1.0
                break

    # ---- industrial yard by the two halls: containers on the road side, bags beside them
    hall = Polygon(D.by_id["w167324299"].ring)
    for x, y in [(-1868.5, -398.0), (-1866.0, -395.5)]:
        if not R.in_lane(x, y) and Point(x, y).distance(hall) > 1.2:
            yield "furniture/container", x, y, float(ground(x, y)), 8.0, 1.0
    for x, y in [(-1870.0, -399.5), (-1864.5, -394.0)]:
        if not R.in_lane(x, y) and Point(x, y).distance(hall) > 1.0:
            yield "furniture/trashbag", x, y, float(ground(x, y)), 30.0, 1.0

    # ---- bench under the limes by Любляна 14, facing the street
    for x, y in [(-1951.0, -245.0), (-1948.5, -243.0)]:
        if on_pav(x, y):
            trees = [t for t in D.points.get("tree", []) if math.dist((t["x"], t["y"]), (x, y)) < 6]
            if trees:
                yield "furniture/bench", x, y, float(ground(x, y)) + .13, 231.0, 1.0
                break