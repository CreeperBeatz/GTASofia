"""Cell c41_-23 (Sofia Park centre): the cafe deck with tables, parasols and
planters on the Richhill south-east facade, the free-standing billboard by
the north road, two ATM kiosks, and the small street furniture the data does
not map: bench / bin by the business centres, bins and containers by the
Decathlon service yard, benches at the tennis courts, bollards at the
XS Tower entrance.  The terrace row already has pavement and garden fences
from the shared ground / barriers modules, so nothing is laid along it."""
import math
import shapely
from ks import ground, rng

try:
    from signs import sign_uv
except Exception:                                       # sign atlas optional
    sign_uv = None

DECK_Z = 0.22       # wooden cafe deck above the terrain

# cafe deck on the Richhill south-east facade: wall line, dir, outward normal
DECK_P0 = (6520.1, -6139.6)
DECK_D = (0.847, -0.523)
DECK_N = (-0.52, -0.86)
DECK_U0, DECK_U1 = 1.0, 11.0
DECK_V0, DECK_V1 = 0.3, 6.0

BILLBOARD = (6497.3, -6046.3)
BB_W, BB_H = 6.4, 1.7                # panel, matches the 4:1 sign atlas cell
BB_Z = 4.5                           # panel centre above ground

# the mapped ATM points sit inside the building walls; stand the kiosks just
# clear of them: service yard by the office block, west face of the XS Tower
ATMS = [(6448.5, -6060.0), (6520.5, -6191.6)]

# ---------------------------------------------------------------- pieces
def _dp(u, v):
    """Deck-local (along the wall, out from the wall) to world."""
    return (DECK_P0[0] + DECK_D[0] * u + DECK_N[0] * v,
            DECK_P0[1] + DECK_D[1] * u + DECK_N[1] * v)


def _table_set(m, x, y, r, parasol):
    """Round cafe table, four chairs, and an optional parasol."""
    g = ground(x, y)
    m.tube("metal_dark", [(x, y, g), (x, y, g + 0.72)], 0.045, 6, "#6e675e")
    m.revolve("plastic", [(0.0, 0.72), (0.45, 0.72), (0.45, 0.77), (0.0, 0.77)],
              (x, y, g), 12, "#c9c4b8")
    for k in range(4):
        a = math.radians(45 + 90 * k + r.uniform(-8, 8))
        cx, cy = x + 0.75 * math.cos(a), y + 0.75 * math.sin(a)
        m.box("plastic", (cx, cy, g + 0.44), (0.42, 0.42, 0.05), math.degrees(a), "#a8a294")
        m.box("plastic", (cx + 0.20 * math.cos(a), cy + 0.20 * math.sin(a), g + 0.62),
              (0.05, 0.42, 0.36), math.degrees(a), "#a8a294")
    if parasol:
        m.tube("metal_dark", [(x, y, g), (x, y, g + 2.3)], 0.03, 6, "#6e675e")
        m.revolve("fabric", [(0.0, 2.30), (1.30, 1.80), (0.0, 1.80)],
                  (x, y, g), 8, "#7e5a48")


def _deck(m, r):
    ring = [_dp(DECK_U0, DECK_V0), _dp(DECK_U1, DECK_V0),
            _dp(DECK_U1, DECK_V1), _dp(DECK_U0, DECK_V1)]
    m.drape("wood", shapely.Polygon(ring), DECK_Z, 2, "#a8977c")
    x, y = _dp(3.5, 3.0)
    _table_set(m, x, y, r, True)
    x, y = _dp(8.0, 3.0)
    _table_set(m, x, y, r, False)
    for u in (1.6, 10.4):                                # planters at the deck ends
        x, y = _dp(u, 5.2)
        gz = ground(x, y)
        m.box("wood", (x, y, gz + 0.25), (0.7, 0.7, 0.5), 0, "#8d7d64")
        m.box("leaf", (x, y, gz + 0.62), (0.6, 0.6, 0.35), 0, "#5d7a4a")


def _billboard(m, r):
    x, y = BILLBOARD
    g = ground(x, y)
    for dx in (-2.6, 2.6):
        m.tube("metal_dark", [(x + dx, y, g - 0.1), (x + dx, y, g + BB_Z)], 0.10, 8, "#5c564d")
    m.box("metal_dark", (x, y, g + BB_Z), (BB_W + 0.16, 0.16, BB_H + 0.16), 0, "#5c564d")
    if sign_uv is not None:
        uv = sign_uv("shop=bakery")
        for sy in (-0.10, 0.10):                         # ad on both faces, 2 cm off the frame
            w2, h2 = BB_W / 2 - 0.06, BB_H / 2 - 0.06
            lo, hi = g + BB_Z - h2, g + BB_Z + h2
            if sy < 0:                                   # south face: winding gives -y normal
                m.quad("sign", (x - w2, y + sy, lo), (x + w2, y + sy, lo),
                       (x + w2, y + sy, hi), (x - w2, y + sy, hi), uv=uv)
            else:                                        # north face: reverse the winding
                m.quad("sign", (x + w2, y + sy, lo), (x - w2, y + sy, lo),
                       (x - w2, y + sy, hi), (x + w2, y + sy, hi), uv=uv)


def _atm(m, x, y):
    g = ground(x, y)
    m.box("metal", (x, y, g + 0.75), (0.9, 0.65, 1.5), 0, "#5a6169")
    m.box("metal_dark", (x, y, g + 1.56), (1.05, 0.85, 0.10), 0, "#4a5058")
    m.quad("glass", (x - 0.28, y - 0.335, g + 0.95), (x + 0.28, y - 0.335, g + 0.95),
           (x + 0.28, y - 0.335, g + 1.25), (x - 0.28, y - 0.335, g + 1.25), "#20262c")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "street")
    fine = lod == 0
    if fine:
        _deck(m, r)
        _billboard(m, r)
        for x, y in ATMS:
            _atm(m, x, y)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    out = []
    for i in range(5):                                   # bollards, XS Tower entrance
        out.append(("furniture/bollard", 6526.1 + 4.0 * i, -6167.7 - 0.1 * i, 0))
    out += [
        ("furniture/bike_rack", 6547.0, -6185.0, 0),     # XS Tower side
        ("furniture/bike_rack", 6548.0, -6175.0, 0),
        ("furniture/bench", 6566.0, -6064.0, 90),        # Site Ground entrance
        ("furniture/bench", 6550.0, -6058.0, 60),
        ("furniture/bin_steel", 6563.0, -6062.5, 0),
        ("furniture/bench_iron", 6569.1, -6136.0, 0),    # Richhill east side
        ("furniture/bench_iron", 6570.3, -6110.5, 0),
        ("furniture/bin_steel", 6569.7, -6123.0, 0),
        ("furniture/bench_iron", 6472.0, -6055.0, 90),   # tennis courts
        ("furniture/bench_iron", 6485.0, -6055.0, 90),
        ("furniture/container", 6435.0, -6058.0, 90),    # Decathlon service yard
        ("furniture/container_green", 6432.0, -6058.5, 90),
        ("furniture/cabinet", 6450.0, -6060.0, 0),
        ("furniture/cabinet_s", 6430.0, -6057.0, 0),
        ("furniture/cabinet_s", 6428.0, -6060.0, 0),
        ("furniture/cabinet_s", 6455.0, -6058.0, 0),
    ]
    for n, x, y, rot in out:
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()