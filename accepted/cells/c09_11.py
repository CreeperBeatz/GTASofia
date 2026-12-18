"""Krasno Selo c09_11: courtyards of the brick co-op blocks (bl. 11-25) and tower bl. 40,
streets Плиска / Христо Матов / Балканджи Йово / Баба Илийца.

What the generic modules leave empty and this adds (lod 0):
  - worn dirt-gravel paths from every staircase door of the blocks to the pavement,
    the way residents actually walk across the yard;
  - clothes lines in the two big courtyards between the block rows;
  - a small fenced garden with flower beds by the houses on Христо Матов 17;
  - benches and shrubs by the community centre / kindergarten of bl. 19-20.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BLOCKS = ("w167325194", "w167325361", "w167325478", "w167325520", "w167325542",
          "w167325555", "w167325568", "w167325577")
FABRIC = ["#b7c0c4", "#c8b8a0", "#8d9aa8", "#b0a08e", "#c4c0b0"]


def _nets(cell):
    """Traffic lanes and building footprints near the cell, for 'is this spot free?'."""
    bx = shapely.box(*D.cells[cell]["bounds"])
    near = bx.buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                       or [Point(1e7, 1e7)])
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b["cell"] == cell or b.poly().intersects(near)]
                     or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs, bx


def _free(x, y, lane, hs, clear=0.0):
    """True where an object may stand: not in a traffic lane or a building, and `clear` m away from traffic."""
    p = Point(x, y)
    if lane.contains(p) or hs.contains(p): return False
    if clear and lane.buffer(clear).intersects(p.buffer(.1)): return False
    return True


def worn_paths(cell, m, lane, hs, bx, ids):
    """Dirt path from each staircase door out to the nearest pavement, stopping before traffic."""
    S = surfaces(cell)
    pave = unary_union([g for k, g in S.items() if g is not None and not g.is_empty
                        and k in ("pavement", "path_paved", "steps")]) if any(
        k in ("pavement", "path_paved", "steps") for k in S) else None
    if pave is None: return
    pave = pave.buffer(0.6)
    for bid in ids:
        b = D.by_id[bid]
        for e in b.get("entrances") or []:
            i, at = e.get("edge"), e.get("at")
            if i is None or at is None or i >= len(b["ring"]): continue
            p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            L = math.dist(p, q)
            if L < .5: continue
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            n = (d[1], -d[0])                                   # outward (ring ccw)
            door = (p[0] + d[0] * at, p[1] + d[1] * at)
            pts, ok = [door], False
            for t in range(1, 37):                              # march out, max 18 m
                x, y = door[0] + n[0] * .5 * t, door[1] + n[1] * .5 * t
                if lane.contains(Point(x, y)) or not bx.contains(Point(x, y)): break   # stop at traffic / cell edge
                if not _free(x, y, lane, hs, clear=.75): break
                pts.append((x, y))
                if pave.contains(Point(x, y)): ok = True; break
            if len(pts) > 3 and (ok or len(pts) > 10):
                m.ribbon("gravel", pts, 1.4, lambda xs, ys: ground(xs, ys) + .03, color="#b9ac93")


def clothes_line(m, x, y, ang, r):
    """Two wooden posts with three wires and a couple of hung sheets, in a courtyard."""
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    L, H = 7.0, 1.9
    for s in (-1, 1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        z = ground(px, py)
        m.tube("wood", [(px, py, z), (px, py, z + H)], .05, 6, color="#7a6248")
    for k, h in enumerate((1.75, 1.45, 1.15)):
        m.tube("metal_dark", [(x - ca * L / 2, y - sa * L / 2, ground(x, y) + h),
                              (x + ca * L / 2, y + sa * L / 2, ground(x, y) + h)], .008, 4)
    for k in range(2):                                          # sheets of laundry
        u = -2.0 + 3.4 * k + r.uniform(-.4, .4)
        w = r.uniform(.9, 1.3); drop = r.uniform(1.0, 1.3)
        x0, y0 = x + ca * u, y + sa * u
        zt = ground(x0, y0) + 1.72
        m.quad("fabric", (x0, y0, zt), (x0 + ca * w, y0 + sa * w, zt),
               (x0 + ca * w, y0 + sa * w, zt - drop), (x0, y0, zt - drop), color=r.choice(FABRIC))


def garden(m, r):
    """Small fenced garden with a flower bed by the houses on Христо Матов 17 (west end of the cell)."""
    x0, y0, x1, y1 = 1.0, 656.5, 9.0, 662.5                     # north of w312433507, between houses and bl. 22
    g = shapely.box(x0, y0, x1, y1)
    m.drape("soil", g, .1, 2)
    for _ in range(14):                                         # flower clumps
        cx, cy = r.uniform(x0 + .4, x1 - .4), r.uniform(y0 + .4, y1 - .4)
        h = r.uniform(.22, .4)
        col = r.choice(["#a8402f", "#c39a3a", "#8d5a8f", "#c05a2e", "#b7c0c4"])
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * .3, sa * .3
            z = ground(cx, cy) + .1
            m.quad("plastic", (cx - dx, cy - dy, z), (cx + dx, cy + dy, z),
                   (cx + dx, cy + dy, z + h), (cx - dx, cy - dy, z + h), color=col)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]             # low wire fence, gate gap on the east
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b); n = max(1, round(L / 1.8))
        for h in (.55, .95):
            m.tube("metal_dark", [(*a, ground(*a) + h), (*b, ground(*b) + h)], .012, 4)
        for k in range(n + 1):
            t = k / n
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if a == (x0, y0) and b == (x1, y0) and .3 < t < .7: continue    # gate, towards the house
            m.tube("wood", [(px, py, ground(px, py)), (px, py, ground(px, py) + 1.0)], .035, 5, color="#8a7458")


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "cells")
    lane, hs, _ = _nets(cell)
    worn_paths(cell, m, lane, hs, _, BLOCKS + ("w167325869",))
    for x, y, ang in ((97, 663, 15), (42, 700, 100), (150, 720, -30), (33, 762, 80)):
        if _free(x, y, lane, hs, clear=1.0):
            clothes_line(m, x, y, ang, r)
    if all(_free(x, y, lane, hs, clear=.3) for x, y in ((2, 657.5), (8, 661.5), (5, 659.5))):
        garden(m, r)


def place(cell):
    r = rng(cell, "place")
    lane, hs, _ = _nets(cell)
    S = surfaces(cell)
    pave = unary_union([g for k, g in S.items() if g is not None and not g.is_empty
                        and k in ("pavement", "path_paved")])
    # benches by the community centre / kindergarten of bl. 19-20, on the pavement
    for x, y in ((112.5, 686.0), (126.0, 687.0), (170.0, 728.0)):
        p = Point(x, y)
        if pave.contains(p) and _free(x, y, lane, hs, clear=.3):
            yield "furniture/bench", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0
    # shrubs along the block corners and in the garden of ХМ 17
    for x, y in ((0.6, 655.9), (9.6, 655.9), (11.0, 664.0), (0.8, 663.6), (12, 658), (105, 601), (100, 615)):
        if _free(x, y, lane, hs, clear=.3):
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.3)