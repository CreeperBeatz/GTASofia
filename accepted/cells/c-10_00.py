"""c-10_00, the Karpuzitsa villa quarter (Княжевска / Лазарополе / Доброволец /
Полк. Стойно Бачийски / Бял нарцис): what only street level shows here.

The standard ground already draws terrain, pavements, carriageway, lights, trees and the
two bus stops. This module adds the village furniture between road and house:

  * low garden fences along the road frontages -- concrete posts with two steel rails,
    plastered walls with a cap stone, weathered plank fences and clipped hedges -- each
    with a gate gap at the house centre, gate posts and a worn threshold;
  * worn soil paths from every gate to the front door;
  * gravel aprons in front of the garage and utility sheds;
  * tilled-soil vegetable patches in the deeper front gardens;
  * place(): two street cabinets, two benches by the bus stop, a bin by the corner shop
    and a handful of garden shrubs.

Terrain falls from ~83 m (NE) to ~63 m (SW) across the cell, so every height is relative
to ground(x, y). Sizes in metres, colours muted."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import kit
from ks import roads as RO
from ks.build import arch_of

# ---------------------------------------------------------------- dimensions
POST_H, POST_W, POST_SP = 1.02, 0.13, 2.35        # concrete fence posts
RAIL_HS, RAIL_T = (0.52, 0.90), 0.05              # two dusty steel rails
WALL_H, WALL_T, CAP_T, CAP_H = 0.86, 0.22, 0.32, 0.07
WOOD_H0, WOOD_T = 1.62, 0.06                      # plank fence, height varies per run
HEDGE_H = 1.22
GATE_W, GPOST_W, GPOST_H = 2.4, 0.16, 1.26
FENCE_SET = (0.25, 0.8)                           # fence this far past the pavement edge
YARD_MIN = 1.2                                    # least clear ground between fence and house
PATH_W, PATH_DZ = 1.15, 0.085
APRON_DZ, GRAVEL_DZ, SOIL_DZ = 0.075, 0.05, 0.06
BURIED = 0.3                                      # fence feet sink this deep (sloping ground)
CHUNK, CHUNK1 = 2.2, 4.0                          # span of one fence box, lod 0 / lod 1

PLASTER = ("#c9c2b2", "#beb6a4", "#cfc8ba", "#b7ae9c")       # sun-faded lime wash
CAPCOL = ("#a9a294", "#9d968a", "#b0a99b")
WOODCOL = ("#7d6f58", "#8a7c64", "#6f6759", "#948a76", "#7b7263")
RAILCOL = "#5d6063"
POSTCOL = "#b9b2a2"
SOILCOL = ("#9a9082", "#918878", "#a09689")
GRAVELCOL = ("#b6b2aa", "#aca89f", "#bfbcb4")
APRONCOL = "#b3afa5"


# ---------------------------------------------------------------- small helpers


def _lines(cell):
    """[(id, width, LineString)] of the drivable ways touching this cell."""
    bx = cell_box(cell)
    out = []
    for r in RO.drivable():
        if r["bridge"] or r["tunnel"]:
            continue
        ln = RO.line(r)
        if ln.intersects(bx):
            out.append((r["id"], r["width"], ln))
    return out


def _xy(g):
    """(x, y) of a shapely point as a numpy vector."""
    return np.array([g.x, g.y])


_OBS = {}


def _obstacles(cell, grow=-.25):
    """Union of nearby building footprints, offset by grow (+ dilates, - shrinks):
    fences are kept clear of neighbours (grow > 0 accounts for the width of the
    hedge/fence body), ground patches only of the footprint itself. Includes
    buildings whose centre is in another cell."""
    key = (cell, grow)
    if key in _OBS:
        return _OBS[key]
    bx = cell_box(cell).buffer(30)
    u = [b.poly().buffer(grow) for b in D.buildings if b.poly().intersects(bx)]
    obs = shapely.union_all(u) if u else shapely.Point(1e7, 1e7)
    shapely.prepare(obs)
    _OBS[key] = obs
    return obs


def _free(Q, obs):
    """Fence polyline Q with obstacle footprints removed: the surviving
    fragments of at least 2.2 m, each an (N, 2) array."""
    d = LineString(Q).difference(obs)
    if d.is_empty:
        return []
    geoms = [d] if d.geom_type == "LineString" else list(getattr(d, "geoms", []))
    return [np.array(g.coords) for g in geoms if g.geom_type == "LineString" and g.length >= 2.2]


def _frame(ln, s):
    """point, unit tangent and unit left normal at arc length s of ln."""
    s = min(max(float(s), 0.0), ln.length)
    p = ln.interpolate(s)
    a = ln.interpolate(max(0.0, s - 0.4))
    b = ln.interpolate(min(ln.length, s + 0.4))
    t = np.array([b.x - a.x, b.y - a.y])
    L = math.hypot(t[0], t[1])
    if L < 1e-9:
        t, L = np.array([1.0, 0.0]), 1.0
    t = t / L
    return np.array([p.x, p.y]), t, np.array([-t[1], t[0]])


def _pavedge(ln, sf, side):
    """Median distance from the centreline to the outer edge of the pavement band."""
    pav = sf.get("pavement")
    if pav is None or pav.is_empty:
        return None
    ds = []
    for s in np.linspace(2.0, max(2.5, ln.length - 2.0), 9):
        p, _t, n = _frame(ln, float(s))
        n = n * side
        last = None
        for d in np.arange(0.4, 9.0, 0.2):
            if pav.contains(Point(*(p + n * d))):
                last = d
            elif last is not None and d - last > 1.6:
                break
        if last:
            ds.append(last)
    return float(np.median(ds)) if ds else None


def _chunks(Q, gz, step):
    """Split a polyline into spans of at most step metres:
    [(p0, p1, z0, z1, length, angle_deg)]."""
    d = np.hypot(*np.diff(Q, axis=0).T)
    s = np.r_[0.0, np.cumsum(d)]
    out, i = [], 0
    while i < len(Q) - 1:
        j = i + 1
        while j < len(Q) - 1 and s[j] - s[i] < step:
            j += 1
        L = s[j] - s[i]
        if L > 1e-6:
            t = Q[j] - Q[i]
            out.append((Q[i], Q[j], gz[i], gz[j], L, math.degrees(math.atan2(t[1], t[0]))))
        i = j
    return out


def _posts(Q, gz, spacing):
    """(x, y, z, angle) of evenly spaced posts along the polyline."""
    d = np.hypot(*np.diff(Q, axis=0).T)
    cs = np.r_[0.0, np.cumsum(d)]
    L = cs[-1]
    if L < 0.6 or len(Q) < 2:
        return
    n = max(1, int(round(L / spacing)))
    for i in range(n + 1):
        s = L * i / n
        k = max(0, min(int(np.searchsorted(cs, s, "right")) - 1, len(Q) - 2))
        yield (float(np.interp(s, cs, Q[:, 0])), float(np.interp(s, cs, Q[:, 1])),
               float(np.interp(s, cs, gz)),
               math.degrees(math.atan2(Q[k + 1, 1] - Q[k, 1], Q[k + 1, 0] - Q[k, 0])))


def _ribbon(m, P, width, dz, cols, r):
    """Worn path: a ribbon of quads along polyline P (N, 2), dz above the ground."""
    for i in range(len(P) - 1):
        a, b = np.asarray(P[i], float), np.asarray(P[i + 1], float)
        t = b - a
        L = math.hypot(t[0], t[1])
        if L < 1e-6:
            continue
        t = t / L
        n = np.array([-t[1], t[0]]) * width / 2
        za = ground(*a) + dz + r.uniform(-.012, .012)
        zb = ground(*b) + dz + r.uniform(-.012, .012)
        m.quad("soil", (*(a - n), za), (*(b - n), zb), (*(b + n), zb), (*(a + n), za),
               color=cols[r.randrange(len(cols))])


# ---------------------------------------------------------------- the plan


def _plan(cell):
    """Everything this cell draws, computed from the buildings and the road lines.

    Returns (fences, gravels, soils). fences: list of dicts (road, side, offset,
    s-span, gate, kind) plus plain dicts with a "bridge" span; gravels/soils:
    [(ring, colour)] polygons to drape on the ground."""
    sf = surfaces(cell)
    roads = _lines(cell)
    edges, fences, gravels, soils = {}, [], [], []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]
        cen = np.array([sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)])
        best = None
        for rid, w, ln in roads:
            d = min(ln.distance(Point(x, y)) for x, y in ring)
            if best is None or d < best[0]:
                best = (d, rid, w, ln)
        dmin, rid, w, ln = best
        if dmin > 16:
            continue
        arch = arch_of(b)
        s_c = float(ln.project(Point(*cen)))
        p, _t, n = _frame(ln, s_c)
        side = 1 if (cen - p) @ n >= 0 else -1
        n = n * side
        if (rid, side) not in edges:
            edges[(rid, side)] = _pavedge(ln, sf, side)
        pe = edges[(rid, side)]
        margin = w / 2 - .1 + .35                       # the checker's lane buffer + 0.35
        base = pe if pe is not None else margin
        r = rng(b["id"], "fence")
        f = max(margin, base + r.uniform(*FENCE_SET))
        if dmin - f < YARD_MIN:
            f = max(margin, dmin - YARD_MIN)
        want = None
        if arch == "house" or (arch == "brick" and (b.get("levels") or 9) <= 3):
            want = "fence"
        elif arch == "modern" and dmin >= 9:
            want = "hedge"
        if want and (dmin < base + .3 or dmin - f < YARD_MIN - .01):
            want = None                                  # built to the road: no front garden
        if want is None:
            if arch == "utility" and 5.0 <= dmin and dmin - 2.3 >= w / 2 - .1 + .3:
                c = _xy(ln.interpolate(s_c)) + n * (dmin - 1.15)
                t2 = _frame(ln, s_c)[1]
                gravels.append(([c + t2 * 2.6 + n * 1.15, c + t2 * 2.6 - n * 1.15,
                                 c - t2 * 2.6 - n * 1.15, c - t2 * 2.6 + n * 1.15],
                                GRAVELCOL[r.randrange(len(GRAVELCOL))]))
            continue
        ss = [float(ln.project(Point(x, y))) for x, y in ring]
        s_a, s_b = max(.5, min(ss) - 1.0), min(ln.length - .5, max(ss) + 1.0)
        if s_b - s_a < 2.5:
            continue
        gate = s_c if s_a + 1.4 <= s_c <= s_b - 1.4 else None
        gate_ang = None
        if gate is not None:
            _tg = _frame(ln, gate)[1]
            gate_ang = math.degrees(math.atan2(_tg[1], _tg[0]))
        if want == "hedge":
            kind = "hedge"
        else:
            q = r.random()
            kind = "rail" if q < .38 else "wall" if q < .63 else "wood" if q < .78 else "hedge"
        fences.append(dict(b=b, rid=rid, w=w, ln=ln, side=side, f=f, sa=s_a, sb=s_b,
                           gate=gate, gate_ang=gate_ang, kind=kind, dmin=dmin, cen=cen, r=r))
        if dmin - f >= 3.5 and r.random() < .55:         # tilled plot in the deeper gardens
            s0 = r.uniform(s_a + 1.5, s_b - 1.5)
            c0 = (_xy(ln.interpolate(s0)) + n * (f + 1.3 + r.uniform(0, max(.2, dmin - f - 2.4))))
            rad = r.uniform(1.7, 2.6)
            hexa = [c0 + np.array([math.cos(a) * rad * r.uniform(.8, 1.2),
                                   math.sin(a) * rad * r.uniform(.8, 1.2)])
                    for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
            soils.append((hexa, SOILCOL[r.randrange(len(SOILCOL))]))
    # same road + side: sort, trim overlaps, bridge small gaps with a low wall
    groups = {}
    for fg in fences:
        groups.setdefault((fg["rid"], fg["side"]), []).append(fg)
    out = []
    for (_rid, _side), segs in groups.items():
        segs.sort(key=lambda q: q["sa"])
        keep = []
        for sg in segs:
            if keep:
                pv = keep[-1]
                gap = sg["sa"] - pv["sb"]
                if gap < .25:
                    sg["sa"] = pv["sb"] + .25
                    if sg["sb"] - sg["sa"] < 3.0:
                        continue
                    if sg["gate"] is not None and sg["gate"] < sg["sa"] + 1.4:
                        sg["gate"] = None
                elif gap <= 3.5:
                    out.append(dict(bridge=(pv["sb"], sg["sa"]), rid=sg["rid"], side=sg["side"],
                                    ln=sg["ln"], f=sg["f"]))
            keep.append(sg)
        out.extend(keep)
    return out, gravels, soils


def _clip(ln, side, f, s_a, s_b, bx):
    """The fence line at offset f, clipped to the cell box. Returns a polyline or None."""
    n = max(2, int((s_b - s_a) / 1.2) + 1)
    Q = np.array([_frame(ln, float(s))[0] + _frame(ln, float(s))[2] * side * f
                  for s in np.linspace(s_a, s_b, n)])
    part = LineString(Q).intersection(bx)
    if part.is_empty:
        return None
    lines = ([part] if part.geom_type == "LineString" else list(getattr(part, "geoms", [])))
    lines = [q for q in lines if q.geom_type == "LineString" and q.length >= 3.0]
    if not lines:
        return None
    return np.array(max(lines, key=lambda q: q.length).coords)


# ---------------------------------------------------------------- fences


def _draw_fence(m, Q, gz, kind, r, lod):
    if kind == "hedge":
        kit.hedge(m, Q, gz, HEDGE_H + r.uniform(-.06, .08), lod, r, half=.33)
        return
    if lod >= 1:                                       # far view: one plain box per span
        for P0, P1, z0, z1, L, ang in _chunks(Q, gz, CHUNK1):
            zm = .5 * (z0 + z1)
            mid = .5 * (P0 + P1)
            col = {"rail": "#a8a49a", "wall": PLASTER[0], "wood": WOODCOL[0]}[kind]
            m.box("concrete" if kind != "wood" else "wood", (*mid, zm + (0.95 - BURIED) / 2),
                  (L + .05, .14, .95 + BURIED), rot=ang, color=col, bottom=False)
        return
    for P0, P1, z0, z1, L, ang in _chunks(Q, gz, CHUNK):
        zm = .5 * (z0 + z1)
        mid = .5 * (P0 + P1)
        if kind == "rail":
            for h in RAIL_HS:
                m.box("metal_dark", (*mid, zm + h), (L + .05, RAIL_T, RAIL_T), rot=ang,
                      color=RAILCOL, bottom=False)
        elif kind == "wall":
            m.box("plaster", (*mid, zm + (WALL_H - BURIED) / 2),
                  (L + .05, WALL_T, WALL_H + BURIED), rot=ang,
                  color=PLASTER[r.randrange(len(PLASTER))], bottom=False)
            m.box("concrete", (*mid, zm + WALL_H + CAP_H / 2 - .01),
                  (L + .07, CAP_T, CAP_H), rot=ang, color=CAPCOL[r.randrange(len(CAPCOL))],
                  bottom=False)
        else:                                            # wood planks
            h = WOOD_H0 + r.uniform(-.08, .14)
            m.box("wood", (*mid, zm + (h - BURIED) / 2), (L + .04, WOOD_T, h + BURIED),
                  rot=ang, color=WOODCOL[r.randrange(len(WOODCOL))], bottom=False)
            for hz in (0.42, 1.12):
                m.box("wood", (*mid, zm + hz), (L + .04, .045, .09), rot=ang,
                      color="#6f6759", bottom=False)
    if kind == "rail":                                   # posts carrying the rails
        for x, y, z, ang in _posts(Q, gz, POST_SP):
            m.box("concrete", (x, y, z + (POST_H - BURIED) / 2 + .02),
                  (POST_W, POST_W, POST_H + BURIED), rot=ang, color=POSTCOL, bottom=False)


def _draw_gate(m, G, ang, r):
    t = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    for sg in (-1, 1):
        c = G + t * sg * (GATE_W / 2 + GPOST_W / 2)
        m.box("plaster", (*c, ground(*c) + (GPOST_H - BURIED) / 2),
              (GPOST_W, GPOST_W, GPOST_H + BURIED), rot=ang,
              color=PLASTER[r.randrange(len(PLASTER))], bottom=False)
    n = np.array([-t[1], t[0]])                          # worn threshold across the gate
    ring = [G - t * (GATE_W / 2 + .2) - n * .85, G + t * (GATE_W / 2 + .2) - n * .85,
            G + t * (GATE_W / 2 + .2) + n * .85, G - t * (GATE_W / 2 + .2) + n * .85]
    m.polygon("concrete", ring, z=lambda xs, ys: ground(xs, ys) + APRON_DZ, color=APRONCOL)


# ---------------------------------------------------------------- build


def build(cell, m, lod):
    bx = cell_box(cell)
    obs = _obstacles(cell, .45)      # fences keep their whole body clear of buildings
    obs_p = _obstacles(cell)         # ground patches avoid only the footprints
    plan, gravels, soils = _plan(cell)
    r0 = rng(cell, "cell")
    for item in plan:
        if "bridge" in item:
            s_a, s_b = item["bridge"]
            Q = _clip(item["ln"], item["side"], item["f"], s_a, s_b, bx)
            if Q is None:
                continue
            for part in _free(Q, obs):
                gz = ground(part[:, 0], part[:, 1])
                for P0, P1, z0, z1, L, ang in _chunks(part, gz, CHUNK if lod == 0 else CHUNK1):
                    zm = .5 * (z0 + z1)
                    mid = .5 * (P0 + P1)
                    m.box("plaster", (*mid, zm + (WALL_H - BURIED) / 2),
                          (L + .05, WALL_T, WALL_H + BURIED), rot=ang,
                          color=PLASTER[r0.randrange(len(PLASTER))], bottom=False)
            continue
        b, ln, side, f = item["b"], item["ln"], item["side"], item["f"]
        Q = _clip(ln, side, f, item["sa"], item["sb"], bx)
        if Q is None:
            continue
        parts = _free(Q, obs)
        if not parts:
            continue
        G = None
        if item["gate"] is not None:
            pg, tg, ng = _frame(ln, float(item["gate"]))
            G = pg + ng * side * f
            if not any(LineString(p).distance(Point(*G)) < .9 for p in parts):
                G = None                            # the neighbour ate the gate span
            elif any(obs.contains(Point(*(G + tg * sg * (GATE_W / 2 + GPOST_W / 2))))
                     for sg in (-1, 1)):
                G = None                            # a gate post would stand in a wall
        for part in parts:
            _draw_fence(m, part, ground(part[:, 0], part[:, 1]), item["kind"], item["r"], lod)
        if G is not None and lod == 0:
            _draw_gate(m, G, item["gate_ang"], item["r"])
            # worn path from the gate to the front door
            v = min(b["ring"], key=lambda p: math.hypot(p[0] - G[0], p[1] - G[1]))
            vv = np.array([v[0], v[1]], float)
            inward = item["cen"] - vv
            Li = float(np.hypot(*inward))
            T = vv + inward / Li * .35 if Li > 1e-6 else vv
            r = rng(b["id"], "path")
            mid = G + (T - G) * .55
            nrm = np.array([-(T - G)[1], (T - G)[0]])
            nrm = nrm / (float(np.hypot(*nrm)) + 1e-9)
            P = [G, mid + nrm * r.uniform(-.4, .4), T]
            _ribbon(m, P, PATH_W, PATH_DZ, SOILCOL, r)
    patches = [(rg, cl, GRAVEL_DZ, "gravel") for rg, cl in gravels] + \
              [(rg, cl, SOIL_DZ, "soil") for rg, cl in soils]
    for ring, col, dz, mat in patches:
        g = Polygon(ring).intersection(bx).difference(obs_p)
        if g.is_empty:
            continue
        for p in ([g] if g.geom_type == "Polygon" else list(getattr(g, "geoms", []))):
            if p.geom_type != "Polygon" or p.area < 3.0:
                continue
            xy = list(p.exterior.coords)
            m.polygon(mat, xy, z=lambda xs, ys, d=dz: ground(xs, ys) + d, color=col)


# ---------------------------------------------------------------- place


def place(cell):
    fences, _gravels, _soils = _plan(cell)
    sf = surfaces(cell)
    roads = {rid: (w, ln) for rid, w, ln in _lines(cell)}
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    bx = cell_box(cell)
    pav = sf.get("pavement")

    def on_pav(q):
        return pav is not None and pav.contains(Point(*q))

    def face_road(q, p):
        return math.degrees(math.atan2(p[1] - q[1], p[0] - q[0]))

    # --- two street cabinets on the pavement, in gaps between fenced frontages
    for rid, s, side in (("w1208102036", 86.0, -1), ("w1208102037", 30.0, 1)):
        if rid not in roads:
            continue
        _w, ln = roads[rid]
        p, _t, n = _frame(ln, s)
        q = p + n * side * 5.5
        if not bx.contains(Point(*q)) or not on_pav(q):
            continue
        yield "furniture/cabinet", float(q[0]), float(q[1]), ground(*q) + .13, face_road(q, p), 1.0

    # --- two benches on the pavement beside the bus stop on Княжевска
    if "w1208102036" in roads:
        _w, ln = roads["w1208102036"]
        s0 = float(ln.project(Point(-3672.7, -1454.9)))
        p0, _t, n0 = _frame(ln, s0)
        for ds in (-3.0, 3.0):
            p, _t, n = _frame(ln, s0 + ds)
            q = p - n * 5.5                                  # the stop's side (west)
            if not bx.contains(Point(*q)) or not on_pav(q):
                continue
            yield "furniture/bench", float(q[0]), float(q[1]), ground(*q) + .13, face_road(q, p), 1.0

    # --- a bin by the corner shop (Княжевска 31)
    b = D.by_id.get("w176767712")
    if b is not None and "w1208102036" in roads:
        ring = b["ring"]
        cen = np.array([sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)])
        ln = roads["w1208102036"][1]
        s = float(ln.project(Point(*cen)))
        p, _t, n = _frame(ln, s)
        side = 1 if (cen - p) @ n >= 0 else -1
        q = p + n * side * 5.4
        if bx.contains(Point(*q)) and on_pav(q):
            yield "furniture/bin_steel", float(q[0]), float(q[1]), ground(*q) + .13, face_road(q, p), 1.0

    # --- garden shrubs in the front yards
    obs = _obstacles(cell)
    for fg in [q for q in fences if "b" in q]:
        r = rng(fg["b"]["id"], "shrub")
        if fg["dmin"] - fg["f"] < 2.0 or r.random() < .35:
            continue
        ln, side, f, dmin = fg["ln"], fg["side"], fg["f"], fg["dmin"]
        for _ in range(r.randrange(1, 3)):
            s = r.uniform(fg["sa"] + 1.0, fg["sb"] - 1.0)
            if fg["gate"] is not None and abs(s - fg["gate"]) < 1.7:
                continue
            q = _frame(ln, s)[0] + _frame(ln, s)[2] * side * r.uniform(f + .7, dmin - .7)
            if not bx.contains(Point(*q)):
                continue
            if any((q[0] - x) ** 2 + (q[1] - y) ** 2 < 3.2 ** 2 for x, y in trees):
                continue
            if obs.contains(Point(*q)):
                continue
            yield "trees/shrub", float(q[0]), float(q[1]), ground(*q), r.uniform(0, 360), r.uniform(.75, 1.15)