"""Street life of cell c31_15 (Krasno Selo, Sofia), 2024 data.

What this cell lacks and gets here:
  * a hard-standing gravel apron under the three garage rows between LDV and Mizia
    (they stand on grass in the base model), with a gravel track east to the
    existing paved path;
  * clothes lines in the back-yard strip between the LDV and Yantra rows -
    wooden poles, one wire, a couple of faded sheets;
  * benches, bins and bike racks on the south pavement of bul "Evlogi i Hristo
    Georgi Gihi", a bench by the Georgi Georgiev - Gets memorial, a postbox.

Stands alone: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---- ground classes: height above terrain a prop / surface may sit at, and where nothing stands
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
      "wood": .06, "pitch": .06, "path_unpaved": .02, "bare": .02, "parking": 0.0,
      "carriageway": 0.0, "water": -.6}
BLOCK = {"building", "water", "carriageway", "tram_bed", "pitch", "playground"}

GARAGE_APRON = (4474, 1534, 4508, 1550)          # x0,y0,x1,y1: the three garage rows
GARAGE_TRACK = [(4506, 1544), (4514, 1550), (4519, 1556)]
CLOTH_LINES = [((4472, 1466), (4484, 1466)), ((4490, 1468), (4502, 1468)),
               ((4508, 1470), (4520, 1470))]
CLOTH = ["#c8c2b4", "#b9c4c9", "#cbb49b", "#aebfae", "#d0c6b8", "#b8b0a4"]
POLE_H, WIRE_H = 1.9, 1.75

_BENCH = [(4416, 1567, 106), (4432, 1570, 106), (4448, 1575, 106), (4464, 1580, 106),
          (4480, 1585, 106), (4496, 1590, 106), (4512, 1595, 106), (4438.5, 1565, 170)]
_BIN = [(4420, 1568.6, "bin_steel"), (4484, 1586.4, "bin_steel"), (4516, 1596.4, "bin_stone")]
_RACK = [(4426, 1570, 16), (4490, 1572, 16)]
_BAG = [(4421.2, 1569.4), (4485.4, 1587.2)]
_POSTBOX = (4466, 1577.5, 106)

_SF, _H = {}, {}


def _sf(cell):
    if cell not in _SF:
        try: s = surfaces(cell)
        except Exception: s = {}
        for g in s.values(): shapely.prepare(g)
        _SF[cell] = s
    return _SF[cell]


def _holes(cell):
    """All building footprints of this cell as one prepared polygon - props must not stand inside."""
    if cell not in _H:
        g = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
        shapely.prepare(g); _H[cell] = g
    return _H[cell]


def _cls(cell, x, y):
    pt = Point(x, y)
    for k, g in _sf(cell).items():
        if g.covers(pt): return k
    return None


def _ok(cell, x, y):
    """True where a prop may stand: off the traffic lanes, out of the buildings, on solid ground."""
    if RO.in_lane(x, y, .25): return False
    if _holes(cell).covers(Point(x, y)): return False
    return _cls(cell, x, y) not in BLOCK


def _z(cell, x, y):
    return float(ground(x, y)) + DZ.get(_cls(cell, x, y) or "yard", .06)


def build(cell, m, lod):
    # ---- hard standing under the garages + track east to the paved path
    m.drape("gravel", sbox(*GARAGE_APRON), .09, 4)
    m.ribbon("gravel", GARAGE_TRACK, 2.2, .08)
    # ---- clothes lines in the back-yard strip between the LDV and Yantra rows
    for i, (p, q) in enumerate(CLOTH_LINES):
        r = rng(cell, "line", i)
        gp, gq = ground(*p), ground(*q)
        for (x, y, g) in (p + (gp,), q + (gq,)):
            m.box("wood", (x, y, g + POLE_H / 2), (.1, .1, POLE_H), 0, "#7a6046")
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        m.quad("metal_dark", (p[0], p[1], gp + WIRE_H), (q[0], q[1], gq + WIRE_H),
               (q[0], q[1], gq + WIRE_H + .04), (p[0], p[1], gp + WIRE_H + .04))
        if lod == 0:                                    # a couple of sheets, not every line
            for t in r.sample([.22, .45, .68], r.randint(1, 2)):
                lx, ly = p[0] + ux * L * t, p[1] + uy * L * t
                lz = gp + (gq - gp) * t + WIRE_H
                m.box("fabric", (lx + ux * .65, ly + uy * .65, lz - .78), (1.3, .03, 1.5),
                      math.degrees(math.atan2(uy, ux)), r.choice(CLOTH))


def place(cell):
    for i, (x, y, rot) in enumerate(_BENCH):
        if not _ok(cell, x, y): continue
        r = rng(cell, "bench", i)
        yield ("furniture/bench_iron" if r.random() < .45 else "furniture/bench"), x, y, \
            _z(cell, x, y), rot + r.uniform(-4, 4), .95 + .1 * r.random()
    for i, (x, y, nm) in enumerate(_BIN):
        if not _ok(cell, x, y): continue
        r = rng(cell, "bin", i)
        yield "furniture/" + nm, x, y, _z(cell, x, y), r.uniform(0, 360), 1.0
    for i, (x, y, rot) in enumerate(_RACK):
        if not _ok(cell, x, y): continue
        yield "furniture/bike_rack", x, y, _z(cell, x, y), rot, 1.0
    for i, (x, y) in enumerate(_BAG):
        if not _ok(cell, x, y): continue
        r = rng(cell, "bag", i)
        yield "furniture/trashbag", x, y, _z(cell, x, y), r.uniform(0, 360), .8 + .3 * r.random()
    x, y, rot = _POSTBOX
    if _ok(cell, x, y): yield "furniture/postbox", x, y, _z(cell, x, y), rot, 1.0