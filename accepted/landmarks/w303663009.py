"""Резиденция на посланика на Кралство Нидерландия (Residence of the Ambassador
of the Kingdom of the Netherlands), ул. Оборище 31, София, Oborishte.

An elegant two-storey villa of the 1930s diplomatic quarter: warm cream plaster
over an ashlar plinth, tall white-framed windows, a hipped red-tile roof with
deep overhang and two chimneys, and a stately entrance on the garden side
(facing ул. Оборище, edge 4) with a two-column portico, hood and a wrought-iron
balcony above. The plan is a crooked 25 x 21 m block (area 398 m2) with a
service court cut into the north-west side (edges 0, 1, 3, 8 face the service
lane); the east wall (edge 5, party 0.65) belongs to the neighbour and stays
blank. No name sign - a residence does not advertise; only a small dark
nameplate beside the door.

Modelled heights: zg - z0 = 1.30 m (raised ground floor), two storeys of 3.1 m,
6.2 m to the eaves, ridge about 5 m above that.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window, facade
from parts.balconies import balcony
from parts.entrances import entrance
from parts.roofs import pitched_roof
from parts.clutter import downpipe

# ---- colours (muted)
WALL = "#e3d9c0"           # warm cream plaster, sun-faded
WALL2 = "#efe9d8"          # trim: window surrounds, cornice, portico
PLINTH = "#a29b8d"         # ashlar stone base
ROOF = "#96503c"           # dusty red tile
DOOR = "#4e5b49"           # muted green door
TRIM = "#f2eee2"

G = 1.30                   # zg - z0
ST = 3.10                  # storey height
BAY = 3.2
WW, WH, WS = 1.45, 2.10, 0.95      # window w, h, sill above floor level
MAIN_EDGE = 4              # south facade, the Оборище side, with the entrance
ENT_U = 8.44               # entrance position along edge 4 (from the data)
FACADES = {4, 6, 7}        # edges that get the full window treatment
COURT_EDGES = {0, 1, 3, 8, 9, 10, 11, 2}   # service court / notches: plain


def _walls(b):
    R = [tuple(p[:2]) for p in b.ring]
    for i in range(len(R)):
        yield i, Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)


# The plan is crooked with a deep service-court slot cut into the north-west
# side. A hip-roof envelope on the concave outline collapses, and even filling
# the slot leaves reflex corners where an eave plane dips through the walls, so
# the roof is built over the convex hull of the footprint: one clean hipped roof
# with the court reading as a covered passage between the wings.
class _RoofBase:
    """Minimal building shim: the filled outline for parts.roofs.pitched_roof."""

    def __init__(self, ring):
        self.ring = ring
        self.holes = []
        xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
        self.box = (max(xs) - min(xs), max(ys) - min(ys))
        self.area = 400.0
        self.id = "w303663009"


def _roof_ring(b):
    import shapely
    return [tuple(c) for c in shapely.Polygon(b.ring).convex_hull.exterior.coords][:-1]


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    color = P.get("wall_color") or WALL
    roof_color = P.get("roof_color") or ROOF

    if lod == 2:
        m.prism("flat", b.ring, z0, z1, [], top=True, color=color)
        return

    for i, w in _walls(b):
        L = w.L
        if L < 1.2 or i == 5:                  # tiny edge, or the neighbour's party wall
            m.wall("plaster", w, color=color)
            m.panel("stone", w, 0, 0, L, G + .8, .05, PLINTH)
            continue
        if i in FACADES:
            _main_wall(m, w, i, color, r, lod)
        else:
            _court_wall(m, w, color, r, lod)

    # ---- hipped tile roof over the whole crooked outline (court slot filled)
    pitched_roof(m, _RoofBase(_roof_ring(b)), z1, lod, r, "hipped", 28, .55, roof_color, 0, 2)


def _main_wall(m, w, i, color, r, lod):
    """Street facade: regular window grid, plinth, cornice, downpipes."""
    L, H = w.L, w.H
    n = max(1, round(L / BAY))
    s = L / n
    door_bay = ()
    skip = None
    if i == MAIN_EDGE:
        k = int(ENT_U / s)
        door_bay = (min(max(k, 0), n - 1),)
        # the balcony bay above the door keeps its window (French doors)
    facade(m, w, lod, r, "plaster", color, 2, n, ST, G,
           ww=WW, wh=WH, sillh=WS, style="white", skip=skip, door_bays=door_bay)
    # plinth, string course between floors, cornice under the eaves
    m.panel("stone", w, 0, 0, L, G + .8, .05, PLINTH)
    m.block("plaster", w, 0, G + ST - .10, L, .14, 0, .06, WALL2)
    m.block("plaster", w, 0, H - .42, L, .42, 0, .10, WALL2)
    if lod == 0:
        for ue in (.35, L - .35):
            downpipe(m, w, ue, G + .1, H - .42, lod)
    if i == MAIN_EDGE:
        _entrance(m, w, color, r, lod)


def _court_wall(m, w, color, r, lod):
    """Service-court wall: plain plaster, one small window per floor, no trim."""
    L, H = w.L, w.H
    if L < 2.4:
        return
    n = max(1, round(L / 4.2))
    s = L / n
    openings = []
    for f in range(2):
        vv = G + f * ST + 1.15
        for k in range(n):
            openings.append(Opening(k * s + (s - 1.0) / 2, vv, 1.0, 1.5, .14))
    m.wall("plaster", w, openings, color=color)
    if lod < 2:
        for o in openings:
            window(m, w, o.u, o.v, o.w, o.h, lod, "white", r, sill=True, depth=.10)
    m.panel("stone", w, 0, 0, L, G + .5, .04, PLINTH)


def _entrance(m, w, color, r, lod):
    """Portico with two round plaster columns, entablature, the door and the balcony."""
    u, g = ENT_U, G
    # ---- door unit (parts.entrances, house style: wooden leaf, hood, steps)
    if lod < 2:
        entrance(m, w, u, g, lod, "house", r)
    # ---- stone hood slab over the door: covers the part's tile hood, whose
    # maroon tone clashes with the cream walls and white trim (the real
    # diplomatic entrances here are pale stone)
    if lod == 0:
        ang = math.degrees(math.atan2(w.d[1], w.d[0]))
        c = w.at(u, g + 2.48, .45)          # world centre: wall-local v, n out
        m.box("stone", (c[0], c[1], c[2]), (1.9, .92, .48), ang, "#c9c2b1")
    # ---- stone surround around the door
    if lod == 0:
        for sx in (-1, 1):
            m.block("stone", w, u + sx * 1.15 - (.14 if sx > 0 else 0), g - .02, .14, 2.75,
                    0, .12, WALL2)
        m.block("stone", w, u - 1.29, g + 2.6, 2.58, .18, 0, .12, WALL2)
    # ---- portico: two round columns on plinths + entablature
    chh, ncol = 3.0, 1.18                  # column axis stands out at n = ncol
    for sx in (-1, 1):
        uc = u + sx * 1.35
        m.block("plaster", w, uc - .26, g - .02, .52, .34, ncol - .28, ncol + .28, TRIM)   # plinth
        m.tube("plaster", [w.at(uc, g + .30, ncol), w.at(uc, g + chh - .12, ncol)], .17, 9, TRIM)
        m.block("plaster", w, uc - .25, g + chh - .14, .50, .26, ncol - .27, ncol + .27, TRIM)  # capital
    m.block("plaster", w, u - 1.75, g + chh + .10, 3.5, .28, 0, ncol + .42, TRIM)
    m.block("plaster", w, u - 1.6, g + chh + .38, 3.2, .12, 0, ncol + .28, WALL2)
    # ---- wrought-iron balcony above the door, as wide as the portico
    if lod < 2:
        balcony(m, w, u - 1.2, g + ST, 2.4, depth=.95, lod=lod, kind="open",
                rail="metal", r=r)
    # ---- small dark nameplate beside the door
    if lod < 2:
        m.panel("flat", w, u + 1.75, g + 1.35, .5, .34, .05, "#3a3f45")