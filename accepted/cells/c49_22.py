"""c49_22 - Vasil Levski East / Botogradsko shose x Letostruy: the bus-tram station
quarters. Place details the archetypes do not build:
  * the old village (mahala) south of the diagonal road: worn gravel paths between
    the 1950s houses, small fenced vegetable plots, clotheslines, a bench under the
    poplars;
  * the "Автостанция Изток" stops: benches and bins beside the auto-placed shelters
    and the tram platform bench facing the track;
  * the Sofia Auto yard: display cars in the dealer courtyard, a row of parked cars
    with bay lines and wheel stops on the SE yard, service vans and waste containers
    behind the utility hall.
All sizes in metres, z-up; heights from ground(x, y).
"""
import math

import shapely

from ks import ground, rng, surfaces

# ---------------------------------------------------------------- village (mahala)
PATH_W = 1.4                      # worn gravel paths between the houses
PATH_DZ = 0.11                    # sits on yard/grass (0.06) without flicker
PLOT_H = 0.85                     # low stake-and-rail garden fence
LINE_H = 1.7                      # clothesline poles

_VILL_PATHS = [
    # main lane: diagonal road -> between the houses -> west sheds
    ([(8158.0, 2843.5), (8160.0, 2836.0), (8161.0, 2829.0), (8160.5, 2823.0),
      (8158.0, 2818.0), (8155.0, 2813.0), (8150.0, 2809.0), (8146.0, 2805.0),
      (8143.5, 2801.5)], PATH_W),
    # frontage lane in front of the east houses
    ([(8161.0, 2829.0), (8166.0, 2828.0), (8171.0, 2826.0), (8176.0, 2823.5),
      (8181.0, 2820.5), (8186.0, 2818.0), (8189.5, 2817.5)], 1.1),
    # spur to the west sheds
    ([(8150.0, 2809.0), (8147.0, 2812.0), (8145.5, 2815.5)], 0.9),
]

_VILL_PLOTS = [
    [(8177.5, 2824.5), (8182.5, 2824.5), (8182.5, 2829.0), (8177.5, 2829.0)],
    [(8188.0, 2834.0), (8194.0, 2834.0), (8194.0, 2839.0), (8188.0, 2839.0)],
    [(8168.0, 2834.0), (8173.0, 2834.0), (8173.0, 2838.0), (8168.0, 2838.0)],
]

_VILL_LINES = [
    ((8163.5, 2821.5), (8168.5, 2823.5)),
    ((8146.5, 2807.5), (8150.5, 2810.5)),
]

# ------------------------------------------------------- dealer yard, SE bay row
_BAY_U = (0.968, 0.250)           # along the service road
_BAY_V = (-0.250, 0.968)          # across it (north side)
_BAY_C = (8195.3, 2910.6)
_BAY_T = (-4.2, -1.4, 1.4, 4.2)   # bay divider offsets
_BAY_LEN = 4.6


def _fence(m, ring, h=PLOT_H, gap=2.2):
    """stake fence: posts every ~gap m, two rails, follows the ground"""
    r = list(ring) + [ring[0]]
    for a, b in zip(r, r[1:]):
        L = math.dist(a, b)
        n = max(1, round(L / gap))
        for i in range(n):
            t = i / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.box("wood", (x, y, ground(x, y) + h / 2), (0.07, 0.07, h), 0.0, "#8a7050")
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        for zz in (0.42, 0.70):
            m.box("wood", (mx, my, ground(mx, my) + zz), (L, 0.045, 0.10), ang, "#93785a")


def _clothesline(m, p, q, h=LINE_H):
    for x, y in (p, q):
        m.box("wood", (x, y, ground(x, y) + h / 2), (0.08, 0.08, h), 0.0, "#7d6549")
    m.tube("metal", [(p[0], p[1], ground(*p) + h - 0.12), (q[0], q[1], ground(*q) + h - 0.12)],
           0.012, 4, "#4a4a4a")


