"""c31_17 — Оборище / Проф. Асен Златаров / Marin Drinov, Oborishte Southeast.

Cell-local detail: worn gravel paths through the two block courtyards (south of
Оборище between the 1930s row and the Велико Търново houses; north of Оборище
between the 37-53 flats and the Marin Drinov row), two clotheslines and a
sandbox in the north courtyard, a slab forecourt at the west door of the
Franciscan church, and the café terraces of "Старата госпожа", "Pavilion 37",
"+това" and "33 Gastronauts" on the pavements. Props: benches, bins, the
data hydrant, a bike rack by the Златаров shops, shrubs at the yard corners.

Everything is standalone; buildings come from gen/arch."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng

# ---------------------------------------------------------------- helpers (standalone)
def _paths(m, cell, segs, mat="gravel", dz=.09, w=1.5):
    """Worn footpaths: buffers of polylines draped on the ground, cut where buildings stand."""
    cut = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for pts in segs:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).difference(cut)
        if g.is_empty:
            continue
        m.drape(mat, g, dz=dz, step=2)

def _area(m, cell, ring, mat="paving_slab", dz=.10):
    """A paved area (forecourt), cut where buildings stand."""
    cut = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    g = shapely.Polygon(ring).difference(cut)
    if g.is_empty:
        return
    m.drape(mat, g, dz=dz, step=2)

def _clothesline(m, p, q, h=2.05):
    """Two wooden posts and a sagging line with a few faded sheets of laundry."""
    r = rng(p, q, "line")
    za, zb = ground(*p), ground(*q)
    for (x, y), z in ((p, za), (q, zb)):
        m.tube("wood", [(x, y, z - .1), (x, y, z + h)], .045, 6, "#7a6a55")
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (za + zb) / 2 + h - .14)
    m.tube("metal", [(p[0], p[1], za + h), mid, (q[0], q[1], zb + h)], .012, 4, "#8f9294")
    for t, wd, ht, col in ((.28, .62, .80, "#c9c4b4"), (.62, .55, .95, "#aeb6ba"), (.47, .48, .66, "#c4a99a")):
        if r.random() < .25:
            continue
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        z = za + (zb - za) * t + h - .12
        dx, dy = (q[0] - p[0]) * .06, (q[1] - p[1]) * .06
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z - ht), (x - dx, y - dy, z - ht), col)

def _cafe_table(m, x, y, z, r=None, top="#e8e4da"):
    """Small round cafe table on the pavement: disc top, pipe stem, flat foot."""
    zt = z + .74
    n = 10
    ring = [(x + .37 * math.cos(2 * math.pi * i / n), y + .37 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.polygon("metal", ring, zt, color=top)
    m.polygon("metal", ring, zt - .03, color="#b9b5aa", up=False)
    for i in range(n):  # rim
        a, b = ring[i], ring[(i + 1) % n]
        m.quad("metal", (*a, zt), (*b, zt), (*b, zt - .03), (*a, zt - .03), "#b9b5aa")
    m.tube("metal_dark", [(x, y, z), (x, y, zt - .03)], .03, 6)
    m.tube("metal_dark", [(x - .22, y, z + .01), (x + .22, y, z + .01)], .02, 6)
    m.tube("metal_dark", [(x, y - .22, z + .01), (x, y + .22, z + .01)], .02, 6)

def _chair(m, x, y, z, rot, col="#7d8a8f"):
    """Plastic side chair facing +rot: seat, back, two side panels."""
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    def box(cx, cy, w, d, h, z0, c):
        pts = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, py = sx * w / 2, sy * d / 2
            pts.append((x + cx + px * ca - py * sa, y + cy + px * sa + py * ca))
        m.prism("plastic", pts, z0, z0 + h, color=c)
    box(0, 0, .40, .38, .04, z + .42, col)          # seat
    box(0, -.17, .40, .04, .42, z + .46, col)       # back
    box(-.17, 0, .04, .34, .42, z, col)             # legs
    box(.17, 0, .04, .34, .42, z, col)

def _sandbox(m, cell):
    """Wooden sandbox in the north courtyard: four boards, sand inside."""
    ring = [(4486, 1957), (4496, 1957.6), (4495, 1964.5), (4487, 1964)]
    zb = min(ground(*p) for p in ring)
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        L = math.dist(p, q); a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        pts = [((sx * L / 2) * math.cos(math.radians(a)) - (sy * .05) * math.sin(math.radians(a)) + cx,
                (sx * L / 2) * math.sin(math.radians(a)) + (sy * .05) * math.cos(math.radians(a)) + cy)
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m.prism("wood", pts, zb, zb + .30, color="#9a7d5a")
    m.polygon("sand", ring, lambda xs, ys: ground(xs, ys) + .12)

# ---------------------------------------------------------------- layout
COURT_A = [                                       # worn paths between the south Oborishte row and the Велико Търново houses
    [(4408, 1849), (4435, 1850), (4462, 1851), (4490, 1853), (4513, 1855), (4528, 1856)],
    [(4462, 1851), (4463, 1856), (4464, 1859)],   # link up to the Oborishte pavement
    [(4435, 1850), (4433, 1855), (4432, 1859)],
]
COURT_B = [                                       # paths in the courtyard north of Oborishte
    [(4420, 1946), (4445, 1943), (4462, 1947), (4480, 1951), (4491, 1957)],
    [(4462, 1947), (4461, 1952), (4462, 1956)],
    [(4445, 1943), (4452, 1948), (4460, 1952)],
]
COURT_B_L1 = [((4414, 1940), (4422, 1941))]       # clotheslines
COURT_B_L2 = [((4462, 1956), (4469, 1955))]
FORECOURT = [(4574, 1931.5), (4583, 1931.5), (4583, 1944), (4574, 1944)]   # slab paving west of the Franciscan church

TERRACES = [                                      # (x, y) on the pavement, chairs to east and west
    (4410.0, 1899.0), (4412.5, 1899.0),            # "Старата госпожа", north side
    (4408.0, 1913.8), (4412.0, 1913.8),            # "Pavilion 37", south side
    (4538.3, 1983.2), (4541.5, 1983.1),            # "+това", south side of Marin Drinov
    (4561.0, 1927.7),                              # "33 Gastronauts"
]

def build(cell, m, lod):
    if lod == 0:
        _paths(m, cell, COURT_A, mat="gravel", dz=.09, w=1.5)
        _paths(m, cell, COURT_B, mat="gravel", dz=.09, w=1.5)
        _area(m, cell, FORECOURT, mat="paving_slab", dz=.10)
        for p, q in COURT_B_L1 + COURT_B_L2:
            _clothesline(m, p, q)
        _sandbox(m, cell)
        r = rng(cell, "terraces")
        for x, y in TERRACES:
            z = ground(x, y) + .13                 # on the pavement
            _cafe_table(m, x, y, z, top=r.choice(["#e8e4da", "#dcd6c8", "#cfd4d2"]))
            for side, rot in ((-.8, 0), (.8, 180)):
                if r.random() < .85:
                    _chair(m, x + side, y, z, rot, col=r.choice(["#7d8a8f", "#8f8578", "#6f7d72"]))
    else:
        _paths(m, cell, COURT_A[:1] + COURT_B[:1], mat="gravel", dz=.09, w=1.5)

# ---------------------------------------------------------------- props
BENCHES = [                                       # x, y, rot
    (4513, 1855, 90), (4480, 1860, 270),           # court A
    (4465, 1952, 45), (4490, 1988, 270),           # court B, by Marin Drinov
    (4581.5, 1934, 0),                             # church forecourt, facing the door
]
BINS = [(4514, 1853), (4536, 1984), (4567, 1988), (4473.5, 1902.5)]
SHRUBS = [(4452, 1942), (4488, 1953), (4508, 1850), (4436, 1948), (4458, 1960),
          (4495, 1948), (4420, 1846), (4465, 1845), (4445, 1946), (4580, 1941)]

def place(cell):
    r = rng(cell, "detail")
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, ground(x, y) + .10, rot + r.uniform(-8, 8), 1.0
    for i, (x, y) in enumerate(BINS):
        yield "furniture/bin_steel", x, y, ground(x, y) + .10, 40. * i + 15, 1.0
    yield "furniture/hydrant", 4472.9, 1901.6, ground(4472.9, 1901.6) + .10, 205, 1.0
    yield "furniture/bike_rack", 4570, 1990, ground(4570, 1990) + .10, 90, 1.0
    for x, y in SHRUBS:
        yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), .8 + .4 * r.random()