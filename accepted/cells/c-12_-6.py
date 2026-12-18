"""c-12_-6 (Смрика / Жеравна / Искра / Явор, Kiliite northeast): a village crossroads.
The map data has no trees here at all, so the cell plants the street trees itself
(limes and maples on the verges, fruit trees in the gardens) and puts a couple of
benches and bins by the old lift station. Build side: the lift station stands 4.7 m
below its own floor level on the downhill side, so its bare plinth gets a stone
facing with a coping and a few small basement windows, like the real one has.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, cell_box


# ---------------------------------------------------------------- helpers (copied, cells are standalone)
def _lane_hs(cell):
    """(lane, houses) exactly as the checker defines them: drivable road buffers and building footprints."""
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


def _podium(m, bid, lod):
    """Stone facing on the walls that stand exposed downhill; each segment's base follows
    the local ground so nothing floats and nothing is buried (v is measured from z0)."""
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    _podium(m, "w383950678", lod)                                 # the old lift station, 4.7 m of exposed plinth


# ---------------------------------------------------------------- place
STREET = ["trees/lime", "trees/ash", "trees/maple", "trees/plane"]

def place(cell):
    lane, hs = _lane_hs(cell)
    bx = D.cells[cell]["bounds"]
    r = rng(cell, "verge")
    # street trees on the verges: every ~15 m, one side per spot, never in a lane or a yard
    taken = []
    for rd in D.roads:
        if rd.get("cell") != cell or (rd.get("width") or 0) < 5: continue
        ln = LineString(rd["pts"]); L = ln.length
        n = max(1, int(L // 15))
        for k in range(n):
            t = (k + .5 + r.uniform(-.2, .2)) * L / n
            p = ln.interpolate(min(max(t, 1.0), L - 1.0))
            a, b2 = ln.interpolate(max(t - .5, 0)), ln.interpolate(min(t + .5, L))
            dx, dy = b2.x - a.x, b2.y - a.y; d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d, dx / d
            side = 1 if r.random() < .5 else -1
            off = rd["width"] / 2 + r.uniform(2.4, 3.4)
            x, y = p.x + nx * side * off, p.y + ny * side * off
            if not _free(lane, hs, x, y, bx): continue
            if any((x - tx) ** 2 + (y - ty) ** 2 < 100 for tx, ty in taken): continue
            taken.append((x, y))
            yield r.choice(STREET), x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.1)
    # fruit trees in the gardens: one or two per house, out the back or side
    for b in D.buildings:
        if b.get("cell") != cell or (b.get("kind") or "") not in ("house", "yes", None): continue
        rg = rng(b["id"], "garden")
        cx, cy = b.centre
        for _ in range(3):
            ang = rg.uniform(0, 2 * math.pi); d = rg.uniform(7, 13)
            x, y = cx + math.cos(ang) * d, cy + math.sin(ang) * d
            if _free(lane, hs, x, y, bx):
                yield "trees/fruit", x, y, ground(x, y), rg.uniform(0, 360), rg.uniform(.8, 1.1)
                break
    # by the lift station: a bench, a bin, and the hydrant at the Жеравна / Искра junction
    lx, ly = -4038.0, -2747.4          # just north of the entrance door, clear of the footprint
    if _free(lane, hs, lx, ly, bx):
        yield "furniture/bench_iron", lx, ly, ground(lx, ly), 180, 1.0
        yield "furniture/bin_steel", lx + 2.2, ly - .6, ground(lx + 2.2, ly - .6), 0, 1.0
    hx, hy = -4044.0, -2663.0
    if _free(lane, hs, hx, hy, bx):
        yield "furniture/hydrant", hx, hy, ground(hx, hy), 0, 1.0