"""Cell c05_00 - Rodopski izvor / Mur / Bogomil Rainov (Borovo): 1970s brick rows,
2000s blocks along the izvor, two warehouses and the wood on the south-west.

Quiet additions only: worn soil desire-lines from the doors to the pavement,
gravel aprons where the doors meet the ground, flowerbeds beside the house
doors along Rodopski izvor, a worn yard in front of the Mur 15 warehouse and
the small clearing by the picnic table. The map data already has the roads,
the trees (the wood), the lamps and the gates; this adds what people leave
behind.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c05_00"
PATH_DZ = .09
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
    p = Point(x, y)
    return (not lanes().buffer(pad).intersects(p)) and (not houses().contains(p))

def dbl(m, mat, A, B, C, D, color=None):
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)

def clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)

def outward(b, i):
    ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    return dy / L, -dx / L

def door_pt(b, e, gap=.5):
    ring = b["ring"]; ed = b["edges"][e["edge"]]; i = ed["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    t = min(max(e.get("at", ed["len"] / 2), .6), ed["len"] - .6) / ed["len"]
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = outward(b, i)
    return x + nx * gap, y + ny * gap

def near_road(x, y, rad=45):
    best, bp = rad, None
    for r in R.drivable():
        L = R.line(r)
        if not (-830 < L.centroid.x < -570 and -1630 < L.centroid.y < -1170): continue
        d = L.distance(Point(x, y))
        if d < best:
            best = d; bp = L.interpolate(L.project(Point(x, y)))
    return bp, best

def worn(m, name, pts, width, lod):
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
    b = D.by_id[bid]; e = b.main_edge(); ring = b["ring"]; i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = outward(b, i)
    t = .5 + side * .3
    flowerbed(m, p[0] + ux * L * t + nx * 1.5, p[1] + uy * L * t + ny * 1.5,
              1.5, .8, math.atan2(uy, ux), r)

# doors that get a worn line to the nearest road (no entrance records: use the
# street-facing wall at 40% of its length)
DOORS = [
    ("w166215454", 1.1),    # Rodopski izvor 64
    ("w166214261", 1.1),    # Rodopski izvor 64A
    ("w174758698", 1.0),    # Rodopski izvor 64D
    ("w305842757", 1.1),    # Mur 10A
    ("w166216989", 1.2),    # Rodopski izvor 64G
    ("w313239257", 1.1),    # Mur 3
]
HOUSE_BEDS = ["w174758721", "w166216732", "w305842759", "w174758691", "w305842746"]

def wall_pt(b, t=.4, gap=.5):
    """Point outside the middle-ish of the building's street wall."""
    e = b.main_edge(); ring = b["ring"]; i = e["i"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    nx, ny = outward(b, i)
    return x + nx * gap, y + ny * gap

def build(cell, m, lod):
    for bid, w in DOORS:
        b = D.by_id[bid]
        x, y = door_pt(b, b["entrances"][0])[:2] if b["entrances"] else wall_pt(b)[:2]
        bp, d = near_road(x, y)
        if bp is None or d > 32: continue
        worn(m, bid, [(x, y), ((x + bp.x) / 2, (y + bp.y) / 2), (bp.x, bp.y)], w, lod)
        if not lod: apron(m, x, y, 1.4)
    # flowerbeds beside the house doors along Rodopski izvor
    for i, bid in enumerate(HOUSE_BEDS):
        door_bed(m, bid, 1 if i % 2 else -1, rng(cell, f"bed{i}"))
    # worn yard in front of the Mur 15 warehouse (loading, weeds, gravel)
    b = D.by_id["w1138095293"]
    ring = Polygon(b["ring"])
    g = ring.buffer(4).difference(ring).difference(houses()).difference(lanes().buffer(.3)).intersection(box())
    if not g.is_empty: m.drape("gravel", g, .08, 4, "#b3aa9c")
    # same for the small Mur 28 warehouse
    b = D.by_id["w305842745"]
    ring = Polygon(b["ring"])
    g = ring.buffer(3).difference(ring).difference(houses()).difference(lanes().buffer(.3)).intersection(box())
    if not g.is_empty: m.drape("soil", g, .08, 4)
    # the clearing by the picnic table: worn soil where the grass is gone
    apron(m, -646, -1419, 4.5)
    # a worn line from the bench to the pavement
    bp, d = near_road(-682, -1447)
    if bp is not None and d < 25:
        worn(m, "bench", [(-682, -1447), (bp.x, bp.y)], 1.0, lod)

def place(cell):
    def z(x, y, extra=.0): return ground(x, y) + extra
    # a bench by the izvor pavement and one at the warehouse yard
    for x, y, rot in ((-663.5, -1447.5, 90), (-679, -1404, 200)):
        if ok(x, y, .8): yield "furniture/bench", x, y, z(x, y, .1), rot, 1.0
    # bins: vending machine, izvor 64 door, the clearing
    for x, y in ((-612, -1481.5), (-666.5, -1502), (-644.5, -1417.5)):
        if ok(x, y, .5): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0
    # bike rack by Mur 10A shops
    if ok(-690.5, -1449.5, .6): yield "furniture/bike_rack", -690.5, -1449.5, z(-690.5, -1449.5), 90, 1.0