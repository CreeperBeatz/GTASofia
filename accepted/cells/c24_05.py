"""c24_05 — Lozenets centre: the corner of Галичица, Плачковица, Св. Теодосий Търновски and Минзухар.

What the generic modules leave empty here:
  - the plaza at the water tower (Водна кула Галичица): paving up to the streets, a flower bed
    ring around the tank, benches, bins, stone bollards so no one parks on it;
  - the little park on Св. Теодосий Търновски with the stone memorial: paved apron, flower bed,
    benches, bin;
  - worn paths and a clothes line in the courtyards between the Галичица / Минзухар blocks;
  - two café tables behind the Бирария При Кулата.
Heights come from ground(x, y); nothing stands in a traffic lane or inside a building.
"""
import math
import shapely
import shapely.geometry
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

C = "c24_05"
TWR = (3093.5, -527.0)          # water tower centre
MEM = (3073.0, -450.0)          # stone memorial in the park
BX = D.cells[C]["bounds"]

_cache = {}


def _free():
    """Ground my own paving may cover: everything except grass and yard (the base it lies on)."""
    if "free" not in _cache:
        near = sbox(*BX).buffer(40)
        cut = []
        for k, g in surfaces(C).items():
            if k in ("grass", "yard"):
                continue
            if g is not None and not g.is_empty:
                cut.append(g)
        for r in R.drivable():
            L = R.line(r)
            if L.intersects(near) and not r.get("bridge") and not r.get("tunnel"):
                cut.append(L.buffer(r["width"] / 2 + .3, cap_style=2))
        _cache["free"] = shapely.union_all(cut) if cut else shapely.Point(1e9, 1e9)
    return _cache["free"]


