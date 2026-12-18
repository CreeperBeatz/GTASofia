"""c-1_-2: the corner of bul. Никола Петков and bul. Александър Пушкин, the low houses
towards Проф. Иван Дуйчев, the school, the workshop and garage rows.

Hand-made details the shared modules leave empty:
 - low fences around the yard blocks (concrete panel, wire-and-post, brick-and-rail),
   left open where a road, drive or footway touches them;
 - worn dirt paths from the fence gaps to the nearest front door;
 - clothes lines, a sandbox and benches in the school yard;
 - bus stop signs at the two marked stops.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as shbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-1_-2"

PANEL_C = ["#9e9a8e", "#949084", "#a6a294", "#8f8c80", "#9b9686"]     # precast fence panels, dusty
PANEL_POST = "#8f8b80"
WIRE = "#6f7369"
POST = "#77807a"
BRICK = ["#9d7a63", "#a5826b", "#96705a"]
RAIL = "#5c635e"
SOIL = "#a08a6d"

SCHOOLS = ("w536188434", "w536188432")


def _blocks():
    """Yard + building footprint components: the fenced parcels of this cell."""
    S = surfaces(CELL)
    polys = [b.poly() for b in D.buildings if b.cell == CELL]
    parts = polys + (list(S["yard"].geoms) if S.get("yard") and S["yard"].geom_type == "MultiPolygon" else ([S["yard"]] if S.get("yard") else []))
    u = unary_union(parts)
    out = []
    for g in (u.geoms if u.geom_type == "MultiPolygon" else [u]):
        if g.area > 90: out.append(g)
    return S, out


def _road_touch(S, x, y):
    """True where a car or a foot actually is: the fence must stay out of it."""
    p = Point(x, y)
    for k in ("carriageway", "pavement", "path_paved", "path_unpaved", "cycleway", "parking"):
        g = S.get(k)
        if g is not None and g.buffer(0.9).contains(p): return True
    return R.in_lane(x, y, 1.0)


def _draw_fence(m, S, block, r):
    box = cell_box(CELL).buffer(-.4)
    block = block.intersection(box)
    if block.is_empty: return []
    if block.geom_type != "Polygon":
        block = max(block.geoms, key=lambda g: g.area)
    ring = list(block.exterior.simplify(0.8).coords)
    c = block.centroid
    kind = r.choice(("panel", "panel", "wire", "wire", "brick"))
    bld = unary_union([b.poly() for b in D.buildings if b.cell == CELL])
    gaps = []
    # decide which spans touch a road or a wall first (so we can leave a gate gap and draw a path)
    spans = []
    for p, q in zip(ring, ring[1:]):
        L = math.dist(p, q)
        if L < 0.6: continue
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if bld.buffer(1.0).intersects(LineString([p, q])): continue   # along the house wall: no fence needed
        ox, oy = mid[0] - c.x, mid[1] - c.y
        n = math.hypot(ox, oy) or 1
        tx, ty = mid[0] + ox / n * 1.3, mid[1] + oy / n * 1.3
        if any(_road_touch(S, *pt) for pt in (p, q, mid, (tx, ty))):
            gaps.append(mid); continue
        spans.append((p, q))
    # join consecutive spans into runs, draw fence along each run
    for p, q in spans:
        Ls = math.dist(p, q)
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        if kind == "panel":
            n = max(1, round(Ls / 2.5))                 # one precast panel every ~2.5 m
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                x0, y0 = p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0
                x1, y1 = p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1
                zm = ground((x0 + x1) / 2, (y0 + y1) / 2)
                h = 1.62 + (r.random() - .5) * .16
                m.box("concrete", ((x0 + x1) / 2, (y0 + y1) / 2, zm + h / 2 + .02),
                      (math.dist((x0, y0), (x1, y1)) - .05, .06, h), ang,
                      color=PANEL_C[(i + int(r.random() * 5)) % len(PANEL_C)])
                m.box("concrete_panel", (x0, y0, zm + .85), (.12, .12, 1.7), ang, color=PANEL_POST)
        elif kind == "wire":
            za = ground(*p) + .05
            for zz, rad in ((1.45, .022), (1.0, .018), (.55, .018)):
                m.tube("metal_dark", [(p[0], p[1], za + zz), (q[0], q[1], za + zz)], rad, sides=3, color=WIRE)
            n = max(1, round(Ls / 2.8))
            for i in range(n + 1):
                t = i / n
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                zz = ground(x, y)
                m.box("metal_dark", (x, y, zz + .75), (.07, .07, 1.5), 0, color=POST)
        else:  # brick plinth + rail above
            h = 1.05
            zm = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            m.box("brick", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zm + h / 2),
                  (math.dist(p, q), .24, h), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])),
                  color=r.choice(BRICK))
            za = ground(*p) + .05
            for t in np.arange(0, 1.001, 1.0 / max(2, int(math.dist(p, q) / 1.6))):
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                zz = ground(x, y)
                m.box("metal_dark", (x, y, zz + h + .35), (.04, .04, .7), 0, color=RAIL)
            for zz in (h + .68, h + .38):
                m.tube("metal_dark", [(p[0], p[1], ground(*p) + zz), (q[0], q[1], ground(*q) + zz)], .02, sides=3, color=RAIL)
    return gaps


def _door_near(x, y, rad=30):
    """The front door of the closest building, or None."""
    best, bp = None, None
    for b in D.buildings:
        if b.cell != CELL or not b.entrances: continue
        d = math.dist((x, y), (b.centre[0], b.centre[1]))
        if d > rad + 20: continue
        for e in b.entrances:
            ring = list(b.ring); i = e["edge"] % len(ring)
            p, q = ring[i], ring[(i + 1) % len(ring)]
            t = min(1, max(0, e.get("at", 2) / max(1e-6, math.dist(p, q))))
            dx, dy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            dd = math.dist((x, y), (dx, dy))
            if best is None or dd < best: best, bp = dd, (dx, dy)
    return bp if best and best < rad else None


def _worn_path(m, S, a, b, r, w=.7):
    """A trodden dirt path a -> b, sagging sideways a little, hugging the terrain."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    off = r.uniform(-.18, .18) * L
    mid = (mx - dy / L * off, my + dx / L * off)
    pts = [a, ((a[0] + mid[0]) / 2, (a[1] + mid[1]) / 2), mid,
           ((mid[0] + b[0]) / 2, (mid[1] + b[1]) / 2), b]
    # densify so the ribbon follows the ground
    ls = LineString(pts)
    Lt = ls.length
    dens = [p.coords[0] for p in (ls.interpolate(t) for t in np.arange(0, Lt, max(.3, Lt / 14)))] + [ls.coords[-1]]
    # drop the stretches that run through a house, onto the road or a paved yard
    bld = unary_union([b.poly() for b in D.buildings if b.cell == CELL])
    runs, run = [], []
    for p in dens:
        if bld.buffer(.8).covers(Point(p)) or _road_touch(S, *p) or any(
                S.get(k) is not None and S[k].buffer(.3).contains(Point(p))
                for k in ("industrial", "pavement", "path_paved", "parking")):
            if len(run) > 1: runs.append(run)
            run = []
        else: run.append(p)
    if len(run) > 1: runs.append(run)
    for run in runs:
        zs = ground(np.array([p[0] for p in run]), np.array([p[1] for p in run])) + .085
        m.ribbon("soil", run, w, zs, color=SOIL)


