"""c55_-6: the three 13-storey towers (бл. 226-228), the 68. СУ school with its
yard, and the little garages by бл. 228.

build(): flagpole with the tricolour in the school entrance court, two handball
goals on the school field, and a coffee vending machine standing out from the
tower wall where it is mapped. place(): benches, bins and bike racks by the
school and the towers, playground equipment at the mapped point.
Every spot is filtered at run time against buildings, lanes and the cell box."""
import math
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

CELL = "c55_-6"
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.02, "parking": 0.0}


class _Ctx:
    def __init__(self, cell):
        self.cell = cell
        self.bx = D.cells[cell]["bounds"]
        self.sf = surfaces(cell)
        self.hs = shapely.union_all([Polygon(b["ring"]).buffer(-0.25)
                                     for b in D.buildings if shapely.box(*self.bx).buffer(40).intersects(Polygon(b["ring"]))])
        shapely.prepare(self.hs)
        near = shapely.box(*self.bx).buffer(30)
        self.lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                       for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                                       and R.line(r).intersects(near)] or [Point(1e9, 1e9)])
        shapely.prepare(self.lane)

    def cls(self, x, y):
        p = Point(x, y)
        for k in ("building", "cut", "carriageway", "tram_bed", "water"):
            g = self.sf.get(k)
            if g is not None and g.covers(p): return k
        for k, g in self.sf.items():
            if k not in ("building", "cut", "carriageway", "tram_bed", "water") and g is not None and g.covers(p): return k
        return None

    def free(self, x, y, m=0.3, wants=("path_paved", "pavement", "yard", "grass"), rad=None):
        bx = self.bx
        if not (bx[0] + 2.2 < x < bx[2] - 2.2 and bx[1] + 2.2 < y < bx[3] - 2.2): return False
        c = self.cls(x, y)
        if c not in wants: return False
        p = Point(x, y)
        if self.hs.intersects(p.buffer(rad if rad else m)): return False
        if rad:
            for a in range(0, 360, 45):
                q = Point(x + rad * math.cos(math.radians(a)), y + rad * math.sin(math.radians(a)))
                if self.cls(q.x, q.y) not in wants: return False
        if self.lane.contains(p) or R.in_lane(x, y, max(m, rad or 0)): return False
        return True

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y) or "", 0.02)

    def wall_out(self, x, y):
        """point on the nearest wall of the building covering (x, y) + 1.1 m outwards,
        and the outward angle; None when no building is near"""
        p = Point(x, y); best, ba = None, 0.0
        for b in D.buildings:
            poly = Polygon(b["ring"])
            if not poly.distance(p) < 14: continue
            q = nearest_points(p, poly.exterior)[1]
            d = math.dist((x, y), (q.x, q.y))
            if best is None or d < best[0]: best = (d, q.x, q.y, poly)
        if best is None: return None
        d, qx, qy, poly = best
        # outward normal: away from the polygon interior
        nx, ny = qx - x, qy - y
        n = math.hypot(nx, ny) or 1.0; nx, ny = nx / n, ny / n
        if poly.contains(Point(qx + nx * .3, qy + ny * .3)): nx, ny = -nx, -ny
        return (qx + nx * 1.15, qy + ny * 1.15), math.degrees(math.atan2(ny, nx))


def _flag(m, x, y, z, rot):
    """9 m mast on a concrete foot, plain Bulgarian tricolour at the top"""
    m.box("concrete", (x, y, z + .12), (.6, .6, .24), 0, "#b9b4a6")
    m.tube("metal", [(x, y, z + .2), (x, y, z + 9.0)], [.07, .035], 6, "#c9c6bc")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def W(u, v): return (x + u * c - v * s, y + u * s + v * c)
    L, w3 = 1.65, .34                                    # flag length, stripe height
    zt = z + 8.75
    for k, col in enumerate(("#e8e6e0", "#4c7a4c", "#b23c30")):   # white, green, red
        a, b = W(0.08, 0), W(0.08 + L, 0)
        z0 = zt - (k + 1) * w3
        m.quad("fabric", (a[0], a[1], z0 + w3), (b[0], b[1], z0 + w3), (b[0], b[1], z0), (a[0], a[1], z0), col)


