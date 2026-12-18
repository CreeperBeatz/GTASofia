"""Cell c45_16 - village-style quarter: 501-va, 506-ta, 509-ta and two service roads,
scattered 1-3 floor houses with gardens between them.

Yard life at lod 0: clinker door aprons, clotheslines, wood piles, mailbox posts.
On the pavement: a few benches under the street trees and two waste bins.
lod 1 adds nothing (far views keep the plain gardens).

Stands alone: nothing imported from other cell or landmark files.
"""
import math

import shapely
from shapely.geometry import Point, Polygon

from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes, metres -----------------------------------------------------------------
POLE_H = 2.1            # clothesline poles
POLE_S = .07            # square section of the poles
LINE_Z = 1.85           # clothesline height
LINE_S = .025           # clothesline thickness
APRON_L, APRON_D = 1.8, 1.3     # clinker apron in front of the door
WOOD_L, WOOD_D, WOOD_H = 1.1, .45, .5      # one wood pile
MAIL_H = 1.15           # mailbox post height
YARD_BACK = 4.5         # clothesline stands this far behind a free wall
WOOD_BACK = .5          # wood pile against the wall
MAIL_BACK = 2.2         # mailbox post out from the door wall

MAIL_COLS = ["#5f6d74", "#7d6a68", "#6d7460"]     # muted, sun-faded box colours
WOOD_COLS = ["#8a6f4d", "#7a6a56", "#94795a"]


