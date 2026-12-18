"""c54_14 - the airport service yard east of the terminal road.

Long concrete warehouses (cargo halls, the airport fire station, a car repair) behind a
perimeter fence, service roads looping round their north faces, a private staff car park
on the east and three old village houses at the west/south edge. What the generic modules
leave empty here is the worn ground between things: gravel tracks from the gate and along
the loading faces, dirt paths between the houses, a guard hut at the gate, two transformer
huts, a clothes line and a low yard fence at the nearest house.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ sizes (m)
PATH_DZ = .09            # worn track sits 3 cm above the yard patches, no flicker
APRON_DZ = .10
TRACK_W = 2.6            # gate track
DOOR_TRACK_W = 3.0       # track along the loading doors
HOUSE_PATH_W = 2.0
HUT = (2.4, 2.0, 2.6)    # guard hut: length, depth, wall height
TP = (2.2, 1.6, 2.2)     # transformer hut

# worn tracks: polyline, width, material
_TRACKS = [
    # gate into the yard, bending round the east end of the big warehouse
    ([(9177.0, 1240.5), (9171.0, 1246.0), (9165.0, 1250.0)], TRACK_W, "gravel"),
    # along the north (road) face of the fire-station / repair hall, 5 m off the wall, past the apron
    ([(9137.4, 1228.8), (9101.4, 1239.4), (9059.0, 1251.9)], DOOR_TRACK_W, "gravel"),
    # from the gate track south to the parking-aisle head
    ([(9176.0, 1241.0), (9172.0, 1236.0), (9168.0, 1233.0)], 1.8, "gravel"),
    # house 386 -> house 387 -> the north service roads
    ([(9009.6, 1214.0), (9011.5, 1224.0), (9014.0, 1242.0), (9016.5, 1256.0)], HOUSE_PATH_W, "soil"),
    # house 386 front, to the road at the cell edge
    ([(9005.5, 1201.5), (9005.0, 1199.0)], HOUSE_PATH_W, "soil"),
    # house 387 -> road 3 head
    ([(9017.0, 1266.0), (9015.0, 1276.0), (9014.0, 1283.0)], HOUSE_PATH_W, "soil"),
    # between the two big warehouses, from road 4 to the fire-station track
    ([(9090.0, 1281.0), (9075.0, 1268.0), (9060.0, 1256.0)], 1.8, "gravel"),
]

# loading apron: hard strip in front of the big doors (concrete, trucks stand on it)
_APRONS = [
    # fire station / repair: 3 m wide strip 1 m off the north wall
    ([(9137.0, 1225.6), (9100.0, 1236.8), (9060.0, 1248.8)], 3.4, "concrete", "#a7a39a"),
    # big warehouse: doors on the east end cap, toward the road
    ([(9150.3, 1260.0), (9154.3, 1273.3), (9158.3, 1286.6)], 2.6, "concrete", "#a7a39a"),
]

# worn dirt where feet and wheels gather, on top of the grass: (x, y, rx, ry, rot deg)
_PATCHES = [
    (9078.0, 1247.0, 14.0, 5.0, 17),     # in front of the repair / fire-station doors
    (9122.0, 1234.0, 10.0, 4.5, 17),
    (9176.0, 1237.0, 7.0, 5.0, 0),       # gate mouth
    (9166.0, 1251.0, 6.0, 4.0, -40),     # parking entrance
    (9150.0, 1262.0, 6.0, 4.0, -70),     # big warehouse east doors
    (9007.0, 1212.0, 7.0, 5.0, 0),       # house 386 yard
    (9018.0, 1258.0, 6.0, 4.0, 0),       # house 387 yard
    (9030.0, 1233.0, 8.0, 5.0, 17),      # strip between the houses and the fire station
    (9020.0, 1246.0, 5.0, 4.0, 0),       # north of house 387, along the soil path
]


def _track(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=1)


def _rot(cx, cy, ang, px, py):
    c, s = math.cos(ang), math.sin(ang)
    dx, dy = px - cx, py - cy
    return cx + dx * c - dy * s, cy + dx * s + dy * c


def _hut(m, cx, cy, ang, lod, r):
    """Guard hut at the gate: plinth, panel walls, door + window to the gate, flat roof with a drip edge."""
    L, Dp, H = 2.4, 2.0, 2.25
    z0 = float(ground(cx, cy))
    p = lambda u, v: _rot(cx, cy, ang, cx + u, cy + v)
    a, b = p(-L / 2, -Dp / 2), p(L / 2, -Dp / 2)
    c, d = p(L / 2, Dp / 2), p(-L / 2, Dp / 2)
    ring = [a, b, c, d]
    if lod >= 1:
        m.prism("concrete", ring, z0, z0 + H + .12, [], color="#c6c0b0", top_mat="flat", top_color="#8d928e")
        return
    m.prism("concrete", ring, z0 - .05, z0 + .12, [], color="#9b978d", top=False)          # plinth
    from ks import Wall, Opening
    ws = [((a, b), "front"), ((b, c), "side"), ((c, d), "back"), ((d, a), "side2")]
    for (pp, qq), kind in ws:
        w = Wall(pp, qq, z0 + .1, z0 + H)
        op = []
        if kind == "front":
            op.append(Opening(.35, 0, .95, 2.0, .12))                                      # door to the gate
            op.append(Opening(1.55, 1.05, .65, .85, .12))                                  # window
        m.wall("plaster", w, op, "#c9c2b0")
        if kind == "front":
            m.block("metal", w, .37, .02, .91, 1.96, .06, .12, "#5d6a60")                  # door leaf
            m.block("glass", w, 1.57, 1.07, .61, .81, .02, .14, "#4c565c")
            m.block("concrete", w, .25, 2.02, 1.15, .08, 0, .5, "#b3aea2")                 # door canopy
    m.box("flat", (cx, cy, z0 + H + .16), (L + .6, Dp + .6, .08), math.degrees(ang), "#8d928e")
    m.box("metal_dark", (cx, cy, z0 + H + .06), (L + .6, Dp + .6, .03), math.degrees(ang), "#565b58", bottom=False)  # drip edge


def _tp(m, cx, cy, ang, lod):
    """Transformer hut (ТП): concrete box, steel door, louvre strips, low plinth."""
    L, Dp, H = TP
    z0 = float(ground(cx, cy))
    p = lambda u, v: _rot(cx, cy, ang, cx + u, cy + v)
    ring = [p(-L / 2, -Dp / 2), p(L / 2, -Dp / 2), p(L / 2, Dp / 2), p(-L / 2, Dp / 2)]
    m.prism("concrete", ring, z0 - .05, z0 + .15, [], color="#9b978d", top=False)
    m.prism("concrete", ring, z0 + .15, z0 + H, [], color="#adb0a6")
    if lod >= 1:
        m.prism("flat", ring, z0 + H, z0 + H + .08, [], color="#8d928e")
        return
    from ks import Wall, Opening
    w = Wall(ring[0], ring[1], z0 + .15, z0 + H)
    m.wall("concrete", w, [Opening(.55, 0, .9, 1.9, .1)], "#adb0a6")
    m.block("metal", w, .57, .02, .86, 1.86, .05, .12, "#6e7a72")
    for v in (1.5, 1.75):
        m.block("metal_dark", w, .1, v, L - .2, .12, .03, .16, "#565b58")                 # louvre strips
    m.box("flat", (cx, cy, z0 + H + .1), (L + .24, Dp + .24, .05), math.degrees(ang), "#8d928e")


def _fence(m, run, lod, z_base=None):
    """Low yard fence: metal posts + two wire runs. run = list of (x, y)."""
    from ks import Wall
    P = np.asarray(run, float)
    seg = np.hypot(*np.diff(P, axis=0).T)
    if lod >= 1:
        for i in range(len(P) - 1):
            m.quad("metal_dark", [P[i][0], P[i][1], 0], [P[i + 1][0], P[i + 1][1], 0],
                   [P[i + 1][0], P[i + 1][1], 1.0], [P[i][0], P[i][1], 1.0], "#565b58")
        return
    n = max(1, int(round(seg.sum() / 2.5)))
    s = np.r_[0, np.cumsum(seg)]
    for k in range(n + 1):
        d = s[0] + (s[-1] - s[0]) * k / n
        i = int(np.searchsorted(s, d, "right") - 1); i = min(i, len(P) - 2)
        t = (d - s[i]) / max(seg[i], 1e-6)
        x, y = P[i] + (P[i + 1] - P[i]) * t
        z = float(ground(x, y)) if z_base is None else z_base
        m.box("metal", (x, y, z + .55), (.05, .05, 1.1), 0, "#666c72", bottom=False)
    for hgt in (.45, .95):
        m.tube("metal_dark", [(x, y, float(ground(x, y)) + hgt) for x, y in P], .012, 4, "#565b58")


def build(cell, m, lod):
    r = rng(cell, "c54_14")
    step = 2 if lod == 0 else 6

    # worn tracks and aprons, laid on the terrain
    for pts, w, mat in _TRACKS:
        m.drape(mat, _track(pts, w), PATH_DZ, step)
    for pts, w, mat, col in _APRONS:
        m.drape(mat, _track(pts, w), APRON_DZ, step, color=col)

    # worn dirt where feet and wheels gather, breaking the grass
    for i, (px, py, rx, ry, rot) in enumerate(_PATCHES):
        rr = rng(cell, "patch", i)
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        pts = []
        for k in range(12):
            a = 2 * math.pi * k / 12
            f = rr.uniform(.72, 1.25)
            u, v = math.cos(a) * rx * f, math.sin(a) * ry * f
            pts.append((px + u * ca - v * sa, py + u * sa + v * ca))
        m.drape("soil", Polygon(pts), .075, step)

    # guard hut at the gate, door facing the road and the arriving cars
    _hut(m, 9180.0, 1231.5, math.radians(-20), lod, r)

    # two transformer huts in the yard between the halls
    _tp(m, 9120.0, 1317.5, math.radians(-15), lod)
    _tp(m, 9145.0, 1250.0, math.radians(-15), lod)

    if lod == 0:
        # low yard fence at the nearest house (386): west - north - east, open to the road to the south
        hx = Polygon(D.by_id["w469537386"]["ring"])
        off = [q for q in list(hx.buffer(1.7, join_style=1).exterior.coords)[:-1] if q[1] > 1202.5 and q[0] > 9000.4]
        if len(off) > 2:
            _fence(m, off, lod)

        # clothes line in the yard of house 387
        x, y = 9024.0, 1260.0
        z = float(ground(x, y))
        for dx in (-1.6, 1.6):
            m.tube("wood", [(x + dx, y, z), (x + dx, y, z + 1.9)], .035, 5, "#8b765e")
        m.tube("metal_dark", [(x - 1.6, y, z + 1.85), (x + 1.6, y, z + 1.85)], .008, 3, "#77797a")
        for k, col in enumerate(("#b8bfc4", "#a8b0bc", "#c4c0b2")):
            m.quad("fabric", (x - 1.0 + k * .8, y - .02, z + 1.8), (x - .45 + k * .8, y - .02, z + 1.8),
                   (x - .45 + k * .8, y - .04, z + 1.15), (x - 1.0 + k * .8, y - .04, z + 1.15), col)


def place(cell):
    """Containers, bins, bollards at the loading faces, a van at the car repair."""
    z = lambda x, y: float(ground(x, y))
    # waste containers by the big doors (green / grey steel, as everywhere in Sofia)
    yield "furniture/container_green", 9072.0, 1245.5, z(9072.0, 1245.5), 107, 1.0
    yield "furniture/container_green", 9122.0, 1232.0, z(9122.0, 1232.0), 105, 1.0
    yield "furniture/container", 9150.0, 1262.0, z(9150.0, 1262.0), -70, 1.0
    # bins
    for x, y in ((9085.0, 1244.0), (9128.0, 1230.0), (9174.0, 1242.0)):
        yield "furniture/bin_steel", x, y, z(x, y), 20, 1.0
    # bollards in front of the fire-station bays (1.3 m off the north wall)
    for k in range(6):
        x, y = 9134.7 - k * 3.23, 1225.7 + k * 0.96
        yield "furniture/bollard", x, y, z(x, y), 0, 1.0
    # a van working at the car repair, a car by the gate track
    yield "vehicles/ducato", 9126.0, 1231.0, z(9126.0, 1231.0), 105, 1.0
    yield "vehicles/punto", 9168.0, 1247.5, z(9168.0, 1247.5), -75, 1.0