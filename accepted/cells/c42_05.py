"""c42_05: back-of-campus yard: surface car park for the institutes, a sports centre hall,
small warehouses, two tennis courts and a football pitch on the recreation ground.
Hand details: desire lines from the doors, a gravel yard lane past the offices, park lighting
and bins at the car park, benches on the recreation ground."""
import math
from shapely.geometry import LineString, Point
import shapely
from ks import D, ground, surfaces
import ks.roads as R

CELL = "c42_05"
HARD = ("pavement", "path_paved", "carriageway", "parking", "building", "cut", "steps",
        "cycleway", "tram_bed", "water", "pitch", "playground")


def _uni(sf, keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _hard(sf):
    g = _uni(sf, HARD)
    shapely.prepare(g)
    return g


def _z(sf, x, y):
    return ground(x, y) + (0.13 if _uni(sf, ("pavement", "path_paved")).contains(Point(x, y)) else 0.0)


def _path(m, hard, pts, w, mat, dz):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    if hard is not None and not hard.is_empty:
        g = g.difference(hard)
    if g.is_empty:
        return
    m.drape(mat, g, dz, 2.0)


def _ent_pts(cell):
    """(id, door point, outward normal, tangent) of every building entrance."""
    out = []
    for b in D.in_cell("buildings", cell):
        E = {e["i"]: e for e in b.get("edges") or []}
        for e in b.get("entrances") or []:
            i = e["edge"]; ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q) or 1.0
            t = min(1.0, max(0.0, e.get("at", L / 2) / L))
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            n = E.get(i, {}).get("normal") or [0, 0]
            out.append((b["id"], (x, y), (n[0], n[1]), ((q[0] - p[0]) / L, (q[1] - p[1]) / L)))
    return out


def _footways(cell):
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("footway", "corridor", "steps"):
            ls.append(LineString([p[:2] for p in r["pts"]]))
    return ls


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    hard = _hard(sf)
    # ---- yard lane past the one-storey offices and warehouses
    for pts in (
        [(6618, -424), (6628, -429), (6645, -428), (6662, -425), (6680, -424)],
        [(6626, -441), (6634, -452), (6638, -462), (6642, -470)],
        [(6661, -560), (6661, -575), (6661, -585)],
    ):
        _path(m, hard, pts, 2.2, "gravel", 0.08)
    # ---- desire lines from every door to the nearest footway
    fw = _footways(cell)
    for bid, (x, y), _n, _t in _ent_pts(cell):
        best, bp = 1e9, None
        for l in fw:
            d = l.distance(Point(x, y))
            if d < best:
                best, bp = d, l.interpolate(l.project(Point(x, y)))
        if bp is not None and 7.0 < best < 70.0:
            _path(m, hard, [(x, y), (bp.x, bp.y)], 1.5, "gravel", 0.08)


def _edge_spot(b, off, minlen=8.0):
    """Midpoint of the longest building edge >= minlen that has room `off` m
    outside it, as (x, y, rot); None when no edge qualifies."""
    ring = b["ring"]
    n = len(ring)
    best = None
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        if L < minlen:
            continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
        bx, by = mx + nx * off, my + ny * off
        if best is None or L > best[0]:
            best = (L, bx, by, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    return best


def place(cell):
    sf = surfaces(cell)
    bld = sf.get("building")
    road = _uni(sf, ("carriageway", "parking", "tram_bed"))
    if bld is not None and not bld.is_empty:
        shapely.prepare(bld)
    if not road.is_empty:
        shapely.prepare(road)
    free = lambda x, y: ((bld is None or bld.is_empty) or not bld.contains(Point(x, y))) and \
                        (road.is_empty or not road.contains(Point(x, y))) and \
                        not R.in_lane(x, y, 0.4)
    out = []
    # car park: a park lamp at each end of every aisle, set back beside the
    # head on the apron, off the driving lane
    for r in D.in_cell("roads", CELL):
        if r["kind"] != "service" or (r.get("width") or 0) < 4.5:
            continue
        p, q = r["pts"][0], r["pts"][-1]
        L = math.dist(p, q) or 1.0
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = -uy, ux
        for e, o in ((p, -1.0), (q, 1.0)):
            for t in (4.5, -4.5):
                lx, ly = e[0] + ux * o * 4.0 + nx * t, e[1] + uy * o * 4.0 + ny * t
                if free(lx, ly):
                    out.append(("lights/lamp_park", lx, ly, ground(lx, ly), 0.0, 1.0))
                    break
    # bins at the yards of the warehouses and the sports hall
    for b in D.in_cell("buildings", CELL):
        spot = _edge_spot(b, 2.5)
        if spot:
            out.append(("furniture/bin_steel", spot[1], spot[2], ground(spot[1], spot[2]), 0.0, 1.0))
    # bike racks at the sports centre and the offices
    for bid in ("w225072901", "w306118577"):
        b = next((b for b in D.in_cell("buildings", CELL) if b["id"] == bid), None)
        if b is None:
            continue
        spot = _edge_spot(b, 3.0, 6.0)
        if spot and free(spot[1], spot[2]):
            out.append(("furniture/bike_rack", spot[1], spot[2], _z(sf, spot[1], spot[2]), spot[3], 1.0))
    # recreation ground: a table and benches under the trees
    for name, x, y, rot in (("furniture/picnic_table", 6702, -408, 20), ("furniture/bench", 6698, -410, 20),
                            ("furniture/bench", 6705, -411, 200)):
        if free(x, y):
            out.append((name, x, y, _z(sf, x, y), rot, 1.0))
    return out