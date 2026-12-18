"""Krasno Selo c08_10: the old centre - school 25 OU, church 'Рождество Богородично',
kiosk Ермон, the 5-8 floor blocks along Д. Дончев / Плиска and the parking entries.

What the generic modules leave empty and this adds (lod 0):
  - worn dirt-gravel paths from every staircase door and shop door out to the pavement;
  - a flower-bed ring around the church, with flower clumps in the soil;
  - a flagpole with the tricolour by the school gate;
  - concrete bollards + a striped barrier post at the three parking entries.
"""
import math
import shapely
from shapely.geometry import Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_IDS = ("w117089518", "w437682552", "w1185779474", "w167325619", "w1332936638",
            "w167325426", "w167324537", "w117089499", "w117089539")
CHURCH = "w117089512"
SCHOOL_GATE = ("w117089539", "main")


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


def church_bed(m, lane, hs, r):
    """Soil ring with flower clumps around the church, set just off its walls."""
    ch = D.by_id[CHURCH].poly()
    x0, y0, x1, y1 = ch.bounds
    outer = box(x0 - 2.2, y0 - 2.2, x1 + 2.2, y1 + 2.2)
    soil = outer.difference(ch.buffer(0.9))
    m.drape("soil", soil, .1, 2.5)
    cols = ["#a8402f", "#c39a3a", "#8d5a8f", "#c05a2e", "#b7c0c4", "#d0d4d8"]
    n = 0
    for _ in range(220):
        if n >= 26: break
        cx, cy = r.uniform(x0 - 2.0, x1 + 2.0), r.uniform(y0 - 2.0, y1 + 2.0)
        p = Point(cx, cy)
        if not soil.contains(p) or not _free(cx, cy, lane, hs, clear=.3): continue
        if ch.buffer(1.3).contains(p): continue
        n += 1
        h = r.uniform(.24, .42)
        col = r.choice(cols)
        for rot in (0, math.pi / 2):                            # two crossed clump cards
            ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * .3, sa * .3
            z = ground(cx, cy) + .1
            m.quad("plastic", (cx - dx, cy - dy, z), (cx + dx, cy + dy, z),
                   (cx + dx, cy + dy, z + h), (cx - dx, cy - dy, z + h), color=col)


def flagpole(m, r):
    """8 m pole with the Bulgarian tricolour by the school gate (normal of the main entrance)."""
    b = D.by_id["w117089539"]
    for e in b.get("entrances") or []:
        if e.get("kind") != "main": continue
        i, at = e["edge"], e["at"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        L = math.dist(p, q); d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); n = (d[1], -d[0])
        door = (p[0] + d[0] * at, p[1] + d[1] * at)
        px, py = door[0] + n[0] * 4.5, door[1] + n[1] * 4.5
        if not (D.cells["c08_10"]["bounds"][0] < px < D.cells["c08_10"]["bounds"][2]
                and D.cells["c08_10"]["bounds"][1] < py < D.cells["c08_10"]["bounds"][3]): continue
        z = ground(px, py); H = 8.0
        m.tube("metal", [(px, py, z - .1), (px, py, z + H)], .07, 8, color="#c8ccd0")
        m.prism("concrete", [(px - .25, py - .25), (px + .25, py - .25), (px + .25, py + .25), (px - .25, py + .25)], z - .05, z + .25)
        # flag towards the street, a little slack, three horizontal stripes
        u = (n[0] + r.uniform(-.2, .2), n[1] + r.uniform(-.2, .2))
        ul = math.hypot(*u); u = (u[0] / ul, u[1] / ul)
        W, sh = 1.8, .40
        zt = z + H - .12
        for k, col in enumerate(("#e9e7e0", "#1e7a4c", "#c33a2e")):
            za, zb = zt - k * sh, zt - (k + 1) * sh
            sag = .06 * math.sin(math.pi * .5)
            m.quad("fabric", (px + u[0] * .06, py + u[1] * .06, za),
                   (px + u[0] * W, py + u[1] * W, za - sag),
                   (px + u[0] * W, py + u[1] * W, zb - sag),
                   (px + u[0] * .06, py + u[1] * .06, zb), color=col)
        break