def _goal(m, x, y, z, rot):
    """Handball goal 3 x 2 m: frame and a few net lines, opening away from rot"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def W(u, v, dz): return (x + u * c - v * s, y + u * s + v * c, z + dz)
    Wd, H = 3.0, 2.0
    for u in (-Wd / 2, Wd / 2):
        m.tube("metal", [W(u, 0, 0), W(u, 0, H)], .04, 5, "#d8d6ce")
        m.tube("metal", [W(u, 0, H), W(u, .8, H * .55)], .03, 4, "#b9b7af")     # back stay
        m.tube("metal", [W(u, .8, H * .55), W(u, .8, 0)], .03, 4, "#b9b7af")
    m.tube("metal", [W(-Wd / 2, 0, H), W(Wd / 2, 0, H)], .04, 5, "#d8d6ce")
    for t in (.25, .5, .75):                                                      # net: verticals
        m.tube("metal", [W(-Wd / 2 + t * Wd, 0, H), W(-Wd / 2 + t * Wd, .8, H * .55)], .012, 3, "#c9c7bf")
    for t in (.35, .7):                                                           # net: horizontals
        m.tube("metal", [W(-Wd / 2, .8 * t, H * (1 - .45 * t)), W(Wd / 2, .8 * t, H * (1 - .45 * t))], .012, 3, "#c9c7bf")


def _vending(m, x, y, z, rot):
    """Coffee vending machine standing against the tower wall"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def W(u, v, dz): return (x + u * c - v * s, y + u * s + v * c, z + dz)
    m.box("metal", W(0, 0, .93), (.55, .95, 1.86), rot, "#4a5548")                # body, +x = front
    m.quad("glass", W(.285, -.36, 1.62), W(.285, .18, 1.62), W(.285, .18, .62), W(.285, -.36, .62), "#39424a")   # glass front
    m.quad("flat", W(.29, -.34, 1.66), W(.29, .16, 1.66), W(.29, .16, 1.5), W(.29, -.34, 1.5), "#2f3a30")        # header
    m.box("metal_dark", W(.28, .32, 1.15), (.06, .22, .5), rot, "#33352f", bottom=False)                        # coin panel
    m.box("metal", W(.28, -.09, .45), (.05, .3, .12), rot, "#2c2e29")               # goods flap


def build(cell, m, lod):
    if cell != CELL: return
    K = _Ctx(cell)
    r = rng(cell, "school")
    # flagpole in the entrance court between the school's two wings
    fx, fy = 9338.0, -2744.0
    if K.free(fx, fy, .5, ("yard", "path_paved", "grass"), rad=.8):
        _flag(m, fx, fy, K.z(fx, fy), 200)
    # handball goals on the school field, facing each other across the short axis
    for gx, gy, gr in ((9381.0, -2789.0, 0), (9381.0, -2769.0, 180)):
        if lod == 0 and K.free(gx, gy, .4, ("yard", "grass", "pitch"), rad=1.2):
            _goal(m, gx, gy, K.z(gx, gy), gr)
    # vending machine on the wall of бл. 228 where it is mapped; the exact wall
    # point can sit outside the cell, so try spots around it
    for dx, dy in ((1.4, 0), (0, -1.3), (1.4, -1.3), (2.4, 0), (0.6, -2.2)):
        vx, vy = 9203 + dx, -2753 + dy
        w = K.wall_out(vx, vy)
        if not w: continue
        (wx, wy), va = w
        if K.free(wx, wy, .3, ("path_paved", "pavement", "yard", "grass"), rad=.5):
            if lod == 0: _vending(m, wx, wy, K.z(wx, wy), va)
            break
    m.cover()


def place(cell):
    if cell != CELL: return
    K = _Ctx(cell)
    r = rng(cell, "place")
    out = []

    def put(name, x, y, rot, sc=1.0, wants=("path_paved", "pavement", "yard", "grass")):
        if not K.free(x, y, .35, wants, rad=.9): return
        out.append((name, round(x, 2), round(y, 2), round(K.z(x, y), 2), round(rot, 1), sc))

    # school: benches and bins along the entrance path, bike racks by the gate
    for bx, by, rot in ((9330.0, -2732.0, 250), (9345.0, -2748.0, 20), (9352.0, -2726.0, 300),
                        (9310.0, -2712.0, 120), (9362.0, -2760.0, 250)):
        put("furniture/bench_iron", bx, by, rot)
    for bx, by in ((9336.0, -2737.0), (9350.0, -2722.0), (9306.0, -2716.0)):
        put("furniture/bin_steel", bx, by, 0)
    put("furniture/bike_rack", 9327.0, -2727.0, 90)
    put("furniture/bike_rack", 9297.0, -2712.0, 60)
    # towers: benches + bins at the entrances facing the courtyards
    for tcx, tcy in ((9218.0, -2743.0), (9263.0, -2694.0), (9227.0, -2636.0)):
        n = 0
        for a in range(0, 360, 45):
            x = tcx + 13.0 * math.cos(math.radians(a)); y = tcy + 13.0 * math.sin(math.radians(a))
            if not K.free(x, y, .6, rad=1.2): continue
            put("furniture/bench_iron" if n == 0 else "furniture/bin_steel", x, y, a + 180)
            n += 1
            if n >= 2: break
    # playground at the mapped point south of the towers
    px, py = 9269.0, -2632.0
    kit = ("slide", "swing", "climbing_frame", "bench_iron")
    n = 0
    for a in range(0, 360, 60):
        x = px + 4.5 * math.cos(math.radians(a)); y = py + 4.5 * math.sin(math.radians(a))
        if not K.free(x, y, .8, rad=1.6): continue
        put("furniture/" + kit[n % len(kit)], x, y, a + 90 + r.uniform(-8, 8))
        n += 1
        if n >= len(kit): break
    put("furniture/bin_steel", px + 2.4, py + 2.0, 0)
    # garages by бл. 228: one bin shared
    put("furniture/bin_steel", 9207.5, -2787.0, 0)
    for it in out: yield it