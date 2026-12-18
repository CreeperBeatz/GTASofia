"""c57_-20: the villa quarter south-east of Gorublyane centre, cut by Самоковско шосе.
What the shared modules leave empty, filled here:
  - worn dirt lanes through the garage clusters and between the villa gardens
  - a gravel footpath from the bus stop into the wood in the north-east corner
  - small fenced kitchen gardens with vegetable rows and a fruit tree
  - clothes lines in the side yards
  - the kindergarten yard: sand pit, low pale fence, path to the door
  - transformer huts, waste containers by the roadside restaurant, benches at the wood
All heights come from ground(x, y); nothing stands in a lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants (metres)
PATH_W = 2.6            # garage lane
VLANE_W = 2.0           # villa dirt lane
TRAIL_W = 1.5           # wood footpath
PATH_DZ = 0.085         # above the terrain: over yard (0.06) and grass, never under pavement (0.13)
FENCE_H = 1.15          # kitchen-garden picket fence
POST_STEP = 1.6
PICKET_W = 0.14
PICKET_GAP = 0.055
LINE_H = 2.1            # clothes line height
LINE_SAG = 0.12
hut = (1.5, 1.0, 1.7)   # transformer hut L, W, H

WOOD_FENCE = ["#6f8f82", "#7d8a94", "#79906f"]     # muted garden-fence paints (photos/survey)
CLOTH = ["#c8c2b4", "#a8b0bc", "#b06f58", "#8d9aa8", "#d6cfae"]
VEG = "#5f7a4c"


# ------------------------------------------------------------------ helpers
def _geoms(cell):
    S = surfaces(cell)
    get = lambda k: S[k] if S.get(k) is not None and not S[k].is_empty else None
    blds = shapely.union_all([shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    hard = shapely.union_all([g for g in (get(k) for k in ("building", "carriageway", "cycleway", "water", "cut", "tram_bed")) if g is not None]) if S else shapely.Polygon()
    pave = shapely.union_all([g for g in (get(k) for k in ("pavement", "path_paved", "parking")) if g is not None]) if S else shapely.Polygon()
    for g in (blds, hard, pave): shapely.prepare(g)
    return blds, hard, pave


def _free(blds, hard, x, y, r=0.0):
    """True where a thing of radius r could stand: no building, no traffic surface, no lane."""
    if R.in_lane(x, y, .3): return False
    p = Point(x, y)
    if r > 0:
        if blds.intersects(p.buffer(r)): return False
        if hard.intersects(p.buffer(r)): return False
    else:
        if blds.contains(p) or hard.contains(p): return False
    return True


def _rect_free(blds, hard, rect, step=.7):
    """True where a whole rectangle (x0, y0, x1, y1) is clear of buildings and traffic."""
    x0, y0, x1, y1 = rect
    nx = max(2, int((x1 - x0) / step) + 1); ny = max(2, int((y1 - y0) / step) + 1)
    for i in range(nx):
        for j in range(ny):
            if not _free(blds, hard, x0 + (x1 - x0) * i / (nx - 1), y0 + (y1 - y0) * j / (ny - 1), .15): return False
    return True


def _spot(blds, hard, x, y, r=1.0, tries=24):
    """Nearest free spot within ~4 m of (x, y), deterministic."""
    if _free(blds, hard, x, y, r): return (x, y)
    rr = rng(round(x * 10), round(y * 10), "spot")
    for i in range(tries):
        a = rr.uniform(0, 2 * math.pi); d = rr.uniform(.5, 1.0) * (1.5 + i * .25)
        q = (x + d * math.cos(a), y + d * math.sin(a))
        if _free(blds, hard, *q, r): return q
    return None


def _lane(m, pts, w, blds, pave, mat="soil", color=None, step=2.0):
    """A worn path: flat ribbon draped on the ground, cut where it would run into a
    building (the drive ends at the garage door) or onto the paved surfaces."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2)   # round joins: no blocky corners
    g = g.difference(blds.buffer(.35)).difference(pave.buffer(.15))
    for q in getattr(g, "geoms", [g]):
        if q.geom_type == "Polygon" and q.area > .5:
            m.drape(mat, q, PATH_DZ, step=step, color=color)


