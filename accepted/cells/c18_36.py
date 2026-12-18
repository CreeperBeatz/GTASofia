"""c18_36 - ж.к. Лев Толстой: six panel blocks around the school of Александър Михов.

build(): a flagpole on the schoolyard and clotheslines in the estate courtyards
         (the generic modules leave the yards bare).
place(): benches, bins, a bike rack at the school; benches, bins, containers and a
         small playground in the courtyard south of бл. 30.
Standalone: the site helpers below are copied, not imported (cell files stand alone).
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, surfaces, rng
from ks import roads as RO

# ---------------------------------------------------------------- site helpers
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _site(cell):
    """surface lookup: cls(x,y), ok(x,y) (free spot, out of lanes and buildings), z(x,y)."""
    sf = surfaces(cell)
    hb = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b["cell"] == cell and b.poly().intersects(shapely.box(*D.cells[cell]["bounds"]))]
                           or [Point(1e7, 1e7)])
    shapely.prepare(hb)

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt): return k
        return None

    def ok(x, y):
        pt = Point(x, y)
        if cls(x, y) in _BLOCK: return False
        if shapely.contains(hb, pt): return False
        return not RO.in_lane(x, y, .35)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)

    return cls, ok, z


# ---------------------------------------------------------------- courtyard details
CLOTH = ["#9a6a5e", "#6e7f8d", "#8d8577", "#a0564e", "#7d8a6a", "#b0a48e"]   # dusty laundry


def _clothesline(m, x, y, ang, r):
    """Two wooden posts, a sagging wire and a few pieces of laundry: 6 m long."""
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    L, H = 6.0, 2.1
    for t in (-.5, .5):
        px, py = x + ca * L * t, y + sa * L * t
        zg = float(ground(px, py))
        m.tube("wood", [(px, py, zg - .15), (px, py, zg + H)], .045, sides=6, color="#8a7a5e")
    zc = float(ground(x, y))
    pts = [(x + ca * L * (t - .5), y + sa * L * (t - .5), zc + H - .3 * math.sin(math.pi * t))
           for t in [i / 8 for i in range(9)]]
    m.tube("metal_dark", pts, .01, sides=4, caps=False, color="#5a5650")
    for i in range(r.randrange(2, 4)):
        t = .18 + .64 * (i + .5) / 3 + r.uniform(-.04, .04)
        px, py = x + ca * L * (t - .5), y + sa * L * (t - .5)
        pz = zc + H - .3 * math.sin(math.pi * t)
        w, h = r.uniform(.55, .8), r.uniform(.7, 1.0)
        m.box("fabric", (px, py, pz - h / 2 - .02), (w, .04, h), rot=ang + r.uniform(-6, 6),
              color=r.choice(CLOTH), bottom=False)


def _flagpole(m, x, y, h=9.0):
    """Steel pole with a finial and the limp tricolour at the school yard."""
    z0 = float(ground(x, y))
    m.tube("metal", [(x, y, z0 - .3), (x, y, z0 + h)], .06, sides=8, color="#b9bcbe")
    m.revolve("metal", [(0, 0), (.07, .04), (.09, .1), (.07, .16), (0, .2)], (x, y, z0 + h), sides=8, color="#b9bcbe")
    fw, fh = 1.5, .53                                    # flag: 3 horizontal strips, hanging
    for i, c in enumerate(("#e9e9e4", "#4a7d55", "#b0413a")):
        zz = z0 + h - .12 - (i + .5) * fh
        m.box("fabric", (x + .06 + fw / 2, y, zz), (fw, .03, fh - .02), color=c, bottom=False)


# lines in the courtyards: (x, y, angle deg). Both ends must stand on free ground.
LINES = [(1928, 5744, 0), (1948, 5746, 0), (1962, 5748, 0), (1920, 5742, 90)]

def build(cell, m, lod):
    _cls, ok, _z = _site(cell)
    r = rng(cell, "detail")
    _flagpole(m, 1950, 5610)                       # east side of the school yard
    for x, y, ang in LINES:
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        if all(ok(x + ca * 6 * t, y + sa * 6 * t) for t in (-.5, 0, .5)):
            _clothesline(m, x, y, ang, r)


def place(cell):
    """Benches / bins / containers / small playground, all on free ground."""
    cls, ok, z = _site(cell)
    r = rng(cell, "place")
    for nm, x, y, rot, sc in ITEMS:
        if not ok(x, y): continue
        rot += r.uniform(-5, 5)
        if RO.prop_blocks_lane("furniture/" + nm, x, y, rot, sc): continue
        yield "furniture/" + nm, x, y, z(x, y), rot, sc


ITEMS = [
    # school yard, east strip along w97471011 (the south yard lies in the next cell)
    ("bench_iron", 1947, 5620, 182, 1.0),
    ("bench_iron", 1947, 5635, 176, 1.0),
    ("bin_steel", 1949, 5645, 0, 1.0),
    ("bin_stone", 1948, 5628, 40, 1.0),
    ("bike_rack", 1951, 5655, 90, 1.0),
    ("bench", 1950, 5660, 95, 0.95),
    # estate courtyard south of бл. 30
    ("bench_iron", 1932, 5747, 95, 1.0),
    ("bench_iron", 1952, 5749, 268, 1.0),
    ("bin_steel", 1940, 5743, 0, 1.0),
    ("container", 1957, 5747, 4, 1.0),
    ("swing", 1944, 5740, 0, 0.85),
    ("slide", 1952, 5742, 180, 0.85),
]