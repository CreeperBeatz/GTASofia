"""c01_18 - Faculty Southeast: an old village quarter (mahala) of 1-floor houses, sheds and garages
between the numbered lanes 307-ма ... 312-та, near бул. Възкресение and ул. Павел Шатев.
What the generic modules leave empty here: the worn dirt paths people take from door to lane,
clothes lines and wood piles in the yards, a few low wire garden fences, benches under the trees.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, Wall, Mesh

CELL = "c01_18"

PATH_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
           "path_unpaved": .02, "carriageway": 0.0, "parking": 0.0,
           "grass": .06, "yard": .06, "wood": .06, "bare": .05, "building": .08,
           "flowerbed": .06, "pitch": .06, "playground": .06, "industrial": .02}
PATH_TINT = ["#d9d4ca", "#cfc9be", "#c6bfb2", "#d2ccc0"]          # worn slabs/earth, only darkens
CLOTH = ["#b9b3a4", "#9db0b8", "#c2a58c", "#a8b39a", "#c9c2b0", "#8f9aa8", "#b89a92"]


class _S:
    """surface class + ground z for one cell"""
    def __init__(s, cell):
        s.sf = surfaces(cell)

    def cls(s, x, y):
        pt = Point(x, y)
        for k in ("building", "cut", "carriageway", "tram_bed", "water"):
            g = s.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in s.sf.items():
            if g is not None and shapely.covers(g, pt): return k
        return "yard"

    def z(s, x, y, cls=None):
        return float(ground(x, y)) + PATH_DZ.get(cls or s.cls(x, y), .06)


def _clear(S, pts):
    """True when none of the points stands on a building, cut or water."""
    return all(S.cls(x, y) not in ("building", "cut", "water") for x, y in pts)


def _roads_near(cell):
    """(LineString, half-width, surface) of every road that comes within 60 m of the cell box."""
    B = D.cells.get(cell, {}).get("bounds")
    bx = sbox(B[0] - 60, B[2] - 60, B[1] + 60, B[3] + 60)
    out = []
    for r in D.roads:
        if r["kind"] in ("rail_tram", "rail_subway"): continue
        ln = LineString([p[:2] for p in r["pts"]])
        if not ln.intersects(bx): continue
        out.append((ln, (r.get("width") or 6.0) / 2, r))
    return out


def _paths(cell, m, S, roads):
    """Worn paths from each house's street side to the lane it belongs to."""
    B = sbox(*D.cells[CELL]["bounds"])
    n = 0
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("shed", "garage", "garages", "industrial", "service", "warehouse", "carport"): continue
        r = rng(b["id"], "path")
        if r.random() < .25: continue                                # some doors open straight onto the yard
        poly = Polygon(b["ring"])
        if not poly.intersects(B): continue
        # start: a point on the most street-facing free edge, pushed out of the wall
        free = [e for e in b["edges"] if e["party"] < .5 and e.get("road")]
        if not free: continue
        e = max(free, key=lambda e: e["len"] * (2.0 if e["road_dist"] < 12 else 1.0))
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        t = .3 + .4 * r.random()
        x0, y0 = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = e["normal"]
        L = math.hypot(nx, ny) or 1.0; nx, ny = nx / L, ny / L
        x0, y0 = x0 + nx * 1.1, y0 + ny * 1.1
        # end: nearest point of the nearest road, backed off to the kerb + 0.8 m
        ln, hw, rd = min(roads, key=lambda rd: rd[0].distance(Point(x0, y0)))
        s = ln.project(Point(x0, y0))
        ex, ey = ln.interpolate(s).coords[0]
        dx, dy = ex - x0, ey - y0
        d = math.hypot(dx, dy) or 1.0
        stop = hw + .9
        if d < stop + 2.0: continue
        k = (d - stop) / d
        x1, y1 = x0 + dx * k, y0 + dy * k
        _L = d or 1.0; nx2, ny2 = -dy / _L, dx / _L          # across the path
        pts = [(x0, y0)]
        steps = max(2, int(d / 3.5))
        for i in range(1, steps + 1):
            u = i / (steps + 1)
            xx = x0 + dx * u + r.uniform(-.5, .5)
            yy = y0 + (dy * u) + r.uniform(-.5, .5)
            pts.append((xx, yy))
        pts.append((x1, y1))
        pts = [p2 for p2 in pts if B.buffer(-.5).contains(Point(p2))]
        if len(pts) < 2: continue
        w = .8 + .5 * r.random()
        side = [(x - ny2 * w / 2, y + nx2 * w / 2) for x, y in pts] + [(x + ny2 * w / 2, y - nx2 * w / 2) for x, y in pts]
        if not _clear(S, pts + side): continue
        m.ribbon("paving", pts, w, lambda xs, ys: np.array([S.z(x, y) + .025 for x, y in zip(xs, ys)]),
                 color=r.choice(PATH_TINT))
        n += 1
    return n


