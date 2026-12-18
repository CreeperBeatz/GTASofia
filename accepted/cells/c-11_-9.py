"""c-11_-9 (Беловодски път, forest): the Магнолия hotel complex and a few houses in the woods.
The hotel stands on a 7 m slope. Its exposed-downhill walls get a stone podium split into
~5 m segments so each segment's base follows the local ground (one flat base would bury
3 m of stone on this slope), with a coping band and small basement windows on the tall
faces. The south face meets the yard at floor level: a paved landing there carries the
entrance forecourt - benches, a bin, a bike rack - and a narrow paving strip runs along
the east face between the wall and the road that passes close beside it. Thuja rows
soften the two steep walls; fruit trees in the house gardens.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, cell_box


# ---------------------------------------------------------------- helpers (copied, cells are standalone)
def _lane_hs(cell):
    """(lane, houses) exactly as the checker defines them."""
    from ks import roads as RO
    bx = D.cells[cell]["bounds"]; near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                           or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def _free(lane, hs, x, y, bx, margin=1.5):
    if not (bx[0] + margin < x < bx[2] - margin and bx[1] + margin < y < bx[3] - margin): return False
    return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))


STONE = ["#a29b91", "#aaa398", "#989187", "#aea79b"]
SEG = 5.0            # podium segment length: keeps the ground variation under a segment below ~1.5 m
FORE_GAP = .15       # paving stops this far clear of the lane buffer


def _podium(m, bid, lod):
    """Stone facing on the walls that stand exposed downhill; each segment's base follows
    the local ground so nothing floats and nothing is buried more than ~1.5 m."""
    from ks import Wall
    b = D.by_id[bid]
    r = rng(bid, "podium")
    for e in b["edges"]:
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
        if L < 2.0: continue
        w = Wall(p, q, b.z0, b.z1)
        n = max(1, round(L / SEG))
        for k in range(n):
            u0, u1 = k * L / n, (k + 1) * L / n
            gs = []
            for t in (u0, (u0 + u1) / 2, u1):
                pt = w.at(t, 0, .5); gs.append(ground(pt[0], pt[1]))
            expo = b.zg - min(gs)
            if expo < 1.0: continue
            v0 = max(.05, min(gs) - b.z0 - .15)              # base 15 cm below the segment's lowest ground
            top = b.zg - b.z0 - .12                          # v is measured from the wall's z0, not from 0 m
            if top - v0 < .4: continue
            m.panel("stone", w, u0 + .05, v0, u1 - u0 - .1, top - v0, .09, r.choice(STONE))
            m.panel("concrete", w, u0, top, u1 - u0, .16, .14, "#a9a59c")     # coping band
            if expo > 3.0 and lod < 2:                                       # small basement window
                u = (u0 + u1) / 2; v = v0 + (top - v0) * .45
                m.panel("concrete", w, u - .62, v - .12, 1.24, 1.04, .11, "#b3afa6")
                m.panel("glass", w, u - .5, v, 1.0, .8, .13, "#3a4650")


def _forecourt(cell, m, bid):
    """Paving where the ground meets the hotel's floor level, clipped so it never covers
    the carriageway: a landing on the south face (which meets the yard at floor level,
    the entrance side) and a narrow strip along the east face, where the road runs ~1 m
    from the wall."""
    from ks import Wall
    b = D.by_id[bid]
    lane, _ = _lane_hs(cell)
    keep = lane.buffer(FORE_GAP)
    r = b["ring"]; n = len(r)
    polys = []
    for i, u0, depth in ((0, .3, 3.4), (3, 20.0, 3.0)):
        p, q = r[i], r[(i + 1) % n]
        w = Wall(p, q, b.z0, b.z1)
        ua, ub = u0, w.L + (.5 if i == 0 else 0)
        a0, a1 = w.at(ua, 0, 0), w.at(ub, 0, 0)
        nx, ny = w.n
        poly = shapely.geometry.Polygon([(a0[0], a0[1]), (a1[0], a1[1]),
                                         (a1[0] + nx * depth, a1[1] + ny * depth),
                                         (a0[0] + nx * depth, a0[1] + ny * depth)])
        poly = poly.difference(keep)
        if polys: poly = poly.difference(polys[0])           # the two aprons meet at the SE corner
        if poly.is_empty: continue
        polys.append(poly)
        m.drape("paving", poly, dz=.13, step=2.0)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    _podium(m, "w169801282", lod)                             # stone podium on all exposed faces
    _forecourt(cell, m, "w169801282")                         # entrance landing + east strip


# ---------------------------------------------------------------- place
def place(cell):
    lane, hs = _lane_hs(cell)
    bx = D.cells[cell]["bounds"]
    # entrance forecourt furniture on the south landing (the south face meets the yard at floor level)
    b = D.by_id["w169801282"]
    r = b["ring"]; p, q = r[3], r[0]
    L = math.hypot(q[0] - p[0], q[1] - p[1]); nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) + 90   # face the building
    for name, along, out in (("furniture/bench_iron", .70, 1.7), ("furniture/bench_iron", .84, 1.7),
                             ("furniture/bin_steel", .90, 1.3), ("furniture/bike_rack", .58, 1.9)):
        x = p[0] + (q[0] - p[0]) * along + nx * out
        y = p[1] + (q[1] - p[1]) * along + ny * out
        if _free(lane, hs, x, y, bx, margin=.8):
            yield name, x, y, ground(x, y) + .13, rot, 1.0
    # thuja row softening the exposed north and west walls (the two biggest drops)
    drops = []
    for ed in b["edges"]:
        pp, qq = b["ring"][ed["i"]], b["ring"][(ed["i"] + 1) % len(b["ring"])]
        ll = math.hypot(qq[0] - pp[0], qq[1] - pp[1])
        if ll < 5: continue
        mx, my = (pp[0] + qq[0]) / 2 + (qq[1] - pp[1]) / ll * 1.6, (pp[1] + qq[1]) / 2 - (qq[0] - pp[0]) / ll * 1.6
        drops.append((b.zg - ground(mx, my), ed["i"]))
    drops.sort(reverse=True)
    for _drop, i in drops[:2]:
        pp, qq = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        ll = math.hypot(qq[0] - pp[0], qq[1] - pp[1])
        ux, uy = (qq[0] - pp[0]) / ll, (qq[1] - pp[1]) / ll
        rr = rng(cell, "thuja", i)
        for k in range(max(2, int(ll // 4))):
            t = (k + .5) * ll / max(2, int(ll // 4))
            x, y = pp[0] + ux * t + uy * 1.6, pp[1] + uy * t - ux * 1.6
            if _free(lane, hs, x, y, bx, margin=.8):
                yield "trees/thuja", x, y, ground(x, y), rr.uniform(0, 360), rr.uniform(.8, 1.15)
    # fruit trees in the house gardens
    for hb in D.buildings:
        if hb.get("cell") != cell or hb["id"] == "w169801282": continue
        rg = rng(hb["id"], "garden")
        cx, cy = hb.centre
        for _ in range(3):
            ang = rg.uniform(0, 2 * math.pi); d = rg.uniform(6, 12)
            x, y = cx + math.cos(ang) * d, cy + math.sin(ang) * d
            if _free(lane, hs, x, y, bx):
                yield "trees/fruit", x, y, ground(x, y), rg.uniform(0, 360), rg.uniform(.8, 1.1)
                break