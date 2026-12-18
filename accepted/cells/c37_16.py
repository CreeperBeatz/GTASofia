"""Cell c37_16 (Poduyane, kvartал "Krasno Selo iztok"): the everyday layer the
map does not carry — two crossed paving paths and planted beds in the small
triangular park off Maragidik, worn gravel tracks between the blocks, the
profiled-steel fence around the construction plot (with its shed and gate),
clothes lines in the back yards, a small fenced garden with a tyre stack, two
transformer stations, and the bins by the garages.  Nothing tall goes into a
traffic lane or inside a building."""
import math

import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox

from ks import D, ground, rng, surfaces
from ks.mesh import Wall

PATH_DZ = 0.12         # worn track over yard/grass: clear of the 0.06 drapes
PAVE_DZ = 0.13         # park paving, same as the pavement
FENCE_H = 2.0          # construction fence height
PANEL_W = 2.6          # one profiled-steel sheet
POST_H = 2.1
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# the small park (leisure=park w245966273), triangle-ish quad
PARK = [(5672.22, 1733.29), (5678.85, 1748.45), (5658.31, 1757.36), (5651.68, 1742.19)]
# two paths crossing it, edge midpoint to edge midpoint
PARK_PATHS = [
    ([(5661.95, 1737.74), (5668.58, 1752.90)], 1.4),
    ([(5675.50, 1740.90), (5655.00, 1749.80)], 1.4),
]
# planted beds beside path 1: (cx, cy, rx, ry)
BEDS = [(5664.6, 1742.6, 1.7, 1.1), (5662.6, 1747.6, 1.5, 1.0)]

# construction plot (landuse=construction w1179997048)
CONSTR = [(5701.45, 1660.94), (5682.88, 1666.61), (5676.74, 1648.43),
          (5680.70, 1646.68), (5677.74, 1639.23), (5693.02, 1634.21)]
GATE_AT = (5685.4, 1636.7)          # gate gap on the south side

# worn tracks between the blocks (clipped against buildings / roads at build)
WORN = [
    ([(5612, 1642), (5616, 1662), (5622, 1686)], 1.5),   # P1 west courts
    ([(5726, 1672), (5734, 1671), (5743, 1672)], 1.5),   # P3 east of Ribaritsa
    ([(5700, 1617), (5706, 1618), (5712, 1619)], 1.8),   # P5 garage access
]

