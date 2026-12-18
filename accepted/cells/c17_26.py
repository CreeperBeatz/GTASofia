"""Cell c17_26 (bul. "Gen. Stoleto" / Banishora): worn paving in the courts of
bl.16 / bl.16A and in front of bl.19 by the bus stop, safety surfacing under the
two mapped playgrounds, and the OMV forecourt: a concrete pad with painted
pump islands under the canopy (the canopy ring counts as a building footprint,
so nothing tall may stand beneath it) plus a price totem by the shop."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, surfaces

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
SAND_Z = 0.10        # playground safety surfacing, a little above the grass

# already-laid surfaces my new paving must not sit on (no two faces in one plane)
KEEP = ("building", "carriageway", "tram_bed", "water", "steps", "cycleway",
        "pavement", "path_paved", "path_unpaved", "parking", "pitch",
        "playground", "flowerbed")

# worn ribbons through the courts: polyline, width, tint
PATHS = [
    # north of bl.16 / bl.16A: along the block face, stopping west of tower
    # w166928672 and short of the service lane w686207528
    ([(1648, 3636), (1660, 3641), (1676, 3643), (1690, 3644)], 2.2, "#c7c3b9"),
    # bl.19 pocket: from the bus stop (1715,3751) north past the playground,
    # ending at the foot of tower w166929856
    ([(1717, 3752.5), (1722.5, 3755.5), (1723.5, 3760), (1724, 3763)], 2.0, "#c9c5bb"),
]

# playground safety surfacing (mapped points, no surface under them yet)
SANDS = [
    ((1612, 3655, 1624, 3665), "#d8ccae"),    # (1618,3660), by the OMV shop
    ((1725, 3755, 1736, 3763), "#d5cbac"),    # (1729,3758), by bl.19
]

# OMV pump islands: centre, length along the drive (drive runs NE at ~53 deg)
PUMP_ISLANDS = [((1637.0, 3682.0), 5.5), ((1645.0, 3688.0), 5.5)]
PUMP_ROT = 53.0
PAD_Z = 0.13         # forecourt pad above terrain; the islands are painted on
                     # it, because the canopy ring counts as a building
                     # footprint for the checker (nothing over 0.2 m under it)
TOTEM = (1622.0, 3691.0)                        # price totem north of the shop
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


_surfaces = None


def _free(cell):
    """Cell ground where new paving may go: no existing surface, no building."""
    global _surfaces
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    g = sbox(x0, y0, x1, y1)
    sf = _surfaces = surfaces(cell)
    for k in KEEP:
        v = sf.get(k)
        if v is not None and not v.is_empty:
            g = g.difference(v)
    return g


def _ribbon(m, pts, w, tint, dz, step, r, patches, free):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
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
    # ---- OMV forecourt -------------------------------------------------------
    # The map carries only the canopy ring; the yard under and around it is
    # unmapped grass.  Lay a concrete pad over canopy + 2.5 m apron (soft
    # yard/grass may be paved over, mapped hard surfaces and other buildings
    # may not) and paint the islands on it: the canopy ring counts as a
    # building footprint for the checker, so nothing over 0.2 m may stand
    # beneath it -- pumps included.
    cpoly = shapely.Polygon(next(b for b in D.buildings if b["id"] == "w493515808")["ring"])
    apron = cpoly.buffer(2.5)
    hard = shapely.union_all([v for v in (_surfaces.get(k) for k in KEEP if k != "building")
                              if v is not None and not v.is_empty])
    others = shapely.union_all([shapely.Polygon(b["ring"]) for b in D.buildings
                                if b["id"] != "w493515808" and shapely.Polygon(b["ring"]).intersects(apron)])
    m.drape("concrete", apron.difference(hard).difference(others).union(cpoly), PAD_Z, 4, "#a9a59d")
    for _ in range(6):                                   # worn pours on the pad
        p = apron.representative_point()
        for _ in range(8):
            q = shapely.Point(r.uniform(apron.bounds[0], apron.bounds[2]),
                              r.uniform(apron.bounds[1], apron.bounds[3]))
            if apron.contains(q):
                p = q
                break
        s = r.uniform(0.9, 1.8)                          # irregular quads, as in
        a = r.uniform(0, math.pi)                        # _ribbon, not circles
        ca, sa = math.cos(a), math.sin(a)
        quad = shapely.Polygon([(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
                                for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))])
        poly = quad.intersection(apron)
        if not poly.is_empty and poly.area > 0.5:
            m.drape("concrete", poly, PAD_Z + 0.02, 2, r.choice(PATCH_DARK))
    for (cx, cy), L in PUMP_ISLANDS:
        gz = ground(cx, cy)
        m.box("concrete", (cx, cy, gz + PAD_Z + 0.008), (L - 0.6, 1.0, 0.012), PUMP_ROT,
              "#d8b13c", bottom=False)                   # painted island stripe
    tx, ty = TOTEM
    gz = ground(tx, ty)
    m.box("metal_dark", (tx, ty, gz + 1.5), (0.16, 0.16, 3.0), 0, "#4c4842")   # pole
    m.box("flat", (tx, ty, gz + 2.7), (1.3, 0.2, 0.9), 0, "#a63a2e")           # price board
    m.box("flat", (tx, ty, gz + 3.18), (1.4, 0.26, 0.06), 0, "#e8e4da")        # cap


def place(cell):
    r = rng(cell, "place")
    for n, x, y, z, rot in (
        ("furniture/bench_iron", 1668.0, 3644.8, 0.13, 255),   # bl.16 court, facing the block
        ("furniture/bench", 1684.0, 3646.8, 0.13, 265),        # bl.16A court
        ("furniture/bin_steel", 1700.0, 3650.5, 0.13, 20),     # court path corner
        ("furniture/bike_rack", 1719.5, 3754.5, 0.0, 90),      # bl.19, by the bus stop
        ("furniture/bin_steel", 1738.0, 3761.0, 0.0, 90),      # bl.19 path
        ("furniture/bench", 1740.0, 3757.5, 0.0, 270),         # facing the playground
        ("furniture/bench", 1611.0, 3660.0, 0.0, 0),           # west of the playground
    ):
        yield n, x, y, ground(x, y) + z, rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()