def _picket_fence(m, r, rect, gate=None, color="#6f8f82"):
    """Low wooden picket fence around a rectangle (x0, y0, x1, y1); gate = (side, u0, u1) gap.
    Pickets are two quads back to back (wood is not double sided)."""
    x0, y0, x1, y1 = rect
    sides = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    step = PICKET_W + PICKET_GAP
    for k, (p, q) in enumerate(sides):
        L = math.dist(p, q)
        if L < 1.2: continue
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); n = (d[1], -d[0])
        u = 0.0
        while u < L - .05:
            gap = gate and gate[0] == k and gate[1] - .05 < u < gate[2]
            if not gap:
                a = (p[0] + d[0] * u, p[1] + d[1] * u); b = (p[0] + d[0] * min(u + PICKET_W, L), p[1] + d[1] * min(u + PICKET_W, L))
                z0 = ground(*a) + .02
                m.quad("wood", (*a, z0), (*b, z0), (*b, z0 + FENCE_H), (*a, z0 + FENCE_H), color)
                m.quad("wood", (*b, z0), (*a, z0), (*a, z0 + FENCE_H), (*b, z0 + FENCE_H), color)
            u += step
        for u in np.arange(0, L, POST_STEP):                     # posts, a little proud of the fence
            gap = gate and gate[0] == k and gate[1] - .05 < u < gate[2]
            if gap: continue
            px, py = p[0] + d[0] * u + n[0] * .05, p[1] + d[1] * u + n[1] * .05
            m.box("wood", (px, py, ground(px, py) + (FENCE_H + .1) / 2), (.08, .08, FENCE_H + .1), rot=math.degrees(math.atan2(d[1], d[0])), color="#5f6f66")
        # two rails
        for h in (.25, .85):
            m.tube("wood", [(p[0], p[1], ground(*p) + h), (q[0], q[1], ground(*q) + h)], .022, 4, "#5f6f66")


def _clothes_line(m, x, y, rot, r, L=6.5):
    """Two steel poles and a sagging line with a few pieces of laundry."""
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    P = [(x + t * ca, y + t * sa) for t in (-L / 2, L / 2)]
    z0 = [ground(*p) for p in P]
    for (px, py), z in zip(P, z0):
        m.tube("metal_dark", [(px, py, z), (px, py, z + LINE_H)], .028, 5)
    top = [(p[0], p[1], z + LINE_H) for p, z in zip(P, z0)]
    mid = ((top[0][0] + top[1][0]) / 2, (top[0][1] + top[1][1]) / 2, (top[0][2] + top[1][2]) / 2 - LINE_SAG)
    m.tube("metal", [top[0], mid, top[1]], .008, 4)
    for i in range(r.randint(3, 5)):
        t = r.uniform(.12, .88); c = CLOTH[r.randrange(len(CLOTH))]
        px = top[0][0] + (top[1][0] - top[0][0]) * t; py = top[0][1] + (top[1][1] - top[0][1]) * t
        pz = top[0][2] + (top[1][2] - top[0][2]) * t - LINE_SAG * math.sin(math.pi * t)
        w = r.uniform(.7, 1.1); h = r.uniform(.8, 1.2); tw = r.uniform(-.25, .25)
        qx, qy = -sa * tw, ca * tw
        m.quad("fabric", (px - w / 2 * ca + qx, py - w / 2 * sa + qy, pz), (px + w / 2 * ca + qx, py + w / 2 * sa + qy, pz),
               (px + w / 2 * ca - qx, py + w / 2 * sa - qy, pz - h), (px - w / 2 * ca - qx, py - w / 2 * sa - qy, pz - h), c)