def build(cell, m, lod):
    if lod > 0:
        return
    zg = lambda xs, ys: ground(xs, ys) + PATH_DZ
    for pts, w in _VILL_PATHS:
        m.ribbon("gravel", pts, w, zg, color="#b8a687")
    for ring in _VILL_PLOTS:
        x0 = min(p[0] for p in ring); x1 = max(p[0] for p in ring)
        y0 = min(p[1] for p in ring); y1 = max(p[1] for p in ring)
        m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + 0.12, color="#97795a")
        for i in (1, 2, 3):                                   # tilled rows
            yy = y0 + (y1 - y0) * i / 4
            m.box("soil", ((x0 + x1) / 2, yy, ground((x0 + x1) / 2, yy) + 0.16),
                  (x1 - x0 - 0.5, 0.30, 0.10), 0.0, "#8a6d4f")
        _fence(m, ring)
    for p, q in _VILL_LINES:
        _clothesline(m, p, q)
    # SE yard: bay lines + wheel stops in front of the service road
    zmk = lambda xs, ys: ground(xs, ys) + 0.03
    for t in _BAY_T:
        px, py = _BAY_C[0] + _BAY_U[0] * t, _BAY_C[1] + _BAY_U[1] * t
        a = (px - _BAY_V[0] * _BAY_LEN / 2, py - _BAY_V[1] * _BAY_LEN / 2)
        b = (px + _BAY_V[0] * _BAY_LEN / 2, py + _BAY_V[1] * _BAY_LEN / 2)
        m.ribbon("marking", [a, b], 0.10, zmk)
    for t in (-2.8, 0.0, 2.8):
        px, py = _BAY_C[0] + _BAY_U[0] * t + _BAY_V[0] * 1.9, _BAY_C[1] + _BAY_U[1] * t + _BAY_V[1] * 1.9
        m.box("concrete", (px, py, ground(px, py) + 0.065), (1.5, 0.26, 0.13), 104.5, "#9b968c")


# ------------------------------------------------------------------- placement
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "path_unpaved": 0.02,
       "grass": 0.06, "wood": 0.06}


def _z(x, y, S, extra=0.0):
    for k, g in S.items():
        if k in _DZ and shapely.contains(g, shapely.Point(x, y)):
            return ground(x, y) + _DZ[k] + extra
    return ground(x, y) + 0.02 + extra


def place(cell):
    S = surfaces(cell)
    r = rng("c49_22", "cars")
    out = []
    # display cars in the dealer courtyard, nose out towards the service drive
    for i, nm in enumerate(("punto", "logan", "hatch", "suzuki", "merc", "wagon")):
        x = 8159.5 + 0.973 * 2.8 * i
        y = 2933.0 + 0.232 * 2.8 * i
        out.append(("vehicles/" + nm, x, y, _z(x, y, S), 103.0 + r.uniform(-5, 5), 1.0))
    # parked row on the SE yard between the two roads
    for nm, i in (("compact", -2.8), ("hatch5", 0.0), ("q7", 2.8)):
        x = _BAY_C[0] + _BAY_U[0] * i
        y = _BAY_C[1] + _BAY_U[1] * i
        out.append(("vehicles/" + nm, x, y, _z(x, y, S), 194.5 + r.uniform(-4, 4), 1.0))
    # service vans and waste containers behind the utility hall
    out.append(("vehicles/ducato", 8091.8, 2965.2, _z(8091.8, 2965.2, S), 193.0, 1.0))
    out.append(("vehicles/minivan", 8094.8, 2968.0, _z(8094.8, 2968.0, S), 193.0, 1.0))
    out.append(("furniture/container", 8089.6, 2968.6, _z(8089.6, 2968.6, S), 13.0, 1.0))
    out.append(("furniture/container_green", 8092.1, 2969.4, _z(8092.1, 2969.4, S), 13.0, 1.0))
    out.append(("furniture/trashbag", 8090.8, 2967.6, _z(8090.8, 2967.6, S), 40.0, 0.95))
    out.append(("furniture/trashbag", 8091.6, 2968.0, _z(8091.6, 2968.0, S), 200.0, 1.1))
    # station benches and bins: tram platform (bench faces the track) + the stops
    out.append(("furniture/bench_iron", 8123.4, 2861.0, _z(8123.4, 2861.0, S, 0.22), 104.0, 1.0))
    out.append(("furniture/bin_steel", 8120.6, 2860.5, _z(8120.6, 2860.5, S, 0.22), 104.0, 1.0))
    out.append(("furniture/bench", 8029.5, 2980.0, _z(8029.5, 2980.0, S), 37.0, 1.0))
    out.append(("furniture/bin_steel", 8028.6, 2977.2, _z(8028.6, 2977.2, S), 0.0, 1.0))
    out.append(("furniture/bench_iron", 8027.4, 2938.3, _z(8027.4, 2938.3, S), -12.0, 1.0))
    out.append(("furniture/bin_steel", 8026.3, 2939.3, _z(8026.3, 2939.3, S), 0.0, 1.0))
    out.append(("furniture/bench_iron", 8068.3, 2948.4, _z(8068.3, 2948.4, S), 200.0, 1.0))
    out.append(("furniture/bin_steel", 8063.3, 2946.3, _z(8063.3, 2946.3, S), 0.0, 1.0))
    # mahala benches under the poplars
    out.append(("furniture/bench", 8156.8, 2825.8, _z(8156.8, 2825.8, S), 15.0, 1.0))
    out.append(("furniture/bench", 8153.8, 2816.8, _z(8153.8, 2816.8, S), 210.0, 1.0))
    return out