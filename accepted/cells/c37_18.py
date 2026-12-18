"""c37_18 - the residential grid south of the Ботевградско шосе viaduct: 1-4 floor houses
of 1930-2000, Юндола / Кадин връх / Георги Пеячевич / Добромирка / Гълъбец. Detail: worn
gravel desire-lines from the street doors into the courtyards, a gravel apron by the
garage co-op, a clothes line between two houses, and a few unmapped benches on the
pavements (the map has none in this cell)."""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c37_18"
GRAVEL_TINT = "#b3ada0"       # a cool dark tint: reads as a worn dirt shortcut, not fresh gravel

# houses that get a desire-line to their front door: id, path length (m)
PATHS = (("w247040671", 4.0), ("w247040670", 4.0), ("w247040337", 4.0),
         ("w247016176", 5.0), ("w247035283", 4.5), ("w247035282", 4.5),
         ("w247037533", 4.0), ("w247014331", 4.0), ("w247022677", 4.0))

# benches: x, y (checked to stand on pavement at run time)
BENCHES = ((5727.0, 2062.0), (5762.0, 2060.0), (5690.0, 2030.0))


# ---------------------------------------------------------------- helpers (copied, standalone)
def road_wall(b):
    """The outward edge that faces the nearest street: (midpoint, outward normal, length)."""
    ring = b["ring"]
    free = [e for e in b["edges"] if e["party"] < .5] or b["edges"]
    e = min(free, key=lambda e: e.get("road_dist", 99))
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), tuple(e["normal"]), e["len"]


def desire_path(m, b, length=4.5, width=1.3, dz=.10):
    """A worn gravel strip from the wall out towards the street."""
    (mx, my), (nx, ny), L = road_wall(b)
    px, py = -ny, nx
    poly = Polygon([(mx + px * width / 2 + nx * .8, my + py * width / 2 + ny * .8),
                    (mx - px * width / 2 + nx * .8, my - py * width / 2 + ny * .8),
                    (mx - px * width / 2 + nx * length, my - py * width / 2 + ny * length),
                    (mx + px * width / 2 + nx * length, my + py * width / 2 + ny * length)])
    g = poly.intersection(cell_box(b["cell"]))
    sf = surfaces(b["cell"])
    for cl in ("carriageway", "tram_bed", "water", "parking"):      # never on the road itself
        if sf.get(cl) is not None: g = g.difference(sf[cl])
    if g.is_empty or g.area < 1.0: return
    m.drape("gravel", g, dz, 4, GRAVEL_TINT)


def clothesline(m, p, q, h=2.0):
    """Two steel poles and two sagging wires between them."""
    for (x, y) in (p, q):
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + h)], .035, sides=5)
    for off in (.35, .75):
        a = (p[0], p[1], ground(*p) + h - off)
        b = (q[0], q[1], ground(*q) + h - off)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - .05)
        m.tube("metal_dark", [a, mid, b], .012, sides=4)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    by = D.by_id
    sf = surfaces(cell)

    # worn desire-lines in front of the houses
    for bid, length in PATHS:
        b = by.get(bid)
        if b is not None: desire_path(m, b, length)

    # gravel apron in front of the garage co-op (w301691113)
    b = by.get("w301691113")
    if b is not None:
        (mx, my), (nx, ny), L = road_wall(b)
        px, py = -ny, nx
        poly = Polygon([(mx + px * (L / 2 + 2) + nx * .8, my + py * (L / 2 + 2) + ny * .8),
                        (mx - px * (L / 2 + 2) + nx * .8, my - py * (L / 2 + 2) + ny * .8),
                        (mx - px * (L / 2 + 2) + nx * 6.0, my - py * (L / 2 + 2) + ny * 6.0),
                        (mx + px * (L / 2 + 2) + nx * 6.0, my + py * (L / 2 + 2) + ny * 6.0)])
        g = poly.intersection(cell_box(cell))
        for c in ("building", "carriageway", "pavement", "path_paved"):
            if sf.get(c) is not None: g = g.difference(sf[c])
        g = g.simplify(.15)
        if not g.is_empty and g.area > 4: m.drape("gravel", g, .10, 6, GRAVEL_TINT)

    # clothes line in the courtyard pocket between the houses
    clothesline(m, (5695.5, 2071.0), (5703.0, 2070.5))


def place(cell):
    sf = surfaces(cell)
    for x, y in BENCHES:
        # only where a pavement really is; never in a lane
        z = None
        for c, g in sf.items():
            if g is not None and not g.is_empty and c in ("pavement", "path_paved") and g.contains(Point(x, y)):
                z = ground(x, y) + .13; break
        if z is None or R.in_lane(x, y, .3): continue
        # face the road: away from the nearest building
        yield "furniture/bench_iron", x, y, z, _face_road(x, y), 1.0


def _face_road(x, y):
    """Bench opening towards the nearest road centreline."""
    best, ba = 1e9, 0.0
    for r in D.roads:
        if r.get("cell") != CELL: continue
        pts = r["pts"]
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dy * dy
            if L2 < 1e-9: continue
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / L2))
            qx, qy = a[0] + dx * t, a[1] + dy * t
            d = math.hypot(qx - x, qy - y)
            if d < best: best, ba = d, math.degrees(math.atan2(qy - y, qx - x))
    return ba