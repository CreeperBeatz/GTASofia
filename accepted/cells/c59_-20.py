"""c59_-20 - village lanes of the Gorublyane centre (Iskar, Dejan Popov, Bote Borbovkov).
Small houses with deep yards behind low fences; what the generic modules leave empty:
worn dirt paths from gate to street, wire / pipe / plastic-post fences with a gate gap
where the path crosses, clothes lines in the yards, a bench under a tree, bins at the shops.
All heights from ground(x, y); nothing in a traffic lane; deterministic rng per building.
"""
import math
import re
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FENCE_STEP = 2.6          # post spacing along a fence, m
FENCE_AHEAD = 2.2         # fence line this far in front of the road edge (at the pavement), m
FENCE_MAX = 7.0           # houses farther from a street than this get no street fence
GATE_W = 2.4              # gate gap where the worn path crosses the fence
PATH_W = (0.8, 1.1)       # worn path width, m
DZ_PATH = .085            # a shade above the yard surface (.06), below the pavement (.13)

_ZD = {"pavement": .13, "path_paved": .13, "cycleway": .13, "yard": .06, "grass": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0}


def _prep(cell):
    """surfaces of the cell, prepared for contains() tests."""
    S = {}
    for k, g in surfaces(cell).items():
        if g is not None and not g.is_empty:
            shapely.prepare(g)
            S[k] = g
    return S


