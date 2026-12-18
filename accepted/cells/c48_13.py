"""Cell c48_13 - villa streets of Hristo Botev south-west (515-, 517-, 518-, 520-, 523-rita).

One-storey houses of the 60s-80s behind their garden fences. The generic ground draws the
fences but leaves them unbroken where no path is mapped, so the front yards read as one
blank wall. This file puts the life back: a gate in every fence at the house door, a worn
path gate-to-door, clothes lines and vegetable plots in the side yards, and the young
trees, shrubs and bins a resident would have planted and left there.
"""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiLineString, box
from ks import D, ground, rng, surfaces
from ks import roads as R

GW = 2.4                      # gate leaf width, two leaves
POST = .22                    # gate post side
CONC = "#b0aca3"
WOOD = ["#8a7a68", "#7a6a56", "#94836c", "#6e5f4e"]
GATE_M = ["#5a675d", "#6d5a49", "#7c7e7e", "#5e6970"]          # weathered gate green / brown / grey
RUST = "#8a5f43"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _chain(segs):
    """Chain (p, q) segments into polylines by shared endpoints (same idea as the barrier module)."""
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b)); ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs); runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]: continue
        used[i] = True; run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]; step = None
                for j, q in ends.get(p, ()):
                    if not used[j]: step = (j, q); break
                if step is None: break
                j, q = step; used[j] = True
                if which: run.append(q)
                else: run.insert(0, q)
        runs.append(run)
    return runs


def _fences(cell):
    """The garden fence runs along the pavement, with the type the barrier module chose for each."""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return [], []
    houses = [b for b in D.in_cell("buildings", cell) if b.get("kind") in ("house", "yes") and (b.get("levels") or 1) <= 3]
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    runs, accepted = [], []
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0: segs.append((p, q))
        if not segs: continue
        for run in _chain(segs):
            ls = LineString(run)
            if ls.length < 3: continue
            if any(ls.distance(acc) < 1.2 for acc in accepted): continue
            accepted.append(ls)
            key = (round(run[0][0]), round(run[0][1]), round(run[-1][0]), round(run[-1][1]))
            rr = rng(cell, "garden", *key)
            kind = rr.choices(("hedge", "wall", "bars", "picket"), (35, 30, 22, 13))[0]
            h = {"hedge": 1.1 + rr.uniform(-.05, .15), "wall": rr.uniform(1.5, 1.9),
                 "bars": rr.uniform(1.5, 1.8), "picket": rr.uniform(1.3, 1.6)}[kind]
            runs.append((ls, kind, h, key))
    return runs, houses


def _doors(houses):
    """Door point of every house, half a metre in front of its door wall."""
    out = []
    for b in houses:
        ed = b.get("entrances") or []
        i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
        if i is None: continue
        e = b.edges[i]; ring = b.ring
        p, q = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
        mid = (p + q) / 2
        out.append((b, Point(*(mid + np.asarray(e["normal"], dtype=float) * .5))))
    return out


def _gates(cell, runs, houses):
    """One gate per house, on the fence run in front of its door; never two within 7 m of a run."""
    bs = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    cand = []
    for b, door in _doors(houses):
        for k, (ls, kind, h, key) in enumerate(runs):
            if ls.distance(door) > 13: continue
            t = ls.project(door)
            if t < 1.2 or t > ls.length - 1.2: continue
            g = ls.interpolate(t)
            if any(pl.distance(g) < .7 for pl in bs): continue      # fence standing on a house wall: no gate
            cand.append((k, t, ls, kind, h, door, b))
    cand.sort(key=lambda c: (c[0], c[1]))
    last, out = {}, []
    for c in cand:
        if c[1] - last.get(c[0], -99) < 7: continue
        last[c[0]] = c[1]
        out.append(c)
    return out


def _at(ls, t, dt=.3):
    a = np.asarray(ls.interpolate(max(t - dt, 0)).coords)[0]
    b = np.asarray(ls.interpolate(min(t + dt, ls.length)).coords)[0]
    return a, b


