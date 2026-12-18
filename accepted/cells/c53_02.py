"""c53_02: the Пазар „Дружба 1" rows and the Градина Дружба garden.

Hand-made details: worn gravel footpaths across the garden grass, two kerbed
flowerbeds by the footway crossings, a paved landing by бл. 33, produce tables
and crates in front of the shop rows. Plus benches, bins and bike racks that
the map data does not carry.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c53_02"
# ---- sizes (m)
PATH_W = 2.5          # worn garden path
PATH_DZ = .09         # gravel stands this far above the terrain (grass top is .06)
KERB_H = .16
FLOWERS = ["#8a3a3a", "#a8853b", "#c8c0a8", "#6a5a8a", "#b06a3b", "#94405a", "#8a7a3b"]
GREENS = ("#5f7048", "#6a7a50", "#55644a")
PAV_DZ = .12

_DZ = {"pavement": .13, "path_paved": .13, "carriageway": 0.0, "parking": 0.0,
       "grass": .06, "wood": .06, "yard": .06, "pitch": .04, "playground": .06}


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("pavement", "path_paved", "carriageway", "parking", "building", "pitch", "playground", "wood", "grass", "yard"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)


def _free(cell, hs, x, y, margin=.4):
    """True where a person-sized object may stand: out of the lanes and out of buildings."""
    if R.in_lane(x, y, margin): return False
    if hs.contains(Point(x, y)): return False
    return True


def _obstacles(cell):
    """union of building footprints near the cell, for the place() checks"""
    bx = cell_box(cell).buffer(30)
    return unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)])


def dbl(m, mat, A, B, C, Dq, color=None):
    m.tri(mat, [A, B, C, A, C, Dq, C, B, A, Dq, C, A], None, color)


def clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _path(m, sf, cut, line, w=PATH_W, dz=PATH_DZ, mat="gravel", color=None):
    g = LineString(line).buffer(w / 2, cap_style=2, join_style=2).difference(cut)
    if g.area < 4: return
    m.drape(mat, g, dz, 4, color or "#cfc9be")


def build(cell, m, lod):
    if lod: return                                     # far away the garden reads fine without extras
    sf = _sf(cell)
    bx = cell_box(cell)
    # everything a path or table must stay off
    driv = unary_union([R.line(r).buffer(r["width"] / 2 + .1, cap_style=2)
                        for r in D.in_cell("roads", cell) if r["kind"] in ("residential", "service", "pedestrian") and len(r["pts"]) > 1])
    cut = unary_union([sf[k] for k in ("carriageway", "parking", "building") if sf.get(k) is not None and not sf[k].is_empty] + [driv])
    shapely.prepare(cut)

    r = rng(cell, "paths")
    # ---- worn gravel desire lines across the garden: a Y from the market row's south-east
    #      end (one arm to the pitches, one to the east footway) plus two short spurs.
    #      Lines checked against the mapped surfaces: they stay on grass.
    _path(m, sf, cut, [(8889, -1130), (8895, -1140), (8903, -1150), (8916, -1166), (8928, -1180)])
    _path(m, sf, cut, [(8892, -1129), (8910, -1132), (8928, -1137), (8946, -1143), (8960, -1151), (8965, -1158)])
    _path(m, sf, cut, [(8889, -1150), (8868, -1160), (8851, -1172)], w=1.8)      # west to the pitches
    _path(m, sf, cut, [(8922, -1114), (8908, -1099), (8897, -1086)], w=1.8)      # north to the shop rows

    # ---- two flowerbeds where the desire lines meet the footways
    for (cx, cy, rr) in ((8899.0, -1125.0, 2.6), (8951.0, -1170.0, 2.8)):
        bed = Point(cx, cy).buffer(rr, 18)
        if not (sf.get("grass") and shapely.covers(sf["grass"], Point(cx, cy))): continue
        bed = bed.difference(cut)
        if bed.area < 6: continue
        m.drape("soil", bed, .12, 4, "#7d6a55")
        ring = list(bed.exterior.coords) if bed.geom_type == "Polygon" else None
        if ring:
            m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)], ring, closed=True,
                    z=lambda xs, ys: ground(xs, ys), caps=False, color="#a29c92")
        inner = bed.buffer(-.25)
        x0, y0, x1, y1 = inner.bounds

        def inbed():
            for _ in range(6):
                fx, fy = r.uniform(x0, x1), r.uniform(y0, y1)
                if inner.contains(Point(fx, fy)): return fx, fy
            return None

        for k in range(int(inner.area / .4)):                     # leafy base so the bed reads as planted
            pt = inbed()
            if pt: clump(m, pt[0], pt[1], float(ground(*pt)) + .12, r.uniform(.45, .75), r.uniform(.12, .2), r.choice(GREENS))
        for g in range(r.randint(5, 8)):                          # flowers in loose groups, one colour each
            pt = inbed()
            if not pt: continue
            col = r.choice(FLOWERS)
            for k in range(r.randint(3, 6)):
                fx, fy = pt[0] + r.uniform(-.9, .9), pt[1] + r.uniform(-.9, .9)
                if inner.contains(Point(fx, fy)):
                    clump(m, fx, fy, float(ground(fx, fy)) + .12, r.uniform(.28, .46), r.uniform(.2, .34), col)

    # ---- paved landing by the бл. 33 entrance (west side of the block)
    b33 = D.by_id["w167327162"]
    me = max(range(len(b33.ring)), key=lambda i: math.dist(b33.ring[i], b33.ring[(i + 1) % len(b33.ring)]))
    p, q = b33.ring[me], b33.ring[(me + 1) % len(b33.ring)]
    L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx                                             # outward normal of a ccw ring
    if nx < 0: nx, ny = -nx, -ny
    cx, cy = (p[0] + q[0]) / 2 + nx * 2.6, (p[1] + q[1]) / 2 + ny * 2.6
    pad = Point(cx, cy).buffer(4.2, 12).intersection(bx).difference(cut)
    if pad.area > 8: m.drape("paving", pad, PAV_DZ, 4)

    if lod: return
    # ---- produce tables and crates in front of the shop rows: in front of each
    #      facade that opens onto pavement or grass, clear of buildings and lanes
    hs = _obstacles(cell)

    def clear(x, y, rad):
        if not _free(cell, hs, x, y, .5): return False
        for a in range(0, 360, 60):
            if not _free(cell, hs, x + rad * math.cos(math.radians(a)), y + rad * math.sin(math.radians(a)), .5): return False
        return True

    r2 = rng(cell, "market")
    for bid in ("w339599979", "w339599977", "w339599976", "w339599981", "w339599982", "w318354086", "w467662528", "w467662540"):
        b = D.by_id[bid]
        me = b.main_edge()["i"]
        p, q = b.ring[me], b.ring[(me + 1) % len(b.ring)]
        L = math.dist(p, q); dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        for t in (.3, .7):
            x, y = p[0] + dx * L * t + nx * 2.6, p[1] + dy * L * t + ny * 2.6
            if _cls(sf, x, y) not in ("pavement", "path_paved", "grass"): continue
            if not clear(x, y, 1.2): continue
            _table(m, x, y, _z(sf, x, y), math.degrees(math.atan2(dy, dx)) + r2.uniform(-6, 6), r2)
            if r2.random() < .5:                       # a stack of empty crates beside it
                cx, cy = x - nx * .4 + dx * 1.4, y - ny * .4 + dy * 1.4
                if clear(cx, cy, .5):
                    m.box("wood", (cx, cy, _z(sf, cx, cy) + .16), (.4, .3, .32), r2.uniform(0, 90), color="#7a6a52")


def _table(m, x, y, z, rot, r):
    """wooden produce table 1.7 x .75 with a couple of crates on it"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("wood", (x, y, z + .76), (1.7, .75, .05), rot)
    for u in (-.7, .7):
        m.box("wood", (x + u * ca, y + u * sa, z + .37), (.07, .62, .74), rot)
    for k in range(r.randint(1, 3)):
        u = r.uniform(-.55, .55); v = r.uniform(-.15, .15)
        c = r.choice(["#7a6a52", "#5f6e63", "#8a8578", "#6a5f70"])
        m.box("wood", (x + u * ca - v * sa, y + u * sa + v * ca, z + .94), (.42, .32, .3), rot + r.uniform(-14, 14), color=c)


