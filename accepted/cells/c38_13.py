"""c38_13 — Калиманци / Иларион Драгостинов / Попова шапка, Geo Milev North.

The quiet western end of the quarter: the "Edison" retail corner on Едисон, rows of
1950s-2000s flats and small houses, and a big green wedge in the middle (grass,
forest, a dog park, a pitch) with a construction site on its north edge.

What the shared modules leave empty here, this file fills:
  build()  the mapped construction site: bare soil inside and a plain panel
           hoarding around it (no fences are mapped there, and an unfenced site
           reads as a lawn).
  place()  a few benches and a picnic table in the quiet west of the big grass
           park (the mapped benches all cluster around the dog park), and a bin
           at the dog park entrance where the mapped benches stand.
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


def _construction(cell):
    for a in D.in_cell("areas", cell):
        if a["kind"] == "landuse=construction":
            return Polygon(a["ring"], a.get("holes") or ())
    return None


PANEL = ("#8b959b", "#9aa1a0", "#7f8a91", "#a3a49c")     # faded hoarding panels
POST = "#4a4f52"
PANEL_H, POST_H = 2.0, 2.2


def build(cell, m, lod):
    site = _construction(cell)
    if site is None: return
    box = cell_box(cell)
    site = site.intersection(box)
    if site.is_empty or site.area < 20: return
    r = rng(cell, "hoard")

    # bare soil inside, 4 cm over the terrain (never coplanar with the yard)
    soil = site.buffer(-1.0)
    if not soil.is_empty and soil.area > 10:
        m.drape("soil", soil, .05, 4, "#a2917a")
    if lod: return                                   # far: the site reads as bare dirt

    # panel hoarding 1 m inside the site edge: one panel per ~2.5 m, posts at the joins
    ring = list(site.buffer(-1.0).exterior.coords)
    if len(ring) < 4: return
    for i in range(len(ring) - 1):
        p, q = ring[i], ring[i + 1]
        L = math.dist(p, q)
        if L < .8: continue
        rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        n = max(1, round(L / 2.5))                    # split long sides into panels
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            px, py = p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0
            qx, qy = p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1
            mx, my = (px + qx) / 2, (py + qy) / 2
            z = float(ground(mx, my))
            col = PANEL[r.randrange(len(PANEL))]
            m.box("flat", (mx, my, z + .04 + PANEL_H / 2),
                  (math.dist((px, py), (qx, qy)) - .09, .07, PANEL_H), rot, col)
            m.box("metal_dark", (px, py, z + POST_H / 2), (.13, .13, POST_H), 0, POST)


def place(cell):
    S = _Site(cell)
    r = rng(cell, "place")
    mapped = [(p["x"], p["y"]) for p in D.points.get("bench", ()) if p.get("cell") == cell]
    PARK = (5841.0, 1103.0)         # centre of the big grass park (w1234076893)

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    def add(name, x, y, rot, far_bench=False, scale=1.0):
        if not S.ok(x, y, .3): return None
        if not far_bench and any(math.dist((x, y), b) < 8 for b in mapped): return None
        z = float(ground(x, y)) + _DZ.get(S.cls(x, y), 0.0)
        return (name, x, y, z, rot, scale)

    out = []
    # ---- benches in the quiet west of the park, looking over the grass
    for x, y in ((5812.0, 1128.0), (5828.0, 1146.0), (5860.0, 1140.0)):
        nm = "furniture/bench_iron" if r.random() < .5 else "furniture/bench"
        q = add(nm, x, y, face(x, y, *PARK), scale=r.uniform(.95, 1.05))
        if q: out.append(q)
    q = add("furniture/picnic_table", 5804.0, 1104.0, r.uniform(0, 180))
    if q: out.append(q)
    # ---- a bin where the mapped benches meet the dog park (next to a bench is normal)
    q = add("furniture/bin_steel", 5885.0, 1104.0, r.uniform(0, 360), far_bench=True)
    if q: out.append(q)

    for q in out:
        yield q