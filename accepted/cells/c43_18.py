"""Cell c43_18 - Suhata reka south east.

Place details the ground modules do not do: a worn soil path along the fronts of
the estate blocks bl.17-19 (the lawns there are trampled empty in the renders),
a gravel pad at the waste containers by Vitinya, concrete aprons at the garage
row on Doganitsa, two flower beds with curbs, clothes lines in two gardens, a
small transformer box, and benches / picnic tables by the path.
Everything stands on ground(x, y); nothing in a traffic lane.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------- layout (metres)
PATH_MAIN = [(6959.5, 2162.0), (6963.0, 2166.5), (6965.2, 2168.7), (6970.8, 2158.1),
             (6976.5, 2149.0), (6982.0, 2140.6), (6988.0, 2130.3), (6993.0, 2126.5), (6998.0, 2123.0)]
PATH_W = 2.4                 # worn soil path width
BEDS = [(6963.5, 2163.5, 5.0, 1.4, 50.0), (6981.0, 2137.0, 5.0, 1.4, 30.0)]
CLOTHES = [((6872.0, 2089.0), (6877.0, 2087.0)), ((6835.0, 2151.0), (6840.0, 2155.0))]
PICNICS = [(6874.0, 2079.0, 15.0), (6843.0, 2152.0, 100.0)]
TP = (6873.0, 2125.0, 105.0)
GARAGE = "w414267682"
GARAGE_EDGES = (3, 5)        # the two walls whose garage doors face Doganitsa
APRON_D = 3.0

CLOTH_COLORS = ["#c9c2b2", "#a8695c", "#8fa0a8", "#b9c4ae", "#d3b49c"]


def _bed(c, sx, sy, rot):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return Polygon([(c[0] + u * ca - v * sa, c[1] + u * sa + v * ca)
                    for u, v in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))])


def _garage_aprons():
    b = None
    for x in D.buildings:
        if x["id"] == GARAGE:
            b = x
            break
    if b is None:
        return []
    Rg, out = b["ring"], []
    for i in GARAGE_EDGES:
        p, q = Rg[i], Rg[(i + 1) % len(Rg)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 0.5:
            continue
        nx, ny = dy / L, -dx / L                     # outward normal of a ccw ring
        out.append(Polygon([p, q, (q[0] + nx * APRON_D, q[1] + ny * APRON_D),
                            (p[0] + nx * APRON_D, p[1] + ny * APRON_D)]))
    return out


def build(cell, m, lod):
    if lod:
        return                                                # near only; far = plain terrain
    r = rng(cell, "details")

    # ---- worn soil path along the estate blocks
    m.drape("soil", LineString(PATH_MAIN).buffer(PATH_W / 2, resolution=4), 0.09, step=2.0)

    # ---- concrete aprons in front of the garage doors on Doganitsa
    for g in _garage_aprons():
        m.drape("concrete", g, 0.12, step=2.0, color="#b3aea2")

    # ---- flower beds: low concrete curb + soil + a few shrub cards
    for cx, cy, sx, sy, rot in BEDS:
        outer, inner = _bed((cx, cy), sx, sy, rot), _bed((cx, cy), sx - 0.14, sy - 0.14, rot)
        m.sweep("concrete", [(-0.07, 0.0), (0.07, 0.0), (0.07, 0.24), (-0.07, 0.24)],
                list(outer.exterior.coords)[:-1], z=lambda xs, ys: ground(xs, ys), closed=True, color="#a9a59b")
        m.drape("soil", inner, 0.16, step=2.0)
        for k in range(4):
            px = cx + r.uniform(-sx / 2 + 0.6, sx / 2 - 0.6) * math.cos(math.radians(rot)) - r.uniform(-sy / 2 + 0.4, sy / 2 - 0.4) * math.sin(math.radians(rot))
            py = cy + r.uniform(-sx / 2 + 0.6, sx / 2 - 0.6) * math.sin(math.radians(rot)) + r.uniform(-sy / 2 + 0.4, sy / 2 - 0.4) * math.cos(math.radians(rot))
            gz = ground(px, py)
            for w in (0.0, 90.0):
                a = math.radians(rot + w)
                ux, uy = 0.28 * math.cos(a), 0.28 * math.sin(a)
                m.quad("hedge", (px - ux, py - uy, gz + 0.14), (px + ux, py + uy, gz + 0.14),
                       (px + ux, py + uy, gz + 0.62), (px - ux, py - uy, gz + 0.62),
                       uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # ---- clothes lines in two gardens
    for (p1, p2) in CLOTHES:
        g1, g2 = ground(*p1), ground(*p2)
        top1, top2 = g1 + 2.15, g2 + 2.15
        for p, gz in ((p1, g1), (p2, g2)):
            m.tube("wood", [(p[0], p[1], gz - 0.05), (p[0], p[1], gz + 2.15)], 0.045, 6, "#8a7a5e")
        pts = []
        for t in [i / 8 for i in range(9)]:
            x = p1[0] + (p2[0] - p1[0]) * t
            y = p1[1] + (p2[1] - p1[1]) * t
            z = top1 + (top2 - top1) * t - 0.25 * 4 * t * (1 - t)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, 0.012, 4, "#4a4a48")
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L * 0.35, dy / L * 0.35
        for t in (0.28, 0.55, 0.8):
            i = t * 8
            lo = int(i)
            fx = i - lo
            a = pts[lo]
            b = pts[min(lo + 1, 8)]
            wx, wy, wz = a[0] + (b[0] - a[0]) * fx, a[1] + (b[1] - a[1]) * fx, a[2] + (b[2] - a[2]) * fx
            col = r.choice(CLOTH_COLORS)
            q = [(wx - ux, wy - uy, wz), (wx + ux, wy + uy, wz),
                 (wx + ux, wy + uy, wz - 0.85), (wx - ux, wy - uy, wz - 0.85)]
            m.quad("fabric", *q, color=col)
            m.quad("fabric", q[3], q[2], q[1], q[0], color=col)

    # ---- transformer box by the sheds
    x, y, rot = TP
    gz = ground(x, y)
    m.box("concrete", (x, y, gz + 0.95), (1.6, 1.0, 2.2), rot, color="#a8a49a")
    m.box("concrete", (x, y, gz + 2.1), (1.8, 1.2, 0.1), rot, color="#909595")
    a = math.radians(rot)
    nx, ny = math.sin(a), -math.cos(a)                 # front face normal
    fx, fy = math.cos(a), math.sin(a)
    q = [(x - 0.35 * fx + 0.51 * nx, y - 0.35 * fy + 0.51 * ny, gz + 0.1),
         (x + 0.35 * fx + 0.51 * nx, y + 0.35 * fy + 0.51 * ny, gz + 0.1),
         (x + 0.35 * fx + 0.51 * nx, y + 0.35 * fy + 0.51 * ny, gz + 1.7),
         (x - 0.35 * fx + 0.51 * nx, y - 0.35 * fy + 0.51 * ny, gz + 1.7)]
    m.quad("metal", *q, color="#6e7a72")


_PAV = {}
def _z(cell, x, y):
    """Prop height: ground, +0.13 where there is paving."""
    if cell not in _PAV:
        sf = surfaces(cell)
        _PAV[cell] = shapely.union_all([g for g in (sf.get("pavement"), sf.get("path_paved"))
                                        if g is not None and not g.is_empty])
    return ground(x, y) + (0.13 if _PAV[cell].contains(Point(x, y)) else 0.0)


def place(cell):
    yield "furniture/bench_iron", 6952.0, 2158.0, _z(cell, 6952.0, 2158.0), 27.0, 1.0
    yield "furniture/bin_steel", 6953.4, 2157.0, _z(cell, 6953.4, 2157.0), 0.0, 1.0
    yield "furniture/bench_iron", 6962.0, 2160.0, _z(cell, 6962.0, 2160.0), 60.0, 1.0
    yield "furniture/bench_iron", 6968.0, 2156.0, _z(cell, 6968.0, 2156.0), 33.0, 1.0
    yield "furniture/bench_iron", 6989.0, 2126.0, _z(cell, 6989.0, 2126.0), 78.0, 1.0
    for x, y, rot in PICNICS:
        yield "furniture/picnic_table", x, y, _z(cell, x, y), rot, 1.0