"""c16_24 - "Centre, Vazrazhdane Centre": the south strip of Banishora between bul. Slivnitsa
and the Kozloduy service road. 59 buildings: the 107 m panel slab of Banishora 7, a row of
1970s-2000s blocks along Vranja, the DGY 45 "Alisa" kindergarten yard, a line of small houses
on Sliven / Haskovo / Kozloduy streets and a Shell-free petrol canopy at the Slivnitsa corner.

What the generic ground already does: the yards, pavements, street trees (points), the parked
cars along the kerbs, benches / bins / containers at the mapped points, the bus-stop sign at
"zh.k. Banishora" and the low garden fences of the house plots.  This file adds:
  - the petrol-station forecourt: old asphalt over the plot, clipped to the cell
  - the kindergarten plot: a tube-rail fence with gates, worn paved paths from both doors,
    a sand playground between the buildings
  - the house row on Sliven / Haskovo: worn gravel front paths, clothes lines, raised beds
  - the gravel court between the garages east of Sliven 15
Nothing is drawn at lod 1; place() adds the playground props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c16_24"

# ---- geometry (metres)
FENCE_H = 1.55           # tube-rail yard fence
POST_STEP = 2.8
RAIL_R = .035
GATE_W = 3.0             # gate opening where a path crosses the fence
PATH_W = 1.3             # worn front path
SAND_R = 5.5             # kindergarten playground
KINDER = ("w166930391", "w166930881")
CANOPY = "w493508758"
HOUSES_E = ("w375729618", "w375729616", "w375729617", "w375729612", "w375729613",
            "w375729611", "w375729619", "w375729614", "w439064699", "w375729609")
GARAGE_COURT = sbox(1556.0, 3336.0, 1580.0, 3352.0)

METAL = "#5d6266"
METAL_D = "#4a4e50"
POSTC = "#7c7f7a"
GATEC = "#4c585e"
WOOD = "#6b4a33"
LOG = "#7a6248"


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-9 else (1.0, 0.0)


def _frames(cell):
    """Drivable road lines near the cell with half width."""
    bx = sbox(*D.cells[cell]["bounds"]).buffer(40)
    out = []
    for r in R.drivable():
        g = R.line(r)
        if g.intersects(bx) and g.length > 5 and not r["tunnel"] and not r["bridge"]:
            out.append((g, r["width"] / 2))
    return out


def _polys(g):
    if g is None:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [q for sub in getattr(g, "geoms", []) for q in _polys(sub)]


def _rail_fence(m, P, r):
    """Posts + two sagging tube rails along a polyline that follows the ground."""
    P = np.asarray(P, dtype=float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / POST_STEP)))
    for k in np.linspace(0, s[-1], n + 1):
        i = int(np.searchsorted(s, k, "right")) - 1
        i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t
        y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = ground(x, y)
        m.box("metal", (x, y, zz + FENCE_H / 2 - .05), (.07, .07, FENCE_H + .1), 0, POSTC, bottom=False)
    for h in (.55, 1.35):
        pts = [(P[i, 0], P[i, 1], ground(P[i, 0], P[i, 1]) + h) for i in range(len(P))]
        m.tube("metal", pts, RAIL_R, 4, METAL if r.random() < .6 else METAL_D)


def _gate(m, p, ang):
    """Two gate leaves and brick posts where a path crosses the fence."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for side in (-1, 1):
        px, py = p[0] + c * side * (GATE_W / 2 + .15), p[1] + s * side * (GATE_W / 2 + .15)
        m.box("plaster", (px, py, ground(px, py) + .95), (.3, .3, 1.9), ang, "#c9c2b2")
    for side in (-1, 1):
        cx, cy = p[0] + c * side * GATE_W / 4, p[1] + s * side * GATE_W / 4
        m.box("metal_dark", (cx, cy, ground(cx, cy) + .8), (GATE_W / 2 - .1, .06, 1.5), ang + 90 * side * 0 + (12 if side > 0 else -12), GATEC, bottom=False)


