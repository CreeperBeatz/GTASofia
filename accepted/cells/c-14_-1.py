"""Cell c-14_-1 (Knyazhevo north-east, the yard of the three institutional sheds
beside the tracks): concrete and gravel aprons at the doors, a worn path from the
unclassified road to the L-shaped block, and bins at the two entrances.  Surfaces
are cut away from asphalt and building footprints."""
import math
import shapely
from shapely.geometry import LineString, Polygon
from ks import D, ground, rng, surfaces

GRAVEL_Z = 0.10       # worn gravel on top of the 0.06 grass
CONC_Z = 0.12         # concrete pour at a door
STEP0, STEP1 = 4, 16

# aprons at the three doors
APRONS = [
    ("concrete", [(-4432.7, -1714.7), (-4443.6, -1720.6), (-4445.0, -1717.9), (-4434.1, -1712.1)]),   # w589917906, long hall
    ("concrete", [(-4587.6, -1616.3), (-4591.9, -1620.7), (-4589.8, -1622.8), (-4585.4, -1618.4)]),   # w226210651, west end
    ("gravel", [(-4432.6, -1619.4), (-4435.6, -1622.9), (-4433.4, -1625.1), (-4430.4, -1621.6)]),     # w226214610, SW corner
]

# worn path from the unclassified road to the L-shaped block
PATH = [(-4440.0, -1652.0), (-4436.0, -1640.0), (-4432.0, -1628.0), (-4431.0, -1622.0)]

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _cut(g, lane, hs):
    if lane is not None and not lane.is_empty:
        g = g.difference(lane)
    return g.difference(hs)


def _drop(m, g, mat, dz, step, tint):
    if g.is_empty:
        return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.area < 0.3:
            continue
        m.drape(mat, p, dz, step, tint)


def _ribbon(m, pts, w, step, r, fine, lane, hs, cols):
    g = _cut(LineString(pts).buffer(w / 2, cap_style=1, join_style=1), lane, hs)
    _drop(m, g, "gravel", GRAVEL_Z, step, "#c3b9a3")
    if not fine:
        return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 1.8)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("gravel", poly, GRAVEL_Z + 0.02, 2, r.choice(cols))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = STEP0 if lod == 0 else STEP1
    fine = lod == 0
    sf = surfaces(cell)
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lane = sf.get("carriageway")
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    _ribbon(m, PATH, 1.8, step, r, fine, lane, hs, DIRT_DARK + DIRT_LIGHT)
    for mat, q in APRONS:
        g = _cut(Polygon(q), lane, hs)
        _drop(m, g, mat, CONC_Z if mat == "concrete" else GRAVEL_Z, step,
              "#a9a59d" if mat == "concrete" else "#c6bca6")
        if fine and mat == "concrete":
            for _ in range(2):
                cx = r.uniform(min(p[0] for p in q), max(p[0] for p in q))
                cy = r.uniform(min(p[1] for p in q), max(p[1] for p in q))
                s = r.uniform(0.3, 0.7)
                poly = shapely.Polygon([(cx - s, cy - s * 0.7), (cx + s, cy - s * 0.7),
                                        (cx + s, cy + s * 0.7), (cx - s, cy + s * 0.7)]).intersection(g)
                if not poly.is_empty and poly.area > 0.3:
                    m.drape("concrete", poly, CONC_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -4435.5, -1714.0, 20),     # by the hall door
        ("furniture/container_green", -4441.0, -1723.0, 20),  # waste corner of the yard
        ("furniture/bin_steel", -4589.5, -1621.5, 200),    # by the long block
        ("furniture/bin_steel", -4432.0, -1623.0, 120),    # by the L-block door
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 1.0