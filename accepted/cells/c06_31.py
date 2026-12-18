"""c06_31 - the big logistics yard: concrete apron along the tilted west wall of
the huge hall (w166920067), gravel working pads around the workshop row,
service clutter (containers, bins, parked vans)."""
import math
from shapely.geometry import LineString, box as SBox
from ks import D, Mesh, ground, rng
from ks import roads as RO

BOX = D.cells["c06_31"]["bounds"]

# the hall's west wall runs (-523.1, 4615.1) -> (-493.2, 4732.5); the apron
# follows it, offset ~5 m to the west (into the service yard)
_W0 = (-523.1, 4615.1)
_W1 = (-493.2, 4732.5)
_dx, _dy = _W1[0] - _W0[0], _W1[1] - _W0[1]
_L = math.hypot(_dx, _dy)
_ux, _uy = _dx / _L, _dy / _L                 # along the wall (north)
_px, _py = -_uy, _ux                          # perpendicular, west
WA = (_W0[0] + _px * 5, _W0[1] + _py * 5)     # apron centre line
WB = (_W1[0] + _px * 5, _W1[1] + _py * 5)
WALL_ANG = math.degrees(math.atan2(_uy, _ux)) - 90


def _along(t, off=0.0):
    """Point t in 0..1 along the apron, off metres towards the road (west)."""
    x = WA[0] + t * (WB[0] - WA[0]) + _px * off
    y = WA[1] + t * (WB[1] - WA[1]) + _py * off
    return x, y


def _strip(m, pts, w, mat, dz, color=None, step=4.0):
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, step, color=color)


def _pad(m, x0, y0, x1, y1, dz, mat, color=None, step=4.0):
    m.drape(mat, SBox(x0, y0, x1, y1), dz, step, color=color)


def build(cell, m, lod):
    r = rng(cell, "c06_31")
    step = 4.0 if lod == 0 else 8.0

    # -- apron along the hall's west wall
    _strip(m, [WA, WB], 5.0, "concrete", 0.04, step=step)
    # painted loading bays across the apron
    for i in range(6):
        p0 = _along(0.10 + i * 0.15, 1.0); p1 = _along(0.10 + i * 0.15, 2.4)
        _strip(m, [p0, p1], 0.15, "marking", 0.07, step=step)

    # -- gravel working pads around the workshop row (x -554..-530, y 4661..4740).
    # the mapped ground pads here sit above 3 cm, so the gravel goes at 0.12
    _strip(m, [(-532.0, 4694.0), (-525.0, 4719.0)], 5.0, "gravel", 0.12, step=step)   # east yard
    _strip(m, [(-556.0, 4670.0), (-556.0, 4735.0)], 4.0, "gravel", 0.12, step=step)   # west yard
    _strip(m, [(-548.0, 4742.0), (-536.0, 4742.0)], 4.0, "gravel", 0.12, step=step)   # north end

    if lod == 0:
        # wheel stops at the hall apron and by the workshop doors
        for t in (0.2, 0.45, 0.7):
            x, y = _along(t, 1.8)
            m.box("concrete", (x, y, ground(x, y) + 0.075), (1.6, 0.3, 0.15), rot=WALL_ANG, color="#a8a49a")
        for x in (-553.0, -547.0, -541.0):
            m.box("concrete", (x, 4696.0, ground(x, 4696.0) + 0.075), (1.6, 0.3, 0.15), color="#a8a49a")
        # a few oil-stained patches on the apron
        for _ in range(5):
            x, y = _along(r.uniform(0.1, 0.9), r.uniform(-1.5, 0.0))   # clear of the bays at off >= 1.0
            _pad(m, x - 0.8, y - 0.5, x + 0.8, y + 0.5, 0.07, "flat", color="#6b675f", step=2.0)


def place(cell):
    r = rng(cell, "c06_31p")
    z = lambda x, y: ground(x, y) + 0.02
    # east yard of the workshop row: containers, bins
    yield "furniture/container", -531.5, 4692.0, z(-531.5, 4692.0), 8, 1.0
    yield "furniture/container_green", -529.0, 4700.0, z(-529.0, 4700.0), 5, 1.0
    yield "furniture/bin_steel", -527.5, 4706.0, z(-527.5, 4706.0), 0, 1.0
    yield "furniture/bin_steel", -553.5, 4666.0, z(-553.5, 4666.0), 0, 1.0
    yield "furniture/container", -556.5, 4723.0, z(-556.5, 4723.0), 90, 1.0
    # vans and cars working the yards
    yield "vehicles/ducato", -531.0, 4712.0, ground(-531.0, 4712.0), 355, 1.0
    yield "vehicles/minivan", -533.0, 4705.0, ground(-533.0, 4705.0), 350, 1.0
    yield "vehicles/punto", -553.0, 4741.0, ground(-553.0, 4741.0), 5, 1.0
    x, y = _along(0.55, 0.5)
    yield "vehicles/wagon", x, y, ground(x, y), WALL_ANG, 1.0
    x, y = _along(0.72, 0.5)
    yield "vehicles/compact", x, y, ground(x, y), WALL_ANG + 2, 1.0