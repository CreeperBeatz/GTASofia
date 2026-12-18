"""c35_-22 - the Sofia Ring Mall box and its north-east service corner.

The mall itself is a landmark file; this cell adds what stands outside its walls:
the pedestrian way from the Ring Road crossing up to the entrance portals (a row
of bollards, planters with shrubs, street trees), the service yard gate by the
mapped lift_gate (guard hut, barrier post), and bins/benches/bike racks where a
mall actually puts them. No geometry in the lanes; everything sits on the
pavements, path or yard the map already provides.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c35_-22"
X0, Y0, X1, Y1 = D.cells[CELL]["bounds"]
MALL = "w170658898"

# landmarks/w170658898.py portals, in world coordinates (computed once):
#   sub portal, edge 31:  (5241.2, -5978.4)   cinema portal, edge 0: (5268.5, -5992.3)
# crossing (Ring Road):   (5225.1, -5994.3)   lift gate (service):   (5346.6, -5851.7)
CROSS = (5225.1, -5994.3)
PORTAL_SUB = (5241.2, -5978.4)
PORTAL_CIN = (5266.5, -5991.0)
LIFT_GATE = (5346.6, -5851.7)

# ------------------------------------------------------------------ helpers (copied, this file stands alone)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_ALLB = shapely.union_all([b.poly() for b in D.buildings if b.cell == CELL])


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.contains(p): return k
    return None


def _free(sf, x, y, margin=1.2):
    """True on open ground: not a road/building, out of the lanes, clear of every wall."""
    if _cls(sf, x, y) in (None, "building", "cut", "carriageway", "tram_bed", "water"): return False
    if R.in_lane(x, y, .5): return False
    if _ALLB.distance(Point(x, y)) < margin: return False
    return True


def _spot_near(sf, cx, cy, rad, r, tries=260, margin=1.2):
    """A free spot within rad metres of (cx, cy), deterministic."""
    for _ in range(tries):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(3.0, rad)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if not (X0 + 1 < x < X1 - 1 and Y0 + 1 < y < Y1 - 1): continue
        if _free(sf, x, y, margin): return x, y
    return None


# ------------------------------------------------------------------ pieces
def _bollard(m, x, y, r):
    """Plain steel post with a worn reflector band."""
    z = float(ground(x, y))
    h = .88 + r.uniform(-.04, .06)
    m.tube("metal_dark", [(x, y, z - .05), (x, y, z + h)], .055, 7, "#4c5155")
    m.tube("metal", [(x, y, z + h - .30), (x, y, z + h - .22)], .058, 7, "#b9bcbe")
    m.tube("metal_dark", [(x, y, z + h), (x, y, z + h + .03)], .058, 7, "#3a3e42")


def _planter(m, x, y, rot, r, lod, kind):
    """Concrete planter with shrubs; the mall's entrance greenery."""
    z = float(ground(x, y))
    s = 1.15 + r.uniform(-.1, .25)
    m.box("concrete", (x, y, z + .3), (1.5 * s, 1.5 * s, .6), rot, "#9b978d" if kind == 0 else "#8f8b81")
    m.box("soil", (x, y, z + .62), (1.34 * s, 1.34 * s, .06), rot, "#5d4c39")
    if lod > 1: return
    n = 2 if kind == 0 else 1
    for k in range(n):
        ox = (k - (n - 1) / 2) * .55
        px, py = x + math.cos(math.radians(rot)) * ox, y + math.sin(math.radians(rot)) * ox
        kit.add(m, "tree/shrub" if k % 2 == 0 else "tree/shrub_b", 0,
                pos=(px, py, z + .64), rot=r.uniform(0, 360), scale=.5 + r.uniform(-.08, .12))