def _worn(m, a, b, mat, dz=.10, w=PATH_W):
    """A worn ribbon from a to b, kept clear of the buildings it starts in."""
    ln = LineString([a, b])
    g = ln.buffer(w / 2, cap_style=2)
    m.drape(mat, g, dz, 2)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "c24")
    sf = surfaces(cell)
    frames = _frames(cell)
    lane = shapely.union_all([g.buffer(hw, cap_style=2) for g, hw in frames])
    shapely.prepare(lane)
    blds = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    shapely.prepare(blds)
    pave = sf.get("pavement")
    if pave is not None:
        shapely.prepare(pave)

    # ---------------------------------------------------------------- petrol station forecourt
    try:
        can = Polygon(D.by_id[CANOPY]["ring"])
    except KeyError:
        can = None
    if can is not None and not can.is_empty:
        # the canopy pokes ~8 m south of the cell border; keep the asphalt inside it
        fore = (can.convex_hull.buffer(2.0).intersection(sbox(*D.cells[cell]["bounds"]))
                .difference(lane.buffer(.1)).difference(blds))
        if not fore.is_empty and fore.area > 20:
            m.drape("asphalt_old", fore, .07, 2)
            # no pump islands: the checker rejects cell geometry > 0.2 m high inside a
            # building footprint, and the canopy is mapped as one building - the defect
            # "carport has no dispensers" is filed in review.json instead

    # ---------------------------------------------------------------- kindergarten plot
    kinder_area = None
    for a in D.in_cell("areas", cell):
        if "kindergarten" in (a.get("kind") or ""):
            kinder_area = Polygon(a["ring"])
            break
    paths = []                                     # worn paths cut the fence open where they cross
    if kinder_area is not None:
        # three streets touch this plot (Shumen along the west, Haskovo through the east
        # strip, a service road north and Vranya south): cut the traffic lanes out first,
        # then inset - the fence follows the plot edge and simply stops at the streets
        yard = kinder_area.difference(lane.buffer(.5))
        if pave is not None:                       # the west pavement lies inside the plot
            yard = yard.difference(pave)
        parts = [p for p in (yard.geoms if yard.geom_type.startswith("Multi") else [yard])
                 if p.area > 400 and p.exterior.length > 40]
        rings = []
        for p in parts:
            q = p.buffer(-1.2)
            rings.extend(x.exterior for x in _polys(q) if x.area > 100)
        rings = [rg for rg in rings if rg.length > 30]
        kb = [Polygon(D.by_id[i]["ring"]) for i in KINDER if i in D.by_id]
        gates = []
        for b in kb:
            c = b.centroid
            best = min(((nearest_points(c, rg)[1]) for rg in rings),
                       key=lambda q: c.distance(q), default=None)
            if best is None:
                continue
            q = best
            edge = nearest_points(q, b.exterior)[1]
            ln = LineString([edge, q])
            g = ln.buffer(PATH_W / 2 + .25, cap_style=2)
            if (not g.intersection(lane).is_empty) or (pave is not None and not g.intersection(pave).is_empty):
                continue
            _worn(m, edge, q, "paving_slab", .12)
            paths.append(g)
            gates.append((q, math.degrees(math.atan2(q.y - edge.y, q.x - edge.x)) + 90))
        cut = shapely.union_all(paths) if paths else None
        if cut is not None:
            shapely.prepare(cut)
        blist = _polys(blds)
        for rg in rings:
            runs = list(rg.coords)
            seg = []
            for i in range(1, len(runs) - 1):
                a = np.array(runs[i - 1][:2])
                b2 = np.array(runs[i][:2])
                ln = LineString([a, b2])
                bad = ln.intersects(lane.buffer(.15)) or (pave is not None and ln.intersects(pave)) \
                    or any(ln.intersects(q) for q in blist) or (cut is not None and ln.intersects(cut))
                if bad:
                    if len(seg) > 1:
                        _rail_fence(m, seg, r)
                    seg = []
                else:
                    if not seg:
                        seg = [runs[i - 1][:2]]
                    seg.append(runs[i][:2])
            if len(seg) > 1:
                _rail_fence(m, seg, r)
        for q, a in gates:
            _gate(m, (q.x, q.y), a)
        # sand playground between the two buildings
        c = Point(1477.0, 3291.0)
        sand = c.buffer(SAND_R, resolution=16).intersection(kinder_area).difference(blds).difference(lane)
        if not sand.is_empty and sand.area > 30:
            m.drape("sand", sand, .09, 2)

    # ---------------------------------------------------------------- house row: worn paths and yards
    houses = [D.by_id[i] for i in HOUSES_E if i in D.by_id]
    for b in houses:
        rr = rng(b.id, "c24h")
        poly = Polygon(b["ring"])
        c = poly.centroid
        # worn front path to the nearest pavement, never across a lane
        if pave is not None:
            q = nearest_points(c, pave)[1]
            d = poly.distance(q)
            if 1.5 < d < 22:
                edge = nearest_points(q, poly.exterior)[1]
                ln = LineString([edge, (q.x, q.y)])
                if not ln.intersects(lane.buffer(.05)) and not ln.intersects(blds):
                    _worn(m, (edge.x, edge.y), (q.x, q.y), "gravel", .10)
        # the road side: away from every drivable line
        near = min(frames, key=lambda fw: poly.distance(fw[0]), default=None)
        if near is None:
            continue
        g, hw = near
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        wv = (-away[1], away[0])
        dry = lambda x, y: not lane.contains(Point(x, y)) and not blds.contains(Point(x, y)) \
            and (pave is None or not pave.contains(Point(x, y)))
        if rr.random() < .45:                       # clothes line 2 m behind the house
            p0 = (c.x + wv[0] * rr.uniform(-2.5, 2.5) + away[0] * rr.uniform(4.5, 6.0),
                  c.y + wv[1] * rr.uniform(-2.5, 2.5) + away[1] * rr.uniform(4.5, 6.0))
            p1 = (p0[0] - wv[0] * 4.5, p0[1] - wv[1] * 4.5)
            pm = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            if dry(*p0) and dry(*pm) and dry(*p1):   # the wire must not cross a neighbour
                for p in (p0, p1):
                    m.box("metal_dark", (p[0], p[1], ground(*p) + .85), (.06, .06, 1.9), 0, bottom=False)
                zm = ground(*p0)
                m.tube("metal_dark", [(p0[0], p0[1], zm + 1.72), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm + 1.56),
                                      (p1[0], p1[1], zm + 1.72)], .012, 4)
        if rr.random() < .3:                        # raised vegetable bed
            cc = (c.x + wv[0] * rr.uniform(-3, 3) + away[0] * rr.uniform(4.0, 6.0),
                  c.y + wv[1] * rr.uniform(-3, 3) + away[1] * rr.uniform(4.0, 6.0))
            rect = Polygon([(cc[0] + wv[0] * a + away[0] * b2, cc[1] + wv[1] * a + away[1] * b2)
                            for a, b2 in ((-1.8, -1.1), (1.8, -1.1), (1.8, 1.1), (-1.8, 1.1))])
            if rect.intersection(lane).is_empty and rect.intersection(blds).is_empty \
               and (pave is None or rect.intersection(pave).is_empty):
                m.drape("soil", rect, .10, 2)
                aw = math.degrees(math.atan2(wv[1], wv[0]))
                aa = math.degrees(math.atan2(away[1], away[0]))
                for side, (a, b2), ln2, ang in ((0, (0, -1.1), 3.6, aw), (1, (0, 1.1), 3.6, aw),
                                                (2, (-1.8, 0), 2.2, aa), (3, (1.8, 0), 2.2, aa)):
                    px, py = cc[0] + wv[0] * a + away[0] * b2, cc[1] + wv[1] * a + away[1] * b2
                    m.box("wood", (px, py, ground(px, py) + .16),
                          (ln2 if side < 2 else .09, .09 if side < 2 else ln2, .3), ang, WOOD, bottom=False)
        if rr.random() < .25:                       # wood pile against the back wall
            cc = (c.x + wv[0] * rr.uniform(-2, 2) + away[0] * 1.6,
                  c.y + wv[1] * rr.uniform(-2, 2) + away[1] * 1.6)
            ang = math.degrees(math.atan2(wv[1], wv[0]))
            if all(dry(cc[0] + dx, cc[1] + dy) for dx, dy in ((-.8, 0), (.8, 0), (0, -.5), (0, .5))):
                for k, (du, dz) in enumerate(((-.5, .14), (.5, .14), (0, .42))):
                    px, py = cc[0] + wv[0] * du, cc[1] + wv[1] * du
                    m.box("wood", (px, py, ground(px, py) + dz), (1.4, .32, .28), ang,
                          LOG if k < 2 else "#8a7256", bottom=False)

    # ---------------------------------------------------------------- gravel court between the garages
    court = GARAGE_COURT.difference(blds).difference(lane)
    if not court.is_empty and court.area > 30:
        m.drape("gravel", court, .09, 2)


