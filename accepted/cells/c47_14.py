"""Cell c47_14 (Hristo Botev southwest, the old village part: numbered lanes 505/508/514).

Hand-made details:
  - the school yard of 94. SU "Dimitar Strashimirov": a bar-and-rail fence around
    the mapped school grounds with a gate in front of the main entrance, a paved
    front path from the gate to the door, two flower beds beside it, a bench and
    a bin inside;
  - village yards: clothes lines with washed linen, a bench under the street trees.
Sizes in metres, everything follows the terrain.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FENCE_H = 1.8            # bar fence height
POST_STEP = 2.75         # fence posts
BAR_STEP = 0.55          # vertical bars
GATE_W = 3.0             # gate opening
PATH_W = 2.0             # school front path width
BED = (2.2, 0.9)         # flower bed length / width
FENCE_COL = "#8d9499"    # grey-green metal, the standard Sofia school fence
RAIL_COL = "#7c8388"

SCHOOL = "w166205995"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _cls(x, y, sf):
    """Ground class of a point (first matching surface)."""
    for k in ("building", "cut", "carriageway", "pavement", "pitch", "path_paved",
              "path_unpaved", "parking", "grass", "yard", "bare", "playground", "flowerbed"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return "yard"


def _school_fence(cell):
    """Fence outline of the mapped school grounds, the entrance door, its outward
    normal and the gate point in front of the door."""
    areas = [Polygon(a["ring"]) for a in D.in_cell("areas", cell)
             if a["kind"] in ("amenity=school", "leisure=pitch")]
    b = D.by_id[SCHOOL]
    bld = Polygon(b["ring"])
    poly = shapely.union_all(areas + [bld])
    if poly.geom_type != "Polygon": poly = max(_polys(poly), key=lambda g: g.area)
    cb = cell_box(cell)
    poly = poly.intersection(SBox(*cb.bounds if hasattr(cb, "bounds") else cb)).buffer(-.4, join_style=2)
    if poly.geom_type != "Polygon": poly = max(_polys(poly), key=lambda g: g.area)
    # the door: middle of the long free side that faces a street
    e = [e for e in b["edges"] if e["party"] < .5 and e.get("road")]
    e = max(e, key=lambda e: e["len"]) if e else b["edges"][0]
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    door = Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    nx, ny = e["normal"]
    line = shapely.geometry.LineString(poly.exterior.coords)
    target = Point(door.x + nx * 12, door.y + ny * 12)
    gate = line.interpolate(line.project(target))
    return poly, bld, door, gate, (nx, ny)


def _fence(m, poly, gate, lod, bld_near):
    line = shapely.geometry.LineString(poly.exterior.coords)
    L = line.length
    s = line.project(gate)
    in_gap = lambda t: abs(((t - s + L / 2) % L) - L / 2) < GATE_W / 2
    runs, cur = [], []
    n = max(8, int(L / POST_STEP))
    for i in range(n + 1):
        t = i * L / n
        pt = line.interpolate(t)
        if in_gap(t) or bld_near.contains(Point(pt.x, pt.y)):
            if len(cur) > 1: runs.append(cur)
            cur = []
        else:
            cur.append((pt.x, pt.y))
    if len(cur) > 1: runs.append(cur)
    if lod:
        for run in runs:
            for a, b2 in zip(run[:-1], run[1:]):
                za, zb = ground(*a), ground(*b2)
                m.quad("flat", (a[0], a[1], za), (b2[0], b2[1], zb),
                       (b2[0], b2[1], zb + FENCE_H), (a[0], a[1], za + FENCE_H), color=FENCE_COL)
        return
    for run in runs:
        zs = [ground(x, y) for x, y in run]
        for (x, y), z in zip(run, zs):                       # posts
            m.box("metal_dark", (x, y, z + 1.0), (.09, .09, 2.0), 0, RAIL_COL)
        m.tube("metal", [(x, y, z + FENCE_H - .08) for (x, y), z in zip(run, zs)], .03, 4, RAIL_COL)
        m.tube("metal", [(x, y, z + .45) for (x, y), z in zip(run, zs)], .03, 4, RAIL_COL)
        for a, b2, za, zb in zip(run[:-1], run[1:], zs[:-1], zs[1:]):   # vertical bars
            k = max(1, int(math.dist(a, b2) / BAR_STEP))
            for i in range(1, k):
                t = i / k
                x, y = a[0] + (b2[0] - a[0]) * t, a[1] + (b2[1] - a[1]) * t
                m.box("metal_dark", (x, y, za + (zb - za) * t + 1.0), (.035, .035, 1.6), 0, RAIL_COL)
    for t in (s - GATE_W / 2, s + GATE_W / 2):               # gate posts
        pt = line.interpolate(t % L)
        m.box("metal_dark", (pt.x, pt.y, ground(pt.x, pt.y) + 1.15), (.12, .12, 2.3), 0, "#6f767b")
    pt = line.interpolate((s - GATE_W / 2) % L)              # one leaf folded open
    q2 = line.interpolate((s + GATE_W / 2) % L)
    ang = math.atan2(q2.y - pt.y, q2.x - pt.x) + math.radians(75)
    dx, dy = math.cos(ang), math.sin(ang)
    z = ground(pt.x, pt.y)
    m.box("metal_dark", (pt.x + dx * .72, pt.y + dy * .72, z + .85), (1.44, .05, 1.7),
          math.degrees(ang), FENCE_COL)


def _front_path(m, poly, bld, door, gate, nx, ny, lod):
    ln = door.distance(gate) or 1.0
    ux, uy = (gate.x - door.x) / ln, (gate.y - door.y) / ln     # from the door to the gate
    path = LineString([(door.x + nx * .4, door.y + ny * .4), (gate.x, gate.y)])
    path = path.buffer(PATH_W / 2, cap_style=2).intersection(poly).difference(bld)
    if path.is_empty: return
    if lod:
        m.drape("flat", path, .10, 4.0, color="#b6b2aa")
    else:
        m.drape("paving", path, .10, 2.0)
    r = rng("c47_14", "beds")
    px, py = -uy, ux                                         # across the path
    for sgn in (1, -1):                                      # flower beds beside the path
        off = PATH_W / 2 + BED[1] / 2 + .3
        c = Point(door.x + ux * ln * .45 + px * sgn * off, door.y + uy * ln * .45 + py * sgn * off)
        if not poly.contains(c) or bld.distance(c) < 1.0 or R.in_lane(c.x, c.y, 1.0): continue
        bed = Polygon([
            (c.x - ux * BED[0] / 2 + px * sgn * BED[1] / 2, c.y - uy * BED[0] / 2 + py * sgn * BED[1] / 2),
            (c.x + ux * BED[0] / 2 + px * sgn * BED[1] / 2, c.y + uy * BED[0] / 2 + py * sgn * BED[1] / 2),
            (c.x + ux * BED[0] / 2 - px * sgn * BED[1] / 2, c.y + uy * BED[0] / 2 - py * sgn * BED[1] / 2),
            (c.x - ux * BED[0] / 2 - px * sgn * BED[1] / 2, c.y - uy * BED[0] / 2 - py * sgn * BED[1] / 2)])
        bed = bed.intersection(poly).difference(bld)
        if bed.is_empty: continue
        m.drape("gravel", bed, .14, 2.0)                     # light gravel rim ...
        soil = bed.buffer(-.18)
        if not soil.is_empty:
            m.drape("soil", soil, .16, 2.0)                  # ... around darker soil
        if lod: continue
        for i in range(10):                                  # geranium dots, denser
            fx = c.x + r.uniform(-.7, .7) * BED[0] / 2 * ux + r.uniform(-.7, .7) * BED[1] / 2 * px
            fy = c.y + r.uniform(-.7, .7) * BED[0] / 2 * uy + r.uniform(-.7, .7) * BED[1] / 2 * py
            col = r.choice(["#a83a32", "#c07a2a", "#8f2f36", "#c9a227", "#7d9a52"])
            m.box("leaf", (fx, fy, ground(fx, fy) + .32), (.34, .34, .34), 0, col)


def _clothes_line(m, x, y, ang, lod, r):
    """Two steel posts, a wire, washed linen."""
    if lod: return
    dx, dy = math.cos(ang), math.sin(ang)
    z0 = ground(x, y)
    for s in (0, 1):
        px, py = x + dx * 3.0 * s, y + dy * 3.0 * s
        m.box("metal", (px, py, ground(px, py) + 1.15), (.06, .06, 2.3), 0, "#9aa0a4")
    m.box("metal_dark", (x + dx * 1.5, y + dy * 1.5, z0 + 2.05), (3.0, .02, .02),
          math.degrees(ang), "#5d6468")
    for i in range(r.randrange(2, 5)):
        t = r.uniform(.15, .85)
        lx, ly = x + dx * 3.0 * t, y + dy * 3.0 * t
        w = r.uniform(.35, .55)
        col = r.choice(["#d8d4c6", "#8fa2b8", "#c98f8f", "#e6e2d4", "#7a8fa6"])
        m.quad("fabric", (lx - w / 2 * dx, ly - w / 2 * dy, z0 + 2.0),
               (lx + w / 2 * dx, ly + w / 2 * dy, z0 + 2.0),
               (lx + w / 2 * dx, ly + w / 2 * dy, z0 + 1.35),
               (lx - w / 2 * dx, ly - w / 2 * dy, z0 + 1.35), color=col)


def build(cell, m, lod):
    poly, bld, door, gate, nrm = _school_fence(cell)
    cb = cell_box(cell)
    bb = SBox(*cb.bounds if hasattr(cb, "bounds") else cb).buffer(5)
    bld_near = shapely.union_all([Polygon(b["ring"]) for b in D.buildings
                                  if bb.intersects(SBox(b["centre"][0] - 30, b["centre"][1] - 30,
                                                         b["centre"][0] + 30, b["centre"][1] + 30))])
    _fence(m, poly, gate, lod, bld_near)
    _front_path(m, poly, bld, door, gate, *nrm, lod)
    # clothes lines in three village yards, away from lanes and buildings
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None or yard.is_empty: return
    bld_all = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    r = rng(cell, "detail")
    taken = []
    for t in range(120):
        if len(taken) >= 3: break
        x0, y0, x1, y1 = yard.bounds
        c = Point(x0 + r.random() * (x1 - x0), y0 + r.random() * (y1 - y0))
        if not yard.contains(c) or R.in_lane(c.x, c.y, 2.0): continue
        if any(R.line(rd).distance(c) < 5 for rd in R.drivable_near(c.x, c.y, 12)): continue
        if not 4 <= bld_all.distance(c) < 14 or poly.distance(c) < 8: continue
        if any(math.dist((c.x, c.y), q) < 10 for q in taken): continue
        taken.append((c.x, c.y))
        _clothes_line(m, c.x, c.y, r.uniform(0, math.pi), lod, r)


def place(cell):
    """Benches under the street trees, a bench and a bin inside the school gate."""
    r = rng(cell, "place")
    sf = surfaces(cell)
    bld = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    roads = [R.line(rd) for rd in D.in_cell("roads", cell) if rd.get("pts")]
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell and p.get("crown", 0) >= 9]
    out, taken = [], []
    for p in sorted(trees, key=lambda p: -p["crown"]):
        if len(taken) >= 6: break
        if any(math.dist((p["x"], p["y"]), q) < 9 for q in taken): continue
        for k in range(8):
            a = math.radians(k * 45 + r.uniform(-12, 12))
            x, y = p["x"] + 2.3 * math.cos(a), p["y"] + 2.3 * math.sin(a)
            if R.in_lane(x, y, 1.0): continue
            if bld.distance(Point(x, y)) < 1.0: continue
            if _cls(x, y, sf) not in ("grass", "yard", "bare"): continue
            taken.append((p["x"], p["y"]))
            if roads:                                        # bench faces the nearest road
                pt = min(roads, key=lambda l: l.distance(Point(x, y)))
                pr = pt.interpolate(pt.project(Point(x, y)))
                rot = math.degrees(math.atan2(pr.y - y, pr.x - x))
            else:
                rot = r.uniform(0, 360)
            out.append(("furniture/bench_iron", x, y, ground(x, y) + .06, rot, .95 + .1 * r.random()))
            break
    poly, bld2, door, gate, nrm = _school_fence(cell)
    ctr = poly.centroid
    a = math.atan2(gate.y - ctr.y, gate.x - ctr.x)
    for off, rot_off, nm in ((2.6, 0, "bench"), (1.6, .12, "bin")):
        x, y = gate.x - math.cos(a) * off, gate.y - math.sin(a) * off
        if R.in_lane(x, y, .3) or bld.distance(Point(x, y)) < .5: continue
        z = ground(x, y) + .06
        if nm == "bench":
            out.append(("furniture/bench_iron", x, y, z,
                        math.degrees(math.atan2(ctr.y - y, ctr.x - x)), .95))
        else:
            out.append(("furniture/bin_steel", x, y, z, r.uniform(0, 360), 1.0))
    return out