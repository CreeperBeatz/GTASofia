"""c11_-8: the trade strip under Околовръстен път (small office-shops of the 1990s,
warehouses) and, south of it, the hillside of old one-storey houses with gardens
(Йордан Бакалов-Стубел, Тодор Попов), among the pines.

Added here (the generic modules leave the yards and footways empty):
  - the bare yard between the shops: worn tracks, a row of parked cars along
    Тодор Попов and Димитър Сагаев;
  - the footway life: bins and a bike rack at the shop row, a bench and a bin at
    the bus stop "кв. Киноцентър", a trodden social path from the stop to the shops;
  - the hillside: path stubs from the house gates to the streets, three small
    fenced plots with clothes lines and fruit trees between the houses.

Nothing stands in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO

RUT = "#8a837a"
PATH = "#9a938a"
WIRE = "#6e6a62"

_BP = None


def _bpolys():
    global _BP
    if _BP is None:
        bx = shapely.box(*D.cells["c11_-8"]["bounds"]).buffer(30)
        _BP = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)])
    return _BP


def _free(x, y, gap=.5):
    if RO.in_lane(x, y, .3): return False
    return not _bpolys().buffer(gap).contains(Point(x, y))


def _plot_ok(r):
    return all(_free(x, y, .2) for x, y in r.exterior.coords)


def _track(m, pts, w=1.8, color=PATH, dz=.03):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=2, join_style=1), dz, 2.0, color)


def _rut(m, pts, w=3.0, color=RUT):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), .025, 2.0, color)


def _fence(m, ring, h=.95, kind="wire", r=None):
    ring = list(ring)
    if ring[0] != ring[-1]: ring.append(ring[0])
    if kind == "sheet":
        for i in range(len(ring) - 1):
            (x0, y0), (x1, y1) = ring[i], ring[i + 1]
            L = math.dist((x0, y0), (x1, y1))
            if L < .3: continue
            n = max(1, round(L / 2.0))
            for k in range(n):
                px, py = x0 + (x1 - x0) * (k + .5) / n, y0 + (y1 - y0) * (k + .5) / n
                m.box("metal", (px, py, ground(px, py) + h / 2), (L / n - .04, .03, h), math.degrees(math.atan2(y1 - y0, x1 - x0)),
                      r.choice(["#7d8286", "#8a5f43", "#6e7a72", "#96897a"]) if r else "#7d8286")
        return
    for i in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        L = math.dist((x0, y0), (x1, y1))
        n = max(1, round(L / 2.2))
        for k in range(n):
            px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            m.box("metal_dark", (px, py, ground(px, py) + h / 2), (.05, .05, h), 0, WIRE, bottom=False)
        for hv in (h - .08, h - .45):
            m.tube("metal_dark", [(x0, y0, ground(x0, y0) + hv), (x1, y1, ground(x1, y1) + hv)], .012, 4, WIRE)


def _clothes(m, p, q, h=1.5):
    for (x, y) in (p, q):
        if not _free(x, y, .2): return
        m.tube("metal", [(x, y, ground(x, y)), (x, y, ground(x, y) + h)], .03, 6, "#8f9294")
    z0, z1 = ground(*p) + h, ground(*q) + h
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2 - .12)
    m.tube("metal_dark", [(p[0], p[1], z0), mid, (q[0], q[1], z1)], .008, 4, "#4c4a46")


def _plot(m, r, r2):
    if not _plot_ok(r): return
    kind = r2.choice(["wire", "sheet", "boards"])
    _fence(m, list(r.exterior.coords)[:-1], 1.5 if kind == "sheet" else .95, kind, r2)
    c = r.centroid
    _clothes(m, (r.bounds[0] + 1.2, c.y), (r.bounds[2] - 1.2, c.y))
    if _free(c.x, c.y, 1.0):
        _track(m, [(r.bounds[0] + .6, c.y), (c.x, c.y)], 1.2, "#948d82", .03)


def build(cell, m, lod):
    r = rng(cell, "details")
    if lod >= 1:
        for pts, col in (
            (((476, -3126), (490, -3110), (500, -3098)), PATH),
            (((480, -3140), (500, -3120), (515, -3100)), RUT),
        ):
            m.drape("gravel", LineString(pts).buffer(1.2, cap_style=2), .03, 6.0, col)
        return
    # ---- the bare yard between the shops: ruts and a trodden path to the stop
    _rut(m, ((480, -3140), (500, -3120), (515, -3100)))
    _rut(m, ((490, -3145), (510, -3130), (522, -3118)), 2.6)
    _track(m, ((476, -3126), (490, -3110), (500, -3098)), 2.0)
    _track(m, ((500, -3098), (516, -3094), (530, -3092)), 1.6)
    # ---- hillside: stubs from the gates to Тодор Попов / Димитър Сагаев / Ивелин Димитров
    for pts in (
        ((508, -3044), (500, -3052), (497, -3062)),
        ((536, -3048), (530, -3056), (524, -3062)),
        ((556, -3048), (548, -3056), (542, -3062)),
        ((560, -3028), (566, -3022)),
        ((534, -3014), (540, -3008)),
        ((492, -3008), (498, -3002)),
    ):
        _track(m, pts, 1.6)
    # ---- three small gardens on the slope
    _plot(m, SBox(492, -3040, 504, -3030), r)
    _plot(m, SBox(540, -3044, 552, -3034), r)
    _plot(m, SBox(574, -3042, 588, -3030), r)


def place(cell):
    r = rng(cell, "props")
    bp = _bpolys()

    def ok(x, y, gap=.6):
        return not RO.in_lane(x, y, .3) and not bp.buffer(gap).contains(Point(x, y))

    # shop row: bins, a bike rack
    for x, y in ((518, -3101), (540, -3110), (524, -3094)):
        if ok(x, y): yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    if ok(526, -3097): yield "furniture/bike_rack", 526, -3097, ground(526, -3097), -31, 1.0
    # bus stop "кв. Киноцентър": bench and bin (the data says no shelter)
    if ok(477, -3129): yield "furniture/bench", 477, -3129, ground(477, -3129), 151, 1.0
    if ok(472, -3130): yield "furniture/bin_steel", 472, -3130, ground(472, -3130), 0, 1.0
    # fruit trees and shrubs in the hillside gardens
    for x, y in ((498, -3035), (546, -3039), (581, -3036)):
        if ok(x, y, 1.0): yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), .85
    for x, y in ((505, -3028), (552, -3030), (577, -3028)):
        if ok(x, y): yield "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), 1.0
    # parked cars: along Тодор Попов and along Димитър Сагаев in front of the shops
    for x, y, rot in ((516, -3148, 66), (519, -3140, 66), (522, -3132, 66), (525, -3124, 66),
                      (532, -3110, 154), (524, -3106, 154), (516, -3102, 154), (508, -3098, 154),
                      (486, -3120, 66), (492, -3128, 66)):
        if ok(x, y, .2): yield "vehicles/" + r.choice(["hatch", "logan", "wagon", "punto", "compact", "suzuki", "merc"]), x, y, ground(x, y), rot, 1.0