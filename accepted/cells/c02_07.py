"""c02_07 - sports grounds of Slavia (SW): the floodlight mast the map marks with a
point, worn desire-lines from the service road to the two halls, a few benches on
the pitch touchline and a bike rack by the gym. Everything else (courts, goals,
trees, street lamps, the lift gate) is already built by the shared modules."""
import math
from shapely.geometry import Point
from ks import D, ground, rng

# ---- sizes in metres ----
MAST_H = 12.0          # floodlight mast, m above ground
MAST_R0, MAST_R1 = .16, .09   # pole radius bottom / top
ARM_LEN = 2.4          # cross arm under the heads
HEAD_W, HEAD_H, HEAD_D = .44, .30, .18   # floodlight head box
PATH_W = 1.2           # worn path width


def _mast(m, x, y, r):
    """Tubular floodlight mast with a cross arm and four heads tilted at the field."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .18), (.8, .8, .55), color="#a8a49a")
    m.tube("metal", [(x, y, z), (x, y, z + MAST_H)], [MAST_R0, MAST_R1], sides=8,
           color="#90969a", caps=False)
    top = z + MAST_H - .1
    m.tube("metal_dark", [(x - ARM_LEN / 2, y, top), (x + ARM_LEN / 2, y, top)], .05,
           sides=6, color="#6d7276")
    for dx in (-.9, -.3, .3, .9):
        m.box("metal_dark", (x + dx, y, top - .32), (HEAD_W, HEAD_D, HEAD_H),
              color="#585d61")
    # stay cable down to a anchor block
    ax, ay = x + 1.6, y + 1.1
    az = float(ground(ax, ay))
    m.box("concrete", (ax, ay, az + .1), (.4, .4, .3), color="#a09c92")
    m.tube("metal_dark", [(x, y, top - .8), (ax, ay, az + .2)], .015, sides=4,
           color="#5a5e62", caps=False)


def _path(m, pts, w=PATH_W, tint="#d8d2c6"):
    """A worn dirt desire-line following the terrain."""
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .02, color=tint)


def build(cell, m, lod):
    r = rng(cell, "details")
    # floodlight mast (mapped point, no module owns it)
    for p in D.points.get("mast", ()):
        if p["cell"] == cell:
            _mast(m, p["x"], p["y"], r)
    if lod:
        return
    # desire-lines: service road -> gym entrance, and past the small house m4
    _path(m, [(-1372, -129), (-1366, -122), (-1361, -117), (-1359, -114.5)])
    _path(m, [(-1261, -44), (-1266, -47), (-1271, -51)], w=1.0)
    # a second, narrower trodden line beside the first one
    _path(m, [(-1370, -128), (-1364, -121), (-1360, -116)], w=.6, tint="#e2ddd2")


def place(cell):
    from ks import ground as g
    # benches on the pitch touchline (facing the field), wood with backrest
    for x, y, rot in [(-1307, -63, 300), (-1302, -69, 295), (-1297, -75, 290)]:
        yield "furniture/bench", x, y, float(g(x, y)) + .06, rot, .95 + .1 * ((x * 7 + y) % 3) / 3
    # bins and bikes by the gym door
    yield "furniture/bin_steel", -1355.5, -114.5, float(g(-1355.5, -114.5)) + .02, 200, 1.0
    yield "furniture/bike_rack", -1362, -114, float(g(-1362, -114)) + .02, 90, 1.0