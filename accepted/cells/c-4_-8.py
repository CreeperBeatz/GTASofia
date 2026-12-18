"""c-4_-8 - the north-west end of Беловодски път: three 1970s low blocks (бл. A,
B, C), two 1990s office buildings, a row of 1990s-2000s villas on the south
side, an old 1930s-60s house row to the west, a small fenced pitch and a
backyard swimming pool in the south-west corner. The cell adds what the map
data lacks and a real street has:

  * garden boundary fences on the street side of every plot that has no
    pavement there (the shared barriers module only fences pavement-side
    edges): low plaster wall, metal bars or sheet panels, with a gate gap
    wherever a driveway crosses;
  * driveway strips (gravel, paving or cobbles) from the road edge to the
    house, 16 cm above the terrain so they never enter the lane band;
  * a paved deck ring around the swimming pool;
  * bins by the block entrances and bollards at the mapped estate gate.

Every post takes its z from ground(x, y): nothing floats, nothing stands in a
traffic lane, all geometry stays inside the cell box."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import Wall
from ks import roads as RO

INSET = 0.30          # fence line this far inside the plot boundary (keeps posts out of the lane)
GATE_W = 3.2          # gate opening where a driveway crosses
DRIVE_HW = 1.4        # half width of a driveway strip
POST_STEP = 2.4       # fence post spacing
WALL_H = (1.0, 1.4)   # low villa garden wall
BAR_H = (1.55, 1.8)   # bar fence on a low plinth
SHEET_H = (1.5, 1.7)  # sheet-panel fence
WALL_C = ["#d8d0bc", "#cfc6b0", "#e0d8c4", "#c8bfa8", "#d3c9b2"]     # sun-faded garden plaster
COPING = "#b5afa1"
SHEET_C = ["#8a9a94", "#7d8288", "#94897b", "#6e7d84"]
DRIVE_M = [("gravel", .40), ("paving", .30), ("cobble", .15), ("paving_slab", .15)]
GATE = (-2587.6, -3039.8)                       # the mapped gate of the service lane


def _polys(g):
    if g is None or g.is_empty: return []
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon"]


def _chain(segs):
    """Chain (p, q) segments into polylines by shared endpoints."""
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


def _roads_near(cell, pad=12.0):
    nb = cell_box(cell).buffer(pad)
    return [r for r in RO.drivable() if not r["bridge"] and not r["tunnel"] and RO.line(r).intersects(nb)]


def _lane(cell):
    """The same traffic-lane area the checker uses, grown a little so fence
    corners never come near it."""
    nb = cell_box(cell).buffer(30)
    G = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
         if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(nb)]
    return shapely.union_all(G) if G else Point(1e9, 1e9)


def _front_runs(cell, sf, houses, roads):
    """Plot-front boundary runs that face a road and that the shared module
    leaves open (no pavement along them): these get this cell's own fence."""
    pav = sf.get("pavement")
    pb = pav.buffer(0.9) if pav is not None and not pav.is_empty else None
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if l["kind"].startswith("barrier")]
    hp = [Polygon(b.ring) for b in houses]
    out = []
    for y in _polys(sf.get("yard")):
        if y.area < 60 or not any(y.distance(h) < 16 for h in hp): continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                s = LineString([p, q])
                if s.length < 1.5: continue
                if pb is not None and s.intersection(pb).length > 1.0: continue      # shared garden fence already
                mid = s.interpolate(.5, normalized=True)
                if not any(mid.distance(RO.line(r)) < r["width"] / 2 + 4.5 for r in roads): continue
                if any(s.distance(mp) < 1.3 for mp in mapped): continue
                segs.append((p, q))
        for run in _chain(segs):
            ls = LineString(run)
            if ls.length < 3: continue
            out.append(ls)
    return out


