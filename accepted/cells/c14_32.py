"""c14_32 — the old Nadezhda village: detached and semi-detached houses from
1913 to the 1970s, gardens, narrow streets.

Place details the shared modules do not know about: clotheslines in the
backyards (two posts, sagging wires, a bit of laundry), worn gravel paths from
each gate to the pavement, and a few benches on the pavements. Every piece is
validated against the traffic lanes and the building footprints, so nothing
ends up in the road or inside a house.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = .09                  # above the yard/grass drape (+.06), below the lane-check floor (.2)
PATH_TINT = "#c6c0b2"
LAUNDRY = ["#cfd3d6", "#93a7bb", "#c9c2b0", "#8ba392", "#d6cfc4"]   # sun-faded, never bright

# clotheslines in the backyards: (x, y, angle deg, length m)
LINES = [
    (1042, 4912, 15, 6.0), (1064, 4932, -25, 5.5),
    (1140, 4895, 70, 6.0), (1178, 4845, 5, 7.0),
    (1108, 4905, 95, 5.0), (1128, 4862, 40, 5.0),
    (1095, 4868, -10, 6.0), (1188, 4958, 60, 5.0),
]
# benches on the public pavements, facing the street: (x, y, rot or None = face the
# nearest road, prop). Yards are skipped: the generated garden fences hide them.
BENCHES = [
    (1161.0, 4970.0, None, "furniture/bench"),
    (1149.0, 4851.5, None, "furniture/bench_iron"),
    (1002.0, 4950.5, None, "furniture/bench"),
    (1141.5, 4838.0, None, "furniture/bench_iron"),
    (1180.5, 4869.5, None, "furniture/bench"),
    (1137.0, 4950.5, None, "furniture/bench_iron"),
    (1077.0, 4902.5, None, "furniture/bench"),
    (1111.5, 4934.0, None, "furniture/bench"),
]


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


def dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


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
                  ("grass", .06), ("yard", .06), ("wood", .06), ("parking", 0.0)):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return ground(x, y) + dz
    return ground(x, y)


def clothesline(m, x, y, ang, L, rr, lod):
    """Two wooden posts, sagging wire(s), a bit of laundry between them."""
    z0 = ground(x, y)
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)                 # along the line
    dx, dy = ux * L / 2, uy * L / 2
    for s in (-1, 1):
        m.box("wood", (x + s * dx, y + s * dy, z0 + .9), (.07, .07, 1.8), ang, bottom=False)
    if lod:
        m.tube("metal_dark", [(x - dx, y - dy, z0 + 1.7), (x + dx, y + dy, z0 + 1.7)], .008, 4)
        return
    h1, sag1, h2, sag2 = 1.72, .12, 2.04, .16
    m.tube("metal_dark", [(x - dx, y - dy, z0 + h1), (x, y, z0 + h1 - sag1), (x + dx, y + dy, z0 + h1)], .008, 4)
    m.tube("metal_dark", [(x - dx, y - dy, z0 + h2), (x, y, z0 + h2 - sag2), (x + dx, y + dy, z0 + h2)], .008, 4)
    for _ in range(rr.randint(2, 4)):                 # hanging laundry, lower wire only
        t = rr.uniform(.15, .85)
        px = x - dx + 2 * dx * t; py = y - dy + 2 * dy * t
        w = rr.uniform(.5, .85); h = rr.uniform(.6, .95)
        zt = z0 + h2 - sag2 * (1 - (2 * t - 1) ** 2) - .01
        hw = ux * w / 2
        dbl(m, "fabric", (px - hw, py - uy * w / 2, zt), (px + hw, py + uy * w / 2, zt),
            (px + hw, py + uy * w / 2, zt - h), (px - hw, py - uy * w / 2, zt - h),
            rr.choice(LAUNDRY))


def gate_paths(m, S, cb, lane, hs, rr):
    """Worn gravel from each gate (yard edge closest to the pavement) into the yard."""
    pav = S.get("pavement")
    yards = S.get("yard")
    if pav is None or pav.is_empty or yards is None or yards.is_empty: return
    for g in (yards.geoms if yards.geom_type.startswith("Multi") else [yards]):
        if g.area < 150: continue
        gate = min(g.exterior.coords, key=lambda p: pav.distance(Point(p)))
        inner = g.representative_point()
        line = LineString([gate, (gate[0] + (inner.x - gate[0]) * .55, gate[1] + (inner.y - gate[1]) * .55)])
        path = line.buffer(.7, cap_style=2).intersection(g).intersection(cb)
        if path.is_empty or path.area < 1.5: continue
        m.drape("gravel", path, PATH_DZ, 3, PATH_TINT)


# ---- the cell ---------------------------------------------------------------

def build(cell, m, lod):
    S = surfaces(cell)
    rr = rng(cell, "detail")
    cb = cell_box(cell)
    lane, hs = hazards(cell)
    x0, y0, x1, y1 = cb.bounds
    for x, y, ang, L in LINES:
        if not (x0 + 1 <= x <= x1 - 1 and y0 + 1 <= y <= y1 - 1): continue
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        ok = True
        for s in (-1, 1):                              # both posts clear of road and houses
            a = math.radians(ang)
            px, py = x + s * math.cos(a) * L / 2, y + s * math.sin(a) * L / 2
            if lane.contains(Point(px, py)) or hs.contains(Point(px, py)): ok = False
        if not ok: continue
        clothesline(m, x, y, ang, L, rr, lod)
    gate_paths(m, S, cb, lane, hs, rr)


def place(cell):
    S = surfaces(cell)
    lane, hs = hazards(cell)
    near = cell_box(cell).buffer(30)
    rl = [R.line(r) for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    for x, y, rot, name in BENCHES:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p): continue
        if not any((S.get(k) is not None and not S.get(k).is_empty and S.get(k).contains(p))
                   for k in ("pavement", "path_paved")): continue
        if rot is None and rl:                         # face the nearest road
            ln = min(rl, key=lambda l: l.distance(p)); q = ln.interpolate(ln.project(p))
            rot = math.degrees(math.atan2(q.y - y, q.x - x))
        rot = 0.0 if rot is None else rot
        yield name, x, y, site_z(x, y, S), rot, 1.0