"""c03_-2 Buxton South (Бъкстон-юг): the handmade in-between of the blocks.

Worn dirt shortcuts from the pavements to the house doors, a hoarding fence round
the construction site north of Българска легия, and the small stuff people leave
behind: playground equipment by the church, bins, bollards by the corner shop,
a container in the garage yard. All heights from ground(x, y); nothing in a lane.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads

CELL = "c03_-2"

# ---- named sizes, metres
FENCE_STEP = 2.5          # hoarding panel spacing along the site ring
FENCE_H = 2.0             # hoarding height
FENCE_INSET = 0.5         # hoarding stands this far inside the mapped bare ground
GATE_W = 3.2              # gap left in the hoarding for the site gate
PATH_W = 1.3              # worn shortcut width
PATH_MAX = 14.0           # never longer than this

FENCE = "#7e93a1"         # faded blue-grey hoarding sheet
FENCE2 = "#8f9ba0"
POST = "#565a5e"

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "parking": .0, "bare": .06, "carriageway": .0}
_ORDER = ("playground", "pavement", "path_paved", "cycleway", "carriageway", "parking",
          "path_unpaved", "pitch", "grass", "wood", "yard", "bare", "flowerbed")
_SF = {}


def _sf(cell):
    if cell not in _SF: _SF[cell] = surfaces(cell)
    return _SF[cell]


def _at(cell, x, y):
    """(z, surface class) of a spot: ground + the dz of the surface underfoot."""
    p = Point(x, y)
    sf = _sf(cell)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and shapely.contains(g, p):
            return ground(x, y) + _DZ.get(k, .02), k
    return ground(x, y), "grass"


def _free(cell, x, y):
    """False where cars drive or a house stands."""
    if roads.in_lane(x, y, .5): return False
    if not shapely.box(*D.cells[cell]["bounds"]).buffer(.4).contains(Point(x, y)): return False
    for bb in D.in_cell("buildings", cell):
        bb = bb if isinstance(bb, dict) else D.by_id[bb]
        if Polygon(bb["ring"]).buffer(-.3).contains(Point(x, y)): return False
    return True


def build(cell, m, lod):
    sf = _sf(cell)
    bx = D.cells[cell]["bounds"]
    r = rng(cell, "cells")

    # ---- hoarding fence round the construction site (bare ground north of Българска легия)
    site = sf.get("bare")
    if site is not None and not site.is_empty:
        s = shapely.make_valid(site)
        ring = shapely.offset_curve(s.exterior, -FENCE_INSET, join_style=2)
        if ring.geom_type == "MultiLineString": ring = shapely.linemerge(shapely.get_parts(ring))
        L = shapely.LineString(ring.coords)
        gc = Point((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)
        gate = L.interpolate(L.project(gc))          # the side of the site facing the neighbourhood
        n = max(6, int(L.length / FENCE_STEP))
        for i in range(n):
            p = L.interpolate(L.length * i / n)
            q = L.interpolate(min(L.length, L.length * i / n + FENCE_STEP * .94))
            mid = shapely.LineString([p, q]).interpolate(.5)
            if mid.distance(gate) < GATE_W: continue                      # the gate stays open
            a = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
            ln = p.distance(q)
            if ln < .3: continue
            zm = ground(mid.x, mid.y)
            m.box("metal_dark", (p.x, p.y, zm + FENCE_H / 2), (.09, .09, FENCE_H), rot=a, color=POST)
            m.box("plastic", (mid.x, mid.y, zm + .1 + (FENCE_H - .2) / 2), (ln, .05, FENCE_H - .2),
                  rot=a, color=FENCE if r.random() < .7 else FENCE2)

    # ---- worn dirt shortcuts from the pavement to the house doors
    pave = sf.get("pavement")
    road = sf.get("carriageway")
    if pave is not None and not pave.is_empty:
        houses = sorted((bb if isinstance(bb, dict) else D.by_id[bb]
                         for bb in D.in_cell("buildings", cell)
                         if ((bb.get("levels") if isinstance(bb, dict) else bb["levels"]) or 1) <= 2),
                        key=lambda b: b["id"])
        for bb in houses[::3]:                       # every third small house keeps a shortcut
            poly = Polygon(bb["ring"])
            p, q = nearest_points(poly, pave)
            ln = p.distance(q)
            if ln < 1.2 or ln > PATH_MAX: continue
            seg = shapely.LineString([p, q])
            if roads.in_lane(*shapely.segmentize(seg, ln / 2).coords[0], .8): continue
            if road is not None and shapely.intersects(road, seg.buffer(.2)): continue
            if not shapely.box(*bx).contains(seg.interpolate(.5)): continue
            m.ribbon("gravel" if r.random() < .25 else "soil", [p.coords[0], q.coords[0]], PATH_W,
                     lambda xs, ys: ground(xs, ys) + .035)


def place(cell):
    r = rng(cell, "props")
    out = []

    def P(name, x, y, rot=0.0, scale=1.0):
        """One prop, dropped only where nothing drives and nothing stands."""
        if not _free(cell, x, y): return
        z, _ = _at(cell, x, y)
        out.append((f"{name}", round(x, 2), round(y, 2), round(z, 2), round(rot, 1), round(scale, 3)))

    # ---- playground by the church: the areas module lays the surface, we bring the equipment
    pg = _sf(cell).get("playground")
    for x, y, rot, n in ((-1186.2, -1887.8, 20, "swing"), (-1184.8, -1892.8, 200, "slide"),
                         (-1180.2, -1888.6, 90, "climbing_frame"), (-1182.6, -1894.0, 160, "seesaw"),
                         (-1178.9, -1893.2, 250, "spring_rider"), (-1187.2, -1893.4, 10, "fitness")):
        if pg is not None and not pg.buffer(-.7).contains(Point(x, y)): continue
        P("furniture/" + n, x, y, rot)
    P("furniture/bench", -1179.6, -1890.6, 90)
    P("furniture/bin_steel", -1185.8, -1886.2)

    # ---- church yard: a bench in shade and a bin by the gate
    P("furniture/bench", -1184.6, -1840.8, 300)
    P("furniture/bin_steel", -1183.4, -1843.0)

    # ---- corner shop on Българска легия (w313432011): bollards keep cars off the door
    for dx, dy in ((3.4, -2.0), (4.6, -0.6), (5.4, 1.0)):
        P("furniture/bollard", -1150 + dx, -1949 + dy)
    P("furniture/bin_steel", -1145.6, -1946.8)

    # ---- garage yard: a container for the neighbours' rubbish
    P("furniture/container_green", -1005.5, -1874.0, 8)
    P("furniture/bin_steel", -1009.8, -1862.5)

    # ---- benches on the wide pavement of Майстор Димитър Софиянлията
    P("furniture/bench", -1096.5, -1839.0, 150)
    P("furniture/bench", -1085.0, -1829.5, 330)

    # ---- a few shrubs softening the playground and the church corner
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
    for x, y in ((-1188.0, -1884.6), (-1177.4, -1895.0), (-1186.0, -1845.5), (-1192.5, -1830.5), (-1176.5, -1833.0)):
        if any(math.dist((x, y), (t["x"], t["y"])) < 4.5 for t in trees): continue
        P("trees/shrub", x, y, r.uniform(0, 360), r.uniform(.85, 1.1))
    return out