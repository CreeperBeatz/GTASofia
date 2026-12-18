"""c-10_10: the old village half of Ovcha kupel - low houses with yards and sheds,
the 4-storey corner block, the market canopy and the small retail pavilions by the
boulevard. Worn dirt paths from every door to the road or the pavement, clothes
lines in the village yards, two MKTP huts, bins at the shops."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces, D, Wall
from ks import roads as R

def _gy(x, y): return float(ground(x, y))

def door_xy(b):
    """The door point of a building, on its facade."""
    ring = b["ring"]; ed = b.get("entrances") or []
    if ed:
        e = ed[0]; i = int(e.get("edge") or 0)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0; t = min(max((e.get("at") or L / 2) / L, .05), .95)
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    me = b.main_edge()
    if me:
        i = me["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return tuple(b["centre"])

def worn_path(m, p0, p1, w=1.1, r=None, block=None, box=None):
    """A trodden dirt path between two points, draped on the terrain just above the grass.
    Trimmed where it would cross a traffic lane, another building or leave the cell."""
    a, b = Point(p0), Point(p1)
    if a.distance(b) < 2.0: return
    if box is not None and not box.contains(a): return      # door outside our cell: not ours to pave
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    if r is not None:                                    # one gentle bend so it is not a ruler line
        mx, my = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(mx, my) or 1
        mid = (mid[0] - my / L * r.uniform(-.8, .8), mid[1] + mx / L * r.uniform(-.8, .8))
    full = [p0, mid, p1]
    # walk it in ~1 m steps and stop at the first lane or building
    dense = []
    for i in range(2):
        for t in np.linspace(0, 1, 25)[:-1]:
            dense.append((full[i][0] + (full[i + 1][0] - full[i][0]) * t, full[i][1] + (full[i + 1][1] - full[i][1]) * t))
    dense.append(full[-1])
    cut = len(dense)
    for k, p in enumerate(dense):
        if R.in_lane(p[0], p[1]) or (block is not None and block.contains(Point(p[0], p[1]))) \
                or (box is not None and not box.contains(Point(p[0], p[1]))):
            cut = k; break
    pts = dense[:max(2, cut)]
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + .10)

def clothes_line(m, p0, p1, h=1.9, n=3, seed="cl"):
    """Two wooden posts and a wire with a few cloths hanging."""
    r = rng(seed, "line")
    za, zb = _gy(*p0) + h, _gy(*p1) + h
    for p, z in ((p0, za), (p1, zb)):
        m.tube("wood", [(p[0], p[1], _gy(*p) - .05), (p[0], p[1], z)], .05, 6, "#8a6f52")
    m.tube("metal_dark", [(p0[0], p0[1], za), (p1[0], p1[1], zb)], .012, 4, "#6d6a66")
    COL = ["#c8c2b4", "#a8b0bc", "#b98d76", "#8fa08a", "#d3cbb8"]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    for k in range(n):
        t = (k + 1) / (n + 1); sag = .18 * math.sin(math.pi * t)
        x, y = p0[0] + dx * t, p0[1] + dy * t
        zt = za + (zb - za) * t - sag
        wd = r.uniform(.7, 1.0); ht = r.uniform(.8, 1.1)
        w = Wall((x - ux * wd / 2, y - uy * wd / 2), (x + ux * wd / 2, y + uy * wd / 2), zt - ht, zt)
        m.block("fabric", w, 0, 0, w.L, w.H, -.015, .015, r.choice(COL))

def mkt_p(m, x, y, rot=0.0, col="#7e8779"):
    """A grey-green metal MKTP transformer hut: box, plinth, door, vent louvres."""
    z = _gy(x, y); a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
    m.box("metal", (x, y, z + 1.05), (2.4, 1.7, 2.1), rot, col)
    m.box("concrete", (x, y, z + .08), (2.5, 1.8, .16), rot, "#a5a199")
    m.box("metal_dark", (x, y, z + 2.16), (2.6, 1.9, .12), rot, "#7c8078")
    w = Wall((x - ux * .4 + nx * .86, y - uy * .4 + ny * .86), (x + ux * .4 + nx * .86, y + uy * .4 + ny * .86), z, z + 2.1)
    m.panel("metal_dark", w, 0, .25, w.L, 1.5, .03, "#6e7268")
    m.panel("plastic", w, w.L * .6, 1.18, .16, .16, .05, "#c9b23b")       # HV warning plate on the door
    for k in range(3):
        w2 = Wall((x + ux * .7 + nx * .86, y + uy * .7 + ny * .86), (x + ux * 1.1 + nx * .86, y + uy * 1.1 + ny * .86), z + 1.5 + k * .18, z + 1.6 + k * .18)
        m.block("metal_dark", w2, 0, 0, w2.L, .08, 0, .05, "#5c5f5e")
        w3 = Wall((x + ux * 1.1 - nx * .86, y + uy * 1.1 - ny * .86), (x + ux * .7 - nx * .86, y + uy * .7 - ny * .86), z + 1.5 + k * .18, z + 1.6 + k * .18)
        m.block("metal_dark", w3, 0, 0, w3.L, .08, 0, .05, "#5c5f5e")     # louvres on the back too

def build(cell, m, lod):
    r = rng(cell, "det")
    S = surfaces(cell)
    pav = S.get("pavement")
    bs = {b["id"]: b for b in D.in_cell("buildings", cell)}

    # ---- worn paths: every door of a house or a shop to the pavement if there is
    #      one near, else straight to the road edge (the lane trim ends it there)
    if pav is not None:
        blk = shapely.union_all([shapely.Polygon(b["ring"]) for b in bs.values()])
        cbox = shapely.box(*D.cells[cell]["bounds"])          # keep the dirt inside our own cell
        ids = ("w175053265", "w175053355", "w381365125", "w175053362", "w381365114",
               "w175053322", "w175053293", "w175053283", "w381365123", "w175053303",
               "w175053395", "w381366751", "w591595479", "w591595480", "w175053413",
               "w175053492", "w390141862", "w390142004", "w239575480")
        bd = pav.boundary
        for bid in ids:
            b = bs.get(bid)
            if b is None: continue
            d = door_xy(b)
            near = bd.interpolate(bd.project(Point(d)))
            if near.distance(Point(d)) < 25:
                worn_path(m, d, (near.x, near.y), 1.2 if b["levels"] >= 4 else 1.0, r, blk, cbox)
            else:
                me = b.main_edge()
                if me is None: continue
                i = me["i"]; p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                worn_path(m, d, (mx + me["normal"][0] * 9, my + me["normal"][1] * 9),
                          1.2 if b["levels"] >= 4 else 1.0, r, blk, cbox)

    if lod == 0:
        # one transformer hut by the market, one at the village edge
        mkt_p(m, -3757.0, 522.0, 24)
        mkt_p(m, -3690.0, 455.0, 105, "#78816f")
        # clothes lines in the village yards
        clothes_line(m, (-3738, 427), (-3736, 428), seed="v1")
        clothes_line(m, (-3680, 440), (-3676, 443), seed="v2")
        clothes_line(m, (-3772, 424), (-3768, 426), seed="v3")

def place(cell):
    def z_on(x, y, on_pav=False):
        return _gy(x, y) + (.13 if on_pav else .06)
    # a bench on the pavement by the west shop, bins at the shop doors
    yield "furniture/bench_iron", -3760.0, 496.0, z_on(-3760.0, 496.0, True), 300, 1.0
    yield "furniture/bin_steel", -3773.0, 487.0, z_on(-3773.0, 487.0), 0, 1.0
    yield "furniture/bin_steel", -3627.0, 540.0, z_on(-3627.0, 540.0), 0, 1.0
    yield "furniture/bin_steel", -3622.0, 587.0, z_on(-3622.0, 587.0), 0, 1.0
    # waste at the market: steel bin and a container at the canopy edge
    yield "furniture/bin_steel", -3749.0, 545.0, z_on(-3749.0, 545.0), 0, 1.0
    yield "furniture/container", -3750.0, 528.0, z_on(-3750.0, 528.0), 128, 1.0