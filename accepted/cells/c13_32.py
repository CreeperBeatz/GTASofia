"""c13_32: the Nadezhda railway repair shed (w106487469, 265 x 45 m) with the Bedek-street
houses behind it. The hall archetype gives the shell; here we add what a real depot shop needs:
track portals on the north-west end (five yard tracks enter there) and rows of section gates
with concrete frames along both long walls, on the part of the walls inside this cell.
A few workers' cars park along the south-west wall."""
import math
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import Wall
from ks.data import D, ground, rng
from ks import roads as RO

SHP = "w106487469"                 # the repair-shop shed
DOOR = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72"]
FRM = "#a5a199"                    # concrete frames, same family as the hall's sills
SP = 9.0                           # gate rhythm along the wall, m
GW, GH = 4.2, 4.6                  # gate width / height
PW, PH = 4.4, 5.2                  # track portal width / height


def _wall(b, i):
    r = b.ring
    return Wall(r[i], r[(i + 1) % len(r)], b.z0, b.z1)


def _gates(m, b, i, lo, hi, v0, r):
    """Section gates on wall i between arc-length lo..hi, anchored at 4.5 + k*SP from the ring start."""
    w = _wall(b, i)
    k0 = int(math.ceil((lo - 4.5 + GW / 2) / SP)); k1 = int(math.floor((hi - 4.5 - GW / 2) / SP))
    for k in range(k0, k1 + 1):
        u = 4.5 + k * SP
        if u - GW / 2 < lo + .3 or u + GW / 2 > hi - .3: continue
        col = r.choice(DOOR); half = (GW - .08) / 2
        m.panel("metal", w, u - GW / 2, v0, half, GH, .05, col)
        m.panel("metal", w, u + .04, v0, half, GH, .05, col)
        m.block("concrete", w, u - GW / 2 - .3, v0, .3, GH + .35, .02, .16, FRM)
        m.block("concrete", w, u + GW / 2, v0, .3, GH + .35, .02, .16, FRM)
        m.block("concrete", w, u - GW / 2 - .3, v0 + GH + .05, GW + .6, .3, .02, .16, FRM)


def _portal(m, b, i, u, v0, r):
    """A dark track portal with concrete jambs, lintel and a roller housing on top."""
    w = _wall(b, i)
    m.panel("metal_dark", w, u - PW / 2, v0, PW, PH, .04, "#363a3d")
    for k in range(4):
        m.panel("metal", w, u - PW / 2 + .1, v0 + .7 + k * 1.15, PW - .2, .1, .07, "#43474a")
    m.block("concrete", w, u - PW / 2 - .35, v0, .35, PH + .4, .02, .2, FRM)
    m.block("concrete", w, u + PW / 2, v0, .35, PH + .4, .02, .2, FRM)
    m.block("concrete", w, u - PW / 2 - .35, v0 + PH, PW + .7, .4, .02, .2, FRM)
    m.block("metal", w, u - PW / 2 - .2, v0 + PH + .45, PW + .4, .55, .02, .34, "#8e8b83")


def _crossings(b, edges):
    """{edge index: [u along the edge]} where yard tracks meet the outline."""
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


def build(cell, m, lod):
    if lod > 0: return
    b = next(x for x in D.buildings if x.id == SHP)
    r = rng(SHP, "shop")
    bx = sbox(*D.cells[cell]["bounds"])
    v0 = b.zg - b.z0
    # track portals on the NW end wall (edge 0); the SE end lies in the next cell over
    for u in sorted(_crossings(b, [0]).get(0, [])):
        if PW / 2 + .5 < u < _wall(b, 0).L - PW / 2 - .5: _portal(m, b, 0, u, v0, r)
    # gate rows on the two long walls, only where the wall is inside this cell
    for i in (1, 3):
        a, c = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        part = LineString([a, c]).intersection(bx)
        for g in getattr(part, "geoms", [part]):
            if g.length < 8: continue
            u0, u1 = LineString([a, c]).project(Point(g.coords[0])), LineString([a, c]).project(Point(g.coords[-1]))
            if u0 > u1: u0, u1 = u1, u0
            _gates(m, b, i, u0, u1, v0, r)


def place(cell):
    b = next(x for x in D.buildings if x.id == SHP)
    r = rng(SHP, "cars")
    bx = sbox(*D.cells[cell]["bounds"])
    w = LineString([b.ring[1], b.ring[2]])          # SW long wall
    d = (b.ring[2][0] - b.ring[1][0], b.ring[2][1] - b.ring[1][1])
    L = math.hypot(*d); d = (d[0] / L, d[1] / L); n = (d[1], -d[0])   # outward (SW)
    rot = math.degrees(math.atan2(d[1], d[0]))
    cars = ["punto", "compact", "hatch", "logan", "saloon", "wagon", "vaz", "minivan", "ducato", "tucson"]
    others = [Polygon(x.ring) for x in D.buildings]
    for u in range(10, 165, 12):
        if r.random() < .4: continue
        p = w.interpolate(u); q = (p.x + n[0] * 5.5, p.y + n[1] * 5.5)
        if not bx.contains(Point(*q)) or RO.in_lane(q[0], q[1], 1.0): continue
        if any(o.buffer(.5).contains(Point(*q)) for o in others): continue
        yield "vehicles/" + r.choice(cars), q[0], q[1], ground(*q) + .06, rot + (180 if r.random() < .5 else 0), 1.0