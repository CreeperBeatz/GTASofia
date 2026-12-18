"""c29_14 - the Vasil Levski stadium side: bul. Aleksandar Malinov row + the
"Езеро Ариана" metro (line 1) entrance and its lift house.

What the shared modules leave empty here, and what this file adds:
  - a paved plaza around the two metro stair entrances and the lift house,
    with a kerb edge, so the white plinths stand on paving instead of lawn;
  - the two ticket vending machines and the billboard that OSM maps as points
    but no module models: small metal cabinets by the pond shore, a two-post
    board with a faded blank poster (no invented logos) in the yard;
  - worn gravel footpaths: plaza -> billboard -> vending machines, and the
    desire line across the yard from the bus stop to the far path;
  - dry-grass mottling and worn gravel discs under the bench clusters so the
    big lawn strips stop reading as one flat green sheet.
Nothing stands in a traffic lane or inside a building; heights from ground(x, y).
"""
import math
import shapely
import numpy as np
from shapely.geometry import Point, LineString, box as shbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c29_14"
X0, Y0, X1, Y1 = 4000, 1200, 4200, 1400

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "parking": .00, "yard": .06}


class Site:
    """surface lookup for this cell (standalone copy of the furniture helpers)"""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.buildings = [(b, shapely.Polygon(b.ring)) for b in D.in_cell("buildings", cell)]

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def z(self, x, y, c=None):
        c = c or self.cls(x, y)
        return float(ground(x, y)) + _DZ.get(c, .06)

    def free(self, x, y, want=("grass", "yard", "wood")):
        if not (X0 + 3 < x < X1 - 3 and Y0 + 3 < y < Y1 - 3): return False
        if self.cls(x, y) not in want: return False
        return not R.in_lane(x, y, .4)

    def off_buildings(self, x, y, gap=2.0):
        for b, poly in self.buildings:
            if poly.buffer(gap).contains(Point(x, y)): return False
        return True


def _blob(cx, cy, rx, ry, ang, r, wob=.25, n=14):
    """an irregular ellipse: the mottling and worn spots of a real park"""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        f = 1 + r.uniform(-wob, wob)
        u, v = math.cos(a) * rx * f, math.sin(a) * ry * f
        ca, sa = math.cos(ang), math.sin(ang)
        pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    return shapely.Polygon(pts)


def _ribbon_path(m, pts, w=1.3, dz=.09, color="#b3a486"):
    """a worn gravel footpath on the terrain"""
    m.ribbon("gravel", [(x, y) for x, y in pts], w,
             lambda xs, ys: ground(xs, ys) + dz, color=color)


