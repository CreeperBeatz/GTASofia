"""c39_13 — Попова шапка / Стоил Войвода / Георги Обретенов / Калиманци.

The east side of the quarter: rows of 1940s-2000s houses and flats along the
streets, and the big Geo Milev park (r15892510) filling the middle, with the
mapped Geo Милев memorial (6054, 1064) on a grass knoll in its west and the
mapped playground (w600872305) in the east.

What the shared modules leave empty here, this file fills:
  build()  a small paved plaza around the memorial with a two-tone ring, and the
           stone stele with its bronze plaque beside the mapped statue (furniture
           only puts the generic figure there).
  place()  four iron benches and a bin on the plaza looking at the statue, four
           stone bollards at its rim, and two benches at the playground edge for
           the grown-ups (the equipment itself comes from the furniture module).
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, roads, cell_box

# ---------------------------------------------------------------- local helpers
# (cells stand alone: these small helpers are copied into every cell file)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "pitch": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


class _Site:
    """surface lookup + free-spot check for one cell"""
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y, margin=.3):
        """stands out of the traffic lanes, out of the buildings, on dry land"""
        if roads.in_lane(x, y, margin): return False
        pt = Point(x, y)
        if any(b.buffer(margin).contains(pt) for b in self.blds): return False
        return self.cls(x, y) not in _BLOCK


def _disc(cx, cy, r, n, rr, wob=.05):
    return Polygon([(cx + r * rr.uniform(1 - wob, 1 + wob) * math.cos(2 * math.pi * k / n),
                     cy + r * rr.uniform(1 - wob, 1 + wob) * math.sin(2 * math.pi * k / n))
                    for k in range(n)])


MEM = (6054.0, 1064.0)          # the mapped Geo Милев memorial
PLAZA_R, INNER_R = 6.5, 3.2     # plaza radii
PLAZA_DZ, INNER_DZ = .10, .125  # over the grass (.06), under the pavement (.13)
GRANITE = "#8f8b86"
STELE = (6056.6, 1062.6)        # SE of the statue, plaque facing it across the plaza
STELE_ROT = 152.0


def build(cell, m, lod):
    box = cell_box(cell)
    # ---- two-tone plaza: the statue the furniture module places stands on it
    outer = _disc(MEM[0], MEM[1], PLAZA_R, 22, rng(cell, "plaza"), wob=.03).intersection(box)
    if not outer.is_empty:
        m.drape("paving_slab", outer, PLAZA_DZ, 2)
        inner = _disc(MEM[0], MEM[1], INNER_R, 18, rng(cell, "plaza2"), wob=.03).intersection(box)
        if not inner.is_empty:
            m.drape("paving", inner, INNER_DZ, 2, "#c8c0ae")

    # ---- stone stele with a bronze plaque, on the inner disc
    sx, sy = STELE
    z = float(ground(sx, sy)) + INNER_DZ
    ca, sa = math.cos(math.radians(STELE_ROT)), math.sin(math.radians(STELE_ROT))
    m.box("stone", (sx, sy, z + .09), (.95, .7, .18), STELE_ROT, "#9a958c")            # base
    m.box("stone", (sx, sy, z + .18 + .7), (.78, .18, 1.4), STELE_ROT, GRANITE)        # slab
    m.box("metal_dark", (sx + ca * .11, sy + sa * .11, z + .18 + .78), (.03, .5, .38),
          STELE_ROT, "#6e6248")                                                          # plaque


def place(cell):
    S = _Site(cell)
    r = rng(cell, "place")
    mapped = [(p["x"], p["y"]) for p in D.points.get("bench", ()) if p.get("cell") == cell]
    PLAY = (6169.0, 1057.0)         # centre of the mapped playground

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    def add(name, x, y, rot, dz=None, scale=1.0, near_bench=False):
        if not S.ok(x, y, .3): return None
        if not near_bench and any(math.dist((x, y), b) < 8 for b in mapped): return None
        z = float(ground(x, y)) + (_DZ.get(S.cls(x, y), 0.0) if dz is None else dz)
        return (name, x, y, z, rot, scale)

    out = []
    # ---- benches and a bin on the plaza, looking at the statue
    for a in (30, 120, 210, 300):
        x = MEM[0] + 4.8 * math.cos(math.radians(a))
        y = MEM[1] + 4.8 * math.sin(math.radians(a))
        q = add("furniture/bench_iron", x, y, face(x, y, *MEM), dz=PLAZA_DZ,
                scale=r.uniform(.95, 1.05), near_bench=True)
        if q: out.append(q)
    q = add("furniture/bin_steel", 6058.8, 1060.0, r.uniform(0, 360), dz=PLAZA_DZ, near_bench=True)
    if q: out.append(q)
    # ---- stone bollards at the plaza rim, between the benches
    for a in (75, 165, 255, 345):
        x = MEM[0] + 6.05 * math.cos(math.radians(a))
        y = MEM[1] + 6.05 * math.sin(math.radians(a))
        q = add("furniture/bollard_stone", x, y, 0, dz=PLAZA_DZ, near_bench=True)
        if q: out.append(q)
    # ---- two benches at the playground edge, for the grown-ups
    for x, y in ((6158.0, 1040.5), (6181.0, 1075.0)):
        q = add("furniture/bench", x, y, face(x, y, *PLAY))
        if q: out.append(q)

    for q in out:
        yield q