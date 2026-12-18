"""c56_06: Poruchik Nedelcho Bonchev street - two-storey offices, an old four-storey
works building, a warehouse and sheds among grass and trees. The cell adds worn paths
from the pavement to the doors, lamps, containers and a couple of parked trucks."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from ks import Wall, rng, ground, surfaces, cell_box
from ks import roads as R

TRUCK = ["#b9bdbf", "#93a0a4", "#a58f6f", "#7c8a8f", "#c2c0b8"]


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def wall_point(b, i, u, off):
    Rr = _ccw(b["ring"])
    p, q = np.array(Rr[i], float), np.array(Rr[(i + 1) % len(Rr)], float)
    d = (q - p); d /= np.hypot(*d)
    n = np.array([d[1], -d[0]])
    e = [e for e in b["edges"] if e["i"] == i]
    if e and np.dot(n, e[0]["normal"]) < 0:
        n = -n
    x, y = p + d * u + n * off
    return float(x), float(y), math.degrees(math.atan2(d[1], d[0]))


def free(bs, x, y, pad=1.6):
    if R.in_lane(x, y, 1.0):
        return None
    for b in bs:
        if Polygon(_ccw(b["ring"])).buffer(pad).contains(Point(x, y)):
            return None
    return x, y


def truck(m, x, y, rot, lod, r):
    z = ground(x, y)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v, zz):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + zz)
    box_col = r.choice(TRUCK)
    if lod >= 1:
        m.box("pvc", P(-1.3, 0, 2.0), (4.4, 2.35, 2.2), rot, box_col)
        m.box("pvc", P(2.3, 0, 1.8), (2.0, 2.25, 1.9), rot, "#5d6a70")
        return
    m.box("metal_dark", P(0.0, 0, .72), (6.6, 2.0, .22), rot, "#4a4d50")
    m.box("pvc", P(-1.3, 0, 2.0), (4.4, 2.35, 2.2), rot, box_col)
    m.box("metal", P(-1.3, 0, 3.14), (4.46, 2.41, .08), rot, "#8d9194")
    m.box("pvc", P(2.3, 0, 1.8), (2.0, 2.25, 1.9), rot, box_col)
    m.box("glass", P(3.32, 0, 2.35), (.1, 2.0, .7), rot, "#414d55")
    m.box("metal_dark", P(3.42, 0, .62), (.25, 2.2, .45), rot, "#4a4d50")
    for u in (2.6, -2.2, -1.1):
        for s in (1, -1):
            m.tube("rubber", [P(u, s * .92, .5), P(u, s * 1.24, .5)], .5, 8, "#26282a")


def build(cell, m, lod):
    from ks import D
    r = rng(cell, "yard")
    bs = [b for b in D.in_cell("buildings", cell)]
    # worn / paved paths: pavement and doors meet on bare ground here
    m.drape("paving_slab", LineString([(9470.0, -352.0), (9485.0, -344.0), (9500.0, -341.0)]).buffer(1.2, cap_style=2), .10, 2.0)   # offices to the street
    m.drape("gravel", LineString([(9455.5, -282.5), (9440.0, -262.0), (9425.0, -240.0)]).buffer(1.3, cap_style=2), .05, 2.0)        # service road to the warehouse
    m.drape("gravel", LineString([(9469.9, -213.9), (9450.0, -222.0), (9432.0, -226.0)]).buffer(1.3, cap_style=2), .05, 2.0)
    m.drape("gravel", LineString([(9517.0, -367.4), (9526.0, -352.0), (9534.0, -336.0)]).buffer(1.1, cap_style=2), .06, 2.0)        # to the old works
    wh = D.by_id["w221457003"]
    for u in (8, 20):
        x, y, ang = wall_point(wh, 1, u, 5.0)
        if free(bs, x, y) and not R.blocks_lane(x, y, ang, 3.8, 1.4):
            truck(m, x, y, ang, lod, r)


def place(cell):
    from ks import D
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).buffer(-1.0).bounds
    bs = [Polygon(_ccw(b["ring"])) for b in D.in_cell("buildings", cell)]
    pav = sf.get("pavement")
    def ok(x, y, lm=0.6):
        return x0 + 0.5 <= x <= x1 - 0.5 and y0 + 0.5 <= y <= y1 - 0.5 and \
               not R.in_lane(x, y, lm) and not any(g.contains(Point(x, y)) for g in bs)
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("tertiary", "service"):
            continue
        ln = LineString(rd["pts"])
        off = rd["width"] / 2 + 0.9
        step = 45 if rd["kind"] == "tertiary" else 60
        for s in range(15, int(ln.length) - 5, step):
            p = ln.interpolate(s); a = ln.interpolate(max(0, s - 1)); b = ln.interpolate(min(ln.length, s + 1))
            dx, dy = b.x - a.x, b.y - a.y; d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d, dx / d
            for side in (1, -1):
                x, y = p.x + nx * side * off, p.y + ny * side * off
                if not ok(x, y):
                    continue
                z = ground(x, y) + (.13 if pav and pav.contains(Point(x, y)) else 0)
                yield "lights/lamp_steel", x, y, z, math.degrees(math.atan2(p.y - y, p.x - x)), 1.0
                break
    wh = D.by_id["w221457003"]
    for i, u in ((1, 25), (1, 5)):
        x, y, ang = wall_point(wh, i, u, 3.0)
        if ok(x, y):
            yield "furniture/container", x, y, ground(x, y), ang, 1.0
    for x, y in ((9505.0, -352.0), (9462.0, -322.0)):
        if not ok(x, y):
            continue
        yield "furniture/container_green", x, y, ground(x, y), 70.0, 1.0