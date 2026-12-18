"""c17_13 - the boulevard block with the "Krivа reka" metro: ticket machines by the
entrance and the vending points, paved plazas under the two memorials, a worn foot-
path through the courtyard between the blocks, the gravel garage apron and door
paths of the single-entrance houses."""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points

from ks import ground, rng, surfaces
from ks import roads as R
from ks.data import D

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
SOFT = ("grass", "bare", "yard", "path_unpaved")
ANY = SOFT + ("pavement", "path_paved", "playground", "pitch", "parking",
              "flowerbed", "wood", "industrial", "cycleway")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}

_S = {}


def _site(cell):
    s = _S.get(cell)
    if s is None:
        sf = surfaces(cell)
        near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in R.drivable()
                                  if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                                if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
        uni = lambda keys: shapely.union_all([sf[k] for k in keys
                                              if sf.get(k) is not None and not sf[k].is_empty]
                                             or [shapely.Point(1e7, 1e7)])
        s = _S[cell] = dict(sf=sf, lane=lane, hs=hs, soft=uni(SOFT), anyg=uni(ANY),
                            roads=[R.line(r) for r in R.drivable() if R.line(r).intersects(near)])
        for k in ("lane", "hs", "soft", "anyg"):
            shapely.prepare(s[k])
    return s


def _cls(s, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = s["sf"].get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in s["sf"].items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _free(s, x, y, allow=ANY):
    if s["lane"].contains(Point(x, y)) or s["hs"].contains(Point(x, y)):
        return False
    return _cls(s, x, y) in allow


def _z(s, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(s, x, y) or "", 0.0)


def _road_ang(s, x, y):
    """rotation so the prop's +x points at the nearest road"""
    best, bd = None, 1e18
    for g in s["roads"]:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, q
    if best is None:
        return 0.0
    return math.degrees(math.atan2(best.y - y, best.x - x))


def _worn(m, s, pts, width, mat="soil", dz=0.08, g=None):
    strip = shapely.intersection(LineString(pts).buffer(width / 2), s["soft"] if g is None else g)
    if strip.is_empty or strip.area < 0.5:
        return
    m.drape(mat, strip, dz=dz, step=2)


def _disc(m, g, x, y, r, mat, dz):
    d = shapely.intersection(shapely.Point(x, y).buffer(r, quad_segs=10), g)
    if not d.is_empty and d.area > 0.5:
        m.drape(mat, d, dz=dz, step=2)


def _fit(s, x, y, rad, allow=ANY):
    """True when a footprint of radius rad around (x, y) stands entirely on free ground"""
    if not _free(s, x, y, allow):
        return False
    return all(_free(s, x + rad * math.cos(a), y + rad * math.sin(a), allow)
               for a in np.linspace(0, 2 * math.pi, 8, endpoint=False))


def _spot(s, x, y, rmax=5.0, allow=("pavement", "path_paved", "yard", "grass"), rad=0.45):
    """nearest free standing spot around (x, y), footprint radius rad"""
    for r in np.arange(0.0, rmax + .1, 0.7):
        for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            xx, yy = x + r * math.cos(a), y + r * math.sin(a)
            if _fit(s, xx, yy, rad, allow):
                return float(xx), float(yy)
    return None


def _machine(m, x, y, ang):
    """a public-transport ticket machine, front (+x) towards the road"""
    z = float(ground(x, y))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("metal", (x, y, z + .78), (.55, .45, 1.5), rot=ang)
    m.box("metal_dark", (x, y, z + 1.575), (.58, .48, .09), rot=ang)
    m.box("metal_dark", (x + .29 * ca, y + .29 * sa, z + 1.12), (.05, .34, .6), rot=ang)


def build(cell, m, lod):
    s = _site(cell)
    r = rng(cell, "details")
    # ---- ticket machines: the two OSM vending points (pushed off the carriageway
    #      when needed) and one beside the metro entrance
    ok = ("pavement", "path_paved", "yard", "grass", "steps")
    for x, y in ((1781.2, 1033.5), (1775.1, 1042.6), (1768.6, 1066.9)):
        q = (x, y) if _fit(s, x, y, 0.45, ok) else _spot(s, x, y, rmax=8.0, allow=ok)
        if q is None:
            continue
        _machine(m, *q, _road_ang(s, *q))
    # ---- paved plazas under the two memorials (trimmed where the blocks stand)
    _disc(m, s["anyg"], 1660.6, 1064.8, 2.6, "paving", 0.08)
    _disc(m, s["anyg"], 1652.5, 1171.6, 2.6, "paving", 0.08)
    # ---- worn footpath through the courtyard between the two boulevard blocks
    _worn(m, s, [(1633, 1067), (1635, 1072), (1637, 1077), (1638, 1081), (1635, 1086)], 1.8)
    # ---- gravel apron along the north-west face of the garage w303020604
    _worn(m, s, [(1710.5, 1072.7), (1677.9, 1052.1)], 4.5, mat="gravel", dz=0.08, g=s["anyg"])
    # ---- door paths of the houses that have exactly one entrance
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(10)
    n = 0
    for b in sorted(D.buildings, key=lambda b: b["id"]):
        if n >= 8:
            break
        poly = b.poly()
        if not poly.intersects(near) or poly.area > 900:
            continue
        ents = b.get("entrances") or []
        if len(ents) != 1:
            continue
        e, ring = ents[0], b["ring"]
        p, q = np.array(ring[e["edge"]], float), np.array(ring[(e["edge"] + 1) % len(ring)], float)
        d = (q - p) / np.linalg.norm(q - p)
        door = p + d * e["at"]
        nn = np.array([d[1], -d[0]])                       # outward for a CCW ring
        if poly.contains(Point(*(door + 0.6 * nn))):
            nn = -nn
        mid = door + 1.9 * nn
        if not _free(s, *mid):
            continue
        _worn(m, s, [tuple(door + 0.3 * nn), tuple(door + 3.4 * nn)], 1.1, dz=0.08, g=s["anyg"])
        n += 1


def place(cell):
    s = _site(cell)
    tr = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

    def far(x, y, d):
        return all(math.hypot(x - a, y - b) > d for a, b in tr)

    r = rng(cell, "details")
    n = 0
    for x, y in ((1764.5, 1063.0), (1763.0, 1070.0), (1658.6, 1062.8), (1650.6, 1169.8),
                 (1770.0, 1050.0), (1626.0, 1078.0)):
        if n >= 4:
            break
        if not _free(s, x, y) or not far(x, y, 4.5):
            continue
        n += 1
        yield "furniture/bench", x, y, _z(s, x, y), _road_ang(s, x, y) + 180 + r.uniform(-8, 8), 1.0
    # ---- bollard arc shielding the metro entrance plaza from the boulevard
    cx, cy = 1768.6, 1066.9
    for a in (120, 150, 180, 210, 240):
        x, y = cx + 3.4 * math.cos(math.radians(a)), cy + 3.4 * math.sin(math.radians(a))
        if _free(s, x, y) and far(x, y, 2.5):
            yield "furniture/bollard", x, y, _z(s, x, y), 0.0, 1.0