def _drives(cell, sf, houses, roads):
    """Driveway strips from the road edge to each house: (shapely strip, material)."""
    out = []
    for b in houses:
        poly = Polygon(b.ring); cen = poly.centroid
        best = None
        for r in roads:
            ln = RO.line(r); d = poly.distance(ln)
            if d > 26: continue
            if best is None or d < best[0]: best = (d, r, ln)
        if best is None: continue
        d, r, ln = best
        c = ln.interpolate(ln.project(cen))
        dx, dy = cen.x - c.x, cen.y - c.y; L = math.hypot(dx, dy) or 1.0
        dx, dy = dx / L, dy / L
        sx, sy = c.x + dx * (r["width"] / 2 + .3), c.y + dy * (r["width"] / 2 + .3)
        q = poly.exterior.interpolate(poly.exterior.project(Point(sx, sy)))
        ex, ey = sx - q.x, sy - q.y; Le = math.hypot(ex, ey) or 1.0
        ex, ey = q.x + ex / Le * .35, q.y + ey / Le * .35                        # stop just short of the wall
        strip = LineString([(sx, sy), (ex, ey)]).buffer(DRIVE_HW, cap_style="flat", join_style="round")
        strip = strip.difference(poly.buffer(.2))
        if strip.is_empty or strip.area < 4: continue
        mat = rng(b.id, "drive").choices([m for m, _ in DRIVE_M], [w for _, w in DRIVE_M])[0]
        out.append((strip, mat))
    return out


def _gaps(run, strips):
    """Gate gaps along a fence run where a driveway crosses it."""
    g = []
    for s, _ in strips:
        hit = run.intersection(s)
        for q in shapely.get_parts(hit):
            if q.is_empty or q.length < .2: continue
            t = run.project(q.centroid)
            g.append((t - GATE_W / 2, t + GATE_W / 2))
    merged = []
    for a, b in sorted(g):
        a, b = max(0.0, a), min(run.length, b)
        if b - a < .5: continue
        if merged and a < merged[-1][1] + .6: merged[-1][1] = max(merged[-1][1], b)
        else: merged.append([a, b])
    return merged


def _fence(m, run, gaps, lod, r):
    """One garden fence run between the gate gaps."""
    L = run.length
    edges = [0.0] + [x for g in gaps for x in g] + [L]
    kind = r.choices(("wall", "bars", "sheet"), (.45, .35, .20))[0]
    h = {"wall": r.uniform(*WALL_H), "bars": r.uniform(*BAR_H), "sheet": r.uniform(*SHEET_H)}[kind]
    wc = r.choice(WALL_C); sc = r.choice(SHEET_C)
    if lod:
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a < .3: continue
            p, q = run.interpolate(a), run.interpolate(b)
            m.wall("flat", Wall((p.x, p.y), (q.x, q.y), ground(p.x, p.y), ground(p.x, p.y) + h), color=wc if kind == "wall" else sc)
        return
    for a, b in zip(edges[:-1], edges[1:]):
        if b - a < .3: continue
        n = max(1, math.ceil((b - a) / POST_STEP))
        P = [run.interpolate(a + (b - a) * k / n) for k in range(n + 1)]
        for p, q in zip(P[:-1], P[1:]):
            mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
            seg = math.hypot(q.x - p.x, q.y - p.y); ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
            gz = ground(mx, my)
            if kind == "wall":
                m.box("plaster", (mx, my, gz + h / 2), (seg + .03, .22, h), ang, wc)
                m.box("concrete", (mx, my, gz + h + .035), (seg + .08, .34, .07), ang, COPING)
            elif kind == "sheet":
                m.box("metal", (mx, my, gz + .12 + h / 2), (seg + .03, .06, h), ang, sc)
                m.box("concrete", (mx, my, gz + .10), (seg + .03, .16, .20), ang, "#a99d87")
            else:
                m.box("concrete", (mx, my, gz + .13), (seg + .03, .20, .26), ang, "#a99d87")
                m.box("metal_dark", (mx, my, gz + .13 + h - .10), (seg + .03, .05, .06), ang, "#84898e")
                m.box("metal_dark", (mx, my, gz + .13 + h * .55), (seg + .03, .04, .05), ang, "#84898e")
        for p in P:
            gz = ground(p.x, p.y)
            if kind == "bars":
                m.box("metal_dark", (p.x, p.y, gz + .26 + h / 2), (.07, .07, h), 0, "#84898e")
            elif kind == "sheet":
                m.box("metal_dark", (p.x, p.y, gz + .18 + h / 2), (.09, .09, h + .12), 0, "#6f7478")
    for a, b in gaps:                                                   # gate posts, leaves left open
        for t in (a, b):
            p = run.interpolate(t); p0 = run.interpolate(max(0, t - .4)); p1 = run.interpolate(min(L, t + .4))
            ang = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x)); gz = ground(p.x, p.y)
            m.box("concrete", (p.x, p.y, gz + .62), (.30, .30, 1.24), ang, "#b3aea2")
            m.box("concrete", (p.x, p.y, gz + 1.27), (.36, .36, .06), ang, COPING)