def _cls(S, x, y):
    for k in ("carriageway", "pavement", "path_paved", "yard", "grass", "path_unpaved", "bare", "building"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return k
    return None


def _roads_of(cell):
    """road centre lines of this cell and its 8 neighbours (streets are whole, may leave the square)."""
    mo = re.match(r"c(-?\d+)_(-?\d+)$", cell)
    c0, r0 = int(mo.group(1)), int(mo.group(2))
    lines = []
    for dc in (-1, 0, 1):
        for dr in (-1, 0, 1):
            try:
                rs = D.in_cell("roads", "c%d_%d" % (c0 + dc, r0 + dr))
            except Exception:
                continue
            for r in rs:
                if r["kind"] in ("residential", "service") and len(r["pts"]) > 1:
                    lines.append((LineString(r["pts"]), r.get("width") or 6.0))
    return lines


def _lane(box30):
    """the checker's traffic-lane area: every drivable road near the cell, centre line buffered width/2 - .1."""
    ls = [R.line(r).buffer((r.get("width") or 6.0) / 2 - .1, cap_style=2)
          for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(box30)]
    return shapely.union_all(ls) if ls else None


def _fence(m, m1, m2, r, box, a0, a1, s, gate_at):
    """one straight fence run along m1->m2 from a0 to a1 (m along the line): posts + rails, three village styles.
    gate_at: absolute t of the gate gap (where the path crosses), or None for no gate."""
    L = a1 - a0
    if L < 1.6:
        return
    ux, uy = (m2[0] - m1[0]) / math.dist(m1, m2), (m2[1] - m1[1]) / math.dist(m1, m2)
    ang = math.degrees(math.atan2(uy, ux))
    if s < .45:                                     # concrete posts, three wire rails
        post_mat, post_col, ph, pw = "concrete", "#a9a49a", 1.5, .09
        rails = ((1.35, .03, "#82868a"), (1.0, .03, "#82868a"), (.65, .03, "#82868a"))
    elif s < .8:                                    # metal tube fence
        post_mat, post_col, ph, pw = "metal", "#6d7073", 1.2, .05
        rails = ((1.1, .05, "#77797c"), (.62, .05, "#77797c"))
    else:                                           # plastic-coated wire on light posts
        post_mat, post_col, ph, pw = "metal", r.choice(["#d8d4c6", "#c9c2a8", "#b9bdba"]), 1.0, .05
        rails = ((.9, .022, "#a7aba6"), (.5, .022, "#a7aba6"))
    t = .5
    while t < a1 - .3:
        if t >= a0 and (gate_at is None or abs(t - gate_at) > GATE_W / 2):
            x, y = m1[0] + ux * t, m1[1] + uy * t
            if box.contains(Point(x, y)):
                z = ground(x, y)
                m.box(post_mat, (x, y, z + ph / 2 - .12), (pw, pw, ph + .12), ang, post_col)
        t += FENCE_STEP
    runs = []                                       # rails: one run, or two with the gate open in the middle
    if gate_at is not None and a0 < gate_at < a1:
        runs = [(a0, gate_at - GATE_W / 2), (gate_at + GATE_W / 2, a1)]
    else:
        runs = [(a0, a1)]
    for a, b in runs:
        if b - a < .4:
            continue
        cx, cy = m1[0] + ux * (a + b) / 2, m1[1] + uy * (a + b) / 2
        for h, th, col in rails:
            z = ground(cx, cy)
            m.box("metal", (cx, cy, z + h), (b - a, th, th), ang, col)


def build(cell, m, lod):
    if lod > 1:
        return                                        # far away: the ground modules carry it
    box = cell_box(cell)
    S = _prep(cell)
    lane = _lane(box.buffer(30))
    lines = _roads_of(cell)
    bs = [b for b in D.buildings if b.cell == cell and b.kind in ("house", "apartments", "yes", "residential")]
    bpolys = [(b, Polygon(b.ring)) for b in D.buildings if b.cell == cell and b.ring]

    for b in bs:
        r = rng(b.id, "yard")
        ed = []
        for e in (b.edges or []):                                   # named-road edges, plus any edge within 14 m of a street
            if (e.get("party") or 0) >= .5 or e["len"] <= 3.5:
                continue
            R1 = b.ring
            m1x, m1y = (R1[e["i"]][0] + R1[(e["i"] + 1) % len(R1)][0]) / 2, (R1[e["i"]][1] + R1[(e["i"] + 1) % len(R1)][1]) / 2
            d = min((ln.distance(Point(m1x, m1y)) for ln, _w in lines), default=999)
            if e.get("road") or d < 14:
                ed.append(e)
        ed.sort(key=lambda e: e.get("road_dist", 999))
        sel = []
        for e in ed:                                              # front and, if very different, the side front
            if not sel or math.degrees(math.acos(max(-1.0, min(1.0,
                    sel[0]["normal"][0] * e["normal"][0] + sel[0]["normal"][1] * e["normal"][1])))) > 60:
                sel.append(e)
            if len(sel) == 2:
                break
        info = {}
        for e in ed:                                              # per edge: path line, fence offset, gate
            R0 = b.ring
            p, q = R0[e["i"]], R0[(e["i"] + 1) % len(R0)]
            nx, ny = e["normal"]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)

            # nearest street line, distance to it, and the worn path from the gate to the pavement
            g = Point(mid)
            best = min(((ln.project(g), ln, w) for ln, w in lines), key=lambda t: t[0])
            ln, w = best[1], best[2]
            pl = ln.interpolate(best[0])
            dx, dy = mid[0] - pl.x, mid[1] - pl.y
            dl = math.hypot(dx, dy) or 1.0
            ux, uy = dx / dl, dy / dl                     # unit vector from the road towards the house
            rd = min(dl, e.get("road_dist") or dl)
            # scan from the house towards the street: last yard point (= fence line), first pavement point (= path end)
            yard_last, fence_off, f_src = 1.0, None, None
            end = (mid[0] - ux * max(rd - w / 2 - .3, 0), mid[1] - uy * max(rd - w / 2 - .3, 0))
            for i in range(int(max(rd - w / 2 - 1.0, 0) / .4) + 1):
                t = 1.0 + i * .4
                cl = _cls(S, mid[0] - ux * t, mid[1] - uy * t)
                if cl in ("yard", "grass", "bare"):
                    yard_last = t
                elif cl == "building":
                    break                               # the street is on the far side: no fence line here
                elif cl in ("pavement", "path_paved") and fence_off is None:
                    fence_off = t - .45                  # fence just behind the pavement
                    f_src = "pav"
                    end = (mid[0] - ux * (t - .3), mid[1] - uy * (t - .3))
            if fence_off is None:
                fence_off = yard_last if yard_last < rd - w / 2 - .5 else None
            gate = (mid[0] - ux * (fence_off or 0), mid[1] - uy * (fence_off or 0)) if fence_off else mid
            info[e["i"]] = (p, q, nx, ny, mid, ux, uy, fence_off, end, gate, f_src)

        if lod == 0:                                 # worn path on the two fronts: house wall -> gate -> pavement
            for e in sel:
                p, q, nx, ny, mid, ux, uy, fence_off, end, gate, f_src = info[e["i"]]
                gw = r.uniform(*PATH_W)
                mx, my = (gate[0] + end[0]) / 2 - uy * r.uniform(-.5, .5), (gate[1] + end[1]) / 2 + ux * r.uniform(-.5, .5)
                pts = [(mid[0] + nx * .3, mid[1] + ny * .3), (mx, my), gate, end]
                strip = LineString(pts).buffer(gw / 2, cap_style=1, join_style=2).intersection(box)
                if lane is not None:
                    strip = strip.difference(lane)       # never one step onto the tarmac
                if not strip.is_empty:
                    m.drape("soil", strip, DZ_PATH, 4.0)

        if lod:                                     # fences and clothes lines only up close
            continue
        for e in ed:                                 # a fence on every street-facing edge, like the village
            p, q, nx, ny, mid, ux, uy, fence_off, end, gate, f_src = info[e["i"]]
            # fence at the front of the yard, kept off the pavement and the traffic lane;
            # at the pavement it may be deep (village green in front), from the yard scan only near
            lim = 26.0 if f_src == "pav" else FENCE_MAX + 3
            if fence_off and fence_off < lim:
                shx, shy = -ux * fence_off, -uy * fence_off
                m1 = (p[0] + shx, p[1] + shy)
                m2 = (q[0] + shx, q[1] + shy)
                fm = ((m1[0] + m2[0]) / 2, (m1[1] + m2[1]) / 2)
                cl = _cls(S, *fm)
                if cl not in ("carriageway", "pavement", "building") and not R.in_lane(*fm, 1.0):
                    fl = LineString([m1, m2])
                    if not any(poly is not None and poly.intersects(fl) for _b, poly in bpolys if _b is not b):
                        if box.contains(Point(*m1)) and box.contains(Point(*m2)):
                            L = math.dist(m1, m2)
                            sx, sy = (m2[0] - m1[0]) / L, (m2[1] - m1[1]) / L
                            runs, t0, d0, t = [], None, 0.0, 0.0      # stretches of the line clear of the lane
                            while t <= L + .01:
                                tt = min(t, L)
                                x, y = m1[0] + sx * tt, m1[1] + sy * tt
                                d = 99.0 if lane is None else lane.distance(Point(x, y))
                                out = box.contains(Point(x, y)) and d > .25 and _cls(S, x, y) not in ("building",)
                                if out and t0 is None:
                                    t0, d0 = t, d
                                if not out and t0 is not None:
                                    f = min(max((d0 - .25) / max(d0 - d, 1e-6), 0.0), 1.0)   # where the line leaves the lane
                                    runs.append((t0, t0 + .5 * f))
                                    t0 = None
                                t += .5
                            if t0 is not None:
                                runs.append((t0, L))
                            s = rng(b.id, "fence", e["i"]).random()
                            for a0, a1 in runs:
                                gate_at = L / 2 if a0 < L / 2 < a1 else None
                                _fence(m, m1, m2, rng(b.id, "fence", e["i"]), box, a0, a1, s, gate_at)
                            # clothes line in the yard, mid-edge, between the house and the fence (fronts only)
                            if e in sel and r.random() < .3:
                                u2x, u2y = (q[0] - p[0]) / e["len"], (q[1] - p[1]) / e["len"]
                                c1 = (p[0] + u2x * e["len"] * .5 + nx * 2.2, p[1] + u2y * e["len"] * .5 + ny * 2.2)
                                c2 = (c1[0] + u2x * min(5.0, e["len"] * .4), c1[1] + u2y * min(5.0, e["len"] * .4))
                                if all(_cls(S, *c) in ("yard", "grass", "bare") and not R.in_lane(*c, .6) for c in (c1, c2)):
                                    z1, z2 = ground(*c1), ground(*c2)
                                    m.box("wood", (c1[0], c1[1], z1 + 1.05), (.07, .07, 2.3), 0, "#6b4a33")
                                    m.box("wood", (c2[0], c2[1], z2 + 1.05), (.07, .07, 2.3), 0, "#6b4a33")
                                    m.tube("metal", [(c1[0], c1[1], z1 + 2.15), ((c1[0] + c2[0]) / 2, (c1[1] + c2[1]) / 2, (z1 + z2) / 2 + 1.98),
                                                     (c2[0], c2[1], z2 + 2.15)], .012, 4, "#9aa0a4")

    # building site: a pile of blocks and a sheet panel, nothing else invented
    for a in D.in_cell("areas", cell):
        if "construction" not in str(a.get("kind")):
            continue
        ring = a.get("ring") or a.get("pts")
        if not ring:
            continue
        poly = Polygon(ring)
        cx, cy = poly.centroid.x, poly.centroid.y
        r = rng("c59_construction")
        for i in range(2):
            x, y = cx + r.uniform(-6, 6), cy + r.uniform(-6, 6)
            if _cls(S, x, y) in ("yard", "bare", "grass") and not R.in_lane(x, y, 1.0):
                m.box("brick", (x, y, ground(x, y) + .45), (1.2, .8, .9), r.uniform(0, 180), "#a87e64")
        x, y = cx + r.uniform(-8, 8), cy + r.uniform(-8, 8)
        if _cls(S, x, y) in ("yard", "bare", "grass") and not R.in_lane(x, y, 1.0):
            m.box("metal", (x, y, ground(x, y) + .9), (2.4, .06, 1.8), r.uniform(0, 180), "#8a5f43")


