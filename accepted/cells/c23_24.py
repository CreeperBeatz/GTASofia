"""c23_24 - Krasno Selo east: the Клокотница tram depot, the Veslets old quarter and
the Козлодуй market row.

Hand details on top of the shared modules:
  - two clotheslines with sun-faded shirts in the garden beside the old 1-floor house
    (west of the 7-floor panel on Veslets);
  - street furniture for the market row: bins, a bench, bollards at the kerb, a postbox.

Standalone: nothing is imported from other gen/cells files."""
import math
from shapely.geometry import Point, Polygon

from ks.data import ground, rng, surfaces
from ks import roads as R

# --- clotheslines in the garden of the old 1-floor house (w385179407, Цветан Минков area)
LINES = [((2928.0, 3233.5), (2941.5, 3233.8)),
         ((2928.5, 3239.0), (2941.0, 3239.4))]

# --- market row on Козлодуй (south side of the street, in front of the shops)
BINS = [(2945.5, 3252.3), (2979.5, 3256.6)]
BENCHES = [(2948.6, 3252.7, -90.0)]         # x, y, rot (facing the street)
BOLLARDS = [(2944.5, 3251.0), (2948.0, 3251.2), (2951.5, 3251.4)]
POSTBOX = (2963.0, 3221.5)

PAVED = ("pavement", "path_paved", "steps")
SOFT = ("grass", "yard", "wood", "flowerbed", "bare", "industrial")


def _cls(S, x, y):
    p = Point(x, y)
    for k, g in S.items():
        try:
            if g.contains(p): return k
        except Exception:
            pass
    return "ground"


def _z(S, x, y):
    c = _cls(S, x, y)
    return float(ground(x, y)) + (.13 if c in PAVED else .05 if c in SOFT else .0)


def _spot(S, x, y):
    """True where a prop may stand: out of the traffic lanes, off the building footprints."""
    if R.in_lane(x, y, .3):
        return False
    for b in _BLD:
        if b.contains(Point(x, y)):
            return False
    return _cls(S, x, y) not in ("carriageway", "tram_bed", "building", "water")


_BLD = []


def _buildings():
    global _BLD
    if not _BLD:
        from ks.data import D
        _BLD = [Polygon(b["ring"]) for b in D.buildings]


# ---------------------------------------------------------------- pieces
def _clothesline(m, a, b, lod, r):
    za, zb = float(ground(*a)), float(ground(*b))
    for (px, py), pz in ((a, za), (b, zb)):
        m.tube("wood", [(px, py, pz - .05), (px, py, pz + 2.05)], .045, 5, "#8a7a66")
    if lod > 0: return
    for h, sag in ((1.92, .13), (1.42, .1)):
        pts = []
        for t in (0., .25, .5, .75, 1.):
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                        za + (zb - za) * t + h - sag * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, .02, 4, "#4c5054")
    # two shirts on the upper wire, tops exactly at the wire, sun-faded cloth
    ux, uy = (b[0] - a[0]), (b[1] - a[1]); n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
    for t, col, wd, drop in ((.3, "#ccd3d6", .42, .62), (.62, "#d9cebc", .38, .55)):
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        zt = za + (zb - za) * t + 1.92 - .13 * math.sin(math.pi * t)
        m.quad("fabric", (x - ux * wd / 2, y - uy * wd / 2, zt), (x + ux * wd / 2, y + uy * wd / 2, zt),
               (x + ux * wd / 2 + ux * .06, y + uy * wd / 2 + uy * .06, zt - drop),
               (x - ux * wd / 2 + ux * .06, y - uy * wd / 2 + uy * .06, zt - drop), col)


# ---------------------------------------------------------------- module entry
def build(cell, m, lod):
    if lod > 1: return
    S = surfaces(cell)
    r = rng(cell, "details")
    _buildings()
    # garden clotheslines
    for a, b in LINES:
        if all(_spot(S, x, y) for (x, y) in (a, b)):
            _clothesline(m, a, b, lod, r)


def place(cell):
    S = surfaces(cell)
    _buildings()
    for x, y in BINS:
        if _spot(S, x, y): yield "furniture/bin_steel", x, y, _z(S, x, y), 0., 1.
    for x, y, rot in BENCHES:
        if _spot(S, x, y): yield "furniture/bench_iron", x, y, _z(S, x, y), rot, 1.
    for x, y in BOLLARDS:
        if not R.in_lane(x, y, .1): yield "furniture/bollard", x, y, _z(S, x, y), 0., 1.
    x, y = POSTBOX
    if _spot(S, x, y): yield "furniture/postbox", x, y, _z(S, x, y), 180., 1.