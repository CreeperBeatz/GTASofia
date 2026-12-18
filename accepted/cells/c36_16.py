"""c36_16 - streets and courtyards of the Poduyane block between bul. Sitnyakovo,
ul. Oborishte, Zhivko Nikolov and Kutlovitsa.

What the generic modules leave empty here:
  - worn dirt paths across the courtyards (between the tram bed and the blocks),
  - the kindergarten "Vila Vilekula" wedge: a sand pit and a small slide,
  - clothes lines in the old houses' gardens on Zhivko Nikolov,
  - two transformer huts (TP), one by block 18, one in the north court,
  - the construction-site hoarding around the bare plot east of Zhivko Nikolov,
  - benches under the courtyard trees, a few fruit trees, bins, a bike rack.
Everything is checked against the surfaces / traffic lanes: nothing in a lane,
nothing inside a building, nothing floating (heights from ground()).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.6           # worn courtyard path
PATH_DZ = 0.075        # above terrain: over the yard's 0.06 patches
PATH_COL = "#a9bccd"   # cool grey-brown tint on the soil texture
CL_H = 2.1             # clothes-line pole
CL_SAG = 0.16
TP_W, TP_D, TP_H = 2.6, 1.9, 2.35      # transformer hut
HOARD_H = 2.0          # construction hoarding panels
POST_STEP = 2.0
BLOCK = ("building", "carriageway", "tram_bed", "parking", "water", "steps", "cut", "cycleway")
CELL = "c36_16"


def _sf():
    if not hasattr(_sf, "c"):
        _sf.c = surfaces(CELL)
    return _sf.c


def _cls(x, y):
    p = Point(x, y)
    for k, g in _sf().items():
        if g is not None and shapely.covers(g, p):
            return k
    return None


def _open(x, y, margin=0.7):
    """True where something may stand: not in a building / lane, and the ground
    around it (margin) is free too."""
    c = _cls(x, y)
    if c in BLOCK or c is None or R.in_lane(x, y):
        return False
    for dx, dy in ((margin, 0), (-margin, 0), (0, margin), (0, -margin)):
        if _cls(x + dx, y + dy) in BLOCK:
            return False
    return True


def _z(x, y):
    c = _cls(x, y)
    return float(ground(x, y)) + (0.13 if c in ("pavement", "path_paved") else 0.06)


def _clip(g):
    """Remove everything a path or a pit may not cross."""
    for k in ("building", "carriageway", "tram_bed", "parking", "water", "steps", "cut", "cycleway", "path_paved"):
        s = _sf().get(k)
        if s is not None and not s.is_empty:
            g = g.difference(s)
    return g


def _path(m, pts, w=PATH_W):
    """A worn path: the line buffered to w, clipped off the built / paved surfaces,
    draped on the terrain just above the yard patches."""
    g = _clip(LineString(pts).buffer(w / 2, cap_style=2, join_style=1))
    if g.is_empty:
        return
    m.drape("soil", g, PATH_DZ, 4.0, PATH_COL)


def _clothes_line(m, a, b, r, n_cloth=3):
    """Two wooden poles and two sagging lines with a few cloths on them."""
    a = np.array(a, float); b = np.array(b, float)
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.tube("wood", [(p[0], p[1], z), (p[0], p[1], z + CL_H)], 0.05, 6, "#8a6f52")
    for lv in (1.55, 1.85):
        pts = []
        for t in np.linspace(0, 1, 7):
            p = a + (b - a) * t
            pts.append((p[0], p[1], za + (zb - za) * t + lv - CL_SAG * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, 0.006, 4, "#b9b4aa")
    u = (b - a) / np.linalg.norm(b - a)
    for i in range(n_cloth):
        t = min(0.92, max(0.08, 0.2 + 0.6 * (i + 0.5) / n_cloth + r.uniform(-0.05, 0.05)))
        p = a + (b - a) * t
        top = za + (zb - za) * t + 1.85 - CL_SAG * math.sin(math.pi * t)
        w = r.uniform(0.5, 0.9); h = r.uniform(0.6, 1.0)
        col = r.choice(("#c8c2b4", "#aebac4", "#c4a898", "#9aa88f", "#d0c8b0"))
        side = np.array([-u[1], u[0]]) * w / 2
        m.quad("fabric", (p[0] + side[0], p[1] + side[1], top), (p[0] - side[0], p[1] - side[1], top),
               (p[0] - side[0] * 0.8, p[1] - side[1] * 0.8, top - h), (p[0] + side[0] * 0.8, p[1] + side[1] * 0.8, top - h), col)


def _tp(m, x, y, rot=0.0):
    """Transformer hut (TP): dusty concrete box, slab roof a bit over, dark door, warning sign."""
    z = float(ground(x, y)) + 0.06
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    m.prism("concrete", [P(-TP_W / 2, -TP_D / 2), P(TP_W / 2, -TP_D / 2), P(TP_W / 2, TP_D / 2), P(-TP_W / 2, TP_D / 2)],
            z, z + TP_H, color="#b0aca0")
    m.prism("concrete", [P(-TP_W / 2 - 0.12, -TP_D / 2 - 0.12), P(TP_W / 2 + 0.12, -TP_D / 2 - 0.12),
                         P(TP_W / 2 + 0.12, TP_D / 2 + 0.12), P(-TP_W / 2 - 0.12, TP_D / 2 + 0.12)],
            z + TP_H, z + TP_H + 0.1, color="#9d9a92")
    d0, d1 = P(-0.45, -TP_D / 2 - 0.02), P(0.45, -TP_D / 2 - 0.02)
    m.quad("metal_dark", (*d0, z + 0.05), (*d1, z + 0.05), (*d1, z + 1.9), (*d0, z + 1.9), "#565b58")
    w0, w1 = P(0.55, -TP_D / 2 - 0.02), P(0.85, -TP_D / 2 - 0.02)
    m.quad("sign", (*w0, z + 1.5), (*w1, z + 1.5), (*w1, z + 1.8), (*w0, z + 1.8), "#c8b23c")


def _hoarding(m, ring):
    """Construction site: galvanised hoarding panels on posts; gaps where a road runs."""
    for i in range(len(ring)):
        a = np.array(ring[i], float); b = np.array(ring[(i + 1) % len(ring)], float)
        L = np.linalg.norm(b - a)
        n = max(1, int(round(L / 2.5)))
        u = (b - a) / np.linalg.norm(b - a)
        for j in range(n):
            x, y = a + (b - a) * (j / n)
            # the panel is 2.42 m long: none of its corners may stand in a lane or on a road
            corners = [(x + u[0] * s * 1.3, y + u[1] * s * 1.3) for s in (-1, 0, 1)]
            if any(_cls(cx, cy) in ("carriageway", "tram_bed", "water") or R.in_lane(cx, cy, 1.6) for cx, cy in corners):
                continue                      # leave the road crossings open
            z = float(ground(x, y)) + 0.02
            u = (b - a) / np.linalg.norm(b - a)
            m.box("metal", (x, y, z + HOARD_H / 2), (2.42, 0.05, HOARD_H),
                  rot=math.degrees(math.atan2(u[1], u[0])), color="#8f9a9c")
            m.tube("metal_dark", [(x, y, z), (x, y, z + HOARD_H + 0.12)], 0.04, 6)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != CELL or lod > 0:
        return
    r = rng(CELL, "detail")

    # ---- worn paths between the blocks (the ones people actually take) ----
    _path(m, [(5404, 1694), (5409, 1699), (5413, 1701)])                       # pocket by Kaimakchalan 13
    _path(m, [(5438, 1690), (5443, 1700), (5446, 1710)])                       # east court of block 18
    _path(m, [(5410, 1758), (5420, 1772), (5428, 1786)], w=1.5)                # Oborishte 131 court
    _path(m, [(5476, 1692), (5484, 1689), (5492, 1687)])                       # tram stop -> Sitnyakovo 35
    _path(m, [(5503, 1714), (5508, 1723), (5509, 1726)])                       # Kutlovitsa 53 court
    _path(m, [(5534, 1689), (5540, 1693), (5544, 1698)], w=1.4)                # Zhivko Nikolov houses
    _path(m, [(5560, 1770), (5565, 1768), (5569, 1764)], w=1.4)                # north court by the TP

    # ---- kindergarten "Vila Vilekula": sand pit in the wedge ----
    sand = _clip(Point(5556.0, 1690.5).buffer(1.3, resolution=8))
    if not sand.is_empty:
        m.drape("sand", sand, 0.09, 2.0)

    # ---- clothes lines in the old houses' gardens ----
    for a, b, n in [((5540.0, 1696.0), (5545.0, 1698.5), 3), ((5571.0, 1690.0), (5577.0, 1687.5), 2)]:
        aa, bb = np.array(a, float), np.array(b, float)
        pts = [aa + (bb - aa) * t for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        if all(_open(p[0], p[1], 0.3) for p in pts):
            _clothes_line(m, a, b, r, n)

    # ---- transformer huts ----
    _tp(m, 5491.5, 1701.0, rot=115)
    _tp(m, 5563.0, 1761.0, rot=205)

    # ---- construction hoarding around the bare plot east of Zhivko Nikolov ----
    for a in D.in_cell("areas", cell):
        if a["kind"] == "landuse=construction":
            _hoarding(m, a["ring"])


# ---------------------------------------------------------------- props
def place(cell):
    if cell != CELL:
        return
    r = rng(CELL, "props")

    # benches under the courtyard trees, turned towards their path
    for x, y, rot in [(5412, 1702.5, 90), (5441, 1702.5, 20), (5508.5, 1756.5, 260),
                      (5516.5, 1770.0, 200), (5530.5, 1723.5, 120), (5420.5, 1774.0, 40)]:
        if _open(x, y):
            yield "furniture/bench_iron", x, y, _z(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()

    # a bin where people drop bags on their way past
    for x, y in [(5443.5, 1703.0), (5505.0, 1755.0)]:
        if _open(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0

    # kindergarten: a small slide in the wedge
    if _open(5556.5, 1690.0, 0.5):
        yield "furniture/slide", 5556.5, 1690.0, float(ground(5556.5, 1690.0)) + 0.06, 210, 0.82

    # fruit trees in the courts (a little apple between the houses is very Sofia)
    for x, y, sc in [(5544.0, 1699.0, 1.0), (5573.0, 1693.5, 1.1), (5436.0, 1694.0, 0.9)]:
        if _open(x, y, 1.2):
            yield "trees/fruit", x, y, float(ground(x, y)) + 0.06, r.uniform(0, 360), sc

    # bike rack by the tram stop, out of the way
    x, y = 5473.0, 1703.0
    if _open(x, y):
        yield "furniture/bike_rack", x, y, _z(x, y), 160, 1.0