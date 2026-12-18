"""c-7_19: the village end of the dirt street (Ovcha kupel NW fringe).
Garage co-op, two warehouses, a restaurant with a street yard, scattered houses.
What the cell files add on top of the map data: worn dirt paths road->doors,
low plot fences with gate gaps, clotheslines, and the small street furniture
the data has no points for (lamps, benches, bins, a couple of parked cars)."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

_DZ = .06          # height of the yard/grass surfaces everything stands on

# ------------------------------------------------------------------ helpers (cell files stand alone)
def _path(m, pts, w=1.5, mat="soil", dz=.09, step=2, color=None):
    """Worn path: a dirt drape draped on the terrain, slightly above yard/grass."""
    m.drape(mat, LineString(pts).buffer(w / 2, join_style=1, cap_style=1), dz, step, color)

def _fence(m, pts, h=1.3, color="#8a7358", rail="wood", post="wood"):
    """Low rural fence: posts every ~2.3 m + two rails. End posts a bit taller (gate posts).
    Split the polyline yourself where a gate goes."""
    pts = [tuple(map(float, p)) for p in pts]
    sp = []
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(L / 2.3))
        sp += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    sp.append(tuple(pts[-1]))
    for k, (x, y) in enumerate(sp):
        z = ground(x, y) + _DZ
        hh = h + (.28 if k in (0, len(sp) - 1) else 0)
        m.box(post, (x, y, z + hh / 2), (.09, .09, hh), color=color)
    for lv in (.42 * h, .80 * h):
        m.tube(rail, [(x, y, ground(x, y) + _DZ + lv) for x, y in sp], .03, 4, color)

def _clothesline(m, a, b, h=1.75, sag=.10):
    za = ground(*a) + _DZ + h; zb = ground(*b) + _DZ + h
    for p in (a, b):
        m.box("wood", (p[0], p[1], ground(*p) + _DZ + h / 2), (.07, .07, h), color="#7d6146")
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    m.tube("pvc", [(a[0], a[1], za), (mid[0], mid[1], (za + zb) / 2 - sag), (b[0], b[1], zb)], .012, 4)

# ------------------------------------------------------------------ the street and its plots
# dirt residential street: (-3029.9,2117) -> (-2994.3,2345), w 6. Everything below is
# placed west of it unless noted; lane edge stays ~3 m off the centre line.

PATHS = [
    # road end (cul-de-sac by the big house) -> through the gate to its door
    ([(-2999.0, 2343.6), (-3000.2, 2350.0), (-3004.2, 2356.4)], 1.5),
    # street -> restaurant street-yard / terrace
    ([(-3013.6, 2296.0), (-3017.8, 2296.0)], 1.6),
    # street -> around the garage plot (gate gap in its north fence) -> warehouse door
    ([(-3025.5, 2239.8), (-3028.0, 2242.0), (-3028.5, 2248.0), (-3027.0, 2254.0), (-3025.8, 2256.8)], 1.5),
    # street -> small house across (m1698722239, east of the street)
    ([(-3025.4, 2239.5), (-3020.0, 2240.2), (-3012.8, 2240.8)], 1.4),
    # service-road junction -> little house w423229901
    ([(-3023.0, 2220.5), (-3016.0, 2216.0), (-3012.5, 2209.0)], 1.4),
]

FENCES = [
    # garage co-op: pale concrete posts, open towards the street (south),
    # gate gap at the east end where the yard path comes in
    ([(-3031.9, 2231.2), (-3031.9, 2239.6), (-3026.8, 2239.6)], 1.5, "#b6b0a2", "metal_dark", "concrete"),
    # warehouse w423020669 plot, gate gap on the west for the yard
    ([(-3030.6, 2256.2), (-3030.6, 2262.0)], 1.7, "#8a7358", "wood", "wood"),
    ([(-3030.6, 2265.0), (-3030.6, 2272.6), (-3021.0, 2272.6)], 1.7, "#8a7358", "wood", "wood"),
    # industrial shed w423020675: west + north, gate gap west
    ([(-3034.2, 2273.0), (-3034.2, 2279.5)], 1.8, "#7d6a52", "wood", "wood"),
    ([(-3034.2, 2282.5), (-3034.2, 2288.6), (-3016.2, 2288.6)], 1.8, "#7d6a52", "wood", "wood"),
    # restaurant yard south edge, gate gap at x -3017.3
    ([(-3029.4, 2290.6), (-3018.2, 2290.6)], 1.2, "#93795c", "wood", "wood"),
    ([(-3016.4, 2290.6), (-3015.2, 2290.6)], 1.2, "#93795c", "wood", "wood"),
    # big house w423020656 front yard, gate gap at the path (x -3004.2);
    # stops before the cell edge - the neighbour's house stands east of it
    ([(-3015.6, 2356.6), (-3005.4, 2356.6)], 1.4, "#8f7859", "wood", "wood"),
    ([(-3003.0, 2356.6), (-2998.2, 2356.6)], 1.4, "#8f7859", "wood", "wood"),
]

LINES = [((-3030.6, 2248.6), (-3026.6, 2249.2)),      # garage plot
         ((-3025.0, 2289.3), (-3021.0, 2289.3)),      # strip behind the restaurant
         ((-3012.5, 2353.4), (-3008.0, 2354.0))]      # big house front yard

def build(cell, m, lod):
    r = rng(cell, "village")
    for pts, w in PATHS:
        _path(m, pts, w=w, color=None if lod else r.choice([None, None, "#d8cdb8"]))
    if lod == 0:
        for pts, h, col, rail, post in FENCES:
            _fence(m, pts, h, col, rail, post)
        for a, b in LINES:
            _clothesline(m, a, b, h=1.6 + .3 * r.random())

def place(cell):
    g = lambda x, y: ground(x, y) + _DZ
    # street lamps: the data has none, a dirt street this long still gets lit
    yield "lights/lamp_conc", -3026.9, 2245.0, g(-3026.9, 2245.0), 0.0, 1.0
    yield "lights/lamp_conc", -3015.9, 2289.9, g(-3015.9, 2289.9), 0.0, 1.0
    yield "lights/lamp_conc", -3008.6, 2323.8, g(-3008.6, 2323.8), 0.0, 1.0
    yield "lights/lamp_conc", -3000.9, 2347.6, g(-3000.9, 2347.6), 0.0, 1.0
    yield "lights/lamp_conc", -3027.6, 2224.9, g(-3027.6, 2224.9), 90.0, 1.0
    # restaurant street-yard: benches face the street, bins by the fence
    yield "furniture/bench", -3016.6, 2294.0, g(-3016.6, 2294.0), 0.0, 1.0
    yield "furniture/bench", -3016.6, 2298.4, g(-3016.6, 2298.4), 0.0, 1.0
    yield "furniture/bin_steel", -3022.0, 2289.2, g(-3022.0, 2289.2), 0.0, 1.0
    yield "furniture/bin_steel", -3026.2, 2241.2, g(-3026.2, 2241.2), 0.0, 1.0
    # big house front yard
    yield "furniture/bench", -3003.8, 2353.8, g(-3003.8, 2353.8), 270.0, 1.0
    # garage co-op yard
    yield "furniture/container", -3030.4, 2245.5, g(-3030.4, 2245.5), 90.0, 1.0
    yield "furniture/cabinet", -3028.9, 2226.5, g(-3028.9, 2226.5), 0.0, 1.0
    yield "furniture/trashbag", -3025.2, 2272.3, g(-3025.2, 2272.3), 0.0, 1.0
    yield "furniture/trashbag", -3021.4, 2255.6, g(-3021.4, 2255.6), 0.0, 1.0
    # cars: one in the garage plot, one by the warehouse, a delivery van behind the restaurant
    yield "vehicles/punto", -3026.3, 2247.5, ground(-3026.3, 2247.5), 90.0, 1.0
    yield "vehicles/logan", -3025.2, 2254.2, ground(-3025.2, 2254.2), 90.0, 1.0
    yield "vehicles/ducato", -3017.6, 2289.4, ground(-3017.6, 2289.4), 0.0, 1.0
    # shrubs in the yards
    for x, y in ((-3030.9, 2293.5), (-3030.9, 2298.8), (-3006.2, 2352.2), (-3011.5, 2352.8),
                 (-3024.6, 2249.2), (-3028.0, 2240.4)):
        yield "trees/shrub", x, y, g(x, y), 0.0, 1.0