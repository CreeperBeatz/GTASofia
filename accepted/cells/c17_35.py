"""c17_35 - Lev Tolsty blocks 40-54, towers 43/51, kindergarten DG-6, supermarket.

Worn footpaths from every staircase to the street, a low fence around the
kindergarten playground with a gate, bins by the slab entrances, a paved strip
and benches by the supermarket, benches under the trees on Bul. Budinzi side.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06, "path_unpaved": .02,
       "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PAVE = ("pavement", "path_paved", "cycleway")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(p):
            return k
    return None


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.0)


WORN_TINTS = ("#c9c2b2", "#c2bba9", "#cec7b6", "#bfb8a6", "#d0c9b8")


def entrance_paths(m, cell, sf, ids=None):
    r = rng(cell, "worn")
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    for b in D.in_cell("buildings", cell):
        if ids and b["id"] not in ids:
            continue
        E = {e["i"]: e for e in b["edges"]}
        for e in b["entrances"]:
            ed = E.get(e["edge"])
            if ed is None or ed.get("party", 0) > .5:
                continue
            ring = b["ring"]
            p0, p1 = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
            L = math.dist(p0, p1)
            if L < 1:
                continue
            ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            x, y = p0[0] + ux * e["at"], p0[1] + uy * e["at"]
            nx, ny = ed["normal"]
            pts = [(x, y)]
            d = 0.0
            while d < 42:
                d += 1.6
                lat = r.uniform(-.8, .8)
                px, py = x + nx * d - ny * lat, y + ny * d + nx * lat
                if not (bx0 - 1 < px < bx1 + 1 and by0 - 1 < py < by1 + 1):
                    break
                c = _cls(sf, px, py)
                if c in _BLOCK and c != "parking":
                    break
                pts.append((px, py))
                if c == "carriageway" or c in PAVE:
                    break
            if len(pts) < 3:
                continue
            g = LineString(pts).buffer(r.uniform(.65, .95), cap_style=1, join_style=1)
            if g.is_empty:
                continue
            g = g.intersection(cell_box(cell))
            if g.is_empty or g.area < 1:
                continue
            m.drape("gravel", g, .095, step=2, color=rng((cell, x, y), "wt").choice(WORN_TINTS))


def fence(m, pts, close=True, h=1.35):
    """Low yard fence: square posts, two tube rails, one flat bar per bay."""
    z = lambda x, y: float(ground(x, y)) + .06
    P = list(pts)
    if close:
        P = P + [P[0]]
    acc = 0.0
    prev = None
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = math.dist(a, b)
        if L < .05:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        za, zb = z(*a), z(*b)
        # post at the start (and every ~2.4 m)
        if prev is None or acc > 2.3:
            m.box("concrete", (a[0], a[1], za + h / 2), (.12, .12, h), rot=math.degrees(math.atan2(uy, ux)), color="#b8b4aa")
            acc = 0.0
        # rails
        for hh in (.45, h - .12):
            m.tube("metal", [(a[0], a[1], za + hh), (b[0], b[1], zb + hh)], .022, 4, "#6d7370")
        # one thin bar in the middle of the bay (reads as a fence at a distance)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        m.quad("metal", (mx - .02, my, z(mx, my) + .3), (mx + .02, my, z(mx, my) + .3),
               (mx + .02, my, z(mx, my) + h - .05), (mx - .02, my, z(mx, my) + h - .05), color="#7a807d")
        acc += L
        prev = b


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    entrance_paths(m, cell, sf)

    # ---- kindergarten playground fence (a 12 x 11 m yard by the west wing)
    r = rng(cell, "kg")
    ring = [(1740.5, 5408.5), (1752.5, 5407.0), (1754.0, 5420.5), (1747.5, 5421.5), (1740.0, 5419.5)]
    # gate: leave a gap on the east side (toward the building / yard path)
    fence(m, [ring[0], ring[1], (1753.2, 5412.0)])
    fence(m, [(1753.4, 5416.0)] + list(ring[2:]))
    # worn path from the gate north to the footway by the kindergarten
    pts = [(1754, 5414), (1758, 5420), (1763, 5428), (1768, 5436), (1772, 5443), (1775, 5450)]
    m.drape("gravel", LineString(pts).buffer(.8, cap_style=1), .095, step=2,
            color=r.choice(WORN_TINTS))

    # ---- paved strip and a couple of bins by the supermarket entrance
    g = Polygon([(1748, 5523), (1762, 5519), (1764, 5524), (1750, 5528)])
    m.drape("paving_slab", g, .13, step=2, color="#c4bfb4")

    # ---- bins by two of the slab entrances (no waste points are mapped here)
    for x, y, rot in ((1626, 5481, 20), (1672, 5560, 35), (1700, 5437, 10)):
        c = _cls(sf, x, y)
        if c and c not in _BLOCK:
            m.box("metal_dark", (x, y, _z(x, y, c) + .55), (1.1, 2.3, 1.1), rot=rot, color="#5d6266")
            m.box("metal_dark", (x, y, _z(x, y, c) + 1.13), (1.16, 2.36, .08), rot=rot, color="#4a4e52")


# benches: x, y, facing (deg), kind
BENCHES = [
    (1751, 5525, 200, "bench"),          # supermarket entrance, on the paved strip
    (1758, 5523, 200, "bench_iron"),
    (1740, 5424, 90, "bench"),           # kindergarten fence, outside
    (1735, 5554, 160, "bench"),          # by tower 43 / retail corner
    (1745, 5478, 250, "bench_iron"),     # tower 51, under the trees
    (1694, 5462, 90, "bench"),           # by the office on the footway
    (1620, 5502, 60, "bench"),           # between blk 53 and 52, on the path
]


def place(cell):
    sf = surfaces(cell)
    for x, y, rot, kind in BENCHES:
        c = _cls(sf, x, y)
        if c is None or c in _BLOCK:
            continue
        yield "furniture/" + kind, x, y, _z(x, y, c), rot + rng(x, y, "br").uniform(-5, 5), 1.0