def _free_edges(b):
    """Outer edges with no neighbour: [(edge record, midpoint, outward normal, angle deg)]."""
    out = []
    for e in b["edges"]:
        if e["party"] > .5 or e["len"] < 1.2:
            continue
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        out.append((e, (mx, my), (nx, ny), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
    return out


def _foot(b, bounds, cx, cy, hl, hw, ang):
    """True when the whole footprint (cx, cy, half length hl, half width hw, rotated ang)
    stays inside the cell, out of the traffic lanes and out of every building."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    ring = [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))]
    for x, y in ring + [(cx, cy)]:
        if not (bounds[0] + .2 <= x <= bounds[2] - .2 and bounds[1] + .2 <= y <= bounds[3] - .2):
            return False
        if R.in_lane(x, y, .3):
            return False
    poly = Polygon(ring + ring[:1])
    for o in D.buildings:
        if shapely.Polygon(o["ring"]).buffer(-.25).intersects(poly):
            return False
    return True


def build(cell, m, lod):
    """Yard details near the camera; far views (lod 1) get nothing."""
    if lod:
        return
    bounds = D.cells[cell]["bounds"]
    for b in D.in_cell("buildings", cell):
        if b["levels"] > 2 or b["area"] > 240:
            continue                                    # only the village houses
        r = rng(b.id, "yard-life")
        edges = _free_edges(b)
        if not edges:
            continue
        gz = ground(*b["centre"])
        main = b.main_edge()
        for e, (mx, my), (nx, ny), ang in edges:
            u = rng(b.id, "edge", e["i"])
            if e["i"] == main["i"] and u.random() < .8:
                # clinker apron in front of the door: rectangle across the wall
                tx, ty = -ny, nx                            # along the wall
                L = min(APRON_L, e["len"] - .4)
                ring = [(mx + nx * .25 - tx * L / 2, my + ny * .25 - ty * L / 2),
                        (mx + nx * .25 + tx * L / 2, my + ny * .25 + ty * L / 2),
                        (mx + nx * (.25 + APRON_D) + tx * L / 2, my + ny * (.25 + APRON_D) + ty * L / 2),
                        (mx + nx * (.25 + APRON_D) - tx * L / 2, my + ny * (.25 + APRON_D) - ty * L / 2)]
                if _foot(b, bounds, mx + nx * (.25 + APRON_D / 2), my + ny * (.25 + APRON_D / 2), L / 2 + .05, APRON_D / 2 + .05, ang):
                    m.drape("clinker", Polygon(ring), .05, 1.2, "#9b8d7d")
            # ---- clothesline in the yard behind a free wall
            if u.random() < .42:
                back = YARD_BACK + u.uniform(0, 2)
                x0, y0 = mx + nx * back, my + ny * back
                x1, y1 = x0 - ny * 3.4, y0 + nx * 3.4
                ln = math.hypot(x1 - x0, y1 - y0)
                a = math.degrees(math.atan2(y1 - y0, x1 - x0))
                if (_foot(b, bounds, x0, y0, .25, .25, 0) and _foot(b, bounds, x1, y1, .25, .25, 0)
                        and _foot(b, bounds, (x0 + x1) / 2, (y0 + y1) / 2, ln / 2 + .1, .15, a)):
                    col = r.choice(WOOD_COLS)
                    for x, y in ((x0, y0), (x1, y1)):
                        g = ground(x, y)
                        m.box("wood", (x, y, g + POLE_H / 2 - .05), (POLE_S, POLE_S, POLE_H), 0, col)
                    m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, gz + LINE_Z), (ln, LINE_S, LINE_S), a, "#d8d5cc")
            # ---- wood pile against the wall
            elif u.random() < .35:
                x, y = mx + nx * WOOD_BACK, my + ny * WOOD_BACK
                if _foot(b, bounds, x, y, WOOD_L / 2 + .05, WOOD_D / 2 + .05, ang):
                    g = ground(x, y)
                    m.box("wood", (x, y, g + WOOD_H / 2 - .05), (WOOD_L, WOOD_D, WOOD_H), ang, r.choice(WOOD_COLS))
                    m.box("wood", (x, y, g + WOOD_H - .12), (WOOD_L - .2, WOOD_D - .12, .28), ang + 3, "#a08464")
        # ---- mailbox post near the door side
        ur = rng(b.id, "mail")
        if ur.random() < .45:
            e, (mx, my), (nx, ny), ang = edges[0]
            x, y = mx + nx * MAIL_BACK, my + ny * MAIL_BACK
            q = R.push_out(x, y, .5) or (x, y)
            if _foot(b, bounds, q[0], q[1], .25, .25, ang):
                g = ground(q[0], q[1])
                m.box("wood", (q[0], q[1], g + MAIL_H / 2 - .05), (.08, .08, MAIL_H), 0, "#6e5f4e")
                m.box("metal", (q[0], q[1], g + MAIL_H + .1), (.34, .22, .26), ang, ur.choice(MAIL_COLS))


def place(cell):
    """Benches under the street trees and two waste bins on the pavement."""
    sf = surfaces(cell)
    pav = [g for g in getattr(sf.get("pavement"), "geoms", [sf.get("pavement")])
           if g is not None and not g.is_empty and 10 < g.area < 400]
    roads = [R.line(r) for r in R.drivable() if not r["bridge"] and not r["tunnel"]]
    seen = []
    for g in sorted(pav, key=lambda g: -g.area):
        if len(seen) >= 3:
            break
        c = g.representative_point()
        if any(c.distance(s) < 70 for s in seen):
            continue
        if not _clear_b(c, roads):
            continue
        seen.append(c)
        x, y = c.x, c.y
        L, d = min(((L.project(c), L) for L in roads), key=lambda t: t[0])
        p = d.interpolate(L)
        rot = math.degrees(math.atan2(p.y - y, p.x - x))
        yield "furniture/bench", x, y, ground(x, y) + .13, rot, 1.0
    for target in ((7332, 1628), (7388, 1672)):            # garage row, old village corner
        g = min(pav, key=lambda g: g.representative_point().distance(Point(*target)), default=None)
        if g is None:
            continue
        c = g.representative_point()
        if _clear_b(c, roads):
            yield "furniture/bin_steel", c.x, c.y, ground(c.x, c.y) + .13, 0, 1.0


def _clear_b(c, roads):
    if R.in_lane(c.x, c.y, .4):
        return False
    for o in D.buildings:
        if shapely.Polygon(o["ring"]).buffer(-.3).contains(c):
            return False
    return True