"""c19_38 - bul. Рожен 2 East: the three tower entries get worn slab walks and aprons,
the OMV forecourt gets concrete pads and flat pump islands (tall dispensers may not stand
under the carport - the checker counts them as inside a building), the little park by
Рожен gets a gravel loop, two flowerbeds and furniture, and the playground a worn ring."""
import math
from shapely.geometry import Polygon
from ks import D, ground, rng

PAVE_Z = 0.13          # slab walks stand at the same height as the mapped pavements
UNPAVE_Z = 0.10        # worn gravel on grass (grass itself is at .06)
SLAB = ("#d6d2ca", "#c9c5bd", "#bfbab2", "#cfcac2", "#b7b3ab")
GRAVEL = ("#d9d5cd", "#c7c3bb", "#b6b2aa", "#e0dcd4")
SOIL = "#8a7a66"
CONC = "#a8a49c"


def _rect(cx, cy, lx, ly, ang=0.0):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return Polygon([(cx + u * c - v * s, cy + u * s + v * c)
                    for u, v in ((-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2))])


def _ent(bid, k=0):
    """Entrance k of a building: world point, outward normal, wall angle."""
    b = D.by_id[bid]; e = b["entrances"][k]; ring = b["ring"]
    p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
    L = math.dist(p, q) or 1.0; t = min(e["at"], L)
    x, y = p[0] + (q[0] - p[0]) * t / L, p[1] + (q[1] - p[1]) * t / L
    n = b["edges"][e["edge"]]["normal"]
    return (x, y), (n[0], n[1]), math.degrees(math.atan2(n[0], -n[1]))


def _walk(m, r, pts, w=2.0, dz=PAVE_Z):
    """Paved footpath: one tinted slab pour per straight segment."""
    for a, b in zip(pts, pts[1:]):
        m.ribbon("paving_slab", [a, b], w, lambda xs, ys: ground(xs, ys) + dz, color=r.choice(SLAB))


def _track(m, r, pts, w, dz=UNPAVE_Z):
    """Worn unpaved path."""
    for a, b in zip(pts, pts[1:]):
        m.ribbon("gravel", [a, b], w, lambda xs, ys: ground(xs, ys) + dz, color=r.choice(GRAVEL))


def _flowerbed(m, cx, cy, lx, ly, ang):
    """Soil patch with a low concrete curb and a few planted shrub clumps inside.
    The hedge material renders as loose shrub clumps: wrong as a continuous clipped
    edge, right as individual planted bushes."""
    m.drape("soil", _rect(cx, cy, lx, ly, ang), 0.10, 2.0, "#e6e4e0")
    z = ground(cx, cy)
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for u, v, sx, sy in ((0, ly / 2, lx, 0.3), (0, -ly / 2, lx, 0.3), (lx / 2, 0, 0.3, ly), (-lx / 2, 0, 0.3, ly)):
        m.box("concrete", (cx + u * c - v * s, cy + u * s + v * c, z + 0.16), (sx, sy, 0.32), rot=ang, color="#b5b1a9")
    rr = rng(cx, cy, "bed")
    for u, v in ((-0.85, -0.35), (0.8, 0.4), (0.1, -0.55)):      # inside the curb, no overlap
        w = rr.uniform(0.65, 0.95)
        m.box("hedge", (cx + u * c - v * s, cy + u * s + v * c, z + 0.30), (w, w, 0.55), rot=ang, color="#b8c49e")


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "a37")

    # ---- OMV: concrete forecourt under both canopies, flat pump islands
    for bid in ("w322355339", "w322355336"):
        m.drape("concrete", Polygon(D.by_id[bid]["ring"]), 0.03, 4.0, CONC)
    for x, y, ang in ((2091.6, 6126.8, -11.9), (2105.2, 6123.9, -11.9), (2094.3, 6157.4, -12.2)):
        z = ground(x, y)
        m.box("concrete", (x, y, z + 0.08), (5.6, 0.45, 0.16), rot=ang, color="#b2aea6")   # low, stays under 20 cm
        for u in (-1.5, 1.5):                                                               # pump position marks
            c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            m.box("concrete", (x + u * c, y + u * s, z + 0.165), (0.9, 0.9, 0.01), rot=ang, color="#8f8b83", bottom=False)

    # ---- tower entries: aprons at the door, worn slab walks between them
    ap = []
    for bid, k in (("w138156922", 0), ("w138156922", 1), ("w322355340", 0)):
        (x, y), n, ang = _ent(bid, k)
        cx, cy = x + n[0] * 2.3, y + n[1] * 2.3
        m.drape("paving_slab", _rect(cx, cy, 5.5, 3.6, ang), PAVE_Z, 4.0, r.choice(SLAB))
        ap.append((cx, cy))
    _walk(m, r, [ap[0], (2110.3, 6050.0), (2113.0, 6043.5)])                    # south tower -> car park aisle
    _walk(m, r, [ap[1], (2118.5, 6084.0), (2121.8, 6089.8), ap[2]])             # north tower door -> 20А door
    _walk(m, r, [ap[2], (2129.0, 6090.0), (2147.0, 6097.0), (2159.0, 6108.0), (2163.0, 6118.0)])   # on to the modern block

    # ---- the little park W of bul. Рожен: gravel loop, flowerbeds
    # (the loop closes inside the cell: the ribbon is 1.6 m wide, so the centreline
    #  stays at y <= 6200 - half of it would otherwise poke past the cell edge +2)
    _track(m, r, [(2163.0, 6176.0), (2190.0, 6175.5), (2190.5, 6200.0), (2162.5, 6200.5), (2163.0, 6176.0)], 1.6)
    _flowerbed(m, 2170.5, 6183.0, 3.4, 2.4, 8.0)
    _flowerbed(m, 2182.5, 6197.5, 3.4, 2.4, 8.0)

    # ---- playground: worn ring at the edge of the sand
    _track(m, r, [(2017.0, 6114.0), (2033.0, 6114.0), (2033.0, 6136.0), (2017.0, 6136.0), (2017.0, 6114.0)], 1.2)


def place(cell):
    g = ground
    out = [
        # park
        ("furniture/bench", 2167.0, 6186.5, g(2167.0, 6186.5) + 0.06, 170.0, 1.0),
        ("furniture/bench", 2186.5, 6198.0, g(2186.5, 6198.0) + 0.06, 350.0, 1.0),
        ("furniture/picnic_table", 2176.5, 6192.0, g(2176.5, 6192.0) + 0.06, 20.0, 1.0),
        ("furniture/bin_steel", 2164.5, 6177.5, g(2164.5, 6177.5) + 0.06, 0.0, 1.0),
        ("lights/lamp_park", 2165.5, 6179.5, g(2165.5, 6179.5) + 0.06, 135.0, 1.0),
        ("lights/lamp_park", 2188.5, 6196.5, g(2188.5, 6196.5) + 0.06, 315.0, 1.0),
        # tower entries
        ("furniture/bench_iron", 2108.0, 6057.0, g(2108.0, 6057.0) + 0.13, 115.0, 1.0),
        ("furniture/bin_steel", 2107.6, 6055.0, g(2107.6, 6055.0) + 0.06, 0.0, 1.0),
        ("furniture/bench_iron", 2119.5, 6093.3, g(2119.5, 6093.3) + 0.13, 300.0, 1.0),
        # playground
        ("furniture/bin_steel", 2015.8, 6139.0, g(2015.8, 6139.0) + 0.06, 0.0, 1.0),
    ]
    return out