def _hut_m(m, x, y, rot, r):
    """A small concrete transformer hut on a plinth."""
    L, W, H = hut
    z = ground(x, y)
    m.box("concrete", (x, y, z + .1), (L + .25, W + .25, .2), rot=rot, color="#9d9a92")
    m.box("concrete", (x, y, z + .2 + H / 2), (L, W, H), rot=rot, color="#b3aea2")
    m.box("metal_dark", (x, y, z + .2 + H + .03), (L + .1, W + .1, .06), rot=rot, color="#6e7370")
    a = math.radians(rot)
    for i in range(3):                                    # vent louvres on the long side
        u = -.35 + i * .35
        px, py = x + (L / 2 + .02) * math.cos(a) - u * W * math.sin(a), y + (L / 2 + .02) * math.sin(a) + u * W * math.cos(a)
        m.box("metal_dark", (px, py, z + 1.2), (.05, .36, .25), rot=rot, color="#4a4d48")


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0: return                                # far views: none of this reads at 700 m
    blds, hard, pave = _geoms(cell)

    # ---- worn dirt lane through the garage clusters (south), linking sheds and garages
    _lane(m, [(9636, -5459), (9652, -5457), (9668, -5459), (9681, -5452), (9691, -5444), (9697, -5436), (9688, -5424), (9680, -5415)], PATH_W, blds, pave)
    # ---- villa dirt lane along Урвишка крепост houses (west)
    _lane(m, [(9612, -5452), (9619, -5441), (9628, -5430), (9641, -5425), (9655, -5423), (9664, -5421)], VLANE_W, blds, pave)
    # ---- short drives from the lane to the garage doors
    for a, b in [((9652, -5457), (9652, -5461)), ((9676, -5459), (9676, -5461)), ((9646, -5452), (9646, -5448)), ((9691, -5444), (9693, -5445))]:
        _lane(m, [a, b], 2.2, blds, pave)
    # ---- gravel footpath from the bus stop into the wood (north-east)
    _lane(m, [(9788, -5447), (9782, -5442), (9774, -5437), (9765, -5433), (9757, -5432)], 1.3, blds, pave, mat="gravel", color="#a29d92", step=1.2)

    # ---- kitchen gardens: fenced plots with soil, vegetable rows, one fruit tree
    for k, (gx, gy) in enumerate([(9645, -5467), (9669, -5418), (9624, -5562)]):
        r = rng(gx, gy, "garden")
        L, W = r.uniform(6.5, 8.0), r.uniform(4.5, 5.5)
        s = None
        for dx, dy in [(0, 0), (2, 0), (-2, 0), (0, 2), (0, -2), (3, 2), (-3, -2), (3, -2), (-3, 2)]:
            rect = (gx + dx - L / 2, gy + dy - W / 2, gx + dx + L / 2, gy + dy + W / 2)
            if _rect_free(blds, hard, rect): s = (gx + dx, gy + dy); break
        if s is None: continue
        rect = (s[0] - L / 2, s[1] - W / 2, s[0] + L / 2, s[1] + W / 2)
        _picket_fence(m, r, rect, gate=(0, L * .35, L * .35 + 1.0), color=WOOD_FENCE[k % 3])
        m.drape("soil", sbox(*rect).buffer(-.25), .075, step=2.0, color="#8a7358")
        for row in range(3):                                        # vegetable rows
            yy = rect[1] + .8 + row * (W - 1.6) / 2
            m.box("flat", ((rect[0] + rect[2]) / 2, yy, ground(s[0], yy) + .16), (L - 1.2, .35, .22), color=VEG)
        tx, ty = rect[0] + .9, rect[3] - .9                          # a fruit tree in the corner
        if _free(blds, hard, tx, ty, .8):
            m.tube("bark", [(tx, ty, ground(tx, ty)), (tx, ty, ground(tx, ty) + 1.6)], .09, 5)
            m.quad("leaf", (tx - 1.1, ty, ground(tx, ty) + 1.2), (tx + 1.1, ty, ground(tx, ty) + 1.2), (tx + 1.1, ty, ground(tx, ty) + 3.0), (tx - 1.1, ty, ground(tx, ty) + 3.0))
            m.quad("leaf", (tx, ty - 1.1, ground(tx, ty) + 1.2), (tx, ty + 1.1, ground(tx, ty) + 1.2), (tx, ty + 1.1, ground(tx, ty) + 3.0), (tx, ty - 1.1, ground(tx, ty) + 3.0))

    # ---- clothes lines in side yards
    for k, (cx, cy) in enumerate([(9653, -5455), (9667, -5420), (9628, -5425), (9640, -5500)]):
        r = rng(cx, cy, "line")
        L = r.uniform(5.5, 7.5); a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        P = [(cx + t * ca, cy + t * sa) for t in (-L / 2, 0, L / 2)]
        if not all(_free(blds, hard, x, y, .5) for x, y in P): continue
        _clothes_line(m, cx, cy, math.degrees(a), r, L)

    # ---- transformer huts
    for k, (hx, hy) in enumerate([(9641, -5502), (9722, -5545)]):
        s = _spot(blds, hard, hx, hy, r=1.4)
        if s: _hut_m(m, s[0], s[1], rng(hx, hy, "hut").uniform(0, 180), rng(hx, hy, "hutv"))

    # ---- kindergarten yard (Витоша 2): sand pit, low fence along the street side, path to the door
    kx, ky = 9726, -5412
    if _rect_free(blds, hard, (kx - 4.5, ky - 3.0, kx + 4.5, -5411.6)):
        r = rng(kx, ky, "kg")
        m.drape("sand", Point(9722.4, -5412.4).buffer(.75), .09, step=1.0)
        _picket_fence(m, r, (kx - 4.5, ky - 3.0, kx + 4.5, -5411.6), gate=(0, 3.6, 4.6), color="#a7b0a6")
        _lane(m, [(kx, ky - 3.0), (kx + .5, ky - 5.0), (kx + 1.0, ky - 6.5)], 1.4, blds, pave, mat="gravel")


