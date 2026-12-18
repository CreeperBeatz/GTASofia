"""c06_08: Tsar Boris III boulevard with the 1930s-50s brick row (district administration,
college), the Хайдушка поляна panel/brick/tower row and the park behind it with the playground.
Hand-made details: the three flagpoles in front of the district administration, flower beds in
the park, a worn path through the courtyard behind the Хайдушка поляна row."""
import math
from shapely.geometry import Polygon, Point
from ks import D, ground, rng
from props.furniture import _Site
from ground.areas import build_flowerbed

# ---- sizes (m) ----------------------------------------------------------------
POLE_H = 6.0            # flagpole
FLAG_L, FLAG_H = 1.6, 1.0
BG = ("#f0f0ec", "#2a7f62", "#b03a3a")      # white, green, red of the Bulgarian flag


def _flagpole(m, x, y, rot, r):
    """A flagpole with the tricolor at the top, hanging to one side."""
    z = ground(x, y)
    m.tube("metal_dark", [(x, y, z), (x, y, z + POLE_H)], .055, 8)
    m.tube("metal_dark", [(x, y, z + POLE_H), (x, y, z + POLE_H + .25)], .03, 6)
    a = math.radians(rot)
    dx, dy = math.cos(a) * FLAG_L, math.sin(a) * FLAG_L
    for i, col in enumerate(BG):                                   # three stripes, top down
        z0 = z + POLE_H - .1 - (i + 1) * FLAG_H / 3
        z1 = z0 + FLAG_H / 3
        m.quad("fabric", (x, y, z0), (x + dx, y + dy, z0), (x + dx, y + dy, z1), (x, y, z1), color=col)


def build(cell, m, lod):
    r = rng(cell, "details")
    for p in D.points.get("flagpole", ()):
        if p["cell"] == cell:
            _flagpole(m, p["x"], p["y"], 150.0 + r.uniform(-8, 8), r)
    if lod:
        return
    # ---- flower beds in the park: around the flagpoles and by the playground
    park = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=park":
            park = Polygon(a["ring"])
            break
    for i, (cx, cy, rad) in enumerate([(-486, 131, 3.6), (-483, 139, 3.0), (-449, 175, 3.0),
                                       (-462, 110, 2.6), (-452, 168, 2.2)]):
        if park is None:
            break
        g = Point(cx, cy).buffer(rad).intersection(park)
        if not g.is_empty and g.geom_type == "Polygon" and g.area > 8:
            build_flowerbed(cell, m, 0, g, rng(cell, "fl", i))


def place(cell):
    S = _Site(cell)
    r = rng(cell, "placed")

    def z(x, y):
        return S.z(x, y, S.cls(x, y))

    # benches in the courtyard behind the panel row, on the worn path
    for x, y, rot in [(-533, 120, 250), (-525, 92, 250), (-536, 146, 230)]:
        if not S.ok(x, y):
            continue
        yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-5, 5), .92 + .16 * r.random()
    # shrubs ring the flower beds
    for cx, cy, rad in [(-486, 131, 3.6), (-483, 139, 3.0), (-449, 175, 3.0), (-462, 110, 2.6)]:
        for t in range(5):
            a = math.radians(72 * t + r.uniform(-12, 12))
            x, y = cx + math.cos(a) * (rad + .8), cy + math.sin(a) * (rad + .8)
            if S.ok(x, y):
                yield "trees/shrub", x, y, z(x, y), a, .7 + .5 * r.random()
    # a bin by the park entrance at the flagpoles
    for x, y in [(-482, 130)]:
        if S.ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0