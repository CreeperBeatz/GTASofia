"""c29_21 - the Царица Йоанна hospital grounds, the playground by Искър, the car park on
Майор Агов and the strip of boulevard with its bus stops.

What the shared modules leave empty, filled here:
  - the hospital forecourt: paved apron along the service road, benches and a bin by the
    crossing, an info board at the entrance side,
  - a booth and a barrier arm at the entrance of the Майор Агов car park,
  - benches and bins around the playground and the two bus stops,
  - a worn gravel path through the wood at the north end.
All heights from ground(x, y); nothing in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "playground": .06, "flowerbed": .06, "pitch": .06, "parking": .0}


def _site(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    cache = {}

    def cls(x, y):
        k = round(x, 1), round(y, 1)
        if k in cache: return cache[k]
        pt = Point(x, y); c = None
        for kk in BLOCK:
            g = sf.get(kk)
            if g is not None and shapely.covers(g, pt): c = kk; break
        if c is None:
            for kk, g in sf.items():
                if kk not in BLOCK and g is not None and shapely.covers(g, pt): c = kk; break
        cache[k] = c
        return c

    bld = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                             if b.poly().intersects(cb)] or [sbox(1e7, 1e7, 1e7 + 1, 1e7 + 1)])

    def ok(x, y, margin=.8, rad=0.0):
        pt = Point(x, y)
        if not (cb.buffer(-margin).covers(pt) and cls(x, y) not in BLOCK
                and not shapely.covers(bld, pt)): return False
        if rad > 0:
            disc = pt.buffer(rad, quad_segs=6)
            if shapely.intersects(bld, disc): return False
        return True

    def z(x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c if c is not None else cls(x, y), .0)

    return sf, cls, ok, z


def _road_near(sf, x, y, kinds=("residential", "service", "primary", "footway")):
    best, bd, bang = None, 1e18, 0.0
    for rr in D.in_cell("roads", "c29_21"):
        if rr["kind"] not in kinds or len(rr.get("pts") or []) < 2: continue
        g = LineString(rr["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y)
            loc = shapely.line_locate_point(g, q)
            r2 = shapely.line_interpolate_point(g, min(loc + 2, g.length))
            bang = math.degrees(math.atan2(r2.y - q.y, r2.x - q.x))
    return best, bang


def build(cell, m, lod):
    if lod > 0: return
    sf, cls, ok, z = _site(cell)
    r = rng(cell, "cells")

    # ---- hospital forecourt: a paved apron along the service road east of the building
    apron = []
    for x in np.arange(4098, 4110.5, 1.5):
        for y in np.arange(2636, 2652.5, 1.5):
            if cls(x, y) in (None, "building", "carriageway", "cut"): continue
            apron.append((x, y))
    if len(apron) > 8:
        g = shapely.convex_hull(Polygon(apron).convex_hull)
        g = g.buffer(1.2, join_style=2).intersection(sbox(4000, 2600, 4200, 2800))
        m.drape("paving_slab", g, .135, 2.0, "#c9c6ba")

    # ---- flowerbeds flanking the forecourt walk
    for (cx, cy, rr) in [(4101.0, 2645.0, 2.2), (4107.5, 2649.5, 2.2)]:
        pts = [(cx + rr * math.cos(a), cy + rr * .7 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)]
        m.drape("soil", Polygon(pts), .10, 2.0, "#77664c")
        m.drape("grass_dry", Polygon([(cx + (rr - .5) * math.cos(a), cy + (rr - .5) * .7 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)]), .14, 2.0, "#8a9464")

    # ---- car park booth and barrier arm (Майор Агов lot, north end)
    park = sf.get("parking")
    lot = [g for g in shapely.get_parts(park) if g.geom_type == "Polygon"] if park is not None else []
    lot = [g for g in lot if g.centroid.y > 2770]
    if lot:
        g = max(lot, key=lambda p: p.area)
        rp, ang = _road_near(sf, g.centroid.x, g.centroid.y)
        if rp:
            # booth just inside the south edge of the lot, arm across the entrance
            c = g.centroid
            ex, ey = g.exterior.coords[0]
            bx = min(g.exterior.xy[0]) + 2.4
            by = min(g.exterior.xy[1]) + 1.8
            if ok(bx, by, rad=1.6):
                zb = z(bx, by)
                m.box("plaster", (bx, by, zb + 1.3), (1.9, 1.9, 2.6), 0, "#d8d4c8")
                m.box("glass", (bx - .96, by, zb + 1.55), (.04, 1.2, .9), 0, "#5f707c")
                m.box("roof_metal", (bx, by, zb + 2.66), (2.2, 2.2, .12), 0, "#8a8f8c")
                # barrier: post + striped arm, closed position across the drive;
                # only draw when the whole sweep stays clear of buildings and lanes
                a_dir = math.radians(ang)
                px, py = bx + 1.6 * math.cos(a_dir + math.pi / 2), by + 1.6 * math.sin(a_dir + math.pi / 2)
                sweep = [(px + 3.6 * t * math.cos(a_dir), py + 3.6 * t * math.sin(a_dir))
                         for t in np.linspace(0, 1, 9)]
                if ok(px, py, rad=.3) and all(ok(x, y, rad=.2) for x, y in sweep):
                    zp = z(px, py)
                    m.tube("metal", [(px, py, zp), (px, py, zp + 1.0)], .09, 6, "#b0aca0")
                    for i in range(6):
                        t0, t1 = i / 6, (i + 1) / 6
                        ax0 = px + 3.6 * t0 * math.cos(a_dir); ay0 = py + 3.6 * t0 * math.sin(a_dir)
                        ax1 = px + 3.6 * t1 * math.cos(a_dir); ay1 = py + 3.6 * t1 * math.sin(a_dir)
                        m.tube("metal" if i % 2 == 0 else "light_red", [(ax0, ay0, zp + 1.0), (ax1, ay1, zp + 1.02)], .05, 4)

    # ---- worn path through the wood at the north end
    wd = sf.get("wood")
    wood = [g for g in shapely.get_parts(wd) if g.geom_type == "Polygon"] if wd is not None else []
    if wood:
        g = max(wood, key=lambda p: p.area)
        c = g.centroid
        a = (c.x - 25, c.y - 8); b = (c.x + 22, c.y + 10)
        pts = []
        n = 8
        for i in range(n + 1):
            t = i / n
            pts.append((a[0] + (b[0] - a[0]) * t + r.uniform(-2, 2), a[1] + (b[1] - a[1]) * t + r.uniform(-2, 2)))
        m.ribbon("gravel", pts, 1.3, lambda xs, ys: ground(xs, ys) + .03, "#c2bbab")


def place(cell):
    sf, cls, ok, z = _site(cell)
    r = rng(cell, "props")

    # hospital side: benches + bin + info board by the crossing on the service road
    for (x, y, rot, kind) in [(4112.0, 2660.0, 180, "furniture/bench"), (4112.5, 2668.0, 180, "furniture/bench"),
                              (4111.0, 2664.0, 0, "furniture/bin_steel"), (4110.5, 2657.0, 270, "furniture/info_board")]:
        if ok(x, y): yield kind, x, y, z(x, y), rot + r.uniform(-5, 5), 1.0

    # around the playground
    for (x, y, rot) in [(4069.0, 2700.0, 0), (4082.0, 2708.0, 180)]:
        if ok(x, y): yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    if ok(4076.0, 2698.5): yield "furniture/bin_steel", 4076.0, 2698.5, z(4076.0, 2698.5), 0, 1.0

    # the two bus stops on the boulevard get a bin and a bench each
    for p in D.in_cell("roads", cell):
        pass
    for bp in [p for p in D.points.get("bus_stop", []) if p.get("cell") == cell]:
        x, y = bp["x"], bp["y"]
        for (dx, dy, kind) in [(1.8, 1.2, "furniture/bin_steel"), (-2.2, 1.6, "furniture/bench")]:
            xx, yy = x + dx, y + dy
            q = R.push_out(xx, yy, .6)
            if q and ok(*q): yield kind, q[0], q[1], z(*q), r.uniform(0, 360), 1.0

    # one bench in the wood
    wd = sf.get("wood")
    wood = [g for g in shapely.get_parts(wd) if g.geom_type == "Polygon"] if wd is not None else []
    if wood:
        c = max(wood, key=lambda p: p.area).centroid
        x, y = c.x - 4, c.y - 2
        if ok(x, y): yield "furniture/bench_iron", x, y, z(x, y), 140 + r.uniform(-8, 8), 1.0