def build(cell, m, lod):
    sf = surfaces(cell)
    box = cell_box(cell)
    roads = _roads_near(cell)
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "garage", "garages", "yes")]
    strips = _drives(cell, sf, houses, roads)
    for s, mat in strips:
        g = s.intersection(box.buffer(2))
        if not g.is_empty: m.drape(mat, g, .16, 2)
    lanes = _lane(cell).buffer(.35)                          # keep fence corners out of traffic
    for ls in _front_runs(cell, sf, houses, roads):
        run = ls.difference(lanes)
        if strips: run = run.difference(shapely.union_all([s for s, _ in strips]).buffer(.1))
        parts = [g for g in shapely.get_parts(run) if g.geom_type == "LineString" and g.length > 2.5]
        for ls2 in parts:
            r = rng(cell, "fence", round(ls2.coords[0][0]), round(ls2.coords[0][1]))
            _fence(m, ls2, _gaps(ls2, strips), lod, r)
    if lod == 0:                                                        # paved deck around the pool
        for a in D.in_cell("areas", cell):
            if a["kind"] == "leisure=swimming_pool":
                pool = Polygon(a["ring"])
                deck = pool.buffer(1.6).difference(pool.buffer(.02)).intersection(box.buffer(2))
                if not deck.is_empty: m.drape("paving", deck, .14, 2)


def place(cell):
    """Bins by the block entrances, bollards at the mapped gate, on the pavement side."""
    sf = surfaces(cell); pav = sf.get("pavement")
    hp = [Polygon(h.ring) for h in D.in_cell("buildings", cell)]
    for bid in ("w1174568984", "w1174568983", "w1458466785"):
        b = D.by_id.get(bid)
        if not b: continue
        poly = Polygon(b.ring); cen = poly.centroid
        best = min((r for r in _roads_near(cell, 40)), key=lambda r: poly.distance(RO.line(r)), default=None)
        if best is None: continue
        ln = RO.line(best); p = ln.interpolate(ln.project(cen))
        dx, dy = cen.x - p.x, cen.y - p.y; L = math.hypot(dx, dy) or 1
        dx, dy = dx / L, dy / L
        spot = None                                                   # first offset clear of any building
        for off in (best["width"] / 2 + .7, best["width"] / 2 + 3.0, best["width"] / 2 + 6.0):
            for sgn in (1, -1):
                x, y = p.x + dx * off * sgn, p.y + dy * off * sgn
                if not any(h.covers(Point(x, y)) for h in hp):
                    spot = (x, y); break
            if spot: break
        if spot is None: continue
        x, y = spot
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else .06)
        yield "furniture/bin_steel", x, y, z, math.degrees(math.atan2(dy, dx)), 1.0
    gx, gy = GATE
    near = [r for r in _roads_near(cell, 60) if RO.line(r).distance(Point(gx, gy)) < 3]
    w = min((r["width"] for r in near), default=8.0)
    ang = math.atan2(-3046.58 - gy, -2583.13 - gx)                      # along the service lane
    px, py = -math.sin(ang), math.cos(ang)                              # across it
    for s in (-(w / 2 + .6), w / 2 + .6):
        x, y = gx + px * s, gy + py * s
        yield "furniture/bollard", x, y, ground(x, y) + .06, math.degrees(ang), 1.0