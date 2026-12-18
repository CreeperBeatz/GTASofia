"""c43_05: the old stadium corner: covered stands and a sports hall by bul. Асен Йорданов,
a utility hall, a caretaker's house, car park and the river valley wood to the south.
Hand details: gravel paths along the stands and from the service road, benches and bins on
the spectator side, a bike rack at the sports hall."""
import math
from shapely.geometry import LineString, Point
import shapely
from ks import D, ground, rng, surfaces
import ks.roads as R

CELL = "c43_05"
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
    # ---- paths: along the stands, from the service road to the hall and the stands
    for pts in (
        [(6862, -441), (6897, -442), (6932, -438)],
        [(6813, -468), (6812, -452), (6812, -444)],
        [(6846, -540), (6862, -516), (6878, -492), (6890, -468), (6895, -448)],
        [(6947, -444), (6947, -452), (6945, -460)],
    ):
        _path(m, hard, pts, 2.0, "gravel", 0.08)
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


def place(cell):
    sf = surfaces(cell)
    r = rng(CELL, "details")
    bld = sf.get("building")
    road = _uni(sf, ("carriageway", "parking", "tram_bed"))
    if bld is not None and not bld.is_empty:
        shapely.prepare(bld)
    if not road.is_empty:
        shapely.prepare(road)
    free = lambda x, y: ((bld is None or bld.is_empty) or not bld.contains(Point(x, y))) and \
                        (road.is_empty or not road.contains(Point(x, y)))
    out = []
    # benches on the spectator side of the stands, facing the pitch side
    for bx, by in ((6878, -446), (6898, -447), (6918, -445)):
        if free(bx, by):
            out.append(("furniture/bench", bx, by, _z(sf, bx, by), 90.0, 1.0))
    # bins at the two entrances of the day
    for bx, by in ((6866, -444), (6930, -441)):
        if free(bx, by):
            out.append(("furniture/bin_steel", bx, by, ground(bx, by), 0.0, 1.0))
    # bike rack and a bench at the sports hall door
    for bid, (x, y), (nx0, ny0), (tx, ty) in _ent_pts(cell):
        bx, by = x + nx0 * 3.5, y + ny0 * 3.5
        if free(bx, by):
            out.append(("furniture/bike_rack", bx, by, _z(sf, bx, by), math.degrees(math.atan2(ny0, nx0)), 1.0))
    bx, by = 6816, -446
    if free(bx, by):
        out.append(("furniture/bench", bx, by, _z(sf, bx, by), 90.0, 1.0))
    return out