"""c24_17 - Дякон Игнатий / Славянска (center, Triaditsa):
- the long reflecting pool W of the Narodno Teatar "Ivan Vazov" (drawn by the
  ground module; the mapped building m2302021931 wrongly covers part of it -
  left alone, see review.json);
- the "Музикална детска площадка" in the NE park: chime posts, benches, bin;
- the Ministry of Defence courtyard: worn slab paving inside the mapped hole;
- the theatre square: planters, benches, bins, stone bollards, cafe tables
  by the СладоледЪ kiosk.
Only lod 0 carries geometry (the cell reads best up close; lod 1 sees mostly
roofs and tree crowns).
"""
import math
from shapely.geometry import Point, Polygon
from ks import D, ground, surfaces

STONE = "#c7c0b0"
STONE_D = "#a8a191"
HEDGE = "#4c6b45"
CHIME = ["#a63d32", "#b08a2e", "#31588c"]          # muted red / ochre / blue chime posts

PLAY_C = (3074.7, 1979.9)                          # playground centre
PLAY_R = 4.6


def _z(x, y, sur, paved=0.13, plain=0.02):
    """Height above the local ground: pavement classes get the kerb height."""
    p = Point(x, y)
    for k in ("pavement", "path_paved", "steps"):
        g = sur.get(k)
        if g is not None and g.contains(p):
            return ground(x, y) + paved
    return ground(x, y) + plain


def _planter(m, x, y, rot, sx=2.0, sy=0.7, h=0.55):
    """Concrete planter with a clipped hedge inside."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + h / 2), (sx, sy, h), rot=rot, color=STONE)
    m.box("hedge", (x, y, z + h + 0.28), (sx - 0.24, sy - 0.18, 0.62), rot=rot, color=HEDGE)


def _chime(m, x, y, i):
    """One 'musical playground' chime post: coloured pole with 4 steel bars."""
    z = ground(x, y)
    m.box("metal", (x, y, z + 0.62), (0.13, 0.13, 1.24), color=CHIME[i % 3])
    for k in range(4):
        L = 0.62 - 0.11 * k
        m.box("metal_dark", (x, y, z + 1.02 - 0.02 * k), (L, 0.075, 0.045), color="#8d9294")


def _mod_court(m):
    """Worn slab paving in the Ministry of Defence courtyard (the mapped hole
    in r2215225), kept well inside the walls."""
    for b in D.buildings:
        if b["id"] == "r2215225" and b.get("holes"):
            hole = Polygon(b["holes"][0])
            m.drape("paving_slab", hole.buffer(-1.8), 0.10, 2.0, "#b6b0a2")
            return


def build(cell, m, lod):
    if lod != 0:
        return
    # worn paving in the MoD courtyard
    _mod_court(m)
    # theatre square: a row of planters along the SW edge of the square
    for (px, py, rot) in ((3089.0, 1853.0, 22.0), (3087.5, 1851.5, 22.0), (3090.5, 1850.0, 22.0)):
        _planter(m, px, py, rot)
    # chime posts at the musical playground
    for i, a in enumerate((105.0, 215.0, 325.0)):
        _chime(m, PLAY_C[0] + PLAY_R * math.cos(math.radians(a)),
               PLAY_C[1] + PLAY_R * math.sin(math.radians(a)), i)
    # ice-cream kiosk: two small cafe tables on the pavement
    sur = surfaces(cell)
    for (tx, ty) in ((3012.6, 1980.5), (3010.0, 1981.8)):       # by the СладоледЪ kiosk
        z = _z(tx, ty, sur)
        m.revolve("metal", [(0.001, 0.0), (0.36, 0.02), (0.36, 0.05), (0.05, 0.06), (0.05, 0.72),
                            (0.34, 0.74), (0.34, 0.78)], (tx, ty, z), 10, "#9aa0a2")


def place(cell):
    sur = surfaces(cell)
    B = lambda x, y, rot: ("furniture/bench_iron", x, y, round(_z(x, y, sur), 2), rot, 1.0)
    T = lambda x, y: ("furniture/bin_steel", x, y, round(ground(x, y) + 0.02, 2), 0.0, 1.0)
    BL = lambda x, y: ("furniture/bollard_stone", x, y, round(ground(x, y) + 0.13, 2), 0.0, 1.0)
    # pool park: benches facing the water, the pool axis runs NW-SE
    yield B(3020.5, 1943.5, 205.0)
    yield B(3028.0, 1947.5, 215.0)
    yield B(3035.0, 1930.5, 35.0)
    yield ("furniture/info_board", 3024.0, 1908.0, round(ground(3024.0, 1908.0) + 0.13, 2), 130.0, 1.0)
    yield T(3022.0, 1941.0)
    # musical playground
    yield B(3071.0, 1973.6, 90.0)
    yield B(3079.6, 1984.6, 270.0)
    yield T(3075.0, 1972.8)
    # Ministry of Defence courtyard (inside the mapped hole)
    yield B(3131.0, 1930.0, 215.0)
    yield B(3143.0, 1927.0, 35.0)
    yield T(3135.0, 1933.0)
    yield T(3139.0, 1930.0)
    # theatre square: benches looking at the stage, bins, bollards at the drive
    yield B(3085.0, 1848.0, 115.0)
    yield B(3083.0, 1845.0, 115.0)
    yield B(3086.0, 1851.0, 115.0)
    yield T(3081.0, 1850.0)
    yield T(3088.0, 1846.0)
    yield BL(3084.0, 1847.0)
    yield BL(3090.0, 1849.0)