def _gate(m, x, y, ang, kind, h, r):
    """Gate leaf + posts in a fence run: wall -> two planked leaves, bars -> barred leaf, picket -> boarded leaf."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    T = lambda u, v=0.0: (x + c * u - s * v, y + s * u + c * v)
    z = ground(x, y)
    col = r.choice(GATE_M + WOOD)
    for u in (-GW / 2 - POST / 2, GW / 2 + POST / 2):                          # posts with a cap
        px, py = T(u)
        m.box("concrete", (px, py, z + (h + .12) / 2 - .1), (POST, POST, h + .12), ang, CONC)
        m.box("concrete", (px, py, z + h + .14), (POST + .06, POST + .06, .06), ang, "#bfbab0")
    hh = h - .22
    if kind == "bars":
        a, b = T(-GW / 2 + .05), T(GW / 2 - .05)
        for v, wdt in ((.06, .045), (hh, .045), (hh * .5, .03)):                # frame + mid rail
            m.tube("metal", [(a[0], a[1], z + v), (b[0], b[1], z + v)], wdt, 4, col)
        for k in range(1, 7):                                                    # bars
            u = -GW / 2 + GW * k / 7
            q = T(u)
            m.tube("metal", [(q[0], q[1], z + .06), (q[0], q[1], z + hh)], .02, 4, col if r.random() > .15 else RUST)
    elif kind == "picket":
        for u in (-GW / 4 - .02, GW / 4 + .02):                                  # two leaves of boards
            a, b = T(u - GW / 4 + .03), T(u + GW / 4 - .03)
            m.quad("wood", (a[0], a[1], z + .06), (b[0], b[1], z + .06), (b[0], b[1], z + hh), (a[0], a[1], z + hh), col)
            for v in (hh * .3, hh * .75):
                m.tube("wood", [(a[0], a[1], z + v), (b[0], b[1], z + v)], .025, 4, "#6e5f4e")
    else:
        for u in (-GW / 4 - .02, GW / 4 + .02):                                  # planked leaves, a shade apart
            col2 = col if r.random() < .6 else r.choice(GATE_M + WOOD)
            a, b = T(u - GW / 4 + .04), T(u + GW / 4 - .04)
            m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + .05 + hh / 2), (GW / 2 - .1, .06, hh), ang, col2)
            for v in (hh * .3, hh * .72):
                m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + v), (GW / 2 - .1, .09, .09), ang, "#6e5f4e")
        a = T(-.12, .07); b = T(.12, .07)
        m.tube("metal", [(a[0], a[1], z + hh * .55), (b[0], b[1], z + hh * .55)], .015, 4, "#84898e")   # handle bar


def _paths(m, gates, cell, houses):
    """Worn path from the gate to the door: concrete slabs or bare earth, inside the yard only."""
    sf = surfaces(cell)
    yl = [y for y in _polys(sf.get("yard")) if y.geom_type == "Polygon"]
    sheds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell) if b.get("kind") not in ("house", "yes")]
    others = [Polygon(b["ring"]) for b in houses]
    for k, t, ls, kind, h, door, b in gates:
        r = rng(b["id"], "path")
        gx, gy = ls.interpolate(t).coords[0]
        strip = LineString([(gx, gy), (door.x, door.y)])
        if strip.length < 2.0: continue
        poly = strip.buffer(.55, cap_style=2)
        yard = min(yl, key=lambda y: y.distance(Point(gx, gy)), default=None)
        if yard is not None: poly = poly.intersection(yard)
        if poly.is_empty: continue
        if any(poly.intersects(p.buffer(.25)) for p in sheds): continue
        if any(poly.intersects(p.buffer(.2)) for p, pb2 in zip(others, houses) if pb2 is not b): continue
        mat, col = ("paving", None) if r.random() < .55 else ("soil", "#b7a98f")
        m.drape(mat, poly, .09, 1.2, col)


def _clothes(m, cell, houses, gates):
    """A line between two poles in a side yard, a few clothes on it."""
    sf = surfaces(cell)
    yl = [y for y in _polys(sf.get("yard")) if y.geom_type == "Polygon"]
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    done = 0
    for b in houses:
        r = rng(b["id"], "line")
        if r.random() > .12 or done >= 12: continue
        cands = [e for e in (b.edges or []) if e["len"] > 4]
        if not cands: continue
        e = r.choice(cands); i = e["i"]; ring = b.ring
        p, q = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
        mid = (p + q) / 2; n = np.asarray(e["normal"], dtype=float)
        a = mid - n * 2.2
        u = (q - p) / max(1e-9, np.linalg.norm(q - p))
        p0, p1 = a - u * 3.0, a + u * 3.0
        if not all(any(y.covers(pt) for y in yl) for pt in (Point(*p0), Point(*p1))): continue
        if any(any(pl.covers(Point(*pp)) for pl in blds) for pp in (p0, p1, tuple(a))): continue
        if any(g[2].distance(Point(*a)) < 1.6 for g in gates): continue
        m.tube("wood", [(p0[0], p0[1], ground(*p0) - .1), (p0[0], p0[1], ground(*p0) + 2.05)], .045, 5, "#8a7a68")
        m.tube("wood", [(p1[0], p1[1], ground(*p1) - .1), (p1[0], p1[1], ground(*p1) + 2.05)], .045, 5, "#8a7a68")
        za = ground(*a) + 1.95
        m.tube("metal", [(p0[0], p0[1], ground(*p0) + 1.95), (p1[0], p1[1], za)], .012, 4, "#9a9a94")
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]); cc, ss = math.cos(ang), math.sin(ang)
        for k in range(3):                                                        # a few clothes on the line
            t = .25 + .25 * k
            cx, cy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            wdt, hgt = .55, .75
            col = r.choice(["#b5b1a8", "#8fae94", "#a85a44", "#5c6165", "#d8d4c6", "#7d8288"])
            m.quad("fabric", (cx - cc * wdt / 2 - ss * .02, cy - ss * wdt / 2 + cc * .02, za - .02),
                   (cx + cc * wdt / 2 - ss * .02, cy + ss * wdt / 2 + cc * .02, za - .02),
                   (cx + cc * wdt / 2 + ss * .02, cy + ss * wdt / 2 - cc * .02, za - .02 - hgt),
                   (cx - cc * wdt / 2 + ss * .02, cy - ss * wdt / 2 - cc * .02, za - .02 - hgt), col)
        done += 1


def _plots(m, cell, houses, gates):
    """Small vegetable plots: soil, a low wire fence on posts, rows of what grows."""
    sf = surfaces(cell)
    yl = [y for y in _polys(sf.get("yard")) if y.geom_type == "Polygon" and y.area > 120]
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    bad = [g for g in (sf.get("pavement"), sf.get("carriageway")) if g is not None]
    done = 0
    for b in houses:
        r = rng(b["id"], "plot")
        if r.random() > .09 or done >= 7 or not yl: continue
        y = r.choice(yl)
        c = y.representative_point()
        x0, y0, x1, y1 = y.bounds
        for _ in range(14):
            cx = c.x + r.uniform(-.12, .12) * (x1 - x0); cy = c.y + r.uniform(-.12, .12) * (y1 - y0)
            wdt, dpt = r.uniform(4.0, 5.5), r.uniform(2.8, 3.6)
            a = r.choice([0, 90, 0, 90])
            cc, ss = math.cos(math.radians(a)), math.sin(math.radians(a))
            corners = [(cx + u * cc - v * ss, cy + u * ss + v * cc) for u, v in
                       ((-wdt / 2, -dpt / 2), (wdt / 2, -dpt / 2), (wdt / 2, dpt / 2), (-wdt / 2, dpt / 2))]
            poly = Polygon(corners)
            if not y.covers(poly.buffer(.4)): continue
            if any(poly.buffer(.3).intersects(pl) for pl in blds): continue
            if any(poly.buffer(.3).intersects(g2) for g2 in bad): continue
            if any(g[2].distance(poly) < 1.0 for g in gates): continue
            m.drape("soil", poly, .12, 1.2, "#8a7660")
            per = list(poly.exterior.coords)
            for u in range(4):                                                    # posts at corners and mids
                p0, p1 = np.asarray(per[u]), np.asarray(per[(u + 1) % 4])
                for t in (0.0, .5):
                    pp = p0 + (p1 - p0) * t
                    m.box("wood", (pp[0], pp[1], ground(*pp) + .45), (.07, .07, .95), 0, "#8a7a68")
            for hv in (.35, .65, .9):                                              # three wire rails
                for u in range(4):
                    p0, p1 = np.asarray(per[u]), np.asarray(per[(u + 1) % 4])
                    m.tube("metal", [(p0[0], p0[1], ground(*p0) + hv), (p1[0], p1[1], ground(*p1) + hv)], .012, 4, "#9a9a94")
            for k in range(3):                                                      # rows of greens
                t = (k + 1) / 4
                u0 = np.asarray(per[0]) + (np.asarray(per[1]) - np.asarray(per[0])) * t
                u1 = np.asarray(per[3]) + (np.asarray(per[2]) - np.asarray(per[3])) * t
                m.tube("flat", [(u0[0], u0[1], ground(*u0) + .16), (u1[0], u1[1], ground(*u1) + .16)], .17, 4, "#5a6b3a")
            done += 1
            break


def _piers(m, runs, gates, cell):
    """Concrete piers every few metres along the long plaster walls that face a street,
    so a 40 m run of blank plaster reads as built wall and not as a screen."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    bx = box(x0 - 60, y0 - 60, x1 + 60, y1 + 60)
    roads = [LineString(r["pts"]) for r in D.roads
             if not r.get("tunnel") and len(r["pts"]) > 1 and LineString(r["pts"]).intersects(bx)]
    if not roads: return
    gpts = [ls.interpolate(t) for _, t, ls, _, _, _, _ in gates]
    for ls, kind, h, key in runs:
        if kind != "wall" or ls.length < 8: continue
        if min(l.distance(ls.interpolate(ls.length / 2)) for l in roads) > 9: continue
        n = max(2, int(round(ls.length / 5.5)))
        for k in range(1, n):
            t = ls.length * k / n
            if any(g.distance(ls.interpolate(t)) < 2.0 for g in gpts): continue
            px, py = ls.interpolate(t).coords[0]
            zb, top = ground(px, py) - .1, ground(px, py) + h + .06
            m.box("concrete", (px, py, (zb + top) / 2), (.32, .32, top - zb), 0, "#a5a197")


