"""c58_-14: the old village of Gorublyane North - small 1-2 floor houses with gardens,
garage rows and a few 3-4 floor blocks on Rosа / Grodno / Preslav / Prolet streets.

The shared modules leave the plots between the houses empty: here we add what a person
who lives there makes themselves - worn dirt footpaths from every gate to the kerb,
concrete-slab aprons and paths at the blocks, gravel aprons in front of the garages,
clothes lines with laundry in the gardens, little flower beds by the house walls, and a
bench or two and waste bins where the blocks' residents sit.

Sizes are in metres, heights from ground(x, y). lod 0 gets the details; lod 1 the flat
paths only. Everything is clipped to the cell and kept out of traffic lanes and walls.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as RO

# --------------------------------------------------------------- named sizes
PATH_DZ = 0.08               # worn footpath sits over the yard patches (max 0.06)
SLAB_DZ = 0.10               # concrete slab path at the blocks
GRAN_DZ = 0.06               # gravel apron
LINE_H = 2.0                 # clothes line wire height
SOIL_TINT = "#b9b7ad"        # dusty grey earth over the russet soil texture
SLAB_TINT = "#d9d6cf"
CLOTH = ["#d6d2c6", "#b6bec6", "#8d99a2", "#a55f48", "#59636a", "#c9bb9e"]   # sheets, towels: sun-washed, nothing white


def _uni(sf, keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    u = shapely.union_all(g) if g else shapely.Polygon()
    shapely.prepare(u)
    return u


class _Ctx:
    """cell box clip + lane/building guards for the hand-made details"""

    def __init__(self, cell, PAV, BLDS, LANE):
        self.cb = cell_box(cell)
        self.pav, self.blds, self.lane = PAV, BLDS, LANE

    def free(self, x, y, r=0.25):
        if not self.cb.buffer(-0.3).contains(Point(x, y)):
            return False
        if RO.in_lane(x, y, r):
            return False
        if self.blds.contains(Point(x, y)):
            return False
        return True

    def to_road(self, a, tgt):
        """The part of the straight line a->tgt that a car may not drive on; longest piece from a."""
        ln = LineString([a, tgt]).difference(self.lane).intersection(self.cb)
        if ln.is_empty:
            return None
        best = None
        for part in shapely.get_parts(ln):
            if part.geom_type != "LineString" or part.length < 1.2:
                continue
            if best is None or part.length > best.length:
                best = part
        return best

    def poly(self, m, mat, ring, dz, color=None):
        g = Polygon(ring).intersection(self.cb)
        if g.is_empty or g.area < 0.4:
            return
        for part in shapely.get_parts(g):
            if part.geom_type == "Polygon" and part.area >= 0.4:
                m.polygon(mat, list(part.exterior.coords)[:-1], lambda xs, ys, dz=dz: ground(xs, ys) + dz, color=color)

    def ribbon(self, m, mat, a, bpt, width, dz, color=None):
        ln = LineString([a, bpt]).intersection(self.cb)
        if ln.is_empty or ln.length < 1.0:
            return
        m.ribbon(mat, list(ln.coords), width, lambda xs, ys, dz=dz: ground(xs, ys) + dz, color=color)


def _lane_union(cell):
    near = cell_box(cell).buffer(30)
    ls = [RO.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2) for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    u = shapely.union_all(ls) if ls else shapely.Polygon()
    shapely.prepare(u)
    return u


def _edge_pt(b, back=0.6):
    """Midpoint of the edge facing the nearest road, pushed `back` m outwards. (pt, normal, edge angle, edge len, road name)"""
    es = [e for e in b.edges if e.get("road") and e.get("road_dist", 99) < 14]
    if not es:
        return None
    e = min(es, key=lambda e: e["road_dist"])
    R = b.ring
    p, q = R[e["i"]], R[(e["i"] + 1) % len(R)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    n = e["normal"]
    L = math.dist(p, q)
    return (mx + n[0] * back, my + n[1] * back), n, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), L, e["road"]


def _road_point(name, p):
    """Nearest point on the named street's centre line (the street may leave the cell)."""
    best, bd = None, 1e9
    for r in D.roads:
        if r["kind"] not in ("residential", "unclassified", "living_street", "service", "tertiary", "secondary"):
            continue
        if (r.get("tags") or {}).get("name") != name:
            continue
        ln = RO.line(r)
        d = ln.distance(Point(p))
        if d < bd:
            bd, best = d, ln.interpolate(ln.project(Point(p)))
    if best is None:                                    # name not found: nearest drivable line
        for r in RO.drivable():
            ln = RO.line(r)
            d = ln.distance(Point(p))
            if d < bd:
                bd, best = d, ln.interpolate(ln.project(Point(p)))
    return best


