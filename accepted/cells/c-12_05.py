"""c-12_05 - Gorna banya north-east, the old village quarter (mahala).

Narrow asphalt and one gravel lane between one- and two-storey houses with big
garden plots; two kindergartens, garage rows behind Фиданка, a wooded stream
gully in the south-west corner. What the generic modules leave empty here:

* the fenced playground of ДГ „Зорница" (south of the big kindergarten):
  pale metal palisade on a low curb, timber sand box, worn earth paths inside;
* worn earth paths the residents actually walk: from the house doors to the
  kerb, the kindergarten gate to the pavement, dirt tracks to the garage rows;
* gravel aprons in front of the garage doors;
* two clothes lines in the side passages;
* benches by the lamp on Фиданка and by the gully, bins and waste containers
  by the garages, playground equipment (placed).

Everything stands on ground(x, y); nothing in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R

CELL = "c-12_05"

# ---- named sizes (metres) ----------------------------------------------------
PATH_DZ = .075            # worn earth over the 6 cm grass / 5.5 cm yard paving
PATH_W = (1.0, 1.5)       # width range of a worn path
KERB_GAP = 3.35           # paths stop this far from a road centre line (lane is w/2 - .1)
DOOR_OFF = 1.3            # path starts this far from the house wall
SOIL_TINT = ("#acc4d8", "#a0b8cc", "#94aac0")     # cool tints that kill the rust of the soil texture
GRAVEL_TINT = ("#dcdad4", "#d0cec8", "#c4c2bc")
GRAVEL_DZ = .075
APRON_D = 4.2             # gravel apron depth in front of a garage door
FENCE_H = 1.22            # playground palisade height
FENCE_POST = 2.3          # post spacing
BAR_W = .7                # vertical bar spacing
SANDBOX = (3.2, 3.2)      # timber sand box
SANDBOX_H = .28
# playground of ДГ „Зорница": the open plot south of the long kindergarten wing,
# east of the flat w175053342 and north of the shed w434822561
PG = (-4090.0, -499.0, -4068.0, -481.5)
PG_GATE = (-4082.0, -4079.0)          # gate gap on the north side (x range at y = PG y1)
SANDBOX_C = (-4084.5, -494.5)

FENCE_COL = "#66786a"      # faded green metal
CURB_COL = "#a9a49a"
WOOD_COL = "#8a6a42"
SAND = None               # the sand material has its own tan

# house doors that get a worn path to the kerb (id -> nothing, just the list)
PATH_HOUSES = ("w175053443", "w175053477", "w175053464", "w175053460",
               "w175053348", "w175053405", "w175053506", "w175053414")
GARAGES = ("w434822546", "w434822557", "w434822536", "w434822591")
# hand-placed tracks: (from x,y, to x,y, width)
TRACKS = (
    (-4110.5, -486.5, -4104.5, -485.0, 2.2),     # Фиданка -> garage row behind the kindergarten
    (-4120.5, -520.0, -4113.5, -520.0, 2.0),     # Фиданка -> single garage
    (-4080.5, -479.2, -4080.5, -481.7, 1.2),     # kindergarten south wall -> playground gate
)
# clothes lines: (pole a, pole b)
LINES = (
    ((-4123.0, -433.0), (-4119.0, -433.4)),
    ((-4137.5, -432.0), (-4134.0, -433.2)),
)


def _safe(x, y, margin=.6):
    """True where a person or a post may stand: out of the lanes, out of the buildings."""
    if R.in_lane(x, y, .25): return False
    for b in D.buildings:
        if b.cell != CELL: continue
        p = Polygon(b.ring).buffer(-.3)
        if p.contains(Point(x, y)): return False
    return True


def _road_lines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("primary", "secondary", "tertiary", "residential"):
            out.append((LineString([p[:2] for p in r["pts"]]), r.get("width") or 6.0))
    return out


def _path_poly(a, b, w, bow=0.0):
    """A slightly bowed worn path from a to b, width w."""
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    mx, my = (x0 + x1) / 2 + nx * bow, (y0 + y1) / 2 + ny * bow
    line = LineString([(x0, y0), (mx, my), (x1, y1)])
    return line.buffer(w / 2, cap_style=1, join_style=1)


def _paths(m, cell, r, lod):
    """Worn earth: house doors to the kerb, hand tracks, playground links."""
    roads = _road_lines(cell)
    byid = {b.id: b for b in D.buildings if b.cell == CELL}
    polys, tint = [], []
    for bid in PATH_HOUSES:
        b = byid.get(bid)
        if b is None: continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        a = (mx + nx * DOOR_OFF, my + ny * DOOR_OFF)
        # nearest road point, pulled back to the kerb
        best = None
        for ln, w in roads:
            s = ln.project(Point(a))
            pr = ln.interpolate(s)
            d = math.dist(a, (pr.x, pr.y))
            if best is None or d < best[0]: best = (d, ln, w, pr, s)
        if best is None: continue
        d, ln, w, pr, s = best
        if d < KERB_GAP + 1.0: continue                       # the concrete apron already covers it
        # end at KERB_GAP from the centre line, on the door side
        vx, vy = a[0] - pr.x, a[1] - pr.y
        vl = math.hypot(vx, vy) or 1.0
        bpt = (pr.x + vx / vl * KERB_GAP, pr.y + vy / vl * KERB_GAP)
        wpath = r.uniform(*PATH_W)
        polys.append(_path_poly(a, bpt, wpath, r.uniform(-.7, .7)))
        tint.append(r.choice(SOIL_TINT))
    for x0, y0, x1, y1, w in TRACKS:
        polys.append(_path_poly((x0, y0), (x1, y1), w, 0.0))
        tint.append(r.choice(SOIL_TINT))
    # worn links inside the playground: gate -> sand box -> east side
    gx = sum(PG_GATE) / 2
    polys.append(_path_poly((gx, PG[3] - .3), SANDBOX_C, 1.2, .8))
    polys.append(_path_poly(SANDBOX_C, (PG[2] - 2.0, PG[1] + 9.5), 1.1, -.6))
    tint += [r.choice(SOIL_TINT)] * 2
    step = 4 if lod == 0 else 16
    # group by tint index, one drape per tint so the mottle survives
    groups = {}
    for p, t in zip(polys, tint): groups.setdefault(t, []).append(p)
    for t, ps in groups.items():
        m.drape("soil", unary_union(ps), PATH_DZ, step, t)


def _aprons(m, cell, r, lod):
    """Gravel in front of every garage door."""
    byid = {b.id: b for b in D.buildings if b.cell == CELL}
    polys, tints = [], []
    for bid in GARAGES:
        b = byid.get(bid)
        if b is None: continue
        e = b.main_edge()
        if not e: continue
        i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        nx, ny = e["normal"]
        a = (p[0] + nx * .1, p[1] + ny * .1)
        bpt = (q[0] + nx * .1, q[1] + ny * .1)
        c = (q[0] + nx * APRON_D, q[1] + ny * APRON_D)
        d = (p[0] + nx * APRON_D, p[1] + ny * APRON_D)
        polys.append(Polygon([a, bpt, c, d]))
        tints.append(r.choice(GRAVEL_TINT))
    step = 4 if lod == 0 else 16
    for p, t in zip(polys, tints):
        m.drape("gravel", p, GRAVEL_DZ, step, t)


def _fence_seg(m, a, b, lod):
    """One straight run of the playground palisade: curb, posts, two rails, flat bars."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < .3: return
    ux, uy = dx / L, dy / L
    ang = math.degrees(math.atan2(dy, dx))
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if lod:
        m.box("metal", (cx, cy, ground(cx, cy) + FENCE_H / 2), (L, .06, FENCE_H), ang, FENCE_COL)
        return
    z0 = ground(cx, cy)
    # low concrete curb
    m.box("concrete", (cx, cy, z0 + .15), (L, .14, .30), ang, CURB_COL)
    n = max(1, round(L / FENCE_POST))
    for k in range(n + 1):
        s = L * k / n
        px, py = a[0] + ux * s, a[1] + uy * s
        m.box("metal", (px, py, ground(px, py) + FENCE_H / 2), (.07, .07, FENCE_H), ang, FENCE_COL)
    # rails as tubes along the run
    pts = [(a[0] + ux * L * k / n, a[1] + uy * L * k / n, ground(a[0] + ux * L * k / n, a[1] + uy * L * k / n) + h)
           for k in range(n + 1) for h in (1.14,)]
    m.tube("metal", [(p[0], p[1], p[2]) for p in pts], .026, 6, FENCE_COL)
    m.tube("metal", [(p[0], p[1], p[2] - .42) for p in pts], .02, 5, FENCE_COL)
    # flat bars up from the curb
    nb = max(1, round(L / BAR_W))
    for k in range(1, nb):
        s = L * k / nb
        px, py = a[0] + ux * s, a[1] + uy * s
        m.box("metal", (px, py, ground(px, py) + (.30 + FENCE_H) / 2 - .06), (.05, .022, FENCE_H - .36), ang, FENCE_COL)


