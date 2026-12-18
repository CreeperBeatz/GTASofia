"""Cell c07_08 - the old centre of Krasno selo: the Пазар „Красно село“ market,
the pavilion rows along бул. Цар Борис III / Гоце Делчев, small house blocks and
the tram/metro stops with their green glass elevator cabins.

Hand-made here: market stalls in the paved aisles between the pavilions, the cafe
terraces the map names (outdoor_seating), the elevator cabins at the stops, a bench
or two on the little grass squares. Everything else comes from the shared modules.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon

from ks import D, ground, rng, surfaces

CELL = "c07_08"

# ---- named sizes
ELEV_W, ELEV_D, ELEV_H = 2.4, 2.4, 3.15       # elevator cabin shaft, glass + green frame
ELEV_BASE = 0.16                              # concrete plinth
STALL_L,STALL_D,STALL_H = 2.4, 1.7, 2.35      # market stall: awning length/depth/front height
STRIPE = (("#a63d32", "#e9e5da"), ("#31588c", "#e9e5da"), ("#3c6e46", "#e9e5da"), ("#b08a2e", "#e9e5da"))
GREEN = "#4d7a3a"                             # the metro/stop elevator frames (boulevard photos)
WOOD = "#86643f"
CAN_V = 2.7                                   # awning back edge height

SURF_OK = ("industrial", "yard", "bare", "path_paved", "pavement")


def _cls(cell, x, y, cache={}):
    key = (cell, x, y)
    if key in cache: return cache[key]
    sf = surfaces(cell)
    p = Point(x, y)
    k = "?"
    for name, g in sf.items():
        try:
            if g.contains(p): k = name; break
        except Exception: pass
    cache[key] = k
    return k


def _near_buildings(cell):
    bx = D.cells[cell]["bounds"]
    near = Polygon([(bx[0] - 30, bx[1] - 30), (bx[2] + 30, bx[1] - 30), (bx[2] + 30, bx[3] + 30), (bx[0] - 30, bx[3] + 30)])
    return [b.poly() for b in D.buildings if b.poly().intersects(near)]


# ---------------------------------------------------------------- elevators at the stops
def _elevator(m, x, y, z, rot, lod):
    C, S = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v, h=0.0): return (x + u * C - v * S, y + u * S + v * C, z + h)
    a, b = ELEV_W / 2, ELEV_D / 2
    if lod >= 1:                                     # cheap: green box, glass band
        m.box("metal", (x, y, z + ELEV_H / 2 + ELEV_BASE), (ELEV_W, ELEV_D, ELEV_H), rot, GREEN)
        return
    m.box("concrete", (x, y, z + ELEV_BASE / 2), (ELEV_W + .5, ELEV_D + .5, ELEV_BASE), rot)
    # dark inner shaft
    m.box("metal_dark", (x, y, z + ELEV_BASE + ELEV_H / 2 - .05), (ELEV_W - .55, ELEV_D - .55, ELEV_H - .1), rot)
    # corner posts
    for u in (-a, a):
        for v in (-b, b):
            m.box("metal", P(u, v, z + ELEV_BASE + ELEV_H / 2 - .02), (.13, .13, ELEV_H), rot, GREEN)
    # top and bottom rails
    for vv in (ELEV_BASE + .08, ELEV_BASE + ELEV_H - .08):
        for (u0, v0, u1, v1) in ((-a, -b, a, -b), (-a, b, a, b), (-a, -b, -a, b), (a, -b, a, b)):
            m.tube("metal", [P(u0, v0, z + vv), P(u1, v1, z + vv)], .05, 6, GREEN)
    # glass panels (one quad per side, inset from posts)
    for i, (u0, v0, u1, v1) in enumerate(((-a, -b, a, -b), (-a, b, a, b), (-a, -b, -a, b), (a, -b, a, b))):
        m.quad("glass", P(u0, v0, z + .2), P(u1, v1, z + .2), P(u1, v1, z + ELEV_BASE + ELEV_H - .16), P(u0, v0, z + ELEV_BASE + ELEV_H - .16), color="#cfd8d4")
    # door on the street side: two leaves with handles
    m.quad("metal", P(-.55, -b - .02, z + .2), P(.55, -b - .02, z + .2), P(.55, -b - .02, z + 2.25), P(-.55, -b - .02, z + 2.25), color="#5d6258")
    m.tube("metal", [P(.42, -b - .08, z + .95), P(.42, -b - .08, z + 1.35)], .022, 5)
    m.tube("metal", [P(-.42, -b - .08, z + .95), P(-.42, -b - .08, z + 1.35)], .022, 5)
    # roof cap with a little overhang
    m.box("metal", (x, y, z + ELEV_BASE + ELEV_H + .07), (ELEV_W + .35, ELEV_D + .35, .14), rot, GREEN)


# ---------------------------------------------------------------- market stalls
def _stall(m, x, y, z, rot, lod, r):
    C, S = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v, h=0.0): return (x + u * C - v * S, y + u * S + v * C, z + h + v * 0)
    L, Dp, H = STALL_L, STALL_D, STALL_H
    if lod >= 1:
        m.box("wood", (x, y, z + .5), (L, Dp * .6, 1.0), rot, WOOD)
        m.box("fabric", (x, y, z + H - .15), (L + .2, Dp + .2, .1), rot, "#b0563a")
        return
    # table with goods crates
    m.box("wood", P(0, -Dp * .25, .42), (L - .3, Dp * .55, .84), rot, WOOD)
    m.box("wood", P(-L * .22, -Dp * .25, .95), (.5, .45, .22), rot, "#9a7a52")
    m.box("plastic", P(L * .18, -Dp * .2, .93), (.45, .4, .18), rot, r.choice(("#7a4a2e", "#4a5a3a", "#8a8378")))
    # four posts
    for u in (-L / 2 + .06, L / 2 - .06):
        for v in (-Dp / 2 + .06, Dp / 2 - .06):
            m.tube("metal", [P(u, v, 0), P(u, v, H + (.35 if v > 0 else 0))], .035, 5, "#6a6d68")
    # striped awning, sloping up to the back; two skins so it reads from below too
    c1, c2 = r.choice(STRIPE)
    n = 6
    u0, u1 = -L / 2 - .1, L / 2 + .1
    for i in range(n):
        ua, ub = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        col = c1 if i % 2 == 0 else c2
        m.quad("fabric", P(ua, -Dp / 2 - .15, H), P(ub, -Dp / 2 - .15, H), P(ub, Dp / 2 + .1, CAN_V), P(ua, Dp / 2 + .1, CAN_V), color=col)
        m.quad("fabric", P(ua, Dp / 2 + .1, CAN_V - .04), P(ub, Dp / 2 + .1, CAN_V - .04), P(ub, -Dp / 2 - .15, H - .04), P(ua, -Dp / 2 - .15, H - .04), color=col)
    # valance at the front edge
    m.quad("fabric", P(u0, -Dp / 2 - .15, H - .22), P(u1, -Dp / 2 - .15, H - .22), P(u1, -Dp / 2 - .15, H), P(u0, -Dp / 2 - .15, H), color=c1)


def _stall_spots(cell, n_want=14):
    """Open paved/yard spots inside the two market areas, well clear of buildings and lanes."""
    areas = [a for a in D.in_cell("areas", cell) if a.get("kind") == "landuse=retail"]
    if not areas: return []
    lane = _lane(cell)
    bufs = _near_buildings(cell)
    pts = []
    x0, y0, x1, y1 = Polygon(areas[0]["ring"]).bounds
    for X in np.arange(x0 + 4, x1 - 3, 5.0):
        for Y in np.arange(y0 + 4, y1 - 3, 5.0):
            p = Point(X, Y)
            if not any(Polygon(a["ring"]).buffer(-3).contains(p) for a in areas): continue
            if min(g.distance(p) for g in bufs) < 3.0: continue          # a stall is 2.6 m wide
            if lane.distance(p) < 2.2: continue                          # and its awning hangs over
            if _cls(cell, X, Y) not in SURF_OK: continue
            pts.append((float(X), float(Y)))
    r = rng(cell, "stalls")
    r.shuffle(pts)
    out = []
    for x, y in pts:                                  # keep them apart: rows, not confetti
        if all(math.hypot(x - ox, y - oy) > 7.5 for ox, oy, *_ in out):
            a = r.uniform(0, 360)
            out.append((x, y, a))
        if len(out) >= n_want: break
    return out


def _lane(cell):
    """The drivable lanes of this neighbourhood, like the checker draws them."""
    from ks import roads as RO
    import shapely
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    ls = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else shapely.Point(1e7, 1e7)


# ---------------------------------------------------------------- cafe terraces
def _cafe_table(m, x, y, z, rot, lod, r):
    C, S = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v, h=0.0): return (x + u * C - v * S, y + u * S + v * C, z + h)
    if lod >= 1:
        m.box("plastic", (x, y, z + .75), (.8, .8, .06), rot, "#ddd6c8")
        return
    m.tube("metal", [P(0, 0, 0), P(0, 0, .78)], .04, 6, "#5a5d58")
    m.tube("metal", [P(0, 0, 0), P(0, 0, .04)], .26, 8, "#5a5d58")
    m.tube("plastic", [P(0, 0, .78), P(0, 0, .82)], .40, 10, "#e5dfd2")
    for i in range(2):                                 # two chairs, facing the table
        a = math.radians(rot + 90 + i * 180)
        cx, cy = x + .75 * math.cos(a), y + .75 * math.sin(a)
        Q = lambda u, v, h: (cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a), z + h)
        m.box("plastic", Q(0, 0, .44), (.42, .4, .05), math.degrees(a), r.choice(("#8a5a44", "#5a6a72", "#6b6d68")))
        m.box("plastic", Q(-.19, 0, .68), (.05, .4, .46), math.degrees(a), "#6b6d68")
        for uu in (-.16, .16):
            for vv in (-.15, .15):
                m.tube("metal", [Q(uu, vv, 0), Q(uu, vv, .42)], .016, 4, "#5a5d58")
    if r.random() < .6:                                # parasol over some of the tables
        col = r.choice(("#a63d32", "#31588c", "#cfc3a6"))
        m.tube("wood", [P(0, 0, 0), P(0, 0, 2.6)], .03, 5, WOOD)
        ts = np.linspace(0, 2 * math.pi, 9)[:-1]
        for i, t in enumerate(ts):
            tt = ts[(i + 1) % len(ts)]
            A, B, Cp = P(0, 0, z + 2.62), (x + 1.25 * math.cos(t) * C, y + 1.25 * math.sin(t) * S, z + 2.18), (x + 1.25 * math.cos(tt) * C, y + 1.25 * math.sin(tt) * S, z + 2.18)
            colr = col if i % 2 == 0 else "#e9e5da"
            m.tri("fabric", [A, B, Cp], color=colr)
            m.tri("fabric", [A, Cp, B], color=colr)          # double-sided: seen from below too


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != CELL: return
    # elevators at the tram / metro stops
    lane = _lane(cell)
    for p in D.points.get("elevator", []):
        if p.get("cell") != CELL: continue
        x, y = p["x"], p["y"]
        if _cls(cell, x, y) in ("carriageway", "tram_bed", "water", "building"): continue
        if lane.distance(Point(x, y)) < 2.1: continue                  # roof overhang must stay off the lane
        _elevator(m, x, y, ground(x, y), p.get("road_dir", 0.0) + 90.0, lod)
    # market stalls in the aisles between the pavilions
    for x, y, a in _stall_spots(cell):
        _stall(m, x, y, ground(x, y), a, lod, rng(x, y, "stall"))
    # the cafe terraces the map names
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "leisure=outdoor_seating": continue
        cx = sum(p[0] for p in a["ring"]) / len(a["ring"])
        cy = sum(p[1] for p in a["ring"]) / len(a["ring"])
        r = rng(cx, cy, "cafe")
        n = 2 if a.get("area", 20) < 25 else 3
        for i in range(n):
            x = cx + r.uniform(-2.2, 2.2); y = cy + r.uniform(-2.2, 2.2)
            if _cls(cell, x, y) not in ("path_paved", "pavement"): continue
            _cafe_table(m, x, y, ground(x, y), r.uniform(0, 360), lod, rng(x, y, "ctab"))


def place(cell):
    if cell != CELL: return
    r = rng(cell, "benches")
    # a bench on each of the little grass squares by the stops
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "landuse=grass" or a.get("area", 0) < 60: continue
        cx = sum(p[0] for p in a["ring"]) / len(a["ring"])
        cy = sum(p[1] for p in a["ring"]) / len(a["ring"])
        x, y = cx + r.uniform(-2, 2), cy + r.uniform(-2, 2)
        if _cls(cell, x, y) != "grass": continue
        yield "furniture/bench_iron", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0