def _clothesline(m, S, x, y, ang, r):
    """Two wooden posts with a sagging line and a few pieces of laundry between them."""
    z = S.z(x, y)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    half = 2.2 + 1.5 * r.random()
    ax, ay = x - ca * half, y - sa * half
    bx, by = x + ca * half, y + sa * half
    if not _clear(S, [(ax, ay), (x, y), (bx, by)]): return
    za, zb = S.z(ax, ay), S.z(bx, by)
    h = 2.0 + .3 * r.random()
    for (px, py, pz) in ((ax, ay, za), (bx, by, zb)):
        m.tube("wood", [(px, py, pz - .1), (px, py, pz + h)], .045, 5, "#7a6a55")
    sag = .18 + .12 * r.random()
    mid = (h - sag)
    line = [(ax, ay, za + h), (x, y, min(za, zb) + h * .5 + mid - sag + sag), (bx, by, zb + h)]
    line = [(ax, ay, za + h), ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + h - sag), (bx, by, zb + h)]
    m.tube("metal_dark", line, .012, 4, "#4c4842")
    ncl = r.randint(2, 4)
    for i in range(ncl):                                              # laundry on the line
        u = .18 + .64 * (i + .5 * r.random()) / ncl
        lx = ax + (bx - ax) * u; ly = ay + (by - ay) * u
        lz = (za + zb) / 2 + h - sag - .02
        wd = .65 + .4 * r.random(); ln_ = .9 + .5 * r.random()
        px, py = lx - sa * wd / 2, ly + ca * wd / 2
        m.quad("fabric", (px, py, lz), (px + sa * wd, py - ca * wd, lz),
               (px + sa * wd, py - ca * wd, lz - ln_), (px, py, lz - ln_), r.choice(CLOTH))


def _woodpile(m, S, x, y, ang, r):
    """A neat stack of firewood against a shed wall."""
    z = S.z(x, y)
    ca0, sa0 = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    if not _clear(S, [(x - ca0 * .8, y - sa0 * .8), (x + ca0 * .8, y + sa0 * .8), (x - sa0 * .4, y + ca0 * .4), (x + sa0 * .4, y - ca0 * .4)]): return
    n = r.randint(2, 4); hh = .55
    for k in range(n):
        row = n - k
        for i in range(row):
            off = (i - (row - 1) / 2) * .24
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            cx = x + ca * off; cy = y + sa * off
            m.box("wood", (cx, cy, z + .12 + k * .24), (.5, .11, .11), ang + 90, r.choice(["#6e5f4e", "#7d6c58", "#5f5346"]))


def _wire_fence(m, S, pts, r):
    """Low garden fence: thin steel posts and two wires, along a yard border."""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(d / 2.6))
        prev = None
        for k in range(n + 1):
            u = k / n
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            if S.cls(x, y) in ("building", "cut", "water"): prev = None; continue
            z = S.z(x, y)
            m.tube("metal_dark", [(x, y, z - .05), (x, y, z + 1.05)], .025, 4, "#5c5850")
            if prev:
                for h in (.55, 1.0):
                    m.tube("metal_dark", [(prev[0], prev[1], prev[2] + h), (x, y, z + h)], .008, 3, "#6a665e")
            prev = (x, y, z)


