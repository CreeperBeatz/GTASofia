"""c19_35 - the old village north of the tram line: pre-1945 houses, the kindergarten
on Александър Михов, the "Модна къща Агресия" tram stops and the park by гара София Север.

build(): clotheslines in the village yards (the generic modules leave them bare).
place(): benches and bins at the tram / bus stops and the shop, park benches and a
         picnic table, and the kindergarten playground (no leisure=playground is mapped,
         so the furniture module places nothing here).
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


# lines in the village yards: (x, y, angle deg). Ends must stand on free ground.
LINES = [(2061, 5521, 0), (2077, 5518, 0), (2066, 5540, 0), (2122, 5500, 0), (2074, 5527, 0)]

def build(cell, m, lod):
    _cls, ok, _z = _site(cell)
    r = rng(cell, "detail")
    for x, y, ang in LINES:
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        if all(ok(x + ca * 6 * t, y + sa * 6 * t) for t in (-.5, 0, .5)):
            _clothesline(m, x, y, ang, r)


def place(cell):
    """Stops, shop, park and the kindergarten playground, all on free ground."""
    cls, ok, z = _site(cell)
    r = rng(cell, "place")
    for nm, x, y, rot, sc in ITEMS:
        if not ok(x, y): continue
        rot += r.uniform(-5, 5)
        if RO.prop_blocks_lane("furniture/" + nm, x, y, rot, sc): continue
        yield "furniture/" + nm, x, y, z(x, y), rot, sc


ITEMS = [
    # tram stop "Модна къща Агресия" (2041,5486 / 2041,5467) and the unnamed one (2010,5507)
    ("bench_iron", 2035, 5490, 268, 1.0),
    ("bench_iron", 2034, 5457, 88, 1.0),
    ("bin_steel", 2038, 5489, 0, 1.0),
    ("bench", 2015, 5504, 300, 0.95),
    ("bin_steel", 2017, 5502, 0, 1.0),
    # tram stop "гара София Север" (2170,5483)
    ("bench_iron", 2172, 5488, 260, 1.0),
    ("bin_steel", 2167, 5487, 0, 1.0),
    # the shop on Александър Михов (w438211114)
    ("bench_iron", 2124, 5500, 200, 1.0),
    ("bin_steel", 2132, 5500, 0, 1.0),
    # park by the line (leisure=park, north of the tram)
    ("bench", 2100, 5496, 340, 1.0),
    ("bench_iron", 2120, 5495, 20, 1.0),
    ("bench", 2060, 5497, 120, 1.0),
    ("picnic_table", 2108, 5497, 30, 1.0),
    # kindergarten playground south of w166930828 (no playground mapped -> none placed)
    ("swing", 2030, 5525, 20, 0.85),
    ("slide", 2042, 5522, 200, 0.85),
    ("seesaw", 2036, 5514, 90, 0.8),
    ("spring_rider", 2021, 5529, 300, 0.8),
]