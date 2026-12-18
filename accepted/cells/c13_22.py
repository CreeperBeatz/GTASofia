"""c13_22 - Pirinska / Zaychar / Tsaribradska old quarter + the Sveta Troitsa panel estate.

The south half is a village that Sofia swallowed: 1-3 floor houses with yards,
clothes lines, kitchen gardens. The north-east is the 1979-81 panel blocks 332/333/335
around a grass court with the playground. This file fills what the map does not name:
worn gravel paths from the block stair doors to the court, a slab landing by the benches,
waste containers by the service road, clothes lines and small fenced kitchen gardens
in the house yards, a terrace for the restaurant on Pirinska.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m)
PATH_W = 1.4            # worn gravel path
PATH_DZ = 0.09          # gravel sits just above the grass (grass is draped at 0.06)
PLAZA_DZ = 0.11         # paving slab landing
LINE_H = 1.9            # clothes line posts
LINE_L = 6.0            # clothes line length
PLOT_H = 0.16           # kitchen garden border


def _free(cell, kinds=("yard", "grass")):
    sf = surfaces(cell)
    gs = [g for k, g in sf.items() if k in kinds]
    if not gs:
        return None
    free = unary_union(gs)
    if "building" in sf:
        free = free.difference(sf["building"])
    return free


def _path(m, free, pts, w=PATH_W, dz=PATH_DZ, mat="gravel"):
    """A worn path: the polyline buffer clipped to yard+grass, draped on the terrain."""
    if free is None:
        return
    poly = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(free)
    if poly.is_empty or poly.area < 2:
        return
    m.drape(mat, poly, dz, step=2.0)


def clothesline(m, x, y, rot_deg, r, free=None):
    """Two wooden posts and two sagging wires, in a yard."""
    z = ground(x, y) + 0.06
    a = math.radians(rot_deg)
    ca, sa = math.cos(a), math.sin(a)
    if free is not None:                       # whole span must be on free ground
        line = LineString([(x - 0.5 * LINE_L * ca, y - 0.5 * LINE_L * sa),
                           (x + 0.5 * LINE_L * ca, y + 0.5 * LINE_L * sa)])
        if not free.contains(line.buffer(0.35, cap_style=2)):
            return
    for s in (-0.5, 0.5):
        px, py = x + s * LINE_L * ca, y + s * LINE_L * sa
        m.tube("wood", [(px, py, z), (px + 0.03, py, z + LINE_H)], 0.045, 5)
    for h, sag in ((LINE_H - 0.12, 0.10), (LINE_H - 0.42, 0.14)):
        p0 = (x - 0.5 * LINE_L * ca, y - 0.5 * LINE_L * sa, z + h)
        p1 = (x + 0.5 * LINE_L * ca, y + 0.5 * LINE_L * sa, z + h)
        pm = (x, y, z + h - sag)
        m.tube("metal_dark", [p0, pm, p1], 0.008, 4)
    if r.random() < 0.6:                       # a sheet or two still hanging
        for t in r.sample([i / 9.0 for i in range(1, 9)], r.randint(1, 3)):
            u = (t - 0.5) * LINE_L
            fx, fy = x + u * ca, y + u * sa
            h = LINE_H - 0.12 - 0.10 * (1 - (2 * t - 1) ** 2)
            wdt = r.uniform(0.5, 0.9); lng = r.uniform(0.7, 1.2)
            col = r.choice(("#c8c2b2", "#9db2c0", "#c9a08a", "#e0dccb", "#7f96ad"))
            m.quad("fabric", (fx - wdt / 2 * ca, fy - wdt / 2 * sa, z + h),
                   (fx + wdt / 2 * ca, fy + wdt / 2 * sa, z + h),
                   (fx + wdt / 2 * ca - 0.06 * sa, fy + wdt / 2 * sa + 0.06 * ca, z + h - lng),
                   (fx - wdt / 2 * ca - 0.06 * sa, fy - wdt / 2 * sa + 0.06 * ca, z + h - lng), color=col)


def plot(m, x, y, w, d, rot_deg, r):
    """A small kitchen garden: low wooden border, dark soil, a few rows."""
    z = ground(x, y) + 0.06
    a = math.radians(rot_deg)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    t = 0.08
    edges = ((-w / 2, -d / 2, w / 2, -d / 2 + t), (-w / 2, d / 2 - t, w / 2, d / 2),
             (-w / 2, -d / 2 + t, -w / 2 + t, d / 2 - t), (w / 2 - t, -d / 2 + t, w / 2, d / 2 - t))
    for (u0, v0, u1, v1) in edges:
        m.quad("wood", (*P(u0, v0), z + PLOT_H), (*P(u1, v0), z + PLOT_H), (*P(u1, v1), z + PLOT_H), (*P(u0, v1), z + PLOT_H))
        for (p, q) in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
            m.quad("wood", (*P(*p), z), (*P(*q), z), (*P(*q), z + PLOT_H), (*P(*p), z + PLOT_H))
    ring = [P(-w / 2 + t, -d / 2 + t), P(w / 2 - t, -d / 2 + t), P(w / 2 - t, d / 2 - t), P(-w / 2 + t, d / 2 - t)]
    m.polygon("soil", ring, z + 0.03)
    if r.random() < 0.7:                        # rows of something green
        for i in range(r.randint(2, 4)):
            v = -d / 2 + t + (d - 2 * t) * (i + 0.5) / 3.5
            p0, p1 = P(-w / 2 + t + 0.1, v), P(w / 2 - t - 0.1, v)
            m.tri("leaf", [(*p0, z + 0.16), (*p1, z + 0.16), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, z + 0.04)], color="#5c7a45")


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    free = _free(cell)
    if free is None:
        return

    # ---------------- panel estate court (blk 332/333/335): worn paths from stair doors
    P = lambda pts: _path(m, free, pts)
    P([(895, 2912), (898, 2930), (903, 2942), (908, 2952)])                   # blk 335 west doors -> court
    P([(909, 2975), (903, 2980), (898, 2984)])                                 # blk 332 west doors
    P([(952, 2961), (955, 2972), (959, 2979)])                                 # blk 333 doors -> benches
    P([(961, 2979), (972, 2984), (984, 2988), (990, 2990)])                    # -> playground
    P([(935, 2943), (944, 2932), (952, 2918), (962, 2905), (975, 2898)])       # across the east court
    P([(908, 2952), (918, 2948), (930, 2946), (940, 2944)])                    # blk335 -> blk333 door

    # slab landing where the benches stand (958-966, 2977-2984)
    poly = shapely.geometry.box(955.5, 2976.5, 968.5, 2984.5).intersection(free)
    if not poly.is_empty:
        m.drape("paving_slab", poly, PLAZA_DZ, step=2.0, color="#c9c3b4")

    # ---------------- house yards along Pirinska / Zaychar: clothes lines, kitchen gardens
    spots = [       # x, y, rot - each checked below against the surface map
        (827, 2847, 12), (868, 2836, 95), (908, 2834, 8),
        (930, 2826, 88), (952, 2822, 10), (877, 2848, 100),
    ]
    for i, (x, y, rot) in enumerate(spots):
        r = rng(cell, "line", i)
        if not free.contains(Point(x, y)) or R.in_lane(x, y, 0.8):
            continue
        clothesline(m, x, y, rot, r, free)
    plots = [(818, 2850, 3.2, 2.2, 100), (860, 2846, 2.6, 2.0, 90), (935, 2833, 3.0, 2.2, 5),
             (958, 2828, 2.4, 2.0, 85), (884, 2836, 2.8, 2.0, 95)]
    for i, (x, y, w, d, rot) in enumerate(plots):
        r = rng(cell, "plot", i)
        if not free.contains(Point(x, y).buffer(max(w, d) / 2)) or R.in_lane(x, y, 1.2):
            continue
        plot(m, x, y, w, d, rot, r)


def place(cell):
    sf = surfaces(cell)
    free = _free(cell)
    r = rng(cell, "place")
    # waste containers by the court service road (kept out of the lane)
    for (x, y, rot) in ((950.5, 2967.5, 100), (952.3, 2968.3, 100)):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, 0.5):
            yield "furniture/container" if r.random() < 0.7 else "furniture/container_green", x, y, ground(x, y) + 0.06, rot, 1.0
    # a bench at the blk 333 door facing the court
    x, y = 949.0, 2959.0
    if free.contains(Point(x, y)) and not R.in_lane(x, y, 0.6):
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, 180.0, 1.0
    # terrace tables for the restaurant on Pirinska (w757777381)
    b = D.by_id.get("w757777381")
    if b and b.get("pois"):
        e = b["pois"][0]
        i = e["edge"]; p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        t = e["at"] / max(1e-6, math.dist(p, q))
        fx, fy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        d = np.array([q[0] - p[0], q[1] - p[1]]) / (max(1e-9, math.dist(p, q)))
        n = np.array([d[1], -d[0]])
        pav = sf.get("pavement")
        if pav is None or not shapely.contains(pav, Point(fx + n[0] * 2.5, fy + n[1] * 2.5)):
            n = -n
        for k in range(2):
            x, y = fx + n[0] * (2.3 + 1.5 * k), fy + n[1] * (2.3 + 1.5 * k)
            if pav is not None and shapely.contains(pav, Point(x, y)) and not R.in_lane(x, y, 0.6):
                yield "furniture/picnic_table", x, y, ground(x, y) + 0.13, r.uniform(0, 180), 1.0