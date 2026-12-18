"""c55_-7: the south end of бл. 251-262 and the Пазар Дружба 2 open market.

build(): rows of open market stalls (trestle tables under faded awnings) with
crates, standing on the paved plaza between the shed rows; the two mapped
playground points get their equipment through place().
Everything is filtered at run time against buildings, lanes and the cell box,
so nothing lands on a wall or in the road however the data shifts."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

CELL = "c55_-7"
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.02, "parking": 0.0}
AWNING = ["#a05548", "#77774e", "#5f7488", "#c9c0a6", "#8a6a4e"]   # faded canvas, muted


class _Ctx:
    def __init__(self, cell):
        self.cell = cell
        self.bx = D.cells[cell]["bounds"]
        self.sf = surfaces(cell)
        self.hs = shapely.union_all([Polygon(b["ring"]).buffer(-0.25)
                                     for b in D.buildings if b["cell"] == cell or shapely.box(*self.bx).buffer(40).intersects(Polygon(b["ring"]))])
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
        """standing spot: right class, out of buildings, out of the lane, inside the cell.
        rad = footprint radius: the whole disc around the point must be clear."""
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


def _stall(m, x, y, z, rot, r, lod):
    """One market stall: 4 posts, plank table, cloth skirt, tilted awning."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def W(u, v, dz): return (x + u * c - v * s, y + u * s + v * c, z + dz)
    L, Dp = 3.4, 1.5                              # table length, depth
    aw = r.choice(AWNING)
    if lod >= 1:                                  # far: one mass + awning
        m.box("wood", W(0, 0, .95), (L, Dp, 1.9), rot, "#8d8168")
        m.quad("fabric", W(-L / 2 - .15, -Dp / 2 - .35, 2.35), W(L / 2 + .15, -Dp / 2 - .35, 2.35),
               W(L / 2 + .15, Dp / 2 + .15, 2.05), W(-L / 2 - .15, Dp / 2 + .15, 2.05), aw)
        return
    for u in (-L / 2 + .1, L / 2 - .1):
        for v in (-Dp / 2 + .08, Dp / 2 - .08):
            m.tube("metal_dark", [W(u, v, 0), W(u, v, 2.35)], .035, 5, "#4a4a48")
    m.box("wood", W(0, 0, .88), (L, Dp, .07), rot, "#9a8a6e")            # table top
    for v in (-Dp / 2, Dp / 2):                                          # cloth skirts
        m.quad("fabric", W(-L / 2, v, .85), W(L / 2, v, .85), W(L / 2, v, .18), W(-L / 2, v, .18),
               r.choice(AWNING))
    m.quad("fabric", W(-L / 2 - .18, -Dp / 2 - .3, 2.42), W(L / 2 + .18, -Dp / 2 - .3, 2.42),
           W(L / 2 + .18, Dp / 2 + .1, 2.06), W(-L / 2 - .18, Dp / 2 + .1, 2.06), aw)   # awning
    m.quad("fabric", W(-L / 2 - .18, -Dp / 2 - .3, 2.42), W(L / 2 + .18, -Dp / 2 - .3, 2.42),
           W(L / 2 + .18, -Dp / 2 - .34, 2.28), W(-L / 2 - .18, -Dp / 2 - .34, 2.28), aw)  # valance
    for _ in range(r.randint(2, 4)):                                    # crates on the table
        u = r.uniform(-L / 2 + .4, L / 2 - .4); v = r.uniform(-.35, .35)
        m.box("wood", W(u, v, .99), (r.uniform(.34, .46), r.uniform(.28, .38), .18), rot + r.uniform(-14, 14),
              r.choice(["#8d7a55", "#7a6a4a", "#95825e"]))


def build(cell, m, lod):
    if cell != CELL: return
    K = _Ctx(cell)
    r = rng(cell, "market")
    # candidate rows on the plaza between the sheds; runtime-filtered
    placed = []
    for yy in (-2807.0, -2813.0, -2819.0, -2825.0, -2831.0):
        for xx in range(9206, 9290, 5):
            x = xx + r.uniform(-1.0, 1.0); y = yy + r.uniform(-.8, .8)
            if not K.free(x, y, .4, ("path_paved", "yard"), rad=2.1): continue
            if any(math.hypot(x - q[0], y - q[1]) < 4.6 for q in placed): continue
            if r.random() < .18: continue                               # gaps, not a grid
            placed.append((x, y, r.uniform(-6, 6)))
            if len(placed) >= 15: break
        if len(placed) >= 15: break
    for x, y, rot in placed:
        _stall(m, x, y, K.z(x, y), rot, r, lod)
    if lod == 0:                                                        # crates stacked beside stalls
        for x, y, rot in placed:
            for _ in range(r.randint(1, 3)):
                cx = x + r.uniform(-2.3, 2.3); cy = y + r.uniform(-1.6, 1.6)
                if not K.free(cx, cy, .3, ("path_paved", "yard"), rad=.35): continue
                m.box("wood", (cx, cy, K.z(cx, cy) + .21), (.44, .34, .42), r.uniform(0, 90),
                      r.choice(["#8d7a55", "#7a6a4a"]), bottom=False)
    m.cover()


def place(cell):
    """Playground equipment at the two mapped points, plus market street furniture."""
    if cell != CELL: return
    K = _Ctx(cell)
    r = rng(cell, "place")
    out = []

    def put(name, x, y, rot, sc=1.0, wants=("path_paved", "pavement", "yard", "grass", "playground")):
        if not K.free(x, y, .35, wants): return
        out.append((name, round(x, 2), round(y, 2), round(K.z(x, y), 2), round(rot, 1), sc))

    # playground 1: (9208,-2993) by бл. 261; playground 2: (9250,-2910) between 253/254
    for px, py, kit in ((9208, -2993, ("slide", "swing", "bench_iron")),
                        (9250, -2910, ("climbing_frame", "seesaw", "spring_rider", "bench_iron"))):
        n = 0
        for a in range(0, 360, 60):
            x = px + 4.5 * math.cos(math.radians(a)); y = py + 4.5 * math.sin(math.radians(a))
            if not K.free(x, y, .8, rad=1.6): continue
            put("furniture/" + kit[n % len(kit)], x, y, a + 90 + r.uniform(-8, 8))
            n += 1
            if n >= len(kit): break
        put("furniture/bin_steel", px + 2.2, py + 2.0, 0)
    # market square: bins and bikes at the corners, benches facing the stalls
    put("furniture/bin_steel", 9208.5, -2803.5, 20)
    put("furniture/bin_steel", 9288.0, -2838.0, 200)
    put("furniture/bin_steel", 9250.0, -2840.5, 160)
    put("furniture/bike_rack", 9204.5, -2840.0, 90)
    put("furniture/bike_rack", 9286.5, -2804.0, 95)
    for bx, by, rot in ((9220.5, -2828.5, 90), (9242.0, -2828.0, 95), (9262.0, -2831.0, 85)):
        put("furniture/bench_iron", bx, by, rot)
    # bins at the two block entrances facing the footway
    put("furniture/bin_steel", 9258.0, -2943.0, 90)
    put("furniture/bin_steel", 9312.0, -2943.0, 90)
    for it in out: yield it