# clothes lines: (post a, post b, n posts, n cloths)
LINES = [
    ((5714.5, 1624.0), (5718.5, 1625.5), 2, 2),   # back yard by the garden
    ((5680.5, 1723.0), (5685.0, 1724.0), 2, 1),   # between the 70s blocks
    ((5627.0, 1668.0), (5631.0, 1670.0), 2, 2),   # west houses
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

# small fenced garden + tyre stack in the south-east pocket
GARDEN = (5710.0, 1618.8, 5714.2, 1621.6)
TYRES = (5716.2, 1621.2)

# transformer stations: (x, y, rot)
SUBS = [(5699.0, 1694.0, 200), (5651.0, 1747.0, 110)]

# extra furniture for place(): (name, x, y, rot)
PROPS = [
    ("furniture/bench_iron", 5668.5, 1743.8, 66),     # park, facing path 2
    ("furniture/bench", 5661.5, 1739.6, -25),         # park, facing path 1
    ("furniture/bin_steel", 5672.6, 1735.6, 0),       # park SE corner
    ("furniture/bollard", 5655.4, 1754.6, 0),         # park NW corner
    ("furniture/bench", 5686.8, 1682.8, -40),         # by the street tree
    ("furniture/bin_steel", 5706.0, 1620.0, 90),      # garage row
    ("furniture/bin_steel", 5717.6, 1646.2, 90),      # construction site
    ("furniture/container", 5718.5, 1644.5, 15),      # construction waste
    ("trees/shrub", 5660.0, 1748.5, 0),               # park planting
    ("trees/shrub", 5671.0, 1738.0, 0),               # park planting
]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads and parking."""
    p = Point(x, y).buffer(rad)
    for k in ("building", "carriageway", "pavement", "parking", "water"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p):
            return False
    return True


def _ellipse(cx, cy, rx, ry, n=16):
    return Polygon([(cx + rx * math.cos(2 * math.pi * i / n),
                     cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)])


def _worn(m, sf, pts, w, dz, step, tint):
    """A worn track: ribbon clipped to what is actually open ground."""
    line = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    ground_cover = None
    for k in ("yard", "grass", "bare"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            ground_cover = g if ground_cover is None else shapely.union(ground_cover, g)
    worn = line.intersection(ground_cover) if ground_cover is not None else line
    if worn.is_empty or worn.area < 3:
        return
    m.drape("gravel", worn, dz, step, tint)


def _clothesline(m, a, b, n, n_cloth, r):
    """Wooden posts + sagging wire + a couple of hanging cloths."""
    (xa, ya), (xb, yb) = a, b
    if not (_clear_of(_SF, xa, ya, .3) and _clear_of(_SF, xb, yb, .3)):
        return
    ts = [i / (n - 1) for i in range(n)] if n > 1 else [0.0, 1.0]
    posts = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in ts]
    for x, y in posts:
        z = ground(x, y)
        m.tube("wood", [(x, y, z), (x, y, z + WIRE_Z + .18)], .045, 6, "#8a7458")
    dx, dy = xb - xa, yb - ya
    L = math.hypot(dx, dy) or 1e-9
    nx, ny = -dy / L, dx / L                     # unit normal, cloth hangs to this side
    for i in range(len(posts) - 1):
        x0, y0 = posts[i]; x1, y1 = posts[i + 1]
        z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
        zm = (z0 + z1) / 2 - SAG
        m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
               WIRE_R, 4, "#5c5f63", caps=False)
    for j in range(n_cloth):
        t0 = 0.18 + 0.5 * j / max(1, n_cloth - 1) if n_cloth > 1 else 0.3
        t1 = t0 + 0.22
        p0 = (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0)
        p1 = (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
        zw = (ground(*p0) + ground(*p1)) / 2 + WIRE_Z - SAG * .6
        col = FABRIC[int(r.random() * len(FABRIC))]
        for sgn in (1, -1):                      # two shallow planes: visible both sides
            m.quad("fabric",
                   (p0[0], p0[1], zw), (p1[0], p1[1], zw),
                   (p1[0] + nx * .06 * sgn, p1[1] + ny * .06 * sgn, zw - .85),
                   (p0[0] + nx * .06 * sgn, p0[1] + ny * .06 * sgn, zw - .85),
                   color=col)


def _fence(m, site, cut, gate):
    """Profiled-steel construction fence around the plot, minus buildings and
    roads, with a gate gap.  Sheets alternate slightly in/out for the corrugation."""
    inner = site.buffer(-0.8, join_style=2).boundary
    keep = inner.difference(cut)
    lines = list(keep.geoms) if keep.geom_type.startswith("Multi") else [keep]
    gx, gy = gate
    alt = 0
    for ln in lines:
        pts = list(ln.coords)
        if len(pts) < 2:
            continue
        # subdivide into panels
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            nPan = max(1, int(round(seg / PANEL_W)))
            for k in range(nPan):
                p = (a[0] + (b[0] - a[0]) * k / nPan, a[1] + (b[1] - a[1]) * k / nPan)
                q = (a[0] + (b[0] - a[0]) * (k + 1) / nPan, a[1] + (b[1] - a[1]) * (k + 1) / nPan)
                pl = math.hypot(q[0] - p[0], q[1] - p[1])
                if pl < 1.0:
                    continue
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                is_gate = math.hypot(mx - gx, my - gy) < 1.6
                z0 = ground(mx, my) - .05
                w = Wall(p, q, z0, z0 + FENCE_H)
                if is_gate:
                    m.panel("metal", w, 0, 0, pl, FENCE_H - .1, n=-.02, color="#8a949c")
                    m.tube("metal_dark", [w.at(0, FENCE_H - .12, 0), w.at(pl, FENCE_H - .12, 0)],
                           .03, 5, "#4c5157", caps=False)
                else:
                    off = .035 if alt % 2 else -.035
                    alt += 1
                    tint = "#66788a" if (alt // 2) % 3 else "#5d6e7e"
                    m.panel("metal", w, 0, 0, pl, FENCE_H, n=off, color=tint)
                    m.block("metal_dark", w, 0, FENCE_H - .07, pl, .07, off - .015, off + .03, color="#4c5157")
                    m.block("metal_dark", w, 0, 0, pl, .06, off - .015, off + .03, color="#454a50")
                    m.tube("metal_dark", [w.at(0, -.1), w.at(0, POST_H)], .05, 6, "#43484e")
    # heavy gate posts straddling the gap, along the south edge direction
    for s in (-1.35, 1.35):
        px, py = gx + s * .951, gy + s * -.312
        m.tube("metal_dark", [(px, py, ground(px, py) - .1), (px, py, ground(px, py) + POST_H + .15)],
               .07, 6, "#43484e")


def _substation(m, x, y, rot):
    z = ground(x, y)
    m.box("concrete", (x, y, z + .12), (3.6, 2.5, .24), rot=rot, color="#9b968c")
    m.box("metal_dark", (x, y, z + .24 + 1.3), (3.2, 2.1, 2.6), rot=rot, color="#767c82")
    a = math.radians(rot)
    fx = x + (0 * math.cos(a) - -1.08 * math.sin(a))
    fy = y + (0 * math.sin(a) + -1.08 * math.cos(a))
    m.box("metal", (fx, fy, z + .24 + .95), (1.0, .07, 1.9), rot=rot, color="#676d73")
    m.box("metal", (x, y, z + .24 + 2.66), (3.3, 2.2, .12), rot=rot, color="#5f656b")
    # two dark vent grilles high on the back side
    a2 = a + math.pi
    for s in (-.7, .7):
        vx = x + (s * math.cos(a2) - -1.08 * math.sin(a2))
        vy = y + (s * math.sin(a2) + -1.08 * math.cos(a2))
        m.box("metal_dark", (vx, vy, z + .24 + 2.1), (.9, .06, .5), rot=rot, color="#3f4449")
    # small pedestal cabinet on the front corner
    cx = x + (1.9 * math.cos(a) - -1.5 * math.sin(a))
    cy = y + (1.9 * math.sin(a) + -1.5 * math.cos(a))
    m.box("concrete", (cx, cy, z + .08), (.9, .7, .16), rot=rot, color="#9b968c")
    m.box("metal", (cx, cy, z + .16 + .55), (.8, .6, 1.1), rot=rot, color="#7d8288")


def _garden(m, r):
    x0, y0, x1, y1 = GARDEN
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rect = SBox(x0, y0, x1, y1)
    if any(shapely.intersects(_SF[k], rect) for k in ("building", "carriageway", "pavement")
           if _SF.get(k) is not None and not _SF[k].is_empty):
        return
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    zs = [ground(*p) for p in ring]
    ztop = max(zs) + .09
    m.polygon("soil", ring, ztop, color="#7d6a50")
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        m.box("wood", (mx, my, ztop + .22), (L, .05, .45), rot=ang, color="#9a8265", bottom=False)
    nrow = 3
    for i in range(nrow):
        yy = y0 + (i + .5) * (y1 - y0) / nrow
        m.box("grass", (cx, yy, ztop + .2), (x1 - x0 - 1.0, .45, .38),
              color=("#e8ecd8", "#f2f0dc")[int(r.random() * 2)], bottom=False)


def _tyre_stack(m, x, y):
    z = ground(x, y)
    prof = [(.30, 0), (.37, .05), (.37, .15), (.30, .20), (.37, .25), (.37, .35), (.30, .40), (.24, .43)]
    m.revolve("rubber", prof, (x, y, z), sides=12, color="#2c2c2e")


_SF = {}


def build(cell, m, lod):
    global _SF
    sf = surfaces(cell)
    _SF = sf
    r = rng(cell, "c37_16")
    fine = lod == 0
    step = 4 if fine else 16

    # ---- park: crossed paving paths + planted beds
    park = Polygon(PARK)
    for pts, w in PARK_PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(park)
        if not g.is_empty:
            m.drape("paving_slab", g, PAVE_DZ, step, "#c7c3b9")
    if fine:
        for cx, cy, rx, ry in BEDS:
            m.drape("grass_dry", _ellipse(cx, cy, rx, ry), PAVE_DZ - .02, step, "#e0d4a0")

    # ---- worn tracks between the blocks
    for pts, w in WORN:
        _worn(m, sf, pts, w, PATH_DZ, step, "#b3a88f" if r.random() < .5 else "#a89d87")

    if not fine:
        return                                        # lod 1: paths only

    # ---- construction fence around the plot
    site = Polygon(CONSTR)
    cut = None
    for k, rad in (("building", 1.2), ("carriageway", 1.0), ("pavement", .6)):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        b = shapely.buffer(g, rad)
        cut = b if cut is None else shapely.union(cut, b)
    if cut is not None:
        _fence(m, site, cut, GATE_AT)

    # ---- clothes lines in the yards
    for (xa, ya), (xb, yb), n, nc in LINES:
        _clothesline(m, (xa, ya), (xb, yb), n, nc, r)

    # ---- garden, tyres, substations
    _garden(m, r)
    if _clear_of(_SF, *TYRES, .45):
        _tyre_stack(m, *TYRES)
    for x, y, rot in SUBS:
        if _clear_of(_SF, x, y, 2.0):
            _substation(m, x, y, rot)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y)
        if shapely.contains(Polygon(PARK), Point(x, y)):
            z += .13                                  # stands on the park paving
        yield name, x, y, z, rot, .95 + .1 * rng(cell, "p" + name).random()