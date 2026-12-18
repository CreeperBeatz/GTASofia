"""c37_19 - the railway corner: two warehouse halls, a shed, one 9-fl tower and a lone
1967 house at the end of Сава Радулов. Detail: concrete aprons in front of the hall doors,
a worn gravel desire-line from the street to the house door, a clothes line in its yard,
one bench and a bin. Everything else (trees, lamps, rails) comes from the point data."""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c37_19"
CONC_COL = "#8f8c86"          # same concrete tint as the terrain module
GRAVEL_TINT = "#b3ada0"       # a cool dark tint: reads as a worn dirt shortcut, not fresh gravel


# ---------------------------------------------------------------- helpers (copied, standalone)
def road_wall(b):
    """The outward edge that faces the nearest street: (midpoint, outward normal, length)."""
    ring = b["ring"]
    free = [e for e in b["edges"] if e["party"] < .5] or b["edges"]
    e = min(free, key=lambda e: e.get("road_dist", 99))
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), tuple(e["normal"]), e["len"]


def strip(b, depth, widen=3.0, gap=.7):
    """A rectangle on the street side of the building: from gap to gap+depth out of the wall."""
    (mx, my), (nx, ny), L = road_wall(b)
    px, py = -ny, nx                                   # along the wall
    a0, a1 = L / 2 + widen, -L / 2 - widen
    p = lambda u, v: (mx + px * u + nx * v, my + py * u + ny * v)
    return Polygon([p(a0, gap), p(a1, gap), p(a1, gap + depth), p(a0, gap + depth)])


def desire_path(m, b, length=6.0, width=1.4, dz=.10):
    """A worn gravel path from the pavement edge towards the front door."""
    g = strip(b, length, widen=.1, gap=1.0)
    # narrow it to `width` around the wall midpoint
    (mx, my), (nx, ny), _ = road_wall(b)
    px, py = -ny, nx
    c = g.intersection(Polygon([(mx + px * 20 + nx * .5, my + py * 20 + ny * .5),
                                (mx - px * 20 + nx * .5, my - py * 20 + ny * .5),
                                (mx - px * 20 + nx * (length + 2), my - py * 20 + ny * (length + 2)),
                                (mx + px * 20 + nx * (length + 2), my + py * 20 + ny * (length + 2))]))
    g = c.intersection(cell_box(b["cell"]))
    sf = surfaces(b["cell"])
    for cl in ("carriageway", "tram_bed", "water", "parking"):      # never on the road itself
        if sf.get(cl) is not None: g = g.difference(sf[cl])
    if g.is_empty or g.area < 1.5: return
    m.drape("gravel", g, dz, 4, GRAVEL_TINT)


def tube_line(m, a, b, r=.012, sag=.05):
    """A thin wire from a to b (both (x, y, z)) with a small sag in the middle."""
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - sag)
    m.tube("metal_dark", [a, mid, b], r, sides=4)


def clothesline(m, p, q, h=2.0):
    """Two steel poles and two wires between them."""
    for (x, y) in (p, q):
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + h)], .035, sides=5)
    for off in (.35, .75):
        a = (p[0], p[1], ground(*p) + h - off)
        b = (q[0], q[1], ground(*q) + h - off)
        tube_line(m, a, b)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    r = rng(CELL, "detail")
    by = D.by_id

    # concrete aprons in front of the two railway warehouse halls
    for bid, depth in (("w303512946", 7.0), ("w303512944", 6.0), ("w303512942", 4.0)):
        b = by.get(bid)
        if b is None: continue
        g = strip(b, depth).intersection(cell_box(cell))
        # nothing on the road or under another building
        sf = surfaces(cell)
        for c in ("building", "carriageway", "pavement", "path_paved", "tram_bed"):
            if sf.get(c) is not None: g = g.difference(sf[c])
        g = g.simplify(.15)
        if g.is_empty or g.area < 4: continue
        m.drape("concrete", g, .10, 6, CONC_COL if r.random() < .5 else "#98948a")

    # worn path from the street to the door of the 1967 house
    b = by.get("w303512943")
    if b is not None: desire_path(m, b, length=7.5, width=1.6)

    # clothes line in the yard beside the house
    clothesline(m, (5753.5, 2364.0), (5759.5, 2365.5))


def place(cell):
    sf = surfaces(cell)
    # a bench and a bin on the yard side of the house
    for name, x, y in (("furniture/bench", 5749.0, 2365.0), ("furniture/bin_steel", 5751.0, 2362.5)):
        z = ground(x, y)
        for c, g in sf.items():
            if g is not None and not g.is_empty and c in ("pavement", "path_paved") and g.contains(Point(x, y)):
                z += .13; break
        yield name, x, y, z, 64.0 if name.endswith("bench") else 0.0, 1.0