def _clothes_line(m, x, y, r):
    bld = unary_union([b.poly() for b in D.buildings if b.cell == CELL])
    for _ in range(8):
        ang = r.uniform(0, 360)
        b = (x + 6 * math.cos(math.radians(ang)), y + 6 * math.sin(math.radians(ang)))
        if all(not bld.buffer(1.5).covers(Point(px, py)) and not R.in_lane(px, py, .5)
               for px, py in np.array([ (x, y), b, ((x + b[0]) / 2, (y + b[1]) / 2) ])):
            break
    else:
        return
    a = (x, y)
    za, zb = ground(*a), ground(*b)
    H = 1.9
    for (px, py), pz in ((a, za), (b, zb)):
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + H)], .035, sides=5, color="#8b8f88")
    top = [(a[0], a[1], za + H), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + H - .18), (b[0], b[1], zb + H)]
    m.tube("metal", top, .008, sides=3, color="#9aa09a")
    for t in (.22, .42, .63, .82):
        if r.random() < .3: continue
        px = a[0] + (b[0] - a[0]) * t; py = a[1] + (b[1] - a[1]) * t
        pz = za + H - .18 * math.sin(math.pi * t) - .05
        cw, ch = r.uniform(.5, .8), r.uniform(.6, .9)
        col = r.choice(("#c8c2b4", "#9fb2c0", "#c0a58f", "#a8b39a", "#d3cbb8"))
        m.quad("fabric", (px - cw / 2, py, pz), (px + cw / 2, py, pz), (px + cw / 2, py, pz - ch), (px - cw / 2, py, pz - ch), color=col)


def build(cell, m, lod):
    if cell != CELL: return
    if lod > 0: return                      # only near, all this is garden-level stuff
    r = rng(CELL, "fences")
    S, blocks = _blocks()
    gate_paths = []
    for b in blocks:
        cx, cy = b.centroid.x, b.centroid.y
        gaps = _draw_fence(m, S, b, r)
        for g in gaps:
            if r.random() < .55:
                door = _door_near(g[0], g[1], 26)
                if door is None:
                    dx, dy = cx - g[0], cy - g[1]
                    n = math.hypot(dx, dy) or 1
                    door = (g[0] + dx / n * 4, g[1] + dy / n * 4)
                gate_paths.append((g, door))
    for g, door in gate_paths:
        if Point(door).distance(Point(g)) > 30: continue
        _worn_path(m, S, g, door, r, r.uniform(.6, .85))
    # clothes lines in the bigger quiet yards
    spots = [(-1893, -1898), (-1836, -1864), (-1985, -1876), (-1817, -1806), (-1948, -1955)]
    for x, y in spots:
        if r.random() < .75:
            _clothes_line(m, x, y, r)


def place(cell):
    """Bus stop signs and the school-yard furniture."""
    if cell != CELL: return
    r = rng(CELL, "place")
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != CELL and not (-2000 <= p["x"] <= -1800 and -2000 <= p["y"] <= -1800): continue
        x, y = p["x"], p["y"]
        # step half a metre off any traffic lane
        if R.in_lane(x, y, .4):
            q = R.push_out(x, y, .8)
            if q: x, y = q
        z = ground(x, y) + .13
        # face the nearest big road
        ang = r.uniform(0, 360)
        yield "furniture/bus_sign", x, y, z, ang, 1.0
    # benches under the big trees by the fences, school yard gets two and a table
    for x, y, rot in ((-1866.0, -1913.8, 200), (-1880.0, -1843.0, 120), (-1874.0, -1835.0, 300)):
        yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1.0
    x, y = -1868.0, -1844.0
    yield "furniture/picnic_table", x, y, ground(x, y) + .06, 15, 1.0