def place(cell):
    sf = _sf(cell)
    hs = _obstacles(cell)
    r = rng(cell, "props")
    taken = [(p["x"], p["y"]) for k, lst in D.points.items() if k in ("tree", "light_pole", "recycling", "waste_disposal", "bench") for p in lst if p["cell"] == cell]

    def free(x, y, d=2.2):
        if not _free(cell, hs, x, y, .35): return False
        return all(math.dist((x, y), t) > d for t in taken)

    # benches along the new garden paths, facing the path
    lines = [[(8889, -1130), (8895, -1140), (8903, -1150), (8916, -1166), (8928, -1180)],
             [(8892, -1129), (8910, -1132), (8928, -1137), (8946, -1143), (8960, -1151), (8965, -1158)]]
    for li, line in enumerate(lines):
        ls = LineString(line); s = 14.0
        while s < ls.length - 6:
            p = ls.interpolate(s); q = ls.interpolate(min(s + 1, ls.length))
            tx, ty = q.x - p.x, q.y - p.y; n = math.hypot(tx, ty) or 1
            side = 1.9 * (1 if (li + int(s)) % 2 else -1)
            x, y = p.x - ty / n * side, p.y + tx / n * side
            if free(x, y):
                rot = math.degrees(math.atan2(-ty, -tx)) + r.uniform(-6, 6)     # +x points at the path
                nm = "furniture/bench_iron" if r.random() < .4 else "furniture/bench"
                yield nm, x, y, _z(sf, x, y), rot, .92 + .16 * r.random()
            s += 17.0

    # a bench by the playground and by the parking
    for (x, y, rot) in ((8971.5, -1180.0, 200), (8941.0, -1128.0, 90), (8935.0, -1167.5, 170)):
        if free(x, y): yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-5, 5), 1.0

    # litter bins at the busy corners
    for (x, y) in ((8952.5, -1104.0), (8964.0, -1158.5), (8972.0, -1176.0), (8872.0, -1136.0)):
        if free(x, y, 1.6): yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0

    # bike racks by the market footway
    for (x, y, rot) in ((8866.0, -1082.5, 15), (8848.0, -1076.0, -35), (8835.0, -1073.0, 120)):
        if free(x, y, 1.8): yield "furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0

    # two picnic tables in the wood by the parking
    for (x, y) in ((8977.0, -1108.0), (8982.0, -1096.0)):
        if free(x, y, 2.6): yield "furniture/picnic_table", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0