def build(cell, m, lod):
    sf = surfaces(cell)
    PAV = _uni(sf, ("pavement", "path_paved"))
    BLDS = _uni(sf, ("building",))
    LANE = _lane_union(cell)
    C = _Ctx(cell, PAV, BLDS, LANE)
    bs = D.in_cell("buildings", cell)

    # ---- worn footpaths from the houses to the kerb; slab aprons and paths at the blocks
    for b in bs:
        got = _edge_pt(b, 0.8 if b.levels <= 3 else 1.2)
        if not got:
            continue
        (sx, sy), n, ang, L, rname = got
        tgt = _road_point(rname, (sx, sy))
        if not tgt:
            continue
        d = math.dist((sx, sy), (tgt.x, tgt.y))
        if b.levels <= 3:
            if not 1.5 < d < 45:
                continue
            r = rng(b.id, "path")
            ln = C.to_road((sx, sy), (tgt.x, tgt.y))
            if ln is None:
                continue
            mat, tint = ("soil", SOIL_TINT) if r.random() < 0.6 else ("paving_slab", SLAB_TINT)
            m.ribbon(mat, list(ln.coords), r.uniform(0.9, 1.3),
                     lambda xs, ys, dz=PATH_DZ: ground(xs, ys) + dz, color=tint)
        else:
            if not 2.0 < d < 30:
                continue
            u = (n[1], -n[0])
            hw = min(L * 0.35, 4.0)
            ring = [(sx - u[0] * hw, sy - u[1] * hw), (sx + u[0] * hw, sy + u[1] * hw),
                    (sx + u[0] * hw + n[0] * 2.5, sy + u[1] * hw + n[1] * 2.5),
                    (sx - u[0] * hw + n[0] * 2.5, sy - u[1] * hw + n[1] * 2.5)]
            if all(C.free(*p, 0.1) for p in ring):
                C.poly(m, "paving_slab", ring, SLAB_DZ, SLAB_TINT)
                ln = C.to_road((sx + n[0] * 2.5, sy + n[1] * 2.5), (tgt.x, tgt.y))
                if ln is not None and ln.length > 2:
                    m.ribbon("paving_slab", list(ln.coords), 1.4,
                             lambda xs, ys: ground(xs, ys) + SLAB_DZ, color=SLAB_TINT)

    # ---- gravel aprons in front of the garages
    for b in bs:
        if b.get("kind") not in ("garage", "garages") and b.id not in ("w175905272", "m2987015650"):
            continue
        got = _edge_pt(b, 0.3)
        if not got:
            continue
        (sx, sy), n, ang, L, rname = got
        u = (n[1], -n[0])
        hw = min(max(L * 0.5, 3.0), 8.0)
        ring = [(sx - u[0] * hw, sy - u[1] * hw), (sx + u[0] * hw, sy + u[1] * hw),
                (sx + u[0] * hw + n[0] * 4.0, sy + u[1] * hw + n[1] * 4.0),
                (sx - u[0] * hw + n[0] * 4.0, sy - u[1] * hw + n[1] * 4.0)]
        if all(C.free(*p, 0.1) for p in ring):
            C.poly(m, "gravel", ring, GRAN_DZ)

    if lod:
        return

    # ---- clothes lines with laundry, in the gardens of the older houses
    for b in bs:
        if b.levels > 2:
            continue
        r = rng(b.id, "line")
        if r.random() > 0.28:
            continue
        got = _edge_pt(b, 2.2)
        if not got:
            continue
        (sx, sy), n, ang, L, rname = got
        if min(L, 6.0) < 3.5:
            continue
        u = (n[1], -n[0])
        off = 1.6
        p1 = (sx + u[0] * off, sy + u[1] * off)
        p2 = (sx - u[0] * off, sy - u[1] * off)
        if not C.free(*p1) or not C.free(*p2):
            continue
        z0 = ground(*p1)
        for p in (p1, p2):
            zg = ground(*p)
            m.tube("wood", [(p[0], p[1], zg - 0.05), (p[0], p[1], zg + LINE_H)], 0.05, 6, "#8a7458")
        z1 = ground(*p2) + LINE_H
        m.tube("metal_dark", [(p1[0], p1[1], z0 + LINE_H), (p2[0], p2[1], z1)], 0.012, 4, "#3a3d40")
        for _k in range(r.randint(1, 3)):            # a couple of sheets hanging
            t = r.uniform(0.25, 0.8)
            cx = p1[0] + (p2[0] - p1[0]) * t
            cy = p1[1] + (p2[1] - p1[1]) * t
            cz = z0 + LINE_H + (z1 - z0 - LINE_H) * t
            wd = r.uniform(0.7, 1.3)
            hh = r.uniform(0.8, 1.3)
            col = r.choice(CLOTH)
            a = (cx - u[0] * wd / 2, cy - u[1] * wd / 2, cz)
            bpt = (cx + u[0] * wd / 2, cy + u[1] * wd / 2, cz)
            m.quad("fabric", a, bpt, (bpt[0], bpt[1], bpt[2] - hh), (a[0], a[1], a[2] - hh), col)

    # ---- little flower beds against the house wall on the street side
    beds = 0
    for b in bs:
        if beds >= 6 or b.levels > 2:
            continue
        r = rng(b.id, "bed")
        if r.random() > 0.5:
            continue
        got = _edge_pt(b, 1.0)
        if not got:
            continue
        (sx, sy), n, ang, L, rname = got
        if L < 5:
            continue
        u = (n[1], -n[0])
        hw = r.uniform(1.0, 1.8)
        dep = 0.9
        c = (sx + u[0] * r.uniform(-L * 0.25, L * 0.25), sy + u[1] * r.uniform(-L * 0.25, L * 0.25))
        ring = [(c[0] - u[0] * hw - n[0] * dep / 2, c[1] - u[1] * hw - n[1] * dep / 2),
                (c[0] + u[0] * hw - n[0] * dep / 2, c[1] + u[1] * hw - n[1] * dep / 2),
                (c[0] + u[0] * hw + n[0] * dep / 2, c[1] + u[1] * hw + n[1] * dep / 2),
                (c[0] - u[0] * hw + n[0] * dep / 2, c[1] - u[1] * hw + n[1] * dep / 2)]
        if not all(C.free(*p, 0.1) for p in ring):
            continue
        C.poly(m, "soil", ring, 0.07)
        for i in range(4):                         # low wooden edging
            p, q = ring[i], ring[(i + 1) % 4]
            m.sweep("wood", [(-0.03, 0.0), (0.03, 0.0), (0.03, 0.2), (-0.03, 0.2)], [p, q],
                    z=lambda xs, ys: ground(xs, ys) + 0.02, color="#8a7458")
        beds += 1

    # ---- worn shortcuts across the green strip east of Grodno
    for (a, bpt) in (((9970, -4339), (9944, -4309)), ((9986, -4298), (9958, -4277))):
        C.ribbon(m, "soil", a, bpt, 0.9, 0.05, SOIL_TINT)


def place(cell):
    """Benches under the trees by the blocks, bins where the blocks' doors are."""
    sf = surfaces(cell)
    PAV = _uni(sf, ("pavement", "path_paved"))

    def z(x, y):
        return ground(x, y) + (0.13 if PAV.contains(Point(x, y)) else 0.0)

    yield "furniture/bench", 9930.0, -4360.0, z(9930, -4360), 115.0, 1.0
    yield "furniture/bench", 9858.0, -4325.0, z(9858, -4325), 20.0, 1.0
    yield "furniture/bench", 9962.0, -4330.0, z(9962, -4330), 300.0, 1.0
    yield "furniture/bin_steel", 9933.0, -4335.0, z(9933, -4335), 0.0, 1.0
    yield "furniture/bin_steel", 9862.0, -4315.0, z(9862, -4315), 0.0, 1.0
    yield "furniture/container", 9876.0, -4282.0, z(9876, -4282), 25.0, 1.0