def build(cell, m, lod):
    if lod: return
    runs, houses = _fences(cell)
    if not runs or not houses: return
    gates = _gates(cell, runs, houses)
    _piers(m, runs, gates, cell)
    for k, t, ls, kind, h, door, b in gates:
        r = rng(b["id"], "gate")
        gx, gy = ls.interpolate(t).coords[0]
        a, b2 = _at(ls, t)
        ang = math.degrees(math.atan2(b2[1] - a[1], b2[0] - a[0]))
        _gate(m, gx, gy, ang, kind, h, r)
    _paths(m, gates, cell, houses)
    _clothes(m, cell, houses, gates)
    _plots(m, cell, houses, gates)


def place(cell):
    """Extra planting and street furniture of the front yards: fruit trees, shrubs along the fences, bins at the gates."""
    sf = surfaces(cell)
    yl = [y for y in _polys(sf.get("yard")) if y.geom_type == "Polygon" and y.area > 60]
    pav = sf.get("pavement")
    runs, houses = _fences(cell)
    if not houses: return
    gates = _gates(cell, runs, houses)
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    gpath = [LineString([(ls.interpolate(t).x, ls.interpolate(t).y), (d.x, d.y)]) for _, t, ls, _, _, d, _ in gates]
    seen = set()

    def free(x, y, gap, bgap=2.5):
        pt = Point(x, y)
        if (round(x, 1), round(y, 1)) in seen: return False
        if R.in_lane(x, y, .3) or any(pl.covers(pt) for pl in blds): return False
        if any(pl.distance(pt) < bgap for pl in blds): return False
        if any(g.distance(pt) < gap for g in gpath): return False
        return True

    r = rng(cell, "plant")
    for b in houses:                                                              # a fruit tree in most gardens
        if r.random() > .55: continue
        y = min(yl, key=lambda y2: y2.distance(Point(*b["centre"])), default=None)
        if y is None: continue
        c = y.representative_point()
        for _ in range(10):
            x = c.x + r.uniform(-.18, .18) * (y.bounds[2] - y.bounds[0]); yy = c.y + r.uniform(-.18, .18) * (y.bounds[3] - y.bounds[1])
            if not free(x, yy, 3.0) or not y.covers(Point(x, yy)): continue
            seen.add((round(x, 1), round(yy, 1)))
            yield "trees/fruit", x, yy, ground(x, yy) + .06, r.uniform(0, 360), r.uniform(.75, 1.1)
            break
    for g in gates:                                                                # shrubs along the fence, away from the gate
        ls, t = g[2], g[1]
        if r.random() > .8: continue
        side = 1 if r.random() < .5 else -1
        door = np.asarray(g[5].coords)[0]
        for k in range(r.choice((1, 2, 2))):
            tt = t + side * r.uniform(2.2, 6.0) * (k + 1) / 1.5
            if tt < .5 or tt > ls.length - .5: continue
            px, py = ls.interpolate(tt).coords[0]
            inward = np.asarray((door[0] - px, door[1] - py)); inward /= max(1e-9, np.linalg.norm(inward))
            x, yy = px + inward[0] * r.uniform(.8, 1.6), py + inward[1] * r.uniform(.8, 1.6)
            if not free(x, yy, .8, 1.5) or not any(y.covers(Point(x, yy)) for y in yl): continue
            seen.add((round(x, 1), round(yy, 1)))
            yield "trees/shrub", x, yy, ground(x, yy) + .06, r.uniform(0, 360), r.uniform(.7, 1.25)
    for g in gates:                                                                # a bin at the gate, some bags beside it
        if r.random() > .4: continue
        ls = g[2]; t = g[1]
        px, py = ls.interpolate(t).coords[0]
        door = np.asarray(g[5].coords)[0]
        d = np.asarray((px - door[0], py - door[1])); d /= max(1e-9, np.linalg.norm(d))
        x, yy = px + d[0] * .95, py + d[1] * .95
        if R.in_lane(x, yy, .3) or any(pl.covers(Point(x, yy)) for pl in blds): continue
        z = ground(x, yy) + (.13 if pav is not None and pav.covers(Point(x, yy)) else .06)
        yield "furniture/bin_steel", x, yy, z, r.uniform(0, 360), 1.0
        if r.random() < .3:
            yield "furniture/trashbag", x + r.uniform(-.7, .7), yy + r.uniform(-.7, .7), ground(x, yy) + .06, r.uniform(0, 360), r.uniform(.8, 1.1)