def _guard_hut(m, x, y, rot, r, lod):
    """A small guard hut at the service gate: panel walls, one window, flat roof."""
    z = float(ground(x, y))
    m.box("concrete_panel" if lod == 0 else "flat", (x, y, z + 1.3), (2.5, 2.3, 2.6), rot, "#c6c3ba")
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    nx, ny = -sa, ca
    # window on the road side
    wx, wy = x + nx * 1.17, y + ny * 1.17
    w = 1.1
    m.quad("glass", (wx - ca * w / 2, wy - sa * w / 2, z + 1.85), (wx + ca * w / 2, wy + sa * w / 2, z + 1.85),
           (wx + ca * w / 2, wy + sa * w / 2, z + 1.05), (wx - ca * w / 2, wy - sa * w / 2, z + 1.05), "#3c4a52")
    if lod: return
    m.box("metal", (x, y, z + 2.66), (2.8, 2.6, .12), rot, "#7e8185")            # roof edge
    m.box("concrete", (x, y, z + .06), (2.7, 2.5, .12), rot, "#98948a")          # plinth


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != CELL: return
    sf = surfaces(cell)
    r = rng(cell, "mall")

    # ---- bollard row along the pedestrian way from the crossing to the portals
    # (the ring-road lanes belong to neighbouring cells, so exclusion goes through
    #  the roadnet lane areas, not the cell's own road list)
    if lod < 2:
        walk = LineString([(5222, -5999), (5225, -5994), (5229, -5989), (5232, -5984), (5237, -5976)])
        s = 1.5
        while s < walk.length - 1.0:
            c = walk.interpolate(s)
            a = walk.interpolate(max(0, s - .4)); b = walk.interpolate(min(walk.length, s + .4))
            n = np.array([-(b.y - a.y), b.x - a.x], float); n /= (np.linalg.norm(n) or 1)
            for side in (1, -1):
                x, y = c.x + n[0] * side * 1.25, c.y + n[1] * side * 1.25
                if not (X0 - 1.5 < x < X1 + 1.5 and Y0 - 1.5 < y < Y1 + 1.5): continue
                if R.in_lane(x, y, 1.15): continue            # never within a metre of a lane
                if not _free(sf, x, y, .3): continue
                _bollard(m, x, y, rng(x, y, "bol"))
            s += 2.6 + r.uniform(-.2, .3)

    # ---- planters flanking the two portals reached from this cell
    if lod < 2:
        for (px, py), rots in ((PORTAL_SUB, (20, 110)), (PORTAL_CIN, (-35, 55))):
            for k, rot in enumerate(rots):
                a = math.radians(rot + 90)
                x, y = px + math.cos(a) * 4.2, py + math.sin(a) * 4.2
                if not _free(sf, x, y, 1.3): continue
                _planter(m, x, y, rot, rng(x, y, "pl"), lod, k)

    # ---- street trees along the way (shade for people walking up from the crossing)
    if lod == 0:
        planted = []
        for s in (5.0, 12.5, 20.0):
            c = walk.interpolate(s)
            a = walk.interpolate(s - .4); b = walk.interpolate(s + .4)
            n = np.array([-(b.y - a.y), b.x - a.x], float); n /= (np.linalg.norm(n) or 1)
            for side in (1, -1):
                x, y = c.x + n[0] * side * 2.6, c.y + n[1] * side * 2.6
                if not (X0 - 1.5 < x < X1 + 1.5 and Y0 - 1.5 < y < Y1 + 1.5): continue
                if not _free(sf, x, y, 1.4) or R.in_lane(x, y, 1.5): continue
                if any(math.hypot(x - tx, y - ty) < 6 for tx, ty in planted): continue
                planted.append((x, y))
                kit.add(m, "tree/street", 0, pos=(x, y, float(ground(x, y))), rot=rng(x, y, "tr").uniform(0, 360),
                        scale=.75 + rng(x, y, "trs").uniform(-.08, .1))
                break

    # ---- the service gate: a guard hut beside it. The gate fence and barrier arm
    # themselves are drawn by gen/ground/barriers.py from the mapped lift_gate.
    if lod < 2:
        s = _spot_near(sf, LIFT_GATE[0] + 4, LIFT_GATE[1] + 2.5, 8, rng(cell, "gate"), margin=2.4)
        if s:
            road = min(D.in_cell("roads", CELL), key=lambda rr: LineString(rr["pts"]).distance(Point(*s)))
            line = LineString(road["pts"])
            q = line.interpolate(line.project(Point(*s)))
            rot = math.degrees(math.atan2(q.y - s[1], q.x - s[0]))
            _guard_hut(m, s[0], s[1], rot, rng(s[0], s[1], "hut"), lod)


# ------------------------------------------------------------------ place
def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    # bin + bench where people actually stop: by the crossing and by the sub portal
    for cx, cy, rad, want in ((CROSS[0] + 2.5, CROSS[1] + 3.0, 6, ("furniture/bin_steel", "furniture/bench")),
                              (PORTAL_SUB[0] + 2.0, PORTAL_SUB[1] + 2.5, 6, ("furniture/bin_steel", "furniture/bike_rack"))):
        r = rng(cx, cy, "place")
        got = []
        for _ in range(160):
            a = r.uniform(0, 2 * math.pi); d = r.uniform(1.5, rad)
            x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
            if not (X0 + .5 < x < X1 - .5 and Y0 + .5 < y < Y1 - .5): continue
            if _cls(sf, x, y) not in ("pavement", "path_paved", "parking", "yard", "industrial"): continue
            if R.in_lane(x, y, .9) or _ALLB.distance(Point(x, y)) < 1.0: continue
            if any(math.hypot(x - gx, y - gy) < 4 for gx, gy in got): continue
            got.append((x, y))
            w = want[len(got) - 1] if len(got) <= len(want) else None
            if w is None: break
            rot = r.uniform(0, 360)
            yield w, x, y, float(ground(x, y)) + .02, rot, 1.0
            if len(got) == len(want): break