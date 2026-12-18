"""c-13_09: garden suburb of the old Gorna banya village (houses 1926-2010, 1-3 floors).

What the generic modules leave empty here, filled by hand:
  - worn dirt paths from the gate to the front door of every street-facing house
  - gravel drives from the garage rows to the street
  - low garden fronts: stone-plaster walls, metal tube fences and clipped hedges
    with a gate gap where the path or drive crosses
  - small paved aprons at the doors, soil flower beds at the front corners
  - clothes lines in the back yards
  - one transformer hut by the garages
  - place(): bus shelter + sign + benches at the one bus stop, shrubs and fruit
    trees in the front gardens
Everything is placed from ground(x, y); nothing in traffic lanes, nothing in buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, Wall, kit
from ks import roads as R

CELL = "c-13_09"
BX = D.cells[CELL]["bounds"]                      # x0, y0, x1, y1

PATH_W = 1.1                                      # worn dirt path, m
DRIVE_W = 3.0                                     # garage drive, m
FENCE_OFF = .45                                   # fence line offset from the house wall, m
GATE_W = 1.9                                      # gap in the fence at the path
DRIVE_GATE = 3.4
STEP = .5                                         # walk step when looking for the lane

WALL_COLS = ["#b5ac9e", "#a89f90", "#c2b9a9", "#9d958a"]     # stone plaster of low garden walls
CAP_COL = "#b3aea5"
METAL = "#6d7073"
PATH_COL = "#cfc2ab"                              # worn dirt, lighter than the grass
DRIVE_COL = "#bfb49c"


def _clamp(p):
    return np.array([min(max(p[0], BX[0] + .3), BX[2] - .3), min(max(p[1], BX[1] + .3), BX[3] - .3)])


def _bld():
    return [b for b in D.buildings if b["cell"] == CELL]


def _edge_pts(b, i):
    R = list(b["ring"])
    return np.array(R[i], float), np.array(R[(i + 1) % len(R)], float), R[(i + 1) % len(R)]


def _front_edge(b):
    """The edge that faces the street: nearest road, not a party wall, long enough."""
    cand = [e for e in b.get("edges") or [] if e["party"] < .5 and e.get("road_dist", 99) < 45 and e["len"] >= 4]
    if not cand: return None
    return min(cand, key=lambda e: e.get("road_dist", 99))


def _walk_out(p, n, maxd=32):
    """From p go outwards along n until a car lane starts; return the last free point."""
    for d in np.arange(1.0, maxd, STEP):
        q = p + n * d
        if R.in_lane(q[0], q[1], 0.0):
            return p + n * max(0.8, d - .9)
    return None


def w_len(a, b):
    return float(math.dist(a, b))


def build(cell, m, lod):
    if lod > 1: return
    bs = _bld()
    # building polygons near the cell, for "not inside a building" tests
    near = shapely.box(BX[0] - 30, BX[1] - 30, BX[2] + 30, BX[3] + 30)
    bpoly = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(bpoly)
    SF = surfaces(cell)
    pav = [SF[k] for k in ("pavement", "path_paved") if k in SF]

    def _on_pav(x, y):
        return any(g.contains(Point(x, y)) for g in pav)

    for b in bs:
        r = rng(b.id, "yard")
        fe = _front_edge(b)
        kind = b["kind"]
        garage = kind in ("garage", "garages") or (b.get("tags") or {}).get("building") == "garage"
        u_door = None
        if fe:
            i = fe["i"]
            p, q, _ = _edge_pts(b, i)
            L = fe["len"]
            n = np.array(fe["normal"], float)
            ed = [e for e in b.get("entrances") or [] if e["edge"] == i]
            u_door = float(ed[0]["at"]) if ed else L / 2
            u_door = min(max(u_door, 1.0), L - 1.0)
            base = p + (q - p) * (u_door / L)

            # ---- worn path gate -> door, gravel drive for garages
            end = _walk_out(base + n * .2, n)
            if end is not None:
                end = _clamp(end)
            if end is not None and np.linalg.norm(end - base) > 2.5:
                if garage:
                    m.ribbon("gravel", [base, end], DRIVE_W, lambda x, y: ground(x, y) + .02, DRIVE_COL)
                else:
                    m.ribbon("soil", [base, end], PATH_W, lambda x, y: ground(x, y) + .02, PATH_COL)
                    # paved apron at the door
                    d = (q - p) / L
                    a = _clamp(base + n * .1 - d * .8)
                    c = _clamp(base + n * .1 + d * .8)
                    d2 = n * 1.0
                    m.polygon("paving_slab", [tuple(a), tuple(c), tuple(_clamp(c + d2)), tuple(_clamp(a + d2))],
                              float(ground(*a) + .10), color="#b9b3a8")

            # ---- garden front: wall / tube fence / hedge at the house wall, or at the
            #      garden edge by the pavement; gate gap where the path or drive crosses
            if lod == 0 and L > 6:
                fr = r.random()
                rd = fe.get("road_dist", 99)
                off = t = None
                if fr < .55:
                    off, t = n * FENCE_OFF, r.random()
                elif fr < .80 and 8 < rd < 30:
                    off, t = n * max(2.6, rd - 5.6), .1 + r.random() * .5          # wall or hedge by the pavement
                if off is not None:
                    gate0, gate1 = u_door - (DRIVE_GATE if garage else GATE_W) / 2, u_door + (DRIVE_GATE if garage else GATE_W) / 2
                    gate0, gate1 = max(0, gate0), min(L, gate1)
                    for s0, s1 in ((0, gate0), (gate1, L)):
                        if s1 - s0 < 1.2: continue
                        pa, pb = _clamp(p + (q - p) * (s0 / L) + off), _clamp(p + (q - p) * (s1 / L) + off)
                        mid = (pa + pb) / 2
                        if any(R.in_lane(*e, 0.0) for e in (pa, mid, pb)): continue      # house stands at the lane edge
                        if any(bpoly.contains(Point(e[0], e[1])) for e in (pa, mid, pb)): continue
                        if _on_pav(mid[0], mid[1]): continue                            # never across the pavement
                        za, zb = ground(*pa), ground(*pb)
                        if t < .45:                                         # low stone-plaster wall
                            h = .68 + r.random() * .22
                            w = Wall(pa, pb, min(za, zb) - .3, max(za, zb) + h)
                            m.wall("plaster", w, color=r.choice(WALL_COLS))
                            m.block("concrete", w, 0, (max(za, zb) + h) - (min(za, zb) - .3) - .09,
                                    w.L, .09, -.14, .14, CAP_COL)
                            if r.random() < .5:                             # a post at each end, plastered
                                for e in (pa, pb):
                                    m.box("plaster", (e[0], e[1], za + (h + .25) / 2 - .3), (.32, .32, h + .55), 0, r.choice(WALL_COLS))
                        elif t < .78:                                       # metal tube fence
                            hgt = 1.15
                            npost = max(2, int(round(w_len(pa, pb) / 2.2)) + 1)
                            for k in range(npost):
                                e = pa + (pb - pa) * (k / (npost - 1))
                                m.box("metal", (e[0], e[1], ground(*e) + hgt / 2 - .05), (.05, .05, hgt + .1), 0, METAL)
                            for hv in (1.05, .55):
                                m.tube("metal", [[pa[0], pa[1], za + hv], [pb[0], pb[1], zb + hv]], .016, 4, METAL)
                        else:                                               # clipped hedge
                            hh = .9 + r.random() * .3
                            kit.hedge(m, np.array([pa, pb]), np.array([za, zb]), hh, lod, rng(b.id, "hedge"))

        # ---- kitchen garden in a wide front yard: tilled plot with low wire fence
        if lod == 0 and not garage and fe and 8 < fe.get("road_dist", 0) < 30 and r.random() < .55:
            i = fe["i"]
            p, q, _ = _edge_pts(b, i)
            L = fe["len"]
            n = np.array(fe["normal"], float)
            d = (q - p) / L
            t = .25 + r.random() * .5
            c0 = _clamp(p + d * (L * t) + n * (1.8 + r.random() * 1.2))
            hw, hd = 2.0 + r.random(), 1.4 + r.random() * .6            # half width, half depth
            cor = [_clamp(c0 - d * hw - n * hd), _clamp(c0 + d * hw - n * hd), _clamp(c0 + d * hw + n * hd), _clamp(c0 - d * hw + n * hd)]
            plot = shapely.Polygon(cor)
            if plot.area < 6: continue
            if not bpoly.intersects(plot) and not _on_pav(*c0) and not any(R.in_lane(*e, .3) for e in cor):
                zz = [float(ground(*e)) + .04 for e in cor]
                m.polygon("soil", [tuple(e) for e in cor], zz[0], color="#a5906f")
                ring = cor + [cor[0]]
                for k in range(4):
                    a, b2 = ring[k], ring[k + 1]
                    seg = math.dist(a, b2)
                    npost = max(2, int(seg / 1.6) + 1)
                    for j in range(npost):
                        e = a + (b2 - a) * (j / (npost - 1))
                        m.box("metal", (e[0], e[1], ground(*e) + .42), (.04, .04, .85), 0, METAL)
                    m.tube("metal", [[a[0], a[1], ground(*a) + .8], [b2[0], b2[1], ground(*b2) + .8]], .008, 3, "#8f9294")
                for fr in (.35, .6):                                      # two tilled ridges
                    a0 = cor[0] + (cor[3] - cor[0]) * fr
                    a1 = cor[1] + (cor[2] - cor[1]) * fr
                    b0 = cor[0] + (cor[3] - cor[0]) * (fr + .12)
                    b1 = cor[1] + (cor[2] - cor[1]) * (fr + .12)
                    m.quad("soil", [a0[0], a0[1], zz[0] + .07], [b0[0], b0[1], zz[0] + .07],
                           [b1[0], b1[1], zz[1] + .07], [a1[0], a1[1], zz[1] + .07], "#8f7a5c")

        # ---- clothes line in the back yard
        if lod == 0 and not garage and r.random() < .34:
            cand = [e for e in b.get("edges") or [] if e["party"] < .5 and e["len"] > 6]
            if cand:
                be = max(cand, key=lambda e: e.get("road_dist", 0))
                i = be["i"]
                p, q, _ = _edge_pts(b, i)
                n = np.array(be["normal"], float)
                t = .3 + r.random() * .4
                c = p + (q - p) * t + n * (2.2 + r.random())
                c = _clamp(c)
                if not bpoly.contains(Point(c[0], c[1])):
                    d = (q - p) / be["len"]
                    half = 2.6 + r.random() * 1.2
                    a, bpt = _clamp(c - d * half), _clamp(c + d * half)
                    rot = math.degrees(math.atan2(d[1], d[0]))
                    if any(bpoly.contains(Point(e[0], e[1])) or R.in_lane(e[0], e[1], .5) for e in (a, c, bpt)): continue
                    for e in (a, bpt):
                        m.box("wood", (e[0], e[1], ground(*e) + 1.05), (.08, .08, 2.1), rot, "#8a7a68")
                    za, zb = ground(*a), ground(*bpt)
                    m.tube("metal", [[a[0], a[1], za + 2.0], [bpt[0], bpt[1], zb + 2.0]], .007, 3, "#9a9a9a")
                    if r.random() < .7:                                     # a sheet or two hung out
                        for k in range(2):
                            u0 = .25 + .35 * k + r.random() * .1
                            s0 = a + d * (bpt - a) * u0
                            s1 = a + d * (bpt - a) * (u0 + .22)
                            if bpoly.contains(Point(s0[0], s0[1])) or bpoly.contains(Point(s1[0], s1[1])): continue
                            gz = ground(*s0)
                            m.quad("fabric", [s0[0], s0[1], gz + 1.85], [s1[0], s1[1], gz + 1.85],
                                   [s1[0], s1[1], gz + .85], [s0[0], s0[1], gz + .85],
                                   r.choice(["#c8c2b4", "#a8b0b8", "#c9b795"]))

    # ---- transformer hut by the garages
    gb = [b for b in bs if b["kind"] in ("garage", "garages")]
    if lod == 0 and gb:
        r = rng(CELL, "hut")
        g = gb[0]
        c = np.array(g["centre"], float)
        for ang in (30, 90, 150, 210, 270, 330):
            spot = c + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * (max(g["box"]) / 2 + 4.5)
            spot = _clamp(spot)
            if R.in_lane(spot[0], spot[1], 1.0) or bpoly.contains(Point(spot[0], spot[1])): continue
            if any(math.dist(spot, np.array(o["centre"])) < max(o["box"]) / 2 + 2 for o in bs): continue
            z = ground(*spot)
            m.box("concrete", (spot[0], spot[1], z + 1.15), (2.4, 1.8, 2.3), 0, "#a8a49a")       # hut
            m.box("concrete", (spot[0], spot[1], z + .06), (2.7, 2.1, .12), 0, "#b3aea5")       # plinth
            m.box("metal", (spot[0], spot[1], z + 2.36), (2.6, 2.0, .12), 0, "#8a8f8c")         # roof slab
            m.panel("metal", Wall(spot + np.array([1.2, 0]), spot + np.array([1.2, .8]), z, z + 1.9), 0, 0, .7, 1.7, .03, "#77857b")
            break


# ------------------------------------------------------------------ props
def place(cell):
    stop = [p for p in D.points.get("bus_stop", []) if BX[0] <= p["x"] <= BX[2] and BX[1] <= p["y"] <= BX[3]]
    for s in stop:
        rd = math.radians(s.get("road_dir", 0))
        perp = np.array([math.cos(rd + math.pi / 2), math.sin(rd + math.pi / 2)])
        along = np.array([math.cos(rd), math.sin(rd)])
        side = None
        for sg in (1, -1):
            q = np.array([s["x"], s["y"]]) + perp * sg * 2.6
            if not R.in_lane(q[0], q[1], .3): side = q; break
        if side is None: continue
        z = ground(*side) + .13
        nrm = np.array([s["x"], s["y"]]) - side
        nrm /= np.linalg.norm(nrm)
        rot = math.degrees(math.atan2(nrm[1], nrm[0]))
        yield "furniture/shelter", side[0], side[1], z, rot, 1.0
        yield "furniture/bus_sign", side[0] + along[0] * 3.2, side[1] + along[1] * 3.2, ground(side[0] + along[0] * 3.2, side[1] + along[1] * 3.2) + .13, rot + 180, 1.0
        for k in (-4.5, 4.5):
            e = side + along * k
            yield "furniture/bench_iron", e[0], e[1], ground(*e) + .13, rot, 1.0

    # shrubs and small fruit trees in the front gardens
    for b in _bld():
        if b["kind"] not in ("house", "yes", "apartments"): continue
        r = rng(b.id, "garden")
        fe = _front_edge(b)
        if not fe or r.random() < .45: continue
        i = fe["i"]
        p, q, _ = _edge_pts(b, i)
        L = fe["len"]
        n = np.array(fe["normal"], float)
        for k in range(2):
            u = L * (.15 + .7 * r.random())
            e = _clamp(p + (q - p) * (u / L) + n * (1.6 + r.random() * 2.2))
            if R.in_lane(e[0], e[1], .5): continue
            nm = "trees/fruit" if r.random() < .3 else ("trees/shrub" if r.random() < .6 else "trees/shrub_b")
            yield nm, e[0], e[1], ground(*e) + .06, r.uniform(0, 360), r.uniform(.8, 1.25)