"""Krasno Selo c09_10: the new west quarter - Балканджи Йово blocks, the tram line along
Видлич, Kitchen 59, HRC academy and the restaurant Дегея on Видлич 1.

What the generic modules leave empty and this adds (lod 0):
  - worn dirt-gravel paths from every staircase / shop door out to the pavement;
  - a cafe terrace with four round tables, two parasols and planters by Дегея;
"""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_IDS = ("w167325157", "w167326267", "w167324252", "w167324480", "w167324530",
            "w167325451", "w167323745", "w167324132", "w244956269", "w312429185",
            "w863719350", "w1206999543", "w1207007663", "w1207008299", "w1274277959",
            "w1333090388", "w117089529")
EAT = "w312505657"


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
    """Dirt path from each door out to the nearest pavement, stopping before traffic."""
    S = surfaces(cell)
    kinds = [k for k in ("pavement", "path_paved", "steps") if k in S]
    if not kinds: return
    pave = unary_union([S[k] for k in kinds if S[k] is not None and not S[k].is_empty]).buffer(0.6)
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


def _ring10(cx, cy, rad):
    return [(cx + rad * math.cos(2 * math.pi * k / 10), cy + rad * math.sin(2 * math.pi * k / 10)) for k in range(10)]


def terrace(m, lane, hs, r):
    """Cafe terrace on the pavement south-west of Дегея: tables, parasols, planters."""
    S = surfaces("c09_10")
    pave = unary_union([S[k] for k in ("pavement", "path_paved") if k in S and S[k] is not None and not S[k].is_empty])
    spots = [(190.1, 447.0), (191.6, 448.0), (193.1, 449.0), (194.6, 450.0)]
    for k, (x, y) in enumerate(spots):
        if not (pave.contains(Point(x, y)) and _free(x, y, lane, hs, clear=.9)): continue
        gz = ground(x, y)
        m.prism("plastic", _ring10(x, y, .37), gz + .72, gz + .76, color="#c9c2b2")   # round top
        m.tube("metal_dark", [(x, y, gz), (x, y, gz + .72)], .035, 6)                 # leg
        for s in (-1, 1):                                                              # two stools, across the strip
            sx, sy = x - s * .31, y + s * .54
            if not _free(sx, sy, lane, hs, clear=.2): continue
            m.prism("plastic", _ring10(sx, sy, .17), ground(sx, sy), ground(sx, sy) + .44,
                    color=r.choice(["#8d9aa8", "#a8a094"]))
    for k in (1, 3):                                      # parasols over the 2nd and 4th table, muted canvas
        x, y = spots[k]
        if not (pave.contains(Point(x, y)) and _free(x, y, lane, hs, clear=1.3)): continue
        gz = ground(x, y)
        m.tube("wood", [(x, y, gz), (x, y, gz + 2.35)], .03, 6, color="#7a6248")
        prof = [(1.35, 1.98), (.9, 2.14), (.4, 2.28), (.03, 2.38)]
        m.revolve("fabric", prof, (x, y, gz), 10, color=r.choice(["#b3a687", "#9d927c"]))
    for x, y in ((187.5, 444.2), (189.6, 445.6)):         # planters by the wide corner of the pavement
        if not _free(x, y, lane, hs, clear=.4): continue
        gz = ground(x, y); h = .22
        ring = [(x - h, y - .55), (x + h, y - .55), (x + h, y + .55), (x - h, y + .55)]
        m.prism("concrete", ring, gz, gz + .42, color="#b8b4aa")
        m.drape("soil", shapely.box(x - .18, y - .5, x + .18, y + .5), .40, 1.0)
        for _ in range(3):                                        # a shrub clump in each box
            cx, cy = x + r.uniform(-.08, .08), y + r.uniform(-.35, .35)
            for rot in (0, math.pi / 2):
                ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * .2, sa * .2
                m.quad("plastic", (cx - dx, cy - dy, gz + .4), (cx + dx, cy + dy, gz + .4),
                       (cx + dx, cy + dy, gz + .72), (cx - dx, cy - dy, gz + .72), color="#5d7a4a")


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "cells")
    lane, hs, bx = _nets(cell)
    worn_paths(cell, m, lane, hs, bx, PATH_IDS)
    terrace(m, lane, hs, r)


def place(cell):
    r = rng(cell, "place")
    lane, hs, _ = _nets(cell)
    S = surfaces(cell)
    pave = unary_union([S[k] for k in ("pavement", "path_paved") if k in S and S[k] is not None and not S[k].is_empty])
    # a bench or two on the pavement by the tram line and by the academy
    for x, y in ((97.0, 436.5), (90.5, 431.0), (135.0, 425.0), (150.0, 383.0)):
        p = Point(x, y)
        if pave.contains(p) and _free(x, y, lane, hs, clear=.3):
            yield "furniture/bench", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0