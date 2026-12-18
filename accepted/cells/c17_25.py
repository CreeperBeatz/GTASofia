"""Cell c17_25 (Banishora, the tower quarter): worn paving through the courts of
the 16-storey blocks (bl.19/20/21 side), sand insets on the paved west court
under the two mapped playgrounds, a path along bl.21 to the old paving, clothes
lines in the courts of the small houses on Ohrid street, and a bin by the
T-market corner.  Nothing tall near a carriageway, nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, surfaces

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
SAND_Z = 0.15        # safety surfacing: the west court is mapped path_paved at
                     # 0.13, so the sand has to sit 2 cm above it to read

KEEP = ("building", "carriageway", "tram_bed", "water", "steps", "cycleway",
        "pavement", "path_paved", "path_unpaved", "parking", "pitch",
        "playground", "flowerbed")

# worn ribbons: polyline, width, tint
PATHS = [
    # court between bl.20 (w166929167) and bl.21 (w166928866): door -> bench cluster
    ([(1728, 3512), (1740, 3517), (1751, 3523), (1758, 3530)], 2.2, "#c7c3b9"),
    # on into bl.21's door
    ([(1741, 3534), (1750, 3541), (1759, 3546)], 1.8, "#c9c5bb"),
    # the west court is one mapped path_paved plaza: no worn ribbon needed there
    # south of bl.21 (w128816311), along its face to the old paving
    ([(1600, 3561), (1614, 3559), (1628, 3557), (1640, 3556)], 2.0, "#c7c3b9"),
    # bl.20 south face, between the parking and the block
    ([(1704, 3492), (1712, 3491.5), (1720, 3492)], 1.8, "#c9c5bb"),
]

SANDS = [
    ((1610.5, 3520.5, 1620.5, 3530.5), "#d8ccae"),  # playground point (1614,3525)
    ((1612, 3481, 1624, 3491), "#d5cbac"),        # playground point (1618,3486)
]

CLOTHESLINES = [
    ((1622.0, 3422.0), (1630.0, 3422.0)),         # court behind the Ohrid-street houses
    ((1606.0, 3424.0), (1614.0, 3424.0)),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _free(cell):
    """Cell ground where new paving may go: no existing surface, no building."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    g = sbox(x0, y0, x1, y1)
    sf = surfaces(cell)
    for k in KEEP:
        v = sf.get(k)
        if v is not None and not v.is_empty:
            g = g.difference(v)
    return g


def _ribbon(m, pts, w, tint, dz, step, r, patches, free):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty:
        return
    m.drape("paving_slab", g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("paving_slab", poly, dz + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, tint in PATHS:
        _ribbon(m, pts, w, tint, PAVE_Z, step, r, fine, free)
    for (x0, y0, x1, y1), tint in SANDS:
        m.drape("sand", sbox(x0, y0, x1, y1), SAND_Z, step, tint)
    if not fine:
        return
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, dz, rot in (
        ("furniture/bench_iron", 1653.0, 3534.0, 0.0, 90),    # by the gate (1656,3535)
        ("furniture/bin_steel", 1633.0, 3560.0, 0.0, 0),      # T-market corner
        ("furniture/bike_rack", 1703.5, 3490.5, 0.0, 0),      # bl.20 south, by the path
        ("furniture/bin_steel", 1622.5, 3494.5, 0.13, 30),    # west court path corner
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()