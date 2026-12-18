"""c07_10 (Lagera, ж.к. Лагера west): the courtyards between the long panel bars - worn
gravel desire lines through the yards, the paved plaza at the memorial, shopfront paving
at the two street-corner buildings (Сараево restaurant / Аванти), and two clotheslines
in the courtyards, the way people actually hang laundry between the bars."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c07_10"
BX = D.cells[CELL]["bounds"]
BOX = box(*BX)


def _lane():
    near = BOX.buffer(30)
    ls = [R.line(r).buffer(r["width"] / 2 + .2, cap_style=2) for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(ls) if ls else Point(1e9, 1e9)


def _path(m, pts, w, mat="gravel", dz=.05, lane=None):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    if lane is not None:
        g = g.difference(lane)
    if not g.is_empty:
        m.drape(mat, g.intersection(BOX), dz, step=2)


def _wire(m, p, q, za, zb, dz):
    """A taut clothes wire between two posts (posts stand on sloping ground, so the wire
    tilts): a pair of quads 3 cm apart so it reads from both sides."""
    L = math.dist(p, q)
    if L < .1:
        return
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = -uy, ux
    for s in (-.015, .015):
        ax, ay = p[0] + nx * s, p[1] + ny * s
        bx, by = q[0] + nx * s, q[1] + ny * s
        m.quad("metal_dark", (ax, ay, za + dz), (bx, by, zb + dz),
               (bx, by, zb + dz + .03), (ax, ay, za + dz + .03), "#4a4a48")


# hung laundry: (position along the line, width, drop, muted colour)
LAUNDRY = [(.22, .8, .75, "#e6e1d6"), (.48, .65, .6, "#9db0c2"), (.74, .9, .8, "#d9cfc0"),
           (.9, .5, .55, "#b06a5a")]


def _clothesline(m, a, b):
    """Two wooden posts, two wires between them and a few sheets of laundry -
    people hang laundry between the bars, it is part of the courtyard."""
    for (x, y) in (a, b):
        zg = float(ground(x, y))
        m.box("wood", (x, y, zg + .95), (.07, .07, 1.9), 0, "#8a7a62")
    za, zb = float(ground(*a)), float(ground(*b))
    _wire(m, a, b, za, zb, 1.85)
    _wire(m, a, b, za, zb, 1.45)
    for t, w, drop, col in LAUNDRY:
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.85
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        m.quad("fabric", (x - ux * w / 2, y - uy * w / 2, z), (x + ux * w / 2, y + uy * w / 2, z),
               (x + ux * w / 2, y + uy * w / 2, z - drop), (x - ux * w / 2, y - uy * w / 2, z - drop), col)


def build(cell, m, lod):
    if lod:
        return                                     # lod 1: nothing, the ground modules carry the distance view
    lane = _lane()
    hs = shapely.union_all([Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL]).buffer(.3)

    # ---- worn gravel desire lines through the yards (they cross service roads; the
    # lane clip leaves the paved crossings intact)
    _path(m, [(-246, 470), (-252, 458), (-258, 450), (-263, 443), (-266, 437)], 2.0, lane=lane)   # SE of бл. 1
    _path(m, [(-338, 447), (-348, 459), (-358, 470), (-366, 479)], 2.5, lane=lane)                # NW yard
    _path(m, [(-338, 504), (-334, 498), (-333, 492)], 2.0, lane=lane)                             # playground link

    # ---- memorial plaza: paving around the statue at (-249.1, 400.5), clipped by the
    # shop building that stands on part of it
    plaza = box(-256, 395, -241, 407).intersection(BOX).difference(hs).difference(lane)
    m.drape("paving", plaza, .07, step=2)

    # ---- shopfront paving along the two street-corner buildings
    for a, b, nx, ny in [((-230, 415), (-211, 430), .620, -.785),          # w312426174, ESE side
                         ((-274, 447), (-291, 434), -.608, .795)]:         # w167324188, NW side
        g = LineString([(a[0] + nx * 1.9, a[1] + ny * 1.9),
                        (b[0] + nx * 1.9, b[1] + ny * 1.9)]).buffer(1.3, cap_style=2)
        m.drape("paving", g.intersection(BOX).difference(lane), .06, step=2)

    # ---- clotheslines in the courtyards
    _clothesline(m, (-256.5, 443.5), (-249.5, 440.5))
    _clothesline(m, (-322, 496), (-317, 500))


def place(cell):
    lane = _lane()
    hs = shapely.union_all([Polygon(b["ring"]) for b in D.buildings if b["cell"] == CELL])

    def ok(x, y):
        return not lane.contains(Point(x, y)) and not hs.contains(Point(x, y))

    def put(name, x, y, rot, sc=1.0):
        if ok(x, y):
            yield name, x, y, float(ground(x, y)) + .05, rot, sc

    # ---- bollards at the two parking entrances by the restaurant corner
    yield from put("furniture/bollard_stone", -237.5, 419.0, 0)
    yield from put("furniture/bollard_stone", -242.2, 418.2, 0)

    # ---- shopfront: a bench and bins by the restaurant / Minimart corner
    yield from put("furniture/bench_iron_flat", -218.0, 420.0, 305)
    yield from put("furniture/bin_steel", -216.0, 426.0, 0)

    # ---- bin at the Аванти corner by w1320157117
    yield from put("furniture/bin_steel", -289.5, 435.5, 0)