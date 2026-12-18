"""Yard life of c00_-2 (Buxton South): the municipal lawn at the SW corner of the
cell gets its worn footpath, benches under the trees and bins at the bus stop;
the big blocks get container groups at the yard corner; house yards get clothes
lines. Nothing here replaces map data - it only fills the empty yards."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PAVE = ("pavement", "path_paved", "cycleway", "steps")


def _cls(x, y, sf):
    p = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, p):
            return k
    return None


def _ok(x, y, sf, bp):
    """stand-able: out of lanes, out of buildings and roads"""
    if R.in_lane(x, y, -.2):
        return False
    if _cls(x, y, sf) in BLOCK:
        return False
    p = Point(x, y)
    return not any(g.contains(p) for g in bp)


def _dz(x, y, sf):
    c = _cls(x, y, sf)
    return .13 if c in PAVE else .06


def _clothes(m, x, y, ang, r, bp, sf):
    """two metal posts, a sagging wire and hung cloths; the whole line is kept
    well clear of the house walls so it never crosses a facade"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    L, z = 6.0, ground(x, y)
    # the wire must stay on open ground: sample it every .5 m
    for k in range(13):
        t = -L / 2 + L * k / 12
        px, py = x + ca * t, y + sa * t
        if not _ok(px, py, sf, bp) or any(g.distance(Point(px, py)) < 1.2 for g in bp):
            return False
    for s in (1, -1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        m.tube("metal_dark", [(px, py, z - .15), (px, py, z + 2.1)], .035, 5)
    sag = .10 + .06 * r.random()                        # the wire dips in the middle
    pts = []
    for k in range(7):
        t = -L / 2 + L * k / 6
        pts.append((x + ca * t, y + sa * t, z + 2.05 - sag * (1 - (2 * t / L) ** 2)))
    m.tube("metal", pts, .012, 4)
    for i, col in enumerate(("#e8e6df", "#b9c4cc", "#c9a08a", "#d5cdb2")):
        if r.random() < .25:
            continue
        t = -.30 + .22 * i + sag * 0                    # along the wire, metres from centre
        wx, wy = x + ca * t, y + sa * t
        wz = z + 2.05 - sag * (1 - (2 * t / L) ** 2)
        h = 1.05 + .3 * r.random()
        w = .40 + .18 * r.random()                      # half width along the wire
        if r.random() < .4:                             # some are hung across, some along
            w *= 1.8
        a = (wx - ca * w, wy - sa * w, wz)
        b = (wx + ca * w, wy + sa * w, wz)
        c = (b[0], b[1], wz - h)
        d = (a[0], a[1], wz - h)
        m.quad("fabric", a, b, c, d, color=col)
        m.quad("fabric", d, c, b, a, color=col)
    return True


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "yard")
    bp = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]

    # worn dirt footpath across the municipal lawn, from the bus stop to the trees
    pts = [(-1757, -1996), (-1765, -1988), (-1774, -1977), (-1781, -1964), (-1785, -1950)]
    m.drape("soil", LineString(pts).buffer(.8, cap_style=2, join_style=2), .09, 1.5)

    # clothes lines in the house yards between Duvchev and Bekov streets
    for bid in ("w313018263", "w313022567", "w313022584", "w313018282"):
        b = D.by_id.get(bid)
        if not b:
            continue
        cx, cy = b["centre"]
        for k in range(10):
            ang = r.uniform(0, 360)
            x, y = cx + math.cos(math.radians(ang)) * 7.5, cy + math.sin(math.radians(ang)) * 7.5
            if not _ok(x, y, sf, bp) or _cls(x, y, sf) not in ("yard", "grass"):
                continue
            if _clothes(m, x, y, ang + 90, r, bp, sf):
                break


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    bp = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]

    # benches under the trees of the lawn, facing the tree
    trees = [p for p in D.points["tree"] if p["cell"] == cell
             and -1800 < p["x"] < -1746 and -2000 < p["y"] < -1926]
    r.shuffle(trees)
    n = 0
    for p in trees:
        if n >= 4:
            break
        a = r.uniform(0, 360)
        x, y = p["x"] + math.cos(math.radians(a)) * 2.6, p["y"] + math.sin(math.radians(a)) * 2.6
        if not _ok(x, y, sf, bp):
            continue
        yield "furniture/bench", x, y, ground(x, y) + .06, math.degrees(math.atan2(p["y"] - y, p["x"] - x)), 1.0
        n += 1

    # picnic table at the lawn edge
    for x, y in ((-1770, -1962), (-1780, -1940)):
        if _ok(x, y, sf, bp):
            yield "furniture/picnic_table", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0

    # bins beside the bus stop, on the pavement
    for i, (dx, dy) in enumerate(((-2.4, 1.6), (2.8, -1.8))):
        x, y = -1757 + dx, -1996 + dy
        if _ok(x, y, sf, bp):
            yield "furniture/bin_steel" if i else "furniture/bin_stone", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0

    # container group at the yard corner of the big block Duvchev 12
    for x, y in ((-1735, -1925), (-1778, -1922), (-1732, -1960)):
        if _ok(x, y, sf, bp):
            yield "furniture/container", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0
            yield "furniture/container_green", x + 2.2, y + .4, ground(x, y) + .06, r.uniform(0, 180), 1.0
            for j in range(2):
                yield "furniture/trashbag", x + r.uniform(-1.5, 3), y + r.uniform(-.8, 1.2), ground(x, y) + .06, 0, .9
            break