def _playground(m, cell, r, lod):
    x0, y0, x1, y1 = PG
    gx0, gx1 = PG_GATE
    ny = y1
    runs = [((x0, y0), (x0, ny)), ((x0, ny), (gx0, ny)), ((gx1, ny), (x1, ny)), ((x1, ny), (x1, y0)), ((x1, y0), (x0, y0))]
    for a, b in runs:
        _fence_seg(m, a, b, lod)
    # timber sand box
    sx, sy = SANDBOX_C; w, d = SANDBOX
    zc = ground(sx, sy)
    if lod == 0:
        for px, py, sw, sd in ((sx, sy - d / 2, w + .16, .08), (sx, sy + d / 2, w + .16, .08),
                               (sx - w / 2, sy, .08, d), (sx + w / 2, sy, .08, d)):
            m.box("wood", (px, py, ground(px, py) + SANDBOX_H / 2), (sw, sd, SANDBOX_H), 0, WOOD_COL)
        m.drape("sand", sbox(sx - w / 2, sy - d / 2, sx + w / 2, sy + d / 2), .10, 2)
    else:
        m.box("wood", (sx, sy, zc + SANDBOX_H / 2), (w, d, SANDBOX_H), 0, WOOD_COL)


def _clotheslines(m, cell, r):
    for (ax, ay), (bx, by) in LINES:
        if not (_safe(ax, ay) and _safe(bx, by)): continue
        za, zb = ground(ax, ay), ground(bx, by)
        for (px, py), pz in (((ax, ay), za), ((bx, by), zb)):
            m.tube("metal", [(px, py, pz - .05), (px, py, pz + 2.25)], .024, 6, "#7d8288")
        m.tube("rail", [(ax, ay, za + 2.2), (bx, by, zb + 2.2)], .006, 4, "#b9b4a8")
        # a couple of things hanging
        for k in (.35, .6):
            hx, hy = ax + (bx - ax) * k, ay + (by - ay) * k
            hz = za + (zb - za) * k + 2.2
            col = r.choice(("#b9c4cc", "#c9b8a4", "#8fa2b0"))
            m.box("fabric", (hx, hy, hz - .45), (.55, .03, .9), math.degrees(math.atan2(by - ay, bx - ax)), col)