def ring(cx, cy, rad, n=24, a0=0.0):
    return [(cx + rad * math.cos(a0 + 2 * math.pi * i / n), cy + rad * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def patch(poly, dz, mat, m, step=2.0, color=None):
    """Lay a surface on the free ground, cut away from everything that already exists."""
    g = poly.difference(_free())
    g = shapely.make_valid(g)
    if g.is_empty:
        return
    for q in ([g] if g.geom_type == "Polygon" else getattr(g, "geoms", [])):
        if q.geom_type == "Polygon" and q.area > .5:
            m.drape(mat, q, dz, step, color)


def bed(m, cx, cy, r_out, r_in, h, z, mat="concrete", soil_mat="soil", color="#b6b0a2"):
    """A round flower bed: low curb ring, soil inside."""
    outer, inner = ring(cx, cy, r_out, 20), ring(cx, cy, r_in, 20)
    m.prism(mat, outer, z, z + h, holes=[inner], color=color)
    m.polygon(soil_mat, inner, z + h * .55)


def build(cell, m, lod):
    if cell != C:
        return
    if lod > 1:
        return
    step = 2.0 if lod == 0 else 8.0
    r = rng(C, "det")

    # ---- 1. plaza at the water tower --------------------------------------
    plaza = Polygon(ring(*TWR, 13.5, 18, .15))
    patch(plaza, .13, "paving_slab", m, step)
    if lod == 0:
        z = ground(*TWR)
        bed(m, TWR[0], TWR[1], 7.0, 5.6, .32, z)
        # stone bollards on the street side of the plaza (east is blocked by the transformer huts)
        for a in (-2.7, -2.2, 2.3, 2.8, 3.3, 3.8):
            x, y = TWR[0] + 12.2 * math.cos(a), TWR[1] + 12.2 * math.sin(a)
            m.box("stone", (x, y, ground(x, y) + .42), (.28, .28, .84), a * 57.3, color="#a9a294")

    # ---- 2. the memorial park on Св. Теодосий Търновски -------------------
    patch(Polygon(ring(*MEM, 6.0, 16)), .13, "paving", m, step)
    if lod == 0:
        bed(m, MEM[0], MEM[1], 3.1, 2.0, .38, ground(*MEM), color="#9d968a")

    # ---- 3. courtyards between the Галичица / Минзухар blocks -------------
    if lod == 0:
        # worn paths between Галичица 15 and 17: narrow meandering dirt strips,
        # one along the yards, one from the street gate, spurs to the doors
        def worn(pts, w):
            line = shapely.geometry.LineString(pts)
            patch(line.buffer(w, resolution=4), .09, "soil", m, 4.0)

        worn([(3153.0, -516.5), (3160.0, -517.3), (3166.5, -516.5), (3172.0, -517.1),
              (3175.5, -515.5), (3182.0, -516.5), (3190.0, -515.3), (3199.5, -516.3)], 1.1)
        worn([(3154.0, -536.5), (3156.2, -528.0), (3153.6, -521.0), (3153.0, -516.5)], 1.0)
        worn([(3175.5, -515.5), (3176.3, -521.9)], .8)   # spur to the south door
        worn([(3182.0, -516.5), (3181.0, -510.2)], .8)   # spur to the north door
        # clothes line between two poles in the same yard
        p1, p2 = (3166.0, -517.0), (3175.0, -516.0)
        z1, z2 = ground(*p1), ground(*p2)
        m.tube("metal_dark", [(*p1, z1), (*p1, z1 + 2.3)], .03, 5)
        m.tube("metal_dark", [(*p2, z2), (*p2, z2 + 2.3)], .03, 5)
        for k, sag in ((.0, .12), (.5, .1)):
            a = (p1[0] + (p2[0] - p1[0]) * k, p1[1] + (p2[1] - p1[1]) * k, z1 + 2.25 - sag)
            b = (p2[0], p2[1], z2 + 2.25)
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, min(a[2], b[2]) - sag)
            m.tube("metal", [a, mid, b], .012, 4, caps=False)

    # ---- 4. terrace in front of the Бирария При Кулата ---------------------
    if lod == 0:
        patch(sbox(3098.6, -564.3, 3105.6, -560.9), .09, "gravel", m, 3.0)
        for x, y in ((3100.5, -562.8), (3103.5, -562.6)):
            z = ground(x, y)
            m.box("wood", (x, y, z + .38), (1.5, .8, .06), 8, color="#8a6f52")       # table top
            for sx, sy in ((-.6, 0), (.6, 0)):
                m.box("wood", (x + sx, y, z + .19), (.08, .6, .38), 0, color="#7c6248")
            for sy in (-.75, .75):                                                    # two benches
                m.box("wood", (x, y + sy, z + .23), (1.5, .3, .05), 0, color="#8a6f52")
                for sx in (-.6, .6):
                    m.box("wood", (x + sx, y + sy, z + .11), (.07, .26, .22), 0, color="#7c6248")


def place(cell):
    if cell != C:
        return
    r = rng(C, "place")
    zt = ground(*TWR)

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    # benches and bins around the water tower, turned to the tank
    for a, rad in ((2.2, 9.6), (3.2, 9.6), (4.2, 9.6), (5.2, 9.6)):
        x, y = TWR[0] + rad * math.cos(a), TWR[1] + rad * math.sin(a)
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, face(x, y, *TWR) + r.uniform(-6, 6), .95 + .1 * r.random()
    for a in (1.2, 4.3):
        x, y = TWR[0] + 10.5 * math.cos(a), TWR[1] + 10.5 * math.sin(a)
        yield "furniture/bin_steel", x, y, ground(x, y) + .07, r.uniform(0, 360), 1.0
    # shrubs in the flower bed ring
    for i in range(9):
        a = 2 * math.pi * i / 9 + .3
        x, y = TWR[0] + 6.3 * math.cos(a), TWR[1] + 6.3 * math.sin(a)
        yield "trees/shrub_b" if i % 3 == 0 else "trees/shrub", x, y, ground(x, y) + .18, r.uniform(0, 360), .8 + .3 * r.random()

    # the memorial park
    for a in (1.1, 4.2):
        x, y = MEM[0] + 7.2 * math.cos(a), MEM[1] + 7.2 * math.sin(a)
        yield "furniture/bench", x, y, ground(x, y) + .13, face(x, y, *MEM) + r.uniform(-5, 5), 1.0
    yield "furniture/bin_steel", MEM[0] + 5.4, MEM[1] - 3.4, ground(MEM[0] + 5.4, MEM[1] - 3.4) + .07, 40, 1.0
    for i in range(6):
        a = 2 * math.pi * i / 6 + .5
        x, y = MEM[0] + 2.55 * math.cos(a), MEM[1] + 2.55 * math.sin(a)
        yield "trees/shrub", x, y, ground(x, y) + .22, r.uniform(0, 360), .7 + .25 * r.random()
    yield "furniture/info_board", MEM[0] + 4.6, MEM[1] + 3.6, ground(MEM[0] + 4.6, MEM[1] + 3.6) + .13, face(MEM[0] + 4.6, MEM[1] + 3.6, *MEM), 1.0