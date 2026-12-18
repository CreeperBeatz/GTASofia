"""c10_-8: the southern shoulder of Околовръстен път - a motorway-side trade yard
(petrol kiosk EKO, parcel lockers, car wash, warehouses) with a small old house
cluster in its southwest corner on bare ground, cut by a dirt track.

Visible parts added here (the generic modules leave the yards empty):
  - worn dirt tracks and tyre ruts across the trade yard, darker than the ground;
  - the house cluster: short path stubs from each gate to the track / service road,
    three small fenced plots with clothes lines and fruit trees;
  - street furniture at the petrol station and the bus stop: bins, a bench,
    a bike rack, waste containers at the warehouses;
  - a row of parked cars along the service road (people park half on the pavement).

Nothing here stands in a traffic lane or inside a building (checked at build time).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---- colours (muted, dusty)
RUT = "#8a837a"          # worn tyre ruts on the yard
PATH = "#9a938a"         # trodden dirt
SOIL = "#7d6a52"
CONC = "#b0aca0"
WIRE = "#6e6a62"
WOOD = "#6b4a33"
TYRE = "#2b2c2e"

_BP = None               # building polygons near the cell, cached


def _bpolys():
    global _BP
    if _BP is None:
        bx = shapely.box(*D.cells["c10_-8"]["bounds"]).buffer(30)
        _BP = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)])
    return _BP


def _free(x, y, gap=.5):
    """A spot where a person or a fence can stand: not in a lane, not in a building."""
    if RO.in_lane(x, y, .3): return False
    return not _bpolys().buffer(gap).contains(Point(x, y))


def _plot_ok(r):
    return all(_free(x, y, .2) for x, y in r.exterior.coords)


def _track(m, pts, w=2.0, color=PATH, dz=.03):
    """A trodden path: dirt slightly above the ground, following the terrain."""
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=2, join_style=1), dz, 2.0, color)


def _rut(m, pts, w=3.2, color=RUT):
    """Wide oily tyre ruts of the trade yard."""
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), .025, 2.0, color)


def _fence(m, ring, h=1.0, kind="wire", r=None):
    """A small garden fence: corrugated sheet, wire on posts or low boards."""
    ring = list(ring)
    if ring[0] != ring[-1]: ring.append(ring[0])
    if kind == "sheet":
        for i in range(len(ring) - 1):
            (x0, y0), (x1, y1) = ring[i], ring[i + 1]
            L = math.dist((x0, y0), (x1, y1))
            if L < .3: continue
            n = max(1, round(L / 2.0))
            for k in range(n):
                a = k / n; b = (k + 1) / n
                px, py = x0 + (x1 - x0) * (a + b) / 2, y0 + (y1 - y0) * (a + b) / 2
                m.box("metal", (px, py, ground(px, py) + h / 2), (L / n - .04, .03, h), math.degrees(math.atan2(y1 - y0, x1 - x0)),
                      r.choice(["#7d8286", "#8a5f43", "#6e7a72", "#96897a"]) if r else "#7d8286")
        return
    posts = []
    for i in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        L = math.dist((x0, y0), (x1, y1))
        n = max(1, round(L / 2.2))
        for k in range(n):
            px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            posts.append((px, py))
            m.box("metal_dark", (px, py, ground(px, py) + h / 2), (.05, .05, h), 0, WIRE, bottom=False)
    posts.append(ring[-2])
    for j in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[j], ring[j + 1]
        for hv in ((h - .08, h - .45) if kind == "wire" else (h - .1, h - .5)):
            m.tube("metal_dark", [(x0, y0, ground(x0, y0) + hv), (x1, y1, ground(x1, y1) + hv)], .012, 4, WIRE)
    return posts


def _clothes(m, p, q, h=1.5):
    """Two poles and a sagging wire between them."""
    for (x, y) in (p, q):
        if not _free(x, y, .2): return
        m.tube("metal", [(x, y, ground(x, y)), (x, y, ground(x, y) + h)], .03, 6, "#8f9294")
    z0, z1 = ground(*p) + h, ground(*q) + h
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2 - .12)
    m.tube("metal_dark", [(p[0], p[1], z0), mid, (q[0], q[1], z1)], .008, 4, "#4c4a46")


def _plot(m, r, r2):
    """One small fenced garden: fence + clothes line + a fruit tree spot."""
    if not _plot_ok(r): return
    kind = r2.choice(["wire", "sheet", "boards"])
    _fence(m, list(r.exterior.coords)[:-1], 1.5 if kind == "sheet" else .95, kind, r2)
    c = r.centroid
    a = (r.bounds[0] + 1.2, c.y); b = (r.bounds[2] - 1.2, c.y)
    _clothes(m, a, b)
    if _free(c.x, c.y, 1.0):
        _track(m, [(r.bounds[0] + .6, c.y), (c.x, c.y)], 1.2, "#948d82", .03)


def build(cell, m, lod):
    r = rng(cell, "details")
    if lod >= 1:
        # far away only the big worn surfaces read: paths, step 6, no small parts
        for pts, col in (
            (((212, -3184), (228, -3184), (238, -3159)), PATH),
            (((300, -3045), (330, -3035), (355, -3022)), RUT),
        ):
            m.drape("gravel", LineString(pts).buffer(1.2, cap_style=2), .03, 6.0, col)
        return
    # ---- house cluster, south-west: path stubs to the track and the service road
    for pts in (
        ((212, -3184), (228, -3184)),
        ((272, -3166), (258, -3158)),
        ((287, -3174), (272, -3162)),
        ((249, -3160), (243, -3150)),
        ((297, -3170), (283, -3160)),
    ):
        _track(m, pts, 1.8)
    # ---- three small gardens between the houses
    _plot(m, SBox(247, -3154, 265, -3142), r)
    _plot(m, SBox(244, -3180, 258, -3168), r)
    _plot(m, SBox(260, -3188, 274, -3177), r)
    # ---- trade yard: worn tracks and tyre ruts
    _rut(m, ((300, -3045), (330, -3035), (355, -3022)))
    _rut(m, ((340, -3060), (352, -3042), (362, -3030)))
    _rut(m, ((380, -3070), (385, -3050), (383, -3040)))
    _rut(m, ((310, -3060), (330, -3050), (345, -3040)), 2.6)
    _track(m, ((276, -3065), (300, -3052), (320, -3045)), 2.2)
    # a concrete apron in front of the parcel-locker pavilion
    m.drape("paving_slab", SBox(374, -3052, 392, -3044), .135, 2.0, "#c9c4b8")


def place(cell):
    r = rng(cell, "props")
    bp = _bpolys()

    def ok(x, y, gap=.6):
        return not RO.in_lane(x, y, .3) and not bp.buffer(gap).contains(Point(x, y))

    # bins and a bench at the petrol station / locker pavilion
    for x, y, rot in ((365, -3049, 20), (379, -3052, 20), (368, -3043, 20)):
        if ok(x, y): yield "furniture/bin_steel", x, y, ground(x, y), rot, 1.0
    if ok(366, -3062): yield "furniture/bench", 366, -3062, ground(366, -3062), 17, 1.0
    if ok(370, -3046): yield "furniture/bike_rack", 370, -3046, ground(370, -3046), 100, 1.0
    # waste containers at the warehouses
    for x, y, rot in ((352, -3018, 0), (356, -3016, 0)):
        if ok(x, y): yield "furniture/container" if x == 352 else "furniture/container_green", x, y, ground(x, y), rot, 1.0
    # fruit trees and shrubs in the small gardens
    for x, y in ((256, -3148), (251, -3174), (267, -3182)):
        if ok(x, y, 1.0): yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), .85
    for x, y in ((243, -3140), (262, -3160), (283, -3172)):
        if ok(x, y): yield "trees/shrub_b", x, y, ground(x, y), r.uniform(0, 360), 1.0
    # parked cars along the service road by the trade yard
    for x, y, rot in ((344, -3052, 67), (347, -3044, 67), (350, -3036, 67), (353, -3028, 67),
                      (377, -3060, 100), (381, -3062, 100), (362, -3055, 100)):
        if ok(x, y, .2): yield "vehicles/" + r.choice(["hatch", "logan", "wagon", "punto", "compact", "suzuki"]), x, y, ground(x, y), rot, 1.0