def build(cell, m, lod):
    r = rng(cell, "details")
    _paths(m, cell, r, lod)
    _aprons(m, cell, r, lod)
    _playground(m, cell, r, lod)
    if lod == 0:
        _clotheslines(m, cell, r)


def place(cell):
    """Playground equipment, benches, bins, garage containers, gully table."""
    z = lambda x, y: ground(x, y)
    # --- playground of ДГ „Зорница", the open plot south of the wing
    yield "furniture/swing", -4088.0, -497.0, z(-4088.0, -497.0), 15.0, 1.0
    yield "furniture/slide", -4071.0, -496.5, z(-4071.0, -496.5), 160.0, 1.0
    yield "furniture/climbing_frame", -4070.0, -485.5, z(-4070.0, -485.5), 90.0, 1.0
    yield "furniture/seesaw", -4077.5, -485.0, z(-4077.5, -485.0), 25.0, 1.0
    yield "furniture/bench", -4084.5, -483.0, z(-4084.5, -483.0), 180.0, 1.0
    yield "furniture/bench_iron", -4076.0, -483.2, z(-4076.0, -483.2), 170.0, 1.0
    yield "furniture/bin_steel", -4082.3, -482.6, z(-4082.3, -482.6), 0.0, 1.0
    # --- benches by the lamp on Фиданка and by the kindergarten corner
    yield "furniture/bench_iron", -4116.6, -470.8, z(-4116.6, -470.8), 100.0, 1.0
    yield "furniture/bench", -4104.6, -477.5, z(-4104.6, -477.5), 265.0, 1.0
    # --- the gully: a place to sit by the stream road
    yield "furniture/picnic_table", -4160.5, -540.0, z(-4160.5, -540.0), 35.0, 1.0
    yield "furniture/bench", -4158.6, -541.6, z(-4158.6, -541.6), 215.0, 1.0
    # --- waste containers at the ends of the garage rows, out of the doors' way
    yield "furniture/container", -4111.8, -483.8, z(-4111.8, -483.8), 8.0, 1.0
    yield "furniture/container_green", -4110.9, -482.5, z(-4110.9, -482.5), 6.0, 1.0
    yield "furniture/trashbag", -4110.4, -483.4, z(-4110.4, -483.4), 40.0, 1.0
    yield "furniture/container", -4157.6, -446.0, z(-4157.6, -446.0), 95.0, 1.0
    yield "furniture/trashbag", -4156.9, -447.1, z(-4156.9, -447.1), 0.0, .9