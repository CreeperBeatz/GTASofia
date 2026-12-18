"""c13_31: the track-bearing depot shed w106487459 (193 x 66 m, seven yard tracks run through
it) plus the small industrial hall w166920831. The shed gets dark track portals on both ends
where the rails enter, rows of section gates on the two long walls, and parked cars and a
cou of containers in the yard on the north-east side. The south-east tip of the big repair
shop from c13_32 also passes through this cell; its gate row continues here."""
import math
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import Wall
from ks.data import D, ground, rng
from ks import roads as RO

DEPOT = "w106487459"
SHP = "w106487469"
DOOR = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72"]
FRM = "#a5a199"
SP = 9.0
GW, GH = 4.2, 4.4                  # depot gates (eaves 7.5 m)
PW, PH = 4.4, 5.2                  # track portals
SP2, GW2, GH2 = 9.0, 4.2, 4.6      # the repair shop's own rhythm


def _wall(b, i):
    r = b.ring
    return Wall(r[i], r[(i + 1) % len(r)], b.z0, b.z1)


def _gates(m, b, i, lo, hi, v0, sp, gw, gh, r):
    w = _wall(b, i)
    k0 = int(math.ceil((lo - sp / 2 + gw / 2) / sp)); k1 = int(math.floor((hi - sp / 2 - gw / 2) / sp))
    for k in range(k0, k1 + 1):
        u = sp / 2 + k * sp
        if u - gw / 2 < lo + .3 or u + gw / 2 > hi - .3: continue
        col = r.choice(DOOR); half = (gw - .08) / 2
        m.panel("metal", w, u - gw / 2, v0, half, gh, .05, col)
        m.panel("metal", w, u + .04, v0, half, gh, .05, col)
        m.block("concrete", w, u - gw / 2 - .3, v0, .3, gh + .35, .02, .16, FRM)
        m.block("concrete", w, u + gw / 2, v0, .3, gh + .35, .02, .16, FRM)
        m.block("concrete", w, u - gw / 2 - .3, v0 + gh + .05, gw + .6, .3, .02, .16, FRM)


def _portal(m, b, i, u, v0, r):
    w = _wall(b, i)
    m.panel("metal_dark", w, u - PW / 2, v0, PW, PH, .04, "#363a3d")
    for k in range(4):
        m.panel("metal", w, u - PW / 2 + .1, v0 + .7 + k * 1.15, PW - .2, .1, .07, "#43474a")
    m.block("concrete", w, u - PW / 2 - .35, v0, .35, PH + .4, .02, .2, FRM)
    m.block("concrete", w, u + PW / 2, v0, .35, PH + .4, .02, .2, FRM)
    m.block("concrete", w, u - PW / 2 - .35, v0 + PH, PW + .7, .4, .02, .2, FRM)
    m.block("metal", w, u - PW / 2 - .2, v0 + PH + .45, PW + .4, .55, .02, .34, "#8e8b83")


def _crossings(b, edges):
    poly = Polygon(b.ring); out = {}
    for rd in D.roads:
        if not rd.get("kind", "").startswith("rail"): continue
        ls = LineString(rd["pts"])
        if not poly.intersects(ls): continue
        g = ls.intersection(poly.exterior)
        for p in getattr(g, "geoms", [g]):
            if p.is_empty or p.geom_type != "Point": continue
            for i in edges:
                r = b.ring; a, c = r[i], r[(i + 1) % len(r)]
                if LineString([a, c]).distance(p) < .3:
                    out.setdefault(i, []).append(LineString([a, c]).project(Point(p)))
    return out


def _in_cell(LineString, bx, a, c):
    """Arc-length ranges of wall a->c that lie inside the cell box."""
    part = LineString([a, c]).intersection(bx)
    full = LineString([a, c]); out = []
    for g in getattr(part, "geoms", [part]):
        if g.length < 6: continue
        u0, u1 = full.project(Point(g.coords[0])), full.project(Point(g.coords[-1]))
        out.append((min(u0, u1), max(u0, u1)))
    return out


def build(cell, m, lod):
    if lod > 0: return
    bx = sbox(*D.cells[cell]["bounds"])
    dep = next(x for x in D.buildings if x.id == DEPOT)
    r = rng(DEPOT, "depot")
    v0 = dep.zg - dep.z0
    # track portals on both ends of the depot shed
    for i, us in _crossings(dep, [0, 8]).items():
        w = _wall(dep, i)
        seen = []
        for u in sorted(us):
            if any(abs(u - s) < 5 for s in seen): continue
            seen.append(u)
            if PW / 2 + .5 < u < w.L - PW / 2 - .5: _portal(m, dep, i, u, v0, r)
    # gate rows on the two long walls
    for i in (1, 9):
        for u0, u1 in _in_cell(LineString, bx, dep.ring[i], dep.ring[(i + 1) % len(dep.ring)]):
            _gates(m, dep, i, u0, u1, v0, SP, GW, GH, r)
    # the repair shop from c13_32: its SW wall tip crosses into this cell
    shp = next(x for x in D.buildings if x.id == SHP)
    r2 = rng(SHP, "shop31")
    v0b = shp.zg - shp.z0
    for u0, u1 in _in_cell(LineString, bx, shp.ring[1], shp.ring[2]):
        _gates(m, shp, 1, u0, u1, v0b, SP2, GW2, GH2, r2)


def place(cell):
    bx = sbox(*D.cells[cell]["bounds"])
    dep = next(x for x in D.buildings if x.id == DEPOT)
    r = rng(DEPOT, "yard")
    cars = ["punto", "compact", "hatch", "logan", "saloon", "wagon", "vaz", "minivan", "ducato", "tucson"]
    others = [Polygon(x.ring) for x in D.buildings]

    def row(i, off, u_start, u_stop, step, flip):
        a, c = dep.ring[i], dep.ring[(i + 1) % len(dep.ring)]
        w = LineString([a, c]); d = (c[0] - a[0], c[1] - a[1]); L = math.hypot(*d)
        d = (d[0] / L, d[1] / L); n = (d[1], -d[0])
        if flip: n = (-n[0], -n[1])
        rot = math.degrees(math.atan2(d[1], d[0]))
        for u in range(u_start, u_stop, step):
            if r.random() < .35: continue
            p = w.interpolate(u); q = (p.x + n[0] * off, p.y + n[1] * off)
            if not bx.contains(Point(*q)) or RO.in_lane(q[0], q[1], 1.0): continue
            if any(o.buffer(.5).contains(Point(*q)) for o in others): continue
            yield "vehicles/" + r.choice(cars), q[0], q[1], ground(*q) + .06, rot + (180 if r.random() < .5 else 0), 1.0

    yield from row(1, 6.0, 12, 185, 13, False)     # NE wall, yard side
    yield from row(9, 5.0, 15, 150, 21, False)     # SW wall, few cars
    # a couple of containers in the yard, clear of the hall and the cars
    w = LineString([dep.ring[1], dep.ring[2]])
    d = (dep.ring[2][0] - dep.ring[1][0], dep.ring[2][1] - dep.ring[1][1]); L = math.hypot(*d)
    d = (d[0] / L, d[1] / L); n = (d[1], -d[0])
    for u, name in ((150, "container"), (162, "container_green")):
        p = w.interpolate(u); q = (p.x + n[0] * 11, p.y + n[1] * 11)
        if bx.contains(Point(*q)) and not any(o.buffer(1).contains(Point(*q)) for o in others) and not RO.in_lane(q[0], q[1], 1.0):
            yield "furniture/" + name, q[0], q[1], ground(*q) + .02, math.degrees(math.atan2(d[1], d[0])), 1.0