def build(cell, m, lod):
    if lod > 0: return
    S = Site(cell)

    # ---- the metro plaza --------------------------------------------------------------
    # around the two stair entrances (4053, 1371.5) / (4057.8, 1372.4) and the lift
    # house at (4053.1, 1384): one paved forecourt, kerb edge, paving slabs 3 cm over
    # the old pavement sheets so nothing flickers. Clipped clear of the trunk road
    # that cuts the cell's north-east corner.
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r.get("tunnel") and not r.get("bridge")]
                             or [shapely.Point(1e9, 1e9)])
    cw = S.sf.get("carriageway")
    plaza = shbox(4045.5, 1364.0, 4066.5, 1390.0).buffer(1.6).intersection(shbox(X0, Y0, X1, Y1))
    plaza = plaza.difference(shapely.union_all([p for b, p in S.buildings])).difference(lane)
    if cw is not None and not cw.is_empty:
        plaza = plaza.difference(cw)
    if not plaza.is_empty:
        m.drape("paving_slab", plaza, .16, 4, "#c9c2b0")

    # ---- ticket vending machines by the pond shore ------------------------------------
    for (vx, vy) in ((4035.49, 1397.18), (4037.14, 1397.01)):
        zv = float(ground(vx, vy))
        m.box("metal", (vx, vy, zv + .95), (.82, .62, 1.9), rot=rng(vx, vy, "vt").uniform(-6, 6), color="#5c6b57")
        m.box("metal_dark", (vx, vy, zv + 1.93), (.86, .66, .08), color="#495243")   # rain hood
        m.quad("flat", (vx - .26, vy - .315, zv + 1.62), (vx + .26, vy - .315, zv + 1.62),
               (vx + .26, vy - .315, zv + 1.18), (vx - .26, vy - .315, zv + 1.18), "#23282e")   # display, faces south
        m.box("metal_dark", (vx - .2, vy - .33, zv + .95), (.3, .04, .1))            # ticket slot
    pad = shbox(4034.2, 1395.9, 4038.5, 1398.4)
    if S.cls(4036.3, 1397.1) in (None, "grass", "yard"):
        m.drape("paving", pad, .15, 2, "#c4bdac")

    # ---- the billboard in the yard, facing south ----------------------------------------
    # mapped at (4048.7, 1395.1); the panel shifted ~2.3 m west so its east end stays
    # clear of the wide trunk-road lane buffer that runs along the cell's north-east
    bx, by = 4046.4, 1395.14
    zb = float(ground(bx, by))
    for dx in (-2.1, 2.1):
        m.tube("metal_dark", [[bx + dx, by, zb - .1], [bx + dx, by, zb + 2.6]], .09, 8, "#6a6f6e")
    m.box("metal", (bx, by, zb + 3.7), (6.0, .14, 2.4), color="#7d8280")              # frame + back
    # a faded blank poster: three worn colour fields, nothing branded
    yq = by - .09
    m.quad("flat", (bx - 2.9, yq, zb + 2.6), (bx - .6, yq, zb + 2.6), (bx - .6, yq, zb + 4.8), (bx - 2.9, yq, zb + 4.8), "#c9c0a8")
    m.quad("flat", (bx - .6, yq, zb + 2.6), (bx + 1.5, yq, zb + 2.6), (bx + 1.5, yq, zb + 4.8), (bx - .6, yq, zb + 4.8), "#8fa0a6")
    m.quad("flat", (bx + 1.5, yq, zb + 2.6), (bx + 2.9, yq, zb + 2.6), (bx + 2.9, yq, zb + 4.8), (bx + 1.5, yq, zb + 4.8), "#9d6f5c")

    # ---- worn desire lines --------------------------------------------------------------
    # plaza -> billboard -> vending machines, along the park edge
    _ribbon_path(m, [(4046.5, 1365.0), (4046.0, 1378.0), (4047.2, 1390.0), (4048.7, 1394.2)], 1.5)
    _ribbon_path(m, [(4048.0, 1394.6), (4042.0, 1396.0), (4037.0, 1396.6)], 1.2)
    # the bus stop (4108.2, 1336.1) south across the yard to the far path at (4130, 1261)
    _ribbon_path(m, [(4108.2, 1336.1), (4112.0, 1322.0), (4118.0, 1300.0), (4124.0, 1278.0), (4128.5, 1262.0)], 1.4)
    # a shortcut from the plaza south-west corner toward the west path
    _ribbon_path(m, [(4047.0, 1365.5), (4040.0, 1358.0), (4030.0, 1350.0)], 1.2)

    # ---- mottling: dry grass patches and worn discs under the bench clusters ------------
    r = rng(CELL, "mottle")
    n = 0
    for _ in range(140):
        if n >= 16: break
        x, y = r.uniform(X0 + 6, X1 - 6), r.uniform(Y0 + 6, Y1 - 6)
        if S.cls(x, y) not in ("grass", "yard", "wood"): continue
        if not S.off_buildings(x, y, 3.0) or R.in_lane(x, y, .5): continue
        p = _blob(x, y, r.uniform(3.0, 8.0), r.uniform(2.0, 5.0), r.uniform(0, 3.14), r, wob=.3)
        p = p.intersection(shbox(X0 + 1, Y0 + 1, X1 - 1, Y1 - 1))
        if p.area < 8: continue
        m.drape("grass_dry", p, .09, 4, r.choice(("#b3a787", "#bcae8d", "#a29a7c")))
        n += 1
    # worn gravel discs where the mapped benches and bins cluster
    for kind in ("bench", "waste_basket"):
        for p in D.points.get(kind, []):
            if p.get("cell") != CELL: continue
            x, y = p["x"], p["y"]
            c = S.cls(x, y)
            if c not in ("grass", "yard", "wood", "pavement", "path_paved"): continue
            if not S.off_buildings(x, y, 1.0): continue
            dz = .15 if c in ("pavement", "path_paved") else .10
            m.drape("gravel", _blob(x, y, 1.5, 1.1, rng(x, y, "disc").uniform(0, 3.14), rng(x, y, "d2"), wob=.2),
                    dz, 2, "#b0a184")
    # memorial plinths: a small concrete pad under each mapped memorial / artwork
    for kind in ("memorial", "artwork"):
        for p in D.points.get(kind, []):
            if p.get("cell") != CELL: continue
            x, y = p["x"], p["y"]
            if S.cls(x, y) not in ("grass", "yard", "wood"): continue
            m.drape("concrete", _blob(x, y, .9, .7, rng(x, y, "mp").uniform(0, 3.14), rng(x, y, "mq"), wob=.08),
                    .11, 2, "#b5b0a4")


def place(cell):
    S = Site(cell)
    r = rng(CELL, "shrub")
    n = 0
    for _ in range(700):
        if n >= 90: break
        x, y = r.uniform(X0 + 4, X1 - 4), r.uniform(Y0 + 4, Y1 - 4)
        if not S.free(x, y): continue
        if not S.off_buildings(x, y, 2.5): continue
        # keep the plaza and its forecourt clear
        if 4044 < x < 4068 and 1362 < y < 1392: continue
        c = S.cls(x, y)
        name = "trees/shrub" if r.random() < .62 else "trees/shrub_b"
        yield name, x, y, S.z(x, y, c), r.uniform(0, 360), r.uniform(.8, 1.35)
        n += 1