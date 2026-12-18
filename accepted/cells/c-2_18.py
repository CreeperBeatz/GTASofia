"""c-2_18 - the village half of the cell (around 764-та / 762-ра / 320-та and Suhodolska):
every house gets a worn path from its door to the road verge, most gates get posts,
some get low wire fence wings; side yards get clothes lines; the civic house on Lyutika
gets a paved frontage and the old office a walk and a bin. Sizes in metres.

lod 0: paths, aprons, posts, wire fences, clothes lines, forecourt.
lod 1: paths only (no small parts).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_DZ = .09              # above the yard patches (<= .055) and the building apron (.08)
YARD_DZ = .06
SOIL_TINT = ("#c2d2e0", "#b8c9d8")        # the cool tints the terrain uses for yard soil
CONC_TINT = ("#c9c7c1", "#b7b5af")
POST = ("#a5a199", "#98938b")             # weathered concrete gate posts
WIRE = "#66696c"
CLOTH = ("#c9c5bd", "#8d99a6", "#a8745f", "#77806b", "#b3ab92")
PATH_W = (1.1, 1.6)
GATE_W = 2.6                    # clear width between the posts
POST_H = (1.0, 1.25)
LINE_H = 2.15                   # clothes-line poles
NO_DOOR_KIND = ("shed",)


def _roads_near(x, y, rad=60.):
    """Drivable roads whose line passes within rad metres of (x, y), nearest first."""
    out = []
    for r in D.roads:
        if r["kind"] in ("footway", "steps", "cycleway", "rail_tram", "rail_subway") or r.get("bridge") or r.get("tunnel"): continue
        ln = LineString([p[:2] for p in r["pts"]])
        if ln.distance(Point(x, y)) < rad: out.append((ln.distance(Point(x, y)), r, ln))
    out.sort(key=lambda t: t[0])
    return out


def _door(b):
    """Where the house archetype puts the front door: (mid point, outward unit, wall dir, wall len) or None."""
    Rr = [tuple(p) for p in b.ring]
    ed = b.get("entrances") or []
    i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    party = {e["i"]: e.get("party", 0) for e in (b.get("edges") or [])}
    cand = [i] if i is not None else []
    if not cand or party.get(cand[0], 0) > .5:                    # no door on a party wall: any free edge with a road
        e = sorted((e for e in (b.get("edges") or []) if e.get("party", 0) < .5 and e.get("road")), key=lambda e: -e["len"])
        if not e: return None
        cand = [e[0]["i"]]
    i = cand[0]
    p = np.array(Rr[i], float); q = np.array(Rr[(i + 1) % len(Rr)], float)
    L = float(np.hypot(*(q - p)))
    if L < 2.5: return None
    d = (q - p) / L; nrm = np.array([d[1], -d[0]])                # ring is counter-clockwise: normal points out
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (b.area - 160) / 120)))))
    u = L / 2 if n < 3 else (n // 2) * (L / n) + (L / n - 1.0) / 2 + .5
    return p + d * u, nrm, d, L


def _verge(pt, ln, pave, lane, n=48):
    """First point on the way from pt to the road that stays off the carriageway and out of the pavement."""
    c = np.array(ln.interpolate(ln.project(Point(pt))).coords[0][:2])
    d = c - np.asarray(pt, float); L = float(np.hypot(*d))
    if L < 1.2 or L > 42.: return None
    u = d / L
    for k in range(n + 1):
        t = k / n * L
        q = np.asarray(pt, float) + u * t
        if lane.contains(Point(*q)) or pave.contains(Point(*q)):
            if k == 0: return None
            return pt + u * (t - L / n)
    return None


def _free(pt, builds, lane, pad=.45):
    p = Point(*pt)
    if lane.contains(p) or any(g.contains(p) for g in builds): return False
    return True


def _in_cell(pt, bx, pad=1.5):
    return bx.buffer(pad).covers(Point(*pt))


def _route(pt, end, u, side, j, builds):
    """Polyline door -> road with a dog-leg; retried wider until it clears the neighbours."""
    v = end - pt; dist = float(np.hypot(*v))
    for k in (j, -.7 * j, 1.6 * j, -1.6 * j, 2.6 * j, -2.6 * j):
        mid1 = pt + u * dist * .38 + side * k
        mid2 = pt + u * dist * .72 - side * k * .6
        pts = [tuple(pt), tuple(mid1), tuple(mid2), tuple(end)]
        if not any(LineString(pts).intersects(g.buffer(.3)) for g in builds):
            return pts
    return None


def build(cell, m, lod):
    bx = cell_box(cell)
    S = surfaces(cell)
    pave = S.get("pavement")
    pave = pave if pave is not None and not pave.is_empty else Point(1e9, 1e9)
    lane = R._lane_area(.25)
    lane_wide = R._lane_area(.9)                # margin for posts and fence wings: never near a tyre
    shapely.prepare(pave); shapely.prepare(lane)
    builds = [Polygon(b.ring) for b in D.in_cell("buildings", cell) if b.get("kind") not in ("civic", "office")]
    shapely.prepare(shapely.MultiPolygon(builds) if builds else Point(0, 0))
    step = 2. if lod == 0 else 6.
    n_paths = 0

    for b in D.in_cell("buildings", cell):
        kind = b.get("kind")
        if kind in NO_DOOR_KIND: continue
        cx, cy = b.centre
        if not (bx.bounds[0] - 3 < cx < bx.bounds[2] + 3 and bx.bounds[1] - 3 < cy < bx.bounds[3] + 3): continue
        r = rng(b.id, "yard")
        if kind in ("civic", "office"):
            _frontage(m, b, lane, step, lod, cell)
            continue
        door = _door(b)
        if door is None: continue
        pt, nrm, d, L = door
        roads = _roads_near(pt[0], pt[1])
        if not roads: continue
        end = None
        for _d, road, ln in roads[:3]:
            end = _verge(pt, ln, pave, lane)
            if end is not None: break
        if end is None: continue
        # ---- worn path, dog-leg so nobody walks a straight line
        v = end - pt; dist = float(np.hypot(*v))
        if dist < 2.5: continue
        u = v / dist
        side = np.array([-u[1], u[0]])
        j = r.uniform(-.18, .18) * min(dist, 14.)
        pts = _route(pt + nrm * .8, end, u, side, j, builds)
        if pts is None: continue
        g = LineString(pts).buffer(r.uniform(*PATH_W) / 2, cap_style=2, join_style=1).intersection(bx.buffer(1.))
        if g.is_empty: continue
        if r.random() < .5:
            m.drape("paving_slab", g, PATH_DZ, step, r.choice(CONC_TINT))
        else:
            m.drape("soil", g, PATH_DZ, step, r.choice(SOIL_TINT))
        if lod == 0:                                                 # landing at the door
            pad = LineString([tuple(pt + nrm * .1), tuple(pt + nrm * 1.1)]).buffer(.75, cap_style=2).intersection(bx.buffer(1.))
            if not pad.is_empty: m.drape("concrete", pad, PATH_DZ + .005, step, "#8f8c86")
            # ---- gate posts where the path meets the verge
            if dist > 4.:
                gp = end - u * .45
                ok = all(_free(gp + side * s * GATE_W / 2, builds, lane_wide, .4) and _in_cell(gp + side * s * GATE_W / 2, bx) for s in (-1, 1))
                if ok:
                    for sgn in (-1, 1):
                        q = gp + side * sgn * GATE_W / 2
                        h = r.uniform(*POST_H); z = ground(*q)
                        m.box("concrete", (q[0], q[1], z + h / 2), (.22, .22, h), math.degrees(math.atan2(u[1], u[0])), r.choice(POST))
                        m.box("concrete", (q[0], q[1], z + h + .04), (.3, .3, .08), 0, "#b0aca3")
                    # ---- low wire fence wings running away from the gate (some houses)
                    if r.random() < .42:
                        for sgn in (-1, 1):
                            a = gp + side * sgn * GATE_W / 2
                            wln = 2.2 + r.random() * 2.2
                            bpt = a + side * sgn * wln
                            if not _free(bpt, builds, lane_wide, .5) or not _in_cell(bpt, bx) or not _free(a, builds, lane_wide, .5): continue
                            za, zb = ground(*a), ground(*bpt)
                            for h in (.95, .6, .3):
                                m.tube("rail", [(a[0], a[1], za + h), (bpt[0], bpt[1], zb + h)], .014, 4, WIRE)
                            m.tube("rail", [(bpt[0], bpt[1], zb), (bpt[0], bpt[1], zb + 1.0)], .026, 5, WIRE)
        n_paths += 1
        # ---- clothes line in the side yard
        if lod == 0 and r.random() < .3:
            sgn = 1 if r.random() < .5 else -1
            off = L / 2 + 1.6 + r.random() * 2.5
            a = np.asarray(pt) + d * sgn * off + nrm * (1.5 + r.random() * 2.)
            ln_len = 4.5 + r.random() * 2.5
            bpt = a + d * sgn * ln_len
            if _free(a, builds, lane, .6) and _free(bpt, builds, lane, .6):
                za, zb = ground(*a), ground(*bpt)
                for q, z in ((a, za), (bpt, zb)):
                    m.tube("metal", [(q[0], q[1], z), (q[0], q[1], z + LINE_H)], .03, 5, "#8a8d90")
                zt = min(za, zb) + LINE_H - .05
                m.tube("rail", [(a[0], a[1], zt), (bpt[0], bpt[1], zt)], .008, 4, "#777a7d")
                for k in range(r.choice((0, 1, 1, 2))):
                    t = .25 + .5 * k + r.uniform(-.1, .1)
                    c0 = a + (bpt - a) * t; w = 1.1 + r.random() * .9
                    p0 = c0 - d * sgn * w / 2; p1 = c0 + d * sgn * w / 2
                    h = 1.1 + r.random() * .5
                    m.quad("fabric", (p0[0], p0[1], zt - .02), (p1[0], p1[1], zt - .02),
                           (p1[0], p1[1], zt - .02 - h), (p0[0], p0[1], zt - .02 - h), r.choice(CLOTH))

    # ---- a bench or two where the trees are, near the streets
    if lod == 0:
        trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
        for k, t in enumerate(trees[::17]):
            x, y = t["x"], t["y"]
            p = Point(x, y)
            if R.in_lane(x, y, 1.2) or any(g.buffer(.6).contains(p) for g in builds): continue
            if not S.get("grass", Point(0, 0)).contains(p) and not S.get("yard", Point(0, 0)).contains(p): continue
            rd = t.get("road_dir")
            rot = (90. - (rd if rd is not None else 0.)) + rng(x, y, "brot").uniform(-12, 12)
            z = ground(x, y)
            nm = "furniture/bench_iron" if rng(x, y, "bm").random() < .5 else "furniture/bench"
            m.add(PROP_BENCH[nm], (x, y, z), rot, 1.0)


def _frontage(m, b, lane, step, lod, cell):
    """Paved strip along the street facade of the civic house / office, cut where the road is."""
    ed = (b.main_edge() or {})
    i = ed.get("i")
    if i is None: return
    Rr = [tuple(p) for p in b.ring]
    p = np.array(Rr[i], float); q = np.array(Rr[(i + 1) % len(Rr)], float)
    L = float(np.hypot(*(q - p)))
    if L < 4.: return
    d = (q - p) / L; nrm = np.array([d[1], -d[0]])
    e0 = p - d * 1.5; e1 = q + d * 1.5
    ln = LineString([tuple(e0 + nrm * .1), tuple(e1 + nrm * .1)])
    g = ln.buffer(3.4, cap_style=2, join_style=1)
    outside = Polygon([tuple(e0 - d * 30), tuple(e1 + d * 30), tuple(e1 + d * 30 + nrm * 40), tuple(e0 - d * 30 + nrm * 40)])
    g = g.intersection(outside).difference(lane.buffer(.15)).difference(Polygon(b.ring).buffer(.4)).intersection(cell_box(cell).buffer(1.5))
    if g.is_empty: return
    m.drape("paving_slab", g, .07, step, "#c4c2bb")
    if lod == 0:                                                      # a bench facing the street, only with room for it
        c = (e0 + e1) / 2 + nrm * 2.4
        if not R.in_lane(c[0], c[1], 1.2):
            rot = math.degrees(math.atan2(-nrm[1], -nrm[0]))
            m.add(PROP_BENCH["furniture/bench_iron"], (float(c[0]), float(c[1]), float(ground(*c))), rot, 1.0)


_BENCH_CACHE = {}


def _bench(name):
    if name not in _BENCH_CACHE:
        from ks import Mesh
        import props.furniture as F
        mm = Mesh(); F.PROPS[name.split("/")[1]](mm, 0)
        _BENCH_CACHE[name] = mm
    return _BENCH_CACHE[name]


class _PropDict(dict):
    def __getitem__(self, k): return _bench(k)


PROP_BENCH = _PropDict()


def place(cell):
    """Benches and a bin by the public buildings; nothing in the lanes."""
    S = surfaces(cell)
    lane = R._lane_area(.3)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("civic", "office"): continue
        ed = (b.main_edge() or {}); i = ed.get("i")
        if i is None: continue
        Rr = [tuple(p) for p in b.ring]
        p = np.array(Rr[i], float); q = np.array(Rr[(i + 1) % len(Rr)], float)
        d = (q - p) / np.hypot(*(q - p)); nrm = np.array([d[1], -d[0]])
        for t in (.3, .7):
            c = p + (q - p) * t + nrm * 1.6
            if R.in_lane(c[0], c[1], 1.2): continue
            z = ground(*c) + (.13 if S.get("pavement", Point(0, 0)).contains(Point(*c)) else .07)
            rot = math.degrees(math.atan2(-nrm[1], -nrm[0]))
            yield "furniture/bench_iron", float(c[0]), float(c[1]), float(z), rot + rng(b.id, "bench", t).uniform(-6, 6), 1.0
        c = p + (q - p) * .12 + nrm * 1.2                              # bin near the corner
        if not R.in_lane(c[0], c[1], 1.0):
            yield "furniture/bin_steel", float(c[0]), float(c[1]), float(ground(*c) + .07), rng(b.id, "bin").uniform(0, 360), 1.0