# ------------------------------------------------------------------ props
def place(cell):
    blds, hard, pave = _geoms(cell)
    S = surfaces(cell)
    pav = S.get("pavement"); pp = S.get("path_paved")
    if pav is not None: shapely.prepare(pav)
    if pp is not None: shapely.prepare(pp)

    def z_at(x, y):
        z = ground(x, y)
        p = Point(x, y)
        if (pav is not None and pav.contains(p)) or (pp is not None and pp.contains(p)): return z + .13
        return z + .02

    def put(name, x, y, rot=0.0, sc=1.0, rad=0.0):
        s = _spot(blds, hard, x, y, r=rad) if rad else (x, y)
        if s is None: return
        if R.in_lane(*s, .3): return
        yield name, s[0], s[1], z_at(*s), rot, sc

    # waste containers by the roadside restaurant (Самоковско шосе 36), west wall
    for x, y in [(9724.5, -5452), (9724.0, -5449.5)]:
        yield from put("furniture/container", x, y, rot=90, rad=.8)
    # bins by the shop pavilions on the highway
    for x, y in [(9779, -5517), (9782, -5516.5)]:
        yield from put("furniture/bin_steel", x, y, rad=.5)
    # wood in the north-east: bench, picnic table, green container at the trail head
    yield from put("furniture/bench", 9784.5, -5443.5, rot=250, rad=.6)
    yield from put("furniture/picnic_table", 9772.5, -5435.5, rot=20, rad=1.0)
    yield from put("furniture/container_green", 9789.5, -5449.5, rot=115, rad=.8)
    # bollards in front of the restaurant glazing, keeping cars off the pavement
    for x, y in [(9762, -5436), (9764, -5439), (9766, -5442)]:
        yield from put("furniture/bollard", x, y, rad=.3)
    # kindergarten play equipment: kept a metre off the wall and clear of the gate path
    yield from put("furniture/slide", 9724.6, -5413.9, rot=150, rad=.5)
    yield from put("furniture/swing", 9726.6, -5413.1, rot=0, rad=.5)
    # a few more trees where the map has none: garden fruit trees and wood edge
    for x, y, n, s in [(9647.5, -5465.5, "trees/fruit", .62), (9666.5, -5421.5, "trees/fruit", .58),
                       (9758, -5436, "trees/maple", .8), (9766, -5430.5, "trees/fruit", .7)]:
        yield from put(n, x, y, rot=rng(x, y, "pt").uniform(0, 360), sc=s, rad=1.0)