def place(cell):
    """benches under trees by the street, bins at the shops, one cabinet and a container group."""
    S = _prep(cell)
    lines = _roads_of(cell)

    def face(x, y):
        g = Point(x, y)
        ln, _w = min(((ln, w) for ln, w in lines), key=lambda t: t[0].project(g))
        t = ln.interpolate(ln.project(g))
        return math.degrees(math.atan2(t.y - y, t.x - x))

    trees = sorted([p for p in D.points.get("tree", []) if p["cell"] == cell], key=lambda p: (p["x"], p["y"]))
    n, k = 0, max(1, len(trees) // 7)
    for p in trees[::k]:
        if n >= 6:
            break
        x, y = p["x"], p["y"]
        if _cls(S, x, y) not in ("yard", "grass") or R.in_lane(x, y, .8):
            continue
        n += 1
        yield "furniture/bench", x, y, ground(x, y) + .06, face(x, y), 1.0

    for b in D.buildings:
        if b.cell != cell or b.kind != "retail":
            continue
        e = b.main_edge()
        if not e:
            continue
        R0 = b.ring
        p, q = R0[e["i"]], R0[(e["i"] + 1) % len(R0)]
        x = (p[0] + q[0]) / 2 + e["normal"][0] * 1.3
        y = (p[1] + q[1]) / 2 + e["normal"][1] * 1.3
        if not R.in_lane(x, y, .6):
            yield "furniture/bin_steel", x, y, ground(x, y) + (_ZD.get(_cls(S, x, y), 0.0)), rng(b.id, "bin").uniform(0, 360), 1.0

    # one grey cabinet (street cabinet / transformer kiosk) on the pavement, and a container by the 4-floor block
    for b in D.buildings:
        if b.cell == cell and b.id == "w1491072122":
            e = min(b.edges, key=lambda e: e.get("road_dist", 999))
            R0 = b.ring
            p, q = R0[e["i"]], R0[(e["i"] + 1) % len(R0)]
            x = (p[0] + q[0]) / 2 + e["normal"][0] * 4.0
            y = (p[1] + q[1]) / 2 + e["normal"][1] * 4.0
            if _cls(S, x, y) in ("yard", "grass", "bare") and not R.in_lane(x, y, 1.0):
                yield "furniture/container", x, y, ground(x, y) + .06, rng(b.id, "cont").uniform(0, 180), 1.0
    g = S.get("pavement")
    if g is not None:
        pt = g.representative_point()
        x, y = pt.x, pt.y
        if not R.in_lane(x, y, 1.0):
            yield "furniture/cabinet", x, y, ground(x, y) + .13, rng("c59_cab").uniform(0, 360), 1.0