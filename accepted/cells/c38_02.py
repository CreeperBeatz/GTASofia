"""Cell c38_02: the Iztok parkside park, the Novachitsa canal, the hospital court
and the Kontrax garage at the north-east corner.
The park gets its life back: benches and steel bins snapped to the edges of the
gravel footways, a worn path crossing the hospital court, a light metal railing
along the canal bank that faces the park (skipped where a footway or the track
crosses the water), and a concrete apron with two parked vans at the garage."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- sizes (m) ---------------------------------------------------------------
PATH_DZ = 0.09          # worn gravel above the yard patches
FOOT_DZ = 0.06          # bench / bin feet on grass and yard
PAVE_DZ = 0.13          # ... and on pavement / path_paved
RAIL_OFF = 0.55         # railing stands this far inside the bank from the water
RAIL_H = 0.95           # top rail height
RAIL_POST = 2.4         # post spacing
APRON_DZ = 0.06         # concrete apron over the yard patches

WAY = [(5955, -1138), (5968, -1120), (5975, -1100)]     # worn path across the hospital court


def build(cell, m, lod):
    if lod > 1:
        return
    sf = surfaces(cell)
    step = 3.0 if lod == 0 else 6.0
    g = LineString(WAY).buffer(1.1, cap_style=2, join_style=2).intersection(cell_box(cell))
    if not g.is_empty:
        m.drape("gravel", g, PATH_DZ, step, "#b0a48f")
    # concrete apron around the Kontrax garage
    b = D.by_id.get("w208070928")
    if b:
        apr = Polygon(b["ring"]).buffer(2.2, join_style=2).intersection(cell_box(cell))
        if not apr.is_empty:
            m.drape("concrete", apr, APRON_DZ, step, "#a8a49a")
    if lod == 0:
        _railing(cell, m, sf)


# ---- the canal railing -----------------------------------------------------------------
def _bank_ys(w, x):
    """(south, north) water edge y at this x, or None"""
    hit = w.intersection(LineString([(x, -1250), (x, -950)]))
    if hit.is_empty:
        return None
    ys = [c[1] for g in getattr(hit, "geoms", [hit]) for c in (g.coords if g.geom_type != "Point" else [g.coords[0]])]
    return (min(ys), max(ys)) if ys else None


def _railing(cell, m, sf):
    w = sf.get("water")
    if w is None or w.is_empty:
        return
    park = next((a for a in D.in_cell("areas", cell) if a.get("kind") == "leisure=park"), None)
    pg = Polygon(park["ring"]) if park else None
    paths = sf.get("path_unpaved")
    # lines of every footway / track near the bank: no railing across a crossing
    near = [LineString([p[:2] for p in r["pts"]]) for r in D.in_cell("roads", cell)]
    seg, segs = [], []
    for x in range(5806, 5998, 2):
        bn0 = _bank_ys(w, x)
        if bn0 is not None and any(ln.distance(Point(x, (bn0[0] + bn0[1]) / 2)) < 9 for ln in near):
            if len(seg) > 1:
                segs.append(seg)
            seg = []
            continue
        bn = _bank_ys(w, x)
        if bn is None:
            continue
        y_s, y_n = bn
        north_park = _near(park and pg, paths, x, y_n)
        south_park = _near(park and pg, paths, x, y_s)
        side, y = (1, y_n + RAIL_OFF) if north_park >= south_park else (-1, y_s - RAIL_OFF)
        if max(north_park, south_park) > 14:
            continue                                        # neither bank is the park side here
        seg.append((x, y))
    if len(seg) > 1:
        segs.append(seg)
    for s in segs:
        pts = list(s)
        zs = [ground(x, y) for x, y in pts]
        top = [(x, y, z + RAIL_H) for (x, y), z in zip(pts, zs)]
        mid = [(x, y, z + RAIL_H * .55) for (x, y), z in zip(pts, zs)]
        m.tube("metal", top, 0.028, 4)
        m.tube("metal", mid, 0.024, 4)
        for i in range(0, len(pts), 2):
            x, y = pts[i]
            m.box("metal_dark", (x, y, float(ground(x, y)) + RAIL_H / 2), (0.07, 0.07, RAIL_H + 0.1))


def _near(pg, paths, x, y):
    """how far the park (or its footways) is from a bank point"""
    d = 1e9
    if pg is not None and not pg.is_empty:
        d = min(d, pg.distance(Point(x, y)))
    if paths is not None and not paths.is_empty:
        d = min(d, paths.distance(Point(x, y)))
    return d


# ---- things that stand ------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)
    pu = sf.get("path_unpaved")

    def z(x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, p):
                return float(ground(x, y)) + PAVE_DZ
        if pu is not None and shapely.covers(pu, p):
            return float(ground(x, y)) + 0.02
        return float(ground(x, y)) + FOOT_DZ

    def safe(x, y):
        if RO.in_lane(x, y, .25):
            q = RO.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                return None
            return q
        return (x, y)

    def on_path(x, y):
        """snap a candidate to the edge of the nearest gravel footway"""
        if pu is None or pu.is_empty:
            return (x, y)
        q = nearest_points(Point(x, y), pu)[1]
        return (q.x, q.y)

    out = []
    # park benches: snapped to the footway edges, facing across the path
    for x, y in ((5910, -1105), (5920, -1125), (5905, -1150), (5890, -1120),
                 (5930, -1034), (5870, -1032), (5960, -1031)):
        q = safe(*on_path(x, y))
        if q is None:
            continue
        rot = 20.0 if q[0] < 5912 else 200.0
        out.append(("furniture/bench", q[0], q[1], z(*q), rot, 1.0))
    # hospital court benches face the worn path
    for x, y, rot in ((5952, -1136, 300), (5960, -1132, 300)):
        q = safe(x, y)
        if q:
            out.append(("furniture/bench", q[0], q[1], z(*q), rot, 1.0))
    # steel bins: park entrance, both banks of the south footways, hospital court
    for x, y in ((5912, -1098), (5945, -1035), (5872, -1032), (5966, -1130)):
        q = safe(x, y)
        if q:
            out.append(("furniture/bin_steel", q[0], q[1], z(*q), rng(x, y, "bin").uniform(0, 360), 1.0))
    # two vans nose-in on the Kontrax apron
    for x, y, n in ((5952, -1021, "ducato"), (5962, -1021, "punto")):
        q = safe(x, y)
        if q:
            out.append((f"vehicles/{n}", q[0], q[1], float(ground(*q)) + 0.06, 0.0, 1.0))
    return out