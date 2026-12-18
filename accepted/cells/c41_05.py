"""c41_05: Bulgarian Academy of Sciences institute campus (Geological inst., Polymer inst.,
Institute of Microbiology, botanic greenhouses, warehouse rows along a service road).
Hand details the generic modules leave empty: worn desire lines across the lawns, a gravel
yard between the greenhouses, the cafe's outdoor seating, benches and bins by the entrances.
Standalone: nothing is imported from other cell files."""
import math
from shapely.geometry import LineString, Point
import shapely
from ks import D, ground, rng, surfaces
import ks.roads as R

CELL = "c41_05"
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
    """A worn strip: clipped so it never lies on an already paved surface (no flicker)."""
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
    # ---- greenhouse / warehouse yard: gravel between the rows (botanic garden side)
    for pts in (
        [(6486, -546), (6500, -543), (6516, -539), (6529, -538)],
        [(6494, -521), (6512, -520), (6531, -519)],
        [(6500, -543), (6502, -531), (6506, -520)],
        [(6556, -492), (6566, -488), (6576, -480), (6590, -470)],
    ):
        _path(m, hard, pts, 2.6, "gravel", 0.08)
    # ---- institute courtyards: desire lines from every door to the nearest footway
    fw = _footways(cell)
    for bid, (x, y), _n, _t in _ent_pts(cell):
        best, bp = 1e9, None
        for l in fw:
            d = l.distance(Point(x, y))
            if d < best:
                best, bp = d, l.interpolate(l.project(Point(x, y)))
        if bp is not None and 7.0 < best < 70.0:
            _path(m, hard, [(x, y), (bp.x, bp.y)], 1.5, "gravel", 0.08)
    # ---- the institute canteen's outdoor seating: a paved pad the data names
    for a in D.in_cell("areas", cell):
        if (a.get("tags") or {}).get("access") == "customers":
            g = shapely.Polygon(a["ring"])
            g = g.difference(hard) if not hard.is_empty else g
            m.drape("paving_slab", g, 0.13, 2.0)


def place(cell):
    sf = surfaces(cell)
    r = rng(CELL, "details")
    out = []
    bld = sf.get("building")
    road = _uni(sf, ("carriageway", "parking", "tram_bed"))
    shapely.prepare(bld) if bld is not None and not bld.is_empty else None
    shapely.prepare(road) if not road.is_empty else None
    free = lambda x, y: ((bld is None or bld.is_empty) or not bld.contains(Point(x, y))) and \
                        (road.is_empty or not road.contains(Point(x, y)))
    # the paved canteen terrace the data names (access = customers)
    pad = None
    for a in D.in_cell("areas", cell):
        if (a.get("tags") or {}).get("access") == "customers":
            pad = a["ring"]
    # benches and bins where people sit and queue: a few steps out from the
    # doors, but not on the terrace pad
    pc = (sum(p[0] for p in pad) / len(pad), sum(p[1] for p in pad) / len(pad)) if pad else None
    for bid, (x, y), (nx0, ny0), (tx, ty) in _ent_pts(cell):
        bx, by = x + nx0 * 3.2 + tx * 2.0, y + ny0 * 3.2 + ty * 2.0
        if pc is not None and math.dist((bx, by), pc) < 8.0:
            continue
        if free(bx, by):
            out.append(("furniture/bench", bx, by, _z(sf, bx, by), math.degrees(math.atan2(ny0, nx0)), 1.0))
            cx, cy = x + nx0 * 3.2 - tx * 2.0, y + ny0 * 3.2 - ty * 2.0
            if free(cx, cy):
                out.append(("furniture/bin_steel", cx, cy, _z(sf, cx, cy), 0.0, 1.0))
    # greenhouse yard: a bench at the path crossing
    out.append(("furniture/bench", 6506.0, -528.0, _z(sf, 6506.0, -528.0), 200.0, 1.0))
    # tables and benches on the paved part of the terrace pad, off the lane:
    # scan the pad on a grid and take the first spots 2.6 m apart
    if pad is not None:
        poly = shapely.Polygon(pad)
        pp = sf.get("path_paved")
        xs = [p[0] for p in pad]; ys = [p[1] for p in pad]
        picks = []
        gx = min(xs) + 0.4
        while gx < max(xs):
            gy = min(ys) + 0.4
            while gy < max(ys):
                pt = Point(gx, gy)
                if poly.contains(pt) and pp is not None and not pp.is_empty and pp.contains(pt) \
                        and free(gx, gy) and not R.in_lane(gx, gy, 0.4):
                    if all(math.dist((gx, gy), q) >= 2.6 for q in picks):
                        picks.append((gx, gy))
                    if len(picks) == 3:
                        break
                gy += 0.6
            if len(picks) == 3:
                break
            gx += 0.6
        if len(picks) >= 2:
            rot = math.degrees(math.atan2(picks[-1][1] - picks[0][1], picks[-1][0] - picks[0][0]))
            for i, (x, y) in enumerate(picks):
                name = "furniture/picnic_table" if i == 0 else "furniture/bench"
                out.append((name, x, y, _z(sf, x, y), rot, 1.0))
    # bike racks at the two biggest institutes, beside the doors
    for bid, (x, y), (nx0, ny0), (tx, ty) in _ent_pts(cell):
        if bid not in ("w166203568", "w219669932"):
            continue
        bx, by = x + nx0 * 4.5, y + ny0 * 4.5
        if free(bx, by):
            out.append(("furniture/bike_rack", bx, by, _z(sf, bx, by), math.degrees(math.atan2(ny0, nx0)), 1.0))
    return out