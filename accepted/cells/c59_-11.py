"""c59_-11 Gorublyane north: the old village core around the little marketplace,
the courtyards of Druzhba 2 blocks 415-423, the garage row and the parking by the
trade hall. Own geometry: worn dirt paths from the stair doors, the market stalls
on the paved plaza, clothes lines in the village front yards, a parking booth.
Everything else (buildings, trees, lamps, bins, bus stops) is generic."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box as shbox
from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ helpers
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "playground": .06,
       "parking": .00, "carriageway": .00}


def _cls(S, x, y):
    for k in ("path_paved", "pavement", "parking", "carriageway", "grass", "yard", "pitch"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return k
    return "grass"


def _z(S, x, y, d=.0):
    """Standing height on the surface under (x, y) plus a little."""
    return float(ground(x, y)) + _DZ.get(_cls(S, x, y), .06) + d


def _quadn(m, mat, pts, n, color=None):
    """quad with its normal towards n (flip the winding if the given order faces away)."""
    a, b, c, d = (np.asarray(p, float) for p in pts)
    if float(np.cross(b - a, c - a) @ np.asarray(n, float)) < 0:
        b, d = d, b
    m.quad(mat, a, b, c, d, color=color)


def _strip(m, pts, width, dz, mat="soil", step=2.0):
    """Worn dirt path: a buffered line draped just above the grass."""
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, step=step)


# ------------------------------------------------------------------ palette
CANVAS = ["#b6b0a2", "#a9b1ad", "#b3a794", "#9ba49c", "#bfb29a", "#a8988a",
          "#8d9aa5", "#9aa88f", "#b09a86", "#a4938b"]
WIND = ["#9a9484", "#8d9389", "#a08f7e", "#93989b"]      # darker canvas for wind-breaks
PRODUCE = ["#8a4a3a", "#6d7a4e", "#96803c", "#7c5a41", "#5f6f4a", "#8a5a3a"]
WOOD = "#8a6f52"
METAL = "#787d81"
CLOTH = ["#d9d5c9", "#aebac2", "#c8b7a0", "#b9c4b0"]

STALL_W, STALL_D = 3.6, 2.2          # one market stall
POST_H_F, POST_H_B = 2.15, 2.5       # front / back post height
TABLE_H = .85

CELL = None                          # set by build(); place() gets it as argument


# ------------------------------------------------------------------ market
def _crate(m, x, y, z, r, s=1.0):
    """one plastic produce crate, occasionally stacked or set on the ground"""
    w, d, h = r.uniform(.32, .5) * s, r.uniform(.28, .38) * s, r.uniform(.2, .3) * s
    m.box("plastic", (x, y, z + h / 2), (w, d, h), rot=r.uniform(-14, 14), color=r.choice(PRODUCE))
    return w, d, h


def _stall(m, cx, cy, face, zg, r):
    """One market stall. face = -1: north row, front to the south (the aisle)."""
    W, Dp = STALL_W, STALL_D
    yf, yb = cy + face * (Dp / 2 + .15), cy - face * (Dp / 2 + .15)
    xf, xb = cx - W / 2 - .18, cx + W / 2 + .18
    canvas = r.choice(CANVAS)
    for px, py, h in ((xf + .1, yf, POST_H_F), (xb - .1, yf, POST_H_F), (xf + .1, yb, POST_H_B), (xb - .1, yb, POST_H_B)):
        m.box("metal", (px, py, zg + h / 2), (.07, .07, h), color=METAL)
    _quadn(m, "fabric", [(xf, yf, zg + POST_H_F), (xb, yf, zg + POST_H_F), (xb, yb, zg + POST_H_B), (xf, yb, zg + POST_H_B)], (0, 0, 1), canvas)
    _quadn(m, "fabric", [(xf, yf, zg + POST_H_F), (xb, yf, zg + POST_H_F), (xb, yf, zg + POST_H_F - .24), (xf, yf, zg + POST_H_F - .24)], (0, face, 0), canvas)
    m.box("wood", (cx, cy + face * .1, zg + TABLE_H - .03), (W - .7, .62, .06), color=WOOD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box("wood", (cx + sx * (W / 2 - .55), cy + face * .1 + sy * .24, zg + (TABLE_H - .06) / 2), (.06, .06, TABLE_H - .06), color=WOOD)
    for i in range(r.randint(3, 4)):
        px = cx - 1.2 + i * .78 + r.uniform(-.08, .08)
        py = cy + face * .1 + r.uniform(-.05, .05)
        w, d, h = _crate(m, px, py, zg + TABLE_H, r)
        if r.random() < .3:                                                 # a second crate on top
            _crate(m, px + r.uniform(-.06, .06), py + r.uniform(-.05, .05), zg + TABLE_H + h, r, .9)
        if r.random() < .3:                                                 # crates on the ground by the table
            _crate(m, px + r.uniform(-.3, .3), cy + face * (Dp / 2 + r.uniform(.25, .5)), zg, r, 1.1)
    if r.random() < .3:                                                     # side wind-break, low canvas
        sx = xf + .1 if r.random() < .5 else xb - .1
        _quadn(m, "fabric", [(sx, yf, zg), (sx, yb, zg), (sx, yb, zg + 1.15), (sx, yf, zg + 1.15)], (face, 0, 0), r.choice(WIND))
    if r.random() < .6:                                                     # sacks on the ground
        for i in range(r.randint(1, 2)):
            m.revolve("fabric", [(0, 0), (.24, .05), (.28, .38), (.18, .58), (.07, .64)],
                      (cx + r.uniform(-W / 2, W / 2), cy - face * (Dp / 2 + r.uniform(.35, .6)), zg), 10,
                      color=r.choice(["#b3a794", "#a99e8b", "#9d9484"]))


def _market(m, lod, r):
    """The open-air market on the paved plaza: two rows of stalls facing an aisle."""
    mk = next((a for a in D.in_cell("areas", CELL) if a["kind"] == "amenity=marketplace"), None)
    if mk is None:
        return
    poly = Polygon(mk.get("ring") or mk["pts"])
    x0, y0, x1, y1 = poly.bounds
    m.drape("paving_slab", poly, .155, step=2.0 if lod == 0 else 8.0, color="#aca79d")   # newer slabs over the worn patch
    m.sweep("kerb", [(-.07, 0), (.07, 0), (.07, .17), (-.07, .17)], list(poly.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)      # stone edge: no see-through slit
    zm = float(ground((x0 + x1) / 2, (y0 + y1) / 2)) + .155
    xs = [x0 + 2.6 + i * 4.2 for i in range(5)]
    yc = (y0 + y1) / 2
    for cy, face in ((yc - 2.35, 1), (yc + 2.35, -1)):
        for cx in xs:
            if r.random() < .08:
                continue                                                    # one empty pitch now and then
            if lod == 0:
                _stall(m, cx, cy, face, zm, r)
            else:
                m.box("fabric", (cx, cy, zm + 1.15), (STALL_W, STALL_D, 2.3), color=r.choice(CANVAS))


# ------------------------------------------------------------------ paths
def _paths(m, lod):
    """Worn dirt from every stair door of the blocks, a collector along block 415,
    the village front yards. Kept inside the cell."""
    step = 2.0 if lod == 0 else 8.0
    bx = D.cells[CELL]["bounds"]
    inner = shbox(bx[0] + 1.2, bx[1] + 1.2, bx[2] - 1.2, bx[3] - 1.2)
    sb = surfaces(CELL).get("building")

    def spur(p0, p1, w):
        g = LineString([p0, p1]).intersection(inner)
        if g.is_empty:
            return
        ls = list(getattr(g, "geoms", [g]))
        g = max(ls, key=lambda q: q.length)
        if g.length < 2.0:
            return
        _strip(m, list(g.coords), w, .09, step=step)

    for bid in ("w219514861", "w219514927", "w167327195", "w167327194", "w219516095"):
        b = D.by_id[bid]
        ring = b.ring
        for e in b.entrances:
            p0, p1 = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1
            t = min(1, max(0, e["at"] / L))
            ex, ey = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            nx, ny = b.edges[e["edge"]]["normal"]
            if sb is not None and (sb.contains(Point(ex + nx * 1.5, ey + ny * 1.5)) or sb.contains(Point(ex - nx * 1.5, ey - ny * 1.5))):
                nx, ny = -nx, -ny
            spur((ex + nx * .5, ey + ny * .5), (ex + nx * 9, ey + ny * 9), 2.2)
    spur((10004.5, -3726.5), (10030.0, -3757.0), 2.0)                       # collector along 415
    if lod == 0:
        c = [(10021.7 + 5.6 * math.cos(a), -3697.8 + 5.6 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
        m.drape("soil", Polygon(c), .09, step=2.0)                           # worn circle under the playground
    spur((10026.5, -3698.0), (10055.0, -3697.0), 1.8)
    spur((10160.5, -3768.5), (10160.5, -3792.0), 2.6)                        # village front yards
    spur((10185.8, -3768.5), (10185.8, -3792.0), 2.2)


# ------------------------------------------------------------------ village
def _clothesline(m, p0, p1, r):
    """Two steel poles, a sagging wire and a few sheets of laundry."""
    za, zb = float(ground(*p0)), float(ground(*p1))
    ha = hb = 2.25
    m.tube("metal", [(p0[0], p0[1], za - .05), (p0[0], p0[1], za + ha)], .035, 5, color=METAL)
    m.tube("metal", [(p1[0], p1[1], zb - .05), (p1[0], p1[1], zb + hb)], .035, 5, color=METAL)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (za + ha + zb + hb) / 2 - .14)
    m.tube("metal", [(p0[0], p0[1], za + ha), mid, (p1[0], p1[1], zb + hb)], .012, 4, color="#4a4d50")
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    n = r.randint(2, 3)
    for i in range(n):
        t = (i + .8) / (n + .6)
        cx, cy = p0[0] + dx * t, p0[1] + dy * t
        cz = (za + ha) * (1 - t) + (zb + hb) * t - .16
        w = r.uniform(.55, .8)
        _quadn(m, "fabric", [(cx - dx / L * w / 2, cy - dy / L * w / 2, cz), (cx + dx / L * w / 2, cy + dy / L * w / 2, cz),
                             (cx + dx / L * w / 2, cy + dy / L * w / 2, cz - r.uniform(.8, 1.1)), (cx - dx / L * w / 2, cy - dy / L * w / 2, cz - r.uniform(.8, 1.1))],
               (dy / L, -dx / L, 0), r.choice(CLOTH))


def _village(m, lod, r):
    if lod == 0:
        _clothesline(m, (10157.5, -3784.0), (10161.5, -3784.0), r)
        _clothesline(m, (10181.5, -3777.0), (10187.5, -3777.0), r)


def _booth(m, S, lod):
    """Small attendant booth and a barrier at the parking behind the trade hall."""
    x, y, rot = 10121.3, -3705.6, 8.0
    zg = _z(S, x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)

    m.box("plaster", (x, y, zg + 1.3), (1.9, 1.7, 2.6), rot=rot, color="#c7c0b0")
    for v in (.87, -.87):                                                   # glass band on the two long sides
        a, b = P(-.75, v), P(.75, v)
        _quadn(m, "glass", [(*a, zg + 1.5), (*b, zg + 1.5), (*b, zg + 2.3), (*a, zg + 2.3)], (-v * s, v * c, 0), "#5d6d76")
    m.box("roof_metal", (x, y, zg + 2.66), (2.2, 2.0, .12), rot=rot, color="#6f7a76")
    if lod == 0:
        m.box("metal", (x + 2.2, y + .25, zg + 1.05), (3.4, .09, .09), color="#b9bcbe")   # barrier across the drive
        m.box("metal", (x + .85, y + .25, zg + 1.0), (.4, .18, .4), color="#8a4a3a")      # counterweight


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    global CELL
    CELL = cell
    if lod > 1:
        return
    S = surfaces(cell)
    r = rng(cell, "details")
    _paths(m, lod)
    _market(m, lod, r)
    _village(m, lod, r)
    _booth(m, S, lod)


def place(cell):
    """Playground by the 415/421 pocket, benches, fruit trees, market bollards."""
    S = surfaces(cell)
    r = rng(cell, "props")
    zg = lambda x, y, d=.0: _z(S, x, y, d)
    for nm, x, y, rot in (("swing", 10019.5, -3699.5, 20), ("slide", 10024.0, -3699.0, 200),
                          ("climbing_frame", 10021.0, -3694.6, 90), ("seesaw", 10023.6, -3695.4, 0)):
        yield "furniture/" + nm, x, y, zg(x, y), rot, 1.0
    yield "furniture/picnic_table", 10024.2, -3693.8, zg(10024.2, -3693.8), 30, 1.0
    for x, y, rot in ((10016.0, -3748.0, -32), (10002.0, -3739.0, -32), (10030.0, -3763.0, -32),
                      (10025.6, -3697.6, 180), (10018.6, -3695.2, 20)):
        yield "furniture/bench", x, y, zg(x, y), rot, r.uniform(.95, 1.05)
    for x, y in ((10158.8, -3781.0), (10161.0, -3776.0)):
        yield "furniture/bench", x, y, zg(x, y), 180, 1.0
    for x, y in ((10160.5, -3788.5), (10161.5, -3773.5), (10187.0, -3786.5), (10186.0, -3771.5)):
        yield "trees/fruit", x, y, zg(x, y), r.uniform(0, 360), r.uniform(.8, 1.1)
    for x, y in ((10094.4, -3773.6), (10099.2, -3773.3), (10104.0, -3773.3), (10108.8, -3773.3),
                 (10113.6, -3773.4), (10094.4, -3780.4), (10104.0, -3780.6), (10113.6, -3780.5)):
        yield "furniture/bollard", x, y, zg(x, y), 0, 1.0
    yield "furniture/bench", 10105.0, -3782.6, zg(10105.0, -3782.6), 90, 1.0