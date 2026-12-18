"""c14_31 — the depot behind Han Kubrat: warehouses, service roads, the rail
yard with its switches and level crossings.

Place details the shared modules do not know about: oil-stained aprons in
front of the warehouse doors, a couple of concrete wheel stops, waste
containers and a line of bollards protecting the paved footway. Everything is
kept out of the traffic lanes; the rails, sleepers and the industrial ground
itself are already built by the shared modules.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

OIL_TINT = "#57544e"           # darkens the gravel into a stained patch
OIL_DZ = .012

# oil stains on the aprons: (cx, cy, r, squash, angle deg)
OIL = [
    (1133, 4737, 1.8, .6, 10), (1141, 4736, 1.1, .8, -25),
    (1160, 4699, 2.0, .5, 0), (1070, 4738, 1.6, .6, 30),
    (1162, 4664, 1.3, .7, -15), (1125, 4772, 1.4, .5, 5),
]
# wheel stops near the warehouse aprons: (x, y, angle deg)
STOPS = [(1128, 4734, 0), (1157, 4696, 0), (1064, 4736, 0)]
# props: containers by the doors, bollards along the footway, a couple of bags
CONTAINERS = [
    (1126, 4737, 90, "furniture/container"), (1141, 4735, 90, "furniture/container_green"),
    (1157, 4698, 0, "furniture/container"), (1063, 4739, 0, "furniture/container"),
    (1163, 4663, 0, "furniture/container_green"),
]
BOLLARDS = [(1102 + 10 * k, 4775.5) for k in range(5)]
BAGS = [(1130, 4738), (1066, 4740)]


# ---- helpers (copied, this file stands alone) --------------------------------

def blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    """Soft noisy ellipse polygon."""
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def hazards(cell):
    """(traffic lanes, buildings) the way the checker sees them."""
    near = cell_box(cell).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def site_z(x, y, S):
    """Ground z plus the drape height of the surface the point stands on."""
    p = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13),
                  ("grass", .06), ("yard", .06), ("industrial", .0), ("parking", 0.0)):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return ground(x, y) + dz
    return ground(x, y)


# ---- the cell ---------------------------------------------------------------

def build(cell, m, lod):
    S = surfaces(cell)
    rr = rng(cell, "detail")
    cb = cell_box(cell)
    lane, hs = hazards(cell)
    for cx, cy, r, sq, ang in OIL:
        g = blob(cx, cy, r, rr, n=9, wob=.35, sq=sq, ang=math.radians(ang)).intersection(cb)
        if g.is_empty: continue
        m.drape("gravel", g, OIL_DZ, 3, OIL_TINT)
    if lod: return
    for x, y, ang in STOPS:                            # 1.5 m concrete wheel stop
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        m.box("concrete", (x, y, ground(x, y) + .07), (1.5, .2, .14), ang, color="#a5a29b", bottom=False)


def place(cell):
    S = surfaces(cell)
    lane, hs = hazards(cell)
    spots = [(x, y, rot, name) for x, y, rot, name in CONTAINERS]
    spots += [(x, y, 0, "furniture/bollard") for x, y in BOLLARDS]
    spots += [(x, y, 0, "furniture/trashbag") for x, y in BAGS]
    for x, y, rot, name in spots:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p): continue
        yield name, x, y, site_z(x, y, S), rot, 1.0