def _garden(m, S, x, y, ang, w, d, r):
    """A small family plot: soil bed fenced with low wire, sometimes tyres at the corners."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    nx, ny = -sa, ca
    corners = [(x - ca * w / 2 - nx * d / 2, y - sa * w / 2 - ny * d / 2),
               (x + ca * w / 2 - nx * d / 2, y + sa * w / 2 - ny * d / 2),
               (x + ca * w / 2 + nx * d / 2, y + sa * w / 2 + ny * d / 2),
               (x - ca * w / 2 + nx * d / 2, y - sa * w / 2 + ny * d / 2)]
    if not _clear(S, corners + [(x, y)]): return
    from shapely.geometry import Polygon as _Pg
    m.drape("soil", _Pg(corners), .085, 2.0, r.choice(["#c8d4de", "#bdd0dc", "#b4c8d6"]))
    h = .72
    for i in range(4):
        (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
        dL = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(dL / 1.6))
        prev = None
        for k in range(n + 1):
            u = k / n
            px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            z = S.z(px, py)
            m.tube("metal_dark", [(px, py, z - .05), (px, py, z + h)], .02, 4, "#67615a")
            if prev:
                for hh in (.36, .70):
                    m.tube("metal_dark", [(prev[0], prev[1], prev[2] + hh), (px, py, z + hh)], .007, 3, "#767068")
            prev = (px, py, z)
    if r.random() < .5:                                     # old tyres driven over the bed edge
        for i in range(r.randint(2, 4)):
            u = r.random()
            px = corners[0][0] + (corners[1][0] - corners[0][0]) * u
            py = corners[0][1] + (corners[1][1] - corners[0][1]) * u
            z = S.z(px, py)
            m.tube("rubber", [(px, py, z + .02), (px, py, z + .2)], .34, 10, "#3e3c3a")
            m.tube("rubber", [(px, py, z + .04), (px, py, z + .18)], .19, 10, "#2e2c2a")


def build(cell, m, lod):
    if lod > 0: return                                  # lod 1: keep it clean, the props carry the distance
    S = _S(cell)
    roads = _roads_near(cell)
    _paths(cell, m, S, roads)
    B = sbox(*D.cells[cell]["bounds"])
    r = rng(cell, "details")
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] not in ("shed", "garage", "garages", "industrial", "service")]
    sheds = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("shed", "garage", "annexe")]
    # clothes lines in yards, on the side away from the street
    for b in houses:
        rr = rng(b["id"], "line")
        if rr.random() > .12: continue
        poly = Polygon(b["ring"]); cx, cy = poly.centroid.x, poly.centroid.y
        e = b.main_edge(); p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        nx, ny = e["normal"]; L = math.hypot(nx, ny) or 1; nx, ny = nx / L, ny / L
        x, y = cx - nx * (math.sqrt(poly.area) * .75), cy - ny * (math.sqrt(poly.area) * .75)
        if not B.contains(Point(x, y)): continue
        cls = S.cls(x, y)
        if cls in ("building", "carriageway", "pavement", "water", "cut"): continue
        ang = math.degrees(math.atan2(ny, nx)) + 90 + rr.uniform(-20, 20)
        _clothesline(m, S, x, y, ang, rr)
    # small fenced family plots in the yards
    for b in houses:
        rr = rng(b["id"], "garden")
        if rr.random() > .22: continue
        poly = Polygon(b["ring"]); cx, cy = poly.centroid.x, poly.centroid.y
        e = b.main_edge(); nx, ny = e["normal"]
        L = math.hypot(nx, ny) or 1; nx, ny = nx / L, ny / L
        dist = math.sqrt(poly.area) * (.72 + .3 * rr.random())
        x, y = cx - nx * dist, cy - ny * dist
        if not B.contains(Point(x, y)): continue
        cls = S.cls(x, y)
        if cls in ("building", "carriageway", "pavement", "water", "cut"): continue
        ang = math.degrees(math.atan2(ny, nx)) + rr.uniform(-25, 25)
        _garden(m, S, x, y, ang, 3.5 + 2.5 * rr.random(), 2.5 + 1.5 * rr.random(), rr)
    # wood piles beside some sheds
    for b in sheds:
        rr = rng(b["id"], "wood")
        if rr.random() > .3: continue
        poly = Polygon(b["ring"]); e = max(b["edges"], key=lambda e: e["len"])
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        nx, ny = e["normal"]; L = math.hypot(nx, ny) or 1; nx, ny = nx / L, ny / L
        mx, my = (p[0] + q[0]) / 2 + nx * 1.2, (p[1] + q[1]) / 2 + ny * 1.2
        if not B.contains(Point(mx, my)) or S.cls(mx, my) in ("building", "carriageway"): continue
        _woodpile(m, S, mx, my, math.degrees(math.atan2(ny, nx)) + 90, rr)
    # a few low wire fences along street frontages of the biggest houses
    big = sorted(houses, key=lambda b: -b["area"])[:14]
    for b in big:
        rr = rng(b["id"], "fence")
        if rr.random() > .5: continue
        free = [e for e in b["edges"] if e["party"] < .5 and e.get("road") and e["road_dist"] < 16]
        if not free: continue
        e = free[0]
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        nx, ny = e["normal"]; L = math.hypot(nx, ny) or 1; nx, ny = nx / L, ny / L
        pts = []
        for t in (0.0, .5, 1.0):
            x, y = p[0] + (q[0] - p[0]) * t + nx * 2.4, p[1] + (q[1] - p[1]) * t + ny * 2.4
            if B.contains(Point(x, y)) and S.cls(x, y) not in ("building", "carriageway", "water"):
                pts.append((x, y))
        if len(pts) >= 2: _wire_fence(m, S, pts, rr)
    m.cover(CELL)


def place(cell):
    """A bench or two under the mapped trees by the main street, fruit trees in a few yards."""
    B = D.cells[cell]["bounds"]
    bx = sbox(B[0], B[2], B[1], B[3])
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    # benches: towards the road where a tree stands beside one
    roads = _roads_near(cell)
    done = 0
    for p in trees:
        if done >= 4: break
        x, y = p["x"], p["y"]
        if not bx.buffer(-4).contains(Point(x, y)): continue
        ln, hw, rd = min(roads, key=lambda rd: rd[0].distance(Point(x, y)))
        d = ln.distance(Point(x, y))
        if d > 14 or d < hw + 2: continue
        s = ln.project(Point(x, y)); ex, ey = ln.interpolate(s).coords[0]
        nx, ny = x - ex, y - ey; L = math.hypot(nx, ny) or 1
        bxx, byy = x - nx / L * 1.6, y - ny / L * 1.6                  # 1.6 m off the tree, facing it
        rr = rng(x, y, "bench")
        rot = math.degrees(math.atan2(ey - byy, ex - bxx)) + 90
        yield "furniture/bench", bxx, byy, float(ground(bxx, byy)) + .06, rot, .95 + .1 * rr.random()
        done += 1
    # fruit trees in the yards of some houses, never two in the same corner
    n = 0; taken = []
    for b in D.in_cell("buildings", cell):
        if n >= 16: break
        rr = rng(b["id"], "ort")
        if rr.random() > .10: continue
        poly = Polygon(b["ring"]); cx, cy = poly.centroid.x, poly.centroid.y
        e = b.main_edge(); nx, ny = e["normal"]
        x, y = cx - nx * math.sqrt(poly.area) * .8, cy - ny * math.sqrt(poly.area) * .8
        if not bx.buffer(-3).contains(Point(x, y)): continue
        from ks import surfaces as _sf
        if "building" in _sf(cell) and _sf(cell)["building"].covers(Point(x, y)): continue
        if any(math.dist((x, y), t) < 7 for t in taken): continue
        taken.append((x, y))
        yield "trees/fruit", x, y, float(ground(x, y)) + .06, rr.uniform(0, 360), .8 + .35 * rr.random()
        n += 1