def parking_marks(m, lane, hs, r):
    """At each mapped parking entry: two concrete bollards and one red/white barrier post."""
    near = shapely.box(*D.cells["c08_10"]["bounds"]).buffer(30)
    roads = [rd for rd in R.drivable() if not rd["tunnel"] and not rd["bridge"] and R.line(rd).intersects(near)]
    for p in D.points.get("parking_entrance", []):
        if p.get("cell") != "c08_10": continue
        x, y = p["x"], p["y"]
        best, bd = None, 1e9
        for rd in roads:
            ln = R.line(rd)
            dd = ln.distance(Point(x, y))
            if dd < bd: bd, best = dd, (rd, ln)
        if best is None: continue
        ln = best[1]
        t = ln.interpolate(ln.project(Point(x, y)))
        c = list(ln.coords); k = c.index(t.coords[0]) if t.coords[0] in c else 0
        a = c[max(0, k - 1)]; b = c[min(len(c) - 1, k + 1)]
        tl = math.dist(a, b) or 1.0
        perp = (-(b[1] - a[1]) / tl, (b[0] - a[0]) / tl)
        for s in (-1, 1):
            bx_, by_ = x + perp[0] * 2.6 * s, y + perp[1] * 2.6 * s
            if not _free(bx_, by_, lane, hs, clear=.25): continue
            gz = ground(bx_, by_); h = .17
            ring = [(bx_ - h, by_ - h), (bx_ + h, by_ - h), (bx_ + h, by_ + h), (bx_ - h, by_ + h)]
            m.prism("concrete", ring, gz - .05, gz + .55)
            if s > 0:                                           # the striped post on one side only
                m.tube("plastic", [(bx_, by_, gz + .3), (bx_, by_, gz + 1.05)], .05, 6, color="#d8d5cc")
                m.tube("plastic", [(bx_, by_, gz + .35), (bx_, by_, gz + .62)], .055, 6, color="#b03a2e")
                m.tube("plastic", [(bx_, by_, gz + .78), (bx_, by_, gz + 1.0)], .055, 6, color="#b03a2e")


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "cells")
    lane, hs, bx = _nets(cell)
    worn_paths(cell, m, lane, hs, bx, PATH_IDS)
    church_bed(m, lane, hs, r)
    flagpole(m, r)
    parking_marks(m, lane, hs, r)


def place(cell):
    r = rng(cell, "place")
    lane, hs, _ = _nets(cell)
    S = surfaces(cell)
    pave = unary_union([S[k] for k in ("pavement", "path_paved") if k in S and S[k] is not None and not S[k].is_empty])
    # bench, bin and bike rack by the school gate
    b = D.by_id["w117089539"]
    for e in b.get("entrances") or []:
        if e.get("kind") != "main": continue
        i, at = e["edge"], e["at"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        L = math.dist(p, q); d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); n = (d[1], -d[0])
        t = (-n[1], n[0])
        door = (p[0] + d[0] * at, p[1] + d[1] * at)
        items = [("furniture/bench", 3.2, 0.0, math.degrees(math.atan2(-n[1], -n[0]))),
                 ("furniture/bin_steel", 3.0, 2.6, 0.0),
                 ("furniture/bike_rack", 5.5, -3.2, math.degrees(math.atan2(n[1], n[0])))]
        for name, along, side, rot in items:
            x, y = door[0] + n[0] * along + t[0] * side, door[1] + n[1] * along + t[1] * side
            if _free(x, y, lane, hs, clear=.4):
                yield name, x, y, ground(x, y) + .13, rot, 1.0
        break
    # shrubs at the four corners of the church bed
    ch = D.by_id[CHURCH].poly()
    x0, y0, x1, y1 = ch.bounds
    for x, y in ((x0 - 2.8, y0 - 2.8), (x1 + 2.8, y0 - 2.8), (x0 - 2.8, y1 + 2.8), (x1 + 2.8, y1 + 2.8)):
        if _free(x, y, lane, hs, clear=.3):
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.9, 1.4)