"""Cell c05_01 - Pirin / Kazbek / Mur / Bela liliya (Borovo, 2000s blocks + old brick row).

What people leave behind between the blocks: worn soil desire-lines from the
staircase doors to the pavement, gravel aprons at the doors, a worn court in
front of the garage row, flowerbeds beside a few house doors, and a couple of
benches and bins where the data has none. The map data already has the roads,
trees, lamps, fences, playground and the container groups; this module only
adds what walks itself into the grass.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c05_01"
PATH_DZ = .09                    # worn soil sits just above the grass
FLOWERS = ["#8a4a44", "#9a7a3a", "#b8b0a0", "#6a5a78", "#9a5a3a", "#8a3a50"]
BOX = None

def box():
    global BOX
    if BOX is None: BOX = cell_box(CELL)
    return BOX

_L = _H = None

def lanes():
    global _L
    if _L is None:
        near = cell_box(CELL).buffer(30)
        gs = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
        _L = shapely.union_all(gs) if gs else shapely.Point(1e7, 1e7)
    return _L

def houses():
    global _H
    if _H is None:
        near = cell_box(CELL).buffer(30)
        _H = shapely.union_all([Polygon(b["ring"]).buffer(-.3)
                                for b in D.buildings if Polygon(b["ring"]).intersects(near)])
    return _H

def ok(x, y, pad=.6):
    """True where small things may stand: out of the lanes and out of the buildings."""
    p = Point(x, y)
    return (not lanes().buffer(pad).intersects(p)) and (not houses().contains(p))

def circle(x, y, r, n=12):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]

def dbl(m, mat, A, B, C, D, color=None):
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)

def clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)

# ------------------------------------------------------------ geometry helpers

def outward(b, i):
    """Outward unit normal of ring edge i (rings are counter-clockwise)."""
    ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    return dy / L, -dx / L

def door_pt(b, e, gap=.5):
    """A point just outside the door of entrance record e, plus the outward normal."""
    ring = b["ring"]; ed = b["edges"][e["edge"]]; i = ed["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    t = min(max(e.get("at", ed["len"] / 2), .6), ed["len"] - .6) / ed["len"]
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = outward(b, i)
    return x + nx * gap, y + ny * gap, nx, ny

def near_road(x, y, rad=45):
    """Nearest drivable road point within rad (footway excluded: cars park there not)."""
    best, bp = rad, None
    for r in R.drivable():
        L = R.line(r)
        if not (-830 < L.centroid.x < -570 and -1630 < L.centroid.y < -1170): continue
        d = L.distance(Point(x, y))
        if d < best:
            best = d; bp = L.interpolate(L.project(Point(x, y)))
    return bp, best

def worn(m, name, pts, width, lod):
    """A worn soil path along a polyline, cut where a road or a building runs over it."""
    r = rng(CELL, name)
    line = LineString(pts)
    n = max(2, int(line.length / 4.5))
    s = [line.interpolate(t, normalized=True) for t in [k / (n - 1) for k in range(n)]]
    out = []
    for k, p in enumerate(s):
        if k in (0, n - 1): out.append((p.x, p.y)); continue
        q0, q1 = s[k - 1], s[k + 1]
        ux, uy = q1.x - q0.x, q1.y - q0.y; L = math.hypot(ux, uy) or 1
        w = r.uniform(-.5, .5)
        out.append((p.x - uy / L * w, p.y + ux / L * w))
    g = LineString(out).buffer(width / 2, cap_style=1, join_style=2)
    g = g.difference(lanes().buffer(.35)).difference(houses()).intersection(box())
    step = 2 if not lod else 8
    for p in shapely.get_parts(g):
        if p.geom_type == "Polygon" and p.area > 1.5:
            m.drape("soil", p, PATH_DZ, step)

def apron(m, x, y, rr, mat="soil", color=None):
    g = Point(x, y).buffer(rr, resolution=3).difference(lanes().buffer(.35)).difference(houses()).intersection(box())
    if not g.is_empty: m.drape(mat, g, PATH_DZ, 2, color)

def flowerbed(m, x, y, w, h, ang, r):
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    if not all(ok(px, py, .3) for px, py in ring): return
    m.drape("soil", Polygon(ring), .09, 2)
    z = ground(x, y) + .09
    for _ in range(r.randint(8, 14)):
        u, v = r.uniform(-w / 2 + .15, w / 2 - .15), r.uniform(-h / 2 + .1, h / 2 - .1)
        clump(m, x + u * ca - v * sa, y + u * sa + v * ca, z, r.uniform(.28, .45), r.uniform(.14, .26), r.choice(FLOWERS))

def door_bed(m, bid, side, r):
    """A flowerbed beside (never in front of) the street door of a building."""
    b = D.by_id[bid]; e = b.main_edge(); ring = b["ring"]; i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = outward(b, i)
    t = .5 + side * .3
    flowerbed(m, p[0] + ux * L * t + nx * 1.5, p[1] + uy * L * t + ny * 1.5,
              1.5, .8, math.atan2(uy, ux), r)

# ------------------------------------------------------------ the doors that get worn paths
# (building id, path width). The line runs door -> nearest drivable road point.
DOORS = [
    ("w305841204", 1.2),    # Pirin 36, the 7-floor brick block
    ("w305841205", 1.2),    # Kazbek 53, the U
    ("w166217322", 1.1),    # Pirin 28, shops on the ground
    ("w825146967", 1.4),    # Fantastic, Pirin 51A
    ("w305841220", 1.1),    # Pirin 45
    ("w313240951", 1.1),    # Rodopski izvor 62A
    ("w166214663", 1.1),    # Mur 7
    ("w1242858738", 1.0),   # Mur 13
]

def build(cell, m, lod):
    r = rng(cell)
    for bid, w in DOORS:
        b = D.by_id[bid]
        if not b["entrances"]: continue
        x, y = door_pt(b, b["entrances"][0])[:2]
        bp, d = near_road(x, y)
        if bp is None or d > 32: continue
        worn(m, bid, [(x, y), ((x + bp.x) / 2, (y + bp.y) / 2), (bp.x, bp.y)], w, lod)
        if not lod: apron(m, x, y, 1.5)
    # worn court in front of the garage row (Pirin 49): soil, gravel between the doors
    b = D.by_id["w305841213"]
    ring = Polygon(b["ring"])
    g = ring.buffer(3.5).difference(ring).difference(houses()).difference(lanes().buffer(.3)).intersection(box())
    if not g.is_empty: m.drape("soil", g, .08, 3)
    # the playground: a bare worn ring where the parents stand
    apron(m, -621, -1282, 4.2, "gravel", "#b6ada0")
    apron(m, -626.5, -1288, 1.8)
    # flowerbeds beside four doors along Pirin and Mur
    for i, (bid, side) in enumerate((("w363192028", 1), ("w166216384", -1), ("w1218645608", 1), ("w305841201", -1))):
        door_bed(m, bid, side, rng(cell, f"bed{i}"))
    # two little beds by the supermarket door
    b = D.by_id["w825146967"]
    if b["entrances"]:
        x, y, nx, ny = door_pt(b, b["entrances"][0], 1.6)
        e = b["edges"][b["entrances"][0]["edge"]]
        for s in (-1, 1):
            flowerbed(m, x - ny * s * 2.4, y + nx * s * 2.4, 1.2, .7,
                      math.atan2(e["normal"][1], e["normal"][0]), rng(cell, f"sup{s}"))

# ------------------------------------------------------------ place

def place(cell):
    def z(x, y, extra=.0): return ground(x, y) + extra
    # the point playground on the yard: a small set on its gravel apron
    for name, x, y, rot in (("swing", -623.5, -1280.5, 90), ("slide", -618.5, -1284.0, 200),
                            ("climbing_frame", -621.5, -1285.5, 15), ("seesaw", -618.5, -1279.0, 40)):
        if ok(x, y, .8): yield "furniture/" + name, x, y, z(x, y, .09), rot, .9
    # benches: one at the playground, two under the trees on Pirin, one by Mur 7
    for x, y, rot in ((-625.5, -1285.5, 120), (-628, -1277, 300),
                      (-733, -1283.5, 90), (-698.5, -1287.5, 20),
                      (-780, -1352, 180)):
        if ok(x, y, .8): yield "furniture/bench", x, y, z(x, y, .1), rot, 1.0
    # bins: supermarket door, playground, the Pirin 36 stair door
    for x, y in ((-696.5, -1322.5), (-623.5, -1284.5), (-664, -1287.5)):
        if ok(x, y, .5): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0
    # a bin by the garage court entrance
    if ok(-720.5, -1233.5, .5): yield "furniture/bin_stone", -720.5, -1233.5, z(-720.5, -1233.5), 30, 1.0