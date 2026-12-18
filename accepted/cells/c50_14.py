"""c50_14 — the Park & Fly car park (rows of canopy roofs over the gravel aisles)
and the tail of the village along the service road: small gardens, clothes lines,
communal bins. Everything here is worn ground and yard clutter, no new buildings.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c50_14"

# ---- heights above the terrain (metres). The grass sheet sits at .06 and the
# yard patches at .035-.045, so worn dirt has to stand a little above both.
WORN_DZ = .09
POLE_H = 2.2                         # clothes-line pole
WIRE_Z = 2.05
FABRICS = ("#9a8f85", "#7d8a92", "#a5907c")   # sun-faded sheets on the line
SOIL = None                          # soil texture has its own colour


def _box(cell):
    return SBox(*D.cells[cell]["bounds"])


def _blob(cx, cy, rx, ry, ang, rr, n=9):
    """Soft noisy ellipse, the shape of a worn patch."""
    a0 = rr.uniform(0, 2 * math.pi)
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = 1 + rr.random() * .5 - .25
        x, y = rx * rad * math.cos(a), ry * rad * math.sin(a)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def _track(cell, pts, w):
    """A worn rut along a polyline."""
    g = LineString(pts).buffer(w / 2, cap_style=2)
    return g.intersection(_box(cell))


def _wear(cell, m, polys, lod):
    """Drape worn-dirt patches, but only where the ground is not sealed:
    never on the parking sheet, the pavement or the carriageway."""
    S = surfaces(cell)
    ok = None
    for k in ("grass", "grass_dry", "wood", "bare", "yard", "soil", "gravel"):
        g = S.get(k)
        if g is None or g.is_empty: continue
        ok = g if ok is None else ok.union(g)
    if ok is None: return
    step = 4. if lod == 0 else 8.
    for p in polys:
        if p.is_empty: continue
        q = p.intersection(_box(cell)).intersection(ok)
        if q.is_empty or q.area < .5: continue
        m.drape("soil", q, WORN_DZ, step)


def _clothesline(m, x, y, rot, rr):
    """Two poles and a taut wire with a faded sheet or two hanging on it."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y)
    for s in (-1.7, 1.7):
        px, py = x + s * ca, y + s * sa
        m.tube("metal_dark", [(px, py, z - .1), (px, py, z + POLE_H)], .035, 6)
    m.tube("metal_dark", [(x - 1.7 * ca, y - 1.7 * sa, z + WIRE_Z),
                          (x + 1.7 * ca, y + 1.7 * sa, z + WIRE_Z)], .008, 4)
    sheets = [(-rr.uniform(.5, 1.2), rr.uniform(.5, .8), rr.uniform(.7, 1.0))]
    if rr.random() < .6:
        sheets.append((rr.uniform(.3, 1.1), rr.uniform(.5, .8), rr.uniform(.6, .9)))
    for u, wdt, hgt in sheets:
        cx, cy = x + u * ca, y + u * sa
        nx, ny = -sa, ca
        col = FABRICS[int(rr.random() * len(FABRICS))]
        m.quad("fabric", (cx - wdt / 2 * ca - nx * .02, cy - wdt / 2 * sa - ny * .02, z + WIRE_Z - hgt),
               (cx + wdt / 2 * ca - nx * .02, cy + wdt / 2 * sa - ny * .02, z + WIRE_Z - hgt),
               (cx + wdt / 2 * ca - nx * .02, cy + wdt / 2 * sa - ny * .02, z + WIRE_Z - .03),
               (cx - wdt / 2 * ca - nx * .02, cy - wdt / 2 * sa - ny * .02, z + WIRE_Z - .03), color=col)


def build(cell, m, lod):
    rr = rng(cell, "wear")
    polys = []
    # worn aisles beside every canopy row: push 3.2 m out from the middle of
    # the two long sides of each roof
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "roof": continue
        ring = list(b.poly().exterior.coords)[:-1]
        n = len(ring)
        sides = sorted(((i, math.hypot(ring[(i + 1) % n][0] - ring[i][0], ring[(i + 1) % n][1] - ring[i][1])) for i in range(n)),
                       key=lambda t: -t[1])[:2]
        for i, L in sides:
            (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            dx, dy = x1 - x0, y1 - y0
            d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d, dx / d                      # one of the two normals
            cx, cy = b.poly().centroid.coords[0]
            if nx * (cx - mx) + ny * (cy - my) < 0: nx, ny = -nx, -ny
            cx, cy = mx + nx * 3.2, my + ny * 3.2
            polys.append(_track(cell, [(mx - dx / d * L * .3, my - dy / d * L * .3),
                                       (cx, cy),
                                       (mx + dx / d * L * .3, my + dy / d * L * .3)], rr.uniform(2.2, 3.4)))
    # worn apron where the lot meets the tangente at the gate
    polys.append(_blob(8325.5, 1283, 2.6, 1.8, .5, rr))
    # village: worn patches in front of the house doors, on the garden side
    for (hx, hy) in ((8228, 1268), (8208, 1250), (8210, 1218), (8232, 1246)):
        polys.append(_blob(hx + rr.uniform(-1, 1), hy + rr.uniform(-1, 1), rr.uniform(2.0, 3.2), rr.uniform(1.2, 2.0),
                           rr.uniform(0, 3.14), rr))
    _wear(cell, m, polys, lod)
    if lod == 0:
        _clothesline(m, 8236, 1216, 20, rr)
        _clothesline(m, 8210, 1268, -15, rr)


def place(cell):
    g = ground
    # Park & Fly gate: what you read before the barrier
    yield "furniture/info_board", 8326, 1282, g(8326, 1282), -45, 1.0
    yield "furniture/bollard", 8324.6, 1283.2, g(8324.6, 1283.2), 0, 1.0
    yield "furniture/bollard", 8327.4, 1283.4, g(8327.4, 1283.4), 0, 1.0
    yield "furniture/container_green", 8281, 1352, g(8281, 1352), 90, 1.0
    # village bins and bags by the houses
    yield "furniture/bin_steel", 8232, 1240, g(8232, 1240), 10, 1.0
    yield "furniture/bin_steel", 8282, 1330, g(8282, 1330), 10, 1.0
    for (x, y) in ((8222, 1227), (8200, 1266), (8208, 1250), (8282, 1322)):
        yield "furniture/trashbag", x, y, g(x, y), 0, 1.0