def place(cell):
    """Playground equipment on the kindergarten sand, a bench and a bin;
    a swing and a spring rider at the mapped playground point east of Sliven 8-6."""
    r = rng(cell, "c24p")
    sf = surfaces(cell)
    lane = shapely.union_all([g.buffer(hw, cap_style=2) for g, hw in _frames(cell)])
    blds = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    bx = sbox(*D.cells[cell]["bounds"]).buffer(1.5)

    def free(x, y):
        p = Point(x, y)
        return bx.contains(p) and not lane.contains(p) and not blds.contains(p)

    # ---- kindergarten playground (the sand is laid in build())
    for name, x, y, rot in (("furniture/slide", 1474.5, 3290.0, 35),
                            ("furniture/swing", 1480.0, 3292.5, 210),
                            ("furniture/climbing_frame", 1477.5, 3295.5, 120),
                            ("furniture/spring_rider", 1473.0, 3294.0, 300)):
        if free(x, y):
            yield name, x, y, ground(x, y) + .10, rot + r.uniform(-8, 8), r.uniform(.95, 1.05)
    for name, x, y in (("furniture/bench", 1471.5, 3288.0), ("furniture/bin_steel", 1482.5, 3288.5)):
        if free(x, y):
            yield name, x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0

    # ---- the mapped playground point east of Sliven 8-6
    px, py = 1597.7, 3306.1
    for name, dx, dy in (("furniture/swing", -1.5, .5), ("furniture/spring_rider", 2.0, -1.0)):
        x, y = px + dx, py + dy
        if free(x, y):
            yield name, x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0